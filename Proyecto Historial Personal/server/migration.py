from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from sqlalchemy import delete, text
from sqlalchemy.orm import Session

from server.database import CentralDatabase
from server.models import (
    CentralCertificationType,
    CentralClient,
    CentralCollaborator,
    CentralCollaboratorCertification,
    CentralContract,
    CentralEquipment,
    CentralTechnicalActivity,
    CentralMiningUnit,
    CentralParticipation,
    CentralPermission,
    CentralPosition,
    CentralProject,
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

    @property
    def total_skipped(self) -> int:
        return sum(item.get("skipped", 0) for item in self.tables.values())

    def as_dict(self) -> Dict[str, Any]:
        return {
            "source": self.source,
            "dry_run": self.dry_run,
            "tables": self.tables,
            "warnings": self.warnings,
            "total_read": self.total_read,
            "total_written": self.total_written,
            "total_skipped": self.total_skipped,
        }


class LegacySQLiteMigrator:
    """Migra seguridad, catálogos y núcleo operativo de SQLite a la base central.

    La operación es idempotente: actualiza por ID legado, no elimina registros
    centrales y omite relaciones huérfanas dejando una advertencia verificable.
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
        "Proyecto": CentralProject,
        "Colaborador": CentralCollaborator,
        "ParticipacionProyecto": CentralParticipation,
        "TipoCertificacion": CentralCertificationType,
        "CertificacionColaborador": CentralCollaboratorCertification,
        "Equipo": CentralEquipment,
        "Actividad": CentralTechnicalActivity,
    }

    REQUIRED_TABLES = [
        "Rol", "Permiso", "Usuario", "UsuarioRol", "RolPermiso",
        "Cliente", "Especialidad", "UnidadMinera", "Contrato", "Cargo",
        "Proyecto", "Colaborador", "ParticipacionProyecto",
    ]
    OPTIONAL_TABLES = [
        "TipoCertificacion",
        "CertificacionColaborador",
        "Equipo",
        "Actividad",
    ]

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
            missing = [name for name in self.REQUIRED_TABLES if name not in available]
            if missing:
                warnings.append("Tablas requeridas no disponibles: " + ", ".join(missing))
            optional_missing = [name for name in self.OPTIONAL_TABLES if name not in available]
            if optional_missing:
                warnings.append("Módulos opcionales no disponibles: " + ", ".join(optional_missing))

            all_tables = self.REQUIRED_TABLES + self.OPTIONAL_TABLES
            if dry_run:
                for table in all_tables:
                    count = self._source_count(source, table) if table in available else 0
                    tables[table] = {"read": count, "written": 0, "skipped": 0}
                return MigrationSummary(str(self.source_path), True, tables, warnings)

            with self.central_db.session() as db:
                run = MigrationRun(source_path=str(self.source_path), status="EN_PROCESO", detail="")
                db.add(run)
                db.flush()
                try:
                    self._migrate_simple(source, db, "Rol", tables, warnings, self._role_values)
                    self._migrate_simple(source, db, "Permiso", tables, warnings, self._permission_values)
                    self._migrate_simple(source, db, "Usuario", tables, warnings, self._user_values)
                    self._migrate_associations(source, db, available, tables, warnings)
                    self._migrate_simple(source, db, "Cliente", tables, warnings, self._client_values)
                    self._migrate_simple(source, db, "Especialidad", tables, warnings, self._specialty_values)
                    self._migrate_simple(source, db, "UnidadMinera", tables, warnings, self._unit_values)
                    self._migrate_simple(source, db, "Contrato", tables, warnings, self._contract_values)
                    self._migrate_simple(source, db, "Cargo", tables, warnings, self._position_values)
                    self._migrate_simple(source, db, "Proyecto", tables, warnings, self._project_values)
                    self._migrate_simple(source, db, "Colaborador", tables, warnings, self._collaborator_values)
                    self._migrate_simple(
                        source, db, "ParticipacionProyecto", tables, warnings, self._participation_values
                    )
                    self._migrate_simple(
                        source, db, "TipoCertificacion", tables, warnings, self._certification_type_values
                    )
                    self._migrate_simple(
                        source, db, "CertificacionColaborador", tables, warnings, self._certification_values
                    )
                    self._migrate_simple(
                        source, db, "Equipo", tables, warnings, self._equipment_values
                    )
                    self._migrate_simple(
                        source, db, "Actividad", tables, warnings, self._activity_values
                    )
                    self._sync_postgresql_sequences(db)
                    summary = MigrationSummary(str(self.source_path), False, tables, warnings)
                    run.status = "COMPLETADA_CON_ADVERTENCIAS" if warnings else "COMPLETADA"
                    run.finished_at = datetime.now(timezone.utc)
                    run.detail = json.dumps(summary.as_dict(), ensure_ascii=False)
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
        warnings: list[str],
        mapper,
    ) -> None:
        try:
            rows = source.execute(f'SELECT * FROM "{table}"').fetchall()
        except sqlite3.Error:
            tables[table] = {"read": 0, "written": 0, "skipped": 0}
            return
        model = self.TABLE_MAP[table]
        written = 0
        skipped = 0
        for row in rows:
            row_data = dict(row)
            try:
                pk_name, pk_value, values = mapper(row_data)
            except (KeyError, TypeError, ValueError) as error:
                skipped += 1
                legacy_id = next(
                    (value for key, value in row_data.items() if str(key).lower().startswith("id")),
                    "SIN_ID",
                )
                warnings.append(
                    f"{table} ID {legacy_id} omitido por dato inválido: {error}"
                )
                continue
            reason = self._invalid_reference(db, table, values)
            if reason:
                skipped += 1
                warnings.append(f"{table} ID {pk_value} omitido: {reason}")
                continue
            obj = db.get(model, pk_value)
            if obj is None:
                obj = model(**{pk_name: pk_value}, **values)
                db.add(obj)
            else:
                for key, value in values.items():
                    setattr(obj, key, value)
            written += 1
        db.flush()
        tables[table] = {"read": len(rows), "written": written, "skipped": skipped}

    @staticmethod
    def _migrate_associations(
        source: sqlite3.Connection,
        db: Session,
        available: set[str],
        tables: Dict[str, Dict[str, int]],
        warnings: list[str],
    ) -> None:
        if "UsuarioRol" in available:
            rows = source.execute("SELECT idUsuario, idRol FROM UsuarioRol").fetchall()
            db.execute(delete(CentralUserRole))
            written = 0
            for row in rows:
                if db.get(CentralUser, int(row[0])) is None or db.get(CentralRole, int(row[1])) is None:
                    warnings.append(f"UsuarioRol ({row[0]}, {row[1]}) omitido por referencia inexistente")
                    continue
                db.add(CentralUserRole(id_user=int(row[0]), id_role=int(row[1])))
                written += 1
            tables["UsuarioRol"] = {"read": len(rows), "written": written, "skipped": len(rows)-written}
        else:
            tables["UsuarioRol"] = {"read": 0, "written": 0, "skipped": 0}

        if "RolPermiso" in available:
            rows = source.execute("SELECT idRol, idPermiso FROM RolPermiso").fetchall()
            db.execute(delete(CentralRolePermission))
            written = 0
            for row in rows:
                if db.get(CentralRole, int(row[0])) is None or db.get(CentralPermission, int(row[1])) is None:
                    warnings.append(f"RolPermiso ({row[0]}, {row[1]}) omitido por referencia inexistente")
                    continue
                db.add(CentralRolePermission(id_role=int(row[0]), id_permission=int(row[1])))
                written += 1
            tables["RolPermiso"] = {"read": len(rows), "written": written, "skipped": len(rows)-written}
        else:
            tables["RolPermiso"] = {"read": 0, "written": 0, "skipped": 0}
        db.flush()

    @staticmethod
    def _invalid_reference(db: Session, table: str, values: Dict[str, Any]) -> str:
        checks = {
            "UnidadMinera": [(CentralClient, "id_client", "cliente")],
            "Contrato": [(CentralClient, "id_client", "cliente")],
            "Cargo": [(CentralSpecialty, "id_specialty", "especialidad")],
            "Proyecto": [
                (CentralContract, "id_contract", "contrato"),
                (CentralMiningUnit, "id_unit", "unidad minera"),
            ],
            "ParticipacionProyecto": [
                (CentralCollaborator, "id_collaborator", "colaborador"),
                (CentralProject, "id_project", "proyecto"),
                (CentralPosition, "id_position", "cargo"),
            ],
            "CertificacionColaborador": [
                (CentralCollaborator, "id_collaborator", "colaborador"),
                (CentralCertificationType, "id_certification_type", "tipo de certificación"),
            ],
        }
        for model, key, label in checks.get(table, []):
            value = values.get(key)
            if value is None or db.get(model, int(value)) is None:
                return f"{label} {value} inexistente"
        if table == "Proyecto":
            contract = db.get(CentralContract, int(values["id_contract"]))
            unit = db.get(CentralMiningUnit, int(values["id_unit"]))
            if contract and unit and contract.id_client != unit.id_client:
                return "contrato y unidad minera pertenecen a clientes diferentes"
        return ""

    @staticmethod
    def _text(row: Dict[str, Any], key: str) -> str:
        value = row.get(key)
        return "" if value is None else str(value)

    @staticmethod
    def _int_or_none(value: Any):
        if value in (None, ""):
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _role_values(cls, row):
        return "id_role", int(row["idRol"]), {
            "code": cls._text(row, "codigo").upper(), "name": cls._text(row, "nombre"),
            "description": cls._text(row, "descripcion"), "status": cls._text(row, "estado") or "ACTIVO",
        }

    @classmethod
    def _permission_values(cls, row):
        return "id_permission", int(row["idPermiso"]), {
            "code": cls._text(row, "codigo").upper(), "name": cls._text(row, "nombre"),
            "module": cls._text(row, "modulo"), "status": cls._text(row, "estado") or "ACTIVO",
        }

    @classmethod
    def _user_values(cls, row):
        return "id_user", int(row["idUsuario"]), {
            "username": cls._text(row, "usuario"), "password_hash": cls._text(row, "passwordHash"),
            "first_names": cls._text(row, "nombres"), "last_names": cls._text(row, "apellidos"),
            "email": cls._text(row, "correo"), "status": cls._text(row, "estado") or "ACTIVO",
            "must_change_password": bool(row.get("debeCambiarClave") or 0),
            "failed_attempts": int(row.get("intentosFallidos") or 0),
            "locked_until": cls._text(row, "bloqueadoHasta"),
            "created_at_legacy": cls._text(row, "fechaCreacion"),
            "last_access_legacy": cls._text(row, "ultimoAcceso"),
        }

    @classmethod
    def _client_values(cls, row):
        return "id_client", int(row["idCliente"]), {
            "code": cls._text(row, "codigo").upper(), "name": cls._text(row, "nombre"),
            "legal_name": cls._text(row, "razonSocial"), "tax_id": cls._text(row, "ruc"),
            "status": cls._text(row, "estado") or "ACTIVO", "created_at_legacy": cls._text(row, "fechaCreacion"),
        }

    @classmethod
    def _unit_values(cls, row):
        return "id_unit", int(row["idUnidad"]), {
            "id_client": int(row["idCliente"]), "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"), "department": cls._text(row, "departamento"),
            "province": cls._text(row, "provincia"), "district": cls._text(row, "distrito"),
            "status": cls._text(row, "estado") or "ACTIVO",
        }

    @classmethod
    def _contract_values(cls, row):
        return "id_contract", int(row["idContrato"]), {
            "id_client": int(row["idCliente"]), "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"), "contract_type": cls._text(row, "tipoContrato"),
            "start_date": cls._text(row, "fechaInicio"), "end_date": cls._text(row, "fechaFin"),
            "status": cls._text(row, "estado") or "ACTIVO",
        }

    @classmethod
    def _specialty_values(cls, row):
        return "id_specialty", int(row["idEspecialidad"]), {
            "code": cls._text(row, "codigo").upper(), "name": cls._text(row, "nombre"),
            "description": cls._text(row, "descripcion"), "status": cls._text(row, "estado") or "ACTIVO",
            "created_at_legacy": cls._text(row, "fechaCreacion"),
        }

    @classmethod
    def _position_values(cls, row):
        return "id_position", int(row["idCargo"]), {
            "id_specialty": int(row["idEspecialidad"]), "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"), "category": cls._text(row, "categoria"),
            "description": cls._text(row, "descripcion"), "status": cls._text(row, "estado") or "ACTIVO",
            "created_at_legacy": cls._text(row, "fechaCreacion"),
        }

    @classmethod
    def _project_values(cls, row):
        return "id_project", int(row["idProyecto"]), {
            "id_contract": int(row["idContrato"]), "id_unit": int(row["idUnidad"]),
            "code": cls._text(row, "codigoProyecto").upper(), "name": cls._text(row, "nombre"),
            "start_date": cls._text(row, "fechaInicio"), "end_date": cls._text(row, "fechaFin"),
            "status": cls._text(row, "estado") or "PLANIFICADO",
        }

    @classmethod
    def _collaborator_values(cls, row):
        return "id_collaborator", int(row["idColaborador"]), {
            "dni": cls._text(row, "dni"), "first_names": cls._text(row, "nombres"),
            "paternal_last_name": cls._text(row, "apellidoPaterno"),
            "maternal_last_name": cls._text(row, "apellidoMaterno"),
            "birth_date": cls._text(row, "fechaNacimiento"), "email": cls._text(row, "correo"),
            "phone": cls._text(row, "telefono"), "mainin_join_date": cls._text(row, "fechaIngresoMainin"),
            "status": cls._text(row, "estado") or "ACTIVO",
            "created_at_legacy": cls._text(row, "fechaCreacion"),
            "updated_at_legacy": cls._text(row, "fechaActualizacion"),
        }

    @classmethod
    def _participation_values(cls, row):
        return "id_participation", int(row["idParticipacion"]), {
            "id_collaborator": int(row["idColaborador"]), "id_project": int(row["idProyecto"]),
            "id_position": int(row["idCargo"]), "start_date": cls._text(row, "fechaInicio"),
            "end_date": cls._text(row, "fechaFin"), "days_worked": cls._int_or_none(row.get("diasTrabajados")),
            "shift": cls._text(row, "turno"), "supervisor": cls._text(row, "supervisor"),
            "observations": cls._text(row, "observaciones"), "performance": cls._text(row, "desempeno"),
            "status": cls._text(row, "estado") or "ACTIVO", "created_at_legacy": cls._text(row, "fechaCreacion"),
            "planner": cls._text(row, "planificador"), "resident": cls._text(row, "residente"),
            "exit_reason": cls._text(row, "motivoSalida"),
            "technical_rating": cls._int_or_none(row.get("calificacionTecnica")),
            "safety_rating": cls._int_or_none(row.get("calificacionSeguridad")),
            "discipline_rating": cls._int_or_none(row.get("calificacionDisciplina")),
            "recommended": cls._text(row, "recomendado"),
            "imported_activity": cls._text(row, "actividadImportada"),
        }

    @classmethod
    def _certification_type_values(cls, row):
        return "id_certification_type", int(row["idTipoCertificacion"]), {
            "code": cls._text(row, "codigo").upper(), "name": cls._text(row, "nombre"),
            "category": cls._text(row, "categoria"),
            "requires_expiration": bool(row.get("requiereVigencia") if row.get("requiereVigencia") is not None else 1),
            "description": cls._text(row, "descripcion"), "status": cls._text(row, "estado") or "ACTIVO",
            "created_at_legacy": cls._text(row, "fechaCreacion"),
        }

    @classmethod
    def _certification_values(cls, row):
        return "id_collaborator_certification", int(row["idCertificacionColaborador"]), {
            "id_collaborator": int(row["idColaborador"]),
            "id_certification_type": int(row["idTipoCertificacion"]),
            "level": cls._text(row, "nivel"), "certificate_code": cls._text(row, "codigoCertificado"),
            "issuer": cls._text(row, "entidadEmisora"), "issue_date": cls._text(row, "fechaEmision"),
            "expiration_date": cls._text(row, "fechaVencimiento"),
            "observations": cls._text(row, "observaciones"),
            "record_status": cls._text(row, "estadoRegistro") or "ACTIVO",
            "created_at_legacy": cls._text(row, "fechaCreacion"),
            "updated_at_legacy": cls._text(row, "fechaActualizacion"),
        }

    @classmethod
    def _equipment_values(cls, row):
        return "id_equipment", int(row["idEquipo"]), {
            "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"),
            "equipment_type": cls._text(row, "tipoEquipo"),
            "manufacturer": cls._text(row, "fabricante"),
            "model": cls._text(row, "modelo"),
            "description": cls._text(row, "descripcion"),
            "status": cls._text(row, "estado") or "ACTIVO",
            "created_at_legacy": cls._text(row, "fechaCreacion"),
        }

    @classmethod
    def _activity_values(cls, row):
        return "id_activity", int(row["idActividad"]), {
            "code": cls._text(row, "codigo").upper(),
            "name": cls._text(row, "nombre"),
            "activity_type": cls._text(row, "tipoActividad"),
            "criticality": cls._text(row, "criticidad").upper() or "NO APLICA",
            "description": cls._text(row, "descripcion"),
            "status": cls._text(row, "estado") or "ACTIVO",
            "created_at_legacy": cls._text(row, "fechaCreacion"),
        }

    @staticmethod
    def _sync_postgresql_sequences(db: Session) -> None:
        if db.bind is None or db.bind.dialect.name != "postgresql":
            return
        pairs = [
            ("central_role", "id_role"), ("central_permission", "id_permission"),
            ("central_user", "id_user"), ("central_client", "id_client"),
            ("central_mining_unit", "id_unit"), ("central_contract", "id_contract"),
            ("central_specialty", "id_specialty"), ("central_position", "id_position"),
            ("central_project", "id_project"), ("central_collaborator", "id_collaborator"),
            ("central_participation", "id_participation"),
            ("central_certification_type", "id_certification_type"),
            ("central_collaborator_certification", "id_collaborator_certification"),
            ("central_equipment", "id_equipment"),
            ("central_technical_activity", "id_activity"),
        ]
        for table, column in pairs:
            db.execute(text(
                "SELECT setval(pg_get_serial_sequence(:table, :column), "
                f"COALESCE((SELECT MAX({column}) FROM {table}), 1), true)"
            ), {"table": table, "column": column})
