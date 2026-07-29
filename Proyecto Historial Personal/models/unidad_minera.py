from models.conexion import Conexion


class UnidadMinera:

    def __init__(self):

        self.bd = Conexion()

    def listar(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    um.idUnidad,
                    c.codigo || ' - ' || c.nombre AS cliente,
                    um.codigo,
                    um.nombre,
                    um.departamento,
                    um.provincia,
                    um.distrito,
                    um.estado
                FROM UnidadMinera AS um
                INNER JOIN Cliente AS c
                    ON c.idCliente = um.idCliente
                ORDER BY um.nombre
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
                    idUnidad,
                    idCliente,
                    codigo,
                    nombre,
                    departamento,
                    provincia,
                    distrito,
                    estado
                FROM UnidadMinera
                WHERE UPPER(codigo)=UPPER(?)
            """, (codigo.strip(),))

            return cursor.fetchone()

        finally:

            conexion.close()


    def registrar(
        self,
        id_cliente,
        codigo,
        nombre,
        departamento,
        provincia,
        distrito,
        estado="ACTIVO"
    ):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                INSERT INTO UnidadMinera
                (
                    idCliente,
                    codigo,
                    nombre,
                    departamento,
                    provincia,
                    distrito,
                    estado
                )
                VALUES
                (
                    ?,?,?,?,?,?,?
                )
            """, (
                id_cliente,
                codigo.strip().upper(),
                nombre.strip(),
                departamento.strip(),
                provincia.strip(),
                distrito.strip(),
                estado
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

            texto = f"%{texto.strip()}%"

            cursor.execute("""
                SELECT
                    idUnidad,
                    idCliente,
                    codigo,
                    nombre,
                    departamento,
                    provincia,
                    distrito,
                    estado
                FROM UnidadMinera
                WHERE
                    UPPER(codigo) LIKE UPPER(?)
                    OR UPPER(nombre) LIKE UPPER(?)
                    OR UPPER(departamento) LIKE UPPER(?)
                    OR UPPER(provincia) LIKE UPPER(?)
                    OR UPPER(distrito) LIKE UPPER(?)
                ORDER BY nombre
            """, (
                texto,
                texto,
                texto,
                texto,
                texto,
            ))

            return cursor.fetchall()

        finally:

            conexion.close()

    # =====================================================
    # OBTENER POR ID
    # =====================================================

    def obtener_por_id(self, id_unidad):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idUnidad,
                    idCliente,
                    codigo,
                    nombre,
                    departamento,
                    provincia,
                    distrito,
                    estado
                FROM UnidadMinera
                WHERE idUnidad = ?
            """, (id_unidad,))

            return cursor.fetchone()

        finally:

            conexion.close()

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_unidad,
        id_cliente,
        codigo,
        nombre,
        departamento,
        provincia,
        distrito,
        estado="ACTIVO"
    ):

        codigo = codigo.strip().upper()
        nombre = nombre.strip()
        departamento = departamento.strip()
        provincia = provincia.strip()
        distrito = distrito.strip()

        if not codigo:
            raise ValueError("El código es obligatorio.")

        if not nombre:
            raise ValueError("El nombre es obligatorio.")

        if not departamento:
            raise ValueError("El departamento es obligatorio.")

        if not provincia:
            raise ValueError("La provincia es obligatoria.")

        if not distrito:
            raise ValueError("El distrito es obligatorio.")

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE UnidadMinera
                SET
                    idCliente=?,
                    codigo=?,
                    nombre=?,
                    departamento=?,
                    provincia=?,
                    distrito=?,
                    estado=?
                WHERE idUnidad=?
            """, (
                id_cliente,
                codigo,
                nombre,
                departamento,
                provincia,
                distrito,
                estado,
                id_unidad
            ))

            conexion.commit()

        except Exception:

            conexion.rollback()
            raise

        finally:

            conexion.close()

    # =====================================================
    # ELIMINAR (BAJA LÓGICA)
    # =====================================================

    def eliminar(self, id_unidad):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE UnidadMinera
                SET estado='INACTIVO'
                WHERE idUnidad=?
            """, (id_unidad,))

            conexion.commit()

        except Exception:

            conexion.rollback()
            raise

        finally:

            conexion.close()

    # =====================================================
    # LISTAR POR CLIENTE
    # =====================================================

    def listar_por_cliente(
        self,
        id_cliente,
    ):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idUnidad,
                    idCliente,
                    codigo,
                    nombre
                FROM UnidadMinera
                WHERE idCliente = ?
                AND estado = 'ACTIVO'
                ORDER BY nombre
            """, (
                id_cliente,
            ))

            return cursor.fetchall()

        finally:

            conexion.close()