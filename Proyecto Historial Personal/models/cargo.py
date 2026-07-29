from datetime import datetime

from models.conexion import Conexion


class Cargo:

    def __init__(self):

        self.bd = Conexion()

    def listar(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idCargo,
                    idEspecialidad,
                    codigo,
                    nombre,
                    categoria,
                    descripcion,
                    estado,
                    fechaCreacion
                FROM Cargo
                ORDER BY
                    estado DESC,
                    nombre
            """)

            return cursor.fetchall()

        finally:

            conexion.close()


    def obtener_por_codigo(self, codigo):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idCargo,
                    idEspecialidad,
                    codigo,
                    nombre,
                    categoria,
                    descripcion,
                    estado,
                    fechaCreacion
                FROM Cargo
                WHERE UPPER(codigo)=UPPER(?)
            """, (codigo.strip(),))

            return cursor.fetchone()

        finally:

            conexion.close()


    def registrar(
        self,
        id_especialidad,
        codigo,
        nombre,
        categoria,
        descripcion,
        estado="ACTIVO"
    ):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                INSERT INTO Cargo
                (
                    idEspecialidad,
                    codigo,
                    nombre,
                    categoria,
                    descripcion,
                    estado,
                    fechaCreacion
                )
                VALUES
                (
                    ?,?,?,?,?,?,?
                )
            """, (
                id_especialidad,
                codigo.strip().upper(),
                nombre.strip(),
                categoria.strip(),
                descripcion.strip(),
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
                    idCargo,
                    idEspecialidad,
                    codigo,
                    nombre,
                    categoria,
                    descripcion,
                    estado,
                    fechaCreacion
                FROM Cargo
                WHERE
                    UPPER(codigo) LIKE UPPER(?)

                    OR UPPER(nombre) LIKE UPPER(?)

                    OR UPPER(categoria) LIKE UPPER(?)

                    OR UPPER(descripcion) LIKE UPPER(?)
                ORDER BY
                    estado DESC,
                    nombre
            """, (
                patron,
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

    def obtener_por_id(self, id_cargo):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idCargo,
                    idEspecialidad,
                    codigo,
                    nombre,
                    categoria,
                    descripcion,
                    estado,
                    fechaCreacion
                FROM Cargo
                WHERE idCargo = ?
            """, (id_cargo,))

            return cursor.fetchone()

        finally:

            conexion.close()

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_cargo,
        id_especialidad,
        codigo,
        nombre,
        categoria,
        descripcion,
        estado="ACTIVO"
    ):

        codigo = codigo.strip().upper()
        nombre = nombre.strip()
        categoria = categoria.strip()
        descripcion = descripcion.strip()

        if not codigo:
            raise ValueError("El código es obligatorio.")

        if not nombre:
            raise ValueError("El nombre es obligatorio.")

        if not categoria:
            raise ValueError("La categoría es obligatoria.")

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE Cargo
                SET
                    idEspecialidad=?,
                    codigo=?,
                    nombre=?,
                    categoria=?,
                    descripcion=?,
                    estado=?
                WHERE idCargo=?
            """, (
                id_especialidad,
                codigo,
                nombre,
                categoria,
                descripcion,
                estado,
                id_cargo
            ))

            if cursor.rowcount == 0:

                raise ValueError(
                    "El cargo no existe."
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

    def eliminar(self, id_cargo):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE Cargo
                SET estado='INACTIVO'
                WHERE idCargo=?
            """, (id_cargo,))

            if cursor.rowcount == 0:

                raise ValueError(
                    "El cargo no existe."
                )

            conexion.commit()

        except Exception:

            conexion.rollback()
            raise

        finally:

            conexion.close()