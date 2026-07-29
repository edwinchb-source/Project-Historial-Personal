from __future__ import annotations

from collections import Counter, defaultdict
from typing import Iterable

from models.conexion import Conexion
from services.availability_engine import AvailabilityEngine
from services.experience_engine import ExperienceEngine


class ConsultaOperativa:
    """Consulta consolidada del historial para apoyar decisiones operativas."""

    SEPARADOR = "\x1f"
    ORDENES = {
        "SCORE": lambda item: (
            -item["score_operativo"],
            -item["confianza"],
            -item["participaciones"],
            item["colaborador"],
        ),
        "PARTICIPACIONES": lambda item: (
            -item["participaciones"],
            -item["dias"],
            -item["score_operativo"],
            item["colaborador"],
        ),
        "DIAS": lambda item: (
            -item["dias"],
            -item["participaciones"],
            item["colaborador"],
        ),
        "DESEMPENO": lambda item: (
            -item["desempeno"],
            -item["confianza"],
            item["colaborador"],
        ),
        "NOMBRE": lambda item: item["colaborador"],
    }

    def __init__(self):
        self.bd = Conexion()
        self.experiencia = ExperienceEngine()
        self.disponibilidad = AvailabilityEngine()

    # =====================================================
    # NORMALIZACIÓN
    # =====================================================

    @staticmethod
    def _texto(valor) -> str:
        return "" if valor is None else str(valor).strip()

    @staticmethod
    def _entero(valor, predeterminado=0) -> int:
        texto = "" if valor is None else str(valor).strip()
        if texto == "":
            return predeterminado
        try:
            numero = int(float(texto))
        except (TypeError, ValueError) as error:
            raise ValueError(f"El valor '{texto}' debe ser un número entero.") from error
        return numero

    @staticmethod
    def _decimal(valor, predeterminado=0.0) -> float:
        texto = "" if valor is None else str(valor).strip().replace(",", ".")
        if texto == "":
            return predeterminado
        try:
            return float(texto)
        except (TypeError, ValueError) as error:
            raise ValueError(f"El valor '{texto}' debe ser numérico.") from error

    def _counter(self, valor) -> Counter:
        if not valor:
            return Counter()
        return Counter(
            parte.strip()
            for parte in str(valor).split(self.SEPARADOR)
            if parte and parte.strip()
        )

    @staticmethod
    def _principal(contador: Counter) -> str:
        if not contador:
            return "-"
        return contador.most_common(1)[0][0]

    @staticmethod
    def _lista_sql(cantidad: int) -> str:
        return ",".join("?" for _ in range(cantidad))

    # =====================================================
    # CATÁLOGOS PARA FILTROS
    # =====================================================

    def catalogos(self) -> dict:
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            consultas = {
                "clientes": "SELECT nombre FROM Cliente ORDER BY nombre",
                "unidades": "SELECT nombre FROM UnidadMinera ORDER BY nombre",
                "proyectos": "SELECT nombre FROM Proyecto ORDER BY nombre",
                "cargos": "SELECT nombre FROM Cargo ORDER BY nombre",
                "especialidades": "SELECT nombre FROM Especialidad ORDER BY nombre",
                "supervisores": """
                    SELECT DISTINCT TRIM(supervisor)
                    FROM ParticipacionProyecto
                    WHERE TRIM(IFNULL(supervisor, '')) <> ''
                    ORDER BY TRIM(supervisor)
                """,
            }
            salida = {}
            for clave, sql in consultas.items():
                cursor.execute(sql)
                salida[clave] = [fila[0] for fila in cursor.fetchall() if fila[0]]
            return salida
        finally:
            conexion.close()

    # =====================================================
    # BÚSQUEDA CONSOLIDADA
    # =====================================================

    def buscar(self, filtros: dict | None = None) -> list[dict]:
        filtros = dict(filtros or {})
        parametros: list = []
        condiciones_colaborador: list[str] = []
        condiciones_experiencia: list[str] = []
        condiciones_having: list[str] = []

        estado = self._texto(filtros.get("estado")).upper()
        if estado and estado != "TODOS":
            condiciones_colaborador.append("UPPER(IFNULL(c.estado, '')) = ?")
            parametros.append(estado)

        texto = self._texto(filtros.get("texto"))
        if texto:
            patron = f"%{texto}%"
            condiciones_colaborador.append(
                """
                (
                    c.dni LIKE ?
                    OR c.nombres LIKE ?
                    OR c.apellidoPaterno LIKE ?
                    OR IFNULL(c.apellidoMaterno, '') LIKE ?
                    OR EXISTS (
                        SELECT 1
                        FROM ParticipacionProyecto ppt
                        INNER JOIN Proyecto pt ON ppt.idProyecto = pt.idProyecto
                        INNER JOIN Contrato cot ON pt.idContrato = cot.idContrato
                        INNER JOIN Cliente clt ON cot.idCliente = clt.idCliente
                        INNER JOIN UnidadMinera umt ON pt.idUnidad = umt.idUnidad
                        INNER JOIN Cargo cat ON ppt.idCargo = cat.idCargo
                        INNER JOIN Especialidad et ON cat.idEspecialidad = et.idEspecialidad
                        WHERE ppt.idColaborador = c.idColaborador
                          AND (
                              pt.nombre LIKE ?
                              OR IFNULL(pt.codigoProyecto, '') LIKE ?
                              OR clt.nombre LIKE ?
                              OR umt.nombre LIKE ?
                              OR cat.nombre LIKE ?
                              OR et.nombre LIKE ?
                              OR IFNULL(ppt.supervisor, '') LIKE ?
                              OR IFNULL(ppt.observaciones, '') LIKE ?
                          )
                    )
                )
                """
            )
            parametros.extend([patron] * 12)

        mapa_experiencia = {
            "cliente": "clx.nombre",
            "unidad": "umx.nombre",
            "proyecto": "px.nombre",
            "cargo": "cax.nombre",
            "especialidad": "ex.nombre",
            "supervisor": "ppx.supervisor",
        }
        parametros_experiencia: list = []
        for clave, columna in mapa_experiencia.items():
            valor = self._texto(filtros.get(clave))
            if valor and valor.upper() != "TODOS":
                condiciones_experiencia.append(f"UPPER(IFNULL({columna}, '')) = UPPER(?)")
                parametros_experiencia.append(valor)

        if condiciones_experiencia:
            condiciones_colaborador.append(
                """
                EXISTS (
                    SELECT 1
                    FROM ParticipacionProyecto ppx
                    INNER JOIN Proyecto px ON ppx.idProyecto = px.idProyecto
                    INNER JOIN Contrato cox ON px.idContrato = cox.idContrato
                    INNER JOIN Cliente clx ON cox.idCliente = clx.idCliente
                    INNER JOIN UnidadMinera umx ON px.idUnidad = umx.idUnidad
                    INNER JOIN Cargo cax ON ppx.idCargo = cax.idCargo
                    INNER JOIN Especialidad ex ON cax.idEspecialidad = ex.idEspecialidad
                    WHERE ppx.idColaborador = c.idColaborador
                      AND """ + " AND ".join(condiciones_experiencia) + "\n                )"
            )
            parametros.extend(parametros_experiencia)

        min_participaciones = self._entero(filtros.get("min_participaciones"), 0)
        min_dias = self._entero(filtros.get("min_dias"), 0)
        min_desempeno = self._decimal(filtros.get("min_desempeno"), 0.0)

        if min_participaciones < 0 or min_dias < 0:
            raise ValueError("Los valores mínimos no pueden ser negativos.")
        if not 0 <= min_desempeno <= 20:
            raise ValueError("El desempeño mínimo debe estar entre 0 y 20.")

        if filtros.get("solo_sin_historial"):
            condiciones_having.append("COUNT(pp.idParticipacion) = 0")
        else:
            if min_participaciones:
                condiciones_having.append("COUNT(pp.idParticipacion) >= ?")
                parametros.append(min_participaciones)
            if min_dias:
                condiciones_having.append("IFNULL(SUM(pp.diasTrabajados), 0) >= ?")
                parametros.append(min_dias)
            if min_desempeno:
                condiciones_having.append(
                    "IFNULL(AVG(CASE WHEN CAST(pp.desempeno AS REAL) BETWEEN 0 AND 20 "
                    "THEN CAST(pp.desempeno AS REAL) END), 0) >= ?"
                )
                parametros.append(min_desempeno)

        where_sql = "WHERE " + " AND ".join(condiciones_colaborador) if condiciones_colaborador else ""
        having_sql = "HAVING " + " AND ".join(condiciones_having) if condiciones_having else ""

        sql = f"""
            SELECT
                c.idColaborador,
                c.dni,
                TRIM(
                    c.apellidoPaterno || ' ' ||
                    IFNULL(c.apellidoMaterno || ' ', '') ||
                    c.nombres
                ) AS colaborador,
                IFNULL(c.estado, '') AS estado,
                COUNT(pp.idParticipacion) AS participaciones,
                COUNT(DISTINCT pp.idProyecto) AS proyectos,
                IFNULL(SUM(pp.diasTrabajados), 0) AS dias,
                IFNULL(
                    ROUND(
                        AVG(
                            CASE
                                WHEN CAST(pp.desempeno AS REAL) BETWEEN 0 AND 20
                                THEN CAST(pp.desempeno AS REAL)
                            END
                        ),
                        2
                    ),
                    0
                ) AS desempeno,
                GROUP_CONCAT(ca.nombre, CHAR(31)) AS cargos,
                GROUP_CONCAT(e.nombre, CHAR(31)) AS especialidades,
                GROUP_CONCAT(cl.nombre, CHAR(31)) AS clientes,
                GROUP_CONCAT(um.nombre, CHAR(31)) AS unidades,
                GROUP_CONCAT(p.nombre, CHAR(31)) AS proyectos_historial,
                GROUP_CONCAT(pp.supervisor, CHAR(31)) AS supervisores,
                GROUP_CONCAT(
                    IFNULL(p.nombre, '') || ' ' ||
                    IFNULL(p.codigoProyecto, '') || ' ' ||
                    IFNULL(ca.nombre, '') || ' ' ||
                    IFNULL(e.nombre, '') || ' ' ||
                    IFNULL(cl.nombre, '') || ' ' ||
                    IFNULL(um.nombre, '') || ' ' ||
                    IFNULL(pp.supervisor, '') || ' ' ||
                    IFNULL(pp.observaciones, ''),
                    CHAR(31)
                ) AS texto_historial,
                MAX(pp.fechaInicio) AS ultima_fecha
            FROM Colaborador c
            LEFT JOIN ParticipacionProyecto pp
                ON pp.idColaborador = c.idColaborador
            LEFT JOIN Proyecto p
                ON pp.idProyecto = p.idProyecto
            LEFT JOIN Contrato co
                ON p.idContrato = co.idContrato
            LEFT JOIN Cliente cl
                ON co.idCliente = cl.idCliente
            LEFT JOIN UnidadMinera um
                ON p.idUnidad = um.idUnidad
            LEFT JOIN Cargo ca
                ON pp.idCargo = ca.idCargo
            LEFT JOIN Especialidad e
                ON ca.idEspecialidad = e.idEspecialidad
            {where_sql}
            GROUP BY c.idColaborador
            {having_sql}
        """

        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(sql, tuple(parametros))
            filas = cursor.fetchall()
        finally:
            conexion.close()

        resultados: list[dict] = []
        for fila in filas:
            cargos = self._counter(fila[8])
            especialidades = self._counter(fila[9])
            clientes = self._counter(fila[10])
            unidades = self._counter(fila[11])
            proyectos_historial = self._counter(fila[12])
            supervisores = self._counter(fila[13])

            candidato = {
                "id_colaborador": fila[0],
                "dni": self._texto(fila[1]),
                "nombre": self._texto(fila[2]),
                "encontrado": True,
                "fuente_categoria": "HISTORIAL",
                "participaciones": int(fila[4] or 0),
                "dias": int(fila[6] or 0),
                "desempeno": float(fila[7] or 0),
                "cargos": cargos,
                "especialidades": especialidades,
                "clientes": clientes,
                "unidades": unidades,
                "proyectos": proyectos_historial,
                "supervisores": supervisores,
                "texto_historial": self._texto(fila[14]),
                "asignaciones": [],
            }
            indicadores = self.experiencia.enriquecer(candidato)
            candidato.update(indicadores)

            resultado = {
                "id_colaborador": fila[0],
                "dni": self._texto(fila[1]),
                "colaborador": self._texto(fila[2]),
                "estado": self._texto(fila[3]),
                "categoria": indicadores["categoria"],
                "cargo_principal": self._principal(cargos),
                "especialidad_principal": self._principal(especialidades),
                "participaciones": int(fila[4] or 0),
                "proyectos": int(fila[5] or 0),
                "dias": int(fila[6] or 0),
                "desempeno": round(float(fila[7] or 0), 2),
                "score_operativo": indicadores["score_operativo"],
                "confianza": indicadores["confianza_datos"],
                "completitud": indicadores["completitud_datos"],
                "disponibilidad": "NO EVALUADA",
                "riesgo": self._riesgo_general(
                    indicadores["score_operativo"],
                    indicadores["confianza_datos"],
                ),
                "ultima_fecha": self._texto(fila[15]),
                "cargos": cargos,
                "especialidades": especialidades,
                "clientes": clientes,
                "unidades": unidades,
                "proyectos_historial": proyectos_historial,
                "supervisores": supervisores,
            }
            resultados.append(resultado)

        categoria = self._texto(filtros.get("categoria")).upper().replace("Í", "I")
        if categoria and categoria != "TODAS":
            categoria = self.experiencia.normalizar_categoria(categoria, permitir_vacio=False)
            resultados = [r for r in resultados if r["categoria"] == categoria]

        fecha_inicio = self._texto(filtros.get("fecha_inicio"))
        fecha_fin = self._texto(filtros.get("fecha_fin"))
        turno = self._texto(filtros.get("turno")) or "AMBOS"
        solo_disponibles = bool(filtros.get("solo_disponibles"))

        if fecha_inicio or fecha_fin or solo_disponibles:
            if not fecha_inicio or not fecha_fin:
                raise ValueError(
                    "Para evaluar disponibilidad debe indicar fecha de inicio y fecha de fin."
                )
            inicio, fin = self.disponibilidad.validar_periodo(fecha_inicio, fecha_fin)
            turno_normalizado = self.disponibilidad.normalizar_turno(turno)
            asignaciones = self._asignaciones_por_colaborador(
                [r["id_colaborador"] for r in resultados]
            )
            for resultado in resultados:
                conflicto = self._tiene_conflicto_seguro(
                    asignaciones.get(resultado["id_colaborador"], []),
                    inicio,
                    fin,
                    turno_normalizado,
                )
                resultado["disponibilidad"] = "CONFLICTO" if conflicto else "DISPONIBLE"
                if conflicto:
                    resultado["riesgo"] = "ALTO"
            if solo_disponibles:
                resultados = [r for r in resultados if r["disponibilidad"] == "DISPONIBLE"]

        orden = self._texto(filtros.get("orden")).upper() or "SCORE"
        clave_orden = self.ORDENES.get(orden, self.ORDENES["SCORE"])
        resultados.sort(key=clave_orden)
        return resultados

    @staticmethod
    def _riesgo_general(score: float, confianza: float) -> str:
        if score >= 70 and confianza >= 60:
            return "BAJO"
        if score >= 45 and confianza >= 35:
            return "MEDIO"
        return "ALTO"

    def _asignaciones_por_colaborador(self, ids: Iterable[int]) -> dict[int, list[dict]]:
        ids = list(ids)
        if not ids:
            return {}
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                f"""
                SELECT
                    pp.idColaborador,
                    pp.fechaInicio,
                    COALESCE(pp.fechaFin, pp.fechaInicio),
                    IFNULL(pp.turno, ''),
                    p.nombre
                FROM ParticipacionProyecto pp
                INNER JOIN Proyecto p ON pp.idProyecto = p.idProyecto
                WHERE pp.idColaborador IN ({self._lista_sql(len(ids))})
                """,
                tuple(ids),
            )
            salida: dict[int, list[dict]] = defaultdict(list)
            for fila in cursor.fetchall():
                salida[int(fila[0])].append(
                    {
                        "fecha_inicio": self._texto(fila[1]),
                        "fecha_fin": self._texto(fila[2]),
                        "turno": self._texto(fila[3]),
                        "proyecto": self._texto(fila[4]),
                    }
                )
            return salida
        finally:
            conexion.close()

    def _tiene_conflicto_seguro(
        self,
        asignaciones: list[dict],
        inicio: str,
        fin: str,
        turno: str,
    ) -> bool:
        for asignacion in asignaciones:
            try:
                inicio_asig, fin_asig = self.disponibilidad.validar_periodo(
                    asignacion["fecha_inicio"],
                    asignacion["fecha_fin"],
                )
            except ValueError:
                continue
            if not self.disponibilidad.periodos_superpuestos(
                inicio_asig,
                fin_asig,
                inicio,
                fin,
            ):
                continue
            try:
                if self.disponibilidad.turnos_conflictivos(
                    asignacion.get("turno") or "AMBOS",
                    turno,
                ):
                    return True
            except ValueError:
                # Sin turno confiable, se adopta la decisión conservadora.
                return True
        return False

    # =====================================================
    # EVIDENCIAS
    # =====================================================

    def obtener_evidencias(self, id_colaborador: int, filtros: dict | None = None) -> list[dict]:
        return self.obtener_evidencias_multiples([id_colaborador], filtros)

    def obtener_evidencias_multiples(
        self,
        ids_colaborador: Iterable[int],
        filtros: dict | None = None,
    ) -> list[dict]:
        ids = [int(valor) for valor in ids_colaborador]
        if not ids:
            return []
        filtros = dict(filtros or {})
        condiciones = [f"pp.idColaborador IN ({self._lista_sql(len(ids))})"]
        parametros: list = list(ids)

        mapa = {
            "cliente": "cl.nombre",
            "unidad": "um.nombre",
            "proyecto": "p.nombre",
            "cargo": "ca.nombre",
            "especialidad": "e.nombre",
            "supervisor": "pp.supervisor",
        }
        for clave, columna in mapa.items():
            valor = self._texto(filtros.get(clave))
            if valor and valor.upper() != "TODOS":
                condiciones.append(f"UPPER(IFNULL({columna}, '')) = UPPER(?)")
                parametros.append(valor)

        texto = self._texto(filtros.get("texto"))
        if texto:
            patron = f"%{texto}%"
            condiciones.append(
                """
                (
                    p.nombre LIKE ? OR IFNULL(p.codigoProyecto, '') LIKE ?
                    OR cl.nombre LIKE ? OR um.nombre LIKE ? OR ca.nombre LIKE ?
                    OR e.nombre LIKE ? OR IFNULL(pp.supervisor, '') LIKE ?
                    OR IFNULL(pp.observaciones, '') LIKE ?
                )
                """
            )
            parametros.extend([patron] * 8)

        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                f"""
                SELECT
                    c.idColaborador,
                    c.dni,
                    TRIM(
                        c.apellidoPaterno || ' ' ||
                        IFNULL(c.apellidoMaterno || ' ', '') ||
                        c.nombres
                    ) AS colaborador,
                    cl.nombre,
                    um.nombre,
                    co.codigo,
                    p.codigoProyecto,
                    p.nombre,
                    ca.nombre,
                    e.nombre,
                    pp.fechaInicio,
                    pp.fechaFin,
                    pp.diasTrabajados,
                    pp.turno,
                    pp.supervisor,
                    pp.desempeno,
                    pp.observaciones
                FROM ParticipacionProyecto pp
                INNER JOIN Colaborador c ON pp.idColaborador = c.idColaborador
                INNER JOIN Proyecto p ON pp.idProyecto = p.idProyecto
                INNER JOIN Contrato co ON p.idContrato = co.idContrato
                INNER JOIN Cliente cl ON co.idCliente = cl.idCliente
                INNER JOIN UnidadMinera um ON p.idUnidad = um.idUnidad
                INNER JOIN Cargo ca ON pp.idCargo = ca.idCargo
                INNER JOIN Especialidad e ON ca.idEspecialidad = e.idEspecialidad
                WHERE {' AND '.join(condiciones)}
                ORDER BY c.apellidoPaterno, c.apellidoMaterno, c.nombres,
                         pp.fechaInicio DESC, pp.idParticipacion DESC
                """,
                tuple(parametros),
            )
            columnas = (
                "id_colaborador", "dni", "colaborador", "cliente", "unidad",
                "contrato", "codigo_proyecto", "proyecto", "cargo",
                "especialidad", "fecha_inicio", "fecha_fin", "dias", "turno",
                "supervisor", "desempeno", "observaciones",
            )
            return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]
        finally:
            conexion.close()
