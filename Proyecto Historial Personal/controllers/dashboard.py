from models.dashboard import Dashboard
from reports.dashboard_excel import generar_dashboard_excel
from services.central_mirror import CentralReadOnlyMirror
from services.connection_config import ConnectionConfigService


class ControllerDashboard:
    def __init__(self):
        self.central = ConnectionConfigService.load().is_central
        self.modelo = None if self.central else Dashboard()
        self.ultimo_resultado = None

    def _ejecutar(self, metodo, *, force=False):
        if self.central:
            with CentralReadOnlyMirror.environment(force=force):
                return getattr(Dashboard(), metodo)()
        return getattr(self.modelo, metodo)()

    def obtener_resumen(self):
        return self._ejecutar("resumen_general", force=True)

    def obtener_dashboard_ejecutivo(self):
        self.ultimo_resultado = self._ejecutar(
            "obtener_dashboard_ejecutivo",
            force=True,
        )
        return self.ultimo_resultado

    def obtener_top_colaboradores(self):
        return self._ejecutar("top_colaboradores")

    def obtener_top_clientes(self):
        return self._ejecutar("top_clientes")

    def obtener_top_especialidades(self):
        return self._ejecutar("top_especialidades")

    def exportar_excel(self):
        if self.ultimo_resultado is None:
            self.ultimo_resultado = self.obtener_dashboard_ejecutivo()
        return generar_dashboard_excel(self.ultimo_resultado)
