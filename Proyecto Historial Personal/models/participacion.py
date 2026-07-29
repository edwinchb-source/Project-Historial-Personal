from datetime import datetime

from models.conexion import Conexion


class Participacion:
    """Gestiona las participaciones de colaboradores en proyectos."""

    FORMATO_FECHA = "%Y-%m-%d"

    def __init__(self):
        self.bd = Conexion()

    # =====================================================
    # VALIDACIONES Y NORMALIZACIÓN
    # =====================================================

    def _validar_id(self, valor, nombre_campo):
        try:
            valor = int(valor)
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"{nombre_campo} debe ser un número entero válido."
            ) from error

        if valor <= 0:
            raise ValueError(
                f"{nombre_campo} debe ser mayor que cero."
            )

        return valor

    def _validar_fecha(self, fecha, nombre_campo):
        if fecha is None or str(fecha).strip() == "":
            raise ValueError(f"{nombre_campo} es obligatoria.")

        fecha = str(fecha).strip()

        try:
            datetime.strptime(fecha, self.FORMATO_FECHA)
        except ValueError as error:
            raise ValueError(
                f"{nombre_campo} debe tener el formato AAAA-MM-DD."
            ) from error

        return fecha

    def _validar_fechas(self, fecha_inicio, fecha_fin):
        fecha_inicio = self._validar_fecha(
            fecha_inicio,
            "La fecha de inicio"
        )
        fecha_fin = self._validar_fecha(
            fecha_fin,
            "La fecha fin"
        )

        if fecha_inicio > fecha_fin:
            raise ValueError(
                "La fecha de inicio no puede ser mayor que la fecha fin."
            )

        return fecha_inicio, fecha_fin

    def _validar_desempeno(self, desempeno):
        try:
            desempeno = float(desempeno)
        except (TypeError, ValueError) as error:
            raise ValueError(
                "El desempeño debe ser un valor numérico."
            ) from error

        if desempeno < 0 or desempeno > 20:
            raise ValueError(
                "El desempeño debe estar entre 0 y 20."
            )

        return desempeno

    def _validar_dias_trabajados(self, dias_trabajados):
        try:
            dias_trabajados = int(dias_trabajados)
        except (TypeError, ValueError) as error:
            raise ValueError(
                "Los días trabajados deben ser un número entero."
            ) from error

        if dias_trabajados <= 0:
            raise ValueError(
                "Los días trabajados deben ser mayores que cero."
            )

        return dias_trabajados

    def _normalizar_texto_obligatorio(self, valor, nombre_campo):
        if valor is None or str(valor).strip() == "":
            raise ValueError(f"Debe ingresar {nombre_campo}.")

        return str(valor).strip()

    def _normalizar_texto_opcional(self, valor):
        if valor is None:
            return ""

        return str(valor).strip()

    def _validar_existencia(self, tabla, columna, valor, mensaje):
        tablas_permitidas = {
            "Colaborador": "idColaborador",
            "Proyecto": "idProyecto",
            "Cargo": "idCargo",
        }

        if tabla not in tablas_permitidas or tablas_permitidas[tabla] != columna:
            raise ValueError("Validación interna de tabla no permitida.")

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                f"SELECT 1 FROM {tabla} WHERE {columna} = ? LIMIT 1",
                (valor,)
            )
            existe = cursor.fetchone() is not None
        finally:
            conexion.close()

        if not existe:
            raise ValueError(mensaje)

    def _preparar_registro(
        self,
        id_colaborador,
        id_proyecto,
        id_cargo,
        fecha_inicio,
        fecha_fin,
        dias_trabajados,
        turno,
        supervisor,
        observaciones,
        desempeno
    ):
        id_colaborador = self._validar_id(
            id_colaborador,
            "El ID del colaborador"
        )
        id_proyecto = self._validar_id(
            id_proyecto,
            "El ID del proyecto"
        )
        id_cargo = self._validar_id(
            id_cargo,
            "El ID del cargo"
        )

        fecha_inicio, fecha_fin = self._validar_fechas(
            fecha_inicio,
            fecha_fin
        )
        dias_trabajados = self._validar_dias_trabajados(
            dias_trabajados
        )
        turno = self._normalizar_texto_obligatorio(
            turno,
            "el turno"
        )
        supervisor = self._normalizar_texto_obligatorio(
            supervisor,
            "el supervisor"
        )
        observaciones = self._normalizar_texto_opcional(
            observaciones
        )
        desempeno = self._validar_desempeno(desempeno)

        self._validar_existencia(
            "Colaborador",
            "idColaborador",
            id_colaborador,
            "El colaborador seleccionado no existe."
        )
        self._validar_existencia(
            "Proyecto",
            "idProyecto",
            id_proyecto,
            "El proyecto seleccionado no existe."
        )
        self._validar_existencia(
            "Cargo",
            "idCargo",
            id_cargo,
            "El cargo seleccionado no existe."
        )

        return (
            id_colaborador,
            id_proyecto,
            id_cargo,
            fecha_inicio,
            fecha_fin,
            dias_trabajados,
            turno,
            supervisor,
            observaciones,
            desempeno,
        )

    # =====================================================
    # VALIDAR SUPERPOSICIÓN
    # =====================================================

    def validar_superposicion(
        self,
        id_colaborador,
        fecha_inicio,
        fecha_fin,
        id_participacion=None
    ):
        """Determina si el colaborador ya tiene una participación superpuesta."""

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()

            sql = """
                SELECT COUNT(*)
                FROM ParticipacionProyecto
                WHERE idColaborador = ?
                  AND fechaInicio <= ?
                  AND COALESCE(fechaFin, fechaInicio) >= ?
            """
            parametros = [
                id_colaborador,
                fecha_fin,
                fecha_inicio,
            ]

            if id_participacion is not None:
                sql += " AND idParticipacion <> ?"
                parametros.append(id_participacion)

            cursor.execute(sql, tuple(parametros))
            return cursor.fetchone()[0] > 0

        finally:
            conexion.close()

    # =====================================================
    # CRUD
    # =====================================================

    def registrar(
        self,
        id_colaborador,
        id_proyecto,
        id_cargo,
        fecha_inicio,
        fecha_fin,
        dias_trabajados,
        turno,
        supervisor,
        observaciones,
        desempeno
    ):
        """Registra una nueva experiencia laboral."""

        datos = self._preparar_registro(
            id_colaborador,
            id_proyecto,
            id_cargo,
            fecha_inicio,
            fecha_fin,
            dias_trabajados,
            turno,
            supervisor,
            observaciones,
            desempeno
        )

        if self.validar_superposicion(
            datos[0],
            datos[3],
            datos[4]
        ):
            raise ValueError(
                "El colaborador ya tiene una participación registrada "
                "en ese período."
            )

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                INSERT INTO ParticipacionProyecto
                (
                    idColaborador,
                    idProyecto,
                    idCargo,
                    fechaInicio,
                    fechaFin,
                    diasTrabajados,
                    turno,
                    supervisor,
                    observaciones,
                    desempeno
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                datos
            )
            conexion.commit()
            return cursor.lastrowid

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

    def listar(self):
        """Lista participaciones conservando el orden requerido por el controlador."""

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    idParticipacion,
                    idColaborador,
                    idProyecto,
                    idCargo,
                    fechaInicio,
                    fechaFin,
                    diasTrabajados,
                    turno,
                    supervisor,
                    observaciones,
                    desempeno
                FROM ParticipacionProyecto
                ORDER BY fechaInicio DESC, idParticipacion DESC
                """
            )
            return cursor.fetchall()

        finally:
            conexion.close()

    def buscar_por_id(self, id_participacion):
        """Busca una participación por ID con el formato usado por el controlador."""

        id_participacion = self._validar_id(
            id_participacion,
            "El ID de la participación"
        )

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    idParticipacion,
                    idColaborador,
                    idProyecto,
                    idCargo,
                    fechaInicio,
                    fechaFin,
                    diasTrabajados,
                    turno,
                    supervisor,
                    observaciones,
                    desempeno
                FROM ParticipacionProyecto
                WHERE idParticipacion = ?
                """,
                (id_participacion,)
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    def actualizar(
        self,
        id_participacion,
        id_colaborador,
        id_proyecto,
        id_cargo,
        fecha_inicio,
        fecha_fin,
        dias_trabajados,
        turno,
        supervisor,
        observaciones,
        desempeno
    ):
        """Actualiza una experiencia laboral existente."""

        id_participacion = self._validar_id(
            id_participacion,
            "El ID de la participación"
        )

        if self.buscar_por_id(id_participacion) is None:
            raise ValueError("La participación indicada no existe.")

        datos = self._preparar_registro(
            id_colaborador,
            id_proyecto,
            id_cargo,
            fecha_inicio,
            fecha_fin,
            dias_trabajados,
            turno,
            supervisor,
            observaciones,
            desempeno
        )

        if self.validar_superposicion(
            datos[0],
            datos[3],
            datos[4],
            id_participacion
        ):
            raise ValueError(
                "El colaborador ya tiene otra participación registrada "
                "en ese período."
            )

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                UPDATE ParticipacionProyecto
                SET
                    idColaborador = ?,
                    idProyecto = ?,
                    idCargo = ?,
                    fechaInicio = ?,
                    fechaFin = ?,
                    diasTrabajados = ?,
                    turno = ?,
                    supervisor = ?,
                    observaciones = ?,
                    desempeno = ?
                WHERE idParticipacion = ?
                """,
                datos + (id_participacion,)
            )

            if cursor.rowcount == 0:
                raise ValueError(
                    "No se pudo actualizar la participación."
                )

            conexion.commit()
            return True

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

    def eliminar(self, id_participacion):
        """Elimina una participación por su ID."""

        id_participacion = self._validar_id(
            id_participacion,
            "El ID de la participación"
        )

        if self.buscar_por_id(id_participacion) is None:
            raise ValueError("La participación indicada no existe.")

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()

            # El detalle técnico depende de la experiencia. Se elimina primero
            # para evitar registros huérfanos cuando SQLite no tiene activadas
            # las claves foráneas en cascada.
            cursor.execute(
                """
                DELETE FROM HistorialActividad
                WHERE idParticipacion = ?
                """,
                (id_participacion,)
            )

            cursor.execute(
                """
                DELETE FROM ParticipacionProyecto
                WHERE idParticipacion = ?
                """,
                (id_participacion,)
            )

            if cursor.rowcount == 0:
                raise ValueError(
                    "No se pudo eliminar la participación."
                )

            conexion.commit()
            return True

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

    # =====================================================
    # LISTAR / BUSCAR CON NOMBRES LEGIBLES (PARA LA GUI)
    # =====================================================

    _SELECT_DETALLADO = """
        SELECT
            pp.idParticipacion,
            pp.idColaborador,
            pp.idProyecto,
            pp.idCargo,
            c.dni AS dni,
            TRIM(
                c.apellidoPaterno || ' ' ||
                IFNULL(c.apellidoMaterno || ' ', '') ||
                c.nombres
            ) AS colaborador,
            IFNULL(p.codigoProyecto, '') || ' - ' || p.nombre AS proyecto,
            ca.nombre AS cargo,
            pp.fechaInicio,
            pp.fechaFin,
            pp.diasTrabajados,
            pp.turno,
            pp.supervisor,
            pp.observaciones,
            pp.desempeno
        FROM ParticipacionProyecto pp
        INNER JOIN Colaborador c ON pp.idColaborador = c.idColaborador
        INNER JOIN Proyecto p ON pp.idProyecto = p.idProyecto
        INNER JOIN Cargo ca ON pp.idCargo = ca.idCargo
    """

    def listar_detallado(self):
        """Como listar(), pero con nombres legibles en vez de solo IDs.

        Pensado para alimentar directamente una tabla de interfaz gráfica.
        No reemplaza a listar(); es un método adicional.
        """

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                self._SELECT_DETALLADO
                + " ORDER BY pp.fechaInicio DESC, pp.idParticipacion DESC"
            )
            return cursor.fetchall()

        finally:
            conexion.close()

    def buscar_detallado(self, texto):
        """Busca en el mismo formato de listar_detallado() por texto libre."""

        texto = self._normalizar_texto_obligatorio(
            texto,
            "un criterio de búsqueda"
        )
        patron = f"%{texto}%"

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                self._SELECT_DETALLADO
                + """
                WHERE UPPER(c.dni) LIKE UPPER(?)
                   OR UPPER(c.nombres) LIKE UPPER(?)
                   OR UPPER(c.apellidoPaterno) LIKE UPPER(?)
                   OR UPPER(IFNULL(c.apellidoMaterno, '')) LIKE UPPER(?)
                   OR UPPER(p.nombre) LIKE UPPER(?)
                   OR UPPER(IFNULL(p.codigoProyecto, '')) LIKE UPPER(?)
                   OR UPPER(ca.nombre) LIKE UPPER(?)
                   OR UPPER(IFNULL(pp.turno, '')) LIKE UPPER(?)
                   OR UPPER(IFNULL(pp.supervisor, '')) LIKE UPPER(?)
                ORDER BY pp.fechaInicio DESC, pp.idParticipacion DESC
                """,
                (patron,) * 9
            )
            return cursor.fetchall()

        finally:
            conexion.close()

    # =====================================================
    # CONSULTAS DEL COLABORADOR
    # =====================================================

    def historial(self, dni):
        """Obtiene el historial completo del colaborador por DNI.

        Mantiene exactamente las 19 columnas y posiciones consumidas por
        controllers/participaciones.py y reports/hoja_vida_pdf.py.
        """

        dni = self._normalizar_texto_obligatorio(dni, "el DNI")

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    c.dni,
                    c.nombres,
                    c.apellidoPaterno,
                    c.apellidoMaterno,
                    p.nombre AS proyecto,
                    ca.nombre AS cargo,
                    pp.fechaInicio,
                    pp.fechaFin,
                    pp.diasTrabajados,
                    pp.turno,
                    pp.supervisor,
                    pp.desempeno,
                    cli.nombre AS cliente,
                    um.nombre AS unidadMinera,
                    co.codigo AS codigoContrato,
                    co.nombre AS contrato,
                    p.codigoProyecto,
                    e.nombre AS especialidad,
                    pp.observaciones
                FROM ParticipacionProyecto pp
                INNER JOIN Colaborador c
                    ON pp.idColaborador = c.idColaborador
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
                WHERE c.dni = ?
                ORDER BY pp.fechaInicio DESC, pp.idParticipacion DESC
                """,
                (dni,)
            )
            return cursor.fetchall()

        finally:
            conexion.close()

    def resumen_colaborador(self, dni):
        """Devuelve experiencias, proyectos, clientes, días y desempeño promedio."""

        dni = self._normalizar_texto_obligatorio(dni, "el DNI")

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    COUNT(pp.idParticipacion) AS totalExperiencias,
                    COUNT(DISTINCT pp.idProyecto) AS totalProyectos,
                    COUNT(DISTINCT co.idCliente) AS totalClientes,
                    IFNULL(SUM(pp.diasTrabajados), 0) AS totalDias,
                    IFNULL(
                        ROUND(AVG(CAST(pp.desempeno AS REAL)), 2),
                        0
                    ) AS promedioDesempeno
                FROM ParticipacionProyecto pp
                INNER JOIN Colaborador c
                    ON pp.idColaborador = c.idColaborador
                INNER JOIN Proyecto p
                    ON pp.idProyecto = p.idProyecto
                INNER JOIN Contrato co
                    ON p.idContrato = co.idContrato
                WHERE c.dni = ?
                """,
                (dni,)
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    def perfil_colaborador(self, dni):
        """Perfil resumido pensado para apoyar la asignación rápida de
        personal (p. ej. armar una cuadrilla para una PDP): además de
        los totales, indica el cargo y la especialidad en que el
        colaborador tiene más experiencia, y su última experiencia
        registrada. No reemplaza a resumen_colaborador(); es un método
        adicional con otro propósito.
        """

        dni = self._normalizar_texto_obligatorio(dni, "el DNI")

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()

            cursor.execute(
                """
                SELECT
                    c.dni,
                    TRIM(
                        c.nombres || ' ' ||
                        c.apellidoPaterno || ' ' ||
                        IFNULL(c.apellidoMaterno, '')
                    ) AS colaborador,
                    COUNT(pp.idParticipacion) AS totalExperiencias,
                    IFNULL(SUM(pp.diasTrabajados), 0) AS totalDias,
                    IFNULL(
                        ROUND(AVG(CAST(pp.desempeno AS REAL)), 2),
                        0
                    ) AS desempenoPromedio
                FROM Colaborador c
                LEFT JOIN ParticipacionProyecto pp
                    ON pp.idColaborador = c.idColaborador
                WHERE c.dni = ?
                GROUP BY c.idColaborador
                """,
                (dni,)
            )

            base = cursor.fetchone()

            if base is None:
                return None

            cursor.execute(
                """
                SELECT
                    ca.nombre,
                    COUNT(*) AS veces
                FROM ParticipacionProyecto pp
                INNER JOIN Colaborador c
                    ON pp.idColaborador = c.idColaborador
                INNER JOIN Cargo ca
                    ON pp.idCargo = ca.idCargo
                WHERE c.dni = ?
                GROUP BY ca.idCargo
                ORDER BY veces DESC, ca.nombre
                LIMIT 1
                """,
                (dni,)
            )

            cargo_principal = cursor.fetchone()

            cursor.execute(
                """
                SELECT
                    e.nombre,
                    COUNT(*) AS veces
                FROM ParticipacionProyecto pp
                INNER JOIN Colaborador c
                    ON pp.idColaborador = c.idColaborador
                INNER JOIN Cargo ca
                    ON pp.idCargo = ca.idCargo
                INNER JOIN Especialidad e
                    ON ca.idEspecialidad = e.idEspecialidad
                WHERE c.dni = ?
                GROUP BY e.idEspecialidad
                ORDER BY veces DESC, e.nombre
                LIMIT 1
                """,
                (dni,)
            )

            especialidad_principal = cursor.fetchone()

            cursor.execute(
                """
                SELECT
                    p.nombre,
                    cli.nombre,
                    pp.supervisor,
                    pp.fechaFin,
                    pp.fechaInicio
                FROM ParticipacionProyecto pp
                INNER JOIN Colaborador c
                    ON pp.idColaborador = c.idColaborador
                INNER JOIN Proyecto p
                    ON pp.idProyecto = p.idProyecto
                INNER JOIN Contrato co
                    ON p.idContrato = co.idContrato
                INNER JOIN Cliente cli
                    ON co.idCliente = cli.idCliente
                WHERE c.dni = ?
                ORDER BY
                    IFNULL(pp.fechaFin, pp.fechaInicio) DESC
                LIMIT 1
                """,
                (dni,)
            )

            ultima = cursor.fetchone()

            return {
                "dni": base[0],
                "colaborador": base[1],
                "total_experiencias": base[2],
                "total_dias": base[3],
                "desempeno_promedio": base[4],
                "cargo_principal": (
                    cargo_principal[0] if cargo_principal else "-"
                ),
                "especialidad_principal": (
                    especialidad_principal[0]
                    if especialidad_principal else "-"
                ),
                "ultimo_proyecto": ultima[0] if ultima else "-",
                "ultimo_cliente": ultima[1] if ultima else "-",
                "ultimo_supervisor": ultima[2] if ultima else "-",
                "ultima_fecha": (
                    (ultima[3] or ultima[4]) if ultima else "-"
                ),
            }

        finally:
            conexion.close()

    # =====================================================
    # INDICADORES
    # =====================================================

    def total_participaciones(self):
        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM ParticipacionProyecto"
            )
            return cursor.fetchone()[0]

        finally:
            conexion.close()

    def promedio_desempeno(self):
        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT AVG(CAST(desempeno AS REAL))
                FROM ParticipacionProyecto
                WHERE desempeno IS NOT NULL
                  AND TRIM(desempeno) <> ''
                """
            )
            promedio = cursor.fetchone()[0]
            return round(promedio, 2) if promedio is not None else 0

        finally:
            conexion.close()

    def colaborador_mas_participaciones(self):
        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    c.dni,
                    TRIM(
                        c.nombres || ' ' ||
                        c.apellidoPaterno || ' ' ||
                        IFNULL(c.apellidoMaterno, '')
                    ) AS colaborador,
                    COUNT(pp.idParticipacion) AS totalParticipaciones,
                    IFNULL(SUM(pp.diasTrabajados), 0) AS totalDias
                FROM ParticipacionProyecto pp
                INNER JOIN Colaborador c
                    ON pp.idColaborador = c.idColaborador
                GROUP BY
                    c.idColaborador,
                    c.dni,
                    c.nombres,
                    c.apellidoPaterno,
                    c.apellidoMaterno
                ORDER BY
                    totalParticipaciones DESC,
                    totalDias DESC,
                    c.apellidoPaterno,
                    c.apellidoMaterno,
                    c.nombres
                LIMIT 1
                """
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    def proyecto_mas_participaciones(self):
        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    p.codigoProyecto,
                    p.nombre,
                    cli.nombre,
                    COUNT(pp.idParticipacion) AS totalParticipaciones,
                    IFNULL(SUM(pp.diasTrabajados), 0) AS totalDias
                FROM ParticipacionProyecto pp
                INNER JOIN Proyecto p
                    ON pp.idProyecto = p.idProyecto
                INNER JOIN Contrato co
                    ON p.idContrato = co.idContrato
                INNER JOIN Cliente cli
                    ON co.idCliente = cli.idCliente
                GROUP BY
                    p.idProyecto,
                    p.codigoProyecto,
                    p.nombre,
                    cli.nombre
                ORDER BY
                    totalParticipaciones DESC,
                    totalDias DESC,
                    p.nombre
                LIMIT 1
                """
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    # =====================================================
    # REPORTES
    # =====================================================

    def reporte_general(self):
        """Devuelve las 10 columnas requeridas por reports/pdf.py."""

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT
                    c.dni,
                    TRIM(
                        c.nombres || ' ' ||
                        c.apellidoPaterno || ' ' ||
                        IFNULL(c.apellidoMaterno, '')
                    ) AS colaborador,
                    cli.nombre AS cliente,
                    p.nombre AS proyecto,
                    ca.nombre AS cargo,
                    pp.fechaInicio,
                    pp.fechaFin,
                    pp.diasTrabajados,
                    pp.supervisor,
                    pp.desempeno
                FROM ParticipacionProyecto pp
                INNER JOIN Colaborador c
                    ON pp.idColaborador = c.idColaborador
                INNER JOIN Proyecto p
                    ON pp.idProyecto = p.idProyecto
                INNER JOIN Contrato co
                    ON p.idContrato = co.idContrato
                INNER JOIN Cliente cli
                    ON co.idCliente = cli.idCliente
                INNER JOIN Cargo ca
                    ON pp.idCargo = ca.idCargo
                ORDER BY
                    c.apellidoPaterno,
                    c.apellidoMaterno,
                    c.nombres,
                    pp.fechaInicio DESC
                """
            )
            return cursor.fetchall()

        finally:
            conexion.close()

    # =====================================================
    # BÚSQUEDAS AVANZADAS
    # =====================================================

    def _buscar_experiencias(self, condicion, parametros):
        """Ejecuta búsquedas con el formato de 10 columnas del controlador."""

        condiciones_permitidas = {
            "cliente": "UPPER(cli.nombre) LIKE UPPER(?)",
            "proyecto": (
                "(UPPER(p.nombre) LIKE UPPER(?) "
                "OR UPPER(IFNULL(p.codigoProyecto, '')) LIKE UPPER(?))"
            ),
            "cargo": (
                "(UPPER(ca.nombre) LIKE UPPER(?) "
                "OR UPPER(ca.codigo) LIKE UPPER(?))"
            ),
            "supervisor": "UPPER(IFNULL(pp.supervisor, '')) LIKE UPPER(?)",
        }

        if condicion not in condiciones_permitidas:
            raise ValueError("Criterio de búsqueda no permitido.")

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            sql = f"""
                SELECT
                    c.dni,
                    TRIM(
                        c.nombres || ' ' ||
                        c.apellidoPaterno || ' ' ||
                        IFNULL(c.apellidoMaterno, '')
                    ) AS colaborador,
                    cli.nombre AS cliente,
                    p.nombre AS proyecto,
                    ca.nombre AS cargo,
                    pp.fechaInicio,
                    pp.fechaFin,
                    pp.diasTrabajados,
                    pp.supervisor,
                    pp.desempeno
                FROM ParticipacionProyecto pp
                INNER JOIN Colaborador c
                    ON pp.idColaborador = c.idColaborador
                INNER JOIN Proyecto p
                    ON pp.idProyecto = p.idProyecto
                INNER JOIN Contrato co
                    ON p.idContrato = co.idContrato
                INNER JOIN Cliente cli
                    ON co.idCliente = cli.idCliente
                INNER JOIN Cargo ca
                    ON pp.idCargo = ca.idCargo
                WHERE {condiciones_permitidas[condicion]}
                ORDER BY
                    cli.nombre,
                    p.nombre,
                    c.apellidoPaterno,
                    c.apellidoMaterno,
                    c.nombres,
                    pp.fechaInicio DESC
            """
            cursor.execute(sql, parametros)
            return cursor.fetchall()

        finally:
            conexion.close()

    def buscar_cliente(self, cliente):
        criterio = self._normalizar_texto_obligatorio(
            cliente,
            "un criterio de cliente"
        )
        patron = f"%{criterio}%"
        return self._buscar_experiencias("cliente", (patron,))

    def buscar_proyecto(self, proyecto):
        criterio = self._normalizar_texto_obligatorio(
            proyecto,
            "un criterio de proyecto"
        )
        patron = f"%{criterio}%"
        return self._buscar_experiencias(
            "proyecto",
            (patron, patron)
        )

    def buscar_cargo(self, cargo):
        criterio = self._normalizar_texto_obligatorio(
            cargo,
            "un criterio de cargo"
        )
        patron = f"%{criterio}%"
        return self._buscar_experiencias(
            "cargo",
            (patron, patron)
        )

    def buscar_supervisor(self, supervisor):
        criterio = self._normalizar_texto_obligatorio(
            supervisor,
            "un criterio de supervisor"
        )
        patron = f"%{criterio}%"
        return self._buscar_experiencias(
            "supervisor",
            (patron,)
        )
