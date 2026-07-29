from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


AZUL = "0B3A63"
BLANCO = "FFFFFF"
GRIS_CLARO = "F4F6F8"
ROJO = "F4CCCC"
AMARILLO = "FFF2CC"
VERDE = "D9EAD3"
BORDE = Side(style="thin", color="D9E1E7")


def _ruta_salida():
    proyecto = Path(__file__).resolve().parent.parent
    carpeta = proyecto / "exports"
    carpeta.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    return carpeta / f"Informe_Calidad_Datos_{marca}.xlsx"


def _encabezado(hoja, fila=1):
    for celda in hoja[fila]:
        celda.font = Font(name="Aptos", size=10, bold=True, color=BLANCO)
        celda.fill = PatternFill("solid", fgColor=AZUL)
        celda.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )
        celda.border = Border(left=BORDE, right=BORDE, top=BORDE, bottom=BORDE)


def _ajustar(hoja, maximo=45):
    for indice, columna in enumerate(hoja.columns, start=1):
        ancho = max(len(str(celda.value or "")) for celda in columna) + 2
        hoja.column_dimensions[get_column_letter(indice)].width = min(
            max(ancho, 11),
            maximo,
        )


def _crear_tabla(hoja, nombre):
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


def _codigo(observacion):
    return observacion.get("codigo", observacion.get("registro_id", "—"))


def _nombre(observacion):
    return observacion.get(
        "nombre_registro",
        observacion.get("identificador", "Registro sin nombre"),
    )


def generar_informe_calidad_excel(resultado):
    libro = Workbook()
    resumen = libro.active
    resumen.title = "Resumen"
    resumen.sheet_view.showGridLines = False

    resumen.merge_cells("A1:F2")
    resumen["A1"] = "CONTROL DE CALIDAD DE DATOS - MAININ WORKFORCE PLANNER"
    resumen["A1"].font = Font(name="Aptos", size=16, bold=True, color=BLANCO)
    resumen["A1"].fill = PatternFill("solid", fgColor=AZUL)
    resumen["A1"].alignment = Alignment(horizontal="left", vertical="center")

    datos = resultado["resumen"]
    resumen.append([])
    resumen.append(["Fecha de análisis", resultado["fecha_analisis"]])
    resumen.append(["Calidad general", datos["calidad_general"] / 100])
    resumen.append(["Registros analizados", datos["registros_analizados"]])
    resumen.append(["Observaciones", datos["observaciones"]])
    resumen.append(["Críticos", datos["criticos"]])
    resumen.append(["Advertencias", datos["advertencias"]])
    resumen.append(["Informativos", datos["informativos"]])
    resumen["B5"].number_format = "0.0%"

    fila = 12
    resumen.cell(fila, 1, "Módulo")
    resumen.cell(fila, 2, "Registros")
    resumen.cell(fila, 3, "Críticos")
    resumen.cell(fila, 4, "Advertencias")
    resumen.cell(fila, 5, "Informativos")
    resumen.cell(fila, 6, "Calidad")
    _encabezado(resumen, fila)
    for modulo, indicador in sorted(datos["modulos"].items()):
        resumen.append(
            [
                modulo,
                indicador["registros"],
                indicador["CRÍTICO"],
                indicador["ADVERTENCIA"],
                indicador["INFORMATIVO"],
                indicador["calidad"] / 100,
            ]
        )
        resumen.cell(resumen.max_row, 6).number_format = "0.0%"
    _ajustar(resumen)

    columnas = [
        "ID de observación",
        "Módulo",
        "ID interno",
        "DNI / Código",
        "Registro",
        "Severidad",
        "Regla",
        "Problema",
        "Acción recomendada",
    ]

    hojas = [
        ("Observaciones", resultado["observaciones"], "TablaObservaciones"),
        (
            "Críticos",
            [o for o in resultado["observaciones"] if o["severidad"] == "CRÍTICO"],
            "TablaCriticos",
        ),
        (
            "Advertencias",
            [o for o in resultado["observaciones"] if o["severidad"] == "ADVERTENCIA"],
            "TablaAdvertencias",
        ),
        (
            "Informativos",
            [o for o in resultado["observaciones"] if o["severidad"] == "INFORMATIVO"],
            "TablaInformativos",
        ),
    ]

    for nombre_hoja, observaciones, nombre_tabla in hojas:
        hoja = libro.create_sheet(nombre_hoja)
        hoja.sheet_view.showGridLines = False
        hoja.append(columnas)
        _encabezado(hoja)
        for observacion in observaciones:
            hoja.append(
                [
                    observacion["id"],
                    observacion["modulo"],
                    observacion["registro_id"],
                    _codigo(observacion),
                    _nombre(observacion),
                    observacion["severidad"],
                    observacion["regla"],
                    observacion["problema"],
                    observacion["recomendacion"],
                ]
            )
            relleno = {
                "CRÍTICO": ROJO,
                "ADVERTENCIA": AMARILLO,
                "INFORMATIVO": VERDE,
            }.get(observacion["severidad"], GRIS_CLARO)
            hoja.cell(hoja.max_row, 6).fill = PatternFill("solid", fgColor=relleno)
        hoja.freeze_panes = "A2"
        hoja.auto_filter.ref = hoja.dimensions
        _crear_tabla(hoja, nombre_tabla)
        _ajustar(hoja, 60)
        for fila_celdas in hoja.iter_rows(min_row=2):
            for celda in fila_celdas:
                celda.alignment = Alignment(vertical="top", wrap_text=True)

    conteos = libro.create_sheet("Conteos de tablas")
    conteos.append(["Tabla", "Registros"])
    _encabezado(conteos)
    for tabla, cantidad in sorted(resultado["conteos"].items()):
        conteos.append([tabla, cantidad])
    _crear_tabla(conteos, "TablaConteosCalidad")
    _ajustar(conteos)

    libro.properties.title = "Informe de Calidad de Datos - MAININ Workforce Planner"
    libro.properties.creator = "MAININ S.R.L."
    libro.properties.subject = "Control de consistencia de la base histórica"

    ruta = _ruta_salida()
    libro.save(ruta)
    return ruta
