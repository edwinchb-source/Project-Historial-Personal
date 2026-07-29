from services.importador_experiencias_masivo import ImportadorExperienciasMasivo


class ControllerImportacionExperiencias:
    """Coordina la importación masiva de experiencias."""

    def __init__(self):
        self.servicio = ImportadorExperienciasMasivo()

    def obtener_plantilla(self):
        return self.servicio.ruta_plantilla()

    def analizar(self, archivo, permitir_superposiciones=False):
        return self.servicio.analizar(
            archivo,
            permitir_superposiciones=permitir_superposiciones,
        )

    def importar(self, analisis):
        return self.servicio.importar(analisis)

    def exportar_resultado(self, analisis, ruta_salida):
        return self.servicio.exportar_resultado(analisis, ruta_salida)
