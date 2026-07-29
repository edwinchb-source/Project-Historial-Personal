from __future__ import annotations

from typing import Any, Dict

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from server.models import CentralEquipment, CentralTechnicalActivity


class TechnicalCatalogConflictError(ValueError):
    pass


class CentralTechnicalCatalogService:
    @staticmethod
    def _clean(data: Dict[str, Any]) -> Dict[str, Any]:
        values = dict(data)
        for key, value in list(values.items()):
            if isinstance(value, str):
                values[key] = value.strip()
        if "code" in values:
            values["code"] = str(values["code"] or "").strip().upper()
        if "status" in values:
            values["status"] = str(values["status"] or "ACTIVO").strip().upper()
        if "criticality" in values:
            values["criticality"] = str(values["criticality"] or "NO APLICA").strip().upper()
        return values

    @staticmethod
    def _flush(db: Session, message: str) -> None:
        try:
            db.flush()
        except IntegrityError as exc:
            raise TechnicalCatalogConflictError(message) from exc

    @classmethod
    def list_equipment(cls, db: Session, query: str = "", include_inactive: bool = False):
        statement = select(CentralEquipment)
        if not include_inactive:
            statement = statement.where(CentralEquipment.status == "ACTIVO")
        search = str(query or "").strip()
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(
                CentralEquipment.code.ilike(pattern),
                CentralEquipment.name.ilike(pattern),
                CentralEquipment.equipment_type.ilike(pattern),
                CentralEquipment.manufacturer.ilike(pattern),
                CentralEquipment.model.ilike(pattern),
                CentralEquipment.description.ilike(pattern),
            ))
        rows = db.scalars(statement.order_by(CentralEquipment.status.desc(), CentralEquipment.name)).all()
        return [cls.serialize_equipment(row) for row in rows]

    @classmethod
    def get_equipment(cls, db: Session, record_id: int):
        row = db.get(CentralEquipment, int(record_id))
        return cls.serialize_equipment(row) if row else None

    @classmethod
    def create_equipment(cls, db: Session, data: Dict[str, Any]):
        obj = CentralEquipment(**cls._clean(data))
        db.add(obj)
        cls._flush(db, "El código o nombre del equipo ya existe.")
        return cls.serialize_equipment(obj)

    @classmethod
    def update_equipment(cls, db: Session, record_id: int, data: Dict[str, Any]):
        obj = db.scalar(
            select(CentralEquipment)
            .where(CentralEquipment.id_equipment == int(record_id))
            .with_for_update()
        )
        if obj is None:
            return None
        for key, value in cls._clean(data).items():
            setattr(obj, key, value)
        cls._flush(db, "El código o nombre del equipo ya existe.")
        return cls.serialize_equipment(obj)

    @staticmethod
    def serialize_equipment(row: CentralEquipment):
        return {
            "id_equipment": row.id_equipment,
            "code": row.code,
            "name": row.name,
            "equipment_type": row.equipment_type,
            "manufacturer": row.manufacturer,
            "model": row.model,
            "description": row.description,
            "status": row.status,
            "created_at_legacy": row.created_at_legacy,
        }

    @classmethod
    def list_activities(cls, db: Session, query: str = "", include_inactive: bool = False):
        statement = select(CentralTechnicalActivity)
        if not include_inactive:
            statement = statement.where(CentralTechnicalActivity.status == "ACTIVO")
        search = str(query or "").strip()
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(
                CentralTechnicalActivity.code.ilike(pattern),
                CentralTechnicalActivity.name.ilike(pattern),
                CentralTechnicalActivity.activity_type.ilike(pattern),
                CentralTechnicalActivity.criticality.ilike(pattern),
                CentralTechnicalActivity.description.ilike(pattern),
            ))
        rows = db.scalars(
            statement.order_by(CentralTechnicalActivity.status.desc(), CentralTechnicalActivity.name)
        ).all()
        return [cls.serialize_activity(row) for row in rows]

    @classmethod
    def get_activity(cls, db: Session, record_id: int):
        row = db.get(CentralTechnicalActivity, int(record_id))
        return cls.serialize_activity(row) if row else None

    @classmethod
    def create_activity(cls, db: Session, data: Dict[str, Any]):
        obj = CentralTechnicalActivity(**cls._clean(data))
        db.add(obj)
        cls._flush(db, "El código o nombre de la actividad ya existe.")
        return cls.serialize_activity(obj)

    @classmethod
    def update_activity(cls, db: Session, record_id: int, data: Dict[str, Any]):
        obj = db.scalar(
            select(CentralTechnicalActivity)
            .where(CentralTechnicalActivity.id_activity == int(record_id))
            .with_for_update()
        )
        if obj is None:
            return None
        for key, value in cls._clean(data).items():
            setattr(obj, key, value)
        cls._flush(db, "El código o nombre de la actividad ya existe.")
        return cls.serialize_activity(obj)

    @staticmethod
    def serialize_activity(row: CentralTechnicalActivity):
        return {
            "id_activity": row.id_activity,
            "code": row.code,
            "name": row.name,
            "activity_type": row.activity_type,
            "criticality": row.criticality,
            "description": row.description,
            "status": row.status,
            "created_at_legacy": row.created_at_legacy,
        }
