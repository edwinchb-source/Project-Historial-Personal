from __future__ import annotations

import json
import platform
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

from config.version import API_APP_VERSION
from services.runtime_paths import data_root


MODO_LOCAL = "LOCAL"
MODO_PRUEBA_CENTRAL = "PRUEBA_CENTRAL"
MODO_REMOTO = "REMOTE"
MODOS_VALIDOS = {MODO_LOCAL, MODO_PRUEBA_CENTRAL, MODO_REMOTO}


@dataclass
class ConnectionConfig:
    mode: str = MODO_LOCAL
    api_url: str = "http://127.0.0.1:8765"
    timeout_seconds: int = 8
    device_code: str = ""
    device_name: str = ""
    operating_system: str = ""
    app_version: str = API_APP_VERSION

    @property
    def is_local(self) -> bool:
        return self.mode.upper() == MODO_LOCAL

    @property
    def is_test(self) -> bool:
        return self.mode.upper() == MODO_PRUEBA_CENTRAL

    @property
    def is_remote(self) -> bool:
        return self.mode.upper() == MODO_REMOTO

    @property
    def is_central(self) -> bool:
        return self.mode.upper() in {MODO_PRUEBA_CENTRAL, MODO_REMOTO}

    @property
    def allows_central_reads(self) -> bool:
        return self.is_central

    @property
    def allows_central_writes(self) -> bool:
        return self.is_remote

    @property
    def display_mode(self) -> str:
        if self.is_test:
            return "PRUEBA CENTRAL"
        if self.is_remote:
            return "REMOTO"
        return "LOCAL"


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

    @staticmethod
    def _current_device_name() -> str:
        return platform.node() or "Equipo sin nombre"

    @staticmethod
    def _current_operating_system() -> str:
        return platform.platform()

    @classmethod
    def _identity_matches_current_device(cls, config: ConnectionConfig) -> bool:
        """¿El código de dispositivo guardado pertenece a este equipo?

        El servidor autoriza dispositivo por dispositivo. Si un
        conexion_central.json se copia a otra computadora —al clonar una
        instalación o al restaurar un respaldo en otra máquina— el código
        viajaría con el archivo y dos equipos distintos quedarían operando
        bajo una sola identidad aprobada, que es justo lo que el registro de
        dispositivos busca impedir.

        Se compara el nombre del equipo y no la cadena completa del sistema
        operativo: platform.platform() cambia con cada actualización menor de
        macOS o Windows, y usarla obligaría a volver a aprobar el dispositivo
        después de cada parche del sistema.
        """

        guardado = str(config.device_name or "").strip()
        if not guardado:
            # Configuración anterior al registro de identidad: no hay nada que
            # contradiga a este equipo, así que se conserva el código.
            return True
        return guardado == cls._current_device_name()

    @classmethod
    def default(cls) -> ConnectionConfig:
        return ConnectionConfig(
            device_code=cls._device_code(),
            device_name=cls._current_device_name(),
            operating_system=cls._current_operating_system(),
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
            config = ConnectionConfig(
                **{
                    key: value
                    for key, value in data.items()
                    if key in ConnectionConfig.__dataclass_fields__
                }
            )
        except (OSError, ValueError, TypeError):
            config = cls.default()

        config.mode = str(config.mode or MODO_LOCAL).strip().upper()
        if config.mode not in MODOS_VALIDOS:
            config.mode = MODO_LOCAL
        # Una identidad heredada de otra computadora se descarta y se genera
        # una nueva, que el servidor tendrá que aprobar por separado.
        if not config.device_code or not cls._identity_matches_current_device(config):
            config.device_code = cls._device_code()

        # El nombre y el sistema operativo describen al equipo que está
        # ejecutando la aplicación, así que siempre reflejan el estado actual.
        config.device_name = cls._current_device_name()
        config.operating_system = cls._current_operating_system()
        config.api_url = cls.normalize_url(config.api_url)
        config.app_version = API_APP_VERSION
        cls.save(config)
        return config

    @classmethod
    def save(cls, config: ConnectionConfig) -> Path:
        config.mode = str(config.mode or MODO_LOCAL).upper().strip()
        if config.mode not in MODOS_VALIDOS:
            raise ValueError(
                "El modo debe ser LOCAL, PRUEBA_CENTRAL o REMOTE."
            )
        config.api_url = cls.normalize_url(config.api_url)
        config.timeout_seconds = max(2, min(int(config.timeout_seconds), 60))
        config.app_version = API_APP_VERSION
        ruta = cls.config_path()
        ruta.write_text(
            json.dumps(asdict(config), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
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
    def configure_test(
        cls,
        api_url: str,
        timeout_seconds: int = 8,
    ) -> ConnectionConfig:
        config = cls.load()
        config.mode = MODO_PRUEBA_CENTRAL
        config.api_url = cls.normalize_url(api_url)
        config.timeout_seconds = timeout_seconds
        config.app_version = API_APP_VERSION
        cls.save(config)
        return config

    @classmethod
    def configure_remote(
        cls,
        api_url: str,
        timeout_seconds: int = 8,
    ) -> ConnectionConfig:
        config = cls.load()
        config.mode = MODO_REMOTO
        config.api_url = cls.normalize_url(api_url)
        config.timeout_seconds = timeout_seconds
        config.app_version = API_APP_VERSION
        cls.save(config)
        return config

    @classmethod
    def configure_local(cls) -> ConnectionConfig:
        config = cls.load()
        config.mode = MODO_LOCAL
        config.app_version = API_APP_VERSION
        cls.save(config)
        return config

    @classmethod
    def configure(
        cls,
        mode: str,
        api_url: str,
        timeout_seconds: int = 8,
    ) -> ConnectionConfig:
        normalized = str(mode or MODO_LOCAL).strip().upper()
        if normalized == MODO_LOCAL:
            return cls.configure_local()
        if normalized == MODO_PRUEBA_CENTRAL:
            return cls.configure_test(api_url, timeout_seconds)
        if normalized == MODO_REMOTO:
            return cls.configure_remote(api_url, timeout_seconds)
        raise ValueError("Modo de conexión no válido.")
