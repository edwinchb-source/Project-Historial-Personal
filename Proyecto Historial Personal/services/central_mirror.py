from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any, Dict, Iterator

from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService
from services.runtime_paths import data_root


class CentralMirrorError(RuntimeError):
    pass


class CentralReadOnlyMirror:
    """Espejo SQLite temporal construido exclusivamente desde la API central.

    No abre ni copia `database/dbhistorial.db`. Su finalidad es permitir que los
    motores analíticos y generadores históricos existentes operen sobre una
    fotografía central verificable mientras se completa la sustitución total de
    SQL local por endpoints especializados.
    """

    TTL_SECONDS = 15
    _lock = threading.RLock()
    _last_refresh = 0.0
    _last_session_id = ""

    @classmethod
    def root(cls) -> Path:
        path = data_root() / "central_cache"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @classmethod
    def database_path(cls) -> Path:
        directory = cls.root() / "database"
        directory.mkdir(parents=True, exist_ok=True)
        return directory / "dbhistorial.db"

    @classmethod
    def snapshot_path(cls) -> Path:
        return cls.root() / "snapshot_meta.json"

    @classmethod
    def refresh(cls, force: bool = False) -> Path:
        config = ConnectionConfigService.load()
        if not config.is_central:
            raise CentralMirrorError("El espejo central solo se utiliza en modo PRUEBA CENTRAL o REMOTE.")
        if not CentralSession.active():
            raise CentralMirrorError("No existe una sesión activa con la API central.")

        with cls._lock:
            now = time.monotonic()
            session_id = str(id(CentralSession.client()))
            target = cls.database_path()
            if (
                not force
                and target.exists()
                and now - cls._last_refresh < cls.TTL_SECONDS
                and cls._last_session_id == session_id
            ):
                return target

            snapshot = CentralSession.client().derived_snapshot()
            cls._validate_snapshot(snapshot)
            temporary = target.with_suffix(".tmp.db")
            temporary.unlink(missing_ok=True)
            cls._write_database(temporary, snapshot)
            temporary.replace(target)
            cls.snapshot_path().write_text(
                json.dumps(
                    {
                        "generated_at": datetime.now().isoformat(timespec="seconds"),
                        "api_url": config.api_url,
                        "counts": {
                            key: len(value)
                            for key, value in snapshot.items()
                            if isinstance(value, list)
                        },
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            cls._last_refresh = now
            cls._last_session_id = session_id
            return target

    @classmethod
    @contextmanager
    def environment(cls, force: bool = False) -> Iterator[Path]:
        path = cls.refresh(force=force)
        previous = os.environ.get("MAININ_WORKFORCE_DATABASE_PATH")
        os.environ["MAININ_WORKFORCE_DATABASE_PATH"] = str(path)
        try:
            yield path
        finally:
            if previous is None:
                os.environ.pop("MAININ_WORKFORCE_DATABASE_PATH", None)
            else:
                os.environ["MAININ_WORKFORCE_DATABASE_PATH"] = previous

    @staticmethod
    def _validate_snapshot(snapshot: Dict[str, Any]) -> None:
        required = {
            "clients", "units", "contracts", "specialties", "positions",
            "equipment", "activities", "projects", "collaborators",
            "participations", "certification_types", "certifications",
        }
        missing = sorted(required - set(snapshot))
        if missing:
            raise CentralMirrorError(
                "La API central devolvió una fotografía incompleta: " + ", ".join(missing)
            )
        for key in required:
            if not isinstance(snapshot[key], list):
                raise CentralMirrorError(f"La colección central '{key}' no es válida.")

    @classmethod
    def _write_database(cls, path: Path, snapshot: Dict[str, Any]) -> None:
        with sqlite3.connect(path) as db:
            db.execute("PRAGMA foreign_keys = OFF")
            db.executescript(cls._schema())
            cls._insert_rows(db, snapshot)
            db.commit()
            result = db.execute("PRAGMA integrity_check").fetchone()[0]
            if str(result).lower() != "ok":
                raise CentralMirrorError("El espejo central no superó integrity_check.")

    @staticmethod
    def _schema() -> str:
        return """
        CREATE TABLE Colaborador(
            idColaborador INTEGER PRIMARY KEY, dni TEXT UNIQUE, nombres TEXT,
            apellidoPaterno TEXT, apellidoMaterno TEXT, fechaNacimiento TEXT,
            correo TEXT, telefono TEXT, fechaIngresoMainin TEXT, estado TEXT,
            fechaCreacion TEXT, fechaActualizacion TEXT
        );
        CREATE TABLE Especialidad(
            idEspecialidad INTEGER PRIMARY KEY, codigo TEXT UNIQUE, nombre TEXT,
            descripcion TEXT, estado TEXT, fechaCreacion TEXT
        );
        CREATE TABLE Cargo(
            idCargo INTEGER PRIMARY KEY, idEspecialidad INTEGER, codigo TEXT UNIQUE,
            nombre TEXT, categoria TEXT, descripcion TEXT, estado TEXT, fechaCreacion TEXT
        );
        CREATE TABLE Cliente(
            idCliente INTEGER PRIMARY KEY, codigo TEXT UNIQUE, nombre TEXT,
            razonSocial TEXT, ruc TEXT, estado TEXT, fechaCreacion TEXT
        );
        CREATE TABLE UnidadMinera(
            idUnidad INTEGER PRIMARY KEY, idCliente INTEGER, codigo TEXT UNIQUE,
            nombre TEXT, departamento TEXT, provincia TEXT, distrito TEXT, estado TEXT
        );
        CREATE TABLE Contrato(
            idContrato INTEGER PRIMARY KEY, idCliente INTEGER, codigo TEXT UNIQUE,
            nombre TEXT, tipoContrato TEXT, fechaInicio TEXT, fechaFin TEXT, estado TEXT
        );
        CREATE TABLE Proyecto(
            idProyecto INTEGER PRIMARY KEY, idContrato INTEGER, idUnidad INTEGER,
            codigoProyecto TEXT, nombre TEXT, fechaInicio TEXT, fechaFin TEXT, estado TEXT
        );
        CREATE TABLE ParticipacionProyecto(
            idParticipacion INTEGER PRIMARY KEY, idColaborador INTEGER,
            idProyecto INTEGER, idCargo INTEGER, fechaInicio TEXT, fechaFin TEXT,
            diasTrabajados INTEGER, turno TEXT, supervisor TEXT, observaciones TEXT,
            desempeno TEXT, estado TEXT, fechaCreacion TEXT, planificador TEXT,
            residente TEXT, motivoSalida TEXT, calificacionTecnica INTEGER,
            calificacionSeguridad INTEGER, calificacionDisciplina INTEGER,
            recomendado TEXT, actividadImportada TEXT
        );
        CREATE TABLE Equipo(
            idEquipo INTEGER PRIMARY KEY, codigo TEXT UNIQUE, nombre TEXT,
            tipoEquipo TEXT, fabricante TEXT, modelo TEXT, descripcion TEXT,
            estado TEXT, fechaCreacion TEXT
        );
        CREATE TABLE Actividad(
            idActividad INTEGER PRIMARY KEY, codigo TEXT UNIQUE, nombre TEXT,
            tipoActividad TEXT, criticidad TEXT, descripcion TEXT, estado TEXT,
            fechaCreacion TEXT
        );
        CREATE TABLE HistorialActividad(
            idHistorial INTEGER PRIMARY KEY, idParticipacion INTEGER,
            idActividad INTEGER, idEquipo INTEGER, fechaActividad TEXT,
            horasTrabajadas REAL, rol TEXT, resultado TEXT, observaciones TEXT
        );
        CREATE TABLE TipoCertificacion(
            idTipoCertificacion INTEGER PRIMARY KEY, codigo TEXT UNIQUE, nombre TEXT,
            categoria TEXT, requiereVigencia INTEGER, descripcion TEXT,
            estado TEXT, fechaCreacion TEXT
        );
        CREATE TABLE CertificacionColaborador(
            idCertificacionColaborador INTEGER PRIMARY KEY, idColaborador INTEGER,
            idTipoCertificacion INTEGER, nivel TEXT, codigoCertificado TEXT,
            entidadEmisora TEXT, fechaEmision TEXT, fechaVencimiento TEXT,
            observaciones TEXT, estadoRegistro TEXT, fechaCreacion TEXT,
            fechaActualizacion TEXT
        );
        CREATE INDEX idx_mirror_pp_colaborador ON ParticipacionProyecto(idColaborador);
        CREATE INDEX idx_mirror_pp_proyecto ON ParticipacionProyecto(idProyecto);
        CREATE INDEX idx_mirror_pp_cargo ON ParticipacionProyecto(idCargo);
        """

    @staticmethod
    def _insert_rows(db: sqlite3.Connection, snapshot: Dict[str, Any]) -> None:
        db.executemany(
            "INSERT INTO Cliente VALUES(?,?,?,?,?,?,?)",
            [(
                r.get("id_client"), r.get("code", ""), r.get("name", ""),
                r.get("legal_name", ""), r.get("tax_id", ""), r.get("status", "ACTIVO"),
                r.get("created_at_legacy", ""),
            ) for r in snapshot["clients"]],
        )
        db.executemany(
            "INSERT INTO UnidadMinera VALUES(?,?,?,?,?,?,?,?)",
            [(
                r.get("id_unit"), r.get("id_client"), r.get("code", ""), r.get("name", ""),
                r.get("department", ""), r.get("province", ""), r.get("district", ""),
                r.get("status", "ACTIVO"),
            ) for r in snapshot["units"]],
        )
        db.executemany(
            "INSERT INTO Contrato VALUES(?,?,?,?,?,?,?,?)",
            [(
                r.get("id_contract"), r.get("id_client"), r.get("code", ""), r.get("name", ""),
                r.get("contract_type", ""), r.get("start_date", ""), r.get("end_date", ""),
                r.get("status", "ACTIVO"),
            ) for r in snapshot["contracts"]],
        )
        db.executemany(
            "INSERT INTO Especialidad VALUES(?,?,?,?,?,?)",
            [(
                r.get("id_specialty"), r.get("code", ""), r.get("name", ""),
                r.get("description", ""), r.get("status", "ACTIVO"),
                r.get("created_at_legacy", ""),
            ) for r in snapshot["specialties"]],
        )
        db.executemany(
            "INSERT INTO Cargo VALUES(?,?,?,?,?,?,?,?)",
            [(
                r.get("id_position"), r.get("id_specialty"), r.get("code", ""), r.get("name", ""),
                r.get("category", ""), r.get("description", ""), r.get("status", "ACTIVO"),
                r.get("created_at_legacy", ""),
            ) for r in snapshot["positions"]],
        )
        db.executemany(
            "INSERT INTO Proyecto VALUES(?,?,?,?,?,?,?,?)",
            [(
                r.get("id_project"), r.get("id_contract"), r.get("id_unit"), r.get("code", ""),
                r.get("name", ""), r.get("start_date", ""), r.get("end_date", ""),
                r.get("status", "PLANIFICADO"),
            ) for r in snapshot["projects"]],
        )
        db.executemany(
            "INSERT INTO Colaborador VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            [(
                r.get("id_collaborator"), r.get("dni", ""), r.get("first_names", ""),
                r.get("paternal_last_name", ""), r.get("maternal_last_name", ""),
                r.get("birth_date", ""), r.get("email", ""), r.get("phone", ""),
                r.get("mainin_join_date", ""), r.get("status", "ACTIVO"),
                r.get("created_at_legacy", ""), r.get("updated_at_legacy", ""),
            ) for r in snapshot["collaborators"]],
        )
        db.executemany(
            "INSERT INTO ParticipacionProyecto VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [(
                r.get("id_participation"), r.get("id_collaborator"), r.get("id_project"),
                r.get("id_position"), r.get("start_date", ""), r.get("end_date", ""),
                r.get("days_worked"), r.get("shift", ""), r.get("supervisor", ""),
                r.get("observations", ""), r.get("performance", ""), r.get("status", "ACTIVO"),
                r.get("created_at_legacy", ""), r.get("planner", ""), r.get("resident", ""),
                r.get("exit_reason", ""), r.get("technical_rating"), r.get("safety_rating"),
                r.get("discipline_rating"), r.get("recommended", ""), r.get("imported_activity", ""),
            ) for r in snapshot["participations"]],
        )
        db.executemany(
            "INSERT INTO Equipo VALUES(?,?,?,?,?,?,?,?,?)",
            [(
                r.get("id_equipment"), r.get("code", ""), r.get("name", ""),
                r.get("equipment_type", ""), r.get("manufacturer", ""), r.get("model", ""),
                r.get("description", ""), r.get("status", "ACTIVO"), r.get("created_at_legacy", ""),
            ) for r in snapshot["equipment"]],
        )
        db.executemany(
            "INSERT INTO Actividad VALUES(?,?,?,?,?,?,?,?)",
            [(
                r.get("id_activity"), r.get("code", ""), r.get("name", ""),
                r.get("activity_type", ""), r.get("criticality", ""), r.get("description", ""),
                r.get("status", "ACTIVO"), r.get("created_at_legacy", ""),
            ) for r in snapshot["activities"]],
        )
        db.executemany(
            "INSERT INTO TipoCertificacion VALUES(?,?,?,?,?,?,?,?)",
            [(
                r.get("id_certification_type"), r.get("code", ""), r.get("name", ""),
                r.get("category", ""), 1 if r.get("requires_expiration", True) else 0,
                r.get("description", ""), r.get("status", "ACTIVO"), r.get("created_at_legacy", ""),
            ) for r in snapshot["certification_types"]],
        )
        db.executemany(
            "INSERT INTO CertificacionColaborador VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            [(
                r.get("id_collaborator_certification"), r.get("id_collaborator"),
                r.get("id_certification_type"), r.get("level", ""),
                r.get("certificate_code", ""), r.get("issuer", ""),
                r.get("issue_date", ""), r.get("expiration_date", ""),
                r.get("observations", ""), r.get("record_status", "ACTIVO"),
                r.get("created_at_legacy", ""), r.get("updated_at_legacy", ""),
            ) for r in snapshot["certifications"]],
        )
