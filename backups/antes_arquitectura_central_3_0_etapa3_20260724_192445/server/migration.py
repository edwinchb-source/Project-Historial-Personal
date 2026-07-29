from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Type

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from server.database import CentralDatabase
from server.models import (
    CentralClient,
    CentralContract,
    CentralMiningUnit,
    CentralPermission,
    CentralPosition,
    CentralRole,
    CentralRolePermission,
    CentralSpecialty,
    CentralUser,
    CentralUserRole,
    MigrationRun,
)


@dataclass
class MigrationSummary:
    source: str
    dry_run: bool
    tables: Dict[str, Dict[str, int]]
    warnings: list[str]

    @property
    def total_read(self) -> int:
        return sum(item.get("read", 0) for item in self.tables.values())

    @property
    def total_written(self) -> int:
        return sum(item.get("written", 0) for item in self.tables.values())

    def as_dict(self) -> Dict[str, Any]:
        return {
            "source": self.source,
            "dry_run": self.dry_run,
            "tables": self.tables,
            "warnings": self.warnings,
            "total_read": self.total_read,
            "total_written": self.total_written,
        }


class LegacySQLiteMigrator:
    """Migra catálogos y seguridad desde SQLite a la base central.

    La operación es idempotente: actualiza por ID legado y no elimina registros
    centrales. El modo dry-run solo valida y cuenta.
    """

    TABLE_MAP = {
        "Rol": CentralRole,
        "Permiso": CentralPermission,
        "Usuario": CentralUser,
        "Cliente": CentralClient,
        "UnidadMinera": CentralMiningUnit,
        "Contrato": CentralContract,
        "Especialidad": CentralSpecialty,
        "Cargo": CentralPosition,
    }

    def __init__(self, central_db: CentralDatabase, source_path: Path):
        self.central_db = central_db
        self.source_path = Path(source_path).expanduser().resolve()

    def migrate(self, *, dry_run: bool = False) -> MigrationSummary:
        if not self.source_path.exists():
            raise FileNotFoundError(f"No existe la base SQLite origen: {self.source_path}")
        self.central_db.initialize()
        tables: Dict[str, Dict[str, int]] = {}
        warnings: list[str] = []

        with sqlite3.connect(self.source_path) as source:
            source.row_factory = sqlite3.Row
            available = {
                row[0]
                for row in source.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            required = [
                "Rol", "Permiso", "Usuario", "UsuarioRol", "RolPermiso",
                "Cliente", "Especialidad", "UnidadMinera", "Contrato", "Cargo",
            ]
            missing = [name for name in required if name not in available]
            if missing:
                warnings.append("Tablas no disponibles: " + ", ".join(missing))

            if dry_run:
                for table in required:
                    count = self._source_count(source, table) if table in available else 0
                    tables[table] = {"read": count, "written": 0}
                return MigrationSummary(str(self.source_path), True, tables, warnings)

            with self.central_db.session() as db:
                run = MigrationRun(
                    source_path=str(self.source_path),
                    status="EN_PROCESO",
                    detail="",
                )
                db.add(run)
                db.flush()
                try:
                    self._migrate_simple(source, db, "Rol", tables, self._role_values)
                    self._migrate_simple(source, db, "Permiso", tables, self._permission_values)
                    self._migrate_simple(source, db, "Usuario", tables, self._user_values)
                    self._migrate_associations(source, db, available, tables)
                    self._migrate_simple(source, db, "Cliente", tables, self._client_values)
                    self._migrate_simple(source, db, "Especialidad", tables, self._specialty_values)
                    self._migrate_simple(source, db, "UnidadMinera", tables, self._unit_values)
                    self._migrate_simple(source, db, "Contrato", tables, self._contract_values)
                    self._migrate_simple(source, db, "Cargo", tables, self._position_values)
                    self._sync_postgresql_sequences(db)
                    run.status = "COMPLETADA"
                    run.finished_at = datetime.now(timezone.utc)
                    run.detail = json.dumps(
                        MigrationSummary(str(self.source_path), False, tables, warnings).as_dict(),
                        ensure_ascii=False,
                    )
                except Exception as exc:
                    run.status = "ERROR"
                    run.finished_at = datetime.now(timezone.utc)
                    run.detail = str(exc)
                    raise

        return MigrationSummary(str(self.source_path), False, tables, warnings)

    @staticmethod
    def _source_count(source: sqlite3.Connection, table: str) -> int:
        try:
            return int(source.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])
        except sqlite3.Error:
            return 0

    def _migrate_simple(
        self,
        source: sqlite3.Connection,
        db: Session,
        table: str,
        tables: Dict[str, Dict[str, int]],
        mapper,
    ) -> None:
        try:
            rows = source.execute(f'SELECT * FROM "{table}"').fetchall()
        except sqlite3.Error:
            tables[table] = {"read": 0, "written": 0}
            return
        model = self.TABLE_MAP[table]
        written = 0
        for row in rows:
            pk_name, pk_value, values = mapper(dict(row))
            obj = db.get(model, pk_value)
            if obj is None:
                obj = model(**{pk_name: pk_value}, **values)
                db.add(obj)
            else:
                for key, value in values.items():
                    setattr(obj, key, value)
            written += 1
        db.flush()
        tables[table] = {"read": len(rows), "written": written}

    @staticmethod
    def _migrate_associations(
        source: sqlite3.Connection,
        db: Session,
        available: set[str],
        tables: Dict[str, Dict[str, int]],
    ) -> None:
        if "UsuarioRol" in available:
            rows = source.execute("SELECT idUsuario, idRol FROM UsuarioRol").fetchall()
            db.execute(delete(CentralUserRole))
            for row in rows:
                db.add(CentralUserRole(id_user=int(row[0]), id_role=int(row[1])))
            tables["UsuarioRol"] = {"read": len(rows), "written": len(rows)}
        else:
            tables["UsuarioRol"] = {"read": 0, "written": 0}

        if "RolPermiso" in available:
            rows = source.execute("SELECT idRol, idPermiso FROM RolPermiso").fetchall()
            db.execute(delete(CentralRolePermission))
            for row in rows:
                db.add(CentralRolePermission(id_role=int(row[0]), id_permission=int(row[1])))
            tables["RolPermiso"] = {"read": len(rows), "written": len(rows)}
        else:
            tables["RolPermiso"] = {"read": 0, "written": 0}
        db.flush()

    @staticmethod
    def _text(row: Dict[str, Any], key: str) -> str:
        value = row.get(key)
        return "" if value is None else str(value)

    @classmethod
    def _role_values(cls, row):
        return "id_role", int(row["idRol"]), {
            "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"),
            "description": cls._text(row, "descripcion"),
            "status": cls._text(row, "estado") or "ACTIVO",
        }

    @classmethod
    def _permission_values(cls, row):
        return "id_permission", int(row["idPermiso"]), {
            "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"),
            "module": cls._text(row, "modulo"),
            "status": cls._text(row, "estado") or "ACTIVO",
        }

    @classmethod
    def _user_values(cls, row):
        return "id_user", int(row["idUsuario"]), {
            "username": cls._text(row, "usuario"),
            "password_hash": cls._text(row, "passwordHash"),
            "first_names": cls._text(row, "nombres"),
            "last_names": cls._text(row, "apellidos"),
            "email": cls._text(row, "correo"),
            "status": cls._text(row, "estado") or "ACTIVO",
            "must_change_password": bool(row.get("debeCambiarClave") or 0),
            "failed_attempts": int(row.get("intentosFallidos") or 0),
            "locked_until": cls._text(row, "bloqueadoHasta"),
            "created_at_legacy": cls._text(row, "fechaCreacion"),
            "last_access_legacy": cls._text(row, "ultimoAcceso"),
        }

    @classmethod
    def _client_values(cls, row):
        return "id_client", int(row["idCliente"]), {
            "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"),
            "legal_name": cls._text(row, "razonSocial"),
            "tax_id": cls._text(row, "ruc"),
            "status": cls._text(row, "estado") or "ACTIVO",
            "created_at_legacy": cls._text(row, "fechaCreacion"),
        }

    @classmethod
    def _unit_values(cls, row):
        return "id_unit", int(row["idUnidad"]), {
            "id_client": int(row["idCliente"]),
            "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"),
            "department": cls._text(row, "departamento"),
            "province": cls._text(row, "provincia"),
            "district": cls._text(row, "distrito"),
            "status": cls._text(row, "estado") or "ACTIVO",
        }

    @classmethod
    def _contract_values(cls, row):
        return "id_contract", int(row["idContrato"]), {
            "id_client": int(row["idCliente"]),
            "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"),
            "contract_type": cls._text(row, "tipoContrato"),
            "start_date": cls._text(row, "fechaInicio"),
            "end_date": cls._text(row, "fechaFin"),
            "status": cls._text(row, "estado") or "ACTIVO",
        }

    @classmethod
    def _specialty_values(cls, row):
        return "id_specialty", int(row["idEspecialidad"]), {
            "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"),
            "description": cls._text(row, "descripcion"),
            "status": cls._text(row, "estado") or "ACTIVO",
            "created_at_legacy": cls._text(row, "fechaCreacion"),
        }

    @classmethod
    def _position_values(cls, row):
        return "id_position", int(row["idCargo"]), {
            "id_specialty": int(row["idEspecialidad"]),
            "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"),
            "category": cls._text(row, "categoria"),
            "description": cls._text(row, "descripcion"),
            "status": cls._text(row, "estado") or "ACTIVO",
            "created_at_legacy": cls._text(row, "fechaCreacion"),
        }

    @staticmethod
    def _sync_postgresql_sequences(db: Session) -> None:
        if db.bind is None or db.bind.dialect.name != "postgresql":
            return
        pairs = [
            ("central_role", "id_role"),
            ("central_permission", "id_permission"),
            ("central_user", "id_user"),
            ("central_client", "id_client"),
            ("central_mining_unit", "id_unit"),
            ("central_contract", "id_contract"),
            ("central_specialty", "id_specialty"),
            ("central_position", "id_position"),
        ]
        for table, column in pairs:
            db.execute(text(
                "SELECT setval(pg_get_serial_sequence(:table, :column), "
                f"COALESCE((SELECT MAX({column}) FROM {table}), 1), true)"
            ), {"table": table, "column": column})
