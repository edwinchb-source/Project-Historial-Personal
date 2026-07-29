from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


AZUL = "0B3A63"
AZUL_CLARO = "EAF2F8"
GRIS = "52606D"
GRIS_CLARO = "F4F6F8"
VERDE_CLARO = "E8F5E9"
BLANCO = "FFFFFF"
BORDE = Side(style="thin", color="D9E1E7")


def _ruta_salida(dni):
    proyecto = Path(__file__).resolve().parent.parent
    carpeta = proyecto / "exports"
    carpeta.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    return carpeta / f"Ficha_Tecnica_{dni}_{marca}.xlsx"


def _estilizar_titulo(hoja, rango, texto):
    hoja.merge_cells(rango)
    celda = hoja[rango.split(":")[0]]
    celda.value = texto
    celda.font = Font(name="Aptos", size=16, bold=True, color=BLANCO)
    celda.fill = PatternFill("solid", fgColor=AZUL)
    celda.alignment = Alignment(horizontal="left", vertical="center")


def _etiqueta(celda, texto):
    celda.value = texto
    celda.font = Font(name="Aptos", size=10, bold=True, color=GRIS)
    celda.fill = PatternFill("solid", fgColor=AZUL_CLARO)
    celda.border = Border(left=BORDE, right=BORDE, top=BORDE, bottom=BORDE)
    celda.alignment = Alignment(vertical="center")


def _valor(celda, valor):
    celda.value = valor
    celda.font = Font(name="Aptos", size=10)
    celda.border = Border(left=BORDE, right=BORDE, top=BORDE, bottom=BORDE)
    celda.alignment = Alignment(vertical="center", wrap_text=True)


def generar_ficha_colaborador_excel(datos):
    colaborador = datos["colaborador"]
    resumen = datos["resumen"]
    perfil = datos["perfil"]
    historial = datos["historial"]

    libro = Workbook()
    ficha = libro.active
    ficha.title = "Ficha técnica"
    ficha.sheet_view.showGridLines = False

    _estilizar_titulo(
        ficha,
        "A1:H2",
        "FICHA TÉCNICA DEL COLABORADOR - MAININ",
    )
    ficha["A3"] = "Fecha de emisión"
    ficha["B3"] = datetime.now().strftime("%d-%m-%Y %H:%M")

    datos_generales = [
        ("DNI", colaborador["dni"], "Estado", colaborador["estado"]),
        (
            "Colaborador",
            colaborador["nombre_completo"],
            "Fecha ingreso MAININ",
            colaborador["fecha_ingreso"],
        ),
        ("Teléfono", colaborador["telefono"], "Correo", colaborador["correo"]),
        (
            "Fecha nacimiento",
            colaborador["fecha_nacimiento"],
            "Fecha creación",
            colaborador["fecha_creacion"],
        ),
    ]

    fila = 5
    for etiqueta_1, valor_1, etiqueta_2, valor_2 in datos_generales:
        _etiqueta(ficha.cell(fila, 1), etiqueta_1)
        ficha.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=4)
        _valor(ficha.cell(fila, 2), valor_1)
        _etiqueta(ficha.cell(fila, 5), etiqueta_2)
        ficha.merge_cells(start_row=fila, start_column=6, end_row=fila, end_column=8)
        _valor(ficha.cell(fila, 6), valor_2)
        fila += 1

    fila += 1
    ficha.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=8)
    ficha.cell(fila, 1).value = "RESUMEN DE EXPERIENCIA"
    ficha.cell(fila, 1).font = Font(name="Aptos", size=11, bold=True, color=BLANCO)
    ficha.cell(fila, 1).fill = PatternFill("solid", fgColor=AZUL)
    fila += 1

    indicadores = [
        ("Experiencias", resumen["experiencias"]),
        ("Proyectos", resumen["proyectos"]),
        ("Clientes", resumen["clientes"]),
        ("Unidades mineras", resumen["unidades"]),
        ("Días trabajados", resumen["dias"]),
        ("Desempeño promedio", resumen["desempeno"]),
        ("Recomendaciones positivas", resumen["recomendado"]),
    ]

    for indice, (titulo, valor) in enumerate(indicadores):
        columna = 1 + indice
        celda = ficha.cell(fila, columna)
        celda.value = titulo
        celda.font = Font(name="Aptos", size=9, bold=True, color=GRIS)
        celda.fill = PatternFill("solid", fgColor=GRIS_CLARO)
        celda.alignment = Alignment(horizontal="center", wrap_text=True)
        celda.border = Border(left=BORDE, right=BORDE, top=BORDE, bottom=BORDE)
        valor_celda = ficha.cell(fila + 1, columna)
        valor_celda.value = valor
        valor_celda.font = Font(name="Aptos", size=14, bold=True, color=AZUL)
        valor_celda.fill = PatternFill("solid", fgColor=VERDE_CLARO)
        valor_celda.alignment = Alignment(horizontal="center")
        valor_celda.border = Border(left=BORDE, right=BORDE, top=BORDE, bottom=BORDE)

    fila += 4
    ficha.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=8)
    ficha.cell(fila, 1).value = "PERFIL TÉCNICO"
    ficha.cell(fila, 1).font = Font(name="Aptos", size=11, bold=True, color=BLANCO)
    ficha.cell(fila, 1).fill = PatternFill("solid", fgColor=AZUL)
    fila += 1

    perfil_datos = [
        ("Especialidad principal", perfil["especialidad_principal"]),
        ("Cargo principal", perfil["cargo_principal"]),
        ("Último cliente", perfil["ultimo_cliente"]),
        ("Última unidad", perfil["ultima_unidad"]),
        ("Último proyecto", perfil["ultimo_proyecto"]),
        ("Último supervisor", perfil["ultimo_supervisor"]),
        ("Última fecha", perfil["ultima_fecha_fin"]),
    ]

    for titulo, valor in perfil_datos:
        _etiqueta(ficha.cell(fila, 1), titulo)
        ficha.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=8)
        _valor(ficha.cell(fila, 2), valor)
        fila += 1

    for columna, ancho in {
        "A": 24,
        "B": 18,
        "C": 18,
        "D": 18,
        "E": 24,
        "F": 18,
        "G": 18,
        "H": 18,
    }.items():
        ficha.column_dimensions[columna].width = ancho

    historial_hoja = libro.create_sheet("Historial")
    historial_hoja.sheet_view.showGridLines = False
    encabezados = [
        "ID",
        "Cliente",
        "Unidad minera",
        "Contrato",
        "Código proyecto",
        "Proyecto",
        "Especialidad",
        "Cargo",
        "Fecha inicio",
        "Fecha fin",
        "Días",
        "Turno",
        "Supervisor",
        "Planificador",
        "Residente",
        "Desempeño",
        "Calif. técnica",
        "Calif. seguridad",
        "Calif. disciplina",
        "Recomendado",
        "Motivo de salida",
        "Observaciones",
        "Estado",
    ]
    historial_hoja.append(encabezados)

    for experiencia in historial:
        historial_hoja.append(
            [
                experiencia["id"],
                experiencia["cliente"],
                experiencia["unidad"],
                f'{experiencia["codigo_contrato"]} - {experiencia["contrato"]}',
                experiencia["codigo_proyecto"],
                experiencia["proyecto"],
                experiencia["especialidad"],
                experiencia["cargo"],
                experiencia["fecha_inicio"],
                experiencia["fecha_fin"],
                experiencia["dias"],
                experiencia["turno"],
                experiencia["supervisor"],
                experiencia["planificador"],
                experiencia["residente"],
                experiencia["desempeno"],
                experiencia["calificacion_tecnica"],
                experiencia["calificacion_seguridad"],
                experiencia["calificacion_disciplina"],
                experiencia["recomendado"],
                experiencia["motivo_salida"],
                experiencia["observaciones"],
                experiencia["estado"],
            ]
        )

    for celda in historial_hoja[1]:
        celda.font = Font(name="Aptos", size=10, bold=True, color=BLANCO)
        celda.fill = PatternFill("solid", fgColor=AZUL)
        celda.alignment = Alignment(horizontal="center", vertical="center")

    historial_hoja.freeze_panes = "A2"
    historial_hoja.auto_filter.ref = historial_hoja.dimensions

    if historial:
        tabla = Table(
            displayName="HistorialFichaColaborador",
            ref=f"A1:W{len(historial) + 1}",
        )
        tabla.tableStyleInfo = TableStyleInfo(
            name="TableStyleMedium2",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False,
        )
        historial_hoja.add_table(tabla)

    for indice, columna in enumerate(historial_hoja.columns, start=1):
        maximo = max(
            len(str(celda.value or ""))
            for celda in columna
        )
        historial_hoja.column_dimensions[get_column_letter(indice)].width = min(
            max(maximo + 2, 11),
            35,
        )

    ruta = _ruta_salida(colaborador["dni"])
    libro.save(ruta)
    return ruta
