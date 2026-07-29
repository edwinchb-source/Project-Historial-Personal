from services.auditoria_operativa import AuditoriaOperativa
from services.importador_excel import ImportadorExcel
from services.central_mirror import CentralReadOnlyMirror
from services.connection_config import ConnectionConfigService
from services.workforce_central_gateway import CentralWorkforceReadOnlyError


class ControllerImportacion:
    """Analiza Excel contra la fuente activa y protege la escritura central."""

    def __init__(self):
        self.central = ConnectionConfigService.load().is_central
        self.servicio = None if self.central else ImportadorExcel()
        self.auditoria = None if self.central else AuditoriaOperativa()

    def _servicio_central(self):
        return ImportadorExcel()

    def analizar(self, archivo, tipo):
        if self.central:
            with CentralReadOnlyMirror.environment(force=True):
                return self._servicio_central().analizar(archivo, tipo)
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
        if self.central:
            raise CentralWorkforceReadOnlyError(
                "PRUEBA CENTRAL permite analizar el Excel contra PostgreSQL, "
                "pero no importar. La escritura por lotes se habilitará después "
                "de las pruebas de concurrencia y reversión."
            )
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
        if self.central:
            with CentralReadOnlyMirror.environment():
                return self._servicio_central().exportar_resultado(analisis, ruta_salida)
        return self.servicio.exportar_resultado(analisis, ruta_salida)

    def obtener_plantilla(self, tipo):
        if self.central:
            with CentralReadOnlyMirror.environment():
                return self._servicio_central().ruta_plantilla(tipo)
        return self.servicio.ruta_plantilla(tipo)
