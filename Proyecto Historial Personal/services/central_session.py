from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from services.api_client import ApiConnectionError, MaininApiClient
from services.connection_config import ConnectionConfig, ConnectionConfigService


class CentralSession:
    """Mantiene una única sesión API durante la ejecución del escritorio."""

    _client: Optional[MaininApiClient] = None
    _user: Optional[Dict[str, Any]] = None
    _health: Optional[Dict[str, Any]] = None
    _device_status: str = ""
    _connected_at: Optional[datetime] = None
    _last_error: str = ""

    @classmethod
    def login(cls, username: str, password: str) -> Dict[str, Any]:
        config = ConnectionConfigService.load()
        if not config.is_central:
            raise ApiConnectionError("El modo de conexión central no está activo.")

        client = MaininApiClient(config)
        health = client.health()
        response = client.login(username, password)
        user = dict(response.get("user") or {})
        if not user:
            raise ApiConnectionError("El servidor no devolvió los datos del usuario.")

        cls._client = client
        cls._user = user
        cls._health = health
        cls._device_status = str(response.get("device_status") or "")
        cls._connected_at = datetime.now()
        cls._last_error = ""
        return {
            **user,
            "origenSesion": "CENTRAL",
            "modoDatos": config.mode,
            "apiUrl": config.api_url,
            "codigoDispositivo": config.device_code,
            "estadoDispositivo": cls._device_status,
            "centralConectado": True,
        }

    @classmethod
    def active(cls) -> bool:
        return cls._client is not None and bool(cls._client.access_token)

    @classmethod
    def client(cls) -> MaininApiClient:
        if cls._client is None or not cls._client.access_token:
            raise ApiConnectionError(
                "No existe una sesión central activa. Cierre y vuelva a iniciar sesión."
            )
        return cls._client

    @classmethod
    def health(cls, refresh: bool = False) -> Dict[str, Any]:
        if refresh:
            try:
                cls._health = cls.client().health()
                cls._last_error = ""
            except Exception as error:
                cls._last_error = str(error)
                raise
        return dict(cls._health or {})

    @classmethod
    def user(cls) -> Dict[str, Any]:
        return dict(cls._user or {})

    @classmethod
    def device_status(cls) -> str:
        return cls._device_status

    @classmethod
    def last_error(cls) -> str:
        return cls._last_error

    @classmethod
    def mark_error(cls, error: Exception) -> None:
        cls._last_error = str(error)

    @classmethod
    def logout(cls) -> None:
        client = cls._client
        try:
            if client is not None:
                client.logout()
        except Exception:
            pass
        cls._client = None
        cls._user = None
        cls._health = None
        cls._device_status = ""
        cls._connected_at = None
        cls._last_error = ""

    @classmethod
    def status(cls) -> Dict[str, Any]:
        config = ConnectionConfigService.load()
        return {
            "active": cls.active(),
            "mode": config.mode,
            "mode_display": config.display_mode,
            "api_url": config.api_url,
            "device_code": config.device_code,
            "device_status": cls._device_status,
            "connected_at": (
                cls._connected_at.isoformat(timespec="seconds")
                if cls._connected_at
                else ""
            ),
            "last_error": cls._last_error,
            "health": dict(cls._health or {}),
        }

    @classmethod
    def install_test_client(
        cls,
        client: MaininApiClient,
        user: Optional[Dict[str, Any]] = None,
        health: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Inyección controlada para pruebas unitarias; no se usa en producción."""
        cls._client = client
        cls._user = dict(user or {})
        cls._health = dict(health or {})
        cls._device_status = "AUTORIZADO"
        cls._connected_at = datetime.now()
        cls._last_error = ""
