from models.ranking import Ranking
from reports.consultas_operativas_excel import generar_bolsa_planificador_excel
from reports.ranking_tecnico_excel import generar_ranking_tecnico_excel


class ControllerRanking:
    """Coordina el ranking, la evidencia y sus exportaciones."""

    def __init__(self):
        self.modelo = Ranking()
        self.resultados = []
        self.filtros = {}

    def cargar_catalogos(self):
        return self.modelo.catalogos()

    def generar(self, filtros):
        self.filtros = dict(filtros or {})
        self.resultados = self.modelo.generar(self.filtros)
        return self.resultados

    def resumen(self, resultados=None):
        datos = self.resultados if resultados is None else resultados
        return self.modelo.resumen(list(datos))

    def obtener_evidencias(self, id_colaborador):
        return self.modelo.obtener_evidencias(id_colaborador)

    def exportar_excel(self, resultados=None):
        datos = list(self.resultados if resultados is None else resultados)
        evidencias = self.modelo.obtener_evidencias_multiples(
            [item["id_colaborador"] for item in datos]
        )
        return generar_ranking_tecnico_excel(
            datos,
            self.filtros,
            evidencias,
        )

    def exportar_bolsa_planificador(self, resultados=None):
        datos = list(self.resultados if resultados is None else resultados)
        return generar_bolsa_planificador_excel(datos)
