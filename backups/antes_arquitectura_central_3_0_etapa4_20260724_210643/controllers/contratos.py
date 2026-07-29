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
    # OBTENER POR ID
    # =====================================================

    def obtener_por_id(
        self,
        id_contrato,
    ):

        return self.modelo.obtener_por_id(
            id_contrato
        )

    # =====================================================
    # LISTAR CLIENTES
    # =====================================================

    def clientes_combo(self):

        return self.modelo_cliente.listar()

    # =====================================================
    # REGISTRAR
    # =====================================================

    def registrar(
        self,
        id_cliente,
        codigo,
        nombre,
        tipo_contrato,
        fecha_inicio,
        fecha_fin,
        estado="ACTIVO",
    ):

        return self.modelo.registrar(
            id_cliente,
            codigo,
            nombre,
            tipo_contrato,
            fecha_inicio,
            fecha_fin,
            estado,
        )
    
    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_contrato,
        id_cliente,
        codigo,
        nombre,
        tipo_contrato,
        fecha_inicio,
        fecha_fin,
        estado="ACTIVO",
    ):

        return self.modelo.actualizar(
            id_contrato,
            id_cliente,
            codigo,
            nombre,
            tipo_contrato,
            fecha_inicio,
            fecha_fin,
            estado,
        )

    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar(
        self,
        id_contrato,
    ):

        return self.modelo.eliminar(
            id_contrato
        )

    # =====================================================
    # BUSCAR POR CÓDIGO
    # =====================================================

    def buscar_por_codigo(
        self,
        codigo,
    ):

        codigo = codigo.strip()

        if codigo == "":

            return None

        return self.modelo.buscar_por_codigo(
            codigo
        )

    # =====================================================
    # REFRESCAR
    # =====================================================

    def refrescar(self):

        return self.listar()