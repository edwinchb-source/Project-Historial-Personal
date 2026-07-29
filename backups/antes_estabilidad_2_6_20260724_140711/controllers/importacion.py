from services.importador_excel import ImportadorExcel


class ControllerImportacion:
    """Coordina el análisis y la importación masiva desde Excel."""

    def __init__(self):
        self.servicio = ImportadorExcel()

    def analizar(self, archivo, tipo):
        return self.servicio.analizar(archivo, tipo)

    def importar(self, analisis, actualizar_existentes=False):
        return self.servicio.importar(
            analisis,
            actualizar_existentes=actualizar_existentes,
        )

    def exportar_resultado(self, analisis, ruta_salida):
        return self.servicio.exportar_resultado(analisis, ruta_salida)

    def obtener_plantilla(self, tipo):
        return self.servicio.ruta_plantilla(tipo)
