from models.participacion import Participacion
from models.colaborador import Colaborador


class ControllerCuadrilla:

    def __init__(self):

        self.modelo_participacion = Participacion()

        self.modelo_colaborador = Colaborador()

    # =====================================================
    # LISTAR COLABORADORES (PARA ELEGIR LA CUADRILLA)
    # =====================================================

    def listar_colaboradores(self):

        return self.modelo_colaborador.listar()

    # =====================================================
    # PERFIL DE UN COLABORADOR
    # =====================================================

    def perfil(
        self,
        dni,
    ):

        return self.modelo_participacion.perfil_colaborador(
            dni,
        )

    # =====================================================
    # PERFILES DE VARIOS COLABORADORES (LA CUADRILLA)
    # =====================================================

    def perfiles(
        self,
        lista_dni,
    ):

        resultado = []

        for dni in lista_dni:

            perfil = self.perfil(dni)

            if perfil is not None:

                resultado.append(perfil)

        return resultado
