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
GRIS_CLARO = "F4F6F8"
VERDE = "D9EAD3"
AMARILLO = "FFF2CC"
ROJO = "F4CCCC"
BORDE = Side(style="thin", color="D9E1E7")


def _ruta_salida(prefijo: str, ruta=None) -> Path:
    if ruta:
        salida = Path(ruta)
        salida.parent.mkdir(parents=True, exist_ok=True)
        return salida
    proyecto = Path(__file__).resolve().parent.parent
    carpeta = proyecto / "exports"
    carpeta.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    return carpeta / f"{prefijo}_{marca}.xlsx"


def _encabezado(hoja, fila=1):
    for celda in hoja[fila]:
        celda.font = Font(name="Aptos", size=10, bold=True, color=BLANCO)
        celda.fill = PatternFill("solid", fgColor=AZUL)
        celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        celda.border = Border(left=BORDE, right=BORDE, top=BORDE, bottom=BORDE)


def _ajustar(hoja, maximo=48):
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


def generar_consulta_operativa_excel(resultados, filtros, evidencias, ruta=None):
    libro = Workbook()
    resumen = libro.active
    resumen.title = "Resumen"
    resumen.sheet_view.showGridLines = False
    resumen.merge_cells("A1:F2")
    resumen["A1"] = "CONSULTAS OPERATIVAS - MAININ WORKFORCE PLANNER"
    resumen["A1"].font = Font(name="Aptos", size=16, bold=True, color=BLANCO)
    resumen["A1"].fill = PatternFill("solid", fgColor=AZUL)
    resumen["A1"].alignment = Alignment(horizontal="left", vertical="center")
    resumen.append([])
    resumen.append(["Fecha de generación", datetime.now().strftime("%d-%m-%Y %H:%M")])
    resumen.append(["Colaboradores encontrados", len(resultados)])
    resumen.append(["Experiencias de evidencia", len(evidencias)])
    resumen.append(["Participaciones acumuladas", sum(r["participaciones"] for r in resultados)])
    resumen.append(["Días acumulados", sum(r["dias"] for r in resultados)])
    resumen.append([
        "Score operativo promedio",
        round(sum(r["score_operativo"] for r in resultados) / len(resultados), 2)
        if resultados else 0,
    ])
    resumen.append([
        "Disponibles",
        sum(1 for r in resultados if r["disponibilidad"] == "DISPONIBLE"),
    ])
    _ajustar(resumen)

    hoja_filtros = libro.create_sheet("Filtros aplicados")
    hoja_filtros.append(["Filtro", "Valor"])
    _encabezado(hoja_filtros)
    for clave, valor in filtros.items():
        if valor not in (None, "", False, "TODOS", "TODAS"):
            hoja_filtros.append([clave.replace("_", " ").title(), valor])
    if hoja_filtros.max_row == 1:
        hoja_filtros.append(["Sin filtros", "Se incluyeron todos los colaboradores"])
    _tabla(hoja_filtros, "TablaFiltrosConsultas")
    _ajustar(hoja_filtros)

    hoja = libro.create_sheet("Resultados")
    columnas = [
        "DNI", "Apellidos y nombres", "Estado", "Categoría", "Cargo principal",
        "Especialidad principal", "Participaciones", "Proyectos", "Días",
        "Desempeño", "Score operativo", "Confianza", "Completitud",
        "Disponibilidad", "Riesgo", "Última fecha", "Cargos registrados",
        "Especialidades registradas", "Clientes", "Unidades", "Proyectos históricos",
    ]
    hoja.append(columnas)
    _encabezado(hoja)
    for item in resultados:
        hoja.append([
            item["dni"], item["colaborador"], item["estado"], item["categoria"],
            item["cargo_principal"], item["especialidad_principal"],
            item["participaciones"], item["proyectos"], item["dias"],
            item["desempeno"], item["score_operativo"], item["confianza"],
            item["completitud"], item["disponibilidad"], item["riesgo"],
            item["ultima_fecha"], _unir(item["cargos"]),
            _unir(item["especialidades"]), _unir(item["clientes"]),
            _unir(item["unidades"]), _unir(item["proyectos_historial"]),
        ])
        color = {"BAJO": VERDE, "MEDIO": AMARILLO, "ALTO": ROJO}.get(item["riesgo"], GRIS_CLARO)
        hoja.cell(hoja.max_row, 15).fill = PatternFill("solid", fgColor=color)
    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = hoja.dimensions
    _tabla(hoja, "TablaResultadosConsultas")
    _ajustar(hoja, 55)

    evidencia = libro.create_sheet("Evidencias")
    columnas_evidencia = [
        "DNI", "Apellidos y nombres", "Cliente", "Unidad", "Contrato",
        "Código proyecto", "Proyecto", "Cargo", "Especialidad", "Inicio", "Fin",
        "Días", "Turno", "Supervisor", "Desempeño", "Observaciones",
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
    _tabla(evidencia, "TablaEvidenciasConsultas")
    _ajustar(evidencia, 60)
    for fila in evidencia.iter_rows(min_row=2):
        for celda in fila:
            celda.alignment = Alignment(vertical="top", wrap_text=True)

    libro.properties.title = "Consultas Operativas - MAININ Workforce Planner"
    libro.properties.creator = "MAININ S.R.L."
    salida = _ruta_salida("Consulta_Operativa", ruta)
    libro.save(salida)
    return salida


def generar_bolsa_planificador_excel(resultados, ruta=None):
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Candidatos"
    hoja.sheet_view.showGridLines = False
    hoja.append([
        "DNI", "APELLIDOS Y NOMBRES", "CATEGORIA", "CARGO",
        "ESPECIALIDAD", "OBSERVACION",
    ])
    _encabezado(hoja)
    for item in resultados:
        categoria = "LÍDER" if item["categoria"] == "LIDER" else item["categoria"]
        hoja.append([
            item["dni"], item["colaborador"], categoria,
            "" if item["cargo_principal"] == "-" else item["cargo_principal"],
            "" if item["especialidad_principal"] == "-" else item["especialidad_principal"],
            (
                f"Generado desde Consultas Operativas. Score {item['score_operativo']}; "
                f"confianza {item['confianza']}; disponibilidad {item['disponibilidad']}."
            ),
        ])
    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = hoja.dimensions
    _tabla(hoja, "TablaBolsaPlanificador")
    _ajustar(hoja, 55)
    libro.properties.title = "Bolsa de candidatos para Planificador"
    libro.properties.creator = "MAININ S.R.L."
    salida = _ruta_salida("Bolsa_Candidatos_Planificador", ruta)
    libro.save(salida)
    return salida
