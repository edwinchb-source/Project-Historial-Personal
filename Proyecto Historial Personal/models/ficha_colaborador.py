from models.conexion import Conexion


class FichaColaborador:
    """Consultas consolidadas para la ficha técnica del colaborador."""

    def __init__(self):
        self.bd = Conexion()

    def obtener_colaborador(self, id_colaborador):
        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    idColaborador,
                    dni,
                    nombres,
                    apellidoPaterno,
                    apellidoMaterno,
                    fechaNacimiento,
                    correo,
                    telefono,
                    fechaIngresoMainin,
                    estado,
                    fechaCreacion,
                    fechaActualizacion
                FROM Colaborador
                WHERE idColaborador = ?
                """,
                (id_colaborador,),
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    def obtener_resumen(self, id_colaborador):
        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    COUNT(pp.idParticipacion) AS totalExperiencias,
                    COUNT(DISTINCT pp.idProyecto) AS totalProyectos,
                    COUNT(DISTINCT co.idCliente) AS totalClientes,
                    COUNT(DISTINCT p.idUnidad) AS totalUnidades,
                    IFNULL(SUM(pp.diasTrabajados), 0) AS totalDias,
                    IFNULL(
                        ROUND(AVG(CAST(pp.desempeno AS REAL)), 2),
                        0
                    ) AS promedioDesempeno,
                    SUM(
                        CASE
                            WHEN UPPER(IFNULL(pp.recomendado, '')) = 'SI'
                            THEN 1 ELSE 0
                        END
                    ) AS totalRecomendado
                FROM Colaborador c
                LEFT JOIN ParticipacionProyecto pp
                    ON c.idColaborador = pp.idColaborador
                LEFT JOIN Proyecto p
                    ON pp.idProyecto = p.idProyecto
                LEFT JOIN Contrato co
                    ON p.idContrato = co.idContrato
                WHERE c.idColaborador = ?
                GROUP BY c.idColaborador
                """,
                (id_colaborador,),
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    def obtener_cargo_principal(self, id_colaborador):
        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    ca.nombre,
                    e.nombre,
                    COUNT(pp.idParticipacion) AS experiencias,
                    IFNULL(SUM(pp.diasTrabajados), 0) AS dias
                FROM ParticipacionProyecto pp
                INNER JOIN Cargo ca
                    ON pp.idCargo = ca.idCargo
                INNER JOIN Especialidad e
                    ON ca.idEspecialidad = e.idEspecialidad
                WHERE pp.idColaborador = ?
                GROUP BY ca.idCargo, ca.nombre, e.idEspecialidad, e.nombre
                ORDER BY dias DESC, experiencias DESC, ca.nombre
                LIMIT 1
                """,
                (id_colaborador,),
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    def obtener_ultima_experiencia(self, id_colaborador):
        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    p.nombre AS proyecto,
                    cli.nombre AS cliente,
                    um.nombre AS unidadMinera,
                    ca.nombre AS cargo,
                    pp.supervisor,
                    pp.fechaInicio,
                    pp.fechaFin
                FROM ParticipacionProyecto pp
                INNER JOIN Proyecto p
                    ON pp.idProyecto = p.idProyecto
                INNER JOIN Contrato co
                    ON p.idContrato = co.idContrato
                INNER JOIN Cliente cli
                    ON co.idCliente = cli.idCliente
                INNER JOIN UnidadMinera um
                    ON p.idUnidad = um.idUnidad
                INNER JOIN Cargo ca
                    ON pp.idCargo = ca.idCargo
                WHERE pp.idColaborador = ?
                ORDER BY
                    COALESCE(pp.fechaFin, pp.fechaInicio) DESC,
                    pp.idParticipacion DESC
                LIMIT 1
                """,
                (id_colaborador,),
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    def listar_historial(self, id_colaborador):
        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    pp.idParticipacion,
                    cli.nombre AS cliente,
                    um.nombre AS unidadMinera,
                    co.codigo AS codigoContrato,
                    co.nombre AS contrato,
                    p.codigoProyecto,
                    p.nombre AS proyecto,
                    e.nombre AS especialidad,
                    ca.nombre AS cargo,
                    pp.fechaInicio,
                    pp.fechaFin,
                    IFNULL(pp.diasTrabajados, 0) AS diasTrabajados,
                    IFNULL(pp.turno, '') AS turno,
                    IFNULL(pp.supervisor, '') AS supervisor,
                    IFNULL(pp.planificador, '') AS planificador,
                    IFNULL(pp.residente, '') AS residente,
                    IFNULL(pp.desempeno, '') AS desempeno,
                    IFNULL(pp.calificacionTecnica, '') AS calificacionTecnica,
                    IFNULL(pp.calificacionSeguridad, '') AS calificacionSeguridad,
                    IFNULL(pp.calificacionDisciplina, '') AS calificacionDisciplina,
                    IFNULL(pp.recomendado, '') AS recomendado,
                    IFNULL(pp.motivoSalida, '') AS motivoSalida,
                    IFNULL(pp.observaciones, '') AS observaciones,
                    IFNULL(pp.estado, 'ACTIVO') AS estado
                FROM ParticipacionProyecto pp
                INNER JOIN Proyecto p
                    ON pp.idProyecto = p.idProyecto
                INNER JOIN Contrato co
                    ON p.idContrato = co.idContrato
                INNER JOIN Cliente cli
                    ON co.idCliente = cli.idCliente
                INNER JOIN UnidadMinera um
                    ON p.idUnidad = um.idUnidad
                INNER JOIN Cargo ca
                    ON pp.idCargo = ca.idCargo
                INNER JOIN Especialidad e
                    ON ca.idEspecialidad = e.idEspecialidad
                WHERE pp.idColaborador = ?
                ORDER BY pp.fechaInicio DESC, pp.idParticipacion DESC
                """,
                (id_colaborador,),
            )
            return cursor.fetchall()

        finally:
            conexion.close()
