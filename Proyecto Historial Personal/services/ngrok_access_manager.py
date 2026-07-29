from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import time
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from services.connection_config import ConnectionConfigService
from services.local_server_manager import LOCAL_API_URL, LocalServerManager
from services.remote_access_manager import RemoteAccessManager


NGROK_PUBLIC_URL_PATTERN = re.compile(
    r"https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\."
    r"(?:ngrok-free\.app|ngrok-free\.dev|ngrok\.app|ngrok\.io)",
    re.IGNORECASE,
)
NGROK_AGENT_API = "http://127.0.0.1:4040/api/tunnels"


@dataclass(frozen=True)
class NgrokAccessStatus:
    installed: bool
    authenticated: bool
    running: bool
    pid: int | None
    mode: str
    provider: str
    public_url: str
    local_api_url: str
    device_approval_required: bool
    ngrok_path: str
    config_file: str
    state_file: str
    log_file: str
    server_environment_file: str
    last_started_at: str
    health: Dict[str, Any]
    error: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


class NgrokAccessManager:
    """Publica temporalmente la API local mediante ngrok.

    Solo se expone la API HTTP de 127.0.0.1:8765. PostgreSQL permanece
    restringido a localhost y nunca se publica como servicio directo.
    """

    @staticmethod
    def data_dir() -> Path:
        path = LocalServerManager.data_dir() / "remote_access"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @classmethod
    def pid_file(cls) -> Path:
        return cls.data_dir() / "ngrok_test.pid"

    @classmethod
    def log_file(cls) -> Path:
        return cls.data_dir() / "ngrok_test.log"

    @classmethod
    def state_file(cls) -> Path:
        return cls.data_dir() / "ngrok_access_state.json"

    @classmethod
    def server_environment_file(cls) -> Path:
        return LocalServerManager.data_dir() / "remote_server.env"

    @staticmethod
    def ngrok_path() -> Optional[Path]:
        candidates = [
            shutil.which("ngrok"),
            "/opt/homebrew/bin/ngrok",
            "/usr/local/bin/ngrok",
        ]
        for candidate in candidates:
            if candidate and Path(candidate).is_file():
                return Path(candidate).resolve()
        return None

    @classmethod
    def installed(cls) -> bool:
        return cls.ngrok_path() is not None

    @classmethod
    def install_ngrok(cls) -> str:
        if cls.installed():
            return str(cls.ngrok_path())
        brew = shutil.which("brew")
        if not brew:
            for candidate in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew"):
                if Path(candidate).is_file():
                    brew = candidate
                    break
        if not brew:
            raise RuntimeError("Homebrew no está disponible. Instálelo antes de instalar ngrok.")
        result = subprocess.run(
            [str(brew), "install", "ngrok"],
            capture_output=True,
            text=True,
            timeout=900,
            check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "Error desconocido").strip()
            raise RuntimeError(f"No fue posible instalar ngrok: {detail}")
        if not cls.installed():
            raise RuntimeError("Homebrew terminó, pero ngrok no quedó disponible.")
        return str(cls.ngrok_path())

    @classmethod
    def config_check(cls) -> tuple[bool, str]:
        binary = cls.ngrok_path()
        if binary is None:
            return False, "ngrok no está instalado."
        result = subprocess.run(
            [str(binary), "config", "check"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        detail = (result.stdout or result.stderr or "").strip()
        return result.returncode == 0, detail

    @classmethod
    def _config_file_from_check(cls) -> str:
        ok, detail = cls.config_check()
        if not ok:
            return ""
        marker = "Valid configuration file at "
        for line in detail.splitlines():
            if marker in line:
                return line.split(marker, 1)[1].strip()
        return ""

    @classmethod
    def _read_pid(cls) -> Optional[int]:
        try:
            raw = cls.pid_file().read_text(encoding="utf-8").strip()
            return int(raw) if raw else None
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

    @classmethod
    def _load_state(cls) -> Dict[str, Any]:
        try:
            data = json.loads(cls.state_file().read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    @classmethod
    def _save_state(cls, **updates: Any) -> Dict[str, Any]:
        data = cls._load_state()
        data.update(updates)
        cls.state_file().write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        try:
            cls.state_file().chmod(0o600)
        except OSError:
            pass
        return data

    @classmethod
    def _url_from_agent_api(cls, timeout: float = 2.0) -> str:
        request = urllib.request.Request(
            NGROK_AGENT_API,
            headers={"User-Agent": "MAININ-ngrok-status/4.0.0"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception:
            return ""
        for tunnel in payload.get("tunnels") or []:
            url = str(tunnel.get("public_url") or "").strip()
            if NGROK_PUBLIC_URL_PATTERN.fullmatch(url):
                return url
        return ""

    @classmethod
    def _extract_public_url(cls) -> str:
        state_url = str(cls._load_state().get("public_url") or "").strip()
        if NGROK_PUBLIC_URL_PATTERN.fullmatch(state_url):
            return state_url

        api_url = cls._url_from_agent_api()
        if api_url:
            return api_url

        try:
            text = cls.log_file().read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        matches = NGROK_PUBLIC_URL_PATTERN.findall(text)
        return matches[-1] if matches else ""

    @classmethod
    def _remote_health(cls, public_url: str, timeout: float = 8.0) -> Dict[str, Any]:
        health_url = f"{public_url.rstrip('/')}/api/v1/health"
        headers = {
            "Accept": "application/json",
            "User-Agent": "MAININ-Remote-Health/4.0.0",
            "ngrok-skip-browser-warning": "1",
        }
        request = urllib.request.Request(health_url, headers=headers)
        first_error = ""
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            first_error = str(exc)

        curl = shutil.which("curl") or "/usr/bin/curl"
        if Path(curl).is_file():
            result = subprocess.run(
                [
                    str(curl),
                    "--silent",
                    "--show-error",
                    "--fail",
                    "--location",
                    "--header",
                    "ngrok-skip-browser-warning: 1",
                    "--header",
                    "Accept: application/json",
                    "--connect-timeout",
                    str(max(3, int(timeout))),
                    "--max-time",
                    str(max(8, int(timeout) + 4)),
                    health_url,
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=max(15, int(timeout) + 12),
            )
            if result.returncode == 0 and result.stdout.strip():
                return json.loads(result.stdout)
            curl_error = (result.stderr or result.stdout or "sin respuesta").strip()
            raise RuntimeError(f"urllib: {first_error}; curl: {curl_error}")
        raise RuntimeError(first_error or "La URL pública de ngrok no respondió.")

    @classmethod
    def start_tunnel(cls, wait_seconds: int = 60) -> NgrokAccessStatus:
        binary = cls.ngrok_path()
        if binary is None:
            raise RuntimeError(
                "ngrok no está instalado. Ejecute primero: "
                "bash scripts/instalar_ngrok_macos.sh"
            )
        authenticated, detail = cls.config_check()
        if not authenticated:
            raise RuntimeError(
                "ngrok no tiene una configuración válida. Registre el authtoken y "
                f"vuelva a intentar. Detalle: {detail or 'sin detalle'}"
            )

        local_status = LocalServerManager.status()
        if not local_status.health:
            raise RuntimeError(
                "La API local no está disponible. Inicie el servidor antes de crear el túnel."
            )
        if str(local_status.database_backend).lower() != "postgresql":
            raise RuntimeError("El acceso remoto requiere PostgreSQL como base central.")

        cls.stop_tunnel(restore_local_server=False)
        RemoteAccessManager.enable_remote_server_protection(
            restart_api=True,
            provider="ngrok",
        )

        cls.data_dir().mkdir(parents=True, exist_ok=True)
        cls.log_file().write_text("", encoding="utf-8")
        log_handle = cls.log_file().open("a", encoding="utf-8")
        command = [
            str(binary),
            "http",
            LOCAL_API_URL,
            "--log=stdout",
            "--log-format=json",
        ]
        process = subprocess.Popen(
            command,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            cwd=str(LocalServerManager.project_root()),
        )
        log_handle.close()
        cls.pid_file().write_text(str(process.pid), encoding="utf-8")
        started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        cls._save_state(
            mode="NGROK_FREE_TEST",
            provider="ngrok",
            public_url="",
            last_started_at=started_at,
            local_api_url=LOCAL_API_URL,
        )

        deadline = time.time() + max(30, int(wait_seconds))
        public_url = ""
        last_error = ""
        while time.time() < deadline:
            if process.poll() is not None:
                break
            public_url = cls._extract_public_url()
            if public_url:
                cls._save_state(public_url=public_url)
                try:
                    health = cls._remote_health(public_url, timeout=10.0)
                    if (
                        str(health.get("status") or "").lower() == "ok"
                        and str(health.get("database_engine") or "").lower() == "postgresql"
                    ):
                        return cls.status()
                except Exception as exc:
                    last_error = str(exc)
            time.sleep(1.0)

        if process.poll() is None and public_url:
            cls._save_state(public_url=public_url)
            return cls.status()

        try:
            log_tail = cls.log_file().read_text(encoding="utf-8", errors="replace")[-3000:]
        except OSError:
            log_tail = ""
        cls.stop_tunnel(restore_local_server=True)
        raise RuntimeError(
            "ngrok no entregó una URL pública operativa dentro del tiempo esperado. "
            f"Detalle: {last_error or log_tail or 'sin respuesta'}"
        )

    @classmethod
    def stop_tunnel(cls, restore_local_server: bool = True) -> NgrokAccessStatus:
        pid = cls._read_pid()
        if pid and cls._pid_alive(pid):
            try:
                os.kill(pid, signal.SIGTERM)
                deadline = time.time() + 6
                while time.time() < deadline and cls._pid_alive(pid):
                    time.sleep(0.2)
                if cls._pid_alive(pid):
                    os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        try:
            cls.pid_file().unlink()
        except OSError:
            pass
        cls._save_state(mode="OFF", provider="ngrok", public_url="")
        if restore_local_server and LocalServerManager.database_ready():
            try:
                RemoteAccessManager.disable_remote_server_protection(restart_api=True)
            except Exception:
                pass
        return cls.status()

    @classmethod
    def configure_desktop_with_public_url(cls) -> str:
        status = cls.status()
        if not status.running or not status.public_url:
            raise RuntimeError("No existe un túnel ngrok activo.")
        ConnectionConfigService.configure_remote(status.public_url, 20)
        return status.public_url

    @classmethod
    def configure_desktop_with_local_api(cls) -> str:
        ConnectionConfigService.configure_remote(LOCAL_API_URL, 8)
        return LOCAL_API_URL

    @classmethod
    def status(cls) -> NgrokAccessStatus:
        binary = cls.ngrok_path()
        authenticated, _detail = cls.config_check() if binary else (False, "")
        pid = cls._read_pid()
        running = cls._pid_alive(pid)
        state = cls._load_state()
        public_url = cls._extract_public_url() if running else ""
        health: Dict[str, Any] = {}
        error = ""
        if running and public_url:
            try:
                health = cls._remote_health(public_url, timeout=4.0)
            except Exception as exc:
                error = str(exc)
        if not running and pid is not None:
            try:
                cls.pid_file().unlink()
            except OSError:
                pass
            pid = None
        return NgrokAccessStatus(
            installed=binary is not None,
            authenticated=authenticated,
            running=running,
            pid=pid,
            mode=str(state.get("mode") or ("NGROK_FREE_TEST" if running else "OFF")),
            provider="ngrok",
            public_url=public_url,
            local_api_url=LOCAL_API_URL,
            device_approval_required=cls.server_environment_file().exists(),
            ngrok_path=str(binary or ""),
            config_file=cls._config_file_from_check() if authenticated else "",
            state_file=str(cls.state_file()),
            log_file=str(cls.log_file()),
            server_environment_file=str(cls.server_environment_file()),
            last_started_at=str(state.get("last_started_at") or ""),
            health=health,
            error=error,
        )
