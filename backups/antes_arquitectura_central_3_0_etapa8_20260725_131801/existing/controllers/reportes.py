from reports.excel import generar_excel
from reports.pdf import generar_pdf
from reports.hoja_vida_pdf import generar_hoja_vida_pdf

from models.colaborador import Colaborador


class ControllerReportes:

    def __init__(self):

        self.modelo_colaborador = Colaborador()

    # =====================================================
    # COLABORADORES (PARA EL COMBO DE HOJA DE VIDA)
    # =====================================================

    def listar_colaboradores(self):

        return self.modelo_colaborador.listar()

    # =====================================================
    # REPORTE GENERAL EN EXCEL
    # =====================================================

    def generar_dashboard_excel(self):

        return generar_excel()

    # =====================================================
    # REPORTE GENERAL EN PDF
    # =====================================================

    def generar_reporte_general_pdf(self):

        return generar_pdf()

    # =====================================================
    # HOJA DE VIDA DE UN COLABORADOR
    # =====================================================

    def generar_hoja_vida(
        self,
        dni,
    ):

        dni = (dni or "").strip()

        if not dni:

            raise ValueError(
                "Debe seleccionar un colaborador."
            )

        return generar_hoja_vida_pdf(dni)
