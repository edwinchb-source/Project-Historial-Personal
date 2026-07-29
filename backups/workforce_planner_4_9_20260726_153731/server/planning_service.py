from __future__ import annotations

from datetime import datetime, timezone
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.models import CentralWorkforcePlan, CentralWorkforcePlanVersion


ALLOWED_TRANSITIONS = {
    "BORRADOR": {"EN REVISION", "CANCELADO"},
    "EN REVISION": {"BORRADOR", "APROBADO", "CANCELADO"},
    "APROBADO": {"EJECUTADO", "CANCELADO"},
    "EJECUTADO": set(),
    "CANCELADO": set(),
}


class PlanningError(ValueError):
    pass


class CentralPlanningService:
    @staticmethod
    def _summary(row: CentralWorkforcePlan) -> dict:
        return {
            "id_plan": row.id_plan, "code": row.code, "name": row.name,
            "status": row.status, "observations": row.observations,
            "current_version": row.current_version, "created_by": row.created_by,
            "updated_by": row.updated_by, "approved_by": row.approved_by,
            "created_at": row.created_at, "updated_at": row.updated_at,
            "approved_at": row.approved_at,
        }

    @classmethod
    def list(cls, db: Session) -> list[dict]:
        rows = db.scalars(select(CentralWorkforcePlan).order_by(CentralWorkforcePlan.updated_at.desc())).all()
        return [cls._summary(row) for row in rows]

    @classmethod
    def get(cls, db: Session, plan_id: int) -> dict:
        row = db.get(CentralWorkforcePlan, plan_id)
        if not row:
            raise PlanningError("La planificación no existe.")
        version = db.scalar(select(CentralWorkforcePlanVersion).where(
            CentralWorkforcePlanVersion.id_plan == plan_id,
            CentralWorkforcePlanVersion.version_number == row.current_version,
        ))
        result = cls._summary(row)
        result["snapshot"] = json.loads(version.snapshot_json) if version else {}
        return result

    @classmethod
    def create(cls, db: Session, data: dict, username: str) -> dict:
        code = str(data["code"]).strip().upper()
        if db.scalar(select(CentralWorkforcePlan).where(CentralWorkforcePlan.code == code)):
            raise PlanningError("Ya existe una planificación con ese código.")
        now = datetime.now(timezone.utc)
        row = CentralWorkforcePlan(
            code=code, name=str(data["name"]).strip(), observations=data.get("observations", ""),
            created_by=username, updated_by=username, created_at=now, updated_at=now,
        )
        db.add(row); db.flush()
        db.add(CentralWorkforcePlanVersion(
            id_plan=row.id_plan, version_number=1,
            snapshot_json=json.dumps(data["snapshot"], ensure_ascii=False),
            change_note=data.get("change_note", "") or "Creación del plan",
            created_by=username,
        ))
        db.flush()
        return cls.get(db, row.id_plan)

    @classmethod
    def update(cls, db: Session, plan_id: int, data: dict, username: str) -> dict:
        row = db.get(CentralWorkforcePlan, plan_id)
        if not row:
            raise PlanningError("La planificación no existe.")
        if row.status in {"APROBADO", "EJECUTADO", "CANCELADO"}:
            raise PlanningError("El plan está bloqueado por su estado y no admite modificaciones.")
        duplicate = db.scalar(select(CentralWorkforcePlan).where(
            CentralWorkforcePlan.code == str(data["code"]).strip().upper(),
            CentralWorkforcePlan.id_plan != plan_id,
        ))
        if duplicate:
            raise PlanningError("Ya existe una planificación con ese código.")
        row.code = str(data["code"]).strip().upper()
        row.name = str(data["name"]).strip()
        row.observations = data.get("observations", "")
        row.current_version += 1
        row.updated_by = username
        row.updated_at = datetime.now(timezone.utc)
        db.add(CentralWorkforcePlanVersion(
            id_plan=plan_id, version_number=row.current_version,
            snapshot_json=json.dumps(data["snapshot"], ensure_ascii=False),
            change_note=data.get("change_note", "") or "Actualización de distribución",
            created_by=username,
        ))
        db.flush()
        return cls.get(db, plan_id)

    @classmethod
    def versions(cls, db: Session, plan_id: int) -> list[dict]:
        if not db.get(CentralWorkforcePlan, plan_id):
            raise PlanningError("La planificación no existe.")
        rows = db.scalars(select(CentralWorkforcePlanVersion).where(
            CentralWorkforcePlanVersion.id_plan == plan_id
        ).order_by(CentralWorkforcePlanVersion.version_number.desc())).all()
        return [{"id_version": r.id_version, "version_number": r.version_number,
                 "change_note": r.change_note, "created_by": r.created_by,
                 "created_at": r.created_at} for r in rows]

    @classmethod
    def change_status(cls, db: Session, plan_id: int, new_status: str, username: str) -> dict:
        row = db.get(CentralWorkforcePlan, plan_id)
        if not row:
            raise PlanningError("La planificación no existe.")
        if new_status == row.status:
            return cls.get(db, plan_id)
        if new_status not in ALLOWED_TRANSITIONS.get(row.status, set()):
            raise PlanningError(f"No se permite cambiar de {row.status} a {new_status}.")
        row.status = new_status
        row.updated_by = username
        row.updated_at = datetime.now(timezone.utc)
        if new_status == "APROBADO":
            row.approved_by = username
            row.approved_at = row.updated_at
        return cls.get(db, plan_id)
