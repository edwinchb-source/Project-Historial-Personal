from models.ranking import Ranking


class Recomendador:
    """
    Motor de recomendación de personal.
    Utiliza el Ranking como fuente de información.
    """

    def __init__(self):
        self.ranking = Ranking()

    def recomendar_general(self, cantidad=10):
        datos = self.ranking.ranking_general()
        return datos[:cantidad]

    def recomendar_por_cliente(self, cliente, cantidad=10):
        datos = self.ranking.ranking_por_cliente(cliente)
        return datos[:cantidad]

    def recomendar_por_proyecto(self, proyecto, cantidad=10):
        datos = self.ranking.ranking_por_proyecto(proyecto)
        return datos[:cantidad]

    def recomendar_por_especialidad(self, especialidad, cantidad=10):
        datos = self.ranking.ranking_por_especialidad(especialidad)
        return datos[:cantidad]

    def recomendar_por_supervisor(self, supervisor, cantidad=10):
        datos = self.ranking.ranking_por_supervisor(supervisor)
        return datos[:cantidad]

    def recomendar(
        self,
        cliente=None,
        proyecto=None,
        especialidad=None,
        supervisor=None,
        cantidad=10
    ):
        """
        Prioridad:
        Especialidad > Proyecto > Cliente > Supervisor > General
        """

        if especialidad:
            return self.recomendar_por_especialidad(
                especialidad,
                cantidad
            )

        if proyecto:
            return self.recomendar_por_proyecto(
                proyecto,
                cantidad
            )

        if cliente:
            return self.recomendar_por_cliente(
                cliente,
                cantidad
            )

        if supervisor:
            return self.recomendar_por_supervisor(
                supervisor,
                cantidad
            )

        return self.recomendar_general(cantidad)
