from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from sqlalchemy import select

from config.version import APP_NAME, CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION
from server import SERVER_API_VERSION
from server.auth_provider import CentralAuthProvider
from server.catalog_service import (
    CatalogConflictError,
    CatalogReferenceError,
    CentralCatalogService,
)
from server.database import CentralDatabase
from server.snapshot_service import CentralSnapshotService
from server.backup_service import CentralBackupError, CentralBackupService
from server.workforce_service import (
    CentralWorkforceService,
    WorkforceConflictError,
    WorkforceReferenceError,
    WorkforceValidationError,
)
from server.technical_catalog_service import (
    CentralTechnicalCatalogService,
    TechnicalCatalogConflictError,
)
from server.models import (
    ApiAudit,
    CentralCertificationType,
    CentralCollaborator,
    CentralCollaboratorCertification,
    CentralParticipation,
    CentralPermission,
    CentralProject,
    CentralRole,
    CentralUser,
    CentralUserRole,
    Device,
    MigrationRun,
    RefreshSession,
    CentralEquipment,
    CentralTechnicalActivity,
)
from server.schemas import (
    CentralUserStatusPayload,
    CertificationTypePayload,
    CollaboratorCertificationPayload,
    CollaboratorPayload,
    ClientPayload,
    ContractPayload,
    DeviceStatusUpdate,
    LoginRequest,
    LogoutRequest,
    MiningUnitPayload,
    ParticipationPayload,
    PositionPayload,
    ProjectPayload,
    RefreshRequest,
    SpecialtyPayload,
    TokenResponse,
    EquipmentPayload,
    TechnicalActivityPayload,
)
from server.security import TokenService
from server.settings import ServerSettings


def _remote_address(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    if forwarded:
        return forwarded
    return request.client.host if request.client else ""


def create_app(settings: Optional[ServerSettings] = None) -> FastAPI:
    cfg = settings or ServerSettings.load()
    central_db = CentralDatabase(cfg)
    central_db.initialize()
    auth_provider = CentralAuthProvider(central_db, cfg.legacy_sqlite_path)
    tokens = TokenService(cfg)

    app = FastAPI(
        title=f"{APP_NAME} Central API",
        version=SERVER_API_VERSION,
        docs_url="/docs" if cfg.environment != "production" else None,
        redoc_url=None,
    )
    app.state.settings = cfg
    app.state.central_db = central_db
    app.state.auth_provider = auth_provider
    app.state.token_service = tokens

    def audit(
        request: Request,
        action: str,
        result: str,
        detail: str = "",
        user: Optional[Dict[str, Any]] = None,
        device_code: str = "",
    ) -> None:
        try:
            with central_db.session() as db:
                db.add(
                    ApiAudit(
                        user_id=int(user["idUsuario"]) if user else None,
                        username=str(user.get("usuario") or "ANONIMO") if user else "ANONIMO",
                        device_code=device_code,
                        remote_address=_remote_address(request),
                        action=action,
                        result=result,
                        detail=detail[:4000],
                    )
                )
        except Exception:
            pass

    def bearer_token(authorization: Optional[str] = Header(default=None)) -> str:
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token requerido")
        return authorization.split(" ", 1)[1].strip()

    def current_user(token: str = Depends(bearer_token)) -> Dict[str, Any]:
        try:
            payload = tokens.decode(token, "access")
        except jwt.PyJWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido o vencido") from exc
        user = {
            "idUsuario": int(payload["sub"]),
            "usuario": str(payload.get("username") or ""),
            "rol": str(payload.get("role") or "SIN ROL"),
            "permisos": list(payload.get("permissions") or []),
            "device": str(payload.get("device") or ""),
        }
        device_code = user["device"]
        if device_code:
            with central_db.session() as db:
                device = db.scalar(select(Device).where(Device.device_code == device_code))
                if device is not None and device.status == "BLOQUEADO":
                    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Dispositivo bloqueado")
                if cfg.require_approved_devices and (device is None or device.status != "AUTORIZADO"):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Dispositivo pendiente de autorización",
                    )
                if device is not None:
                    device.last_seen_at = datetime.now(timezone.utc)
        return user

    def require_admin(user: Dict[str, Any] = Depends(current_user)) -> Dict[str, Any]:
        permisos = set(user.get("permisos") or [])
        if user.get("rol") != "ADMINISTRADOR" and "SISTEMA.ADMIN" not in permisos:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permiso administrativo requerido")
        return user

    def require_permission(code: str) -> Callable:
        def dependency(user: Dict[str, Any] = Depends(current_user)) -> Dict[str, Any]:
            permissions = set(user.get("permisos") or [])
            if user.get("rol") == "ADMINISTRADOR" or "SISTEMA.ADMIN" in permissions or code in permissions:
                return user
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Permiso requerido: {code}")
        return dependency

    def require_derived_access(
        user: Dict[str, Any] = Depends(current_user),
    ) -> Dict[str, Any]:
        permissions = set(user.get("permisos") or [])
        derived_permissions = {
            "IMPORTACION.VER", "CUADRILLA.VER", "CONSULTAS.VER",
            "RANKING.VER", "PLANIFICADOR.VER", "CALIDAD.VER",
            "REPORTES.VER", "BACKUP.VER", "COLABORADORES.VER",
        }
        if (
            user.get("rol") == "ADMINISTRADOR"
            or "SISTEMA.ADMIN" in permissions
            or permissions.intersection(derived_permissions)
        ):
            return user
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El usuario no tiene permiso para los módulos derivados centrales.",
        )

    def _catalog_list(catalog: str, query: str, include_inactive: bool):
        with central_db.session() as db:
            return CentralCatalogService.list(db, catalog, query, include_inactive)

    def _catalog_get(catalog: str, record_id: int):
        with central_db.session() as db:
            row = CentralCatalogService.get(db, catalog, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registro no encontrado")
            return row

    def _catalog_create(catalog: str, payload, request: Request, user: Dict[str, Any]):
        try:
            with central_db.session() as db:
                row = CentralCatalogService.create(db, catalog, payload.model_dump())
        except CatalogConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        except CatalogReferenceError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        audit(request, f"CENTRAL_{catalog.upper()}_CREATE", "OK", str(row), user, user.get("device", ""))
        return row

    def _catalog_update(catalog: str, record_id: int, payload, request: Request, user: Dict[str, Any]):
        try:
            with central_db.session() as db:
                row = CentralCatalogService.update(db, catalog, record_id, payload.model_dump())
                if not row:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registro no encontrado")
        except CatalogConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        except CatalogReferenceError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        audit(request, f"CENTRAL_{catalog.upper()}_UPDATE", "OK", str(row), user, user.get("device", ""))
        return row

    def _workforce_error(exc: Exception) -> HTTPException:
        if isinstance(exc, WorkforceConflictError):
            return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        if isinstance(exc, (WorkforceReferenceError, WorkforceValidationError)):
            return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
        return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno de operación central")

    def _workforce_write(action: str, request: Request, user: Dict[str, Any], operation):
        try:
            row = operation()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registro no encontrado")
        except HTTPException:
            raise
        except (WorkforceConflictError, WorkforceReferenceError, WorkforceValidationError) as exc:
            raise _workforce_error(exc) from exc
        audit(request, action, "OK", str(row), user, user.get("device", ""))
        return row

    @app.get("/api/v1/health")
    def health() -> Dict[str, Any]:
        with central_db.session() as db:
            central_users = len(db.scalars(select(CentralUser.id_user)).all())
            central_clients = len(db.scalars(select(CentralCatalogService.MODEL_MAP["clientes"].id_client)).all())
            central_projects = len(db.scalars(select(CentralProject.id_project)).all())
            central_collaborators = len(db.scalars(select(CentralCollaborator.id_collaborator)).all())
            central_participations = len(db.scalars(select(CentralParticipation.id_participation)).all())
            central_certifications = len(db.scalars(select(CentralCollaboratorCertification.id_collaborator_certification)).all())
            central_equipment = len(db.scalars(select(CentralEquipment.id_equipment)).all())
            central_activities = len(db.scalars(select(CentralTechnicalActivity.id_activity)).all())
        return {
            "status": "ok" if central_db.ping() else "degraded",
            "app": APP_NAME,
            "desktop_version": DISPLAY_VERSION,
            "source_version": VERSION,
            "central_architecture": CENTRAL_ARCHITECTURE_VERSION,
            "api_version": SERVER_API_VERSION,
            "database": "available" if central_db.ping() else "unavailable",
            "database_engine": central_db.engine.dialect.name,
            "authentication": "central" if central_users else "legacy_transition",
            "central_users": central_users,
            "central_clients": central_clients,
            "central_projects": central_projects,
            "central_collaborators": central_collaborators,
            "central_participations": central_participations,
            "central_certifications": central_certifications,
            "central_equipment": central_equipment,
            "central_technical_activities": central_activities,
            "legacy_auth": "available" if auth_provider.legacy.available() else "unavailable",
            "utc": datetime.now(timezone.utc).isoformat(),
        }

    @app.post("/api/v1/auth/login", response_model=TokenResponse)
    def login(payload: LoginRequest, request: Request) -> TokenResponse:
        user = auth_provider.authenticate(payload.username, payload.password)
        if not user:
            audit(request, "AUTH_LOGIN", "DENEGADO", "Credenciales inválidas", device_code=payload.device.code)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario o contraseña incorrectos")

        with central_db.session() as db:
            device = db.scalar(select(Device).where(Device.device_code == payload.device.code))
            if device is None:
                device = Device(
                    device_code=payload.device.code,
                    name=payload.device.name,
                    operating_system=payload.device.operating_system,
                    app_version=payload.device.app_version,
                    status="PENDIENTE" if cfg.require_approved_devices else "AUTORIZADO",
                )
                db.add(device)
                db.flush()
            else:
                device.name = payload.device.name
                device.operating_system = payload.device.operating_system
                device.app_version = payload.device.app_version
                device.last_seen_at = datetime.now(timezone.utc)

            if device.status == "BLOQUEADO":
                audit(request, "AUTH_LOGIN", "DENEGADO", "Dispositivo bloqueado", user, device.device_code)
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Dispositivo bloqueado")
            if cfg.require_approved_devices and device.status != "AUTORIZADO":
                audit(request, "AUTH_LOGIN", "PENDIENTE", "Dispositivo pendiente", user, device.device_code)
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Dispositivo pendiente de autorización")

            access_token = tokens.create_access_token(user, device.device_code)
            refresh_token, refresh_exp = tokens.create_refresh_token(user, device.device_code)
            db.add(
                RefreshSession(
                    user_id=user["idUsuario"],
                    username=user["usuario"],
                    device_code=device.device_code,
                    token_hash=tokens.token_hash(refresh_token),
                    expires_at=refresh_exp,
                )
            )
            device_status = device.status

        audit(request, "AUTH_LOGIN", "OK", f"Inicio central ({user.get('fuenteAutenticacion', '')})", user, payload.device.code)
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in_seconds=cfg.access_token_minutes * 60,
            user=user,
            device_status=device_status,
        )

    @app.post("/api/v1/auth/refresh")
    def refresh(payload: RefreshRequest, request: Request) -> Dict[str, Any]:
        try:
            decoded = tokens.decode(payload.refresh_token, "refresh")
        except jwt.PyJWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token inválido") from exc
        token_hash = tokens.token_hash(payload.refresh_token)
        with central_db.session() as db:
            session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash))
            if session is None or session.revoked:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesión revocada")
            expires = session.expires_at
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=timezone.utc)
            if expires < datetime.now(timezone.utc):
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesión vencida")
            device = db.scalar(select(Device).where(Device.device_code == session.device_code))
            if device is not None and device.status == "BLOQUEADO":
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Dispositivo bloqueado")

        user = auth_provider.get_user(int(decoded["sub"]))
        if user is None:
            user = {
                "idUsuario": int(decoded["sub"]),
                "usuario": str(decoded.get("username") or ""),
                "rol": str(decoded.get("role") or "SIN ROL"),
                "permisos": list(decoded.get("permissions") or []),
            }
        access = tokens.create_access_token(user, str(decoded.get("device") or ""))
        audit(request, "AUTH_REFRESH", "OK", user=user, device_code=str(decoded.get("device") or ""))
        return {"access_token": access, "token_type": "bearer", "expires_in_seconds": cfg.access_token_minutes * 60}

    @app.get("/api/v1/auth/me")
    def me(user: Dict[str, Any] = Depends(current_user)) -> Dict[str, Any]:
        return user

    @app.post("/api/v1/auth/logout")
    def logout(payload: LogoutRequest, request: Request, user: Dict[str, Any] = Depends(current_user)) -> Dict[str, str]:
        token_hash = tokens.token_hash(payload.refresh_token)
        with central_db.session() as db:
            session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash))
            if session is not None:
                session.revoked = True
        audit(request, "AUTH_LOGOUT", "OK", user=user, device_code=str(user.get("device") or ""))
        return {"status": "ok"}

    @app.get("/api/v1/devices")
    def list_devices(_user: Dict[str, Any] = Depends(require_admin)) -> list[Dict[str, Any]]:
        with central_db.session() as db:
            rows = db.scalars(select(Device).order_by(Device.created_at.desc())).all()
            return [
                {
                    "id": row.id,
                    "device_code": row.device_code,
                    "name": row.name,
                    "operating_system": row.operating_system,
                    "app_version": row.app_version,
                    "status": row.status,
                    "created_at": row.created_at,
                    "last_seen_at": row.last_seen_at,
                }
                for row in rows
            ]

    @app.patch("/api/v1/devices/{device_code}")
    def update_device(
        device_code: str,
        payload: DeviceStatusUpdate,
        request: Request,
        user: Dict[str, Any] = Depends(require_admin),
    ) -> Dict[str, str]:
        with central_db.session() as db:
            device = db.scalar(select(Device).where(Device.device_code == device_code))
            if device is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispositivo no encontrado")
            device.status = payload.status
        audit(request, "DEVICE_STATUS", "OK", f"{device_code} -> {payload.status}", user, device_code)
        return {"device_code": device_code, "status": payload.status}

    # Seguridad central migrada.
    @app.get("/api/v1/security/roles")
    def list_roles(_user: Dict[str, Any] = Depends(require_admin)):
        with central_db.session() as db:
            rows = db.scalars(select(CentralRole).order_by(CentralRole.name)).all()
            return [
                {"id_role": row.id_role, "code": row.code, "name": row.name, "description": row.description, "status": row.status}
                for row in rows
            ]

    @app.get("/api/v1/security/users")
    def list_users(_user: Dict[str, Any] = Depends(require_admin)):
        with central_db.session() as db:
            rows = db.scalars(select(CentralUser).order_by(CentralUser.last_names, CentralUser.first_names)).all()
            result = []
            for row in rows:
                role = db.scalar(
                    select(CentralRole.code)
                    .join(CentralUserRole, CentralUserRole.id_role == CentralRole.id_role)
                    .where(CentralUserRole.id_user == row.id_user)
                    .limit(1)
                )
                result.append({
                    "id_user": row.id_user,
                    "username": row.username,
                    "first_names": row.first_names,
                    "last_names": row.last_names,
                    "email": row.email,
                    "status": row.status,
                    "created_at_legacy": row.created_at_legacy,
                    "last_access_legacy": row.last_access_legacy,
                    "role": role or "SIN ROL",
                })
            return result

    @app.get("/api/v1/security/audit")
    def list_security_audit(
        limit: int = Query(default=500, ge=1, le=5000),
        q: str = Query(default=""),
        _user: Dict[str, Any] = Depends(require_admin),
    ):
        with central_db.session() as db:
            statement = select(ApiAudit)
            search = str(q or "").strip()
            if search:
                pattern = f"%{search}%"
                statement = statement.where(
                    ApiAudit.username.ilike(pattern)
                    | ApiAudit.action.ilike(pattern)
                    | ApiAudit.detail.ilike(pattern)
                    | ApiAudit.device_code.ilike(pattern)
                )
            rows = db.scalars(
                statement.order_by(ApiAudit.created_at.desc()).limit(int(limit))
            ).all()
            result = []
            for row in rows:
                action = str(row.action or "")
                module = (
                    "SEGURIDAD"
                    if action.startswith(("AUTH_", "DEVICE_", "CENTRAL_USER"))
                    else "API CENTRAL"
                )
                entity = (
                    "Usuario" if "USER" in action
                    else ("Dispositivo" if "DEVICE" in action else "")
                )
                result.append({
                    "id": row.id,
                    "created_at": row.created_at.isoformat() if row.created_at else "",
                    "username": row.username,
                    "module": module,
                    "action": action,
                    "entity": entity,
                    "record_id": "",
                    "detail": row.detail,
                    "device_code": row.device_code,
                    "remote_address": row.remote_address,
                    "result": row.result,
                })
            return result

    @app.patch("/api/v1/security/users/{user_id}/status")
    def update_user_status(
        user_id: int,
        payload: CentralUserStatusPayload,
        request: Request,
        user: Dict[str, Any] = Depends(require_admin),
    ):
        with central_db.session() as db:
            target = db.get(CentralUser, user_id)
            if target is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
            target.status = payload.status
        audit(request, "CENTRAL_USER_STATUS", "OK", f"{user_id} -> {payload.status}", user, user.get("device", ""))
        return {"id_user": user_id, "status": payload.status}

    @app.get("/api/v1/migration/status")
    def migration_status(_user: Dict[str, Any] = Depends(require_admin)):
        with central_db.session() as db:
            rows = db.scalars(select(MigrationRun).order_by(MigrationRun.started_at.desc()).limit(20)).all()
            return [
                {
                    "id": row.id,
                    "source_path": row.source_path,
                    "status": row.status,
                    "detail": row.detail,
                    "started_at": row.started_at,
                    "finished_at": row.finished_at,
                }
                for row in rows
            ]

    # Catálogos centrales: lectura por permiso; escritura restringida al administrador en alpha2.
    @app.get("/api/v1/catalogs/clientes")
    def list_clients(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_permission("CLIENTES.VER"))):
        return _catalog_list("clientes", q, include_inactive)

    @app.get("/api/v1/catalogs/clientes/{record_id}")
    def get_client(record_id: int, _u=Depends(require_permission("CLIENTES.VER"))):
        return _catalog_get("clientes", record_id)

    @app.post("/api/v1/catalogs/clientes", status_code=status.HTTP_201_CREATED)
    def create_client(payload: ClientPayload, request: Request, user=Depends(require_admin)):
        return _catalog_create("clientes", payload, request, user)

    @app.patch("/api/v1/catalogs/clientes/{record_id}")
    def update_client(record_id: int, payload: ClientPayload, request: Request, user=Depends(require_admin)):
        return _catalog_update("clientes", record_id, payload, request, user)

    @app.get("/api/v1/catalogs/unidades")
    def list_units(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_permission("UNIDADES.VER"))):
        return _catalog_list("unidades", q, include_inactive)

    @app.get("/api/v1/catalogs/unidades/{record_id}")
    def get_unit(record_id: int, _u=Depends(require_permission("UNIDADES.VER"))):
        return _catalog_get("unidades", record_id)

    @app.post("/api/v1/catalogs/unidades", status_code=status.HTTP_201_CREATED)
    def create_unit(payload: MiningUnitPayload, request: Request, user=Depends(require_admin)):
        return _catalog_create("unidades", payload, request, user)

    @app.patch("/api/v1/catalogs/unidades/{record_id}")
    def update_unit(record_id: int, payload: MiningUnitPayload, request: Request, user=Depends(require_admin)):
        return _catalog_update("unidades", record_id, payload, request, user)

    @app.get("/api/v1/catalogs/contratos")
    def list_contracts(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_permission("CONTRATOS.VER"))):
        return _catalog_list("contratos", q, include_inactive)

    @app.get("/api/v1/catalogs/contratos/{record_id}")
    def get_contract(record_id: int, _u=Depends(require_permission("CONTRATOS.VER"))):
        return _catalog_get("contratos", record_id)

    @app.post("/api/v1/catalogs/contratos", status_code=status.HTTP_201_CREATED)
    def create_contract(payload: ContractPayload, request: Request, user=Depends(require_admin)):
        return _catalog_create("contratos", payload, request, user)

    @app.patch("/api/v1/catalogs/contratos/{record_id}")
    def update_contract(record_id: int, payload: ContractPayload, request: Request, user=Depends(require_admin)):
        return _catalog_update("contratos", record_id, payload, request, user)

    @app.get("/api/v1/catalogs/especialidades")
    def list_specialties(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_permission("ESPECIALIDADES.VER"))):
        return _catalog_list("especialidades", q, include_inactive)

    @app.get("/api/v1/catalogs/especialidades/{record_id}")
    def get_specialty(record_id: int, _u=Depends(require_permission("ESPECIALIDADES.VER"))):
        return _catalog_get("especialidades", record_id)

    @app.post("/api/v1/catalogs/especialidades", status_code=status.HTTP_201_CREATED)
    def create_specialty(payload: SpecialtyPayload, request: Request, user=Depends(require_admin)):
        return _catalog_create("especialidades", payload, request, user)

    @app.patch("/api/v1/catalogs/especialidades/{record_id}")
    def update_specialty(record_id: int, payload: SpecialtyPayload, request: Request, user=Depends(require_admin)):
        return _catalog_update("especialidades", record_id, payload, request, user)

    @app.get("/api/v1/catalogs/cargos")
    def list_positions(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_permission("CARGOS.VER"))):
        return _catalog_list("cargos", q, include_inactive)

    @app.get("/api/v1/catalogs/cargos/{record_id}")
    def get_position(record_id: int, _u=Depends(require_permission("CARGOS.VER"))):
        return _catalog_get("cargos", record_id)

    @app.post("/api/v1/catalogs/cargos", status_code=status.HTTP_201_CREATED)
    def create_position(payload: PositionPayload, request: Request, user=Depends(require_admin)):
        return _catalog_create("cargos", payload, request, user)

    @app.patch("/api/v1/catalogs/cargos/{record_id}")
    def update_position(record_id: int, payload: PositionPayload, request: Request, user=Depends(require_admin)):
        return _catalog_update("cargos", record_id, payload, request, user)

    # Núcleo operativo central: Etapa 3. La interfaz de escritorio permanece en LOCAL.
    # Catálogo técnico central. La GUI usa solo lectura en PRUEBA CENTRAL.
    @app.get("/api/v1/technical/equipment")
    def list_technical_equipment(
        q: str = Query(default=""),
        include_inactive: bool = False,
        _u=Depends(require_permission("CATALOGO_TECNICO.VER")),
    ):
        with central_db.session() as db:
            return CentralTechnicalCatalogService.list_equipment(db, q, include_inactive)

    @app.get("/api/v1/technical/equipment/{record_id}")
    def get_technical_equipment(record_id: int, _u=Depends(require_permission("CATALOGO_TECNICO.VER"))):
        with central_db.session() as db:
            row = CentralTechnicalCatalogService.get_equipment(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipo no encontrado")
            return row

    @app.post("/api/v1/technical/equipment", status_code=status.HTTP_201_CREATED)
    def create_technical_equipment(payload: EquipmentPayload, request: Request, user=Depends(require_admin)):
        try:
            with central_db.session() as db:
                row = CentralTechnicalCatalogService.create_equipment(db, payload.model_dump())
        except TechnicalCatalogConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        audit(request, "CENTRAL_EQUIPMENT_CREATE", "OK", str(row), user, user.get("device", ""))
        return row

    @app.patch("/api/v1/technical/equipment/{record_id}")
    def update_technical_equipment(record_id: int, payload: EquipmentPayload, request: Request, user=Depends(require_admin)):
        try:
            with central_db.session() as db:
                row = CentralTechnicalCatalogService.update_equipment(db, record_id, payload.model_dump())
                if not row:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipo no encontrado")
        except TechnicalCatalogConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        audit(request, "CENTRAL_EQUIPMENT_UPDATE", "OK", str(row), user, user.get("device", ""))
        return row

    @app.get("/api/v1/technical/activities")
    def list_technical_activities(
        q: str = Query(default=""),
        include_inactive: bool = False,
        _u=Depends(require_permission("CATALOGO_TECNICO.VER")),
    ):
        with central_db.session() as db:
            return CentralTechnicalCatalogService.list_activities(db, q, include_inactive)

    @app.get("/api/v1/technical/activities/{record_id}")
    def get_technical_activity(record_id: int, _u=Depends(require_permission("CATALOGO_TECNICO.VER"))):
        with central_db.session() as db:
            row = CentralTechnicalCatalogService.get_activity(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Actividad técnica no encontrada")
            return row

    @app.post("/api/v1/technical/activities", status_code=status.HTTP_201_CREATED)
    def create_technical_activity(payload: TechnicalActivityPayload, request: Request, user=Depends(require_admin)):
        try:
            with central_db.session() as db:
                row = CentralTechnicalCatalogService.create_activity(db, payload.model_dump())
        except TechnicalCatalogConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        audit(request, "CENTRAL_TECHNICAL_ACTIVITY_CREATE", "OK", str(row), user, user.get("device", ""))
        return row

    @app.patch("/api/v1/technical/activities/{record_id}")
    def update_technical_activity(record_id: int, payload: TechnicalActivityPayload, request: Request, user=Depends(require_admin)):
        try:
            with central_db.session() as db:
                row = CentralTechnicalCatalogService.update_activity(db, record_id, payload.model_dump())
                if not row:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Actividad técnica no encontrada")
        except TechnicalCatalogConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        audit(request, "CENTRAL_TECHNICAL_ACTIVITY_UPDATE", "OK", str(row), user, user.get("device", ""))
        return row

    @app.get("/api/v1/projects")
    def list_projects(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_permission("PROYECTOS.VER"))):
        with central_db.session() as db:
            return CentralWorkforceService.list_projects(db, q, include_inactive)

    @app.get("/api/v1/projects/{record_id}")
    def get_project(record_id: int, _u=Depends(require_permission("PROYECTOS.VER"))):
        with central_db.session() as db:
            row = CentralWorkforceService.get_project(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proyecto no encontrado")
            return row

    @app.post("/api/v1/projects", status_code=status.HTTP_201_CREATED)
    def create_project(payload: ProjectPayload, request: Request, user=Depends(require_admin)):
        return _workforce_write("CENTRAL_PROJECT_CREATE", request, user, lambda: _create_project(payload))

    def _create_project(payload: ProjectPayload):
        with central_db.session() as db:
            return CentralWorkforceService.create_project(db, payload.model_dump())

    @app.patch("/api/v1/projects/{record_id}")
    def update_project(record_id: int, payload: ProjectPayload, request: Request, user=Depends(require_admin)):
        return _workforce_write("CENTRAL_PROJECT_UPDATE", request, user, lambda: _update_project(record_id, payload))

    def _update_project(record_id: int, payload: ProjectPayload):
        with central_db.session() as db:
            return CentralWorkforceService.update_project(db, record_id, payload.model_dump())

    @app.get("/api/v1/collaborators")
    def list_collaborators(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_permission("COLABORADORES.VER"))):
        with central_db.session() as db:
            return CentralWorkforceService.list_collaborators(db, q, include_inactive)

    @app.get("/api/v1/collaborators/{record_id}")
    def get_collaborator(record_id: int, _u=Depends(require_permission("COLABORADORES.VER"))):
        with central_db.session() as db:
            row = CentralWorkforceService.get_collaborator(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Colaborador no encontrado")
            return row

    @app.post("/api/v1/collaborators", status_code=status.HTTP_201_CREATED)
    def create_collaborator(payload: CollaboratorPayload, request: Request, user=Depends(require_admin)):
        return _workforce_write("CENTRAL_COLLABORATOR_CREATE", request, user, lambda: _create_collaborator(payload))

    def _create_collaborator(payload: CollaboratorPayload):
        with central_db.session() as db:
            return CentralWorkforceService.create_collaborator(db, payload.model_dump())

    @app.patch("/api/v1/collaborators/{record_id}")
    def update_collaborator(record_id: int, payload: CollaboratorPayload, request: Request, user=Depends(require_admin)):
        return _workforce_write("CENTRAL_COLLABORATOR_UPDATE", request, user, lambda: _update_collaborator(record_id, payload))

    def _update_collaborator(record_id: int, payload: CollaboratorPayload):
        with central_db.session() as db:
            return CentralWorkforceService.update_collaborator(db, record_id, payload.model_dump())

    @app.get("/api/v1/participations")
    def list_participations(
        q: str = Query(default=""),
        collaborator_id: int | None = None,
        project_id: int | None = None,
        include_inactive: bool = False,
        _u=Depends(require_permission("EXPERIENCIAS.VER")),
    ):
        with central_db.session() as db:
            return CentralWorkforceService.list_participations(
                db, q, collaborator_id, project_id, include_inactive
            )

    @app.get("/api/v1/participations/{record_id}")
    def get_participation(record_id: int, _u=Depends(require_permission("EXPERIENCIAS.VER"))):
        with central_db.session() as db:
            row = CentralWorkforceService.get_participation(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiencia no encontrada")
            return row

    @app.post("/api/v1/participations", status_code=status.HTTP_201_CREATED)
    def create_participation(payload: ParticipationPayload, request: Request, user=Depends(require_admin)):
        return _workforce_write("CENTRAL_PARTICIPATION_CREATE", request, user, lambda: _create_participation(payload))

    def _create_participation(payload: ParticipationPayload):
        with central_db.session() as db:
            return CentralWorkforceService.create_participation(db, payload.model_dump())

    @app.patch("/api/v1/participations/{record_id}")
    def update_participation(record_id: int, payload: ParticipationPayload, request: Request, user=Depends(require_admin)):
        return _workforce_write("CENTRAL_PARTICIPATION_UPDATE", request, user, lambda: _update_participation(record_id, payload))

    def _update_participation(record_id: int, payload: ParticipationPayload):
        with central_db.session() as db:
            return CentralWorkforceService.update_participation(db, record_id, payload.model_dump())

    @app.get("/api/v1/certification-types")
    def list_certification_types(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_permission("CERTIFICACIONES.VER"))):
        with central_db.session() as db:
            return CentralWorkforceService.list_certification_types(db, q, include_inactive)

    @app.get("/api/v1/certification-types/{record_id}")
    def get_certification_type(record_id: int, _u=Depends(require_permission("CERTIFICACIONES.VER"))):
        with central_db.session() as db:
            row = CentralWorkforceService.get_certification_type(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tipo de certificación no encontrado")
            return row

    @app.post("/api/v1/certification-types", status_code=status.HTTP_201_CREATED)
    def create_certification_type(payload: CertificationTypePayload, request: Request, user=Depends(require_admin)):
        return _workforce_write("CENTRAL_CERTIFICATION_TYPE_CREATE", request, user, lambda: _create_certification_type(payload))

    def _create_certification_type(payload: CertificationTypePayload):
        with central_db.session() as db:
            return CentralWorkforceService.create_certification_type(db, payload.model_dump())

    @app.patch("/api/v1/certification-types/{record_id}")
    def update_certification_type(record_id: int, payload: CertificationTypePayload, request: Request, user=Depends(require_admin)):
        return _workforce_write("CENTRAL_CERTIFICATION_TYPE_UPDATE", request, user, lambda: _update_certification_type(record_id, payload))

    def _update_certification_type(record_id: int, payload: CertificationTypePayload):
        with central_db.session() as db:
            return CentralWorkforceService.update_certification_type(db, record_id, payload.model_dump())

    @app.get("/api/v1/certifications")
    def list_certifications(
        q: str = Query(default=""),
        collaborator_id: int | None = None,
        include_inactive: bool = False,
        _u=Depends(require_permission("CERTIFICACIONES.VER")),
    ):
        with central_db.session() as db:
            return CentralWorkforceService.list_certifications(db, q, collaborator_id, include_inactive)

    @app.get("/api/v1/certifications/{record_id}")
    def get_certification(record_id: int, _u=Depends(require_permission("CERTIFICACIONES.VER"))):
        with central_db.session() as db:
            row = CentralWorkforceService.get_certification(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificación no encontrada")
            return row

    @app.post("/api/v1/certifications", status_code=status.HTTP_201_CREATED)
    def create_certification(payload: CollaboratorCertificationPayload, request: Request, user=Depends(require_admin)):
        return _workforce_write("CENTRAL_CERTIFICATION_CREATE", request, user, lambda: _create_certification(payload))

    def _create_certification(payload: CollaboratorCertificationPayload):
        with central_db.session() as db:
            return CentralWorkforceService.create_certification(db, payload.model_dump())

    @app.patch("/api/v1/certifications/{record_id}")
    def update_certification(record_id: int, payload: CollaboratorCertificationPayload, request: Request, user=Depends(require_admin)):
        return _workforce_write("CENTRAL_CERTIFICATION_UPDATE", request, user, lambda: _update_certification(record_id, payload))

    def _update_certification(record_id: int, payload: CollaboratorCertificationPayload):
        with central_db.session() as db:
            return CentralWorkforceService.update_certification(db, record_id, payload.model_dump())

    @app.get("/api/v1/derived/snapshot")
    def derived_snapshot(
        request: Request,
        user: Dict[str, Any] = Depends(require_derived_access),
    ):
        with central_db.session() as db:
            snapshot = CentralSnapshotService.build(db)
        audit(
            request,
            "CENTRAL_DERIVED_SNAPSHOT",
            "OK",
            ", ".join(f"{key}={len(value)}" for key, value in snapshot.items()),
            user,
            user.get("device", ""),
        )
        return snapshot

    @app.get("/api/v1/backups")
    def list_central_backups(_user: Dict[str, Any] = Depends(require_admin)):
        return CentralBackupService(cfg, central_db).list()

    @app.post("/api/v1/backups", status_code=status.HTTP_201_CREATED)
    def create_central_backup(
        request: Request,
        user: Dict[str, Any] = Depends(require_admin),
    ):
        try:
            item = CentralBackupService(cfg, central_db).create()
        except CentralBackupError as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(exc),
            ) from exc
        audit(
            request,
            "CENTRAL_BACKUP_CREATE",
            "OK",
            str(item.get("name") or ""),
            user,
            user.get("device", ""),
        )
        return item

    return app


app = create_app()
