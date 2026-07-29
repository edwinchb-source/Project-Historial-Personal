from datetime import datetime

from models.conexion import Conexion


class Cliente:

    def __init__(self):
        self.bd = Conexion()

    def listar(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idCliente,
                    codigo,
                    nombre,
                    razonSocial,
                    ruc,
                    estado,
                    fechaCreacion
                FROM Cliente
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
                    idCliente,
                    codigo,
                    nombre,
                    razonSocial,
                    ruc,
                    estado,
                    fechaCreacion
                FROM Cliente
                WHERE UPPER(codigo) = UPPER(?)
            """, (codigo.strip(),))

            return cursor.fetchone()

        finally:

            conexion.close()

    def registrar(
        self,
        codigo,
        nombre,
        razon_social,
        ruc,
        estado="ACTIVO"
    ):

        codigo = codigo.strip().upper()
        nombre = nombre.strip()
        razon_social = razon_social.strip()
        ruc = ruc.strip()

        if not codigo:
            raise ValueError("El código es obligatorio.")

        if not nombre:
            raise ValueError("El nombre es obligatorio.")

        if not razon_social:
            raise ValueError("La razón social es obligatoria.")

        if len(ruc) != 11 or not ruc.isdigit():
            raise ValueError("El RUC debe tener 11 dígitos.")

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                INSERT INTO Cliente
                (
                    codigo,
                    nombre,
                    razonSocial,
                    ruc,
                    estado,
                    fechaCreacion
                )
                VALUES
                (
                    ?, ?, ?, ?, ?, ?
                )
            """, (
                codigo,
                nombre,
                razon_social,
                ruc,
                estado,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            conexion.commit()

        except Exception:

            conexion.rollback()
            raise

        finally:

            conexion.close()

    def buscar(self, texto):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            patron = f"%{texto.strip()}%"

            cursor.execute("""
                SELECT
                    idCliente,
                    codigo,
                    nombre,
                    razonSocial,
                    ruc,
                    estado,
                    fechaCreacion
                FROM Cliente
                WHERE
                    codigo LIKE ?
                    OR nombre LIKE ?
                    OR razonSocial LIKE ?
                    OR ruc LIKE ?
                ORDER BY nombre
            """, (patron, patron, patron, patron))

            return cursor.fetchall()

        finally:

            conexion.close()

    def obtener_por_id(self, id_cliente):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idCliente,
                    codigo,
                    nombre,
                    razonSocial,
                    ruc,
                    estado,
                    fechaCreacion
                FROM Cliente
                WHERE idCliente = ?
            """, (id_cliente,))

            return cursor.fetchone()

        finally:

            conexion.close()

    def actualizar(
        self,
        id_cliente,
        codigo,
        nombre,
        razon_social,
        ruc,
        estado="ACTIVO"
    ):

        codigo = codigo.strip().upper()
        nombre = nombre.strip()
        razon_social = razon_social.strip()
        ruc = ruc.strip()

        if not codigo:
            raise ValueError("El código es obligatorio.")

        if not nombre:
            raise ValueError("El nombre es obligatorio.")

        if not razon_social:
            raise ValueError("La razón social es obligatoria.")

        if len(ruc) != 11 or not ruc.isdigit():
            raise ValueError("El RUC debe tener 11 dígitos.")

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE Cliente
                SET
                    codigo = ?,
                    nombre = ?,
                    razonSocial = ?,
                    ruc = ?,
                    estado = ?
                WHERE idCliente = ?
            """, (
                codigo,
                nombre,
                razon_social,
                ruc,
                estado,
                id_cliente
            ))

            conexion.commit()

        except Exception:

            conexion.rollback()
            raise

        finally:

            conexion.close()

    def eliminar(self, id_cliente):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE Cliente
                SET estado = 'INACTIVO'
                WHERE idCliente = ?
            """, (id_cliente,))

            conexion.commit()

        except Exception:

            conexion.rollback()
            raise

        finally:

            conexion.close()
