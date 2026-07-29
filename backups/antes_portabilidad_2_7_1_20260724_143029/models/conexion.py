import sqlite3

from services.runtime_paths import database_path, preparar_entorno


class Conexion:
    """Gestiona conexiones SQLite consistentes para toda la aplicación."""

    def __init__(self):
        preparar_entorno()
        self.bd = database_path()

    def conectar(self):
        conexion = sqlite3.connect(self.bd, timeout=10)
        conexion.execute("PRAGMA foreign_keys = ON")
        conexion.execute("PRAGMA busy_timeout = 5000")
        return conexion
