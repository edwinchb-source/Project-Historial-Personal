import sqlite3
import tempfile
import unittest
from pathlib import Path

from config.version import VERSION
from services.auditoria_operativa import AuditoriaOperativa
from services.diagnostico_sistema import DiagnosticoSistema
from services.registro_errores import RegistroErrores
from utils.backup import verificar_integridad


AUDITORIA_SQL = """
CREATE TABLE Auditoria (
    idAuditoria INTEGER PRIMARY KEY AUTOINCREMENT,
    idUsuario INTEGER,
    usuario TEXT NOT NULL,
    fechaHora TEXT NOT NULL,
    modulo TEXT NOT NULL,
    accion TEXT NOT NULL,
    entidad TEXT,
    registroId TEXT,
    detalle TEXT,
    equipo TEXT
);
"""


class Estabilidad26Tests(unittest.TestCase):
    def test_triggers_auditan_crear_actualizar_eliminar(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "test.db"
            con = sqlite3.connect(db)
            con.executescript(
                AUDITORIA_SQL
                + """
                CREATE TABLE Cliente(
                    idCliente INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT,
                    nombre TEXT,
                    ruc TEXT
                );
                """
            )
            con.close()

            servicio = AuditoriaOperativa(db)
            servicio.asegurar_estructura()
            servicio.establecer_contexto("tester", 7, "equipo-prueba")

            con = sqlite3.connect(db)
            con.execute("INSERT INTO Cliente(codigo,nombre,ruc) VALUES ('C1','Cliente 1','1')")
            con.execute("UPDATE Cliente SET nombre='Cliente actualizado' WHERE idCliente=1")
            con.execute("DELETE FROM Cliente WHERE idCliente=1")
            con.commit()
            filas = con.execute(
                "SELECT usuario, modulo, accion FROM Auditoria ORDER BY idAuditoria"
            ).fetchall()
            con.close()

            self.assertEqual([f[2] for f in filas], ["CREAR", "ACTUALIZAR", "ELIMINAR"])
            self.assertTrue(all(f[0] == "tester" for f in filas))
            self.assertTrue(all(f[1] == "CLIENTES" for f in filas))

    def test_registro_error_persistente(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "errores.db"
            con = sqlite3.connect(db)
            con.executescript(
                AUDITORIA_SQL
                + "CREATE TABLE Usuario(idUsuario INTEGER PRIMARY KEY, usuario TEXT);"
            )
            con.close()

            auditoria = AuditoriaOperativa(db)
            auditoria.asegurar_estructura()
            auditoria.establecer_contexto("usuario.prueba", None, "equipo")
            registro = RegistroErrores(db)
            id_error = registro.registrar("ValueError", "dato inválido", "trace", "PRUEBA")

            self.assertGreater(id_error, 0)
            self.assertEqual(registro.contar_pendientes(), 1)
            registro.marcar_revisado(id_error, "validado")
            self.assertEqual(registro.contar_pendientes(), 0)

    def test_diagnostico_incluye_integridad(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "diag.db"
            con = sqlite3.connect(db)
            con.executescript(AUDITORIA_SQL + "CREATE TABLE Prueba(id INTEGER PRIMARY KEY);")
            con.close()

            resultado = DiagnosticoSistema(db).analizar()
            componentes = {i["componente"]: i for i in resultado["items"]}
            self.assertEqual(componentes["Integridad SQLite"]["estado"], "OK")
            self.assertIn(resultado["estado_general"], {"OK", "ADVERTENCIA", "CRITICO"})

    def test_verificacion_integridad_backup(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "backup.db"
            con = sqlite3.connect(db)
            con.execute("CREATE TABLE Datos(id INTEGER PRIMARY KEY, valor TEXT)")
            con.execute("INSERT INTO Datos(valor) VALUES ('ok')")
            con.commit()
            con.close()
            correcto, detalle = verificar_integridad(db)
            self.assertTrue(correcto)
            self.assertEqual(detalle.lower(), "ok")

    def test_version_actual(self):
        self.assertEqual(VERSION, "3.7.0")


if __name__ == "__main__":
    unittest.main()
