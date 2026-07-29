from models.participacion import Participacion
from models.colaborador import Colaborador
from services.central_mirror import CentralReadOnlyMirror
from services.connection_config import ConnectionConfigService


class ControllerCuadrilla:
    def __init__(self):
        self.central = ConnectionConfigService.load().is_central
        self.modelo_participacion = None if self.central else Participacion()
        self.modelo_colaborador = None if self.central else Colaborador()

    def listar_colaboradores(self):
        if self.central:
            with CentralReadOnlyMirror.environment(force=True):
                return Colaborador().listar()
        return self.modelo_colaborador.listar()

    def perfil(self, dni):
        if self.central:
            with CentralReadOnlyMirror.environment():
                return Participacion().perfil_colaborador(dni)
        return self.modelo_participacion.perfil_colaborador(dni)

    def perfiles(self, lista_dni):
        resultado = []
        for dni in lista_dni:
            perfil = self.perfil(dni)
            if perfil is not None:
                resultado.append(perfil)
        return resultado
