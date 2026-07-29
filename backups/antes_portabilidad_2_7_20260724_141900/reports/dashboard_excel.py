from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

AZUL = "0B3A63"
BLANCO = "FFFFFF"


def _ruta_salida():
    proyecto = Path(__file__).resolve().parent.parent
    carpeta = proyecto / "exports"
    carpeta.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    return carpeta / f"Dashboard_Ejecutivo_{marca}.xlsx"


def _encabezado(hoja, fila=1):
    for celda in hoja[fila]:
        celda.font = Font(name="Aptos", size=10, bold=True, color=BLANCO)
        celda.fill = PatternFill("solid", fgColor=AZUL)
        celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _ajustar(hoja, maximo=40):
    for indice, columna in enumerate(hoja.columns, start=1):
        ancho = max(len(str(celda.value or "")) for celda in columna) + 2
        hoja.column_dimensions[get_column_letter(indice)].width = min(max(ancho, 11), maximo)


def _tabla(hoja, nombre):
    if hoja.max_row < 2:
        return
    tabla = Table(displayName=nombre, ref=hoja.dimensions)
    tabla.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    hoja.add_table(tabla)


def generar_dashboard_excel(datos):
    libro = Workbook()
    resumen = libro.active
    resumen.title = "Resumen Ejecutivo"
    resumen.sheet_view.showGridLines = False

    resumen.merge_cells("A1:D2")
    resumen["A1"] = "DASHBOARD EJECUTIVO - MAININ WORKFORCE PLANNER"
    resumen["A1"].font = Font(name="Aptos", size=16, bold=True, color=BLANCO)
    resumen["A1"].fill = PatternFill("solid", fgColor=AZUL)
    resumen["A1"].alignment = Alignment(horizontal="left", vertical="center")

    resumen.append([])
    resumen.append(["Fecha de exportación", datetime.now().strftime("%d-%m-%Y %H:%M:%S")])
    r = datos["resumen"]
    indicadores = [
        ("Colaboradores activos", r.get("colaboradores", 0)),
        ("Con historial", r.get("con_historial", 0)),
        ("Sin historial", r.get("sin_historial", 0)),
        ("Cobertura de historial", r.get("cobertura_historial", 0) / 100),
        ("Experiencias", r.get("experiencias", 0)),
        ("Promedio de desempeño", r.get("promedio_desempeno", 0)),
        ("Promedio participaciones / colaborador", r.get("promedio_participaciones", 0)),
        ("Calidad general", r.get("calidad_general", 0) / 100),
        ("Críticos", r.get("criticos", 0)),
        ("Advertencias", r.get("advertencias", 0)),
        ("Clientes activos", r.get("clientes", 0)),
        ("Unidades activas", r.get("unidades", 0)),
        ("Contratos activos", r.get("contratos", 0)),
        ("Proyectos activos/planificados", r.get("proyectos", 0)),
    ]
    for indicador in indicadores:
        resumen.append(list(indicador))
    resumen["B8"].number_format = "0.0%"
    resumen["B12"].number_format = "0.0%"
    _ajustar(resumen)

    hojas = [
        (
            "Categorías",
            ["Categoría", "Cantidad", "Porcentaje"],
            [[x["categoria"], x["cantidad"], x["porcentaje"] / 100] for x in datos.get("categorias", [])],
            "TablaCategorias",
        ),
        (
            "Top Clientes",
            ["Cliente", "Colaboradores", "Experiencias"],
            [[x["nombre"], x["colaboradores"], x["experiencias"]] for x in datos.get("top_clientes", [])],
            "TablaTopClientes",
        ),
        (
            "Top Especialidades",
            ["Especialidad", "Colaboradores", "Experiencias"],
            [[x["nombre"], x["colaboradores"], x["experiencias"]] for x in datos.get("top_especialidades", [])],
            "TablaTopEspecialidades",
        ),
        (
            "Alertas de Calidad",
            ["Módulo", "Calidad", "Críticos", "Advertencias"],
            [[x["modulo"], x["calidad"] / 100, x["criticos"], x["advertencias"]] for x in datos.get("alertas_calidad", [])],
            "TablaAlertasCalidad",
        ),
    ]

    for titulo, columnas, filas, nombre_tabla in hojas:
        hoja = libro.create_sheet(titulo)
        hoja.sheet_view.showGridLines = False
        hoja.append(columnas)
        _encabezado(hoja)
        for fila in filas:
            hoja.append(fila)
        if titulo in {"Categorías", "Alertas de Calidad"}:
            for fila in range(2, hoja.max_row + 1):
                hoja.cell(fila, 3 if titulo == "Categorías" else 2).number_format = "0.0%"
        hoja.freeze_panes = "A2"
        _tabla(hoja, nombre_tabla)
        _ajustar(hoja)

    libro.properties.title = "Dashboard Ejecutivo - MAININ Workforce Planner"
    libro.properties.creator = "MAININ S.R.L."
    ruta = _ruta_salida()
    libro.save(ruta)
    return ruta
