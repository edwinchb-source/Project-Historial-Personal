from models.contrato import Contrato
from models.cliente import Cliente


class ControllerContratos:

    def __init__(self):

        self.modelo = Contrato()

        self.modelo_cliente = Cliente()

    # =====================================================
    # LISTAR
    # =====================================================

    def listar(self):

        return self.modelo.listar()

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar(
        self,
        texto,
    ):

        texto = texto.strip()

        if texto == "":

            return self.listar()

        return self.modelo.buscar(
            texto
        )

    # =====================================================
    # CLIENTES
    # =====================================================

    def clientes_combo(self):

        return self.modelo_cliente.listar()

    # =====================================================
    # OBTENER CONTRATO
    # =====================================================

    def obtener_por_id(
        self,
        id_contrato,
    ):

        return self.modelo.obtener_por_id(
            id_contrato
        )
    
