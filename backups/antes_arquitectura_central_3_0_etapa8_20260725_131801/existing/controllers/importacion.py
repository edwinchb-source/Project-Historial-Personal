from services.auditoria_operativa import AuditoriaOperativa
from services.importador_excel import ImportadorExcel


class ControllerImportacion:
    """Coordina el análisis y la importación masiva desde Excel."""

    def __init__(self):
        self.servicio = ImportadorExcel()
        self.auditoria = AuditoriaOperativa()

    def analizar(self, archivo, tipo):
        resultado = self.servicio.analizar(archivo, tipo)
        self.auditoria.registrar_evento(
            modulo="IMPORTACION",
            accion="ANALIZAR_EXCEL",
            entidad=str(tipo),
            registro_id=str(archivo),
            detalle={
                "total": resultado.get("total", 0) if isinstance(resultado, dict) else "",
                "validos": resultado.get("validos", 0) if isinstance(resultado, dict) else "",
            },
        )
        return resultado

    def importar(self, analisis, actualizar_existentes=False):
        resultado = self.servicio.importar(
            analisis,
            actualizar_existentes=actualizar_existentes,
        )
        self.auditoria.registrar_evento(
            modulo="IMPORTACION",
            accion="IMPORTAR_LOTE",
            entidad="Excel",
            registro_id="LOTE",
            detalle=resultado,
        )
        return resultado

    def exportar_resultado(self, analisis, ruta_salida):
        return self.servicio.exportar_resultado(analisis, ruta_salida)

    def obtener_plantilla(self, tipo):
        return self.servicio.ruta_plantilla(tipo)
