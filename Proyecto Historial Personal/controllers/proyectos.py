from models.proyecto import Proyecto
from services.workforce_central_gateway import WorkforceCentralGateway


class ControllerProyectos:
    def __init__(self):
        self.modelo = None if self._central() else Proyecto()

    @staticmethod
    def _central():
        return WorkforceCentralGateway.is_central()

    def listar(self):
        if self._central():
            return WorkforceCentralGateway.projects()
        return self.modelo.listar()

    def buscar(self, texto):
        texto = str(texto or "").strip()
        if self._central():
            return WorkforceCentralGateway.projects(texto)
        return self.modelo.buscar(texto) if texto else self.modelo.listar()

    def obtener_por_id(self, id_proyecto):
        if not id_proyecto:
            raise ValueError("Debe seleccionar un proyecto.")
        if self._central():
            return WorkforceCentralGateway.project(id_proyecto)
        return self.modelo.obtener_por_id(id_proyecto)

    def obtener_por_codigo(self, codigo):
        codigo = str(codigo or "").strip()
        if not codigo:
            raise ValueError("Debe ingresar el código.")
        if self._central():
            return WorkforceCentralGateway.project_by_code(codigo)
        return self.modelo.obtener_por_codigo(codigo)

    @staticmethod
    def _payload(id_contrato, id_unidad, codigo, nombre, fecha_inicio, fecha_fin, estado):
        codigo = str(codigo or "").strip().upper()
        nombre = str(nombre or "").strip()
        if not codigo:
            raise ValueError("El código del proyecto es obligatorio.")
        if not nombre:
            raise ValueError("El nombre del proyecto es obligatorio.")
        return {
            "id_contract": int(id_contrato),
            "id_unit": int(id_unidad),
            "code": codigo,
            "name": nombre,
            "start_date": str(fecha_inicio or "").strip(),
            "end_date": str(fecha_fin or "").strip(),
            "status": str(estado or "ACTIVO").strip().upper(),
        }

    def registrar(self, id_contrato, id_unidad, codigo, nombre, fecha_inicio, fecha_fin, estado="ACTIVO"):
        codigo = str(codigo or "").strip().upper()
        if self.obtener_por_codigo(codigo):
            raise ValueError("El código del proyecto ya existe.")
        if self._central():
            WorkforceCentralGateway.create_project(
                self._payload(id_contrato, id_unidad, codigo, nombre, fecha_inicio, fecha_fin, estado)
            )
            return True
        return self.modelo.registrar(id_contrato, id_unidad, codigo, str(nombre or "").strip(), fecha_inicio, fecha_fin, estado)

    def actualizar(self, id_proyecto, id_contrato, id_unidad, codigo, nombre, fecha_inicio, fecha_fin, estado="ACTIVO"):
        codigo = str(codigo or "").strip().upper()
        existente = self.obtener_por_codigo(codigo)
        if existente and int(existente[0]) != int(id_proyecto):
            raise ValueError("El código del proyecto ya existe.")
        if self._central():
            WorkforceCentralGateway.update_project(
                id_proyecto,
                self._payload(id_contrato, id_unidad, codigo, nombre, fecha_inicio, fecha_fin, estado),
            )
            return True
        return self.modelo.actualizar(id_proyecto, id_contrato, id_unidad, codigo, str(nombre or "").strip(), fecha_inicio, fecha_fin, estado)

    def eliminar(self, id_proyecto):
        if not id_proyecto:
            raise ValueError("Debe seleccionar un proyecto.")
        if self._central():
            actual = WorkforceCentralGateway.project(id_proyecto)
            if not actual:
                raise ValueError("El proyecto no existe.")
            WorkforceCentralGateway.update_project(
                id_proyecto,
                self._payload(actual[1], actual[2], actual[3], actual[4], actual[5], actual[6], "INACTIVO"),
            )
            return True
        return self.modelo.eliminar(id_proyecto)

    def refrescar(self):
        return self.listar()
