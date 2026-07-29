from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from sqlalchemy import select

from config.version import APP_NAME, CENTRAL_ARCHITECTURE_VERSION, DISPLAY_VERSION, VERSION
from server import SERVER_API_VERSION
from server.auth_provider import LegacySQLiteAuthProvider
from server.database import CentralDatabase
from server.models import ApiAudit, Device, RefreshSession
from server.schemas import DeviceStatusUpdate, LoginRequest, LogoutRequest, RefreshRequest, TokenResponse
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
    auth_provider = LegacySQLiteAuthProvider(cfg.legacy_sqlite_path)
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
        return {
            "idUsuario": int(payload["sub"]),
            "usuario": str(payload.get("username") or ""),
            "rol": str(payload.get("role") or "SIN ROL"),
            "permisos": list(payload.get("permissions") or []),
            "device": str(payload.get("device") or ""),
        }

    def require_admin(user: Dict[str, Any] = Depends(current_user)) -> Dict[str, Any]:
        permisos = set(user.get("permisos") or [])
        if user.get("rol") != "ADMINISTRADOR" and "SISTEMA.ADMIN" not in permisos:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permiso administrativo requerido")
        return user

    @app.get("/api/v1/health")
    def health() -> Dict[str, Any]:
        return {
            "status": "ok" if central_db.ping() else "degraded",
            "app": APP_NAME,
            "desktop_version": DISPLAY_VERSION,
            "source_version": VERSION,
            "central_architecture": CENTRAL_ARCHITECTURE_VERSION,
            "api_version": SERVER_API_VERSION,
            "database": "available" if central_db.ping() else "unavailable",
            "legacy_auth": "available" if auth_provider.available() else "unavailable",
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

        audit(request, "AUTH_LOGIN", "OK", "Inicio de sesión central", user, payload.device.code)
        public_user = {key: value for key, value in user.items() if key != "passwordHash"}
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in_seconds=cfg.access_token_minutes * 60,
            user=public_user,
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

        legacy_user = {
            "idUsuario": int(decoded["sub"]),
            "usuario": str(decoded.get("username") or ""),
            "rol": "SIN ROL",
            "permisos": [],
        }
        # La autorización fina se volverá a consultar en la etapa de migración PostgreSQL.
        access = tokens.create_access_token(legacy_user, str(decoded.get("device") or ""))
        audit(request, "AUTH_REFRESH", "OK", device_code=str(decoded.get("device") or ""))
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

    return app


app = create_app()
