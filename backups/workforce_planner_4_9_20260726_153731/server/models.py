from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Device(Base):
    __tablename__ = "central_device"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_code: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False, default="Equipo sin nombre")
    operating_system: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    app_version: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDIENTE", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class RefreshSession(Base):
    __tablename__ = "central_refresh_session"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    device_code: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class ApiAudit(Base):
    __tablename__ = "central_api_audit"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    username: Mapped[str] = mapped_column(String(120), nullable=False, default="ANONIMO", index=True)
    device_code: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    remote_address: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    result: Mapped[str] = mapped_column(String(30), nullable=False, default="OK")
    detail: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class CentralRole(Base):
    __tablename__ = "central_role"

    id_role: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)


class CentralPermission(Base):
    __tablename__ = "central_permission"

    id_permission: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    module: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)


class CentralUser(Base):
    __tablename__ = "central_user"

    id_user: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    first_names: Mapped[str] = mapped_column(String(180), nullable=False)
    last_names: Mapped[str] = mapped_column(String(180), nullable=False)
    email: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    must_change_password: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    locked_until: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    created_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    last_access_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")


class CentralUserRole(Base):
    __tablename__ = "central_user_role"

    id_user: Mapped[int] = mapped_column(
        ForeignKey("central_user.id_user", ondelete="CASCADE"), primary_key=True
    )
    id_role: Mapped[int] = mapped_column(
        ForeignKey("central_role.id_role", ondelete="CASCADE"), primary_key=True
    )


class CentralRolePermission(Base):
    __tablename__ = "central_role_permission"

    id_role: Mapped[int] = mapped_column(
        ForeignKey("central_role.id_role", ondelete="CASCADE"), primary_key=True
    )
    id_permission: Mapped[int] = mapped_column(
        ForeignKey("central_permission.id_permission", ondelete="CASCADE"), primary_key=True
    )


class CentralClient(Base):
    __tablename__ = "central_client"

    id_client: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    legal_name: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    tax_id: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    created_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")


class CentralMiningUnit(Base):
    __tablename__ = "central_mining_unit"

    id_unit: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_client: Mapped[int] = mapped_column(
        ForeignKey("central_client.id_client", ondelete="RESTRICT"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    department: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    province: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    district: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)


class CentralContract(Base):
    __tablename__ = "central_contract"

    id_contract: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_client: Mapped[int] = mapped_column(
        ForeignKey("central_client.id_client", ondelete="RESTRICT"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(240), nullable=False, index=True)
    contract_type: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    start_date: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    end_date: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)


class CentralSpecialty(Base):
    __tablename__ = "central_specialty"

    id_specialty: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    created_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")


class CentralPosition(Base):
    __tablename__ = "central_position"
    __table_args__ = (UniqueConstraint("id_specialty", "name", name="uq_position_specialty_name"),)

    id_position: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_specialty: Mapped[int] = mapped_column(
        ForeignKey("central_specialty.id_specialty", ondelete="RESTRICT"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    created_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")


class CentralEquipment(Base):
    __tablename__ = "central_equipment"

    id_equipment: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(240), unique=True, nullable=False, index=True)
    equipment_type: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    manufacturer: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    model: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    created_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")


class CentralTechnicalActivity(Base):
    __tablename__ = "central_technical_activity"

    id_activity: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(240), unique=True, nullable=False, index=True)
    activity_type: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    criticality: Mapped[str] = mapped_column(String(40), nullable=False, default="NO APLICA")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    created_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")


class MigrationRun(Base):
    __tablename__ = "central_migration_run"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_path: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    detail: Mapped[str] = mapped_column(Text, nullable=False, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CentralProject(Base):
    __tablename__ = "central_project"

    id_project: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_contract: Mapped[int] = mapped_column(
        ForeignKey("central_contract.id_contract", ondelete="RESTRICT"), nullable=False, index=True
    )
    id_unit: Mapped[int] = mapped_column(
        ForeignKey("central_mining_unit.id_unit", ondelete="RESTRICT"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(80), nullable=False, default="", index=True)
    name: Mapped[str] = mapped_column(String(240), nullable=False, index=True)
    start_date: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    end_date: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="PLANIFICADO", index=True)


class CentralCollaborator(Base):
    __tablename__ = "central_collaborator"

    id_collaborator: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dni: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    first_names: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    paternal_last_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    maternal_last_name: Mapped[str] = mapped_column(String(160), nullable=False, default="", index=True)
    birth_date: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    email: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    phone: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    mainin_join_date: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    created_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    updated_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")


class CentralParticipation(Base):
    __tablename__ = "central_participation"

    id_participation: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_collaborator: Mapped[int] = mapped_column(
        ForeignKey("central_collaborator.id_collaborator", ondelete="RESTRICT"), nullable=False, index=True
    )
    id_project: Mapped[int] = mapped_column(
        ForeignKey("central_project.id_project", ondelete="RESTRICT"), nullable=False, index=True
    )
    id_position: Mapped[int] = mapped_column(
        ForeignKey("central_position.id_position", ondelete="RESTRICT"), nullable=False, index=True
    )
    start_date: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    end_date: Mapped[str] = mapped_column(String(20), nullable=False, default="", index=True)
    days_worked: Mapped[int | None] = mapped_column(Integer, nullable=True)
    shift: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    supervisor: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    observations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    performance: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    created_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    planner: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    resident: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    exit_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    technical_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    safety_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    discipline_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recommended: Mapped[str] = mapped_column(String(30), nullable=False, default="")
    imported_activity: Mapped[str] = mapped_column(Text, nullable=False, default="")


class CentralCertificationType(Base):
    __tablename__ = "central_certification_type"

    id_certification_type: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(240), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    requires_expiration: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    created_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")


class CentralCollaboratorCertification(Base):
    __tablename__ = "central_collaborator_certification"

    id_collaborator_certification: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_collaborator: Mapped[int] = mapped_column(
        ForeignKey("central_collaborator.id_collaborator", ondelete="RESTRICT"), nullable=False, index=True
    )
    id_certification_type: Mapped[int] = mapped_column(
        ForeignKey("central_certification_type.id_certification_type", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    level: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    certificate_code: Mapped[str] = mapped_column(String(160), nullable=False, default="", index=True)
    issuer: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    issue_date: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    expiration_date: Mapped[str] = mapped_column(String(20), nullable=False, default="", index=True)
    observations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    record_status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    created_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    updated_at_legacy: Mapped[str] = mapped_column(String(40), nullable=False, default="")


class CentralImportBatch(Base):
    __tablename__ = "central_import_batch"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    operation_id: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    import_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    device_code: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    inserted_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    omitted_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    result_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="COMPLETADO", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class CentralWorkforcePlan(Base):
    __tablename__ = "central_workforce_plan"

    id_plan: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(240), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="BORRADOR", index=True)
    observations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_by: Mapped[str] = mapped_column(String(120), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(120), nullable=False)
    approved_by: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CentralWorkforcePlanVersion(Base):
    __tablename__ = "central_workforce_plan_version"
    __table_args__ = (UniqueConstraint("id_plan", "version_number", name="uq_workforce_plan_version"),)

    id_version: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_plan: Mapped[int] = mapped_column(
        ForeignKey("central_workforce_plan.id_plan", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot_json: Mapped[str] = mapped_column(Text, nullable=False)
    change_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_by: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class CentralCollaboratorEnablement(Base):
    __tablename__ = "central_collaborator_enablement"

    id_enablement: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_collaborator: Mapped[int] = mapped_column(
        ForeignKey("central_collaborator.id_collaborator", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    enablement_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    id_unit: Mapped[int | None] = mapped_column(
        ForeignKey("central_mining_unit.id_unit", ondelete="RESTRICT"),
        nullable=True, index=True,
    )
    document_number: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    issue_date: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    expiry_date: Mapped[str] = mapped_column(String(20), nullable=False, default="", index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    observations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_by: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    updated_by: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class CentralCollaboratorAvailability(Base):
    __tablename__ = "central_collaborator_availability"

    id_availability: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_collaborator: Mapped[int] = mapped_column(
        ForeignKey("central_collaborator.id_collaborator", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    availability_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    start_date: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    end_date: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    work_regime: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVO", index=True)
    created_by: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    updated_by: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
