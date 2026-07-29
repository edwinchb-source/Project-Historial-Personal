from models.conexion import Conexion


class Indicador:

    def __init__(self):

        self.bd = Conexion()


    def total_clientes(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT COUNT(*)
                FROM Cliente
                WHERE estado = 'ACTIVO'
            """)

            return cursor.fetchone()[0]

        finally:

            conexion.close()


    def total_unidades(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT COUNT(*)
                FROM UnidadMinera
                WHERE estado = 'ACTIVO'
            """)

            return cursor.fetchone()[0]

        finally:

            conexion.close()


    def total_contratos(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT COUNT(*)
                FROM Contrato
                WHERE estado = 'ACTIVO'
            """)

            return cursor.fetchone()[0]

        finally:

            conexion.close()


    def total_especialidades(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT COUNT(*)
                FROM Especialidad
                WHERE estado = 'ACTIVO'
            """)

            return cursor.fetchone()[0]

        finally:

            conexion.close()


    def total_cargos(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT COUNT(*)
                FROM Cargo
                WHERE estado = 'ACTIVO'
            """)

            return cursor.fetchone()[0]

        finally:

            conexion.close()


    def total_proyectos(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT COUNT(*)
                FROM Proyecto
                WHERE estado = 'ACTIVO'
            """)

            return cursor.fetchone()[0]

        finally:

            conexion.close()


    def total_colaboradores(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT COUNT(*)
                FROM Colaborador
                WHERE estado = 'ACTIVO'
            """)

            return cursor.fetchone()[0]

        finally:

            conexion.close()


    def total_experiencias(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT COUNT(*)
                FROM ParticipacionProyecto
            """)

            return cursor.fetchone()[0]

        finally:

            conexion.close()


    def promedio_desempeno(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    IFNULL(ROUND(AVG(desempeno),2),0)
                FROM ParticipacionProyecto
            """)

            return cursor.fetchone()[0]

        finally:

            conexion.close()


    def top_colaboradores(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    c.nombres || ' ' ||
                    c.apellidoPaterno || ' ' ||
                    c.apellidoMaterno,
                    ROUND(AVG(p.desempeno),2)
                FROM ParticipacionProyecto p
                INNER JOIN Colaborador c
                    ON p.idColaborador = c.idColaborador
                GROUP BY
                    c.idColaborador
                ORDER BY
                    AVG(p.desempeno) DESC
                LIMIT 5
            """)

            return cursor.fetchall()

        finally:

            conexion.close()


    def clientes_con_mas_colaboradores(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    cli.nombre,
                    COUNT(DISTINCT pa.idColaborador)
                FROM ParticipacionProyecto pa

                INNER JOIN Proyecto pr
                    ON pa.idProyecto = pr.idProyecto

                INNER JOIN Contrato co
                    ON pr.idContrato = co.idContrato

                INNER JOIN Cliente cli
                    ON co.idCliente = cli.idCliente

                GROUP BY
                    cli.nombre

                ORDER BY
                    COUNT(DISTINCT pa.idColaborador) DESC
            """)

            return cursor.fetchall()

        finally:

            conexion.close()


    def especialidades_con_mas_experiencia(self):

        conexion = self.bd.conectar()

        try:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT
                    e.nombre,
                    COUNT(*)
                FROM ParticipacionProyecto p

                INNER JOIN Cargo c
                    ON p.idCargo = c.idCargo

                INNER JOIN Especialidad e
                    ON c.idEspecialidad = e.idEspecialidad

                GROUP BY
                    e.nombre

                ORDER BY
                    COUNT(*) DESC
            """)

            return cursor.fetchall()

        finally:

            conexion.close()
            