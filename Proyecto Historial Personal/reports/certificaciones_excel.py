from datetime import datetime
from pathlib import Path

from services.runtime_paths import exports_dir
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def exportar_certificaciones(filas, destino=None):
    if destino is None:
        carpeta = exports_dir()
        carpeta.mkdir(parents=True, exist_ok=True)
        destino = carpeta / f"Certificaciones_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Certificaciones"
    encabezados = ["DNI","Colaborador","Código","Certificación","Categoría","Nivel",
                   "Código certificado","Entidad","Emisión","Vencimiento","Estado","Observaciones"]
    ws.append(encabezados)
    for celda in ws[1]:
        celda.fill = PatternFill("solid", fgColor="0B3A63")
        celda.font = Font(color="FFFFFF", bold=True)
        celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for fila in filas:
        ws.append([fila[1],fila[2],fila[3],fila[4],fila[5],fila[6],fila[7],fila[8],fila[9],fila[10],fila[11],fila[12]])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    anchos = [14,34,16,34,20,14,24,28,15,15,16,45]
    for i, ancho in enumerate(anchos,1):
        ws.column_dimensions[get_column_letter(i)].width = ancho
    wb.save(destino)
    return str(destino)
