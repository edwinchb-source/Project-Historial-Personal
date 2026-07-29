from __future__ import annotations

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


AZUL = "0B3A63"
AZUL_CLARO = "DDEBF7"
BLANCO = "FFFFFF"
GRIS = "F4F6F8"
VERDE = "D9EAD3"
AMARILLO = "FFF2CC"
ROJO = "F4CCCC"
BORDE = Side(style="thin", color="D9E1E7")


def _ruta_salida(ruta=None) -> Path:
    if ruta:
        salida = Path(ruta)
        salida.parent.mkdir(parents=True, exist_ok=True)
        return salida
    proyecto = Path(__file__).resolve().parent.parent
    carpeta = proyecto / "exports"
    carpeta.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    return carpeta / f"Ranking_Tecnico_Operativo_{marca}.xlsx"


def _encabezado(hoja, fila=1):
    for celda in hoja[fila]:
        celda.font = Font(name="Aptos", size=10, bold=True, color=BLANCO)
        celda.fill = PatternFill("solid", fgColor=AZUL)
        celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        celda.border = Border(left=BORDE, right=BORDE, top=BORDE, bottom=BORDE)


def _ajustar(hoja, maximo=55):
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


def _unir(contador):
    if not contador:
        return ""
    return ", ".join(f"{nombre} ({cantidad})" for nombre, cantidad in contador.most_common())


def generar_ranking_tecnico_excel(resultados, filtros, evidencias, ruta=None):
    libro = Workbook()
    resumen = libro.active
    resumen.title = "Resumen"
    resumen.sheet_view.showGridLines = False
    resumen.merge_cells("A1:F2")
    resumen["A1"] = "RANKING TÉCNICO OPERATIVO - MAININ WORKFORCE PLANNER"
    resumen["A1"].font = Font(name="Aptos", size=16, bold=True, color=BLANCO)
    resumen["A1"].fill = PatternFill("solid", fgColor=AZUL)
    resumen["A1"].alignment = Alignment(horizontal="left", vertical="center")
    resumen.append([])
    cantidad = len(resultados)
    resumen.append(["Fecha de generación", datetime.now().strftime("%d-%m-%Y %H:%M")])
    resumen.append(["Colaboradores clasificados", cantidad])
    resumen.append(["Líderes y T1", sum(1 for r in resultados if r["categoria"] in {"LIDER", "T1"})])
    resumen.append(["Riesgo bajo", sum(1 for r in resultados if r["riesgo"] == "BAJO")])
    resumen.append(["Disponibles", sum(1 for r in resultados if r["disponibilidad"] in {"DISPONIBLE", "NO EVALUADA"})])
    resumen.append(["Score promedio", round(sum(r["score_operativo"] for r in resultados) / cantidad, 2) if cantidad else 0])
    resumen.append(["Compatibilidad promedio", round(sum(r["compatibilidad"] for r in resultados) / cantidad, 2) if cantidad else 0])
    resumen.append(["Confianza promedio", round(sum(r["confianza"] for r in resultados) / cantidad, 2) if cantidad else 0])
    _ajustar(resumen)

    hoja_filtros = libro.create_sheet("Criterios aplicados")
    hoja_filtros.append(["Criterio", "Valor"])
    _encabezado(hoja_filtros)
    for clave, valor in filtros.items():
        if valor not in (None, "", False, "TODOS", "TODAS", "SIN MÍNIMO", "SIN MINIMO"):
            hoja_filtros.append([clave.replace("_", " ").title(), valor])
    if hoja_filtros.max_row == 1:
        hoja_filtros.append(["Modalidad", "Ranking general sin filtros contextuales"])
    _tabla(hoja_filtros, "TablaCriteriosRanking")
    _ajustar(hoja_filtros)

    hoja = libro.create_sheet("Ranking")
    columnas = [
        "Posición", "DNI", "Apellidos y nombres", "Estado", "Categoría",
        "Cargo principal", "Especialidad principal", "Participaciones",
        "Proyectos", "Días", "Desempeño", "Score operativo",
        "Compatibilidad", "Confianza", "Completitud", "Índice ranking",
        "Disponibilidad", "Riesgo", "Cumple nivel", "Sustento",
        "Alertas", "Cargos registrados", "Especialidades registradas",
        "Clientes", "Unidades", "Proyectos históricos",
    ]
    hoja.append(columnas)
    _encabezado(hoja)
    for item in resultados:
        hoja.append([
            item["posicion"], item["dni"], item["colaborador"], item["estado"],
            "LÍDER" if item["categoria"] == "LIDER" else item["categoria"],
            item["cargo_principal"], item["especialidad_principal"],
            item["participaciones"], item["proyectos"], item["dias"],
            item["desempeno"], item["score_operativo"], item["compatibilidad"],
            item["confianza"], item["completitud"], item["indice_ranking"],
            item["disponibilidad"], item["riesgo"],
            "SÍ" if item["cumple_nivel"] else "NO", item["detalle"],
            "; ".join(item["alertas"]), _unir(item["cargos"]),
            _unir(item["especialidades"]), _unir(item["clientes"]),
            _unir(item["unidades"]), _unir(item["proyectos_historial"]),
        ])
        color = {"BAJO": VERDE, "MEDIO": AMARILLO, "ALTO": ROJO}.get(item["riesgo"], GRIS)
        hoja.cell(hoja.max_row, 18).fill = PatternFill("solid", fgColor=color)
    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = hoja.dimensions
    _tabla(hoja, "TablaRankingTecnico")
    _ajustar(hoja, 65)
    for fila in hoja.iter_rows(min_row=2):
        for celda in fila:
            celda.alignment = Alignment(vertical="top", wrap_text=True)

    evidencia = libro.create_sheet("Evidencias")
    columnas_evidencia = [
        "DNI", "Apellidos y nombres", "Cliente", "Unidad", "Contrato",
        "Código proyecto", "Proyecto", "Cargo", "Especialidad", "Inicio",
        "Fin", "Días", "Turno", "Supervisor", "Desempeño", "Observaciones",
    ]
    evidencia.append(columnas_evidencia)
    _encabezado(evidencia)
    for item in evidencias:
        evidencia.append([
            item["dni"], item["colaborador"], item["cliente"], item["unidad"],
            item["contrato"], item["codigo_proyecto"], item["proyecto"],
            item["cargo"], item["especialidad"], item["fecha_inicio"],
            item["fecha_fin"], item["dias"], item["turno"], item["supervisor"],
            item["desempeno"], item["observaciones"],
        ])
    evidencia.freeze_panes = "A2"
    evidencia.auto_filter.ref = evidencia.dimensions
    _tabla(evidencia, "TablaEvidenciasRanking")
    _ajustar(evidencia, 65)
    for fila in evidencia.iter_rows(min_row=2):
        for celda in fila:
            celda.alignment = Alignment(vertical="top", wrap_text=True)

    libro.properties.title = "Ranking Técnico Operativo - MAININ Workforce Planner"
    libro.properties.creator = "MAININ S.R.L."
    salida = _ruta_salida(ruta)
    libro.save(salida)
    return salida
