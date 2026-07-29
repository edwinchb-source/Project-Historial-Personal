from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict
from urllib.parse import urlsplit


@dataclass(frozen=True)
class PostgreSQLLocalStatus:
    brew_available: bool
    installed: bool
    configured: bool
    running: bool
    connection_ok: bool
    version: str
    host: str
    port: int
    database: str
    user: str
    env_file: str
    error: str = ""

    def as_dict(self) -> Dict[str, object]:
        return asdict(self)


class PostgreSQLLocalManager:
    """Inspecciona el PostgreSQL local sin exponer credenciales en la interfaz."""

    FORMULA = "postgresql@16"

    @staticmethod
    def data_dir() -> Path:
        override = os.environ.get("MAININ_SERVER_DATA_DIR", "").strip()
        if override:
            return Path(override).expanduser().resolve()
        if os.name == "nt":
            base = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming"))
            return base / "MAININ Workforce Planner" / "server"
        if os.uname().sysname == "Darwin":
            return Path.home() / "Library" / "Application Support" / "MAININ Workforce Planner" / "server"
        return Path.home() / ".local" / "share" / "mainin-workforce-planner" / "server"

    @classmethod
    def env_file(cls) -> Path:
        return cls.data_dir() / "postgresql.env"

    @classmethod
    def load_env(cls) -> Dict[str, str]:
        path = cls.env_file()
        result: Dict[str, str] = {}
        if not path.is_file():
            return result
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            result[key.strip()] = value.strip().strip('"').strip("'")
        return result

    @staticmethod
    def _run(args: list[str], env: Dict[str, str] | None = None, timeout: int = 8) -> subprocess.CompletedProcess:
        return subprocess.run(
            args,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout,
            env=env,
        )

    @classmethod
    def _brew_prefix(cls) -> str:
        brew = shutil.which("brew")
        if not brew:
            return ""
        result = cls._run([brew, "--prefix", cls.FORMULA])
        return result.stdout.strip() if result.returncode == 0 else ""

    @classmethod
    def _binary(cls, name: str) -> str:
        prefix = cls._brew_prefix()
        candidate = Path(prefix) / "bin" / name if prefix else Path()
        if prefix and candidate.is_file():
            return str(candidate)
        return shutil.which(name) or ""

    @classmethod
    def status(cls) -> PostgreSQLLocalStatus:
        brew_available = bool(shutil.which("brew"))
        prefix = cls._brew_prefix()
        pg_isready = cls._binary("pg_isready")
        psql = cls._binary("psql")
        installed = bool(prefix and pg_isready and psql)
        env_values = cls.load_env()
        url = env_values.get("MAININ_DATABASE_URL", "")
        configured = bool(url.startswith("postgresql"))

        host = env_values.get("MAININ_PG_HOST", "127.0.0.1")
        port_raw = env_values.get("MAININ_PG_PORT", "5432")
        database = env_values.get("MAININ_PG_DATABASE", "mainin_workforce")
        user = env_values.get("MAININ_PG_USER", "mainin_app")
        try:
            port = int(port_raw)
        except ValueError:
            port = 5432

        if configured and url:
            try:
                parts = urlsplit(url.replace("postgresql+psycopg://", "postgresql://", 1))
                host = parts.hostname or host
                port = parts.port or port
                database = (parts.path or "/mainin_workforce").lstrip("/")
                user = parts.username or user
            except Exception:
                pass

        version = ""
        error = ""
        running = False
        connection_ok = False
        if installed:
            version_result = cls._run([psql, "--version"])
            version = version_result.stdout.strip() or version_result.stderr.strip()
            ready = cls._run([pg_isready, "-h", host, "-p", str(port)])
            running = ready.returncode == 0
            if not running:
                error = (ready.stdout or ready.stderr).strip()

        if installed and configured and running:
            proc_env = os.environ.copy()
            password = env_values.get("MAININ_PG_PASSWORD", "")
            if password:
                proc_env["PGPASSWORD"] = password
            check = cls._run(
                [psql, "-h", host, "-p", str(port), "-U", user, "-d", database, "-tAc", "SELECT 1"],
                env=proc_env,
            )
            connection_ok = check.returncode == 0 and check.stdout.strip() == "1"
            if not connection_ok:
                error = (check.stderr or check.stdout or "Conexión PostgreSQL no disponible").strip()

        return PostgreSQLLocalStatus(
            brew_available=brew_available,
            installed=installed,
            configured=configured,
            running=running,
            connection_ok=connection_ok,
            version=version,
            host=host,
            port=port,
            database=database,
            user=user,
            env_file=str(cls.env_file()),
            error=error,
        )
