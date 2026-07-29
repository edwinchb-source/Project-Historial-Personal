from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter


class CatalogoTecnicoExcel:
    """Exporta equipos y actividades técnicas a un libro Excel."""

    CABECERA = "0B3A63"
    CABECERA_TEXTO = "FFFFFF"
    BORDE = Side(style="thin", color="D9E1E7")

    @classmethod
    def generar(cls, equipos, actividades, ruta=None):
        if ruta is None:
            raiz = Path(__file__).resolve().parent.parent
            carpeta = raiz / "exports"
            carpeta.mkdir(parents=True, exist_ok=True)
            ruta = carpeta / f"Catalogo_Tecnico_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
        else:
            ruta = Path(ruta)
            ruta.parent.mkdir(parents=True, exist_ok=True)

        libro = Workbook()
        hoja_equipos = libro.active
        hoja_equipos.title = "Equipos"
        hoja_actividades = libro.create_sheet("Actividades técnicas")

        cls._escribir_equipos(hoja_equipos, equipos)
        cls._escribir_actividades(hoja_actividades, actividades)

        libro.save(ruta)
        return str(ruta)

    @classmethod
    def _aplicar_cabecera(cls, hoja, encabezados):
        hoja.append(encabezados)
        for celda in hoja[1]:
            celda.fill = PatternFill("solid", fgColor=cls.CABECERA)
            celda.font = Font(color=cls.CABECERA_TEXTO, bold=True)
            celda.alignment = Alignment(horizontal="center", vertical="center")
            celda.border = Border(bottom=cls.BORDE)
        hoja.freeze_panes = "A2"
        hoja.auto_filter.ref = hoja.dimensions

    @classmethod
    def _ajustar(cls, hoja):
        for columna in hoja.columns:
            largo = 0
            for celda in columna:
                valor = "" if celda.value is None else str(celda.value)
                largo = max(largo, len(valor))
                celda.alignment = Alignment(vertical="top", wrap_text=True)
            hoja.column_dimensions[get_column_letter(columna[0].column)].width = min(max(largo + 2, 12), 45)

    @classmethod
    def _escribir_equipos(cls, hoja, equipos):
        cls._aplicar_cabecera(
            hoja,
            [
                "ID",
                "Código",
                "Equipo",
                "Tipo",
                "Fabricante",
                "Modelo",
                "Descripción",
                "Estado",
                "Fecha de creación",
            ],
        )
        for fila in equipos:
            hoja.append(list(fila))
        cls._ajustar(hoja)

    @classmethod
    def _escribir_actividades(cls, hoja, actividades):
        cls._aplicar_cabecera(
            hoja,
            [
                "ID",
                "Código",
                "Actividad técnica",
                "Tipo",
                "Criticidad",
                "Descripción",
                "Estado",
                "Fecha de creación",
            ],
        )
        for fila in actividades:
            hoja.append(list(fila))
        cls._ajustar(hoja)
