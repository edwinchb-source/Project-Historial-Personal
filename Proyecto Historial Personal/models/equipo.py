from datetime import datetime

from models.conexion import Conexion


class Equipo:
    """CRUD del catálogo técnico de equipos."""

    ESTADOS = {"ACTIVO", "INACTIVO"}

    def __init__(self):
        self.bd = Conexion()
        self.asegurar_estructura()

    def asegurar_estructura(self):
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS Equipo(
                    idEquipo INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT UNIQUE,
                    nombre TEXT NOT NULL UNIQUE,
                    tipoEquipo TEXT,
                    fabricante TEXT,
                    modelo TEXT,
                    descripcion TEXT,
                    estado TEXT NOT NULL DEFAULT 'ACTIVO',
                    fechaCreacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_equipo_estado ON Equipo(estado)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_equipo_tipo ON Equipo(tipoEquipo)"
            )
            conexion.commit()
        finally:
            conexion.close()

    @classmethod
    def _normalizar(cls, codigo, nombre, tipo_equipo, fabricante, modelo, descripcion, estado):
        codigo = (codigo or "").strip().upper()
        nombre = (nombre or "").strip()
        tipo_equipo = (tipo_equipo or "").strip()
        fabricante = (fabricante or "").strip()
        modelo = (modelo or "").strip()
        descripcion = (descripcion or "").strip()
        estado = (estado or "ACTIVO").strip().upper()

        if not codigo:
            raise ValueError("El código del equipo es obligatorio.")
        if not nombre:
            raise ValueError("El nombre del equipo es obligatorio.")
        if estado not in cls.ESTADOS:
            raise ValueError("El estado del equipo no es válido.")

        return (
            codigo,
            nombre,
            tipo_equipo,
            fabricante,
            modelo,
            descripcion,
            estado,
        )

    def listar(self):
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT idEquipo, codigo, nombre, tipoEquipo, fabricante,
                       modelo, descripcion, estado, fechaCreacion
                FROM Equipo
                ORDER BY CASE estado WHEN 'ACTIVO' THEN 0 ELSE 1 END,
                         nombre COLLATE NOCASE
                """
            ).fetchall()
        finally:
            conexion.close()

    def listar_activos(self):
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT idEquipo, codigo, nombre, tipoEquipo, fabricante,
                       modelo, descripcion, estado, fechaCreacion
                FROM Equipo
                WHERE UPPER(estado)='ACTIVO'
                ORDER BY nombre COLLATE NOCASE
                """
            ).fetchall()
        finally:
            conexion.close()

    def buscar(self, texto):
        patron = f"%{(texto or '').strip()}%"
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT idEquipo, codigo, nombre, tipoEquipo, fabricante,
                       modelo, descripcion, estado, fechaCreacion
                FROM Equipo
                WHERE UPPER(COALESCE(codigo,'')) LIKE UPPER(?)
                   OR UPPER(COALESCE(nombre,'')) LIKE UPPER(?)
                   OR UPPER(COALESCE(tipoEquipo,'')) LIKE UPPER(?)
                   OR UPPER(COALESCE(fabricante,'')) LIKE UPPER(?)
                   OR UPPER(COALESCE(modelo,'')) LIKE UPPER(?)
                   OR UPPER(COALESCE(descripcion,'')) LIKE UPPER(?)
                ORDER BY CASE estado WHEN 'ACTIVO' THEN 0 ELSE 1 END,
                         nombre COLLATE NOCASE
                """,
                (patron, patron, patron, patron, patron, patron),
            ).fetchall()
        finally:
            conexion.close()

    def obtener_por_id(self, id_equipo):
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT idEquipo, codigo, nombre, tipoEquipo, fabricante,
                       modelo, descripcion, estado, fechaCreacion
                FROM Equipo
                WHERE idEquipo=?
                """,
                (id_equipo,),
            ).fetchone()
        finally:
            conexion.close()

    def obtener_por_codigo(self, codigo):
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT idEquipo, codigo, nombre, tipoEquipo, fabricante,
                       modelo, descripcion, estado, fechaCreacion
                FROM Equipo
                WHERE UPPER(codigo)=UPPER(?)
                """,
                ((codigo or "").strip(),),
            ).fetchone()
        finally:
            conexion.close()

    def registrar(self, codigo, nombre, tipo_equipo, fabricante, modelo, descripcion, estado="ACTIVO"):
        valores = self._normalizar(
            codigo, nombre, tipo_equipo, fabricante, modelo, descripcion, estado
        )
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                INSERT INTO Equipo(
                    codigo, nombre, tipoEquipo, fabricante, modelo,
                    descripcion, estado, fechaCreacion
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (*valores, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            conexion.commit()
            return cursor.lastrowid
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def actualizar(self, id_equipo, codigo, nombre, tipo_equipo, fabricante, modelo, descripcion, estado="ACTIVO"):
        valores = self._normalizar(
            codigo, nombre, tipo_equipo, fabricante, modelo, descripcion, estado
        )
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                UPDATE Equipo
                   SET codigo=?, nombre=?, tipoEquipo=?, fabricante=?,
                       modelo=?, descripcion=?, estado=?
                 WHERE idEquipo=?
                """,
                (*valores, id_equipo),
            )
            if cursor.rowcount == 0:
                raise ValueError("No se encontró el equipo solicitado.")
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def cambiar_estado(self, id_equipo, estado):
        estado = (estado or "").strip().upper()
        if estado not in self.ESTADOS:
            raise ValueError("El estado del equipo no es válido.")
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                "UPDATE Equipo SET estado=? WHERE idEquipo=?",
                (estado, id_equipo),
            )
            if cursor.rowcount == 0:
                raise ValueError("No se encontró el equipo solicitado.")
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()
