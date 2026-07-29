from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Iterable

from sqlalchemy import func, select

from services.password_service import PasswordService
from server.models import (
    CentralPermission,
    CentralRole,
    CentralRolePermission,
    CentralUser,
    CentralUserRole,
    Device,
    RefreshSession,
)


class CentralSecurityError(ValueError):
    pass


class CentralSecurityConflict(CentralSecurityError):
    pass


class CentralSecurityProtection(CentralSecurityError):
    pass


class CentralSecurityService:
    @staticmethod
    def _role(db, role_code: str) -> CentralRole:
        code = str(role_code or "").strip().upper()
        role = db.scalar(
            select(CentralRole).where(
                CentralRole.code == code,
                CentralRole.status == "ACTIVO",
            )
        )
        if role is None:
            raise CentralSecurityError("El rol seleccionado no existe o está inactivo.")
        return role

    @staticmethod
    def _role_code(db, user_id: int) -> str:
        return str(
            db.scalar(
                select(CentralRole.code)
                .join(CentralUserRole, CentralUserRole.id_role == CentralRole.id_role)
                .where(CentralUserRole.id_user == int(user_id))
                .limit(1)
            )
            or "SIN ROL"
        )

    @classmethod
    def serialize_user(cls, db, user: CentralUser) -> Dict[str, Any]:
        return {
            "id_user": int(user.id_user),
            "username": str(user.username),
            "first_names": str(user.first_names or ""),
            "last_names": str(user.last_names or ""),
            "email": str(user.email or ""),
            "status": str(user.status or "ACTIVO"),
            "must_change_password": bool(user.must_change_password),
            "failed_attempts": int(user.failed_attempts or 0),
            "locked_until": str(user.locked_until or ""),
            "created_at_legacy": str(user.created_at_legacy or ""),
            "last_access_legacy": str(user.last_access_legacy or ""),
            "role": cls._role_code(db, user.id_user),
        }

    @classmethod
    def get_user(cls, db, user_id: int) -> Dict[str, Any] | None:
        row = db.get(CentralUser, int(user_id))
        return cls.serialize_user(db, row) if row else None

    @classmethod
    def list_users(cls, db) -> list[Dict[str, Any]]:
        rows = db.scalars(
            select(CentralUser).order_by(
                CentralUser.last_names,
                CentralUser.first_names,
                CentralUser.username,
            )
        ).all()
        return [cls.serialize_user(db, row) for row in rows]

    @staticmethod
    def list_roles(db) -> list[Dict[str, Any]]:
        rows = db.scalars(select(CentralRole).order_by(CentralRole.name)).all()
        return [
            {
                "id_role": int(row.id_role),
                "code": str(row.code),
                "name": str(row.name),
                "description": str(row.description or ""),
                "status": str(row.status or "ACTIVO"),
            }
            for row in rows
        ]

    @staticmethod
    def list_permissions(db) -> list[Dict[str, Any]]:
        rows = db.scalars(
            select(CentralPermission).order_by(
                CentralPermission.module,
                CentralPermission.code,
            )
        ).all()
        return [
            {
                "id_permission": int(row.id_permission),
                "code": str(row.code),
                "name": str(row.name),
                "module": str(row.module or "GENERAL"),
                "status": str(row.status or "ACTIVO"),
            }
            for row in rows
        ]

    @staticmethod
    def role_permissions(db, role_id: int) -> list[str]:
        role = db.get(CentralRole, int(role_id))
        if role is None:
            raise CentralSecurityError("Rol no encontrado.")
        return list(
            db.scalars(
                select(CentralPermission.code)
                .join(
                    CentralRolePermission,
                    CentralRolePermission.id_permission == CentralPermission.id_permission,
                )
                .where(
                    CentralRolePermission.id_role == int(role_id),
                    CentralPermission.status == "ACTIVO",
                )
                .order_by(CentralPermission.code)
            ).all()
        )

    @classmethod
    def create_user(cls, db, data: Dict[str, Any]) -> Dict[str, Any]:
        username = str(data.get("username") or "").strip()
        if len(username) < 4:
            raise CentralSecurityError("El usuario debe tener al menos 4 caracteres.")
        existing = db.scalar(
            select(CentralUser).where(func.lower(CentralUser.username) == username.lower())
        )
        if existing is not None:
            raise CentralSecurityConflict("El nombre de usuario ya existe.")
        role = cls._role(db, data.get("role_code", ""))
        user = CentralUser(
            username=username,
            password_hash=PasswordService.generar_hash(str(data.get("password") or "")),
            first_names=str(data.get("first_names") or "").strip(),
            last_names=str(data.get("last_names") or "").strip(),
            email=str(data.get("email") or "").strip(),
            status="ACTIVO",
            must_change_password=False,
            failed_attempts=0,
            locked_until="",
            created_at_legacy=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        if not user.first_names or not user.last_names:
            raise CentralSecurityError("Nombres y apellidos son obligatorios.")
        db.add(user)
        db.flush()
        db.add(CentralUserRole(id_user=user.id_user, id_role=role.id_role))
        db.flush()
        return cls.serialize_user(db, user)

    @classmethod
    def _active_admin_count(cls, db) -> int:
        return int(
            db.scalar(
                select(func.count(CentralUser.id_user))
                .join(CentralUserRole, CentralUserRole.id_user == CentralUser.id_user)
                .join(CentralRole, CentralRole.id_role == CentralUserRole.id_role)
                .where(
                    CentralUser.status == "ACTIVO",
                    CentralRole.code == "ADMINISTRADOR",
                    CentralRole.status == "ACTIVO",
                )
            )
            or 0
        )

    @classmethod
    def update_user(
        cls,
        db,
        user_id: int,
        data: Dict[str, Any],
        actor_user_id: int,
    ) -> Dict[str, Any]:
        target = db.get(CentralUser, int(user_id))
        if target is None:
            raise CentralSecurityError("Usuario no encontrado.")
        role = cls._role(db, data.get("role_code", ""))
        new_status = str(data.get("status") or "ACTIVO").strip().upper()
        if new_status not in {"ACTIVO", "INACTIVO"}:
            raise CentralSecurityError("Estado de usuario no válido.")
        current_role = cls._role_code(db, target.id_user)
        removing_last_admin = (
            target.status == "ACTIVO"
            and current_role == "ADMINISTRADOR"
            and (new_status != "ACTIVO" or role.code != "ADMINISTRADOR")
            and cls._active_admin_count(db) <= 1
        )
        if removing_last_admin:
            raise CentralSecurityProtection(
                "No se puede desactivar ni cambiar el rol del último administrador activo."
            )
        if int(target.id_user) == int(actor_user_id) and new_status != "ACTIVO":
            raise CentralSecurityProtection("No puede desactivar su propio usuario.")

        first_names = str(data.get("first_names") or "").strip()
        last_names = str(data.get("last_names") or "").strip()
        if not first_names or not last_names:
            raise CentralSecurityError("Nombres y apellidos son obligatorios.")
        target.first_names = first_names
        target.last_names = last_names
        target.email = str(data.get("email") or "").strip()
        target.status = new_status
        db.query(CentralUserRole).filter(CentralUserRole.id_user == target.id_user).delete()
        db.add(CentralUserRole(id_user=target.id_user, id_role=role.id_role))
        if new_status != "ACTIVO":
            cls.revoke_user_sessions(db, target.id_user)
        db.flush()
        return cls.serialize_user(db, target)

    @classmethod
    def reset_password(
        cls,
        db,
        user_id: int,
        password: str,
        revoke_sessions: bool = True,
    ) -> Dict[str, Any]:
        target = db.get(CentralUser, int(user_id))
        if target is None:
            raise CentralSecurityError("Usuario no encontrado.")
        target.password_hash = PasswordService.generar_hash(password)
        target.must_change_password = False
        target.failed_attempts = 0
        target.locked_until = ""
        if revoke_sessions:
            cls.revoke_user_sessions(db, target.id_user)
        db.flush()
        return {"id_user": int(target.id_user), "sessions_revoked": bool(revoke_sessions)}

    @classmethod
    def set_role_permissions(
        cls,
        db,
        role_id: int,
        permission_codes: Iterable[str],
    ) -> Dict[str, Any]:
        role = db.get(CentralRole, int(role_id))
        if role is None:
            raise CentralSecurityError("Rol no encontrado.")
        if role.code == "ADMINISTRADOR":
            raise CentralSecurityProtection(
                "Los permisos del rol ADMINISTRADOR son protegidos y no pueden reducirse."
            )
        codes = sorted({str(code or "").strip().upper() for code in permission_codes if str(code or "").strip()})
        permissions = db.scalars(
            select(CentralPermission).where(
                CentralPermission.code.in_(codes) if codes else CentralPermission.id_permission == -1,
                CentralPermission.status == "ACTIVO",
            )
        ).all()
        found = {row.code for row in permissions}
        missing = sorted(set(codes) - found)
        if missing:
            raise CentralSecurityError(
                "Permisos inexistentes o inactivos: " + ", ".join(missing)
            )
        db.query(CentralRolePermission).filter(
            CentralRolePermission.id_role == role.id_role
        ).delete()
        for permission in permissions:
            db.add(
                CentralRolePermission(
                    id_role=role.id_role,
                    id_permission=permission.id_permission,
                )
            )
        db.flush()
        return {
            "id_role": int(role.id_role),
            "role": role.code,
            "permission_codes": codes,
        }

    @staticmethod
    def list_sessions(db) -> list[Dict[str, Any]]:
        now = datetime.now(timezone.utc)
        rows = db.scalars(
            select(RefreshSession).order_by(RefreshSession.created_at.desc())
        ).all()
        result = []
        for row in rows:
            expires = row.expires_at
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=timezone.utc)
            status = "REVOCADA" if row.revoked else ("VENCIDA" if expires < now else "ACTIVA")
            result.append({
                "id": int(row.id),
                "user_id": int(row.user_id),
                "username": str(row.username),
                "device_code": str(row.device_code),
                "created_at": row.created_at.isoformat() if row.created_at else "",
                "expires_at": row.expires_at.isoformat() if row.expires_at else "",
                "status": status,
            })
        return result

    @staticmethod
    def revoke_session(db, session_id: int) -> bool:
        row = db.get(RefreshSession, int(session_id))
        if row is None:
            raise CentralSecurityError("Sesión no encontrada.")
        row.revoked = True
        return True

    @staticmethod
    def revoke_user_sessions(db, user_id: int) -> int:
        rows = db.scalars(
            select(RefreshSession).where(
                RefreshSession.user_id == int(user_id),
                RefreshSession.revoked.is_(False),
            )
        ).all()
        for row in rows:
            row.revoked = True
        return len(rows)

    @staticmethod
    def revoke_device_sessions(db, device_code: str) -> int:
        rows = db.scalars(
            select(RefreshSession).where(
                RefreshSession.device_code == str(device_code),
                RefreshSession.revoked.is_(False),
            )
        ).all()
        for row in rows:
            row.revoked = True
        return len(rows)

    @classmethod
    def update_device_status(
        cls,
        db,
        device_code: str,
        status: str,
        current_device: str,
    ) -> Dict[str, Any]:
        target_status = str(status or "").strip().upper()
        device = db.scalar(select(Device).where(Device.device_code == str(device_code)))
        if device is None:
            raise CentralSecurityError("Dispositivo no encontrado.")
        if str(device_code) == str(current_device) and target_status == "BLOQUEADO":
            raise CentralSecurityProtection(
                "No puede bloquear el dispositivo desde el cual administra el sistema."
            )
        device.status = target_status
        revoked = 0
        if target_status == "BLOQUEADO":
            revoked = cls.revoke_device_sessions(db, device_code)
        return {
            "device_code": str(device_code),
            "status": target_status,
            "sessions_revoked": revoked,
        }
