from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, Iterable, Optional

from services.api_client import ApiConnectionError
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService


class CentralModeError(RuntimeError):
    pass


class CentralReadOnlyError(CentralModeError):
    pass


class CatalogoCentralGateway:
    """Adapta respuestas JSON de la API a las tuplas usadas por las vistas existentes."""

    @staticmethod
    def config():
        return ConnectionConfigService.load()

    @classmethod
    def is_central(cls) -> bool:
        return cls.config().is_central

    @classmethod
    def is_test(cls) -> bool:
        return cls.config().is_test

    @classmethod
    def can_write(cls) -> bool:
        return cls.config().allows_central_writes

    @classmethod
    def require_central(cls) -> None:
        if not cls.is_central():
            raise CentralModeError("La conexión central no está activa.")

    @classmethod
    def require_write(cls) -> None:
        cls.require_central()
        if not cls.can_write():
            raise CentralReadOnlyError(
                "El modo PRUEBA CENTRAL es solo lectura. "
                "Cambie a REMOTE únicamente después de validar el servidor y la migración."
            )

    @staticmethod
    def _client():
        try:
            return CentralSession.client()
        except ApiConnectionError as error:
            CentralSession.mark_error(error)
            raise CentralModeError(str(error)) from error

    @classmethod
    def _execute(cls, operation):
        try:
            return operation()
        except ApiConnectionError as error:
            CentralSession.mark_error(error)
            raise CentralModeError(
                "La operación central no pudo completarse. "
                "No se realizó ningún cambio en SQLite local.\n\n"
                f"Detalle: {error}"
            ) from error

    @classmethod
    def list_raw(cls, catalog: str, query: str = "") -> list[Dict[str, Any]]:
        cls.require_central()
        return cls._execute(
            lambda: cls._client().list_catalog(
                catalog,
                query=query,
                include_inactive=True,
            )
        )

    @classmethod
    def get_raw(cls, catalog: str, record_id: int) -> Dict[str, Any]:
        cls.require_central()
        return cls._execute(lambda: cls._client().get_catalog(catalog, int(record_id)))

    @classmethod
    def create_raw(cls, catalog: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        cls.require_write()
        return cls._execute(lambda: cls._client().create_catalog(catalog, payload))

    @classmethod
    def update_raw(
        cls,
        catalog: str,
        record_id: int,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_catalog(catalog, int(record_id), payload)
        )

    @staticmethod
    def _fecha(value: Any) -> Any:
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return value or ""

    @classmethod
    def clientes(cls, query: str = ""):
        return [cls._cliente_tuple(row) for row in cls.list_raw("clientes", query)]

    @classmethod
    def cliente(cls, record_id: int):
        row = cls.get_raw("clientes", record_id)
        return cls._cliente_tuple(row) if row else None

    @staticmethod
    def _cliente_tuple(row: Dict[str, Any]):
        return (
            int(row["id_client"]),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("legal_name") or ""),
            str(row.get("tax_id") or ""),
            str(row.get("status") or "ACTIVO"),
            CatalogoCentralGateway._fecha(row.get("created_at_legacy")),
        )

    @classmethod
    def cliente_por_codigo(cls, code: str):
        return cls._find_code(cls.list_raw("clientes", code), code, cls._cliente_tuple)

    @classmethod
    def unidades(cls, query: str = ""):
        rows = cls.list_raw("unidades", query)
        clients = cls._clients_map()
        return [cls._unidad_list_tuple(row, clients) for row in rows]

    @classmethod
    def unidad(cls, record_id: int):
        row = cls.get_raw("unidades", record_id)
        return cls._unidad_detail_tuple(row) if row else None

    @staticmethod
    def _unidad_list_tuple(row: Dict[str, Any], clients: Dict[int, str]):
        id_client = int(row.get("id_client") or 0)
        return (
            int(row["id_unit"]),
            clients.get(id_client, f"Cliente #{id_client}"),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("department") or ""),
            str(row.get("province") or ""),
            str(row.get("district") or ""),
            str(row.get("status") or "ACTIVO"),
        )

    @staticmethod
    def _unidad_detail_tuple(row: Dict[str, Any]):
        return (
            int(row["id_unit"]),
            int(row["id_client"]),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("department") or ""),
            str(row.get("province") or ""),
            str(row.get("district") or ""),
            str(row.get("status") or "ACTIVO"),
        )

    @classmethod
    def unidad_por_codigo(cls, code: str):
        return cls._find_code(
            cls.list_raw("unidades", code),
            code,
            cls._unidad_detail_tuple,
        )

    @classmethod
    def contratos(cls, query: str = ""):
        rows = cls.list_raw("contratos", query)
        clients = cls._clients_map()
        return [cls._contrato_list_tuple(row, clients) for row in rows]

    @classmethod
    def contrato(cls, record_id: int):
        row = cls.get_raw("contratos", record_id)
        return cls._contrato_detail_tuple(row) if row else None

    @staticmethod
    def _contrato_list_tuple(row: Dict[str, Any], clients: Dict[int, str]):
        id_client = int(row.get("id_client") or 0)
        return (
            int(row["id_contract"]),
            clients.get(id_client, f"Cliente #{id_client}"),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("contract_type") or ""),
            CatalogoCentralGateway._fecha(row.get("start_date")),
            CatalogoCentralGateway._fecha(row.get("end_date")),
            str(row.get("status") or "ACTIVO"),
        )

    @staticmethod
    def _contrato_detail_tuple(row: Dict[str, Any]):
        return (
            int(row["id_contract"]),
            int(row["id_client"]),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("contract_type") or ""),
            CatalogoCentralGateway._fecha(row.get("start_date")),
            CatalogoCentralGateway._fecha(row.get("end_date")),
            str(row.get("status") or "ACTIVO"),
        )

    @classmethod
    def contrato_por_codigo(cls, code: str):
        return cls._find_code(
            cls.list_raw("contratos", code),
            code,
            cls._contrato_detail_tuple,
        )

    @classmethod
    def especialidades(cls, query: str = ""):
        return [
            cls._especialidad_tuple(row)
            for row in cls.list_raw("especialidades", query)
        ]

    @classmethod
    def especialidad(cls, record_id: int):
        row = cls.get_raw("especialidades", record_id)
        return cls._especialidad_tuple(row) if row else None

    @staticmethod
    def _especialidad_tuple(row: Dict[str, Any]):
        return (
            int(row["id_specialty"]),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("description") or ""),
            str(row.get("status") or "ACTIVO"),
            CatalogoCentralGateway._fecha(row.get("created_at_legacy")),
        )

    @classmethod
    def especialidad_por_codigo(cls, code: str):
        return cls._find_code(
            cls.list_raw("especialidades", code),
            code,
            cls._especialidad_tuple,
        )

    @classmethod
    def cargos(cls, query: str = ""):
        return [cls._cargo_tuple(row) for row in cls.list_raw("cargos", query)]

    @classmethod
    def cargo(cls, record_id: int):
        row = cls.get_raw("cargos", record_id)
        return cls._cargo_tuple(row) if row else None

    @staticmethod
    def _cargo_tuple(row: Dict[str, Any]):
        return (
            int(row["id_position"]),
            int(row["id_specialty"]),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("category") or ""),
            str(row.get("description") or ""),
            str(row.get("status") or "ACTIVO"),
            CatalogoCentralGateway._fecha(row.get("created_at_legacy")),
        )

    @classmethod
    def cargo_por_codigo(cls, code: str):
        return cls._find_code(
            cls.list_raw("cargos", code),
            code,
            cls._cargo_tuple,
        )

    @classmethod
    def _clients_map(cls) -> Dict[int, str]:
        result: Dict[int, str] = {}
        for row in cls.list_raw("clientes"):
            result[int(row["id_client"])] = (
                f"{row.get('code') or ''} - {row.get('name') or ''}".strip(" -")
            )
        return result

    @staticmethod
    def _find_code(
        rows: Iterable[Dict[str, Any]],
        code: str,
        mapper,
    ):
        target = str(code or "").strip().casefold()
        for row in rows:
            if str(row.get("code") or "").strip().casefold() == target:
                return mapper(row)
        return None
