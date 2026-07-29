from __future__ import annotations

from typing import Any, Dict

from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from server.models import (
    CentralCertificationType,
    CentralCollaborator,
    CentralCollaboratorCertification,
    CentralContract,
    CentralMiningUnit,
    CentralParticipation,
    CentralPosition,
    CentralProject,
)


class WorkforceConflictError(ValueError):
    pass


class WorkforceReferenceError(ValueError):
    pass


class WorkforceValidationError(ValueError):
    pass


class CentralWorkforceService:
    @staticmethod
    def _text(value: Any, *, upper: bool = False) -> str:
        text = "" if value is None else str(value).strip()
        return text.upper() if upper else text

    @classmethod
    def _normalize(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        result = dict(data)
        result.pop("allow_overlap", None)
        for key, value in list(result.items()):
            if isinstance(value, str):
                result[key] = value.strip()
        for key in ("status", "record_status", "recommended"):
            if key in result:
                result[key] = cls._text(result[key], upper=True)
        if "code" in result:
            result["code"] = cls._text(result["code"], upper=True)
        if "dni" in result:
            result["dni"] = cls._text(result["dni"])
        return result

    @staticmethod
    def _flush(db: Session, message: str) -> None:
        try:
            db.flush()
        except IntegrityError as exc:
            raise WorkforceConflictError(message) from exc

    # ---------------- PROJECTS ----------------
    @classmethod
    def list_projects(cls, db: Session, query: str = "", include_inactive: bool = False):
        statement = (
            select(CentralProject, CentralContract, CentralMiningUnit)
            .join(CentralContract, CentralContract.id_contract == CentralProject.id_contract)
            .join(CentralMiningUnit, CentralMiningUnit.id_unit == CentralProject.id_unit)
        )
        if not include_inactive:
            statement = statement.where(CentralProject.status != "INACTIVO")
        search = cls._text(query)
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(
                CentralProject.code.ilike(pattern),
                CentralProject.name.ilike(pattern),
                CentralContract.name.ilike(pattern),
                CentralMiningUnit.name.ilike(pattern),
            ))
        rows = db.execute(statement.order_by(CentralProject.name)).all()
        return [cls._serialize_project(project, contract, unit) for project, contract, unit in rows]

    @classmethod
    def get_project(cls, db: Session, record_id: int):
        row = db.execute(
            select(CentralProject, CentralContract, CentralMiningUnit)
            .join(CentralContract, CentralContract.id_contract == CentralProject.id_contract)
            .join(CentralMiningUnit, CentralMiningUnit.id_unit == CentralProject.id_unit)
            .where(CentralProject.id_project == int(record_id))
        ).first()
        return cls._serialize_project(*row) if row else None

    @classmethod
    def create_project(cls, db: Session, data: Dict[str, Any]):
        values = cls._normalize(data)
        cls._validate_project_refs(db, values)
        obj = CentralProject(**values)
        db.add(obj)
        cls._flush(db, "El proyecto ya existe o contiene datos duplicados.")
        return cls.get_project(db, obj.id_project)

    @classmethod
    def update_project(cls, db: Session, record_id: int, data: Dict[str, Any]):
        obj = db.scalar(
            select(CentralProject).where(CentralProject.id_project == int(record_id)).with_for_update()
        )
        if obj is None:
            return None
        values = cls._normalize(data)
        cls._validate_project_refs(db, values)
        for key, value in values.items():
            setattr(obj, key, value)
        cls._flush(db, "El proyecto ya existe o contiene datos duplicados.")
        return cls.get_project(db, obj.id_project)

    @staticmethod
    def _validate_project_refs(db: Session, values: Dict[str, Any]) -> None:
        contract = db.get(CentralContract, int(values["id_contract"]))
        unit = db.get(CentralMiningUnit, int(values["id_unit"]))
        if contract is None:
            raise WorkforceReferenceError("El contrato indicado no existe en la base central.")
        if unit is None:
            raise WorkforceReferenceError("La unidad minera indicada no existe en la base central.")
        if contract.id_client != unit.id_client:
            raise WorkforceReferenceError("El contrato y la unidad minera pertenecen a clientes diferentes.")
        start = cls_date(values.get("start_date"))
        end = cls_date(values.get("end_date"))
        if start and end and end < start:
            raise WorkforceValidationError("La fecha fin no puede ser anterior a la fecha inicio.")

    @staticmethod
    def _serialize_project(project, contract, unit):
        return {
            "id_project": project.id_project,
            "id_contract": project.id_contract,
            "id_unit": project.id_unit,
            "code": project.code,
            "name": project.name,
            "start_date": project.start_date,
            "end_date": project.end_date,
            "status": project.status,
            "contract": contract.name,
            "unit": unit.name,
            "id_client": contract.id_client,
        }

    # ---------------- COLLABORATORS ----------------
    @classmethod
    def list_collaborators(cls, db: Session, query: str = "", include_inactive: bool = False):
        statement = select(CentralCollaborator)
        if not include_inactive:
            statement = statement.where(CentralCollaborator.status == "ACTIVO")
        search = cls._text(query)
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(
                CentralCollaborator.dni.ilike(pattern),
                CentralCollaborator.first_names.ilike(pattern),
                CentralCollaborator.paternal_last_name.ilike(pattern),
                CentralCollaborator.maternal_last_name.ilike(pattern),
                CentralCollaborator.email.ilike(pattern),
            ))
        rows = db.scalars(statement.order_by(
            CentralCollaborator.paternal_last_name,
            CentralCollaborator.maternal_last_name,
            CentralCollaborator.first_names,
        )).all()
        return [cls._serialize_collaborator(row) for row in rows]

    @classmethod
    def get_collaborator(cls, db: Session, record_id: int):
        obj = db.get(CentralCollaborator, int(record_id))
        return cls._serialize_collaborator(obj) if obj else None

    @classmethod
    def create_collaborator(cls, db: Session, data: Dict[str, Any]):
        values = cls._normalize(data)
        cls._validate_collaborator(values)
        obj = CentralCollaborator(**values)
        db.add(obj)
        cls._flush(db, "El DNI ya está registrado en la base central.")
        return cls._serialize_collaborator(obj)

    @classmethod
    def update_collaborator(cls, db: Session, record_id: int, data: Dict[str, Any]):
        obj = db.scalar(
            select(CentralCollaborator).where(CentralCollaborator.id_collaborator == int(record_id)).with_for_update()
        )
        if obj is None:
            return None
        values = cls._normalize(data)
        cls._validate_collaborator(values)
        for key, value in values.items():
            setattr(obj, key, value)
        cls._flush(db, "El DNI ya está registrado en la base central.")
        return cls._serialize_collaborator(obj)

    @staticmethod
    def _validate_collaborator(values: Dict[str, Any]) -> None:
        dni = str(values.get("dni") or "")
        if not dni.isdigit() or len(dni) < 8:
            raise WorkforceValidationError("El DNI debe contener al menos 8 dígitos.")

    @staticmethod
    def _serialize_collaborator(obj):
        return {
            "id_collaborator": obj.id_collaborator,
            "dni": obj.dni,
            "first_names": obj.first_names,
            "paternal_last_name": obj.paternal_last_name,
            "maternal_last_name": obj.maternal_last_name,
            "full_name": " ".join(filter(None, [obj.paternal_last_name, obj.maternal_last_name, obj.first_names])),
            "birth_date": obj.birth_date,
            "email": obj.email,
            "phone": obj.phone,
            "mainin_join_date": obj.mainin_join_date,
            "status": obj.status,
        }

    # ---------------- PARTICIPATIONS ----------------
    @classmethod
    def list_participations(
        cls,
        db: Session,
        query: str = "",
        collaborator_id: int | None = None,
        project_id: int | None = None,
        include_inactive: bool = False,
    ):
        statement = (
            select(CentralParticipation, CentralCollaborator, CentralProject, CentralPosition)
            .join(CentralCollaborator, CentralCollaborator.id_collaborator == CentralParticipation.id_collaborator)
            .join(CentralProject, CentralProject.id_project == CentralParticipation.id_project)
            .join(CentralPosition, CentralPosition.id_position == CentralParticipation.id_position)
        )
        if not include_inactive:
            statement = statement.where(CentralParticipation.status == "ACTIVO")
        if collaborator_id:
            statement = statement.where(CentralParticipation.id_collaborator == int(collaborator_id))
        if project_id:
            statement = statement.where(CentralParticipation.id_project == int(project_id))
        search = cls._text(query)
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(
                CentralCollaborator.dni.ilike(pattern),
                CentralCollaborator.first_names.ilike(pattern),
                CentralCollaborator.paternal_last_name.ilike(pattern),
                CentralProject.name.ilike(pattern),
                CentralPosition.name.ilike(pattern),
                CentralParticipation.supervisor.ilike(pattern),
                CentralParticipation.imported_activity.ilike(pattern),
            ))
        rows = db.execute(statement.order_by(CentralParticipation.start_date.desc())).all()
        return [cls._serialize_participation(*row) for row in rows]

    @classmethod
    def get_participation(cls, db: Session, record_id: int):
        row = db.execute(
            select(CentralParticipation, CentralCollaborator, CentralProject, CentralPosition)
            .join(CentralCollaborator, CentralCollaborator.id_collaborator == CentralParticipation.id_collaborator)
            .join(CentralProject, CentralProject.id_project == CentralParticipation.id_project)
            .join(CentralPosition, CentralPosition.id_position == CentralParticipation.id_position)
            .where(CentralParticipation.id_participation == int(record_id))
        ).first()
        return cls._serialize_participation(*row) if row else None

    @classmethod
    def create_participation(cls, db: Session, data: Dict[str, Any]):
        allow_overlap = bool(data.get("allow_overlap"))
        values = cls._normalize(data)
        cls._validate_participation(db, values, allow_overlap=allow_overlap)
        obj = CentralParticipation(**values)
        db.add(obj)
        cls._flush(db, "La experiencia no pudo registrarse por datos duplicados.")
        return cls.get_participation(db, obj.id_participation)

    @classmethod
    def update_participation(cls, db: Session, record_id: int, data: Dict[str, Any]):
        obj = db.scalar(
            select(CentralParticipation).where(CentralParticipation.id_participation == int(record_id)).with_for_update()
        )
        if obj is None:
            return None
        allow_overlap = bool(data.get("allow_overlap"))
        values = cls._normalize(data)
        cls._validate_participation(db, values, record_id=int(record_id), allow_overlap=allow_overlap)
        for key, value in values.items():
            setattr(obj, key, value)
        cls._flush(db, "La experiencia no pudo actualizarse por datos duplicados.")
        return cls.get_participation(db, obj.id_participation)

    @classmethod
    def _validate_participation(
        cls,
        db: Session,
        values: Dict[str, Any],
        *,
        record_id: int | None = None,
        allow_overlap: bool = False,
    ) -> None:
        for model, key, message in (
            (CentralCollaborator, "id_collaborator", "El colaborador indicado no existe."),
            (CentralProject, "id_project", "El proyecto indicado no existe."),
            (CentralPosition, "id_position", "El cargo indicado no existe."),
        ):
            if db.get(model, int(values[key])) is None:
                raise WorkforceReferenceError(message)
        start = cls_date(values.get("start_date"))
        end = cls_date(values.get("end_date")) or start
        if not start:
            raise WorkforceValidationError("La fecha de inicio es obligatoria y debe usar YYYY-MM-DD.")
        if end and end < start:
            raise WorkforceValidationError("La fecha fin no puede ser anterior a la fecha inicio.")

        exact = select(CentralParticipation.id_participation).where(
            CentralParticipation.id_collaborator == int(values["id_collaborator"]),
            CentralParticipation.id_project == int(values["id_project"]),
            CentralParticipation.start_date == values.get("start_date", ""),
            CentralParticipation.end_date == values.get("end_date", ""),
            CentralParticipation.imported_activity == values.get("imported_activity", ""),
            CentralParticipation.performance == values.get("performance", ""),
        )
        if record_id:
            exact = exact.where(CentralParticipation.id_participation != record_id)
        if db.scalar(exact.limit(1)) is not None:
            raise WorkforceConflictError("Ya existe una experiencia con las mismas fechas, actividad y desempeño.")

        if not allow_overlap:
            candidate_end = values.get("end_date") or values.get("start_date")
            overlap = select(CentralParticipation.id_participation).where(
                CentralParticipation.id_collaborator == int(values["id_collaborator"]),
                CentralParticipation.status == "ACTIVO",
                CentralParticipation.start_date <= candidate_end,
                or_(
                    CentralParticipation.end_date == "",
                    CentralParticipation.end_date >= values.get("start_date", ""),
                ),
            )
            if record_id:
                overlap = overlap.where(CentralParticipation.id_participation != record_id)
            if db.scalar(overlap.limit(1)) is not None:
                raise WorkforceConflictError(
                    "El colaborador ya tiene una experiencia superpuesta. Autorice la superposición de forma explícita."
                )

    @staticmethod
    def _serialize_participation(participation, collaborator, project, position):
        return {
            "id_participation": participation.id_participation,
            "id_collaborator": participation.id_collaborator,
            "id_project": participation.id_project,
            "id_position": participation.id_position,
            "dni": collaborator.dni,
            "collaborator": " ".join(filter(None, [
                collaborator.paternal_last_name,
                collaborator.maternal_last_name,
                collaborator.first_names,
            ])),
            "project": project.name,
            "position": position.name,
            "start_date": participation.start_date,
            "end_date": participation.end_date,
            "days_worked": participation.days_worked,
            "shift": participation.shift,
            "supervisor": participation.supervisor,
            "observations": participation.observations,
            "performance": participation.performance,
            "status": participation.status,
            "planner": participation.planner,
            "resident": participation.resident,
            "exit_reason": participation.exit_reason,
            "technical_rating": participation.technical_rating,
            "safety_rating": participation.safety_rating,
            "discipline_rating": participation.discipline_rating,
            "recommended": participation.recommended,
            "imported_activity": participation.imported_activity,
        }

    # ---------------- CERTIFICATION TYPES ----------------
    @classmethod
    def list_certification_types(cls, db: Session, query: str = "", include_inactive: bool = False):
        statement = select(CentralCertificationType)
        if not include_inactive:
            statement = statement.where(CentralCertificationType.status == "ACTIVO")
        search = cls._text(query)
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(
                CentralCertificationType.code.ilike(pattern),
                CentralCertificationType.name.ilike(pattern),
                CentralCertificationType.category.ilike(pattern),
            ))
        rows = db.scalars(statement.order_by(CentralCertificationType.category, CentralCertificationType.name)).all()
        return [cls._serialize_certification_type(row) for row in rows]

    @classmethod
    def get_certification_type(cls, db: Session, record_id: int):
        obj = db.get(CentralCertificationType, int(record_id))
        return cls._serialize_certification_type(obj) if obj else None

    @classmethod
    def create_certification_type(cls, db: Session, data: Dict[str, Any]):
        values = cls._normalize(data)
        obj = CentralCertificationType(**values)
        db.add(obj)
        cls._flush(db, "El código del tipo de certificación ya está registrado.")
        return cls._serialize_certification_type(obj)

    @classmethod
    def update_certification_type(cls, db: Session, record_id: int, data: Dict[str, Any]):
        obj = db.scalar(
            select(CentralCertificationType).where(CentralCertificationType.id_certification_type == int(record_id)).with_for_update()
        )
        if obj is None:
            return None
        values = cls._normalize(data)
        for key, value in values.items():
            setattr(obj, key, value)
        cls._flush(db, "El código del tipo de certificación ya está registrado.")
        return cls._serialize_certification_type(obj)

    @staticmethod
    def _serialize_certification_type(obj):
        return {
            "id_certification_type": obj.id_certification_type,
            "code": obj.code,
            "name": obj.name,
            "category": obj.category,
            "requires_expiration": obj.requires_expiration,
            "description": obj.description,
            "status": obj.status,
        }

    # ---------------- COLLABORATOR CERTIFICATIONS ----------------
    @classmethod
    def list_certifications(
        cls,
        db: Session,
        query: str = "",
        collaborator_id: int | None = None,
        include_inactive: bool = False,
    ):
        statement = (
            select(CentralCollaboratorCertification, CentralCollaborator, CentralCertificationType)
            .join(CentralCollaborator, CentralCollaborator.id_collaborator == CentralCollaboratorCertification.id_collaborator)
            .join(CentralCertificationType, CentralCertificationType.id_certification_type == CentralCollaboratorCertification.id_certification_type)
        )
        if not include_inactive:
            statement = statement.where(CentralCollaboratorCertification.record_status == "ACTIVO")
        if collaborator_id:
            statement = statement.where(CentralCollaboratorCertification.id_collaborator == int(collaborator_id))
        search = cls._text(query)
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(
                CentralCollaborator.dni.ilike(pattern),
                CentralCollaborator.first_names.ilike(pattern),
                CentralCollaborator.paternal_last_name.ilike(pattern),
                CentralCertificationType.name.ilike(pattern),
                CentralCollaboratorCertification.certificate_code.ilike(pattern),
                CentralCollaboratorCertification.issuer.ilike(pattern),
            ))
        rows = db.execute(statement.order_by(CentralCollaborator.paternal_last_name, CentralCertificationType.name)).all()
        return [cls._serialize_certification(*row) for row in rows]

    @classmethod
    def get_certification(cls, db: Session, record_id: int):
        row = db.execute(
            select(CentralCollaboratorCertification, CentralCollaborator, CentralCertificationType)
            .join(CentralCollaborator, CentralCollaborator.id_collaborator == CentralCollaboratorCertification.id_collaborator)
            .join(CentralCertificationType, CentralCertificationType.id_certification_type == CentralCollaboratorCertification.id_certification_type)
            .where(CentralCollaboratorCertification.id_collaborator_certification == int(record_id))
        ).first()
        return cls._serialize_certification(*row) if row else None

    @classmethod
    def create_certification(cls, db: Session, data: Dict[str, Any]):
        values = cls._normalize(data)
        cls._validate_certification(db, values)
        obj = CentralCollaboratorCertification(**values)
        db.add(obj)
        cls._flush(db, "La certificación no pudo registrarse por datos duplicados.")
        return cls.get_certification(db, obj.id_collaborator_certification)

    @classmethod
    def update_certification(cls, db: Session, record_id: int, data: Dict[str, Any]):
        obj = db.scalar(
            select(CentralCollaboratorCertification).where(CentralCollaboratorCertification.id_collaborator_certification == int(record_id)).with_for_update()
        )
        if obj is None:
            return None
        values = cls._normalize(data)
        cls._validate_certification(db, values, record_id=int(record_id))
        for key, value in values.items():
            setattr(obj, key, value)
        cls._flush(db, "La certificación no pudo actualizarse por datos duplicados.")
        return cls.get_certification(db, obj.id_collaborator_certification)

    @classmethod
    def _validate_certification(cls, db: Session, values: Dict[str, Any], record_id: int | None = None) -> None:
        collaborator = db.get(CentralCollaborator, int(values["id_collaborator"]))
        cert_type = db.get(CentralCertificationType, int(values["id_certification_type"]))
        if collaborator is None:
            raise WorkforceReferenceError("El colaborador indicado no existe.")
        if cert_type is None:
            raise WorkforceReferenceError("El tipo de certificación indicado no existe.")
        issue = cls_date(values.get("issue_date"))
        expiration = cls_date(values.get("expiration_date"))
        if issue and expiration and expiration < issue:
            raise WorkforceValidationError("La fecha de vencimiento no puede ser anterior a la emisión.")
        if cert_type.requires_expiration and values.get("record_status") == "ACTIVO" and not expiration:
            raise WorkforceValidationError("Este tipo de certificación requiere fecha de vencimiento.")
        duplicate = select(CentralCollaboratorCertification.id_collaborator_certification).where(
            CentralCollaboratorCertification.id_collaborator == int(values["id_collaborator"]),
            CentralCollaboratorCertification.id_certification_type == int(values["id_certification_type"]),
            CentralCollaboratorCertification.certificate_code == values.get("certificate_code", ""),
            CentralCollaboratorCertification.record_status == "ACTIVO",
        )
        if record_id:
            duplicate = duplicate.where(CentralCollaboratorCertification.id_collaborator_certification != record_id)
        if db.scalar(duplicate.limit(1)) is not None:
            raise WorkforceConflictError("Ya existe una certificación activa con esos datos.")

    @staticmethod
    def _serialize_certification(certification, collaborator, cert_type):
        return {
            "id_collaborator_certification": certification.id_collaborator_certification,
            "id_collaborator": certification.id_collaborator,
            "id_certification_type": certification.id_certification_type,
            "dni": collaborator.dni,
            "collaborator": " ".join(filter(None, [
                collaborator.paternal_last_name,
                collaborator.maternal_last_name,
                collaborator.first_names,
            ])),
            "type_code": cert_type.code,
            "type_name": cert_type.name,
            "category": cert_type.category,
            "level": certification.level,
            "certificate_code": certification.certificate_code,
            "issuer": certification.issuer,
            "issue_date": certification.issue_date,
            "expiration_date": certification.expiration_date,
            "observations": certification.observations,
            "record_status": certification.record_status,
        }


def cls_date(value: Any) -> str:
    text = "" if value is None else str(value).strip()
    if not text:
        return ""
    parts = text[:10].split("-")
    if len(parts) != 3 or any(not part.isdigit() for part in parts):
        raise WorkforceValidationError("Las fechas deben usar el formato YYYY-MM-DD.")
    year, month, day = (int(part) for part in parts)
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError as exc:
        raise WorkforceValidationError("La fecha indicada no es válida.") from exc
