from models.conexion import Conexion


class Proyecto:

    def __init__(self):

        self.bd = Conexion()

    # =====================================================
    # LISTAR
    # =====================================================

    def listar(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute(
                """
                SELECT

                    p.idProyecto,

                    c.nombre AS cliente,

                    u.nombre AS unidad,

                    ct.nombre AS contrato,

                    p.codigoProyecto AS codigo,

                    p.nombre,

                    p.fechaInicio,

                    p.fechaFin,

                    p.estado

                FROM Proyecto p

                INNER JOIN Contrato ct
                    ON p.idContrato = ct.idContrato

                INNER JOIN Cliente c
                    ON ct.idCliente = c.idCliente

                INNER JOIN UnidadMinera u
                    ON p.idUnidad = u.idUnidad

                ORDER BY

                    c.nombre,

                    u.nombre,

                    p.nombre
                """
            )

            return cursor.fetchall()

        finally:

            conexion.close()

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar(
        self,
        texto,
    ):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            patron = f"%{texto.strip()}%"

            cursor.execute(
                """
                SELECT

                    p.idProyecto,

                    c.nombre AS cliente,

                    u.nombre AS unidad,

                    ct.nombre AS contrato,

                    p.codigoProyecto AS codigo,

                    p.nombre,

                    p.fechaInicio,

                    p.fechaFin,

                    p.estado

                FROM Proyecto p

                INNER JOIN Contrato ct
                    ON p.idContrato = ct.idContrato

                INNER JOIN Cliente c
                    ON ct.idCliente = c.idCliente

                INNER JOIN UnidadMinera u
                    ON p.idUnidad = u.idUnidad

                WHERE

                    UPPER(p.codigoProyecto) LIKE UPPER(?)

                    OR UPPER(p.nombre) LIKE UPPER(?)

                    OR UPPER(ct.nombre) LIKE UPPER(?)

                    OR UPPER(c.nombre) LIKE UPPER(?)

                    OR UPPER(u.nombre) LIKE UPPER(?)

                ORDER BY

                    c.nombre,

                    u.nombre,

                    p.nombre
                """,
                (
                    patron,
                    patron,
                    patron,
                    patron,
                    patron,
                ),
            )

            return cursor.fetchall()

        finally:

            conexion.close()

    # =====================================================
    # OBTENER POR ID
    # =====================================================

    def obtener_por_id(
        self,
        id_proyecto,
    ):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute(
                """
                SELECT

                    idProyecto,

                    idContrato,

                    idUnidad,

                    codigoProyecto AS codigo,

                    nombre,

                    fechaInicio,

                    fechaFin,

                    estado

                FROM Proyecto

                WHERE idProyecto = ?
                """,
                (
                    id_proyecto,
                ),
            )

            return cursor.fetchone()

        finally:

            conexion.close()

    # =====================================================
    # OBTENER POR CÓDIGO
    # =====================================================

    def obtener_por_codigo(
        self,
        codigo,
    ):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute(
                """
                SELECT

                    idProyecto,

                    idContrato,

                    idUnidad,

                    codigoProyecto AS codigo,

                    nombre,

                    fechaInicio,

                    fechaFin,

                    estado

                FROM Proyecto

                WHERE UPPER(codigoProyecto)=UPPER(?)
                """,
                (
                    codigo.strip(),
                ),
            )

            return cursor.fetchone()

        finally:

            conexion.close()

    # =====================================================
    # REGISTRAR
    # =====================================================

    def registrar(
        self,
        id_contrato,
        id_unidad,
        codigo,
        nombre,
        fecha_inicio,
        fecha_fin,
        estado="ACTIVO",
    ):

        codigo = codigo.strip().upper()

        nombre = nombre.strip()

        if not codigo:

            raise ValueError(
                "El código es obligatorio."
            )

        if not nombre:

            raise ValueError(
                "El nombre del proyecto es obligatorio."
            )

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute(
                """
                INSERT INTO Proyecto
                (
                    idContrato,
                    idUnidad,
                    codigoProyecto,
                    nombre,
                    fechaInicio,
                    fechaFin,
                    estado
                )
                VALUES
                (
                    ?,?,?,?,?,?,?
                )
                """,
                (
                    id_contrato,
                    id_unidad,
                    codigo,
                    nombre,
                    fecha_inicio,
                    fecha_fin,
                    estado,
                ),
            )

            conexion.commit()

        except Exception:

            conexion.rollback()

            raise

        finally:

            conexion.close()

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_proyecto,
        id_contrato,
        id_unidad,
        codigo,
        nombre,
        fecha_inicio,
        fecha_fin,
        estado="ACTIVO",
    ):

        codigo = codigo.strip().upper()

        nombre = nombre.strip()

        if not codigo:

            raise ValueError(
                "El código es obligatorio."
            )

        if not nombre:

            raise ValueError(
                "El nombre del proyecto es obligatorio."
            )

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute(
                """
                UPDATE Proyecto
                SET
                    idContrato = ?,
                    idUnidad = ?,
                    codigoProyecto = ?,
                    nombre = ?,
                    fechaInicio = ?,
                    fechaFin = ?,
                    estado = ?
                WHERE idProyecto = ?
                """,
                (
                    id_contrato,
                    id_unidad,
                    codigo,
                    nombre,
                    fecha_inicio,
                    fecha_fin,
                    estado,
                    id_proyecto,
                ),
            )

            if cursor.rowcount == 0:

                raise ValueError(
                    "El proyecto no existe."
                )

            conexion.commit()

        except Exception:

            conexion.rollback()

            raise

        finally:

            conexion.close()

    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar(
        self,
        id_proyecto,
    ):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute(
                """
                DELETE FROM Proyecto
                WHERE idProyecto = ?
                """,
                (
                    id_proyecto,
                ),
            )

            if cursor.rowcount == 0:

                raise ValueError(
                    "El proyecto no existe."
                )

            conexion.commit()

        except Exception:

            conexion.rollback()

            raise

        finally:

            conexion.close()