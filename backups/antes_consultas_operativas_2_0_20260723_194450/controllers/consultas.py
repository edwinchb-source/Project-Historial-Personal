from models.participacion import Participacion


class ControllerConsultas:

    def __init__(self):

        self.modelo = Participacion()

    # =====================================================
    # BÚSQUEDAS AVANZADAS
    # =====================================================

    def buscar_por_cliente(
        self,
        texto,
    ):

        return self.modelo.buscar_cliente(
            texto,
        )

    def buscar_por_proyecto(
        self,
        texto,
    ):

        return self.modelo.buscar_proyecto(
            texto,
        )

    def buscar_por_cargo(
        self,
        texto,
    ):

        return self.modelo.buscar_cargo(
            texto,
        )

    def buscar_por_supervisor(
        self,
        texto,
    ):

        return self.modelo.buscar_supervisor(
            texto,
        )
