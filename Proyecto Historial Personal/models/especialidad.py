from datetime import datetime

from models.conexion import Conexion


class Especialidad:

    def __init__(self):

        self.bd = Conexion()

    def listar(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idEspecialidad,
                    codigo,
                    nombre,
                    descripcion,
                    estado,
                    fechaCreacion
                FROM Especialidad
                ORDER BY nombre
            """)

            return cursor.fetchall()

        finally:

            conexion.close()

    def buscar_por_codigo(self, codigo):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idEspecialidad,
                    codigo,
                    nombre,
                    descripcion,
                    estado,
                    fechaCreacion
                FROM Especialidad
                WHERE UPPER(codigo) = UPPER(?)
            """, (codigo.strip(),))

            return cursor.fetchone()

        finally:

            conexion.close()

    def obtener_por_codigo(self, codigo):
        """Obtiene una especialidad por código.

        Se mantiene separado de buscar() porque los controladores y formularios
        necesitan validar unicidad antes de registrar o actualizar.
        """
        return self.buscar_por_codigo(codigo)

    def registrar(
        self,
        codigo,
        nombre,
        descripcion,
        estado="ACTIVO"
    ):

        codigo = codigo.strip().upper()

        nombre = nombre.strip()

        descripcion = descripcion.strip()

        if not codigo:
            raise ValueError("El código es obligatorio.")

        if not nombre:
            raise ValueError("El nombre es obligatorio.")

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                INSERT INTO Especialidad
                (
                    codigo,
                    nombre,
                    descripcion,
                    estado,
                    fechaCreacion
                )
                VALUES
                (
                    ?, ?, ?, ?, ?
                )
            """, (
                codigo,
                nombre,
                descripcion,
                estado,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            conexion.commit()

        except Exception:

            conexion.rollback()
            raise

        finally:

            conexion.close()

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar(self, texto):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            patron = f"%{texto.strip()}%"

            cursor.execute("""
                SELECT
                    idEspecialidad,
                    codigo,
                    nombre,
                    descripcion,
                    estado,
                    fechaCreacion
                FROM Especialidad
                WHERE
                    UPPER(codigo) LIKE UPPER(?)
                    OR UPPER(nombre) LIKE UPPER(?)
                    OR UPPER(descripcion) LIKE UPPER(?)
                ORDER BY nombre
            """, (
                patron,
                patron,
                patron,
            ))

            return cursor.fetchall()

        finally:

            conexion.close()

    # =====================================================
    # OBTENER POR ID
    # =====================================================

    def obtener_por_id(self, id_especialidad):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idEspecialidad,
                    codigo,
                    nombre,
                    descripcion,
                    estado,
                    fechaCreacion
                FROM Especialidad
                WHERE idEspecialidad = ?
            """, (id_especialidad,))

            return cursor.fetchone()

        finally:

            conexion.close()

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_especialidad,
        codigo,
        nombre,
        descripcion,
        estado="ACTIVO"
    ):

        codigo = codigo.strip().upper()

        nombre = nombre.strip()

        descripcion = descripcion.strip()

        if not codigo:
            raise ValueError("El código es obligatorio.")

        if not nombre:
            raise ValueError("El nombre es obligatorio.")

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE Especialidad
                SET
                    codigo=?,
                    nombre=?,
                    descripcion=?,
                    estado=?
                WHERE idEspecialidad=?
            """, (
                codigo,
                nombre,
                descripcion,
                estado,
                id_especialidad
            ))

            if cursor.rowcount == 0:

                raise ValueError(
                    "La especialidad no existe."
                )

            conexion.commit()

        except Exception:

            conexion.rollback()
            raise

        finally:

            conexion.close()

    # =====================================================
    # ELIMINAR (BAJA LÓGICA)
    # =====================================================

    def eliminar(self, id_especialidad):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE Especialidad
                SET estado='INACTIVO'
                WHERE idEspecialidad=?
            """, (id_especialidad,))

            if cursor.rowcount == 0:

                raise ValueError(
                    "La especialidad no existe."
                )

            conexion.commit()

        except Exception:

            conexion.rollback()
            raise

        finally:

            conexion.close()