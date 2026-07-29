from models.dashboard import Dashboard
from reports.dashboard_excel import generar_dashboard_excel


class ControllerDashboard:
    def __init__(self):
        self.modelo = Dashboard()
        self.ultimo_resultado = None

    def obtener_resumen(self):
        return self.modelo.resumen_general()

    def obtener_dashboard_ejecutivo(self):
        self.ultimo_resultado = self.modelo.obtener_dashboard_ejecutivo()
        return self.ultimo_resultado

    def obtener_top_colaboradores(self):
        return self.modelo.top_colaboradores()

    def obtener_top_clientes(self):
        return self.modelo.top_clientes()

    def obtener_top_especialidades(self):
        return self.modelo.top_especialidades()

    def exportar_excel(self):
        if self.ultimo_resultado is None:
            self.ultimo_resultado = self.obtener_dashboard_ejecutivo()
        return generar_dashboard_excel(self.ultimo_resultado)
