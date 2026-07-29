import sqlite3
from collections import Counter

from models.calidad_datos import CalidadDatos
from models.conexion import Conexion


class Dashboard:
    """Resumen ejecutivo del estado operativo e histórico de la base."""

    def __init__(self):
        self.bd = Conexion()

    # =====================================================
    # API PÚBLICA
    # =====================================================

    def resumen_general(self):
        conexion = self.bd.conectar()
        conexion.row_factory = sqlite3.Row
        try:
            colaboradores = self._contar_estado(conexion, "Colaborador", "ACTIVO")
            clientes = self._contar_estado(conexion, "Cliente", "ACTIVO")
            unidades = self._contar_estado(conexion, "UnidadMinera", "ACTIVO")
            contratos = self._contar_estado(conexion, "Contrato", "ACTIVO")
            especialidades = self._contar_estado(conexion, "Especialidad", "ACTIVO")
            cargos = self._contar_estado(conexion, "Cargo", "ACTIVO")
            proyectos = self._contar_proyectos_activos(conexion)
            experiencias = self._contar(conexion, "ParticipacionProyecto")

            con_historial = self._escalar(
                conexion,
                """
                SELECT COUNT(DISTINCT c.idColaborador)
                FROM Colaborador c
                INNER JOIN ParticipacionProyecto p
                    ON p.idColaborador = c.idColaborador
                WHERE UPPER(COALESCE(c.estado, 'ACTIVO')) = 'ACTIVO'
                """,
            )
            sin_historial = max(colaboradores - con_historial, 0)
            cobertura = round((con_historial / colaboradores * 100), 1) if colaboradores else 0.0

            promedio_desempeno = self._promedio_desempeno(conexion)
            promedio_participaciones = round(experiencias / colaboradores, 2) if colaboradores else 0.0

            return {
                "colaboradores": colaboradores,
                "clientes": clientes,
                "unidades": unidades,
                "contratos": contratos,
                "especialidades": especialidades,
                "cargos": cargos,
                "proyectos": proyectos,
                "experiencias": experiencias,
                "con_historial": con_historial,
                "sin_historial": sin_historial,
                "cobertura_historial": cobertura,
                "promedio_desempeno": promedio_desempeno,
                "promedio_participaciones": promedio_participaciones,
            }
        finally:
            conexion.close()

    def obtener_dashboard_ejecutivo(self):
        resumen = self.resumen_general()
        resultado_calidad = self._analizar_calidad_seguro()
        calidad = resultado_calidad["resumen"]
        return {
            "resumen": {
                **resumen,
                "calidad_general": float(calidad.get("calidad_general", 0)),
                "criticos": int(calidad.get("criticos", 0)),
                "advertencias": int(calidad.get("advertencias", 0)),
                "informativos": int(calidad.get("informativos", 0)),
            },
            "categorias": self.distribucion_categorias(),
            "top_clientes": self.top_clientes(),
            "top_especialidades": self.top_especialidades(),
            "alertas_calidad": self._alertas_desde_resultado(resultado_calidad),
        }

    def top_colaboradores(self):
        conexion = self.bd.conectar()
        try:
            filas = conexion.execute(
                """
                SELECT
                    TRIM(COALESCE(c.apellidoPaterno, '') || ' ' ||
                         COALESCE(c.apellidoMaterno, '') || ' ' ||
                         COALESCE(c.nombres, '')) AS colaborador,
                    COUNT(p.idParticipacion) AS participaciones,
                    ROUND(AVG(
                        CASE
                            WHEN TRIM(COALESCE(p.desempeno, '')) = '' THEN NULL
                            ELSE CAST(REPLACE(p.desempeno, ',', '.') AS REAL)
                        END
                    ), 2) AS desempeno
                FROM Colaborador c
                LEFT JOIN ParticipacionProyecto p
                    ON p.idColaborador = c.idColaborador
                WHERE UPPER(COALESCE(c.estado, 'ACTIVO')) = 'ACTIVO'
                GROUP BY c.idColaborador
                HAVING COUNT(p.idParticipacion) > 0
                ORDER BY participaciones DESC, desempeno DESC
                LIMIT 5
                """
            ).fetchall()
            return [
                {
                    "nombre": fila[0] or "Sin nombre",
                    "participaciones": int(fila[1] or 0),
                    "desempeno": round(float(fila[2] or 0), 2),
                }
                for fila in filas
            ]
        finally:
            conexion.close()

    def top_clientes(self):
        conexion = self.bd.conectar()
        try:
            filas = conexion.execute(
                """
                SELECT
                    cli.nombre,
                    COUNT(DISTINCT p.idColaborador) AS colaboradores,
                    COUNT(p.idParticipacion) AS experiencias
                FROM ParticipacionProyecto p
                INNER JOIN Proyecto pro ON pro.idProyecto = p.idProyecto
                INNER JOIN Contrato con ON con.idContrato = pro.idContrato
                INNER JOIN Cliente cli ON cli.idCliente = con.idCliente
                GROUP BY cli.idCliente, cli.nombre
                ORDER BY colaboradores DESC, experiencias DESC, cli.nombre
                LIMIT 6
                """
            ).fetchall()
            return [
                {
                    "nombre": fila[0] or "Sin nombre",
                    "colaboradores": int(fila[1] or 0),
                    "experiencias": int(fila[2] or 0),
                }
                for fila in filas
            ]
        except sqlite3.Error:
            return []
        finally:
            conexion.close()

    def top_especialidades(self):
        conexion = self.bd.conectar()
        try:
            filas = conexion.execute(
                """
                SELECT
                    e.nombre,
                    COUNT(DISTINCT p.idColaborador) AS colaboradores,
                    COUNT(p.idParticipacion) AS experiencias
                FROM ParticipacionProyecto p
                INNER JOIN Cargo c ON c.idCargo = p.idCargo
                INNER JOIN Especialidad e ON e.idEspecialidad = c.idEspecialidad
                GROUP BY e.idEspecialidad, e.nombre
                ORDER BY experiencias DESC, colaboradores DESC, e.nombre
                LIMIT 6
                """
            ).fetchall()
            return [
                {
                    "nombre": fila[0] or "Sin nombre",
                    "colaboradores": int(fila[1] or 0),
                    "experiencias": int(fila[2] or 0),
                }
                for fila in filas
            ]
        except sqlite3.Error:
            return []
        finally:
            conexion.close()

    def distribucion_categorias(self):
        conexion = self.bd.conectar()
        try:
            filas = conexion.execute(
                """
                SELECT
                    c.idColaborador,
                    COUNT(p.idParticipacion) AS participaciones
                FROM Colaborador c
                LEFT JOIN ParticipacionProyecto p
                    ON p.idColaborador = c.idColaborador
                WHERE UPPER(COALESCE(c.estado, 'ACTIVO')) = 'ACTIVO'
                GROUP BY c.idColaborador
                """
            ).fetchall()
        finally:
            conexion.close()

        conteo = Counter({"LÍDER": 0, "T1": 0, "T2": 0, "T3": 0, "T4": 0})
        for _, participaciones in filas:
            total = int(participaciones or 0)
            if total >= 10:
                nivel = "LÍDER"
            elif total >= 7:
                nivel = "T1"
            elif total >= 4:
                nivel = "T2"
            elif total >= 2:
                nivel = "T3"
            else:
                nivel = "T4"
            conteo[nivel] += 1

        total = sum(conteo.values())
        return [
            {
                "categoria": categoria,
                "cantidad": conteo[categoria],
                "porcentaje": round(conteo[categoria] / total * 100, 1) if total else 0.0,
            }
            for categoria in ("LÍDER", "T1", "T2", "T3", "T4")
        ]

    def alertas_calidad(self):
        return self._alertas_desde_resultado(self._analizar_calidad_seguro())

    @staticmethod
    def _alertas_desde_resultado(resultado):
        modulos = resultado.get("resumen", {}).get("modulos", {})
        alertas = []
        for modulo, datos in modulos.items():
            if datos.get("total", 0) == 0:
                continue
            alertas.append(
                {
                    "modulo": modulo,
                    "calidad": float(datos.get("calidad", 100)),
                    "criticos": int(datos.get("CRÍTICO", 0)),
                    "advertencias": int(datos.get("ADVERTENCIA", 0)),
                }
            )
        alertas.sort(
            key=lambda item: (item["calidad"], -item["criticos"], item["modulo"])
        )
        return alertas[:6]

    # =====================================================
    # AYUDANTES
    # =====================================================

    def _analizar_calidad_seguro(self):
        try:
            return CalidadDatos().analizar()
        except Exception:
            return {
                "resumen": {
                    "calidad_general": 0.0,
                    "criticos": 0,
                    "advertencias": 0,
                    "informativos": 0,
                    "modulos": {},
                },
                "observaciones": [],
                "conteos": {},
            }

    @staticmethod
    def _escalar(conexion, sql, parametros=()):
        try:
            fila = conexion.execute(sql, parametros).fetchone()
            return int(fila[0] or 0) if fila else 0
        except sqlite3.Error:
            return 0

    def _contar(self, conexion, tabla):
        return self._escalar(conexion, f'SELECT COUNT(*) FROM "{tabla}"')

    def _contar_estado(self, conexion, tabla, estado):
        try:
            return self._escalar(
                conexion,
                f'SELECT COUNT(*) FROM "{tabla}" WHERE UPPER(COALESCE(estado, ?)) = ?',
                (estado, estado),
            )
        except sqlite3.Error:
            return self._contar(conexion, tabla)

    def _contar_proyectos_activos(self, conexion):
        return self._escalar(
            conexion,
            """
            SELECT COUNT(*)
            FROM Proyecto
            WHERE UPPER(COALESCE(estado, 'PLANIFICADO')) IN ('ACTIVO', 'PLANIFICADO')
            """,
        )

    def _promedio_desempeno(self, conexion):
        try:
            filas = conexion.execute(
                "SELECT desempeno FROM ParticipacionProyecto"
            ).fetchall()
            valores = []
            for fila in filas:
                texto = "" if fila[0] is None else str(fila[0]).strip().replace(",", ".")
                try:
                    numero = float(texto)
                except (TypeError, ValueError):
                    continue
                if 0 <= numero <= 20:
                    valores.append(numero)
            return round(sum(valores) / len(valores), 2) if valores else 0.0
        except sqlite3.Error:
            return 0.0
