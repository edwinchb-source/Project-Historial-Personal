from __future__ import annotations

import json
import platform
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

from config.version import DISPLAY_VERSION
from services.runtime_paths import data_root


@dataclass
class ConnectionConfig:
    mode: str = "LOCAL"
    api_url: str = "http://127.0.0.1:8765"
    timeout_seconds: int = 8
    device_code: str = ""
    device_name: str = ""
    operating_system: str = ""
    app_version: str = DISPLAY_VERSION

    @property
    def is_remote(self) -> bool:
        return self.mode.upper() == "REMOTE"


class ConnectionConfigService:
    @staticmethod
    def config_dir() -> Path:
        ruta = data_root() / "config"
        ruta.mkdir(parents=True, exist_ok=True)
        return ruta

    @classmethod
    def config_path(cls) -> Path:
        return cls.config_dir() / "conexion_central.json"

    @staticmethod
    def _device_code() -> str:
        return f"MAININ-{uuid.uuid4().hex.upper()}"

    @classmethod
    def default(cls) -> ConnectionConfig:
        return ConnectionConfig(
            device_code=cls._device_code(),
            device_name=platform.node() or "Equipo sin nombre",
            operating_system=platform.platform(),
        )

    @classmethod
    def load(cls) -> ConnectionConfig:
        ruta = cls.config_path()
        if not ruta.exists():
            config = cls.default()
            cls.save(config)
            return config
        try:
            data = json.loads(ruta.read_text(encoding="utf-8"))
            config = ConnectionConfig(**{k: v for k, v in data.items() if k in ConnectionConfig.__dataclass_fields__})
        except (OSError, ValueError, TypeError):
            config = cls.default()
        if not config.device_code:
            config.device_code = cls._device_code()
        if not config.device_name:
            config.device_name = platform.node() or "Equipo sin nombre"
        if not config.operating_system:
            config.operating_system = platform.platform()
        config.api_url = cls.normalize_url(config.api_url)
        cls.save(config)
        return config

    @classmethod
    def save(cls, config: ConnectionConfig) -> Path:
        config.mode = config.mode.upper().strip() or "LOCAL"
        if config.mode not in {"LOCAL", "REMOTE"}:
            raise ValueError("El modo debe ser LOCAL o REMOTE.")
        config.api_url = cls.normalize_url(config.api_url)
        config.timeout_seconds = max(2, min(int(config.timeout_seconds), 60))
        ruta = cls.config_path()
        ruta.write_text(json.dumps(asdict(config), ensure_ascii=False, indent=2), encoding="utf-8")
        return ruta

    @staticmethod
    def normalize_url(url: str) -> str:
        texto = str(url or "").strip().rstrip("/")
        if not texto:
            return "http://127.0.0.1:8765"
        if not texto.startswith(("http://", "https://")):
            texto = "https://" + texto
        return texto

    @classmethod
    def configure_remote(cls, api_url: str, timeout_seconds: int = 8) -> ConnectionConfig:
        config = cls.load()
        config.mode = "REMOTE"
        config.api_url = cls.normalize_url(api_url)
        config.timeout_seconds = timeout_seconds
        config.app_version = DISPLAY_VERSION
        cls.save(config)
        return config

    @classmethod
    def configure_local(cls) -> ConnectionConfig:
        config = cls.load()
        config.mode = "LOCAL"
        cls.save(config)
        return config
