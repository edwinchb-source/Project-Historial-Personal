from datetime import datetime

from models.conexion import Conexion


class ActividadTecnica:
    """CRUD del catálogo corporativo de actividades técnicas."""

    ESTADOS = {"ACTIVO", "INACTIVO"}
    CRITICIDADES = {"ALTA", "MEDIA", "BAJA", "NO APLICA"}

    def __init__(self):
        self.bd = Conexion()
        self.asegurar_estructura()

    def asegurar_estructura(self):
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS Actividad(
                    idActividad INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT UNIQUE,
                    nombre TEXT NOT NULL UNIQUE,
                    tipoActividad TEXT,
                    criticidad TEXT,
                    descripcion TEXT,
                    estado TEXT NOT NULL DEFAULT 'ACTIVO',
                    fechaCreacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_actividad_estado ON Actividad(estado)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_actividad_tipo ON Actividad(tipoActividad)"
            )
            conexion.commit()
        finally:
            conexion.close()

    @classmethod
    def _normalizar(cls, codigo, nombre, tipo_actividad, criticidad, descripcion, estado):
        codigo = (codigo or "").strip().upper()
        nombre = (nombre or "").strip()
        tipo_actividad = (tipo_actividad or "").strip()
        criticidad = (criticidad or "NO APLICA").strip().upper()
        descripcion = (descripcion or "").strip()
        estado = (estado or "ACTIVO").strip().upper()

        if not codigo:
            raise ValueError("El código de la actividad es obligatorio.")
        if not nombre:
            raise ValueError("El nombre de la actividad es obligatorio.")
        if criticidad not in cls.CRITICIDADES:
            raise ValueError("La criticidad seleccionada no es válida.")
        if estado not in cls.ESTADOS:
            raise ValueError("El estado de la actividad no es válido.")

        return codigo, nombre, tipo_actividad, criticidad, descripcion, estado

    def listar(self):
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT idActividad, codigo, nombre, tipoActividad, criticidad,
                       descripcion, estado, fechaCreacion
                FROM Actividad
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
                SELECT idActividad, codigo, nombre, tipoActividad, criticidad,
                       descripcion, estado, fechaCreacion
                FROM Actividad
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
                SELECT idActividad, codigo, nombre, tipoActividad, criticidad,
                       descripcion, estado, fechaCreacion
                FROM Actividad
                WHERE UPPER(COALESCE(codigo,'')) LIKE UPPER(?)
                   OR UPPER(COALESCE(nombre,'')) LIKE UPPER(?)
                   OR UPPER(COALESCE(tipoActividad,'')) LIKE UPPER(?)
                   OR UPPER(COALESCE(criticidad,'')) LIKE UPPER(?)
                   OR UPPER(COALESCE(descripcion,'')) LIKE UPPER(?)
                ORDER BY CASE estado WHEN 'ACTIVO' THEN 0 ELSE 1 END,
                         nombre COLLATE NOCASE
                """,
                (patron, patron, patron, patron, patron),
            ).fetchall()
        finally:
            conexion.close()

    def obtener_por_id(self, id_actividad):
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT idActividad, codigo, nombre, tipoActividad, criticidad,
                       descripcion, estado, fechaCreacion
                FROM Actividad
                WHERE idActividad=?
                """,
                (id_actividad,),
            ).fetchone()
        finally:
            conexion.close()

    def obtener_por_codigo(self, codigo):
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT idActividad, codigo, nombre, tipoActividad, criticidad,
                       descripcion, estado, fechaCreacion
                FROM Actividad
                WHERE UPPER(codigo)=UPPER(?)
                """,
                ((codigo or "").strip(),),
            ).fetchone()
        finally:
            conexion.close()

    def registrar(self, codigo, nombre, tipo_actividad, criticidad, descripcion, estado="ACTIVO"):
        valores = self._normalizar(
            codigo, nombre, tipo_actividad, criticidad, descripcion, estado
        )
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                INSERT INTO Actividad(
                    codigo, nombre, tipoActividad, criticidad,
                    descripcion, estado, fechaCreacion
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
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

    def actualizar(self, id_actividad, codigo, nombre, tipo_actividad, criticidad, descripcion, estado="ACTIVO"):
        valores = self._normalizar(
            codigo, nombre, tipo_actividad, criticidad, descripcion, estado
        )
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                UPDATE Actividad
                   SET codigo=?, nombre=?, tipoActividad=?, criticidad=?,
                       descripcion=?, estado=?
                 WHERE idActividad=?
                """,
                (*valores, id_actividad),
            )
            if cursor.rowcount == 0:
                raise ValueError("No se encontró la actividad solicitada.")
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def cambiar_estado(self, id_actividad, estado):
        estado = (estado or "").strip().upper()
        if estado not in self.ESTADOS:
            raise ValueError("El estado de la actividad no es válido.")
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                "UPDATE Actividad SET estado=? WHERE idActividad=?",
                (estado, id_actividad),
            )
            if cursor.rowcount == 0:
                raise ValueError("No se encontró la actividad solicitada.")
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()
