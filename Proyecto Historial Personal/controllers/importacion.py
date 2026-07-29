from services.auditoria_operativa import AuditoriaOperativa
from services.importador_excel import ImportadorExcel
from services.central_mirror import CentralReadOnlyMirror
from services.connection_config import ConnectionConfigService
from services.central_session import CentralSession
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

    @property
    def permite_importar(self):
        config = ConnectionConfigService.load()
        return (not config.is_central) or config.allows_central_writes

    def importar(self, analisis, actualizar_existentes=False):
        if self.central:
            config = ConnectionConfigService.load()
            if not config.allows_central_writes:
                raise CentralWorkforceReadOnlyError(
                    "PRUEBA CENTRAL permite analizar el Excel contra PostgreSQL, "
                    "pero no importar. Active ESCRITURA CENTRAL LOCAL para ejecutar "
                    "un lote transaccional."
                )
            resultado = CentralSession.client().import_central_batch(
                analisis,
                update_existing=actualizar_existentes,
            )
            return {
                "insertados": int(resultado.get("inserted") or 0),
                "actualizados": int(resultado.get("updated") or 0),
                "omitidos": int(resultado.get("omitted") or 0),
                "operation_id": resultado.get("operation_id", ""),
                "transaction": resultado.get("transaction", ""),
            }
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
