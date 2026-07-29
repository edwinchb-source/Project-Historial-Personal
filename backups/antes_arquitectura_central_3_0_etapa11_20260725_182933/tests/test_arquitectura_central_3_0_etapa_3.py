from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient
    from sqlalchemy import select
    DEPENDENCIAS = True
except ImportError:
    DEPENDENCIAS = False

from services.password_service import PasswordService


@unittest.skipUnless(DEPENDENCIAS, "Dependencias de servidor no instaladas")
class ArquitecturaCentralEtapa3Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.legacy = self.root / "legacy.db"
        self.central = self.root / "central.db"
        self._crear_legacy()
        self.env = patch.dict(
            os.environ,
            {
                "MAININ_SERVER_DATA_DIR": str(self.root / "server"),
                "MAININ_LEGACY_SQLITE_PATH": str(self.legacy),
                "MAININ_DATABASE_URL": f"sqlite:///{self.central.as_posix()}",
                "MAININ_JWT_SECRET": "z" * 64,
                "MAININ_REQUIRE_APPROVED_DEVICES": "false",
            },
            clear=False,
        )
        self.env.start()

        from server.settings import ServerSettings
        from server.database import CentralDatabase
        from server.migration import LegacySQLiteMigrator

        self.settings = ServerSettings.load(data_dir=self.root / "server")
        self.database = CentralDatabase(self.settings)
        self.database.initialize()
        self.migrator = LegacySQLiteMigrator(self.database, self.legacy)

    def tearDown(self):
        try:
            self.database.engine.dispose()
        except Exception:
            pass
        self.env.stop()
        self.tmp.cleanup()

    def _crear_legacy(self):
        password_hash = PasswordService.generar_hash("ClaveSegura123")
        with sqlite3.connect(self.legacy) as con:
            con.executescript(
                """
                PRAGMA foreign_keys=OFF;
                CREATE TABLE Rol(idRol INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT, descripcion TEXT, estado TEXT);
                CREATE TABLE Permiso(idPermiso INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT, modulo TEXT, estado TEXT);
                CREATE TABLE Usuario(
                    idUsuario INTEGER PRIMARY KEY, usuario TEXT UNIQUE, passwordHash TEXT,
                    nombres TEXT, apellidos TEXT, correo TEXT, estado TEXT,
                    debeCambiarClave INTEGER, intentosFallidos INTEGER,
                    bloqueadoHasta TEXT, fechaCreacion TEXT, ultimoAcceso TEXT
                );
                CREATE TABLE UsuarioRol(idUsuario INTEGER, idRol INTEGER);
                CREATE TABLE RolPermiso(idRol INTEGER, idPermiso INTEGER);
                CREATE TABLE Cliente(
                    idCliente INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT,
                    razonSocial TEXT, ruc TEXT, estado TEXT, fechaCreacion TEXT
                );
                CREATE TABLE UnidadMinera(
                    idUnidad INTEGER PRIMARY KEY, idCliente INTEGER, codigo TEXT, nombre TEXT,
                    departamento TEXT, provincia TEXT, distrito TEXT, estado TEXT
                );
                CREATE TABLE Contrato(
                    idContrato INTEGER PRIMARY KEY, idCliente INTEGER, codigo TEXT, nombre TEXT,
                    tipoContrato TEXT, fechaInicio TEXT, fechaFin TEXT, estado TEXT
                );
                CREATE TABLE Especialidad(
                    idEspecialidad INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT,
                    descripcion TEXT, estado TEXT, fechaCreacion TEXT
                );
                CREATE TABLE Cargo(
                    idCargo INTEGER PRIMARY KEY, idEspecialidad INTEGER, codigo TEXT, nombre TEXT,
                    categoria TEXT, descripcion TEXT, estado TEXT, fechaCreacion TEXT
                );
                CREATE TABLE Proyecto(
                    idProyecto INTEGER PRIMARY KEY, idContrato INTEGER, idUnidad INTEGER,
                    codigoProyecto TEXT, nombre TEXT, fechaInicio TEXT, fechaFin TEXT, estado TEXT
                );
                CREATE TABLE Colaborador(
                    idColaborador INTEGER PRIMARY KEY, dni TEXT, nombres TEXT,
                    apellidoPaterno TEXT, apellidoMaterno TEXT, fechaNacimiento TEXT,
                    correo TEXT, telefono TEXT, fechaIngresoMainin TEXT, estado TEXT,
                    fechaCreacion TEXT, fechaActualizacion TEXT
                );
                CREATE TABLE ParticipacionProyecto(
                    idParticipacion INTEGER PRIMARY KEY, idColaborador INTEGER, idProyecto INTEGER,
                    idCargo INTEGER, fechaInicio TEXT, fechaFin TEXT, diasTrabajados INTEGER,
                    turno TEXT, supervisor TEXT, observaciones TEXT, desempeno TEXT, estado TEXT,
                    fechaCreacion TEXT, planificador TEXT, residente TEXT, motivoSalida TEXT,
                    calificacionTecnica INTEGER, calificacionSeguridad INTEGER,
                    calificacionDisciplina INTEGER, recomendado TEXT, actividadImportada TEXT
                );
                CREATE TABLE TipoCertificacion(
                    idTipoCertificacion INTEGER PRIMARY KEY, codigo TEXT, nombre TEXT,
                    categoria TEXT, requiereVigencia INTEGER, descripcion TEXT, estado TEXT,
                    fechaCreacion TEXT
                );
                CREATE TABLE CertificacionColaborador(
                    idCertificacionColaborador INTEGER PRIMARY KEY, idColaborador INTEGER,
                    idTipoCertificacion INTEGER, nivel TEXT, codigoCertificado TEXT,
                    entidadEmisora TEXT, fechaEmision TEXT, fechaVencimiento TEXT,
                    observaciones TEXT, estadoRegistro TEXT, fechaCreacion TEXT,
                    fechaActualizacion TEXT
                );
                """
            )
            con.execute("INSERT INTO Rol VALUES (1, 'ADMINISTRADOR', 'Administrador', '', 'ACTIVO')")
            permissions = [
                (1, "SISTEMA.ADMIN", "Administración", "sistema", "ACTIVO"),
                (2, "CLIENTES.VER", "Clientes", "clientes", "ACTIVO"),
                (3, "UNIDADES.VER", "Unidades", "unidades", "ACTIVO"),
                (4, "CONTRATOS.VER", "Contratos", "contratos", "ACTIVO"),
                (5, "ESPECIALIDADES.VER", "Especialidades", "especialidades", "ACTIVO"),
                (6, "CARGOS.VER", "Cargos", "cargos", "ACTIVO"),
                (7, "PROYECTOS.VER", "Proyectos", "proyectos", "ACTIVO"),
                (8, "COLABORADORES.VER", "Colaboradores", "colaboradores", "ACTIVO"),
                (9, "EXPERIENCIAS.VER", "Experiencias", "participaciones", "ACTIVO"),
                (10, "CERTIFICACIONES.VER", "Certificaciones", "certificaciones", "ACTIVO"),
            ]
            con.executemany("INSERT INTO Permiso VALUES (?, ?, ?, ?, ?)", permissions)
            con.execute(
                "INSERT INTO Usuario VALUES (1, 'admin', ?, 'Edwin', 'Prueba', '', 'ACTIVO', 0, 0, '', '2026-07-24', '')",
                (password_hash,),
            )
            con.execute("INSERT INTO UsuarioRol VALUES (1, 1)")
            con.executemany("INSERT INTO RolPermiso VALUES (1, ?)", [(x,) for x in range(1, 11)])
            con.execute("INSERT INTO Cliente VALUES (1, 'MCP', 'Chinalco', 'Minera Chinalco Perú', '20100123456', 'ACTIVO', '2026-01-01')")
            con.execute("INSERT INTO UnidadMinera VALUES (1, 1, 'TOR', 'Toromocho', 'Junín', 'Yauli', 'Morococha', 'ACTIVO')")
            con.execute("INSERT INTO Contrato VALUES (1, 1, 'CTR-001', 'Mantenimiento', 'Servicio', '2026-01-01', '2026-12-31', 'ACTIVO')")
            con.execute("INSERT INTO Especialidad VALUES (1, 'MEC', 'Mecánica', '', 'ACTIVO', '2026-01-01')")
            con.execute("INSERT INTO Cargo VALUES (1, 1, 'MEC-T1', 'Técnico Mecánico', 'T1', '', 'ACTIVO', '2026-01-01')")
            con.execute("INSERT INTO Proyecto VALUES (1, 1, 1, 'PRY-001', 'Parada de planta', '2026-01-10', '2026-01-20', 'FINALIZADO')")
            con.execute("INSERT INTO Colaborador VALUES (1, '12345678', 'Juan Carlos', 'Pérez', 'Rojas', '1990-01-01', 'juan@example.com', '999999999', '2025-01-01', 'ACTIVO', '2025-01-01', '')")
            con.execute("INSERT INTO ParticipacionProyecto VALUES (1, 1, 1, 1, '2026-01-10', '2026-01-20', 11, 'DÍA', 'Supervisor Uno', '', 'BUENO', 'ACTIVO', '2026-01-21', 'Planificador', 'Residente', '', 85, 90, 88, 'SI', 'Mantenimiento de bomba')")
            con.execute("INSERT INTO TipoCertificacion VALUES (1, 'SOLD-4G', 'Homologación 4G', 'SOLDADURA', 1, '', 'ACTIVO', '2026-01-01')")
            con.execute("INSERT INTO CertificacionColaborador VALUES (1, 1, 1, '4G', 'CERT-001', 'Entidad', '2026-01-01', '2027-01-01', '', 'ACTIVO', '2026-01-01', '2026-01-01')")
            # Relación inválida deliberada: debe omitirse sin abortar la migración.
            con.execute("INSERT INTO Proyecto VALUES (2, 999, 1, 'PRY-HUERF', 'Proyecto huérfano', '', '', 'PLANIFICADO')")

    def _client(self):
        from server.app import create_app
        return TestClient(create_app(self.settings))

    def _login(self, client):
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "ClaveSegura123",
                "device": {
                    "code": "MAININ-ETAPA3-DEVICE-001",
                    "name": "Equipo prueba",
                    "operating_system": "Windows",
                    "app_version": "Desktop 3.0",
                },
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["access_token"]

    def test_migracion_nucleo_operativo_idempotente_y_huerfanos(self):
        first = self.migrator.migrate()
        second = self.migrator.migrate()
        self.assertEqual(first.tables["Proyecto"]["read"], 2)
        self.assertEqual(first.tables["Proyecto"]["written"], 1)
        self.assertEqual(first.tables["Proyecto"]["skipped"], 1)
        self.assertTrue(any("Proyecto ID 2 omitido" in item for item in first.warnings))
        self.assertEqual(second.tables["ParticipacionProyecto"]["written"], 1)

        from server.models import (
            CentralCollaborator,
            CentralCollaboratorCertification,
            CentralParticipation,
            CentralProject,
        )
        with self.database.session() as db:
            self.assertEqual(len(db.scalars(select(CentralProject)).all()), 1)
            self.assertEqual(len(db.scalars(select(CentralCollaborator)).all()), 1)
            self.assertEqual(len(db.scalars(select(CentralParticipation)).all()), 1)
            self.assertEqual(len(db.scalars(select(CentralCollaboratorCertification)).all()), 1)

    def test_endpoints_operativos_y_validaciones(self):
        self.migrator.migrate()
        client = self._client()
        token = self._login(client)
        headers = {"Authorization": f"Bearer {token}"}

        projects = client.get("/api/v1/projects", headers=headers)
        collaborators = client.get("/api/v1/collaborators", headers=headers)
        participations = client.get("/api/v1/participations", headers=headers)
        certifications = client.get("/api/v1/certifications", headers=headers)
        for response in (projects, collaborators, participations, certifications):
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(len(response.json()), 1)
        self.assertEqual(collaborators.json()[0]["dni"], "12345678")
        self.assertEqual(participations.json()[0]["project"], "Parada de planta")
        self.assertEqual(certifications.json()[0]["type_code"], "SOLD-4G")

        created = client.post(
            "/api/v1/collaborators",
            headers=headers,
            json={
                "dni": "87654321",
                "first_names": "Ana",
                "paternal_last_name": "Soto",
                "maternal_last_name": "Luna",
                "birth_date": "1992-05-05",
                "email": "ana@example.com",
                "phone": "988888888",
                "mainin_join_date": "2026-01-01",
                "status": "ACTIVO",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)

        duplicate = client.post(
            "/api/v1/collaborators",
            headers=headers,
            json={
                "dni": "87654321",
                "first_names": "Otra",
                "paternal_last_name": "Persona",
                "status": "ACTIVO",
            },
        )
        self.assertEqual(duplicate.status_code, 409, duplicate.text)

        overlap = client.post(
            "/api/v1/participations",
            headers=headers,
            json={
                "id_collaborator": 1,
                "id_project": 1,
                "id_position": 1,
                "start_date": "2026-01-15",
                "end_date": "2026-01-18",
                "days_worked": 4,
                "performance": "BUENO",
                "imported_activity": "Otra actividad",
                "status": "ACTIVO",
            },
        )
        self.assertEqual(overlap.status_code, 409, overlap.text)

        allowed = client.post(
            "/api/v1/participations",
            headers=headers,
            json={
                "id_collaborator": 1,
                "id_project": 1,
                "id_position": 1,
                "start_date": "2026-01-15",
                "end_date": "2026-01-18",
                "days_worked": 4,
                "performance": "BUENO",
                "imported_activity": "Otra actividad",
                "status": "ACTIVO",
                "allow_overlap": True,
            },
        )
        self.assertEqual(allowed.status_code, 201, allowed.text)

        health = client.get("/api/v1/health").json()
        self.assertEqual(health["central_architecture"], "3.0-alpha10")
        self.assertEqual(health["central_projects"], 1)
        self.assertEqual(health["central_collaborators"], 2)
        self.assertEqual(health["central_participations"], 2)
        self.assertEqual(health["central_certifications"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
