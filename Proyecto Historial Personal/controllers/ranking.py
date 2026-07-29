from models.ranking import Ranking
from reports.consultas_operativas_excel import generar_bolsa_planificador_excel
from reports.ranking_tecnico_excel import generar_ranking_tecnico_excel
from services.central_mirror import CentralReadOnlyMirror
from services.connection_config import ConnectionConfigService


class ControllerRanking:
    """Coordina el ranking, la evidencia y sus exportaciones."""

    def __init__(self):
        self.central = ConnectionConfigService.load().is_central
        self.modelo = None if self.central else Ranking()
        self.resultados = []
        self.filtros = {}

    @staticmethod
    def _model():
        return Ranking()

    def cargar_catalogos(self):
        if self.central:
            with CentralReadOnlyMirror.environment():
                return self._model().catalogos()
        return self.modelo.catalogos()

    def generar(self, filtros):
        self.filtros = dict(filtros or {})
        if self.central:
            with CentralReadOnlyMirror.environment(force=True):
                modelo = self._model()
                self.resultados = modelo.generar(self.filtros)
        else:
            self.resultados = self.modelo.generar(self.filtros)
        return self.resultados

    def resumen(self, resultados=None):
        datos = self.resultados if resultados is None else resultados
        return Ranking.resumen(list(datos))

    def obtener_evidencias(self, id_colaborador):
        if self.central:
            with CentralReadOnlyMirror.environment():
                modelo = self._model()
                modelo.ultimos_filtros = dict(self.filtros)
                return modelo.obtener_evidencias(id_colaborador)
        return self.modelo.obtener_evidencias(id_colaborador)

    def _evidencias_multiples(self, ids):
        if self.central:
            with CentralReadOnlyMirror.environment():
                modelo = self._model()
                modelo.ultimos_filtros = dict(self.filtros)
                return modelo.obtener_evidencias_multiples(ids)
        return self.modelo.obtener_evidencias_multiples(ids)

    def exportar_excel(self, resultados=None):
        datos = list(self.resultados if resultados is None else resultados)
        evidencias = self._evidencias_multiples(
            [item["id_colaborador"] for item in datos]
        )
        return generar_ranking_tecnico_excel(datos, self.filtros, evidencias)

    def exportar_bolsa_planificador(self, resultados=None):
        datos = list(self.resultados if resultados is None else resultados)
        return generar_bolsa_planificador_excel(datos)
