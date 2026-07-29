from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

import jwt

from server.settings import ServerSettings


class TokenService:
    ALGORITHM = "HS256"

    def __init__(self, settings: ServerSettings):
        self.settings = settings

    def create_access_token(self, user: Dict[str, Any], device_code: str, session_id: int | None = None) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(user["idUsuario"]),
            "username": user["usuario"],
            "role": user.get("rol", "SIN ROL"),
            "permissions": list(user.get("permisos") or []),
            "device": device_code,
            "type": "access",
            "iat": now,
            "exp": now + timedelta(minutes=self.settings.access_token_minutes),
            "jti": secrets.token_hex(12),
            "sid": int(session_id) if session_id is not None else None,
        }
        return jwt.encode(payload, self.settings.jwt_secret, algorithm=self.ALGORITHM)

    def create_refresh_token(self, user: Dict[str, Any], device_code: str) -> tuple[str, datetime]:
        now = datetime.now(timezone.utc)
        expires = now + timedelta(days=self.settings.refresh_token_days)
        payload = {
            "sub": str(user["idUsuario"]),
            "username": user["usuario"],
            "device": device_code,
            "type": "refresh",
            "iat": now,
            "exp": expires,
            "jti": secrets.token_hex(24),
        }
        token = jwt.encode(payload, self.settings.jwt_secret, algorithm=self.ALGORITHM)
        return token, expires

    def decode(self, token: str, expected_type: str = "access") -> Dict[str, Any]:
        payload = jwt.decode(token, self.settings.jwt_secret, algorithms=[self.ALGORITHM])
        if payload.get("type") != expected_type:
            raise jwt.InvalidTokenError("Tipo de token inválido")
        return dict(payload)

    @staticmethod
    def token_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()
