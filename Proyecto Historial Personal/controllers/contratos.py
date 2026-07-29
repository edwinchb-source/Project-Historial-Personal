from models.cliente import Cliente
from models.contrato import Contrato
from services.catalogo_central_gateway import CatalogoCentralGateway


class ControllerContratos:
    def __init__(self):
        self.modelo = Contrato()
        self.modelo_cliente = Cliente()

    @staticmethod
    def _central():
        return CatalogoCentralGateway.is_central()

    def listar(self):
        if self._central():
            return CatalogoCentralGateway.contratos()
        return self.modelo.listar()

    def buscar(self, texto):
        texto = texto.strip()
        if not texto:
            return self.listar()
        if self._central():
            return CatalogoCentralGateway.contratos(texto)
        return self.modelo.buscar(texto)

    def obtener_por_id(self, id_contrato):
        if self._central():
            return CatalogoCentralGateway.contrato(id_contrato)
        return self.modelo.obtener_por_id(id_contrato)

    def clientes_combo(self):
        if self._central():
            return CatalogoCentralGateway.clientes()
        return self.modelo_cliente.listar()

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
        if self._central():
            CatalogoCentralGateway.create_raw(
                "contratos",
                self._payload(
                    id_cliente, codigo, nombre, tipo_contrato, fecha_inicio, fecha_fin, estado
                ),
            )
            return True
        return self.modelo.registrar(
            id_cliente, codigo, nombre, tipo_contrato, fecha_inicio, fecha_fin, estado
        )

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
        if self._central():
            CatalogoCentralGateway.update_raw(
                "contratos",
                id_contrato,
                self._payload(
                    id_cliente, codigo, nombre, tipo_contrato, fecha_inicio, fecha_fin, estado
                ),
            )
            return True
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

    def eliminar(self, id_contrato):
        if self._central():
            contrato = self.obtener_por_id(id_contrato)
            if contrato is None:
                raise ValueError("El contrato seleccionado no existe.")
            CatalogoCentralGateway.update_raw(
                "contratos",
                id_contrato,
                self._payload(
                    contrato[1], contrato[2], contrato[3], contrato[4],
                    contrato[5], contrato[6], "INACTIVO"
                ),
            )
            return True
        return self.modelo.eliminar(id_contrato)

    def buscar_por_codigo(self, codigo):
        codigo = codigo.strip()
        if not codigo:
            return None
        if self._central():
            return CatalogoCentralGateway.contrato_por_codigo(codigo)
        return self.modelo.buscar_por_codigo(codigo)

    def refrescar(self):
        return self.listar()

    @staticmethod
    def _payload(id_cliente, codigo, nombre, tipo_contrato, fecha_inicio, fecha_fin, estado):
        codigo = str(codigo or "").strip().upper()
        nombre = str(nombre or "").strip()
        tipo_contrato = str(tipo_contrato or "").strip()
        if not codigo:
            raise ValueError("El código es obligatorio.")
        if not nombre:
            raise ValueError("El nombre es obligatorio.")
        if not tipo_contrato:
            raise ValueError("El tipo de contrato es obligatorio.")
        if not fecha_inicio or not fecha_fin:
            raise ValueError("Las fechas de inicio y fin son obligatorias.")
        return {
            "id_client": int(id_cliente),
            "code": codigo,
            "name": nombre,
            "contract_type": tipo_contrato,
            "start_date": str(fecha_inicio),
            "end_date": str(fecha_fin),
            "status": str(estado or "ACTIVO").upper(),
        }
