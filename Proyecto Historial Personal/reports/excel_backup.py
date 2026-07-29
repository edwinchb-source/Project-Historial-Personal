from openpyxl import Workbook
from openpyxl.styles import Font

from models.participacion import Participacion


def generar_excel():

    modelo = Participacion()

    datos = modelo.reporte_general()

    libro = Workbook()

    hoja = libro.active
    hoja.title = "Historial"

    hoja["A1"] = "SISTEMA HISTÓRICO DE PERSONAL - MAININ"
    hoja["A1"].font = Font(bold=True, size=14)

    encabezados = [

        "DNI",
        "COLABORADOR",
        "PROYECTO",
        "CARGO",
        "FECHA INICIO",
        "FECHA FIN",
        "DÍAS",
        "TURNO",
        "SUPERVISOR",
        "DESEMPEÑO"

    ]

    fila = 3

    for columna, titulo in enumerate(encabezados, start=1):

        celda = hoja.cell(row=fila, column=columna)

        celda.value = titulo
        celda.font = Font(bold=True)

    fila += 1

    for registro in datos:

        for columna, valor in enumerate(registro, start=1):

            hoja.cell(
                row=fila,
                column=columna
            ).value = valor

        fila += 1

    for columna in hoja.columns:

        longitud = 0

        letra = columna[0].column_letter

        for celda in columna:

            if celda.value:

                longitud = max(
                    longitud,
                    len(str(celda.value))
                )

        hoja.column_dimensions[letra].width = longitud + 3

    libro.save("Reporte_Historial.xlsx")

    print("\nReporte Excel generado correctamente.")