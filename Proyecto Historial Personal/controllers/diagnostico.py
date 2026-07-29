from services.diagnostico_sistema import DiagnosticoSistema
from services.registro_errores import RegistroErrores


class ControllerDiagnostico:
    def __init__(self):
        self.servicio = DiagnosticoSistema()
        self.errores = RegistroErrores()

    def analizar(self):
        return self.servicio.analizar()

    def exportar(self, ruta=None):
        return self.servicio.exportar_reporte(ruta)

    def listar_errores(self, limite=200, solo_pendientes=False):
        return self.errores.listar(limite, solo_pendientes)

    def marcar_error_revisado(self, id_error, observacion=""):
        self.errores.marcar_revisado(id_error, observacion)
