from models.conexion import Conexion


class Busqueda:

    def __init__(self):

        self.bd = Conexion()


    def buscar_por_cliente(self, cliente):

        conexion = self.bd.conectar()
        cursor = conexion.cursor()

        sql = """
        SELECT
            c.dni,
            c.nombres || ' ' || c.apellidos AS colaborador,
            cl.nombre AS cliente,
            p.nombre AS proyecto,
            ca.nombre AS cargo,
            pp.fechaInicio,
            pp.fechaFin,
            pp.diasTrabajados,
            pp.supervisor,
            pp.desempeno
        FROM ParticipacionProyecto pp

        INNER JOIN Colaborador c
            ON pp.idColaborador = c.id

        INNER JOIN Proyecto p
            ON pp.idProyecto = p.id

        INNER JOIN Cargo ca
            ON pp.idCargo = ca.id

        INNER JOIN Cliente cl
            ON p.idCliente = cl.id

        WHERE cl.nombre LIKE ?

        ORDER BY
            cl.nombre,
            p.nombre,
            c.apellidos,
            c.nombres
        """

        cursor.execute(
            sql,
            (
                f"%{cliente}%",
            )
        )

        resultados = cursor.fetchall()

        conexion.close()

        return resultados


    def buscar_por_proyecto(self, proyecto):

        conexion = self.bd.conectar()
        cursor = conexion.cursor()

        sql = """
        SELECT
            c.dni,
            c.nombres || ' ' || c.apellidos AS colaborador,
            cl.nombre AS cliente,
            p.nombre AS proyecto,
            ca.nombre AS cargo,
            pp.fechaInicio,
            pp.fechaFin,
            pp.diasTrabajados,
            pp.supervisor,
            pp.desempeno
        FROM ParticipacionProyecto pp

        INNER JOIN Colaborador c
            ON pp.idColaborador = c.id

        INNER JOIN Proyecto p
            ON pp.idProyecto = p.id

        INNER JOIN Cargo ca
            ON pp.idCargo = ca.id

        INNER JOIN Cliente cl
            ON p.idCliente = cl.id

        WHERE p.nombre LIKE ?

        ORDER BY
            p.nombre,
            c.apellidos,
            c.nombres
        """

        cursor.execute(
            sql,
            (
                f"%{proyecto}%",
            )
        )

        resultados = cursor.fetchall()

        conexion.close()

        return resultados


    def buscar_por_cargo(self, cargo):

        conexion = self.bd.conectar()
        cursor = conexion.cursor()

        sql = """
        SELECT
            c.dni,
            c.nombres || ' ' || c.apellidos AS colaborador,
            cl.nombre AS cliente,
            p.nombre AS proyecto,
            ca.nombre AS cargo,
            pp.fechaInicio,
            pp.fechaFin,
            pp.diasTrabajados,
            pp.supervisor,
            pp.desempeno
        FROM ParticipacionProyecto pp

        INNER JOIN Colaborador c
            ON pp.idColaborador = c.id

        INNER JOIN Proyecto p
            ON pp.idProyecto = p.id

        INNER JOIN Cargo ca
            ON pp.idCargo = ca.id

        INNER JOIN Cliente cl
            ON p.idCliente = cl.id

        WHERE ca.nombre LIKE ?

        ORDER BY
            ca.nombre,
            c.apellidos,
            c.nombres
        """

        cursor.execute(
            sql,
            (
                f"%{cargo}%",
            )
        )

        resultados = cursor.fetchall()

        conexion.close()

        return resultados


    def buscar_por_supervisor(self, supervisor):

        conexion = self.bd.conectar()
        cursor = conexion.cursor()

        sql = """
        SELECT
            c.dni,
            c.nombres || ' ' || c.apellidos AS colaborador,
            cl.nombre AS cliente,
            p.nombre AS proyecto,
            ca.nombre AS cargo,
            pp.fechaInicio,
            pp.fechaFin,
            pp.diasTrabajados,
            pp.supervisor,
            pp.desempeno
        FROM ParticipacionProyecto pp

        INNER JOIN Colaborador c
            ON pp.idColaborador = c.id

        INNER JOIN Proyecto p
            ON pp.idProyecto = p.id

        INNER JOIN Cargo ca
            ON pp.idCargo = ca.id

        INNER JOIN Cliente cl
            ON p.idCliente = cl.id

        WHERE pp.supervisor LIKE ?

        ORDER BY
            pp.supervisor,
            c.apellidos,
            c.nombres
        """

        cursor.execute(
            sql,
            (
                f"%{supervisor}%",
            )
        )

        resultados = cursor.fetchall()

        conexion.close()

        return resultados