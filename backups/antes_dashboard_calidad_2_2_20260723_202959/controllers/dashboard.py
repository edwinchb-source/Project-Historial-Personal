from models.dashboard import Dashboard


class ControllerDashboard:

    def __init__(self):

        self.modelo = Dashboard()

    def obtener_resumen(self):

        return self.modelo.resumen_general()

    def obtener_top_colaboradores(self):

        return self.modelo.top_colaboradores()

    def obtener_top_clientes(self):

        return self.modelo.top_clientes()

    def obtener_top_especialidades(self):

        return self.modelo.top_especialidades()