from models.cliente import Cliente
from services.catalogo_central_gateway import CatalogoCentralGateway


class ControllerClientes:
    def __init__(self):
        self.modelo = Cliente()

    @staticmethod
    def _central():
        return CatalogoCentralGateway.is_central()

    def listar(self):
        if self._central():
            return CatalogoCentralGateway.clientes()
        return self.modelo.listar()

    def buscar(self, texto):
        texto = texto.strip()
        if not texto:
            return self.listar()
        if self._central():
            return CatalogoCentralGateway.clientes(texto)
        return self.modelo.buscar(texto)

    def obtener_por_id(self, id_cliente):
        if self._central():
            return CatalogoCentralGateway.cliente(id_cliente)
        return self.modelo.obtener_por_id(id_cliente)

    def buscar_por_codigo(self, codigo):
        if self._central():
            return CatalogoCentralGateway.cliente_por_codigo(codigo)
        return self.modelo.buscar_por_codigo(codigo)

    @staticmethod
    def _validar(codigo, nombre, razon_social, ruc):
        codigo = codigo.strip().upper()
        nombre = nombre.strip()
        razon_social = razon_social.strip()
        ruc = ruc.strip()
        if not codigo:
            raise ValueError("Debe ingresar el código.")
        if not nombre:
            raise ValueError("Debe ingresar el nombre.")
        if not razon_social:
            raise ValueError("Debe ingresar la razón social.")
        if len(ruc) != 11 or not ruc.isdigit():
            raise ValueError("El RUC debe tener 11 dígitos numéricos.")
        return codigo, nombre, razon_social, ruc

    def registrar(self, codigo, nombre, razon_social, ruc):
        codigo, nombre, razon_social, ruc = self._validar(
            codigo, nombre, razon_social, ruc
        )
        if self.buscar_por_codigo(codigo):
            raise ValueError("El código ya existe.")
        if self._central():
            CatalogoCentralGateway.create_raw(
                "clientes",
                {
                    "code": codigo,
                    "name": nombre,
                    "legal_name": razon_social,
                    "tax_id": ruc,
                    "status": "ACTIVO",
                },
            )
        else:
            self.modelo.registrar(codigo, nombre, razon_social, ruc)
        return True

    def actualizar(
        self,
        id_cliente,
        codigo,
        nombre,
        razon_social,
        ruc,
        estado="ACTIVO",
    ):
        codigo, nombre, razon_social, ruc = self._validar(
            codigo, nombre, razon_social, ruc
        )
        cliente = self.buscar_por_codigo(codigo)
        if cliente is not None and int(cliente[0]) != int(id_cliente):
            raise ValueError("El código ya pertenece a otro cliente.")
        if self._central():
            CatalogoCentralGateway.update_raw(
                "clientes",
                id_cliente,
                {
                    "code": codigo,
                    "name": nombre,
                    "legal_name": razon_social,
                    "tax_id": ruc,
                    "status": estado,
                },
            )
        else:
            self.modelo.actualizar(
                id_cliente, codigo, nombre, razon_social, ruc, estado
            )
        return True

    def eliminar(self, id_cliente):
        if self._central():
            actual = CatalogoCentralGateway.get_raw("clientes", id_cliente)
            CatalogoCentralGateway.update_raw(
                "clientes",
                id_cliente,
                {
                    "code": actual.get("code", ""),
                    "name": actual.get("name", ""),
                    "legal_name": actual.get("legal_name", ""),
                    "tax_id": actual.get("tax_id", ""),
                    "status": "INACTIVO",
                },
            )
        else:
            self.modelo.eliminar(id_cliente)
        return True
