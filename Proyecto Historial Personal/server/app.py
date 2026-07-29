from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
from typing import Any, Callable, Dict, Optional

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from config.version import APP_NAME, CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION
from server import SERVER_API_VERSION
from server.auth_provider import CentralAuthProvider
from server.security_service import (
    CentralSecurityConflict,
    CentralSecurityError,
    CentralSecurityProtection,
    CentralSecurityService,
)
from server.catalog_service import (
    CatalogConflictError,
    CatalogReferenceError,
    CentralCatalogService,
)
from server.database import CentralDatabase
from server.snapshot_service import CentralSnapshotService
from server.planning_service import CentralPlanningService, PlanningError
from server.enablement_service import CentralEnablementService, EnablementError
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
    CentralPosition,
    CentralRole,
    CentralUser,
    CentralUserRole,
    Device,
    MigrationRun,
    RefreshSession,
    CentralEquipment,
    CentralTechnicalActivity,
    CentralImportBatch,
    CentralWorkforcePlan,
    CentralCollaboratorEnablement,
    CentralCollaboratorAvailability,
)
from server.schemas import (
    CentralUserStatusPayload,
    CentralUserCreatePayload,
    CentralUserUpdatePayload,
    CentralPasswordResetPayload,
    CentralRolePermissionsPayload,
    CentralSessionRevokePayload,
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
    CentralImportBatchPayload,
    CentralImportPreviewPayload,
    WorkforcePlanPayload,
    WorkforcePlanStatusPayload,
    CollaboratorEnablementPayload,
    CollaboratorAvailabilityPayload,
)
from server.xlsx_import_service import XlsxImportError, aliases, parse_first_sheet
from server.security import TokenService
from server.remote_security import LoginRateLimiter
from server.settings import ServerSettings


def _remote_address(request: Request) -> str:
    """Dirección de origen en la que se apoya el límite de intentos de acceso.

    Solo puede usarse el valor que añade el túnel; los demás los controla quien
    envía la petición. Cloudflare sobrescribe cf-connecting-ip, y tanto
    Cloudflare como ngrok agregan la dirección real al FINAL de
    x-forwarded-for, conservando delante lo que trajera el cliente.

    Tomar el primer elemento dejaba el límite sin efecto: bastaba con anteponer
    un valor distinto en cada intento para que cada solicitud se contabilizara
    como un origen nuevo y la fuerza bruta contra el login no se frenara nunca.
    """

    cloudflare = request.headers.get("cf-connecting-ip", "").strip()
    if cloudflare:
        return cloudflare

    reenviadas = [
        parte.strip()
        for parte in request.headers.get("x-forwarded-for", "").split(",")
        if parte.strip()
    ]
    if reenviadas:
        return reenviadas[-1]

    return request.client.host if request.client else ""


def create_app(settings: Optional[ServerSettings] = None) -> FastAPI:
    cfg = settings or ServerSettings.load()
    central_db = CentralDatabase(cfg)
    central_db.initialize()
    auth_provider = CentralAuthProvider(central_db, cfg.legacy_sqlite_path)
    tokens = TokenService(cfg)
    login_rate_limiter = LoginRateLimiter(
        cfg.login_rate_limit_attempts,
        cfg.login_rate_limit_window_seconds,
    )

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
    app.state.login_rate_limiter = login_rate_limiter

    @app.middleware("http")
    async def remote_transport_guard(request: Request, call_next):
        content_length = request.headers.get("content-length", "").strip()
        if content_length:
            try:
                if int(content_length) > cfg.max_request_bytes:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={"detail": "La solicitud excede el tamaño permitido."},
                    )
            except ValueError:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": "Encabezado Content-Length inválido."},
                )

        if cfg.remote_access_enabled:
            client_host = request.client.host if request.client else ""
            local_direct = client_host in {"127.0.0.1", "::1", "localhost"}
            forwarded_for = request.headers.get("x-forwarded-for", "").strip()
            forwarded_proto = request.headers.get("x-forwarded-proto", "").strip().lower()
            forwarded_host = (
                request.headers.get("x-forwarded-host", "")
                or request.headers.get("host", "")
            ).split(":", 1)[0].strip().lower()
            via_cloudflare = bool(request.headers.get("cf-connecting-ip"))
            via_ngrok = bool(
                forwarded_for
                and forwarded_proto
                and (
                    forwarded_host.endswith(".ngrok-free.app")
                    or forwarded_host.endswith(".ngrok-free.dev")
                    or forwarded_host.endswith(".ngrok.app")
                    or forwarded_host.endswith(".ngrok.io")
                )
            )
            via_supported_tunnel = via_cloudflare or via_ngrok

            if via_supported_tunnel and forwarded_proto != "https":
                return JSONResponse(
                    status_code=status.HTTP_426_UPGRADE_REQUIRED,
                    content={"detail": "El acceso remoto requiere HTTPS."},
                )
            if not local_direct and not via_supported_tunnel:
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={"detail": "Origen remoto no autorizado."},
                )
            if cfg.remote_provider == "cloudflare" and not local_direct and not via_cloudflare:
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={"detail": "El servidor espera un túnel Cloudflare autorizado."},
                )
            if cfg.remote_provider == "ngrok" and not local_direct and not via_ngrok:
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={"detail": "El servidor espera un túnel ngrok autorizado."},
                )

        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        return response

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
            "session_id": int(payload.get("sid")) if payload.get("sid") is not None else None,
        }
        device_code = user["device"]
        with central_db.session() as db:
            central_user = db.get(CentralUser, user["idUsuario"])
            if central_user is not None and central_user.status != "ACTIVO":
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Usuario central inactivo")

            session_id = user.get("session_id")
            if session_id is not None:
                session = db.get(RefreshSession, int(session_id))
                if (
                    session is None
                    or session.revoked
                    or int(session.user_id) != int(user["idUsuario"])
                    or str(session.device_code) != device_code
                ):
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesión revocada")
                expires = session.expires_at
                if expires.tzinfo is None:
                    expires = expires.replace(tzinfo=timezone.utc)
                if expires < datetime.now(timezone.utc):
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sesión vencida")

            if device_code:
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

    def require_write_access(
        request: Request,
        user: Dict[str, Any] = Depends(require_admin),
    ) -> Dict[str, Any]:
        """Bloquea escrituras accidentales desde PRUEBA CENTRAL.

        El cliente solo envía este encabezado cuando está configurado en REMOTE.
        PostgreSQL permanece como único destino; SQLite nunca se abre desde la API.
        """
        # Las pruebas automatizadas históricas usan SQLite central temporal.
        # La protección estricta se aplica en el servidor real PostgreSQL.
        if central_db.engine.dialect.name != "postgresql":
            return user
        requested_mode = str(request.headers.get("x-mainin-write-mode") or "").strip().upper()
        if requested_mode != "REMOTE":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "La escritura central requiere modo REMOTE autorizado. "
                    "PRUEBA CENTRAL permanece en solo lectura."
                ),
            )
        try:
            backups = CentralBackupService(cfg, central_db).list()
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"No fue posible verificar los respaldos PostgreSQL: {exc}",
            ) from exc
        if not backups:
            raise HTTPException(
                status_code=status.HTTP_412_PRECONDITION_FAILED,
                detail="Debe existir al menos un respaldo PostgreSQL antes de habilitar escrituras.",
            )
        return user

    def require_permission(code: str) -> Callable:
        def dependency(user: Dict[str, Any] = Depends(current_user)) -> Dict[str, Any]:
            permissions = set(user.get("permisos") or [])
            if user.get("rol") == "ADMINISTRADOR" or "SISTEMA.ADMIN" in permissions or code in permissions:
                return user
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Permiso requerido: {code}")
        return dependency

    # Los módulos analíticos necesitan leer catálogos y datos operativos para
    # construir filtros, rankings y reportes, sin que esos módulos aparezcan
    # necesariamente en el menú del usuario. Esta dependencia concede solo
    # lectura de datos; las escrituras continúan protegidas por require_write_access.
    DERIVED_DATA_READ_PERMISSIONS = {
        "DASHBOARD.VER",
        "CONSULTAS.VER",
        "RANKING.VER",
        "REPORTES.VER",
        "PLANIFICADOR.VER",
        "CUADRILLA.VER",
        "CALIDAD.VER",
        "IMPORTACION.VER",
        "BACKUP.VER",
    }

    def require_data_read(code: str) -> Callable:
        def dependency(user: Dict[str, Any] = Depends(current_user)) -> Dict[str, Any]:
            permissions = set(user.get("permisos") or [])
            if (
                user.get("rol") == "ADMINISTRADOR"
                or "SISTEMA.ADMIN" in permissions
                or code in permissions
                or permissions.intersection(DERIVED_DATA_READ_PERMISSIONS)
            ):
                return user
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Permiso requerido: {code}")
        return dependency

    def require_derived_access(
        user: Dict[str, Any] = Depends(current_user),
    ) -> Dict[str, Any]:
        permissions = set(user.get("permisos") or [])
        derived_permissions = {
            "DASHBOARD.VER", "IMPORTACION.VER", "CUADRILLA.VER", "CONSULTAS.VER",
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
            "remote_access": bool(cfg.remote_access_enabled),
            "remote_provider": cfg.remote_provider if cfg.remote_access_enabled else "none",
            "approved_devices_required": bool(cfg.require_approved_devices),
            "transport": "https_tunnel" if cfg.remote_access_enabled else "local_http",
            "utc": datetime.now(timezone.utc).isoformat(),
        }

    @app.post("/api/v1/auth/login", response_model=TokenResponse)
    def login(payload: LoginRequest, request: Request) -> TokenResponse:
        remote_key = _remote_address(request) or "unknown"
        if cfg.remote_access_enabled and login_rate_limiter.is_blocked(remote_key):
            audit(
                request,
                "AUTH_RATE_LIMIT",
                "DENEGADO",
                "Límite temporal de intentos alcanzado",
                device_code=payload.device.code,
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Demasiados intentos de acceso. Espere antes de volver a intentar.",
            )

        user = auth_provider.authenticate(payload.username, payload.password)
        if not user:
            if cfg.remote_access_enabled:
                login_rate_limiter.register_failure(remote_key)
            audit(request, "AUTH_LOGIN", "DENEGADO", "Credenciales inválidas", device_code=payload.device.code)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario o contraseña incorrectos")

        if cfg.remote_access_enabled:
            login_rate_limiter.register_success(remote_key)

        rejected_device_status = ""
        rejected_device_detail = ""
        refresh_token = ""
        access_token = ""
        refresh_exp = None
        device_status = ""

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
                rejected_device_status = "DENEGADO"
                rejected_device_detail = "Dispositivo bloqueado"
            elif cfg.require_approved_devices and device.status != "AUTORIZADO":
                rejected_device_status = "PENDIENTE"
                rejected_device_detail = "Dispositivo pendiente de autorización"
            else:
                refresh_token, refresh_exp = tokens.create_refresh_token(user, device.device_code)
                refresh_session = RefreshSession(
                    user_id=user["idUsuario"],
                    username=user["usuario"],
                    device_code=device.device_code,
                    token_hash=tokens.token_hash(refresh_token),
                    expires_at=refresh_exp,
                )
                db.add(refresh_session)
                db.flush()
                access_token = tokens.create_access_token(
                    user,
                    device.device_code,
                    session_id=refresh_session.id,
                )
                device_status = device.status

        # El rechazo se envía después de confirmar la transacción. De este modo,
        # una laptop nueva permanece PENDIENTE y puede autorizarse desde la Mac.
        if rejected_device_detail:
            audit(
                request,
                "AUTH_LOGIN",
                rejected_device_status,
                rejected_device_detail.replace(" de autorización", ""),
                user,
                payload.device.code,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=rejected_device_detail,
            )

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
        access = tokens.create_access_token(
            user,
            str(decoded.get("device") or ""),
            session_id=session.id,
        )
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
        user: Dict[str, Any] = Depends(require_write_access),
    ) -> Dict[str, Any]:
        try:
            with central_db.session() as db:
                result = CentralSecurityService.update_device_status(
                    db,
                    device_code,
                    payload.status,
                    str(user.get("device") or ""),
                )
        except CentralSecurityProtection as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        except CentralSecurityError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        audit(
            request,
            "DEVICE_STATUS",
            "OK",
            f"{device_code} -> {payload.status}; sesiones revocadas={result.get('sessions_revoked', 0)}",
            user,
            device_code,
        )
        return result

    # Seguridad central administrable.
    @app.get("/api/v1/security/roles")
    def list_roles(_user: Dict[str, Any] = Depends(require_admin)):
        with central_db.session() as db:
            return CentralSecurityService.list_roles(db)

    @app.get("/api/v1/security/permissions")
    def list_permissions(_user: Dict[str, Any] = Depends(require_admin)):
        with central_db.session() as db:
            return CentralSecurityService.list_permissions(db)

    @app.get("/api/v1/security/roles/{role_id}/permissions")
    def role_permissions(role_id: int, _user: Dict[str, Any] = Depends(require_admin)):
        try:
            with central_db.session() as db:
                return {
                    "id_role": int(role_id),
                    "permission_codes": CentralSecurityService.role_permissions(db, role_id),
                }
        except CentralSecurityError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    @app.put("/api/v1/security/roles/{role_id}/permissions")
    def update_role_permissions(
        role_id: int,
        payload: CentralRolePermissionsPayload,
        request: Request,
        user: Dict[str, Any] = Depends(require_write_access),
    ):
        try:
            with central_db.session() as db:
                result = CentralSecurityService.set_role_permissions(
                    db,
                    role_id,
                    payload.permission_codes,
                )
        except CentralSecurityProtection as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        except CentralSecurityError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        audit(
            request,
            "CENTRAL_ROLE_PERMISSIONS",
            "OK",
            json.dumps(result, ensure_ascii=False),
            user,
            user.get("device", ""),
        )
        return result

    @app.get("/api/v1/security/users")
    def list_users(_user: Dict[str, Any] = Depends(require_admin)):
        with central_db.session() as db:
            return CentralSecurityService.list_users(db)

    @app.get("/api/v1/security/users/{user_id}")
    def get_security_user(user_id: int, _user: Dict[str, Any] = Depends(require_admin)):
        with central_db.session() as db:
            row = CentralSecurityService.get_user(db, user_id)
            if row is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
            return row

    @app.post("/api/v1/security/users", status_code=status.HTTP_201_CREATED)
    def create_security_user(
        payload: CentralUserCreatePayload,
        request: Request,
        user: Dict[str, Any] = Depends(require_write_access),
    ):
        try:
            with central_db.session() as db:
                result = CentralSecurityService.create_user(db, payload.model_dump())
        except CentralSecurityConflict as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        except CentralSecurityError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        audit(
            request,
            "CENTRAL_USER_CREATE",
            "OK",
            f"usuario={result['username']}; rol={result['role']}",
            user,
            user.get("device", ""),
        )
        return result

    @app.patch("/api/v1/security/users/{user_id}")
    def update_security_user(
        user_id: int,
        payload: CentralUserUpdatePayload,
        request: Request,
        user: Dict[str, Any] = Depends(require_write_access),
    ):
        try:
            with central_db.session() as db:
                result = CentralSecurityService.update_user(
                    db,
                    user_id,
                    payload.model_dump(),
                    actor_user_id=int(user["idUsuario"]),
                )
        except CentralSecurityProtection as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        except CentralSecurityError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        audit(
            request,
            "CENTRAL_USER_UPDATE",
            "OK",
            f"usuario={result['username']}; rol={result['role']}; estado={result['status']}",
            user,
            user.get("device", ""),
        )
        return result

    @app.patch("/api/v1/security/users/{user_id}/password")
    def reset_security_password(
        user_id: int,
        payload: CentralPasswordResetPayload,
        request: Request,
        user: Dict[str, Any] = Depends(require_write_access),
    ):
        try:
            with central_db.session() as db:
                result = CentralSecurityService.reset_password(
                    db,
                    user_id,
                    payload.password,
                    payload.revoke_sessions,
                )
        except CentralSecurityError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        audit(
            request,
            "CENTRAL_USER_PASSWORD",
            "OK",
            f"usuario_id={user_id}; sesiones_revocadas={payload.revoke_sessions}",
            user,
            user.get("device", ""),
        )
        return result

    @app.patch("/api/v1/security/users/{user_id}/status")
    def update_user_status(
        user_id: int,
        payload: CentralUserStatusPayload,
        request: Request,
        user: Dict[str, Any] = Depends(require_write_access),
    ):
        with central_db.session() as db:
            current = CentralSecurityService.get_user(db, user_id)
            if current is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
            update_payload = {
                "first_names": current["first_names"],
                "last_names": current["last_names"],
                "email": current["email"],
                "role_code": current["role"],
                "status": payload.status,
            }
            try:
                result = CentralSecurityService.update_user(
                    db,
                    user_id,
                    update_payload,
                    actor_user_id=int(user["idUsuario"]),
                )
            except CentralSecurityProtection as exc:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        audit(request, "CENTRAL_USER_STATUS", "OK", f"{user_id} -> {payload.status}", user, user.get("device", ""))
        return {"id_user": user_id, "status": result["status"]}

    @app.get("/api/v1/security/sessions")
    def list_security_sessions(_user: Dict[str, Any] = Depends(require_admin)):
        with central_db.session() as db:
            return CentralSecurityService.list_sessions(db)

    @app.post("/api/v1/security/sessions/{session_id}/revoke")
    def revoke_security_session(
        session_id: int,
        payload: CentralSessionRevokePayload,
        request: Request,
        user: Dict[str, Any] = Depends(require_write_access),
    ):
        try:
            with central_db.session() as db:
                CentralSecurityService.revoke_session(db, session_id)
        except CentralSecurityError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        audit(
            request,
            "CENTRAL_SESSION_REVOKE",
            "OK",
            f"sesion={session_id}; motivo={payload.reason}",
            user,
            user.get("device", ""),
        )
        return {"session_id": int(session_id), "status": "REVOCADA"}

    @app.post("/api/v1/security/users/{user_id}/revoke-sessions")
    def revoke_user_security_sessions(
        user_id: int,
        payload: CentralSessionRevokePayload,
        request: Request,
        user: Dict[str, Any] = Depends(require_write_access),
    ):
        with central_db.session() as db:
            if db.get(CentralUser, int(user_id)) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
            count = CentralSecurityService.revoke_user_sessions(db, user_id)
        audit(
            request,
            "CENTRAL_USER_SESSIONS_REVOKE",
            "OK",
            f"usuario={user_id}; sesiones={count}; motivo={payload.reason}",
            user,
            user.get("device", ""),
        )
        return {"id_user": int(user_id), "sessions_revoked": int(count)}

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
                    if action.startswith(("AUTH_", "DEVICE_", "CENTRAL_USER", "CENTRAL_ROLE", "CENTRAL_SESSION"))
                    else "API CENTRAL"
                )
                entity = (
                    "Usuario" if "USER" in action
                    else ("Dispositivo" if "DEVICE" in action else ("Sesión" if "SESSION" in action else ""))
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

    @app.get("/api/v1/write/readiness")
    def write_readiness(user: Dict[str, Any] = Depends(require_admin)) -> Dict[str, Any]:
        try:
            backups = CentralBackupService(cfg, central_db).list()
        except Exception:
            backups = []
        postgres = central_db.engine.dialect.name == "postgresql"
        return {
            "status": "ready" if postgres and bool(backups) else "blocked",
            "database_engine": central_db.engine.dialect.name,
            "postgresql": postgres,
            "backup_count": len(backups),
            "latest_backup": backups[0].get("name", "") if backups else "",
            "write_mode_required": "REMOTE",
            "api_version": SERVER_API_VERSION,
            "user": user.get("usuario", ""),
        }

    @app.post("/api/v1/imports/batch", status_code=status.HTTP_201_CREATED)
    def import_batch(
        payload: CentralImportBatchPayload,
        request: Request,
        user: Dict[str, Any] = Depends(require_write_access),
    ) -> Dict[str, Any]:
        """Importa un lote completo en una sola transacción PostgreSQL.

        Cualquier error invalida todo el lote. operation_id evita repetir un lote
        cuando el cliente reintenta después de una interrupción de red.
        """
        with central_db.session() as db:
            previous = db.scalar(
                select(CentralImportBatch).where(
                    CentralImportBatch.operation_id == payload.operation_id
                )
            )
            if previous is not None:
                result = json.loads(previous.result_json or "{}")
                result["replayed"] = True
                return result

            inserted = 0
            updated = 0
            omitted = 0
            valid_rows = [row for row in payload.rows if row.valido]

            try:
                if payload.import_type == "COLABORADORES":
                    for row in valid_rows:
                        action = str(row.accion or "").strip().upper()
                        data = dict(row.datos or {})
                        dni = str(data.get("dni") or "").strip()
                        existing = db.scalar(
                            select(CentralCollaborator)
                            .where(CentralCollaborator.dni == dni)
                            .with_for_update()
                        )
                        collaborator_payload = {
                            "dni": dni,
                            "first_names": str(data.get("nombres") or "").strip(),
                            "paternal_last_name": str(data.get("apellido_paterno") or "").strip(),
                            "maternal_last_name": str(data.get("apellido_materno") or "").strip(),
                            "birth_date": str(data.get("fecha_nacimiento") or "").strip(),
                            "email": str(data.get("correo") or "").strip(),
                            "phone": str(data.get("telefono") or "").strip(),
                            "mainin_join_date": str(data.get("fecha_ingreso_mainin") or "").strip(),
                            "status": str(data.get("estado") or "ACTIVO").strip().upper(),
                        }
                        if existing is None:
                            CentralWorkforceService.create_collaborator(
                                db, collaborator_payload
                            )
                            inserted += 1
                        elif payload.update_existing and action == "ACTUALIZAR":
                            CentralWorkforceService.update_collaborator(
                                db, existing.id_collaborator, collaborator_payload
                            )
                            updated += 1
                        else:
                            omitted += 1
                else:
                    for row in valid_rows:
                        data = dict(row.datos or {})
                        participation_payload = {
                            "id_collaborator": int(data.get("id_colaborador") or 0),
                            "id_project": int(data.get("id_proyecto") or 0),
                            "id_position": int(data.get("id_cargo") or 0),
                            "start_date": str(data.get("fecha_inicio") or "").strip(),
                            "end_date": str(data.get("fecha_fin") or "").strip(),
                            "days_worked": data.get("dias_trabajados"),
                            "shift": str(data.get("turno") or "").strip(),
                            "supervisor": str(data.get("supervisor") or "").strip(),
                            "observations": str(data.get("observaciones") or "").strip(),
                            "performance": str(data.get("desempeno") or "").strip(),
                            "status": "ACTIVO",
                            "planner": str(data.get("planificador") or "").strip(),
                            "resident": str(data.get("residente") or "").strip(),
                            "exit_reason": str(data.get("motivo_salida") or "").strip(),
                            "technical_rating": data.get("calificacion_tecnica"),
                            "safety_rating": data.get("calificacion_seguridad"),
                            "discipline_rating": data.get("calificacion_disciplina"),
                            "recommended": str(data.get("recomendado") or "").strip(),
                            "imported_activity": str(data.get("actividad") or "").strip(),
                            "allow_overlap": False,
                        }
                        CentralWorkforceService.create_participation(
                            db, participation_payload
                        )
                        inserted += 1
            except (WorkforceConflictError, WorkforceReferenceError, WorkforceValidationError) as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Lote cancelado en la fila {row.numero_fila}: {exc}",
                ) from exc

            omitted += max(0, int(payload.total_rows or 0) - len(valid_rows))
            result = {
                "operation_id": payload.operation_id,
                "import_type": payload.import_type,
                "inserted": inserted,
                "updated": updated,
                "omitted": omitted,
                "total": int(payload.total_rows or len(payload.rows)),
                "replayed": False,
                "transaction": "COMMITTED",
            }
            db.add(
                CentralImportBatch(
                    operation_id=payload.operation_id,
                    import_type=payload.import_type,
                    username=str(user.get("usuario") or ""),
                    device_code=str(user.get("device") or ""),
                    total_rows=result["total"],
                    inserted_rows=inserted,
                    updated_rows=updated,
                    omitted_rows=omitted,
                    result_json=json.dumps(result, ensure_ascii=False),
                )
            )

        audit(
            request,
            "CENTRAL_IMPORT_BATCH",
            "OK",
            json.dumps(result, ensure_ascii=False),
            user,
            user.get("device", ""),
        )
        return result

    @app.post("/api/v1/imports/preview")
    def import_preview(
        payload: CentralImportPreviewPayload,
        user: Dict[str, Any] = Depends(require_write_access),
    ) -> Dict[str, Any]:
        if not payload.file_name.lower().endswith(".xlsx"):
            raise HTTPException(status_code=422, detail="Selecciona un archivo Excel con extensión .xlsx.")
        try:
            source_rows = parse_first_sheet(payload.file_base64)
        except XlsxImportError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        result_rows = []
        def excel_date(value: Any) -> str:
            text = str(value or "").strip()
            if re.fullmatch(r"\d+(\.\d+)?", text):
                serial = float(text)
                if 1 <= serial <= 100000:
                    return (datetime(1899, 12, 30) + timedelta(days=serial)).date().isoformat()
            return text
        with central_db.session() as db:
            collaborators = {item.dni: item for item in db.scalars(select(CentralCollaborator)).all()}
            projects = list(db.scalars(select(CentralProject)).all())
            positions = list(db.scalars(select(CentralPosition)).all())
            projects_by_key = {
                str(value).strip().lower(): item for item in projects
                for value in (item.code, item.name) if str(value or "").strip()
            }
            positions_by_key = {
                str(value).strip().lower(): item for item in positions
                for value in (item.code, item.name) if str(value or "").strip()
            }
            for number, raw in enumerate(source_rows, start=2):
                errors = []
                if payload.import_type == "COLABORADORES":
                    data = aliases(raw, {
                        "dni": ("dni", "documento"),
                        "nombres": ("nombres",),
                        "apellido_paterno": ("apellido_paterno", "apellidopaterno"),
                        "apellido_materno": ("apellido_materno", "apellidomaterno"),
                        "fecha_nacimiento": ("fecha_nacimiento",),
                        "correo": ("correo", "email"),
                        "telefono": ("telefono", "celular"),
                        "fecha_ingreso_mainin": ("fecha_ingreso_mainin", "fecha_ingreso"),
                        "estado": ("estado",),
                    })
                    data["fecha_nacimiento"] = excel_date(data["fecha_nacimiento"])
                    data["fecha_ingreso_mainin"] = excel_date(data["fecha_ingreso_mainin"])
                    if not re.fullmatch(r"\d{8,12}", data["dni"]):
                        errors.append("DNI inválido")
                    if not data["nombres"]:
                        errors.append("Faltan nombres")
                    if not data["apellido_paterno"]:
                        errors.append("Falta apellido paterno")
                    exists = data["dni"] in collaborators
                    action = "ACTUALIZAR" if exists and payload.update_existing else ("OMITIR" if exists else "INSERTAR")
                else:
                    data = aliases(raw, {
                        "dni": ("dni", "documento"),
                        "proyecto": ("proyecto", "codigo_proyecto"),
                        "cargo": ("cargo", "codigo_cargo"),
                        "fecha_inicio": ("fecha_inicio",),
                        "fecha_fin": ("fecha_fin",),
                        "dias_trabajados": ("dias_trabajados", "dias"),
                        "turno": ("turno",), "supervisor": ("supervisor",),
                        "observaciones": ("observaciones",), "desempeno": ("desempeno",),
                        "planificador": ("planificador",), "residente": ("residente",),
                        "motivo_salida": ("motivo_salida",),
                        "calificacion_tecnica": ("calificacion_tecnica",),
                        "calificacion_seguridad": ("calificacion_seguridad",),
                        "calificacion_disciplina": ("calificacion_disciplina",),
                        "recomendado": ("recomendado",), "actividad": ("actividad",),
                    })
                    data["fecha_inicio"] = excel_date(data["fecha_inicio"])
                    data["fecha_fin"] = excel_date(data["fecha_fin"])
                    collaborator = collaborators.get(data["dni"])
                    project = projects_by_key.get(data["proyecto"].lower())
                    position = positions_by_key.get(data["cargo"].lower())
                    if collaborator is None:
                        errors.append("DNI no registrado")
                    if project is None:
                        errors.append("Proyecto no encontrado")
                    if position is None:
                        errors.append("Cargo no encontrado")
                    if not data["fecha_inicio"]:
                        errors.append("Falta fecha de inicio")
                    if collaborator:
                        data["id_colaborador"] = collaborator.id_collaborator
                    if project:
                        data["id_proyecto"] = project.id_project
                    if position:
                        data["id_cargo"] = position.id_position
                    action = "INSERTAR"
                valid = not errors and action != "OMITIR"
                result_rows.append({
                    "numero_fila": number, "accion": action, "valido": valid,
                    "errores": errors, "datos": data,
                })
        return {
            "import_type": payload.import_type,
            "total_rows": len(result_rows),
            "valid_rows": sum(1 for row in result_rows if row["valido"]),
            "invalid_rows": sum(1 for row in result_rows if not row["valido"] and row["accion"] != "OMITIR"),
            "omitted_rows": sum(1 for row in result_rows if row["accion"] == "OMITIR"),
            "rows": result_rows,
        }

    # Catálogos centrales: lectura por permiso; escritura restringida al administrador en alpha2.
    @app.get("/api/v1/catalogs/clientes")
    def list_clients(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_data_read("CLIENTES.VER"))):
        return _catalog_list("clientes", q, include_inactive)

    @app.get("/api/v1/catalogs/clientes/{record_id}")
    def get_client(record_id: int, _u=Depends(require_data_read("CLIENTES.VER"))):
        return _catalog_get("clientes", record_id)

    @app.post("/api/v1/catalogs/clientes", status_code=status.HTTP_201_CREATED)
    def create_client(payload: ClientPayload, request: Request, user=Depends(require_write_access)):
        return _catalog_create("clientes", payload, request, user)

    @app.patch("/api/v1/catalogs/clientes/{record_id}")
    def update_client(record_id: int, payload: ClientPayload, request: Request, user=Depends(require_write_access)):
        return _catalog_update("clientes", record_id, payload, request, user)

    @app.get("/api/v1/catalogs/unidades")
    def list_units(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_data_read("UNIDADES.VER"))):
        return _catalog_list("unidades", q, include_inactive)

    @app.get("/api/v1/catalogs/unidades/{record_id}")
    def get_unit(record_id: int, _u=Depends(require_data_read("UNIDADES.VER"))):
        return _catalog_get("unidades", record_id)

    @app.post("/api/v1/catalogs/unidades", status_code=status.HTTP_201_CREATED)
    def create_unit(payload: MiningUnitPayload, request: Request, user=Depends(require_write_access)):
        return _catalog_create("unidades", payload, request, user)

    @app.patch("/api/v1/catalogs/unidades/{record_id}")
    def update_unit(record_id: int, payload: MiningUnitPayload, request: Request, user=Depends(require_write_access)):
        return _catalog_update("unidades", record_id, payload, request, user)

    @app.get("/api/v1/catalogs/contratos")
    def list_contracts(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_data_read("CONTRATOS.VER"))):
        return _catalog_list("contratos", q, include_inactive)

    @app.get("/api/v1/catalogs/contratos/{record_id}")
    def get_contract(record_id: int, _u=Depends(require_data_read("CONTRATOS.VER"))):
        return _catalog_get("contratos", record_id)

    @app.post("/api/v1/catalogs/contratos", status_code=status.HTTP_201_CREATED)
    def create_contract(payload: ContractPayload, request: Request, user=Depends(require_write_access)):
        return _catalog_create("contratos", payload, request, user)

    @app.patch("/api/v1/catalogs/contratos/{record_id}")
    def update_contract(record_id: int, payload: ContractPayload, request: Request, user=Depends(require_write_access)):
        return _catalog_update("contratos", record_id, payload, request, user)

    @app.get("/api/v1/catalogs/especialidades")
    def list_specialties(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_data_read("ESPECIALIDADES.VER"))):
        return _catalog_list("especialidades", q, include_inactive)

    @app.get("/api/v1/catalogs/especialidades/{record_id}")
    def get_specialty(record_id: int, _u=Depends(require_data_read("ESPECIALIDADES.VER"))):
        return _catalog_get("especialidades", record_id)

    @app.post("/api/v1/catalogs/especialidades", status_code=status.HTTP_201_CREATED)
    def create_specialty(payload: SpecialtyPayload, request: Request, user=Depends(require_write_access)):
        return _catalog_create("especialidades", payload, request, user)

    @app.patch("/api/v1/catalogs/especialidades/{record_id}")
    def update_specialty(record_id: int, payload: SpecialtyPayload, request: Request, user=Depends(require_write_access)):
        return _catalog_update("especialidades", record_id, payload, request, user)

    @app.get("/api/v1/catalogs/cargos")
    def list_positions(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_data_read("CARGOS.VER"))):
        return _catalog_list("cargos", q, include_inactive)

    @app.get("/api/v1/catalogs/cargos/{record_id}")
    def get_position(record_id: int, _u=Depends(require_data_read("CARGOS.VER"))):
        return _catalog_get("cargos", record_id)

    @app.post("/api/v1/catalogs/cargos", status_code=status.HTTP_201_CREATED)
    def create_position(payload: PositionPayload, request: Request, user=Depends(require_write_access)):
        return _catalog_create("cargos", payload, request, user)

    @app.patch("/api/v1/catalogs/cargos/{record_id}")
    def update_position(record_id: int, payload: PositionPayload, request: Request, user=Depends(require_write_access)):
        return _catalog_update("cargos", record_id, payload, request, user)

    # Núcleo operativo central: Etapa 3. La interfaz de escritorio permanece en LOCAL.
    # Catálogo técnico central. La GUI usa solo lectura en PRUEBA CENTRAL.
    @app.get("/api/v1/technical/equipment")
    def list_technical_equipment(
        q: str = Query(default=""),
        include_inactive: bool = False,
        _u=Depends(require_data_read("CATALOGO_TECNICO.VER")),
    ):
        with central_db.session() as db:
            return CentralTechnicalCatalogService.list_equipment(db, q, include_inactive)

    @app.get("/api/v1/technical/equipment/{record_id}")
    def get_technical_equipment(record_id: int, _u=Depends(require_data_read("CATALOGO_TECNICO.VER"))):
        with central_db.session() as db:
            row = CentralTechnicalCatalogService.get_equipment(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipo no encontrado")
            return row

    @app.post("/api/v1/technical/equipment", status_code=status.HTTP_201_CREATED)
    def create_technical_equipment(payload: EquipmentPayload, request: Request, user=Depends(require_write_access)):
        try:
            with central_db.session() as db:
                row = CentralTechnicalCatalogService.create_equipment(db, payload.model_dump())
        except TechnicalCatalogConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        audit(request, "CENTRAL_EQUIPMENT_CREATE", "OK", str(row), user, user.get("device", ""))
        return row

    @app.patch("/api/v1/technical/equipment/{record_id}")
    def update_technical_equipment(record_id: int, payload: EquipmentPayload, request: Request, user=Depends(require_write_access)):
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
        _u=Depends(require_data_read("CATALOGO_TECNICO.VER")),
    ):
        with central_db.session() as db:
            return CentralTechnicalCatalogService.list_activities(db, q, include_inactive)

    @app.get("/api/v1/technical/activities/{record_id}")
    def get_technical_activity(record_id: int, _u=Depends(require_data_read("CATALOGO_TECNICO.VER"))):
        with central_db.session() as db:
            row = CentralTechnicalCatalogService.get_activity(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Actividad técnica no encontrada")
            return row

    @app.post("/api/v1/technical/activities", status_code=status.HTTP_201_CREATED)
    def create_technical_activity(payload: TechnicalActivityPayload, request: Request, user=Depends(require_write_access)):
        try:
            with central_db.session() as db:
                row = CentralTechnicalCatalogService.create_activity(db, payload.model_dump())
        except TechnicalCatalogConflictError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        audit(request, "CENTRAL_TECHNICAL_ACTIVITY_CREATE", "OK", str(row), user, user.get("device", ""))
        return row

    @app.patch("/api/v1/technical/activities/{record_id}")
    def update_technical_activity(record_id: int, payload: TechnicalActivityPayload, request: Request, user=Depends(require_write_access)):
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
    def list_projects(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_data_read("PROYECTOS.VER"))):
        with central_db.session() as db:
            return CentralWorkforceService.list_projects(db, q, include_inactive)

    @app.get("/api/v1/projects/{record_id}")
    def get_project(record_id: int, _u=Depends(require_data_read("PROYECTOS.VER"))):
        with central_db.session() as db:
            row = CentralWorkforceService.get_project(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proyecto no encontrado")
            return row

    @app.post("/api/v1/projects", status_code=status.HTTP_201_CREATED)
    def create_project(payload: ProjectPayload, request: Request, user=Depends(require_write_access)):
        return _workforce_write("CENTRAL_PROJECT_CREATE", request, user, lambda: _create_project(payload))

    def _create_project(payload: ProjectPayload):
        with central_db.session() as db:
            return CentralWorkforceService.create_project(db, payload.model_dump())

    @app.patch("/api/v1/projects/{record_id}")
    def update_project(record_id: int, payload: ProjectPayload, request: Request, user=Depends(require_write_access)):
        return _workforce_write("CENTRAL_PROJECT_UPDATE", request, user, lambda: _update_project(record_id, payload))

    def _update_project(record_id: int, payload: ProjectPayload):
        with central_db.session() as db:
            return CentralWorkforceService.update_project(db, record_id, payload.model_dump())

    @app.get("/api/v1/collaborators")
    def list_collaborators(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_data_read("COLABORADORES.VER"))):
        with central_db.session() as db:
            return CentralWorkforceService.list_collaborators(db, q, include_inactive)

    @app.get("/api/v1/collaborators/{record_id}")
    def get_collaborator(record_id: int, _u=Depends(require_data_read("COLABORADORES.VER"))):
        with central_db.session() as db:
            row = CentralWorkforceService.get_collaborator(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Colaborador no encontrado")
            return row

    @app.post("/api/v1/collaborators", status_code=status.HTTP_201_CREATED)
    def create_collaborator(payload: CollaboratorPayload, request: Request, user=Depends(require_write_access)):
        return _workforce_write("CENTRAL_COLLABORATOR_CREATE", request, user, lambda: _create_collaborator(payload))

    def _create_collaborator(payload: CollaboratorPayload):
        with central_db.session() as db:
            return CentralWorkforceService.create_collaborator(db, payload.model_dump())

    @app.patch("/api/v1/collaborators/{record_id}")
    def update_collaborator(record_id: int, payload: CollaboratorPayload, request: Request, user=Depends(require_write_access)):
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
        _u=Depends(require_data_read("EXPERIENCIAS.VER")),
    ):
        with central_db.session() as db:
            return CentralWorkforceService.list_participations(
                db, q, collaborator_id, project_id, include_inactive
            )

    @app.get("/api/v1/participations/{record_id}")
    def get_participation(record_id: int, _u=Depends(require_data_read("EXPERIENCIAS.VER"))):
        with central_db.session() as db:
            row = CentralWorkforceService.get_participation(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiencia no encontrada")
            return row

    @app.post("/api/v1/participations", status_code=status.HTTP_201_CREATED)
    def create_participation(payload: ParticipationPayload, request: Request, user=Depends(require_write_access)):
        return _workforce_write("CENTRAL_PARTICIPATION_CREATE", request, user, lambda: _create_participation(payload))

    def _create_participation(payload: ParticipationPayload):
        with central_db.session() as db:
            return CentralWorkforceService.create_participation(db, payload.model_dump())

    @app.patch("/api/v1/participations/{record_id}")
    def update_participation(record_id: int, payload: ParticipationPayload, request: Request, user=Depends(require_write_access)):
        return _workforce_write("CENTRAL_PARTICIPATION_UPDATE", request, user, lambda: _update_participation(record_id, payload))

    def _update_participation(record_id: int, payload: ParticipationPayload):
        with central_db.session() as db:
            return CentralWorkforceService.update_participation(db, record_id, payload.model_dump())

    @app.get("/api/v1/certification-types")
    def list_certification_types(q: str = Query(default=""), include_inactive: bool = False, _u=Depends(require_data_read("CERTIFICACIONES.VER"))):
        with central_db.session() as db:
            return CentralWorkforceService.list_certification_types(db, q, include_inactive)

    @app.get("/api/v1/certification-types/{record_id}")
    def get_certification_type(record_id: int, _u=Depends(require_data_read("CERTIFICACIONES.VER"))):
        with central_db.session() as db:
            row = CentralWorkforceService.get_certification_type(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tipo de certificación no encontrado")
            return row

    @app.post("/api/v1/certification-types", status_code=status.HTTP_201_CREATED)
    def create_certification_type(payload: CertificationTypePayload, request: Request, user=Depends(require_write_access)):
        return _workforce_write("CENTRAL_CERTIFICATION_TYPE_CREATE", request, user, lambda: _create_certification_type(payload))

    def _create_certification_type(payload: CertificationTypePayload):
        with central_db.session() as db:
            return CentralWorkforceService.create_certification_type(db, payload.model_dump())

    @app.patch("/api/v1/certification-types/{record_id}")
    def update_certification_type(record_id: int, payload: CertificationTypePayload, request: Request, user=Depends(require_write_access)):
        return _workforce_write("CENTRAL_CERTIFICATION_TYPE_UPDATE", request, user, lambda: _update_certification_type(record_id, payload))

    def _update_certification_type(record_id: int, payload: CertificationTypePayload):
        with central_db.session() as db:
            return CentralWorkforceService.update_certification_type(db, record_id, payload.model_dump())

    @app.get("/api/v1/certifications")
    def list_certifications(
        q: str = Query(default=""),
        collaborator_id: int | None = None,
        include_inactive: bool = False,
        _u=Depends(require_data_read("CERTIFICACIONES.VER")),
    ):
        with central_db.session() as db:
            return CentralWorkforceService.list_certifications(db, q, collaborator_id, include_inactive)

    @app.get("/api/v1/certifications/{record_id}")
    def get_certification(record_id: int, _u=Depends(require_data_read("CERTIFICACIONES.VER"))):
        with central_db.session() as db:
            row = CentralWorkforceService.get_certification(db, record_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificación no encontrada")
            return row

    @app.post("/api/v1/certifications", status_code=status.HTTP_201_CREATED)
    def create_certification(payload: CollaboratorCertificationPayload, request: Request, user=Depends(require_write_access)):
        return _workforce_write("CENTRAL_CERTIFICATION_CREATE", request, user, lambda: _create_certification(payload))

    def _create_certification(payload: CollaboratorCertificationPayload):
        with central_db.session() as db:
            return CentralWorkforceService.create_certification(db, payload.model_dump())

    @app.patch("/api/v1/certifications/{record_id}")
    def update_certification(record_id: int, payload: CollaboratorCertificationPayload, request: Request, user=Depends(require_write_access)):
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

    @app.get("/api/v1/plans")
    def list_plans(_user: Dict[str, Any] = Depends(require_derived_access)):
        with central_db.session() as db:
            return CentralPlanningService.list(db)

    @app.get("/api/v1/plans/{plan_id}")
    def get_plan(plan_id: int, _user: Dict[str, Any] = Depends(require_derived_access)):
        try:
            with central_db.session() as db:
                return CentralPlanningService.get(db, plan_id)
        except PlanningError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/v1/plans", status_code=status.HTTP_201_CREATED)
    def create_plan(payload: WorkforcePlanPayload, request: Request, user=Depends(require_write_access)):
        try:
            with central_db.session() as db:
                result = CentralPlanningService.create(db, payload.model_dump(), user["usuario"])
        except PlanningError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        audit(request, "PLAN_CREATE", "OK", result["code"], user, user.get("device", ""))
        return result

    @app.put("/api/v1/plans/{plan_id}")
    def update_plan(plan_id: int, payload: WorkforcePlanPayload, request: Request, user=Depends(require_write_access)):
        try:
            with central_db.session() as db:
                result = CentralPlanningService.update(db, plan_id, payload.model_dump(), user["usuario"])
        except PlanningError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        audit(request, "PLAN_UPDATE", "OK", f"{result['code']} v{result['current_version']}", user, user.get("device", ""))
        return result

    @app.get("/api/v1/plans/{plan_id}/versions")
    def plan_versions(plan_id: int, _user: Dict[str, Any] = Depends(require_derived_access)):
        try:
            with central_db.session() as db:
                return CentralPlanningService.versions(db, plan_id)
        except PlanningError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/v1/plans/{plan_id}/status")
    def change_plan_status(plan_id: int, payload: WorkforcePlanStatusPayload, request: Request, user=Depends(require_write_access)):
        try:
            with central_db.session() as db:
                result = CentralPlanningService.change_status(db, plan_id, payload.status, user["usuario"])
        except PlanningError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        audit(request, "PLAN_STATUS", "OK", f"{result['code']} -> {result['status']}", user, user.get("device", ""))
        return result

    @app.get("/api/v1/enablements")
    def list_enablements(
        collaborator_id: int | None = Query(default=None),
        _user: Dict[str, Any] = Depends(require_derived_access),
    ):
        with central_db.session() as db:
            return CentralEnablementService.list_enablements(db, collaborator_id)

    @app.post("/api/v1/enablements", status_code=status.HTTP_201_CREATED)
    def create_enablement(payload: CollaboratorEnablementPayload, request: Request, user=Depends(require_write_access)):
        try:
            with central_db.session() as db:
                result = CentralEnablementService.save_enablement(db, payload.model_dump(), user["usuario"])
        except EnablementError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        audit(request, "ENABLEMENT_CREATE", "OK", str(result["id_enablement"]), user, user.get("device", ""))
        return result

    @app.put("/api/v1/enablements/{record_id}")
    def update_enablement(record_id: int, payload: CollaboratorEnablementPayload, request: Request, user=Depends(require_write_access)):
        try:
            with central_db.session() as db:
                result = CentralEnablementService.save_enablement(db, payload.model_dump(), user["usuario"], record_id)
        except EnablementError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        audit(request, "ENABLEMENT_UPDATE", "OK", str(record_id), user, user.get("device", ""))
        return result

    @app.get("/api/v1/availability")
    def list_availability(
        collaborator_id: int | None = Query(default=None),
        _user: Dict[str, Any] = Depends(require_derived_access),
    ):
        with central_db.session() as db:
            return CentralEnablementService.list_availability(db, collaborator_id)

    @app.post("/api/v1/availability", status_code=status.HTTP_201_CREATED)
    def create_availability(payload: CollaboratorAvailabilityPayload, request: Request, user=Depends(require_write_access)):
        try:
            with central_db.session() as db:
                result = CentralEnablementService.save_availability(db, payload.model_dump(), user["usuario"])
        except EnablementError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        audit(request, "AVAILABILITY_CREATE", "OK", str(result["id_availability"]), user, user.get("device", ""))
        return result

    @app.put("/api/v1/availability/{record_id}")
    def update_availability(record_id: int, payload: CollaboratorAvailabilityPayload, request: Request, user=Depends(require_write_access)):
        try:
            with central_db.session() as db:
                result = CentralEnablementService.save_availability(db, payload.model_dump(), user["usuario"], record_id)
        except EnablementError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        audit(request, "AVAILABILITY_UPDATE", "OK", str(record_id), user, user.get("device", ""))
        return result

    @app.get("/api/v1/eligibility/{collaborator_id}")
    def evaluate_eligibility(
        collaborator_id: int,
        start_date: str = Query(...),
        end_date: str = Query(...),
        unit_id: int | None = Query(default=None),
        _user: Dict[str, Any] = Depends(require_derived_access),
    ):
        try:
            with central_db.session() as db:
                return CentralEnablementService.evaluate(db, collaborator_id, start_date, end_date, unit_id)
        except EnablementError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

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

    web_root = Path(__file__).resolve().parent.parent / "web"
    if web_root.is_dir():
        @app.get("/", include_in_schema=False)
        def web_index():
            return FileResponse(web_root / "index.html")

        @app.get("/manifest.webmanifest", include_in_schema=False)
        def web_manifest():
            return FileResponse(
                web_root / "manifest.webmanifest",
                media_type="application/manifest+json",
            )

        @app.get("/sw.js", include_in_schema=False)
        def web_service_worker():
            return FileResponse(
                web_root / "sw.js",
                media_type="application/javascript",
                headers={"Service-Worker-Allowed": "/"},
            )

        app.mount("/web", StaticFiles(directory=web_root), name="web")

    return app


app = create_app()
