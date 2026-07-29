from models.ranking import Ranking


class ControllerRanking:

    def __init__(self):

        self.modelo = Ranking()

    # =====================================================
    # RANKING GENERAL (8 columnas, con índice compuesto)
    # =====================================================

    def general(
        self,
        limite=20,
    ):

        return self.modelo.ranking_general(
            limite,
        )

    # =====================================================
    # RANKINGS FILTRADOS (normalizados a 4 columnas:
    # dni, colaborador, dias, desempeño)
    # =====================================================

    def por_cliente(
        self,
        id_cliente,
        limite=20,
    ):

        return self._normalizar(
            self.modelo.ranking_por_cliente(
                id_cliente,
                limite,
            )
        )

    def por_proyecto(
        self,
        id_proyecto,
        limite=20,
    ):

        return self._normalizar(
            self.modelo.ranking_por_proyecto(
                id_proyecto,
                limite,
            )
        )

    def por_especialidad(
        self,
        id_especialidad,
        limite=20,
    ):

        return self._normalizar(
            self.modelo.ranking_por_especialidad(
                id_especialidad,
                limite,
            )
        )

    def por_supervisor(
        self,
        supervisor,
        limite=20,
    ):

        return self._normalizar(
            self.modelo.ranking_por_supervisor(
                supervisor,
                limite,
            )
        )

    def _normalizar(
        self,
        datos,
    ):

        # Las 4 variantes filtradas traen formas distintas en la
        # tercera columna (participaciones o nombre de especialidad),
        # pero siempre coinciden en: [0]=dni, [1]=colaborador,
        # [3]=dias, [4]=desempeño. Se deja una forma única y simple
        # para la tabla de la interfaz.

        return [
            (fila[0], fila[1], fila[3], fila[4])
            for fila in datos
        ]
