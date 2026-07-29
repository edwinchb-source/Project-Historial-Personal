from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, Optional

from services.connection_config import ConnectionConfigService
from services.runtime_paths import database_path, resource_root
from services.postgresql_local_manager import PostgreSQLLocalManager


LOCAL_API_URL = "http://127.0.0.1:8765"
DEFAULT_PORT = 8765


@dataclass(frozen=True)
class LocalServerStatus:
    installed: bool
    running: bool
    pid: int | None
    api_url: str
    server_python: str
    data_dir: str
    database: str
    database_backend: str
    database_ready: bool
    configuration_file: str
    log_file: str
    health: Dict[str, Any]
    error: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


class LocalServerManager:
    """Administra el servidor de prueba local sin exponerlo a internet."""

    @staticmethod
    def project_root() -> Path:
        return resource_root()

    @staticmethod
    def venv_dir() -> Path:
        return LocalServerManager.project_root() / ".venv_server"

    @staticmethod
    def server_python() -> Path:
        if os.name == "nt":
            return LocalServerManager.venv_dir() / "Scripts" / "python.exe"
        return LocalServerManager.venv_dir() / "bin" / "python"

    @staticmethod
    def data_dir() -> Path:
        override = os.environ.get("MAININ_SERVER_DATA_DIR", "").strip()
        if override:
            return Path(override).expanduser().resolve()
        if sys.platform == "darwin":
            return Path.home() / "Library" / "Application Support" / "MAININ Workforce Planner" / "server"
        if os.name == "nt":
            base = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming"))
            return base / "MAININ Workforce Planner" / "server"
        return Path.home() / ".local" / "share" / "mainin-workforce-planner" / "server"

    @classmethod
    def database_file(cls) -> Path:
        return cls.data_dir() / "mainin_server.db"

    @classmethod
    def pid_file(cls) -> Path:
        return cls.data_dir() / "server.pid"

    @classmethod
    def log_file(cls) -> Path:
        return cls.data_dir() / "server_local.log"

    @classmethod
    def migration_report_file(cls) -> Path:
        return cls.data_dir() / "ultima_migracion_prueba.json"

    @classmethod
    def postgresql_env_file(cls) -> Path:
        return PostgreSQLLocalManager.env_file()

    @classmethod
    def _persistent_environment(cls) -> Dict[str, str]:
        values = PostgreSQLLocalManager.load_env()
        remote_env = cls.data_dir() / "remote_server.env"
        if remote_env.exists():
            try:
                for raw_line in remote_env.read_text(encoding="utf-8").splitlines():
                    line = raw_line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, value = line.split("=", 1)
                    values[key.strip()] = value.strip()
            except OSError:
                pass
        return values

    @classmethod
    def database_backend(cls) -> str:
        values = cls._persistent_environment()
        url = values.get("MAININ_DATABASE_URL", "")
        return "postgresql" if url.startswith("postgresql") else "sqlite"

    @classmethod
    def database_description(cls) -> str:
        if cls.database_backend() == "postgresql":
            pg = PostgreSQLLocalManager.status()
            return f"PostgreSQL {pg.host}:{pg.port}/{pg.database}"
        return str(cls.database_file())

    @classmethod
    def database_ready(cls) -> bool:
        if cls.database_backend() == "postgresql":
            return PostgreSQLLocalManager.status().connection_ok
        return cls.database_file().exists()

    @classmethod
    def _environment(cls) -> Dict[str, str]:
        env = os.environ.copy()
        data_dir = cls.data_dir()
        data_dir.mkdir(parents=True, exist_ok=True)
        persistent = cls._persistent_environment()
        database_url = persistent.get(
            "MAININ_DATABASE_URL",
            f"sqlite:///{cls.database_file().as_posix()}",
        )
        env.update(persistent)
        env.update(
            {
                "MAININ_ENV": persistent.get("MAININ_ENV", "development"),
                "MAININ_SERVER_HOST": "127.0.0.1",
                "MAININ_SERVER_PORT": str(DEFAULT_PORT),
                "MAININ_SERVER_DATA_DIR": str(data_dir),
                "MAININ_DATABASE_URL": database_url,
                "MAININ_LEGACY_SQLITE_PATH": str(database_path()),
                "MAININ_REQUIRE_APPROVED_DEVICES": persistent.get(
                    "MAININ_REQUIRE_APPROVED_DEVICES", "false"
                ),
                "MAININ_REMOTE_ACCESS": persistent.get("MAININ_REMOTE_ACCESS", "false"),
                "MAININ_REMOTE_PROVIDER": persistent.get("MAININ_REMOTE_PROVIDER", "none"),
                "MAININ_LOGIN_RATE_LIMIT_ATTEMPTS": persistent.get(
                    "MAININ_LOGIN_RATE_LIMIT_ATTEMPTS", "12"
                ),
                "MAININ_LOGIN_RATE_LIMIT_WINDOW_SECONDS": persistent.get(
                    "MAININ_LOGIN_RATE_LIMIT_WINDOW_SECONDS", "900"
                ),
                "MAININ_MAX_REQUEST_BYTES": persistent.get(
                    "MAININ_MAX_REQUEST_BYTES", "26214400"
                ),
            }
        )
        return env

    @classmethod
    def dependencies_installed(cls) -> bool:
        return cls.server_python().is_file()

    @classmethod
    def _read_pid(cls) -> Optional[int]:
        try:
            value = cls.pid_file().read_text(encoding="utf-8").strip()
            return int(value) if value else None
        except (OSError, ValueError):
            return None

    @staticmethod
    def _pid_alive(pid: Optional[int]) -> bool:
        if not pid or pid <= 0:
            return False
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    @staticmethod
    def health(api_url: str = LOCAL_API_URL, timeout: float = 2.0) -> Dict[str, Any]:
        request = urllib.request.Request(f"{api_url.rstrip('/')}/api/v1/health")
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            return json.loads(body)

    @classmethod
    def status(cls) -> LocalServerStatus:
        pid = cls._read_pid()
        process_alive = cls._pid_alive(pid)
        health: Dict[str, Any] = {}
        error = ""
        try:
            health = cls.health()
        except Exception as exc:
            error = str(exc)
        running = bool(health) or process_alive
        if not running and pid is not None:
            try:
                cls.pid_file().unlink()
            except OSError:
                pass
            pid = None
        return LocalServerStatus(
            installed=cls.dependencies_installed(),
            running=running,
            pid=pid,
            api_url=LOCAL_API_URL,
            server_python=str(cls.server_python()),
            data_dir=str(cls.data_dir()),
            database=cls.database_description(),
            database_backend=cls.database_backend(),
            database_ready=cls.database_ready(),
            configuration_file=(
                str(cls.postgresql_env_file())
                if cls.database_backend() == "postgresql"
                else ""
            ),
            log_file=str(cls.log_file()),
            health=health,
            error="" if health else error,
        )

    @classmethod
    def start(cls, wait_seconds: int = 15) -> LocalServerStatus:
        current = cls.status()
        if current.health:
            return current
        python_bin = cls.server_python()
        if not python_bin.is_file():
            raise RuntimeError(
                "No se instalaron las dependencias del servidor. Ejecute primero: "
                "bash scripts/instalar_servidor_local_macos.sh"
            )
        if not cls.database_ready():
            if cls.database_backend() == "postgresql":
                raise RuntimeError(
                    "PostgreSQL está configurado, pero la conexión no está disponible. "
                    "Ejecute: bash scripts/verificar_postgresql_local_macos.sh"
                )
            raise RuntimeError(
                "No existe la base central de prueba. Ejecute primero: "
                "bash scripts/preparar_base_central_prueba_macos.sh"
            )

        cls.data_dir().mkdir(parents=True, exist_ok=True)
        log_handle = cls.log_file().open("a", encoding="utf-8")
        cmd = [
            str(python_bin),
            "-m",
            "uvicorn",
            "server.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(DEFAULT_PORT),
        ]
        kwargs: Dict[str, Any] = {
            "cwd": str(cls.project_root()),
            "env": cls._environment(),
            "stdout": log_handle,
            "stderr": subprocess.STDOUT,
            "stdin": subprocess.DEVNULL,
        }
        if os.name == "nt":
            kwargs["creationflags"] = (
                getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                | getattr(subprocess, "DETACHED_PROCESS", 0)
            )
        else:
            kwargs["start_new_session"] = True

        process = subprocess.Popen(cmd, **kwargs)
        log_handle.close()
        cls.pid_file().write_text(str(process.pid), encoding="utf-8")

        deadline = time.time() + max(3, wait_seconds)
        last_error = ""
        while time.time() < deadline:
            if process.poll() is not None:
                break
            try:
                cls.health(timeout=1.0)
                return cls.status()
            except Exception as exc:
                last_error = str(exc)
                time.sleep(0.35)

        cls.stop(force=True)
        raise RuntimeError(
            "El servidor no respondió dentro del tiempo esperado. "
            f"Revise {cls.log_file()}. Detalle: {last_error}"
        )

    @classmethod
    def stop(cls, force: bool = False) -> LocalServerStatus:
        pid = cls._read_pid()
        if pid and cls._pid_alive(pid):
            try:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(pid), "/T", "/F" if force else "/F"],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                else:
                    os.kill(pid, signal.SIGTERM)
                    deadline = time.time() + 5
                    while time.time() < deadline and cls._pid_alive(pid):
                        time.sleep(0.2)
                    if force and cls._pid_alive(pid):
                        os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        try:
            cls.pid_file().unlink()
        except OSError:
            pass
        return cls.status()

    @classmethod
    def prepare_test_database(cls, reset: bool = True) -> Dict[str, Any]:
        if cls.database_backend() == "postgresql":
            raise RuntimeError(
                "El servidor ya está configurado para PostgreSQL. Use: "
                "bash scripts/migrar_a_postgresql_local_macos.sh"
            )
        if cls.status().running:
            raise RuntimeError("Detenga el servidor local antes de preparar la base de prueba.")
        python_bin = cls.server_python()
        if not python_bin.is_file():
            raise RuntimeError(
                "No se instalaron las dependencias del servidor. Ejecute primero: "
                "bash scripts/instalar_servidor_local_macos.sh"
            )
        cmd = [
            str(python_bin),
            str(cls.project_root() / "scripts" / "preparar_base_central_prueba.py"),
            "--source",
            str(database_path()),
        ]
        if reset:
            cmd.append("--reset")
        result = subprocess.run(
            cmd,
            cwd=str(cls.project_root()),
            env=cls._environment(),
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout or "Error de migración").strip())
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"La migración devolvió una respuesta inválida: {result.stdout}") from exc

    @staticmethod
    def activate_test_mode() -> None:
        ConnectionConfigService.configure_test(LOCAL_API_URL, 8)

    @staticmethod
    def activate_remote_mode() -> None:
        """Activa escritura central contra la API local PostgreSQL."""
        status = LocalServerManager.status()
        if not status.health:
            raise RuntimeError("La API local no está disponible.")
        if str(status.database_backend).lower() != "postgresql":
            raise RuntimeError("La escritura central requiere PostgreSQL.")
        ConnectionConfigService.configure_remote(LOCAL_API_URL, 8)

    @staticmethod
    def activate_local_mode() -> None:
        ConnectionConfigService.configure_local()
