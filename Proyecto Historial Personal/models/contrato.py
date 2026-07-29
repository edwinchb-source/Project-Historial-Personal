from models.conexion import Conexion


class Contrato:

    def __init__(self):

        self.bd = Conexion()

    def listar(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    c.idContrato,

                    cli.codigo || ' - ' || cli.nombre AS cliente,

                    c.codigo,

                    c.nombre,

                    c.tipoContrato,

                    c.fechaInicio,

                    c.fechaFin,

                    c.estado

                FROM Contrato c

                INNER JOIN Cliente cli

                    ON cli.idCliente = c.idCliente

                ORDER BY c.nombre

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
                    idContrato,
                    idCliente,
                    codigo,
                    nombre,
                    tipoContrato,
                    fechaInicio,
                    fechaFin,
                    estado
                FROM Contrato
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
        tipo_contrato,
        fecha_inicio,
        fecha_fin,
        estado="ACTIVO"
    ):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                INSERT INTO Contrato
                (
                    idCliente,
                    codigo,
                    nombre,
                    tipoContrato,
                    fechaInicio,
                    fechaFin,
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
                tipo_contrato.strip(),
                fecha_inicio,
                fecha_fin,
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

            patron = f"%{texto.strip()}%"

            cursor.execute("""
                SELECT
                    c.idContrato,

                    cli.codigo || ' - ' || cli.nombre AS cliente,

                    c.codigo,

                    c.nombre,

                    c.tipoContrato,

                    c.fechaInicio,

                    c.fechaFin,

                    c.estado

                FROM Contrato c

                INNER JOIN Cliente cli

                    ON cli.idCliente = c.idCliente

                WHERE

                    c.codigo LIKE ?

                    OR c.nombre LIKE ?

                    OR cli.nombre LIKE ?

                    OR c.tipoContrato LIKE ?

                    OR c.estado LIKE ?

                ORDER BY c.nombre

            """, (

                patron,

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

    def obtener_por_id(self, id_contrato):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    idContrato,
                    idCliente,
                    codigo,
                    nombre,
                    tipoContrato,
                    fechaInicio,
                    fechaFin,
                    estado
                FROM Contrato
                WHERE idContrato = ?
            """, (id_contrato,))

            return cursor.fetchone()

        finally:

            conexion.close()

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_contrato,
        id_cliente,
        codigo,
        nombre,
        tipo_contrato,
        fecha_inicio,
        fecha_fin,
        estado="ACTIVO"
    ):

        codigo = codigo.strip().upper()
        nombre = nombre.strip()
        tipo_contrato = tipo_contrato.strip()

        if not codigo:
            raise ValueError("El código es obligatorio.")

        if not nombre:
            raise ValueError("El nombre es obligatorio.")

        if not tipo_contrato:
            raise ValueError("El tipo de contrato es obligatorio.")

        if not fecha_inicio:
            raise ValueError("La fecha de inicio es obligatoria.")

        if not fecha_fin:
            raise ValueError("La fecha de fin es obligatoria.")

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE Contrato
                SET
                    idCliente=?,
                    codigo=?,
                    nombre=?,
                    tipoContrato=?,
                    fechaInicio=?,
                    fechaFin=?,
                    estado=?
                WHERE idContrato=?
            """, (
                id_cliente,
                codigo,
                nombre,
                tipo_contrato,
                fecha_inicio,
                fecha_fin,
                estado,
                id_contrato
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

    def eliminar(self, id_contrato):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE Contrato
                SET estado='INACTIVO'
                WHERE idContrato=?
            """, (id_contrato,))

            conexion.commit()

        except Exception:

            conexion.rollback()
            raise

        finally:

            conexion.close()