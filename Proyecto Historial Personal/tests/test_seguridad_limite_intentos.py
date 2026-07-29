"""El límite de intentos de acceso no debe poder esquivarse con cabeceras.

El acceso remoto publica el login a través de un túnel, y el límite de intentos
es la única barrera contra la fuerza bruta sobre esa superficie. La dirección
de origen se derivaba del primer elemento de x-forwarded-for, que lo controla
quien envía la petición: anteponiendo un valor distinto en cada intento, cada
solicitud contaba como un origen nuevo y el límite no llegaba a aplicarse nunca.

El túnel añade la dirección real al final de la cabecera, así que ese es el
único elemento en el que se puede confiar.
"""

from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from services.password_service import PasswordService

try:
    from fastapi.testclient import TestClient

    SERVER_DEPS = True
except ImportError:
    SERVER_DEPS = False

INTENTOS_PERMITIDOS = 5
IP_REAL = "198.51.100.77"

CABECERAS_TUNEL = {
    "x-forwarded-proto": "https",
    "x-forwarded-host": "prueba.ngrok-free.app",
    "host": "prueba.ngrok-free.app",
}


@unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
class LimiteDeIntentosTests(unittest.TestCase):
    PROVEEDOR = "ngrok"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        legacy = self.root / "legacy.db"
        self._crear_usuario(legacy)

        self.env = patch.dict(
            os.environ,
            {
                "MAININ_SERVER_DATA_DIR": str(self.root / "server"),
                "MAININ_LEGACY_SQLITE_PATH": str(legacy),
                "MAININ_DATABASE_URL": (
                    f"sqlite:///{(self.root / 'central.db').as_posix()}"
                ),
                "MAININ_JWT_SECRET": "p" * 64,
                "MAININ_REQUIRE_APPROVED_DEVICES": "false",
                "MAININ_REMOTE_ACCESS": "true",
                "MAININ_REMOTE_PROVIDER": self.PROVEEDOR,
                "MAININ_LOGIN_RATE_LIMIT_ATTEMPTS": str(INTENTOS_PERMITIDOS),
            },
            clear=False,
        )
        self.env.start()

        from server.app import create_app
        from server.settings import ServerSettings

        self.client = TestClient(
            create_app(ServerSettings.load(data_dir=self.root / "server"))
        )

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    @staticmethod
    def _crear_usuario(legacy: Path) -> None:
        with sqlite3.connect(legacy) as con:
            con.executescript(
                """
                CREATE TABLE Usuario(
                    idUsuario INTEGER PRIMARY KEY, usuario TEXT UNIQUE,
                    passwordHash TEXT, nombres TEXT, apellidos TEXT,
                    correo TEXT, estado TEXT);
                CREATE TABLE Rol(idRol INTEGER PRIMARY KEY, codigo TEXT);
                CREATE TABLE UsuarioRol(idUsuario INTEGER, idRol INTEGER);
                CREATE TABLE Permiso(
                    idPermiso INTEGER PRIMARY KEY, codigo TEXT, estado TEXT);
                CREATE TABLE RolPermiso(idRol INTEGER, idPermiso INTEGER);
                """
            )
            con.execute(
                "INSERT INTO Usuario VALUES (1,'admin',?,'E','P','','ACTIVO')",
                (PasswordService.generar_hash("ClaveSegura123"),),
            )

    def _intentar(self, x_forwarded_for: str) -> int:
        respuesta = self.client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "CLAVE-INCORRECTA",
                "device": {
                    "code": "MAININ-PRUEBA",
                    "name": "PC",
                    "operating_system": "test",
                    "app_version": "Desktop 4.1.6",
                },
            },
            headers={**CABECERAS_TUNEL, "x-forwarded-for": x_forwarded_for},
        )
        return respuesta.status_code

    def test_bloquea_al_superar_los_intentos(self):
        codigos = [
            self._intentar(IP_REAL) for _ in range(INTENTOS_PERMITIDOS + 3)
        ]
        self.assertIn(429, codigos, "El límite de intentos no llegó a aplicarse.")

    def test_no_se_esquiva_falsificando_la_cabecera(self):
        # El atacante antepone una dirección distinta en cada intento; el túnel
        # sigue añadiendo la real al final, que es la que debe contar.
        codigos = [
            self._intentar(f"10.0.0.{numero}, {IP_REAL}")
            for numero in range(INTENTOS_PERMITIDOS + 3)
        ]
        self.assertIn(
            429,
            codigos,
            "Anteponer una dirección falsa en x-forwarded-for permitió superar "
            "el límite de intentos.",
        )


@unittest.skipUnless(SERVER_DEPS, "Dependencias de servidor no instaladas")
class LimiteDeIntentosCloudflareTests(LimiteDeIntentosTests):
    """Mismas garantías cuando el túnel es Cloudflare.

    Cloudflare sobrescribe cf-connecting-ip con la dirección real, de modo que
    x-forwarded-for deja de ser relevante aunque el cliente lo manipule.
    """

    PROVEEDOR = "cloudflare"

    def _intentar(self, x_forwarded_for: str) -> int:
        respuesta = self.client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "CLAVE-INCORRECTA",
                "device": {
                    "code": "MAININ-PRUEBA",
                    "name": "PC",
                    "operating_system": "test",
                    "app_version": "Desktop 4.1.6",
                },
            },
            headers={
                "x-forwarded-proto": "https",
                "host": "prueba.example.com",
                "cf-connecting-ip": IP_REAL,
                "x-forwarded-for": x_forwarded_for,
            },
        )
        return respuesta.status_code


if __name__ == "__main__":
    unittest.main()
