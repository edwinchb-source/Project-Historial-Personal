from models.recomendador import Recomendador


class ControllerRecomendador:

    def __init__(self):

        self.modelo = Recomendador()

    # =====================================================
    # RECOMENDAR
    # =====================================================

    def recomendar(
        self,
        id_cliente=None,
        id_proyecto=None,
        id_especialidad=None,
        supervisor=None,
        cantidad=10,
    ):

        datos = self.modelo.recomendar(
            cliente=id_cliente,
            proyecto=id_proyecto,
            especialidad=id_especialidad,
            supervisor=supervisor,
            cantidad=cantidad,
        )

        # Todas las variantes coinciden en [0]=dni, [1]=colaborador,
        # [3]=dias, [4]=desempeño; se normaliza para una lista simple.

        return [
            (fila[0], fila[1], fila[3], fila[4])
            for fila in datos
        ]
