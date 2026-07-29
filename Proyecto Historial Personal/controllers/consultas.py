from models.consulta_operativa import ConsultaOperativa
from reports.consultas_operativas_excel import (
    generar_bolsa_planificador_excel,
    generar_consulta_operativa_excel,
)
from services.central_mirror import CentralReadOnlyMirror
from services.connection_config import ConnectionConfigService


class ControllerConsultas:
    """Coordina filtros, evidencias y exportaciones de consultas operativas."""

    def __init__(self):
        self.central = ConnectionConfigService.load().is_central
        self.modelo = None if self.central else ConsultaOperativa()
        self.resultados = []
        self.filtros = {}

    def _central_model(self):
        CentralReadOnlyMirror.refresh()
        return ConsultaOperativa()

    def cargar_catalogos(self):
        if self.central:
            with CentralReadOnlyMirror.environment():
                return self._central_model().catalogos()
        return self.modelo.catalogos()

    def buscar(self, filtros):
        self.filtros = dict(filtros or {})
        if self.central:
            with CentralReadOnlyMirror.environment(force=True):
                self.resultados = self._central_model().buscar(self.filtros)
        else:
            self.resultados = self.modelo.buscar(self.filtros)
        return self.resultados

    def obtener_evidencias(self, id_colaborador):
        if self.central:
            with CentralReadOnlyMirror.environment():
                return self._central_model().obtener_evidencias(
                    id_colaborador, self.filtros
                )
        return self.modelo.obtener_evidencias(id_colaborador, self.filtros)

    def _evidencias_multiples(self, ids):
        if self.central:
            with CentralReadOnlyMirror.environment():
                return self._central_model().obtener_evidencias_multiples(
                    ids, self.filtros
                )
        return self.modelo.obtener_evidencias_multiples(ids, self.filtros)

    def exportar_excel(self, resultados=None):
        datos = list(self.resultados if resultados is None else resultados)
        evidencias = self._evidencias_multiples(
            [item["id_colaborador"] for item in datos]
        )
        return generar_consulta_operativa_excel(datos, self.filtros, evidencias)

    def exportar_bolsa_planificador(self, resultados=None):
        datos = list(self.resultados if resultados is None else resultados)
        return generar_bolsa_planificador_excel(datos)
