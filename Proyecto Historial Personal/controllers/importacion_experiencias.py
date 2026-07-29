from services.auditoria_operativa import AuditoriaOperativa
from services.importador_experiencias_masivo import ImportadorExperienciasMasivo


class ControllerImportacionExperiencias:
    """Coordina la importación masiva de experiencias."""

    def __init__(self):
        self.servicio = ImportadorExperienciasMasivo()
        self.auditoria = AuditoriaOperativa()

    def obtener_plantilla(self):
        return self.servicio.ruta_plantilla()

    def analizar(self, archivo, permitir_superposiciones=False):
        resultado = self.servicio.analizar(
            archivo,
            permitir_superposiciones=permitir_superposiciones,
        )
        self.auditoria.registrar_evento(
            modulo="IMPORTACION_EXPERIENCIAS",
            accion="ANALIZAR_EXCEL",
            entidad="ArchivoExcel",
            registro_id=str(resultado.get("archivo", archivo)),
            detalle={
                "total": resultado.get("total", 0),
                "validos": resultado.get("validos", 0),
                "observados": resultado.get("observados", 0),
            },
        )
        return resultado

    def importar(self, analisis):
        resultado = self.servicio.importar(analisis)
        self.auditoria.registrar_evento(
            modulo="IMPORTACION_EXPERIENCIAS",
            accion="IMPORTAR_LOTE",
            entidad="ParticipacionProyecto",
            registro_id="LOTE",
            detalle=resultado,
        )
        return resultado

    def exportar_resultado(self, analisis, ruta_salida):
        return self.servicio.exportar_resultado(analisis, ruta_salida)
