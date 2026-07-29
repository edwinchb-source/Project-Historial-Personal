import sqlite3
from pathlib import Path


class Conexion:
    """
    Gestiona la conexión con la base de datos SQLite del proyecto.
    """

    def __init__(self):

        proyecto = Path(__file__).resolve().parent.parent

        self.bd = proyecto / "database" / "dbhistorial.db"

    def conectar(self):

        return sqlite3.connect(self.bd)