from models.consulta_operativa import ConsultaOperativa
from reports.consultas_operativas_excel import (
    generar_bolsa_planificador_excel,
    generar_consulta_operativa_excel,
)


class ControllerConsultas:
    """Coordina filtros, evidencias y exportaciones de consultas operativas."""

    def __init__(self):
        self.modelo = ConsultaOperativa()
        self.resultados = []
        self.filtros = {}

    def cargar_catalogos(self):
        return self.modelo.catalogos()

    def buscar(self, filtros):
        self.filtros = dict(filtros or {})
        self.resultados = self.modelo.buscar(self.filtros)
        return self.resultados

    def obtener_evidencias(self, id_colaborador):
        return self.modelo.obtener_evidencias(id_colaborador, self.filtros)

    def exportar_excel(self, resultados=None):
        datos = list(self.resultados if resultados is None else resultados)
        evidencias = self.modelo.obtener_evidencias_multiples(
            [item["id_colaborador"] for item in datos],
            self.filtros,
        )
        return generar_consulta_operativa_excel(
            datos,
            self.filtros,
            evidencias,
        )

    def exportar_bolsa_planificador(self, resultados=None):
        datos = list(self.resultados if resultados is None else resultados)
        return generar_bolsa_planificador_excel(datos)
