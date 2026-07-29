from models.cargo import Cargo
from services.catalogo_central_gateway import CatalogoCentralGateway


class ControllerCargos:
    def __init__(self):
        self.modelo = Cargo()

    @staticmethod
    def _central():
        return CatalogoCentralGateway.is_central()

    def listar(self):
        if self._central():
            return CatalogoCentralGateway.cargos()
        return self.modelo.listar()

    def buscar(self, texto):
        texto = texto.strip()
        if not texto:
            return self.listar()
        if self._central():
            return CatalogoCentralGateway.cargos(texto)
        return self.modelo.buscar(texto)

    def obtener_por_id(self, id_cargo):
        if not id_cargo:
            raise ValueError("Debe indicar un cargo.")
        if self._central():
            return CatalogoCentralGateway.cargo(id_cargo)
        return self.modelo.obtener_por_id(id_cargo)

    def obtener_por_codigo(self, codigo):
        codigo = codigo.strip().upper()
        if not codigo:
            raise ValueError("Debe indicar un código.")
        if self._central():
            return CatalogoCentralGateway.cargo_por_codigo(codigo)
        return self.modelo.obtener_por_codigo(codigo)

    def registrar(
        self,
        id_especialidad,
        codigo,
        nombre,
        categoria,
        descripcion,
        estado="ACTIVO",
    ):
        datos = self._validar(id_especialidad, codigo, nombre, categoria, descripcion, estado)
        if self.obtener_por_codigo(datos["code"]):
            raise ValueError("El código ya existe.")
        if self._central():
            CatalogoCentralGateway.create_raw("cargos", datos)
            return True
        return self.modelo.registrar(
            id_especialidad, codigo, nombre, categoria, descripcion, estado
        )

    def actualizar(
        self,
        id_cargo,
        id_especialidad,
        codigo,
        nombre,
        categoria,
        descripcion,
        estado="ACTIVO",
    ):
        datos = self._validar(id_especialidad, codigo, nombre, categoria, descripcion, estado)
        existente = self.obtener_por_codigo(datos["code"])
        if existente and int(existente[0]) != int(id_cargo):
            raise ValueError("El código ya existe.")
        if self._central():
            CatalogoCentralGateway.update_raw("cargos", id_cargo, datos)
            return True
        return self.modelo.actualizar(
            id_cargo, id_especialidad, codigo, nombre, categoria, descripcion, estado
        )

    def eliminar(self, id_cargo):
        if not id_cargo:
            raise ValueError("Debe seleccionar un cargo.")
        if self._central():
            actual = self.obtener_por_id(id_cargo)
            CatalogoCentralGateway.update_raw(
                "cargos",
                id_cargo,
                {
                    "id_specialty": actual[1],
                    "code": actual[2],
                    "name": actual[3],
                    "category": actual[4],
                    "description": actual[5],
                    "status": "INACTIVO",
                },
            )
            return True
        return self.modelo.eliminar(id_cargo)

    def refrescar(self):
        return self.listar()

    @staticmethod
    def _validar(id_especialidad, codigo, nombre, categoria, descripcion, estado):
        if not id_especialidad:
            raise ValueError("Debe seleccionar una especialidad.")
        codigo = str(codigo or "").strip().upper()
        nombre = str(nombre or "").strip()
        categoria = str(categoria or "").strip()
        descripcion = str(descripcion or "").strip()
        if not codigo:
            raise ValueError("Debe ingresar el código.")
        if not nombre:
            raise ValueError("Debe ingresar el nombre.")
        if not categoria:
            raise ValueError("Debe ingresar la categoría.")
        return {
            "id_specialty": int(id_especialidad),
            "code": codigo,
            "name": nombre,
            "category": categoria,
            "description": descripcion,
            "status": str(estado or "ACTIVO").upper(),
        }
