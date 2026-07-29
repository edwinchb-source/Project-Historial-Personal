from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Dict, Iterable

from services.api_client import ApiConnectionError
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService


class CentralWorkforceModeError(RuntimeError):
    """Error controlado al operar contra la base central."""


class CentralWorkforceReadOnlyError(CentralWorkforceModeError):
    """Se intentó escribir mientras PRUEBA CENTRAL está en solo lectura."""


class WorkforceCentralGateway:
    """Traduce respuestas JSON de la API a las estructuras de la interfaz actual.

    La aplicación mantiene sus vistas existentes. Este gateway garantiza que,
    cuando se usa PostgreSQL, ningún controlador abra SQLite de forma accidental.
    """

    @staticmethod
    def config():
        return ConnectionConfigService.load()

    @classmethod
    def is_central(cls) -> bool:
        return cls.config().is_central

    @classmethod
    def can_write(cls) -> bool:
        return cls.config().allows_central_writes

    @classmethod
    def require_central(cls) -> None:
        if not cls.is_central():
            raise CentralWorkforceModeError("La conexión central no está activa.")

    @classmethod
    def require_write(cls) -> None:
        cls.require_central()
        if not cls.can_write():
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
                "La operación central no pudo completarse. "
                "No se abrió ni modificó SQLite local.\n\n"
                f"Detalle: {error}"
            ) from error

    @staticmethod
    def _text(value: Any) -> str:
        return "" if value is None else str(value)

    @staticmethod
    def _fecha_visible(value: Any) -> str:
        text = "" if value is None else str(value).strip()
        if not text:
            return ""
        try:
            return datetime.strptime(text[:10], "%Y-%m-%d").strftime("%d-%m-%Y")
        except ValueError:
            return text

    @staticmethod
    def _fecha_iso(value: Any) -> str:
        text = "" if value is None else str(value).strip()
        if not text:
            return ""
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(text[:10], fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return text

    # ------------------------------------------------------------------
    # Proyectos
    # ------------------------------------------------------------------
    @classmethod
    def projects_raw(cls, query: str = "") -> list[Dict[str, Any]]:
        cls.require_central()
        return cls._execute(
            lambda: cls._client().list_projects(query=query, include_inactive=True)
        )

    @classmethod
    def project_raw(cls, record_id: int) -> Dict[str, Any]:
        cls.require_central()
        return cls._execute(lambda: cls._client().get_project(int(record_id)))

    @classmethod
    def projects(cls, query: str = ""):
        clients = cls._client_names()
        return [cls._project_list_tuple(row, clients) for row in cls.projects_raw(query)]

    @classmethod
    def project(cls, record_id: int):
        row = cls.project_raw(record_id)
        return cls._project_detail_tuple(row) if row else None

    @classmethod
    def project_by_code(cls, code: str):
        target = str(code or "").strip().casefold()
        for row in cls.projects_raw(code):
            if str(row.get("code") or "").strip().casefold() == target:
                return cls._project_detail_tuple(row)
        return None

    @staticmethod
    def _project_list_tuple(row: Dict[str, Any], clients: Dict[int, str]):
        client_id = int(row.get("id_client") or 0)
        return (
            int(row["id_project"]),
            clients.get(client_id, f"Cliente #{client_id}"),
            str(row.get("unit") or ""),
            str(row.get("contract") or ""),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("start_date") or ""),
            str(row.get("end_date") or ""),
            str(row.get("status") or "ACTIVO"),
        )

    @staticmethod
    def _project_detail_tuple(row: Dict[str, Any]):
        return (
            int(row["id_project"]),
            int(row["id_contract"]),
            int(row["id_unit"]),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("start_date") or ""),
            str(row.get("end_date") or ""),
            str(row.get("status") or "ACTIVO"),
        )

    @classmethod
    def create_project(cls, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(lambda: cls._client().create_project(payload))

    @classmethod
    def update_project(cls, record_id: int, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_project(int(record_id), payload)
        )

    # ------------------------------------------------------------------
    # Colaboradores
    # ------------------------------------------------------------------
    @classmethod
    def collaborators_raw(cls, query: str = "") -> list[Dict[str, Any]]:
        cls.require_central()
        return cls._execute(
            lambda: cls._client().list_collaborators(
                query=query,
                include_inactive=True,
            )
        )

    @classmethod
    def collaborator_raw(cls, record_id: int) -> Dict[str, Any]:
        cls.require_central()
        return cls._execute(lambda: cls._client().get_collaborator(int(record_id)))

    @classmethod
    def collaborators(cls, query: str = "", status: str | None = None):
        rows = cls.collaborators_raw(query)
        normalized_status = str(status or "").strip().upper()
        if normalized_status:
            rows = [
                row
                for row in rows
                if str(row.get("status") or "ACTIVO").upper() == normalized_status
            ]
        return [cls._collaborator_tuple(row) for row in rows]

    @classmethod
    def collaborator(cls, record_id: int):
        row = cls.collaborator_raw(record_id)
        return cls._collaborator_tuple(row) if row else None

    @classmethod
    def collaborator_by_dni(cls, dni: str):
        target = str(dni or "").strip()
        for row in cls.collaborators_raw(target):
            if str(row.get("dni") or "").strip() == target:
                return cls._collaborator_tuple(row)
        return None

    @classmethod
    def collaborator_by_email(cls, email: str):
        target = str(email or "").strip().casefold()
        if not target:
            return None
        for row in cls.collaborators_raw(email):
            if str(row.get("email") or "").strip().casefold() == target:
                return cls._collaborator_tuple(row)
        return None

    @staticmethod
    def _collaborator_tuple(row: Dict[str, Any]):
        return (
            int(row["id_collaborator"]),
            str(row.get("dni") or ""),
            str(row.get("first_names") or ""),
            str(row.get("paternal_last_name") or ""),
            str(row.get("maternal_last_name") or ""),
            str(row.get("birth_date") or ""),
            str(row.get("email") or ""),
            str(row.get("phone") or ""),
            str(row.get("mainin_join_date") or ""),
            str(row.get("status") or "ACTIVO"),
            str(row.get("created_at_legacy") or ""),
            str(row.get("updated_at_legacy") or ""),
        )

    @classmethod
    def create_collaborator(cls, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(lambda: cls._client().create_collaborator(payload))

    @classmethod
    def update_collaborator(cls, record_id: int, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_collaborator(int(record_id), payload)
        )

    @classmethod
    def collaborator_has_participations(cls, record_id: int) -> bool:
        cls.require_central()
        rows = cls._execute(
            lambda: cls._client().list_participations(
                collaborator_id=int(record_id),
                include_inactive=True,
            )
        )
        return bool(rows)

    # ------------------------------------------------------------------
    # Experiencias
    # ------------------------------------------------------------------
    @classmethod
    def participations_raw(cls, query: str = "") -> list[Dict[str, Any]]:
        cls.require_central()
        return cls._execute(
            lambda: cls._client().list_participations(
                query=query,
                include_inactive=True,
            )
        )

    @classmethod
    def participation_raw(cls, record_id: int) -> Dict[str, Any]:
        cls.require_central()
        return cls._execute(lambda: cls._client().get_participation(int(record_id)))

    @classmethod
    def participations(cls, query: str = ""):
        project_codes = {
            int(row["id_project"]): str(row.get("code") or "")
            for row in cls.projects_raw()
        }
        return [
            cls._participation_list_tuple(row, project_codes)
            for row in cls.participations_raw(query)
        ]

    @classmethod
    def participation(cls, record_id: int):
        row = cls.participation_raw(record_id)
        return cls._participation_detail_tuple(row) if row else None

    @classmethod
    def _participation_list_tuple(
        cls,
        row: Dict[str, Any],
        project_codes: Dict[int, str],
    ):
        project_id = int(row.get("id_project") or 0)
        project_code = project_codes.get(project_id, "")
        project_name = str(row.get("project") or "")
        project_label = f"{project_code} - {project_name}".strip(" -")
        collaborator_label = (
            f"{row.get('dni') or ''} - {row.get('collaborator') or ''}"
        ).strip(" -")
        return (
            int(row["id_participation"]),
            int(row["id_collaborator"]),
            project_id,
            int(row["id_position"]),
            collaborator_label,
            project_label,
            str(row.get("position") or ""),
            str(row.get("start_date") or ""),
            str(row.get("end_date") or ""),
            row.get("days_worked"),
            str(row.get("shift") or ""),
            str(row.get("supervisor") or ""),
            str(row.get("observations") or ""),
            str(row.get("performance") or ""),
        )

    @staticmethod
    def _participation_detail_tuple(row: Dict[str, Any]):
        return (
            int(row["id_participation"]),
            int(row["id_collaborator"]),
            int(row["id_project"]),
            int(row["id_position"]),
            str(row.get("start_date") or ""),
            str(row.get("end_date") or ""),
            row.get("days_worked"),
            str(row.get("shift") or ""),
            str(row.get("supervisor") or ""),
            str(row.get("observations") or ""),
            str(row.get("performance") or ""),
        )

    @classmethod
    def create_participation(cls, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(lambda: cls._client().create_participation(payload))

    @classmethod
    def update_participation(cls, record_id: int, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_participation(int(record_id), payload)
        )

    # ------------------------------------------------------------------
    # Certificaciones
    # ------------------------------------------------------------------
    @classmethod
    def certification_types_raw(cls, query: str = "") -> list[Dict[str, Any]]:
        cls.require_central()
        return cls._execute(
            lambda: cls._client().list_certification_types(
                query=query,
                include_inactive=True,
            )
        )

    @classmethod
    def certification_type_raw(cls, record_id: int) -> Dict[str, Any]:
        cls.require_central()
        return cls._execute(
            lambda: cls._client().get_certification_type(int(record_id))
        )

    @classmethod
    def certification_types(cls, only_active: bool = False):
        rows = cls.certification_types_raw()
        if only_active:
            rows = [
                row
                for row in rows
                if str(row.get("status") or "ACTIVO").upper() == "ACTIVO"
            ]
        return [cls._certification_type_tuple(row) for row in rows]

    @staticmethod
    def _certification_type_tuple(row: Dict[str, Any]):
        return (
            int(row["id_certification_type"]),
            str(row.get("code") or ""),
            str(row.get("name") or ""),
            str(row.get("category") or ""),
            1 if bool(row.get("requires_expiration")) else 0,
            str(row.get("description") or ""),
            str(row.get("status") or "ACTIVO"),
        )

    @classmethod
    def certifications_raw(
        cls,
        query: str = "",
        collaborator_id: int | None = None,
    ) -> list[Dict[str, Any]]:
        cls.require_central()
        return cls._execute(
            lambda: cls._client().list_certifications(
                query=query,
                collaborator_id=collaborator_id,
                include_inactive=True,
            )
        )

    @classmethod
    def certification_raw(cls, record_id: int) -> Dict[str, Any]:
        cls.require_central()
        return cls._execute(lambda: cls._client().get_certification(int(record_id)))

    @classmethod
    def certifications(
        cls,
        query: str = "",
        status: str = "TODOS",
        category: str = "TODAS",
    ):
        result = []
        for row in cls.certifications_raw(query):
            calculated = cls._certification_status(row)
            if category and category != "TODAS" and str(row.get("category") or "") != category:
                continue
            if status and status != "TODOS" and calculated != status:
                continue
            result.append(cls._certification_list_tuple(row, calculated))
        return result

    @classmethod
    def certification(cls, record_id: int):
        row = cls.certification_raw(record_id)
        return cls._certification_detail_tuple(row) if row else None

    @classmethod
    def certification_indicators(cls):
        values = {"TOTAL": 0, "VIGENTE": 0, "POR VENCER": 0, "VENCIDA": 0, "SIN VIGENCIA": 0}
        for row in cls.certifications_raw():
            values["TOTAL"] += 1
            state = cls._certification_status(row)
            if state in values:
                values[state] += 1
        return values

    @classmethod
    def active_collaborators_for_certification(cls):
        return [
            (
                row[0],
                row[1],
                " ".join(filter(None, [row[3], row[4], row[2]])),
            )
            for row in cls.collaborators(status="ACTIVO")
        ]

    @classmethod
    def _certification_status(cls, row: Dict[str, Any]) -> str:
        if str(row.get("record_status") or "ACTIVO").upper() != "ACTIVO":
            return "INACTIVA"
        expiration_text = cls._fecha_iso(row.get("expiration_date"))
        if not expiration_text:
            return "SIN VIGENCIA"
        try:
            expiration = datetime.strptime(expiration_text, "%Y-%m-%d").date()
        except ValueError:
            return "SIN VIGENCIA"
        today = date.today()
        if expiration < today:
            return "VENCIDA"
        if expiration <= today + timedelta(days=30):
            return "POR VENCER"
        return "VIGENTE"

    @classmethod
    def _certification_list_tuple(cls, row: Dict[str, Any], calculated: str):
        return (
            int(row["id_collaborator_certification"]),
            str(row.get("dni") or ""),
            str(row.get("collaborator") or ""),
            str(row.get("type_code") or ""),
            str(row.get("type_name") or ""),
            str(row.get("category") or ""),
            str(row.get("level") or ""),
            str(row.get("certificate_code") or ""),
            str(row.get("issuer") or ""),
            cls._fecha_visible(row.get("issue_date")),
            cls._fecha_visible(row.get("expiration_date")),
            calculated,
            str(row.get("observations") or ""),
        )

    @staticmethod
    def _certification_detail_tuple(row: Dict[str, Any]):
        return (
            int(row["id_collaborator_certification"]),
            int(row["id_collaborator"]),
            int(row["id_certification_type"]),
            str(row.get("level") or ""),
            str(row.get("certificate_code") or ""),
            str(row.get("issuer") or ""),
            str(row.get("issue_date") or ""),
            str(row.get("expiration_date") or ""),
            str(row.get("observations") or ""),
            str(row.get("record_status") or "ACTIVO"),
        )

    @classmethod
    def create_certification_type(cls, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(lambda: cls._client().create_certification_type(payload))

    @classmethod
    def update_certification_type(cls, record_id: int, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_certification_type(int(record_id), payload)
        )

    @classmethod
    def create_certification(cls, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(lambda: cls._client().create_certification(payload))

    @classmethod
    def update_certification(cls, record_id: int, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_certification(int(record_id), payload)
        )

    # ------------------------------------------------------------------
    # Seguridad central (consulta durante Etapa 7)
    # ------------------------------------------------------------------
    @classmethod
    def users(cls):
        cls.require_central()
        rows = cls._execute(lambda: cls._client().list_central_users())
        return [
            {
                "idUsuario": int(row["id_user"]),
                "usuario": str(row.get("username") or ""),
                "nombres": str(row.get("first_names") or ""),
                "apellidos": str(row.get("last_names") or ""),
                "correo": str(row.get("email") or ""),
                "estado": str(row.get("status") or "ACTIVO"),
                "fechaCreacion": str(row.get("created_at_legacy") or ""),
                "ultimoAcceso": str(row.get("last_access_legacy") or ""),
                "rol": str(row.get("role") or "SIN ROL"),
            }
            for row in rows
        ]

    @classmethod
    def roles(cls):
        cls.require_central()
        rows = cls._execute(lambda: cls._client().list_central_roles())
        return [
            {
                "idRol": int(row["id_role"]),
                "codigo": str(row.get("code") or ""),
                "nombre": str(row.get("name") or ""),
                "descripcion": str(row.get("description") or ""),
                "estado": str(row.get("status") or "ACTIVO"),
            }
            for row in rows
        ]

    @classmethod
    def user(cls, record_id: int):
        cls.require_central()
        row = cls._execute(lambda: cls._client().get_central_user(int(record_id)))
        if not row:
            return None
        return {
            "idUsuario": int(row["id_user"]),
            "usuario": str(row.get("username") or ""),
            "nombres": str(row.get("first_names") or ""),
            "apellidos": str(row.get("last_names") or ""),
            "correo": str(row.get("email") or ""),
            "estado": str(row.get("status") or "ACTIVO"),
            "fechaCreacion": str(row.get("created_at_legacy") or ""),
            "ultimoAcceso": str(row.get("last_access_legacy") or ""),
            "rol": str(row.get("role") or "SIN ROL"),
        }

    @classmethod
    def create_user(cls, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(lambda: cls._client().create_central_user(payload))

    @classmethod
    def update_user(cls, record_id: int, payload: Dict[str, Any]):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_central_user(int(record_id), payload)
        )

    @classmethod
    def reset_user_password(
        cls,
        record_id: int,
        password: str,
        revoke_sessions: bool = True,
    ):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().reset_central_user_password(
                int(record_id),
                password,
                revoke_sessions,
            )
        )

    @classmethod
    def permissions(cls):
        cls.require_central()
        return cls._execute(lambda: cls._client().list_central_permissions())

    @classmethod
    def role_permissions(cls, role_id: int):
        cls.require_central()
        result = cls._execute(
            lambda: cls._client().get_central_role_permissions(int(role_id))
        )
        return list(result.get("permission_codes") or [])

    @classmethod
    def update_role_permissions(cls, role_id: int, permission_codes: list[str]):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_central_role_permissions(
                int(role_id),
                permission_codes,
            )
        )

    @classmethod
    def devices(cls):
        cls.require_central()
        return cls._execute(lambda: cls._client().list_devices())

    @classmethod
    def update_device_status(cls, device_code: str, status: str):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().update_device_status(device_code, status)
        )

    @classmethod
    def sessions(cls):
        cls.require_central()
        return cls._execute(lambda: cls._client().list_central_sessions())

    @classmethod
    def revoke_session(cls, session_id: int, reason: str = "Revocación administrativa"):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().revoke_central_session(int(session_id), reason)
        )

    @classmethod
    def revoke_user_sessions(cls, user_id: int, reason: str = "Revocación administrativa"):
        cls.require_write()
        return cls._execute(
            lambda: cls._client().revoke_central_user_sessions(int(user_id), reason)
        )

    @classmethod
    def audit(cls, limit: int = 500, query: str = ""):
        cls.require_central()
        rows = cls._execute(
            lambda: cls._client().list_central_audit(limit=limit, query=query)
        )
        return [
            {
                "fechaHora": str(row.get("created_at") or ""),
                "usuario": str(row.get("username") or ""),
                "modulo": str(row.get("module") or "API CENTRAL"),
                "accion": str(row.get("action") or ""),
                "entidad": str(row.get("entity") or ""),
                "registroId": str(row.get("record_id") or ""),
                "detalle": str(row.get("detail") or ""),
                "equipo": str(row.get("device_code") or ""),
            }
            for row in rows
        ]

    @classmethod
    def _client_names(cls) -> Dict[int, str]:
        try:
            rows = cls._client().list_catalog("clientes", include_inactive=True)
        except ApiConnectionError as error:
            CentralSession.mark_error(error)
            raise CentralWorkforceModeError(str(error)) from error
        return {
            int(row["id_client"]): str(row.get("name") or "")
            for row in rows
        }
