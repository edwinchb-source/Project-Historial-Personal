from __future__ import annotations

import os
import platform
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from config.version import APP_NAME


def _bool_env(nombre: str, defecto: bool = False) -> bool:
    valor = os.environ.get(nombre)
    if valor is None:
        return defecto
    return valor.strip().lower() in {"1", "true", "si", "sí", "yes", "on"}


def _user_app_data_root() -> Path:
    override = os.environ.get("MAININ_SERVER_DATA_DIR", "").strip()
    if override:
        return Path(override).expanduser().resolve()

    sistema = platform.system().lower()
    home = Path.home()
    if sistema == "darwin":
        return home / "Library" / "Application Support" / APP_NAME / "server"
    if sistema == "windows":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else home / "AppData" / "Roaming"
        return base / APP_NAME / "server"
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else home / ".local" / "share"
    return base / "mainin-workforce-planner" / "server"


def _legacy_database_default() -> Path:
    override = os.environ.get("MAININ_LEGACY_SQLITE_PATH", "").strip()
    if override:
        return Path(override).expanduser().resolve()

    sistema = platform.system().lower()
    home = Path.home()
    candidatos = []

    # La base utilizada por la ejecución actual tiene prioridad. En desarrollo es la
    # base del proyecto; en una aplicación empaquetada es la base de Application Support.
    try:
        from services.runtime_paths import database_path

        candidatos.append(database_path())
    except Exception:
        pass

    if sistema == "darwin":
        candidatos.append(
            home / "Library" / "Application Support" / APP_NAME / "database" / "dbhistorial.db"
        )
    elif sistema == "windows":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else home / "AppData" / "Roaming"
        candidatos.append(base / APP_NAME / "database" / "dbhistorial.db")

    for ruta in candidatos:
        if ruta.exists():
            return ruta.resolve()
    return (candidatos[0] if candidatos else Path("database/dbhistorial.db")).resolve()


def _database_url_default(data_dir: Path) -> str:
    ruta = data_dir / "mainin_server.db"
    return f"sqlite:///{ruta.as_posix()}"


def _leer_o_crear_secreto(data_dir: Path) -> str:
    env = os.environ.get("MAININ_JWT_SECRET", "").strip()
    if env:
        return env

    data_dir.mkdir(parents=True, exist_ok=True)
    ruta = data_dir / "server_secret.key"
    if ruta.exists():
        secreto = ruta.read_text(encoding="utf-8").strip()
        if len(secreto) >= 32:
            return secreto

    secreto = secrets.token_urlsafe(48)
    ruta.write_text(secreto, encoding="utf-8")
    try:
        ruta.chmod(0o600)
    except OSError:
        pass
    return secreto


@dataclass(frozen=True)
class ServerSettings:
    environment: str
    host: str
    port: int
    database_url: str
    legacy_sqlite_path: Path
    jwt_secret: str
    access_token_minutes: int
    refresh_token_days: int
    require_approved_devices: bool
    remote_access_enabled: bool
    remote_provider: str
    login_rate_limit_attempts: int
    login_rate_limit_window_seconds: int
    max_request_bytes: int
    data_dir: Path

    @classmethod
    def load(cls, *, data_dir: Optional[Path] = None) -> "ServerSettings":
        root = (data_dir or _user_app_data_root()).expanduser().resolve()
        root.mkdir(parents=True, exist_ok=True)
        database_url = os.environ.get("MAININ_DATABASE_URL", "").strip() or _database_url_default(root)
        return cls(
            environment=os.environ.get("MAININ_ENV", "development").strip() or "development",
            host=os.environ.get("MAININ_SERVER_HOST", "127.0.0.1").strip() or "127.0.0.1",
            port=int(os.environ.get("MAININ_SERVER_PORT", "8765")),
            database_url=database_url,
            legacy_sqlite_path=_legacy_database_default(),
            jwt_secret=_leer_o_crear_secreto(root),
            access_token_minutes=max(5, int(os.environ.get("MAININ_ACCESS_TOKEN_MINUTES", "30"))),
            refresh_token_days=max(1, int(os.environ.get("MAININ_REFRESH_TOKEN_DAYS", "7"))),
            require_approved_devices=_bool_env("MAININ_REQUIRE_APPROVED_DEVICES", False),
            remote_access_enabled=_bool_env("MAININ_REMOTE_ACCESS", False),
            remote_provider=(os.environ.get("MAININ_REMOTE_PROVIDER", "").strip().lower() or "none"),
            login_rate_limit_attempts=max(3, int(os.environ.get("MAININ_LOGIN_RATE_LIMIT_ATTEMPTS", "12"))),
            login_rate_limit_window_seconds=max(60, int(os.environ.get("MAININ_LOGIN_RATE_LIMIT_WINDOW_SECONDS", "900"))),
            max_request_bytes=max(1048576, int(os.environ.get("MAININ_MAX_REQUEST_BYTES", "26214400"))),
            data_dir=root,
        )
