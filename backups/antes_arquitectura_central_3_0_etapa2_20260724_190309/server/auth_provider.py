from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, Optional

from services.password_service import PasswordService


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
            }
        except sqlite3.Error:
            return None
        finally:
            con.close()
