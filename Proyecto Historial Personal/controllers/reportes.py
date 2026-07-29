from reports.excel import generar_excel
from reports.pdf import generar_pdf
from reports.hoja_vida_pdf import generar_hoja_vida_pdf
from models.colaborador import Colaborador
from services.central_mirror import CentralReadOnlyMirror
from services.connection_config import ConnectionConfigService


class ControllerReportes:
    def __init__(self):
        self.central = ConnectionConfigService.load().is_central
        self.modelo_colaborador = None if self.central else Colaborador()

    def listar_colaboradores(self):
        if self.central:
            with CentralReadOnlyMirror.environment(force=True):
                return Colaborador().listar()
        return self.modelo_colaborador.listar()

    def generar_dashboard_excel(self):
        if self.central:
            with CentralReadOnlyMirror.environment(force=True):
                return generar_excel()
        return generar_excel()

    def generar_reporte_general_pdf(self):
        if self.central:
            with CentralReadOnlyMirror.environment(force=True):
                return generar_pdf()
        return generar_pdf()

    def generar_hoja_vida(self, dni):
        dni = (dni or "").strip()
        if not dni:
            raise ValueError("Debe seleccionar un colaborador.")
        if self.central:
            with CentralReadOnlyMirror.environment(force=True):
                return generar_hoja_vida_pdf(dni)
        return generar_hoja_vida_pdf(dni)
