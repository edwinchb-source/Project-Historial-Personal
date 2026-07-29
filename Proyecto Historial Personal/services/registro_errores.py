from __future__ import annotations

import platform
from contextlib import contextmanager
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from config.version import VERSION
from models.conexion import Conexion
from services.auditoria_operativa import AuditoriaOperativa


class RegistroErrores:
    def __init__(self, db_path: Optional[str | Path] = None):
        self.db_path = Path(db_path) if db_path else Conexion().bd
        AuditoriaOperativa(self.db_path).asegurar_estructura()

    def conectar(self):
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("PRAGMA busy_timeout = 5000")
        return con

    @contextmanager
    def _conexion(self):
        con = self.conectar()
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    def registrar(
        self,
        tipo_error: str,
        mensaje: str,
        traceback_texto: str = "",
        modulo: str = "APLICACION",
    ) -> int:
        with self._conexion() as con:
            contexto = con.execute(
                "SELECT idUsuario, usuario, equipo FROM ContextoAuditoria WHERE idContexto=1"
            ).fetchone()
            cursor = con.execute(
                """INSERT INTO ErrorAplicacion(
                       fechaHora, idUsuario, usuario, modulo, tipoError,
                       mensaje, traceback, versionApp, sistemaOperativo,
                       equipo, revisado
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)""",
                (
                    datetime.now().isoformat(timespec="seconds"),
                    contexto["idUsuario"] if contexto else None,
                    contexto["usuario"] if contexto else "SISTEMA",
                    str(modulo or "APLICACION"),
                    str(tipo_error or "Exception"),
                    str(mensaje or "Error sin mensaje"),
                    str(traceback_texto or ""),
                    VERSION,
                    platform.platform(),
                    (contexto["equipo"] if contexto else platform.node()) or "EQUIPO LOCAL",
                ),
            )
            return int(cursor.lastrowid)

    def listar(self, limite: int = 200, solo_pendientes: bool = False):
        limite = max(1, min(int(limite), 2000))
        with self._conexion() as con:
            if solo_pendientes:
                filas = con.execute(
                    """SELECT * FROM ErrorAplicacion
                       WHERE revisado=0 ORDER BY idError DESC LIMIT ?""",
                    (limite,),
                ).fetchall()
            else:
                filas = con.execute(
                    "SELECT * FROM ErrorAplicacion ORDER BY idError DESC LIMIT ?",
                    (limite,),
                ).fetchall()
            return [dict(f) for f in filas]

    def contar_pendientes(self) -> int:
        with self._conexion() as con:
            return int(
                con.execute("SELECT COUNT(*) FROM ErrorAplicacion WHERE revisado=0").fetchone()[0]
            )

    def marcar_revisado(self, id_error: int, observacion: str = "") -> None:
        with self._conexion() as con:
            con.execute(
                """UPDATE ErrorAplicacion
                   SET revisado=1, observacionRevision=? WHERE idError=?""",
                (str(observacion or ""), int(id_error)),
            )
