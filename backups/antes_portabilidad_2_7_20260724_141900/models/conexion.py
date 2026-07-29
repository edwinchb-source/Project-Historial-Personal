import sqlite3
from pathlib import Path


class Conexion:
    """Gestiona conexiones SQLite consistentes para toda la aplicación."""

    def __init__(self):
        proyecto = Path(__file__).resolve().parent.parent
        self.bd = proyecto / "database" / "dbhistorial.db"

    def conectar(self):
        conexion = sqlite3.connect(self.bd, timeout=10)
        conexion.execute("PRAGMA foreign_keys = ON")
        conexion.execute("PRAGMA busy_timeout = 5000")
        return conexion
