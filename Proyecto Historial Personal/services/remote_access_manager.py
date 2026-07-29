from __future__ import annotations

import json
import os
import re
import shutil
import signal
import socket
import subprocess
import time
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from services.connection_config import ConnectionConfigService
from services.local_server_manager import LOCAL_API_URL, LocalServerManager


QUICK_TUNNEL_PATTERN = re.compile(
    r"https://[a-z0-9][a-z0-9-]*\.trycloudflare\.com",
    re.IGNORECASE,
)
DEFAULT_METRICS_PORT = 49312


@dataclass(frozen=True)
class RemoteAccessStatus:
    installed: bool
    running: bool
    pid: int | None
    mode: str
    public_url: str
    local_api_url: str
    device_approval_required: bool
    cloudflared_path: str
    state_file: str
    log_file: str
    server_environment_file: str
    last_started_at: str
    health: Dict[str, Any]
    error: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


class RemoteAccessManager:
    """Gestiona un túnel Cloudflare temporal sin exponer PostgreSQL.

    El túnel apunta exclusivamente a la API local 127.0.0.1:8765. PostgreSQL
    continúa escuchando en localhost y nunca se publica directamente.
    """

    @staticmethod
    def data_dir() -> Path:
        path = LocalServerManager.data_dir() / "remote_access"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @classmethod
    def pid_file(cls) -> Path:
        return cls.data_dir() / "cloudflared_quick.pid"

    @classmethod
    def log_file(cls) -> Path:
        return cls.data_dir() / "cloudflared_quick.log"

    @classmethod
    def state_file(cls) -> Path:
        return cls.data_dir() / "remote_access_state.json"

    @classmethod
    def server_environment_file(cls) -> Path:
        return LocalServerManager.data_dir() / "remote_server.env"

    @staticmethod
    def cloudflared_path() -> Optional[Path]:
        candidates = [
            shutil.which("cloudflared"),
            "/opt/homebrew/bin/cloudflared",
            "/usr/local/bin/cloudflared",
        ]
        for candidate in candidates:
            if candidate and Path(candidate).is_file():
                return Path(candidate).resolve()
        return None

    @classmethod
    def installed(cls) -> bool:
        return cls.cloudflared_path() is not None

    @classmethod
    def install_cloudflared(cls) -> str:
        if cls.installed():
            return str(cls.cloudflared_path())
        brew = shutil.which("brew")
        if not brew:
            for candidate in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew"):
                if Path(candidate).is_file():
                    brew = candidate
                    break
        if not brew:
            raise RuntimeError(
                "Homebrew no está disponible. Instálelo antes de instalar cloudflared."
            )
        result = subprocess.run(
            [str(brew), "install", "cloudflared"],
            capture_output=True,
            text=True,
            timeout=900,
            check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "Error desconocido").strip()
            raise RuntimeError(f"No fue posible instalar cloudflared: {detail}")
        if not cls.installed():
            raise RuntimeError("Homebrew terminó, pero cloudflared no quedó disponible.")
        return str(cls.cloudflared_path())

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
    def _extract_public_url(cls) -> str:
        state_url = str(cls._load_state().get("public_url") or "").strip()
        if state_url and QUICK_TUNNEL_PATTERN.fullmatch(state_url):
            return state_url
        try:
            text = cls.log_file().read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        matches = QUICK_TUNNEL_PATTERN.findall(text)
        return matches[-1] if matches else ""

    @classmethod
    def _write_remote_server_environment(cls, provider: str = "cloudflare") -> Path:
        path = cls.server_environment_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "\n".join(
                [
                    "MAININ_ENV=production",
                    "MAININ_REMOTE_ACCESS=true",
                    f"MAININ_REMOTE_PROVIDER={str(provider or 'cloudflare').strip().lower()}",
                    "MAININ_REQUIRE_APPROVED_DEVICES=true",
                    "MAININ_LOGIN_RATE_LIMIT_ATTEMPTS=12",
                    "MAININ_LOGIN_RATE_LIMIT_WINDOW_SECONDS=900",
                    "MAININ_MAX_REQUEST_BYTES=26214400",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        try:
            path.chmod(0o600)
        except OSError:
            pass
        return path

    @classmethod
    def enable_remote_server_protection(
        cls,
        restart_api: bool = True,
        provider: str = "cloudflare",
    ) -> None:
        cls._write_remote_server_environment(provider=provider)
        if restart_api:
            LocalServerManager.stop(force=True)
            LocalServerManager.start(wait_seconds=20)

    @classmethod
    def disable_remote_server_protection(cls, restart_api: bool = True) -> None:
        try:
            cls.server_environment_file().unlink()
        except OSError:
            pass
        if restart_api:
            LocalServerManager.stop(force=True)
            LocalServerManager.start(wait_seconds=20)

    @classmethod
    def _remote_health(cls, public_url: str, timeout: float = 8.0) -> Dict[str, Any]:
        """Consulta la salud pública con fallback a curl.

        Algunos DNS domésticos tardan en propagar el hostname aleatorio de un
        Quick Tunnel. urllib puede devolver temporalmente EAI_NONAME aun cuando
        cloudflared ya registró el túnel. curl se usa como segunda ruta porque
        ofrece reintentos y diagnóstico más consistente en macOS.
        """
        health_url = f"{public_url.rstrip('/')}/api/v1/health"
        request = urllib.request.Request(
            health_url,
            headers={"User-Agent": "MAININ-Remote-Health/3.8.1"},
        )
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
                    "--connect-timeout",
                    str(max(3, int(timeout))),
                    "--max-time",
                    str(max(8, int(timeout) + 4)),
                    "--retry",
                    "2",
                    "--retry-delay",
                    "1",
                    "--retry-all-errors",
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
            raise RuntimeError(
                f"urllib: {first_error}; curl: {curl_error}"
            )

        raise RuntimeError(first_error or "La URL pública no respondió.")

    @classmethod
    def start_quick_tunnel(cls, wait_seconds: int = 180) -> RemoteAccessStatus:
        binary = cls.cloudflared_path()
        if binary is None:
            raise RuntimeError(
                "cloudflared no está instalado. Ejecute primero: "
                "bash scripts/instalar_cloudflared_macos.sh"
            )
        local_status = LocalServerManager.status()
        if not local_status.health:
            raise RuntimeError(
                "La API local no está disponible. Inicie el servidor antes de crear el túnel."
            )
        if str(local_status.database_backend).lower() != "postgresql":
            raise RuntimeError("El acceso remoto requiere PostgreSQL como base central.")

        cloudflare_dir = Path.home() / ".cloudflared"
        existing_configs = [
            path for path in (cloudflare_dir / "config.yml", cloudflare_dir / "config.yaml")
            if path.exists()
        ]
        if existing_configs:
            raise RuntimeError(
                "Quick Tunnel no puede iniciarse mientras exista una configuración "
                f"local de cloudflared: {existing_configs[0]}. Renómbrela temporalmente "
                "o configure un túnel administrado."
            )

        cls.stop_quick_tunnel(restore_local_server=False)
        cls.enable_remote_server_protection(restart_api=True)

        cls.data_dir().mkdir(parents=True, exist_ok=True)
        cls.log_file().write_text("", encoding="utf-8")
        log_handle = cls.log_file().open("a", encoding="utf-8")
        command = [
            str(binary),
            "tunnel",
            "--no-autoupdate",
            "--url",
            LOCAL_API_URL,
            "--metrics",
            f"127.0.0.1:{DEFAULT_METRICS_PORT}",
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
            mode="QUICK",
            public_url="",
            last_started_at=started_at,
            local_api_url=LOCAL_API_URL,
        )

        deadline = time.time() + max(90, wait_seconds)
        last_error = ""
        public_url = ""
        while time.time() < deadline:
            if process.poll() is not None:
                break
            detected_url = cls._extract_public_url()
            if detected_url:
                public_url = detected_url
                # Guardar la URL apenas aparece evita perder un túnel válido
                # mientras el DNS público termina de propagarse.
                cls._save_state(public_url=public_url)
                try:
                    health = cls._remote_health(public_url, timeout=10.0)
                    if str(health.get("status") or "").lower() == "ok":
                        return cls.status()
                except Exception as exc:
                    last_error = str(exc)
            time.sleep(1.5)

        if process.poll() is None and public_url:
            # El túnel existe, pero el hostname puede seguir propagándose. No se
            # destruye el proceso: verificar_acceso_remoto_macos.sh continuará
            # reintentando hasta que la URL responda.
            cls._save_state(public_url=public_url)
            return cls.status()

        cls.stop_quick_tunnel(restore_local_server=True)
        raise RuntimeError(
            "Cloudflare Tunnel no entregó una URL dentro del tiempo esperado. "
            f"Revise {cls.log_file()}. Detalle: {last_error or 'sin respuesta'}"
        )

    @classmethod
    def stop_quick_tunnel(cls, restore_local_server: bool = True) -> RemoteAccessStatus:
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
        cls._save_state(mode="OFF", public_url="")
        if restore_local_server and LocalServerManager.database_ready():
            try:
                cls.disable_remote_server_protection(restart_api=True)
            except Exception:
                pass
        return cls.status()

    @classmethod
    def configure_desktop_with_public_url(cls) -> str:
        status = cls.status()
        if not status.running or not status.public_url:
            raise RuntimeError("No existe un túnel remoto activo.")
        ConnectionConfigService.configure_remote(status.public_url, 20)
        return status.public_url

    @classmethod
    def configure_desktop_with_local_api(cls) -> str:
        ConnectionConfigService.configure_remote(LOCAL_API_URL, 8)
        return LOCAL_API_URL

    @classmethod
    def status(cls) -> RemoteAccessStatus:
        binary = cls.cloudflared_path()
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
        return RemoteAccessStatus(
            installed=binary is not None,
            running=running,
            pid=pid,
            mode=str(state.get("mode") or ("QUICK" if running else "OFF")),
            public_url=public_url,
            local_api_url=LOCAL_API_URL,
            device_approval_required=cls.server_environment_file().exists(),
            cloudflared_path=str(binary or ""),
            state_file=str(cls.state_file()),
            log_file=str(cls.log_file()),
            server_environment_file=str(cls.server_environment_file()),
            last_started_at=str(state.get("last_started_at") or ""),
            health=health,
            error=error,
        )
