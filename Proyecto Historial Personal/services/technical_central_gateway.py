from __future__ import annotations

from typing import Any, Dict

from services.api_client import ApiConnectionError
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService
from services.workforce_central_gateway import (
    CentralWorkforceModeError,
    CentralWorkforceReadOnlyError,
)


class TechnicalCentralGateway:
    """Adaptador del catálogo técnico central a las tuplas de la GUI."""

    @staticmethod
    def config():
        return ConnectionConfigService.load()

    @classmethod
    def is_central(cls) -> bool:
        return cls.config().is_central

    @classmethod
    def require_central(cls):
        if not cls.is_central():
            raise CentralWorkforceModeError("La conexión central no está activa.")

    @classmethod
    def require_write(cls):
        cls.require_central()
        if not cls.config().allows_central_writes:
            raise CentralWorkforceReadOnlyError(
                "PRUEBA CENTRAL funciona en modo de solo lectura. "
                "No se realizó ningún cambio en PostgreSQL ni en SQLite."
            )

    @staticmethod
    def _client():
        try:
            return CentralSession.client()
        except ApiConnectionError as error:
            CentralSession.mark_error(error)
            raise CentralWorkforceModeError(str(error)) from error

    @classmethod
    def _execute(cls, operation):
        try:
            return operation()
        except ApiConnectionError as error:
            CentralSession.mark_error(error)
            raise CentralWorkforceModeError(
                "La operación del catálogo técnico central no pudo completarse. "
                "SQLite local no fue abierto.\n\n"
                f"Detalle: {error}"
            ) from error

    @classmethod
    def equipment_raw(cls, query: str = "") -> list[Dict[str, Any]]:
        cls.require_central()
        return cls._execute(
            lambda: cls._client().list_technical_equipment(
                query=query,
                include_inactive=True,
            )
        )

    @classmethod
    def equipment(cls, query: str = "", only_active: bool = False):
        rows = cls.equipment_raw(query)
        if only_active:
            rows = [
                row for row in rows
                if str(row.get("status") or "ACTIVO").upper() == "ACTIVO"
            ]
        return [cls._equipment_tuple(row) for row in rows]

    @classmethod
    def equipment_item(cls, record_id: int):
        cls.require_central()
        row = cls._execute(lambda: cls._client().get_technical_equipment(int(record_id)))
        return cls._equipment_tuple(row) if row else None

    @staticmethod
    def _equipment_tuple(row: Dict[str, Any]):
        return (
            int(row["id_equipment"]),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("equipment_type") or ""),
            str(row.get("manufacturer") or ""),
            str(row.get("model") or ""),
            str(row.get("description") or ""),
            str(row.get("status") or "ACTIVO"),
            str(row.get("created_at_legacy") or ""),
        )

    @classmethod
    def create_equipment(cls, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(lambda: cls._client().create_technical_equipment(payload))

    @classmethod
    def update_equipment(cls, record_id: int, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_technical_equipment(int(record_id), payload)
        )

    @classmethod
    def activities_raw(cls, query: str = "") -> list[Dict[str, Any]]:
        cls.require_central()
        return cls._execute(
            lambda: cls._client().list_technical_activities(
                query=query,
                include_inactive=True,
            )
        )

    @classmethod
    def activities(cls, query: str = "", only_active: bool = False):
        rows = cls.activities_raw(query)
        if only_active:
            rows = [
                row for row in rows
                if str(row.get("status") or "ACTIVO").upper() == "ACTIVO"
            ]
        return [cls._activity_tuple(row) for row in rows]

    @classmethod
    def activity(cls, record_id: int):
        cls.require_central()
        row = cls._execute(lambda: cls._client().get_technical_activity(int(record_id)))
        return cls._activity_tuple(row) if row else None

    @staticmethod
    def _activity_tuple(row: Dict[str, Any]):
        return (
            int(row["id_activity"]),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("activity_type") or ""),
            str(row.get("criticality") or "NO APLICA"),
            str(row.get("description") or ""),
            str(row.get("status") or "ACTIVO"),
            str(row.get("created_at_legacy") or ""),
        )

    @classmethod
    def create_activity(cls, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(lambda: cls._client().create_technical_activity(payload))

    @classmethod
    def update_activity(cls, record_id: int, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_technical_activity(int(record_id), payload)
        )
