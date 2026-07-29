from __future__ import annotations

from typing import Any, Dict, Iterable, Type

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from server.models import (
    CentralClient,
    CentralContract,
    CentralMiningUnit,
    CentralPosition,
    CentralSpecialty,
)


class CatalogConflictError(ValueError):
    pass


class CatalogReferenceError(ValueError):
    pass


class CentralCatalogService:
    MODEL_MAP = {
        "clientes": CentralClient,
        "unidades": CentralMiningUnit,
        "contratos": CentralContract,
        "especialidades": CentralSpecialty,
        "cargos": CentralPosition,
    }

    PK_MAP = {
        "clientes": "id_client",
        "unidades": "id_unit",
        "contratos": "id_contract",
        "especialidades": "id_specialty",
        "cargos": "id_position",
    }

    @classmethod
    def list(cls, db: Session, catalog: str, query: str = "", include_inactive: bool = False):
        model = cls.MODEL_MAP[catalog]
        statement = select(model)
        if not include_inactive:
            statement = statement.where(model.status == "ACTIVO")
        search = str(query or "").strip()
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(model.code.ilike(pattern), model.name.ilike(pattern)))
        statement = statement.order_by(model.name)
        return [cls.serialize(catalog, row) for row in db.scalars(statement).all()]

    @classmethod
    def get(cls, db: Session, catalog: str, record_id: int):
        model = cls.MODEL_MAP[catalog]
        obj = db.get(model, int(record_id))
        return cls.serialize(catalog, obj) if obj else None

    @classmethod
    def create(cls, db: Session, catalog: str, data: Dict[str, Any]):
        cls._validate_references(db, catalog, data)
        model = cls.MODEL_MAP[catalog]
        obj = model(**cls._normalize(data))
        db.add(obj)
        try:
            db.flush()
        except IntegrityError as exc:
            raise CatalogConflictError("Código, nombre o identificador ya registrado.") from exc
        return cls.serialize(catalog, obj)

    @classmethod
    def update(cls, db: Session, catalog: str, record_id: int, data: Dict[str, Any]):
        model = cls.MODEL_MAP[catalog]
        pk_name = cls.PK_MAP[catalog]
        obj = db.scalar(
            select(model).where(getattr(model, pk_name) == int(record_id)).with_for_update()
        )
        if obj is None:
            return None
        cls._validate_references(db, catalog, data)
        for key, value in cls._normalize(data).items():
            setattr(obj, key, value)
        try:
            db.flush()
        except IntegrityError as exc:
            raise CatalogConflictError("Código, nombre o identificador ya registrado.") from exc
        return cls.serialize(catalog, obj)

    @staticmethod
    def _normalize(data: Dict[str, Any]) -> Dict[str, Any]:
        result = dict(data)
        if "code" in result:
            result["code"] = str(result["code"]).strip().upper()
        if "status" in result:
            result["status"] = str(result["status"]).strip().upper()
        for key, value in list(result.items()):
            if isinstance(value, str):
                result[key] = value.strip()
        return result

    @staticmethod
    def _validate_references(db: Session, catalog: str, data: Dict[str, Any]) -> None:
        if catalog in {"unidades", "contratos"}:
            client = db.get(CentralClient, int(data["id_client"]))
            if client is None:
                raise CatalogReferenceError("El cliente indicado no existe en la base central.")
        if catalog == "cargos":
            specialty = db.get(CentralSpecialty, int(data["id_specialty"]))
            if specialty is None:
                raise CatalogReferenceError("La especialidad indicada no existe en la base central.")

    @classmethod
    def serialize(cls, catalog: str, obj) -> Dict[str, Any]:
        if obj is None:
            return {}
        fields = {
            "clientes": ["id_client", "code", "name", "legal_name", "tax_id", "status", "created_at_legacy"],
            "unidades": ["id_unit", "id_client", "code", "name", "department", "province", "district", "status"],
            "contratos": ["id_contract", "id_client", "code", "name", "contract_type", "start_date", "end_date", "status"],
            "especialidades": ["id_specialty", "code", "name", "description", "status", "created_at_legacy"],
            "cargos": ["id_position", "id_specialty", "code", "name", "category", "description", "status", "created_at_legacy"],
        }[catalog]
        return {field: getattr(obj, field) for field in fields}
