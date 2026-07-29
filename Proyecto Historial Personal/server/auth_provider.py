from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from sqlalchemy import select

from services.password_service import PasswordService
from server.database import CentralDatabase
from server.models import (
    CentralPermission,
    CentralRole,
    CentralRolePermission,
    CentralUser,
    CentralUserRole,
)


class LegacySQLiteAuthProvider:
    """Lee usuarios vigentes de Desktop 2.7 sin exponer la base por red."""

    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)

    def available(self) -> bool:
        if not self.database_path.exists():
            return False
        try:
            with sqlite3.connect(self.database_path) as con:
                return con.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='Usuario'"
                ).fetchone() is not None
        except sqlite3.Error:
            return False

    def authenticate(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        if not self.available():
            return None
        con = sqlite3.connect(self.database_path)
        con.row_factory = sqlite3.Row
        try:
            row = con.execute(
                """SELECT u.idUsuario, u.usuario, u.passwordHash, u.nombres, u.apellidos,
                          u.correo, u.estado, COALESCE(r.codigo, 'SIN ROL') AS rol
                   FROM Usuario u
                   LEFT JOIN UsuarioRol ur ON ur.idUsuario=u.idUsuario
                   LEFT JOIN Rol r ON r.idRol=ur.idRol
                   WHERE u.usuario=? COLLATE NOCASE""",
                (username.strip(),),
            ).fetchone()
            if not row or row["estado"] != "ACTIVO":
                return None
            if not PasswordService.verificar(password, row["passwordHash"]):
                return None
            permisos = {
                item[0]
                for item in con.execute(
                    """SELECT p.codigo
                       FROM Permiso p
                       JOIN RolPermiso rp ON rp.idPermiso=p.idPermiso
                       JOIN UsuarioRol ur ON ur.idRol=rp.idRol
                       WHERE ur.idUsuario=? AND p.estado='ACTIVO'""",
                    (row["idUsuario"],),
                )
            }
            return {
                "idUsuario": int(row["idUsuario"]),
                "usuario": str(row["usuario"]),
                "nombres": str(row["nombres"] or ""),
                "apellidos": str(row["apellidos"] or ""),
                "correo": str(row["correo"] or ""),
                "rol": str(row["rol"] or "SIN ROL"),
                "permisos": sorted(permisos),
                "fuenteAutenticacion": "SQLITE_LEGACY",
            }
        except sqlite3.Error:
            return None
        finally:
            con.close()


class CentralAuthProvider:
    """Autentica primero contra las tablas centrales y usa SQLite solo como transición."""

    def __init__(self, central_db: CentralDatabase, legacy_path: Path):
        self.central_db = central_db
        self.legacy = LegacySQLiteAuthProvider(legacy_path)

    def available(self) -> bool:
        try:
            with self.central_db.session() as db:
                if db.scalar(select(CentralUser.id_user).limit(1)) is not None:
                    return True
        except Exception:
            pass
        return self.legacy.available()

    def authenticate(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        central = self._authenticate_central(username, password)
        if central is not None:
            return central
        return self.legacy.authenticate(username, password)

    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        try:
            with self.central_db.session() as db:
                user = db.get(CentralUser, int(user_id))
                if user is None or user.status != "ACTIVO":
                    return None
                return self._public_user(db, user)
        except Exception:
            return None

    def _authenticate_central(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        try:
            with self.central_db.session() as db:
                user = db.scalar(
                    select(CentralUser).where(CentralUser.username.ilike(username.strip()))
                )
                if user is None or user.status != "ACTIVO":
                    return None

                now = datetime.now(timezone.utc)
                locked_until = None
                if str(user.locked_until or "").strip():
                    try:
                        locked_until = datetime.fromisoformat(str(user.locked_until))
                        if locked_until.tzinfo is None:
                            locked_until = locked_until.replace(tzinfo=timezone.utc)
                    except ValueError:
                        locked_until = None
                if locked_until and locked_until > now:
                    return None

                if not PasswordService.verificar(password, user.password_hash):
                    attempts = int(user.failed_attempts or 0) + 1
                    user.failed_attempts = attempts
                    if attempts >= 5:
                        user.locked_until = (now + timedelta(minutes=15)).isoformat()
                    return None

                user.failed_attempts = 0
                user.locked_until = ""
                user.last_access_legacy = now.isoformat(timespec="seconds")
                return self._public_user(db, user)
        except Exception:
            return None

    @staticmethod
    def _public_user(db, user: CentralUser) -> Dict[str, Any]:
        role = db.scalar(
            select(CentralRole)
            .join(CentralUserRole, CentralUserRole.id_role == CentralRole.id_role)
            .where(CentralUserRole.id_user == user.id_user)
            .limit(1)
        )
        permissions = db.scalars(
            select(CentralPermission.code)
            .join(
                CentralRolePermission,
                CentralRolePermission.id_permission == CentralPermission.id_permission,
            )
            .join(CentralUserRole, CentralUserRole.id_role == CentralRolePermission.id_role)
            .where(
                CentralUserRole.id_user == user.id_user,
                CentralPermission.status == "ACTIVO",
            )
            .order_by(CentralPermission.code)
        ).all()
        return {
            "idUsuario": int(user.id_user),
            "usuario": str(user.username),
            "nombres": str(user.first_names or ""),
            "apellidos": str(user.last_names or ""),
            "correo": str(user.email or ""),
            "rol": str(role.code if role else "SIN ROL"),
            "permisos": list(permissions),
            "debeCambiarClave": bool(user.must_change_password),
            "fuenteAutenticacion": "CENTRAL",
        }
