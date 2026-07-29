from __future__ import annotations

from datetime import date, datetime, timezone
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.models import (
    CentralCollaborator,
    CentralCollaboratorAvailability,
    CentralCollaboratorEnablement,
    CentralMiningUnit,
    CentralWorkforcePlan,
    CentralWorkforcePlanVersion,
)


class EnablementError(ValueError):
    pass


def _date(value: str, label: str, required: bool = False) -> date | None:
    text = str(value or "").strip()
    if not text and not required:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise EnablementError(f"{label} debe tener formato AAAA-MM-DD.") from exc


def _collaborator_name(row: CentralCollaborator) -> str:
    return " ".join(filter(None, (row.first_names, row.paternal_last_name, row.maternal_last_name)))


class CentralEnablementService:
    @staticmethod
    def _validate_refs(db: Session, collaborator_id: int, unit_id: int | None = None):
        collaborator = db.get(CentralCollaborator, collaborator_id)
        if not collaborator:
            raise EnablementError("El colaborador no existe.")
        if unit_id and not db.get(CentralMiningUnit, unit_id):
            raise EnablementError("La unidad minera no existe.")
        return collaborator

    @staticmethod
    def _enablement_dict(db: Session, row: CentralCollaboratorEnablement) -> dict:
        person = db.get(CentralCollaborator, row.id_collaborator)
        unit = db.get(CentralMiningUnit, row.id_unit) if row.id_unit else None
        return {
            "id_enablement": row.id_enablement, "id_collaborator": row.id_collaborator,
            "collaborator": _collaborator_name(person), "dni": person.dni,
            "enablement_type": row.enablement_type, "id_unit": row.id_unit,
            "unit": unit.name if unit else "", "document_number": row.document_number,
            "issue_date": row.issue_date, "expiry_date": row.expiry_date,
            "status": row.status, "observations": row.observations,
            "created_by": row.created_by, "updated_by": row.updated_by,
            "updated_at": row.updated_at,
        }

    @classmethod
    def list_enablements(cls, db: Session, collaborator_id: int | None = None) -> list[dict]:
        stmt = select(CentralCollaboratorEnablement)
        if collaborator_id:
            stmt = stmt.where(CentralCollaboratorEnablement.id_collaborator == collaborator_id)
        rows = db.scalars(stmt.order_by(
            CentralCollaboratorEnablement.expiry_date.asc(),
            CentralCollaboratorEnablement.id_enablement.desc(),
        )).all()
        return [cls._enablement_dict(db, row) for row in rows]

    @classmethod
    def save_enablement(cls, db: Session, data: dict, username: str, record_id: int | None = None) -> dict:
        collaborator = cls._validate_refs(db, data["id_collaborator"], data.get("id_unit"))
        kind = str(data["enablement_type"]).strip().upper()
        if kind == "INDUCCION" and not data.get("id_unit"):
            raise EnablementError("La inducción debe indicar la unidad minera.")
        issued = _date(data.get("issue_date", ""), "Fecha de emisión")
        expires = _date(data.get("expiry_date", ""), "Fecha de vencimiento")
        if issued and expires and expires < issued:
            raise EnablementError("El vencimiento no puede ser anterior a la emisión.")
        if kind in {"EMO", "SCTR", "INDUCCION", "LICENCIA"} and not expires:
            raise EnablementError(f"{kind} debe registrar fecha de vencimiento.")
        row = db.get(CentralCollaboratorEnablement, record_id) if record_id else None
        if record_id and not row:
            raise EnablementError("El documento habilitante no existe.")
        if row is None:
            row = CentralCollaboratorEnablement(created_by=username)
            db.add(row)
        for key in ("id_collaborator", "enablement_type", "id_unit", "document_number",
                    "issue_date", "expiry_date", "status", "observations"):
            setattr(row, key, data.get(key) or (None if key == "id_unit" else ""))
        row.enablement_type = kind
        row.status = str(data.get("status") or "ACTIVO").upper()
        row.updated_by = username
        row.updated_at = datetime.now(timezone.utc)
        db.flush()
        return cls._enablement_dict(db, row)

    @staticmethod
    def _availability_dict(db: Session, row: CentralCollaboratorAvailability) -> dict:
        person = db.get(CentralCollaborator, row.id_collaborator)
        return {
            "id_availability": row.id_availability, "id_collaborator": row.id_collaborator,
            "collaborator": _collaborator_name(person), "dni": person.dni,
            "availability_type": row.availability_type, "start_date": row.start_date,
            "end_date": row.end_date, "work_regime": row.work_regime,
            "reason": row.reason, "status": row.status, "updated_by": row.updated_by,
            "updated_at": row.updated_at,
        }

    @classmethod
    def list_availability(cls, db: Session, collaborator_id: int | None = None) -> list[dict]:
        stmt = select(CentralCollaboratorAvailability)
        if collaborator_id:
            stmt = stmt.where(CentralCollaboratorAvailability.id_collaborator == collaborator_id)
        rows = db.scalars(stmt.order_by(
            CentralCollaboratorAvailability.start_date.desc(),
            CentralCollaboratorAvailability.id_availability.desc(),
        )).all()
        return [cls._availability_dict(db, row) for row in rows]

    @classmethod
    def save_availability(cls, db: Session, data: dict, username: str, record_id: int | None = None) -> dict:
        cls._validate_refs(db, data["id_collaborator"])
        start = _date(data["start_date"], "Fecha de inicio", True)
        end = _date(data["end_date"], "Fecha de fin", True)
        if end < start:
            raise EnablementError("La fecha final no puede ser anterior a la fecha inicial.")
        row = db.get(CentralCollaboratorAvailability, record_id) if record_id else None
        if record_id and not row:
            raise EnablementError("El periodo de disponibilidad no existe.")
        if row is None:
            row = CentralCollaboratorAvailability(created_by=username)
            db.add(row)
        for key in ("id_collaborator", "availability_type", "start_date", "end_date",
                    "work_regime", "reason", "status"):
            setattr(row, key, data.get(key) or "")
        row.availability_type = str(data["availability_type"]).upper()
        row.status = str(data.get("status") or "ACTIVO").upper()
        row.updated_by = username
        row.updated_at = datetime.now(timezone.utc)
        db.flush()
        return cls._availability_dict(db, row)

    @classmethod
    def evaluate(cls, db: Session, collaborator_id: int, start_text: str, end_text: str,
                 unit_id: int | None = None) -> dict:
        person = cls._validate_refs(db, collaborator_id, unit_id)
        start = _date(start_text, "Fecha de inicio", True)
        end = _date(end_text, "Fecha de fin", True)
        if end < start:
            raise EnablementError("La fecha final no puede ser anterior a la fecha inicial.")
        reasons, warnings = [], []

        periods = db.scalars(select(CentralCollaboratorAvailability).where(
            CentralCollaboratorAvailability.id_collaborator == collaborator_id,
            CentralCollaboratorAvailability.status == "ACTIVO",
            CentralCollaboratorAvailability.start_date <= end_text,
            CentralCollaboratorAvailability.end_date >= start_text,
        )).all()
        for period in periods:
            if period.availability_type in {"BLOQUEO", "NO DISPONIBLE", "DESCANSO"}:
                reasons.append(f"{period.availability_type}: {period.reason or period.start_date + ' a ' + period.end_date}")

        docs = db.scalars(select(CentralCollaboratorEnablement).where(
            CentralCollaboratorEnablement.id_collaborator == collaborator_id,
            CentralCollaboratorEnablement.status == "ACTIVO",
        )).all()
        by_type = {}
        for doc in docs:
            if doc.enablement_type == "INDUCCION" and unit_id and doc.id_unit != unit_id:
                continue
            by_type.setdefault(doc.enablement_type, []).append(doc)
        for required in ("EMO", "SCTR"):
            valid = [d for d in by_type.get(required, []) if d.expiry_date and d.expiry_date >= end_text]
            if not valid:
                warnings.append(f"{required} no registrado o vencido para la fecha final.")
        if unit_id:
            valid = [d for d in by_type.get("INDUCCION", []) if d.expiry_date and d.expiry_date >= end_text]
            if not valid:
                warnings.append("Inducción de la unidad no registrada o vencida.")

        plans = db.scalars(select(CentralWorkforcePlan).where(
            CentralWorkforcePlan.status.in_(("EN REVISION", "APROBADO", "EJECUTADO"))
        )).all()
        for plan in plans:
            version = db.scalar(select(CentralWorkforcePlanVersion).where(
                CentralWorkforcePlanVersion.id_plan == plan.id_plan,
                CentralWorkforcePlanVersion.version_number == plan.current_version,
            ))
            if not version:
                continue
            snapshot = json.loads(version.snapshot_json or "{}")
            activities = {str(a.get("id")): a for a in snapshot.get("activities", [])}
            for assignment in snapshot.get("assignments", []):
                if int(assignment.get("id_collaborator") or 0) != collaborator_id:
                    continue
                activity = assignment.get("activity") or activities.get(str(assignment.get("activityId"))) or {}
                a_start = str(activity.get("start") or activity.get("start_date") or "")
                a_end = str(activity.get("end") or activity.get("end_date") or "")
                if a_start and a_end and a_start <= end_text and a_end >= start_text:
                    reasons.append(f"Cruce con plan {plan.code} ({plan.status}), {a_start} a {a_end}.")

        if reasons:
            classification = "NO DISPONIBLE" if not any("BLOQUEO" in r for r in reasons) else "BLOQUEADO"
        elif warnings:
            classification = "COMPATIBLE CON OBSERVACIONES"
        else:
            classification = "COMPATIBLE Y HABILITADO"
        return {
            "id_collaborator": collaborator_id, "dni": person.dni,
            "collaborator": _collaborator_name(person), "classification": classification,
            "blocking_reasons": reasons, "warnings": warnings,
            "evaluated_start_date": start_text, "evaluated_end_date": end_text,
            "id_unit": unit_id,
        }
