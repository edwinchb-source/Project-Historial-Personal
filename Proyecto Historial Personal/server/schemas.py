from __future__ import annotations

from typing import Any, Dict, List

from pydantic import BaseModel, Field, field_validator


class DeviceInfo(BaseModel):
    code: str = Field(min_length=8, max_length=80)
    name: str = Field(default="Equipo sin nombre", max_length=160)
    operating_system: str = Field(default="", max_length=160)
    app_version: str = Field(default="", max_length=40)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256)
    device: DeviceInfo


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    user: dict
    device_status: str


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class DeviceStatusUpdate(BaseModel):
    status: str = Field(pattern="^(AUTORIZADO|BLOQUEADO|PENDIENTE)$")


class WorkforcePlanPayload(BaseModel):
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=240)
    observations: str = Field(default="", max_length=8000)
    change_note: str = Field(default="", max_length=2000)
    snapshot: Dict[str, Any]


class WorkforcePlanStatusPayload(BaseModel):
    status: str = Field(pattern="^(BORRADOR|EN REVISION|APROBADO|EJECUTADO|CANCELADO)$")
    change_note: str = Field(default="", max_length=2000)


class CollaboratorEnablementPayload(BaseModel):
    id_collaborator: int = Field(gt=0)
    enablement_type: str = Field(pattern="^(EMO|SCTR|INDUCCION|LICENCIA|AUTORIZACION)$")
    id_unit: int | None = Field(default=None, gt=0)
    document_number: str = Field(default="", max_length=120)
    issue_date: str = Field(default="", max_length=20)
    expiry_date: str = Field(default="", max_length=20)
    status: str = Field(default="ACTIVO", pattern="^(ACTIVO|INACTIVO)$")
    observations: str = Field(default="", max_length=2000)


class CollaboratorAvailabilityPayload(BaseModel):
    id_collaborator: int = Field(gt=0)
    availability_type: str = Field(pattern="^(DISPONIBLE|DESCANSO|NO DISPONIBLE|BLOQUEO)$")
    start_date: str = Field(min_length=10, max_length=10)
    end_date: str = Field(min_length=10, max_length=10)
    work_regime: str = Field(default="", max_length=40)
    reason: str = Field(default="", max_length=2000)
    status: str = Field(default="ACTIVO", pattern="^(ACTIVO|INACTIVO)$")


class UserInfo(BaseModel):
    idUsuario: int
    usuario: str
    nombres: str
    apellidos: str
    rol: str
    permisos: List[str]


class _EstadoMixin(BaseModel):
    status: str = Field(default="ACTIVO", max_length=20)

    @field_validator("status")
    @classmethod
    def validar_estado(cls, value: str) -> str:
        text = str(value or "ACTIVO").strip().upper()
        if text not in {"ACTIVO", "INACTIVO"}:
            raise ValueError("El estado debe ser ACTIVO o INACTIVO.")
        return text


class ClientPayload(_EstadoMixin):
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=200)
    legal_name: str = Field(default="", max_length=240)
    tax_id: str = Field(default="", max_length=20)


class MiningUnitPayload(_EstadoMixin):
    id_client: int = Field(gt=0)
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=200)
    department: str = Field(default="", max_length=120)
    province: str = Field(default="", max_length=120)
    district: str = Field(default="", max_length=120)


class ContractPayload(_EstadoMixin):
    id_client: int = Field(gt=0)
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=240)
    contract_type: str = Field(default="", max_length=120)
    start_date: str = Field(default="", max_length=20)
    end_date: str = Field(default="", max_length=20)


class SpecialtyPayload(_EstadoMixin):
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)


class PositionPayload(_EstadoMixin):
    id_specialty: int = Field(gt=0)
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=200)
    category: str = Field(default="", max_length=80)
    description: str = Field(default="", max_length=4000)


class CentralUserStatusPayload(BaseModel):
    status: str = Field(pattern="^(ACTIVO|INACTIVO)$")


class ProjectPayload(BaseModel):
    id_contract: int = Field(gt=0)
    id_unit: int = Field(gt=0)
    code: str = Field(default="", max_length=80)
    name: str = Field(min_length=1, max_length=240)
    start_date: str = Field(default="", max_length=20)
    end_date: str = Field(default="", max_length=20)
    status: str = Field(default="PLANIFICADO", max_length=30)

    @field_validator("status")
    @classmethod
    def validar_estado_proyecto(cls, value: str) -> str:
        text = str(value or "PLANIFICADO").strip().upper()
        if text not in {"PLANIFICADO", "EN EJECUCION", "FINALIZADO", "SUSPENDIDO", "INACTIVO", "ACTIVO"}:
            raise ValueError("Estado de proyecto no válido.")
        return text


class CollaboratorPayload(_EstadoMixin):
    dni: str = Field(min_length=8, max_length=20)
    first_names: str = Field(min_length=1, max_length=180)
    paternal_last_name: str = Field(min_length=1, max_length=160)
    maternal_last_name: str = Field(default="", max_length=160)
    birth_date: str = Field(default="", max_length=20)
    email: str = Field(default="", max_length=240)
    phone: str = Field(default="", max_length=40)
    mainin_join_date: str = Field(default="", max_length=20)


class ParticipationPayload(BaseModel):
    id_collaborator: int = Field(gt=0)
    id_project: int = Field(gt=0)
    id_position: int = Field(gt=0)
    start_date: str = Field(min_length=10, max_length=20)
    end_date: str = Field(default="", max_length=20)
    days_worked: int | None = Field(default=None, ge=0, le=10000)
    shift: str = Field(default="", max_length=80)
    supervisor: str = Field(default="", max_length=200)
    observations: str = Field(default="", max_length=10000)
    performance: str = Field(default="", max_length=80)
    status: str = Field(default="ACTIVO", max_length=20)
    planner: str = Field(default="", max_length=200)
    resident: str = Field(default="", max_length=200)
    exit_reason: str = Field(default="", max_length=4000)
    technical_rating: int | None = Field(default=None, ge=0, le=100)
    safety_rating: int | None = Field(default=None, ge=0, le=100)
    discipline_rating: int | None = Field(default=None, ge=0, le=100)
    recommended: str = Field(default="", max_length=30)
    imported_activity: str = Field(default="", max_length=10000)
    allow_overlap: bool = False

    @field_validator("status")
    @classmethod
    def validar_estado_participacion(cls, value: str) -> str:
        text = str(value or "ACTIVO").strip().upper()
        if text not in {"ACTIVO", "INACTIVO"}:
            raise ValueError("El estado debe ser ACTIVO o INACTIVO.")
        return text


class CertificationTypePayload(_EstadoMixin):
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=240)
    category: str = Field(default="", max_length=120)
    requires_expiration: bool = True
    description: str = Field(default="", max_length=4000)


class CollaboratorCertificationPayload(BaseModel):
    id_collaborator: int = Field(gt=0)
    id_certification_type: int = Field(gt=0)
    level: str = Field(default="", max_length=120)
    certificate_code: str = Field(default="", max_length=160)
    issuer: str = Field(default="", max_length=240)
    issue_date: str = Field(default="", max_length=20)
    expiration_date: str = Field(default="", max_length=20)
    observations: str = Field(default="", max_length=10000)
    record_status: str = Field(default="ACTIVO", max_length=20)

    @field_validator("record_status")
    @classmethod
    def validar_estado_certificacion(cls, value: str) -> str:
        text = str(value or "ACTIVO").strip().upper()
        if text not in {"ACTIVO", "INACTIVO"}:
            raise ValueError("El estado debe ser ACTIVO o INACTIVO.")
        return text


class EquipmentPayload(_EstadoMixin):
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=240)
    equipment_type: str = Field(default="", max_length=160)
    manufacturer: str = Field(default="", max_length=160)
    model: str = Field(default="", max_length=160)
    description: str = Field(default="", max_length=4000)


class TechnicalActivityPayload(_EstadoMixin):
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=240)
    activity_type: str = Field(default="", max_length=160)
    criticality: str = Field(default="NO APLICA", max_length=40)
    description: str = Field(default="", max_length=4000)

    @field_validator("criticality")
    @classmethod
    def validar_criticidad(cls, value: str) -> str:
        text = str(value or "NO APLICA").strip().upper()
        if text not in {"ALTA", "MEDIA", "BAJA", "NO APLICA"}:
            raise ValueError("La criticidad no es válida.")
        return text


class CentralImportRow(BaseModel):
    numero_fila: int = Field(ge=1)
    accion: str = Field(min_length=1, max_length=40)
    valido: bool = True
    datos: dict


class CentralImportBatchPayload(BaseModel):
    operation_id: str = Field(min_length=8, max_length=80)
    import_type: str = Field(pattern="^(COLABORADORES|EXPERIENCIAS)$")
    update_existing: bool = False
    total_rows: int = Field(default=0, ge=0)
    rows: List[CentralImportRow]


class CentralImportPreviewPayload(BaseModel):
    import_type: str = Field(pattern="^(COLABORADORES|EXPERIENCIAS)$")
    file_name: str = Field(min_length=1, max_length=240)
    file_base64: str = Field(min_length=20)
    update_existing: bool = False


class CentralUserCreatePayload(BaseModel):
    username: str = Field(min_length=4, max_length=120)
    password: str = Field(min_length=8, max_length=256)
    first_names: str = Field(min_length=1, max_length=180)
    last_names: str = Field(min_length=1, max_length=180)
    email: str = Field(default="", max_length=240)
    role_code: str = Field(min_length=1, max_length=80)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        text = str(value or "").strip()
        if " " in text:
            raise ValueError("El usuario no debe contener espacios.")
        return text


class CentralUserUpdatePayload(BaseModel):
    first_names: str = Field(min_length=1, max_length=180)
    last_names: str = Field(min_length=1, max_length=180)
    email: str = Field(default="", max_length=240)
    role_code: str = Field(min_length=1, max_length=80)
    status: str = Field(pattern="^(ACTIVO|INACTIVO)$")


class CentralPasswordResetPayload(BaseModel):
    password: str = Field(min_length=8, max_length=256)
    revoke_sessions: bool = True


class CentralRolePermissionsPayload(BaseModel):
    permission_codes: List[str] = Field(default_factory=list)


class CentralSessionRevokePayload(BaseModel):
    reason: str = Field(default="Revocación administrativa", max_length=500)
