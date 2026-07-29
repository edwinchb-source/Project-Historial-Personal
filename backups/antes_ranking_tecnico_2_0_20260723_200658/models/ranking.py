from models.conexion import Conexion

class Ranking:
    """
    Motor de ranking de experiencia.
    Calcula un índice utilizando únicamente la información existente.
    """

    def __init__(self):
        self.bd = Conexion()

    def ranking_general(self, limite=20):
        conexion=self.bd.conectar()
        try:
            cursor=conexion.cursor()
            cursor.execute("""
            SELECT
                c.dni,
                TRIM(c.nombres || ' ' || c.apellidoPaterno || ' ' || IFNULL(c.apellidoMaterno,'')) AS colaborador,
                COUNT(pp.idParticipacion) AS participaciones,
                IFNULL(SUM(pp.diasTrabajados),0) AS dias,
                ROUND(AVG(CAST(pp.desempeno AS REAL)),2) AS desempeno,
                COUNT(DISTINCT pp.idProyecto) AS proyectos,
                COUNT(DISTINCT co.idCliente) AS clientes,
                ROUND(
                    COUNT(pp.idParticipacion)*0.30+
                    IFNULL(SUM(pp.diasTrabajados),0)*0.03+
                    IFNULL(AVG(CAST(pp.desempeno AS REAL)),0)*2+
                    COUNT(DISTINCT pp.idProyecto)*3+
                    COUNT(DISTINCT co.idCliente)*4
                ,2) AS indice
            FROM ParticipacionProyecto pp
            INNER JOIN Colaborador c ON c.idColaborador=pp.idColaborador
            INNER JOIN Proyecto p ON p.idProyecto=pp.idProyecto
            INNER JOIN Contrato co ON co.idContrato=p.idContrato
            GROUP BY c.idColaborador
            ORDER BY indice DESC
            LIMIT ?
            """,(limite,))
            return cursor.fetchall()
        finally:
            conexion.close()

    def ranking_por_cliente(self,id_cliente,limite=20):
        conexion=self.bd.conectar()
        try:
            cur=conexion.cursor()
            cur.execute("""
            SELECT
                c.dni,
                TRIM(c.nombres || ' ' || c.apellidoPaterno || ' ' || IFNULL(c.apellidoMaterno,'')),
                COUNT(*) participaciones,
                IFNULL(SUM(pp.diasTrabajados),0) dias,
                ROUND(AVG(CAST(pp.desempeno AS REAL)),2) desempeno
            FROM ParticipacionProyecto pp
            INNER JOIN Colaborador c ON c.idColaborador=pp.idColaborador
            INNER JOIN Proyecto p ON p.idProyecto=pp.idProyecto
            INNER JOIN Contrato co ON co.idContrato=p.idContrato
            WHERE co.idCliente=?
            GROUP BY c.idColaborador
            ORDER BY dias DESC, desempeno DESC
            LIMIT ?
            """,(id_cliente,limite))
            return cur.fetchall()
        finally:
            conexion.close()

    def ranking_por_proyecto(self,id_proyecto,limite=20):
        conexion=self.bd.conectar()
        try:
            cur=conexion.cursor()
            cur.execute("""
            SELECT
                c.dni,
                TRIM(c.nombres || ' ' || c.apellidoPaterno || ' ' || IFNULL(c.apellidoMaterno,'')),
                COUNT(*) participaciones,
                SUM(pp.diasTrabajados) dias,
                ROUND(AVG(CAST(pp.desempeno AS REAL)),2) desempeno
            FROM ParticipacionProyecto pp
            INNER JOIN Colaborador c ON c.idColaborador=pp.idColaborador
            WHERE pp.idProyecto=?
            GROUP BY c.idColaborador
            ORDER BY dias DESC, desempeno DESC
            LIMIT ?
            """,(id_proyecto,limite))
            return cur.fetchall()
        finally:
            conexion.close()

    def ranking_por_especialidad(self,id_especialidad,limite=20):
        conexion=self.bd.conectar()
        try:
            cur=conexion.cursor()
            cur.execute("""
            SELECT
                c.dni,
                TRIM(c.nombres || ' ' || c.apellidoPaterno || ' ' || IFNULL(c.apellidoMaterno,'')),
                e.nombre,
                SUM(pp.diasTrabajados) dias,
                ROUND(AVG(CAST(pp.desempeno AS REAL)),2) desempeno
            FROM ParticipacionProyecto pp
            INNER JOIN Colaborador c ON c.idColaborador=pp.idColaborador
            INNER JOIN Cargo ca ON ca.idCargo=pp.idCargo
            INNER JOIN Especialidad e ON e.idEspecialidad=ca.idEspecialidad
            WHERE e.idEspecialidad=?
            GROUP BY c.idColaborador
            ORDER BY dias DESC, desempeno DESC
            LIMIT ?
            """,(id_especialidad,limite))
            return cur.fetchall()
        finally:
            conexion.close()

    def ranking_por_supervisor(self,supervisor,limite=20):
        conexion=self.bd.conectar()
        try:
            cur=conexion.cursor()
            cur.execute("""
            SELECT
                c.dni,
                TRIM(c.nombres || ' ' || c.apellidoPaterno || ' ' || IFNULL(c.apellidoMaterno,'')),
                COUNT(*) participaciones,
                SUM(pp.diasTrabajados) dias,
                ROUND(AVG(CAST(pp.desempeno AS REAL)),2) desempeno
            FROM ParticipacionProyecto pp
            INNER JOIN Colaborador c ON c.idColaborador=pp.idColaborador
            WHERE UPPER(pp.supervisor)=UPPER(?)
            GROUP BY c.idColaborador
            ORDER BY dias DESC, desempeno DESC
            LIMIT ?
            """,(supervisor,limite))
            return cur.fetchall()
        finally:
            conexion.close()
