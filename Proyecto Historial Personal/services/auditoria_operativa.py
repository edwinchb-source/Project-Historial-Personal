from __future__ import annotations

import json
from contextlib import contextmanager
import platform
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Sequence

from models.conexion import Conexion


class AuditoriaOperativa:
    """Auditoría transversal para cambios realizados sobre las tablas operativas.

    La aplicación es local y de un solo usuario por proceso. El usuario activo se
    conserva en ``ContextoAuditoria`` y los triggers SQLite lo utilizan para
    registrar altas, modificaciones y eliminaciones, incluso cuando el cambio se
    ejecuta desde una importación masiva.
    """

    TABLAS_AUDITADAS: Dict[str, Dict[str, Any]] = {
        "Cliente": {
            "modulo": "CLIENTES",
            "id": "idCliente",
            "detalle": ("codigo", "nombre", "ruc"),
        },
        "UnidadMinera": {
            "modulo": "UNIDADES_MINERAS",
            "id": "idUnidad",
            "detalle": ("codigo", "nombre", "idCliente"),
        },
        "Contrato": {
            "modulo": "CONTRATOS",
            "id": "idContrato",
            "detalle": ("codigo", "nombre", "idCliente"),
        },
        "Especialidad": {
            "modulo": "ESPECIALIDADES",
            "id": "idEspecialidad",
            "detalle": ("codigo", "nombre"),
        },
        "Cargo": {
            "modulo": "CARGOS",
            "id": "idCargo",
            "detalle": ("codigo", "nombre", "idEspecialidad"),
        },
        "Colaborador": {
            "modulo": "COLABORADORES",
            "id": "idColaborador",
            "detalle": ("dni", "apellidoPaterno", "apellidoMaterno", "nombres"),
        },
        "Proyecto": {
            "modulo": "PROYECTOS",
            "id": "idProyecto",
            "detalle": ("codigoProyecto", "nombre", "idContrato", "idUnidad"),
        },
        "ParticipacionProyecto": {
            "modulo": "EXPERIENCIAS",
            "id": "idParticipacion",
            "detalle": (
                "idColaborador",
                "idProyecto",
                "idCargo",
                "fechaInicio",
                "fechaFin",
                "desempeno",
            ),
        },
        "Equipo": {
            "modulo": "CATALOGO_TECNICO",
            "id": "idEquipo",
            "detalle": ("codigo", "nombre", "tipoEquipo"),
        },
        "Actividad": {
            "modulo": "CATALOGO_TECNICO",
            "id": "idActividad",
            "detalle": ("codigo", "nombre", "tipoActividad"),
        },
        "HistorialActividad": {
            "modulo": "DETALLE_TECNICO",
            "id": "idHistorial",
            "detalle": ("idParticipacion", "idActividad", "idEquipo", "fechaActividad"),
        },
        "TipoCertificacion": {
            "modulo": "CERTIFICACIONES",
            "id": "idTipoCertificacion",
            "detalle": ("codigo", "nombre", "categoria"),
        },
        "CertificacionColaborador": {
            "modulo": "CERTIFICACIONES",
            "id": "idCertificacionColaborador",
            "detalle": ("idColaborador", "idTipoCertificacion", "fechaVencimiento"),
        },
    }

    def __init__(self, db_path: Optional[Path | str] = None):
        self.db_path = Path(db_path) if db_path else Conexion().bd

    def conectar(self) -> sqlite3.Connection:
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

    def asegurar_estructura(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._conexion() as con:
            con.executescript(
                """
                CREATE TABLE IF NOT EXISTS ContextoAuditoria (
                    idContexto INTEGER PRIMARY KEY CHECK(idContexto = 1),
                    idUsuario INTEGER,
                    usuario TEXT NOT NULL DEFAULT 'SISTEMA',
                    equipo TEXT,
                    actualizadoEn TEXT
                );

                INSERT OR IGNORE INTO ContextoAuditoria(
                    idContexto, idUsuario, usuario, equipo, actualizadoEn
                ) VALUES (1, NULL, 'SISTEMA', '', '');

                CREATE TABLE IF NOT EXISTS ErrorAplicacion (
                    idError INTEGER PRIMARY KEY AUTOINCREMENT,
                    fechaHora TEXT NOT NULL,
                    idUsuario INTEGER,
                    usuario TEXT NOT NULL,
                    modulo TEXT,
                    tipoError TEXT NOT NULL,
                    mensaje TEXT NOT NULL,
                    traceback TEXT,
                    versionApp TEXT,
                    sistemaOperativo TEXT,
                    equipo TEXT,
                    revisado INTEGER NOT NULL DEFAULT 0,
                    observacionRevision TEXT,
                    FOREIGN KEY (idUsuario) REFERENCES Usuario(idUsuario) ON DELETE SET NULL
                );

                CREATE INDEX IF NOT EXISTS idx_error_fecha
                    ON ErrorAplicacion(fechaHora DESC);
                CREATE INDEX IF NOT EXISTS idx_error_revisado
                    ON ErrorAplicacion(revisado, fechaHora DESC);
                """
            )
            self._crear_triggers(con)

    def _columnas(self, con: sqlite3.Connection, tabla: str) -> set[str]:
        return {str(f[1]) for f in con.execute(f'PRAGMA table_info("{tabla}")')}

    def _tabla_existe(self, con: sqlite3.Connection, tabla: str) -> bool:
        return con.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (tabla,),
        ).fetchone() is not None

    @staticmethod
    def _sql_detalle(prefijo: str, columnas: Sequence[str]) -> str:
        partes = []
        for columna in columnas:
            etiqueta = columna.replace("'", "''")
            partes.append(
                f"'{etiqueta}=' || COALESCE(CAST({prefijo}.\"{columna}\" AS TEXT), '')"
            )
        return " || ' | ' || ".join(partes) if partes else "''"

    def _crear_triggers(self, con: sqlite3.Connection) -> None:
        for tabla, cfg in self.TABLAS_AUDITADAS.items():
            if not self._tabla_existe(con, tabla):
                continue
            columnas = self._columnas(con, tabla)
            id_col = cfg["id"]
            if id_col not in columnas:
                continue
            detalle_cols = [c for c in cfg["detalle"] if c in columnas]
            modulo = str(cfg["modulo"]).replace("'", "''")
            tabla_segura = tabla.replace('"', '""')
            base_name = "aud26_" + "".join(ch.lower() if ch.isalnum() else "_" for ch in tabla)

            for sufijo, momento, accion, prefijo in (
                ("ins", "AFTER INSERT", "CREAR", "NEW"),
                ("upd", "AFTER UPDATE", "ACTUALIZAR", "NEW"),
                ("del", "AFTER DELETE", "ELIMINAR", "OLD"),
            ):
                trigger = f"trg_{base_name}_{sufijo}"
                detalle_expr = self._sql_detalle(prefijo, detalle_cols)
                sql = f'''
                    CREATE TRIGGER IF NOT EXISTS "{trigger}"
                    {momento} ON "{tabla_segura}"
                    BEGIN
                        INSERT INTO Auditoria(
                            idUsuario, usuario, fechaHora, modulo, accion,
                            entidad, registroId, detalle, equipo
                        ) VALUES (
                            (SELECT idUsuario FROM ContextoAuditoria WHERE idContexto=1),
                            COALESCE((SELECT usuario FROM ContextoAuditoria WHERE idContexto=1), 'SISTEMA'),
                            strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime'),
                            '{modulo}',
                            '{accion}',
                            '{tabla_segura}',
                            CAST({prefijo}."{id_col}" AS TEXT),
                            {detalle_expr},
                            COALESCE((SELECT equipo FROM ContextoAuditoria WHERE idContexto=1), '')
                        );
                    END;
                '''
                con.execute(sql)

    def establecer_contexto(
        self,
        usuario: str,
        id_usuario: Optional[int] = None,
        equipo: Optional[str] = None,
    ) -> None:
        self.asegurar_estructura()
        with self._conexion() as con:
            con.execute(
                """INSERT INTO ContextoAuditoria(
                       idContexto, idUsuario, usuario, equipo, actualizadoEn
                   ) VALUES (1, ?, ?, ?, ?)
                   ON CONFLICT(idContexto) DO UPDATE SET
                       idUsuario=excluded.idUsuario,
                       usuario=excluded.usuario,
                       equipo=excluded.equipo,
                       actualizadoEn=excluded.actualizadoEn""",
                (
                    id_usuario,
                    str(usuario or "SISTEMA"),
                    equipo or platform.node() or "EQUIPO LOCAL",
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )

    def limpiar_contexto(self) -> None:
        if not self.db_path.exists():
            return
        try:
            with self._conexion() as con:
                if not self._tabla_existe(con, "ContextoAuditoria"):
                    return
                con.execute(
                    """UPDATE ContextoAuditoria
                       SET idUsuario=NULL, usuario='SISTEMA', equipo=?, actualizadoEn=?
                       WHERE idContexto=1""",
                    (
                        platform.node() or "EQUIPO LOCAL",
                        datetime.now().isoformat(timespec="seconds"),
                    ),
                )
        except sqlite3.Error:
            return

    def registrar_evento(
        self,
        modulo: str,
        accion: str,
        entidad: str = "",
        registro_id: str = "",
        detalle: Any = "",
        usuario: Optional[str] = None,
        id_usuario: Optional[int] = None,
    ) -> None:
        self.asegurar_estructura()
        if isinstance(detalle, (dict, list, tuple)):
            detalle = json.dumps(detalle, ensure_ascii=False, default=str)
        with self._conexion() as con:
            contexto = con.execute(
                "SELECT idUsuario, usuario, equipo FROM ContextoAuditoria WHERE idContexto=1"
            ).fetchone()
            con.execute(
                """INSERT INTO Auditoria(
                       idUsuario, usuario, fechaHora, modulo, accion,
                       entidad, registroId, detalle, equipo
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    id_usuario if id_usuario is not None else (contexto["idUsuario"] if contexto else None),
                    usuario or (contexto["usuario"] if contexto else "SISTEMA"),
                    datetime.now().isoformat(timespec="seconds"),
                    str(modulo or "SISTEMA"),
                    str(accion or "EVENTO"),
                    str(entidad or ""),
                    str(registro_id or ""),
                    str(detalle or ""),
                    (contexto["equipo"] if contexto else platform.node()) or "EQUIPO LOCAL",
                ),
            )

    def cantidad_triggers(self) -> int:
        if not self.db_path.exists():
            return 0
        with self._conexion() as con:
            return int(
                con.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND name LIKE 'trg_aud26_%'"
                ).fetchone()[0]
            )
