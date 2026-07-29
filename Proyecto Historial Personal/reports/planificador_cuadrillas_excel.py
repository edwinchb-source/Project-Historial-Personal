from __future__ import annotations

from collections import Counter
from pathlib import Path
import sqlite3
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from models.conexion import Conexion


class ReportePlanificadorCuadrillasExcel:

    AZUL = "0B3A63"
    AZUL_CLARO = "DDEBF7"
    VERDE = "E8F5E9"
    ROJO = "FDECEC"
    AMARILLO = "FFF8E1"
    BLANCO = "FFFFFF"

    def __init__(self):
        self.bd = Conexion()
        self._nombres_bd = {}

    @staticmethod
    def _texto(valor):
        return "" if valor is None else str(valor).strip()

    @classmethod
    def _normalizar_dni(cls, valor):
        texto = cls._texto(valor)
        if texto.endswith(".0"):
            texto = texto[:-2]
        digitos = re.sub(r"\D", "", texto)
        if 1 <= len(digitos) <= 8:
            return digitos.zfill(8)
        return digitos

    def _cargar_nombres_bd(self):
        """Carga nombres oficiales en formato apellidos y nombres."""
        self._nombres_bd = {}
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            try:
                cursor.execute(
                    """
                    SELECT dni, nombres, apellidoPaterno, apellidoMaterno
                    FROM Colaborador
                    """
                )
            except sqlite3.OperationalError as error:
                # Los paquetes de código limpio no incluyen una base semilla.
                # La exportación debe seguir funcionando con los nombres del plan.
                if "no such table" in str(error).lower():
                    return
                raise
            for dni, nombres, paterno, materno in cursor.fetchall():
                dni_normalizado = self._normalizar_dni(dni)
                if len(dni_normalizado) != 8:
                    continue
                nombre = " ".join(
                    parte
                    for parte in (
                        self._texto(paterno),
                        self._texto(materno),
                        self._texto(nombres),
                    )
                    if parte
                )
                if nombre:
                    self._nombres_bd[dni_normalizado] = nombre
        finally:
            conexion.close()

    def _nombre_exportacion(self, dni, nombre_actual):
        dni_normalizado = self._normalizar_dni(dni)
        nombre_bd = self._nombres_bd.get(dni_normalizado)
        if nombre_bd:
            return nombre_bd

        actual = self._texto(nombre_actual)
        es_placeholder = bool(
            re.fullmatch(
                r"(?:NO\s+REGISTRADO\s*-\s*)?DNI\s*\d+",
                actual,
                flags=re.IGNORECASE,
            )
        )
        if actual and not es_placeholder:
            return actual
        return f"NO REGISTRADO - DNI {dni_normalizado or self._texto(dni)}"

    def exportar(self, ruta, plan):
        ruta = Path(ruta).expanduser().resolve()
        ruta.parent.mkdir(parents=True, exist_ok=True)

        self._cargar_nombres_bd()

        libro = Workbook()
        libro.remove(libro.active)

        actividades = plan.get("actividades", [])
        candidatos = plan.get("candidatos", [])
        asignaciones = plan.get("asignaciones", [])
        vacantes = plan.get("vacantes", [])
        resumen = plan.get("resumen", {})

        self._hoja_resumen(libro, plan, resumen)
        self._hoja_distribucion_actividad(libro, asignaciones)
        self._hoja_distribucion_colaborador(libro, asignaciones)
        self._hoja_vacantes(libro, vacantes)
        self._hoja_no_asignados(libro, resumen.get("no_asignados", []))
        self._hoja_observaciones(libro, asignaciones, vacantes)
        self._hoja_bolsa(libro, candidatos)
        self._hoja_parametros(libro, plan, actividades)

        libro.save(ruta)
        return str(ruta)

    def _encabezado(self, hoja, encabezados):
        hoja.append(encabezados)
        for celda in hoja[1]:
            celda.fill = PatternFill("solid", fgColor=self.AZUL)
            celda.font = Font(color=self.BLANCO, bold=True)
            celda.alignment = Alignment(horizontal="center", vertical="center")
        hoja.freeze_panes = "A2"
        hoja.auto_filter.ref = f"A1:{get_column_letter(len(encabezados))}1"
        hoja.sheet_view.showGridLines = False

    def _ajustar(self, hoja, anchos):
        for indice, ancho in enumerate(anchos, start=1):
            hoja.column_dimensions[get_column_letter(indice)].width = ancho
        for fila in hoja.iter_rows(min_row=2):
            for celda in fila:
                celda.alignment = Alignment(vertical="top", wrap_text=True)

    def _hoja_resumen(self, libro, plan, resumen):
        hoja = libro.create_sheet("Resumen")
        hoja.sheet_view.showGridLines = False
        hoja.append(["Plan de cuadrillas", plan.get("nombre_plan", "")])
        hoja.append(["Descripción", plan.get("descripcion_plan", "")])
        hoja.append([])
        hoja.append(["Indicador", "Valor"])
        indicadores = [
            ("Actividades", resumen.get("total_actividades", 0)),
            ("Puestos requeridos", resumen.get("total_requeridos", 0)),
            ("Asignaciones", resumen.get("total_asignaciones", 0)),
            ("Vacantes", resumen.get("total_vacantes", 0)),
            ("Candidatos en bolsa", resumen.get("candidatos_bolsa", 0)),
            ("Candidatos no asignados", resumen.get("candidatos_no_asignados", 0)),
        ]
        for item in indicadores:
            hoja.append(item)

        hoja.append([])
        hoja.append(
            [
                "Código",
                "Actividad",
                "Requeridos",
                "Asignados",
                "Vacantes",
                "Desempeño promedio",
                "Composición",
            ]
        )
        fila_encabezado = hoja.max_row
        for celda in hoja[fila_encabezado]:
            celda.fill = PatternFill("solid", fgColor=self.AZUL)
            celda.font = Font(color=self.BLANCO, bold=True)
        for actividad in resumen.get("actividades", []):
            composicion = ", ".join(
                f"{k}: {v}" for k, v in actividad.get("categorias", {}).items()
            )
            hoja.append(
                [
                    actividad.get("codigo"),
                    actividad.get("actividad"),
                    actividad.get("requeridos"),
                    actividad.get("asignados"),
                    actividad.get("vacantes"),
                    actividad.get("promedio_desempeno"),
                    composicion,
                ]
            )
        self._ajustar(hoja, [22, 45, 14, 14, 12, 22, 35])

    def _hoja_distribucion_actividad(self, libro, asignaciones):
        hoja = libro.create_sheet("Distribución por actividad")
        encabezados = [
            "Código actividad", "Actividad", "Inicio", "Fin", "Turno",
            "Cargo requerido", "Especialidad", "Nivel mínimo", "DNI",
            "Colaborador", "Categoría", "Participaciones", "Días",
            "Desempeño", "Score operativo", "Compatibilidad", "Confianza",
            "Riesgo", "Completitud", "Bloqueado", "Manual", "Motivo",
        ]
        self._encabezado(hoja, encabezados)
        for a in sorted(
            asignaciones,
            key=lambda x: (x.get("fecha_inicio", ""), x.get("actividad_codigo", ""), x.get("cargo_requerido", "")),
        ):
            hoja.append(
                [
                    a.get("actividad_codigo"), a.get("actividad_nombre"),
                    a.get("fecha_inicio"), a.get("fecha_fin"), a.get("turno"),
                    a.get("cargo_requerido"), a.get("especialidad_requerida"),
                    a.get("nivel_minimo"), a.get("dni"),
                    self._nombre_exportacion(a.get("dni"), a.get("colaborador")),
                    a.get("categoria"), a.get("participaciones"), a.get("dias"),
                    a.get("desempeno"), a.get("score_operativo"),
                    a.get("compatibilidad", a.get("puntaje")),
                    a.get("confianza"), a.get("riesgo"),
                    a.get("completitud_datos"),
                    "SÍ" if a.get("bloqueado") else "NO",
                    "SÍ" if a.get("manual") else "NO",
                    a.get("observacion"),
                ]
            )
        self._ajustar(
            hoja,
            [18, 40, 13, 13, 12, 28, 24, 14, 13, 36, 12, 16, 12, 14,
             14, 15, 13, 12, 14, 12, 10, 70],
        )

    def _hoja_distribucion_colaborador(self, libro, asignaciones):
        hoja = libro.create_sheet("Distribución por colaborador")
        encabezados = [
            "DNI", "Colaborador", "Categoría", "Actividad", "Inicio", "Fin",
            "Turno", "Cargo", "Compatibilidad", "Confianza", "Riesgo",
            "Bloqueado",
        ]
        self._encabezado(hoja, encabezados)
        for a in sorted(
            asignaciones,
            key=lambda x: (
                self._nombre_exportacion(x.get("dni"), x.get("colaborador")),
                x.get("fecha_inicio", ""),
            ),
        ):
            hoja.append(
                [
                    a.get("dni"),
                    self._nombre_exportacion(a.get("dni"), a.get("colaborador")),
                    a.get("categoria"),
                    a.get("actividad_nombre"), a.get("fecha_inicio"), a.get("fecha_fin"),
                    a.get("turno"), a.get("cargo_requerido"),
                    a.get("compatibilidad", a.get("puntaje")),
                    a.get("confianza"), a.get("riesgo"),
                    "SÍ" if a.get("bloqueado") else "NO",
                ]
            )
        self._ajustar(
            hoja,
            [13, 38, 12, 42, 13, 13, 12, 28, 15, 13, 12, 12],
        )

    def _hoja_vacantes(self, libro, vacantes):
        hoja = libro.create_sheet("Vacantes")
        encabezados = [
            "Código actividad", "Actividad", "Inicio", "Fin", "Turno",
            "Cargo", "Especialidad", "Nivel mínimo", "Motivo",
        ]
        self._encabezado(hoja, encabezados)
        for v in vacantes:
            hoja.append(
                [
                    v.get("actividad_codigo"), v.get("actividad_nombre"),
                    v.get("fecha_inicio"), v.get("fecha_fin"), v.get("turno"),
                    v.get("cargo_requerido"), v.get("especialidad_requerida"),
                    v.get("nivel_minimo"), v.get("motivo"),
                ]
            )
        self._ajustar(hoja, [18, 42, 13, 13, 12, 28, 24, 14, 60])

    def _hoja_no_asignados(self, libro, candidatos):
        hoja = libro.create_sheet("Personal no asignado")
        encabezados = [
            "DNI", "Colaborador", "Categoría", "Cargo Excel", "Especialidad Excel",
            "Participaciones", "Días", "Desempeño", "Encontrado en base", "Observación",
        ]
        self._encabezado(hoja, encabezados)
        for c in candidatos:
            hoja.append(
                [
                    c.get("dni"),
                    self._nombre_exportacion(c.get("dni"), c.get("nombre")),
                    c.get("categoria"),
                    c.get("cargo_excel"), c.get("especialidad_excel"),
                    c.get("participaciones"), c.get("dias"), c.get("desempeno"),
                    "SÍ" if c.get("encontrado") else "NO",
                    c.get("observacion_excel"),
                ]
            )
        self._ajustar(hoja, [13, 38, 12, 28, 25, 16, 12, 14, 18, 55])

    def _hoja_observaciones(self, libro, asignaciones, vacantes):
        hoja = libro.create_sheet("Conflictos y observaciones")
        encabezados = ["Tipo", "Actividad", "DNI", "Colaborador", "Detalle"]
        self._encabezado(hoja, encabezados)
        for a in asignaciones:
            if a.get("observacion"):
                hoja.append(
                    [
                        "ASIGNACIÓN",
                        a.get("actividad_nombre"),
                        a.get("dni"),
                        self._nombre_exportacion(a.get("dni"), a.get("colaborador")),
                        a.get("observacion"),
                    ]
                )
        for v in vacantes:
            hoja.append(["VACANTE", v.get("actividad_nombre"), "", "", v.get("motivo")])
        self._ajustar(hoja, [18, 42, 13, 38, 80])

    def _hoja_bolsa(self, libro, candidatos):
        hoja = libro.create_sheet("Bolsa de candidatos")
        encabezados = [
            "DNI", "Colaborador", "Categoría final", "Fuente categoría",
            "Categoría automática", "Cargo Excel", "Especialidad Excel",
            "Participaciones", "Días", "Desempeño", "Score operativo",
            "Confianza de datos", "Completitud", "Estado BD", "Encontrado",
            "Observación Excel",
        ]
        self._encabezado(hoja, encabezados)
        for c in candidatos:
            hoja.append(
                [
                    c.get("dni"),
                    self._nombre_exportacion(c.get("dni"), c.get("nombre")),
                    c.get("categoria"),
                    c.get("fuente_categoria"), c.get("categoria_auto"),
                    c.get("cargo_excel"), c.get("especialidad_excel"),
                    c.get("participaciones"), c.get("dias"), c.get("desempeno"),
                    c.get("score_operativo"), c.get("confianza_datos"),
                    c.get("completitud_datos"), c.get("estado_bd"),
                    "SÍ" if c.get("encontrado") else "NO",
                    c.get("observacion_excel"),
                ]
            )
        self._ajustar(
            hoja,
            [13, 38, 15, 18, 18, 28, 25, 16, 12, 14, 15, 18, 15, 15, 13, 55],
        )

    def _hoja_parametros(self, libro, plan, actividades):
        hoja = libro.create_sheet("Parámetros utilizados")
        hoja.sheet_view.showGridLines = False
        hoja.append(["Parámetro", "Valor"])
        for celda in hoja[1]:
            celda.fill = PatternFill("solid", fgColor=self.AZUL)
            celda.font = Font(color=self.BLANCO, bold=True)
        hoja.append(["Nombre del plan", plan.get("nombre_plan", "")])
        hoja.append(["Descripción", plan.get("descripcion_plan", "")])
        hoja.append(["Regla de conflicto", "Fechas superpuestas y turno coincidente/AMBOS"])
        hoja.append(["Categorías", "LÍDER > T1 > T2 > T3 > T4"])
        hoja.append(["Clasificación automática", "LÍDER >=10; T1 7-9; T2 4-6; T3 2-3; T4 0-1 participaciones"])
        hoja.append(["Persistencia", "Plan temporal; no registra experiencias en SQLite"])
        hoja.append(["Motor", "MAININ Compatibility Engine 1.0"])
        hoja.append(["Compatibilidad", "Puntaje contextual de 0 a 100"])
        hoja.append(["Confianza", "Respaldo de datos históricos de 0 a 100"])
        hoja.append(["Riesgo", "BAJO, MEDIO o ALTO según compatibilidad, evidencia y requisitos"])
        hoja.append([])
        hoja.append(["Actividad", "Periodo", "Turno", "Criticidad", "Requerimientos"])
        fila = hoja.max_row
        for celda in hoja[fila]:
            celda.fill = PatternFill("solid", fgColor=self.AZUL)
            celda.font = Font(color=self.BLANCO, bold=True)
        for actividad in actividades:
            req = "; ".join(
                f"{r['cargo']} ({r['cantidad']}, mín. {r['nivel_minimo'] or 'sin mínimo'})"
                for r in actividad.get("requerimientos", [])
            )
            hoja.append(
                [
                    f"{actividad.get('codigo')} - {actividad.get('nombre')}",
                    f"{actividad.get('fecha_inicio')} a {actividad.get('fecha_fin')}",
                    actividad.get("turno"), actividad.get("criticidad"), req,
                ]
            )
        self._ajustar(hoja, [32, 55, 16, 16, 90])
