from models.especialidad import Especialidad
from services.catalogo_central_gateway import CatalogoCentralGateway


class ControllerEspecialidades:
    def __init__(self):
        self.modelo = Especialidad()

    @staticmethod
    def _central():
        return CatalogoCentralGateway.is_central()

    def listar(self):
        if self._central():
            return CatalogoCentralGateway.especialidades()
        return self.modelo.listar()

    def buscar(self, texto):
        texto = texto.strip()
        if not texto:
            return self.listar()
        if self._central():
            return CatalogoCentralGateway.especialidades(texto)
        return self.modelo.buscar(texto)

    def obtener_por_id(self, id_especialidad):
        if not id_especialidad:
            raise ValueError("Debe indicar una especialidad.")
        if self._central():
            return CatalogoCentralGateway.especialidad(id_especialidad)
        return self.modelo.obtener_por_id(id_especialidad)

    def obtener_por_codigo(self, codigo):
        codigo = codigo.strip().upper()
        if not codigo:
            raise ValueError("Debe indicar un código.")
        if self._central():
            return CatalogoCentralGateway.especialidad_por_codigo(codigo)
        return self.modelo.obtener_por_codigo(codigo)

    def registrar(self, codigo, nombre, descripcion):
        codigo, nombre, descripcion = self._validar(codigo, nombre, descripcion)
        if self.obtener_por_codigo(codigo):
            raise ValueError("El código ya existe.")
        if self._central():
            CatalogoCentralGateway.create_raw(
                "especialidades",
                {"code": codigo, "name": nombre, "description": descripcion, "status": "ACTIVO"},
            )
            return True
        return self.modelo.registrar(codigo, nombre, descripcion)

    def actualizar(self, id_especialidad, codigo, nombre, descripcion, estado):
        codigo, nombre, descripcion = self._validar(codigo, nombre, descripcion)
        existente = self.obtener_por_codigo(codigo)
        if existente and int(existente[0]) != int(id_especialidad):
            raise ValueError("El código ya existe.")
        if self._central():
            CatalogoCentralGateway.update_raw(
                "especialidades",
                id_especialidad,
                {"code": codigo, "name": nombre, "description": descripcion, "status": estado},
            )
            return True
        return self.modelo.actualizar(id_especialidad, codigo, nombre, descripcion, estado)

    def eliminar(self, id_especialidad):
        if not id_especialidad:
            raise ValueError("Debe seleccionar una especialidad.")
        if self._central():
            actual = self.obtener_por_id(id_especialidad)
            CatalogoCentralGateway.update_raw(
                "especialidades",
                id_especialidad,
                {"code": actual[1], "name": actual[2], "description": actual[3], "status": "INACTIVO"},
            )
            return True
        return self.modelo.eliminar(id_especialidad)

    def refrescar(self):
        return self.listar()

    @staticmethod
    def _validar(codigo, nombre, descripcion):
        codigo = str(codigo or "").strip().upper()
        nombre = str(nombre or "").strip()
        descripcion = str(descripcion or "").strip()
        if not codigo:
            raise ValueError("Debe ingresar el código.")
        if not nombre:
            raise ValueError("Debe ingresar el nombre.")
        return codigo, nombre, descripcion
