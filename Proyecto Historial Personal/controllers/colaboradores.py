from models.colaborador import Colaborador
from services.workforce_central_gateway import WorkforceCentralGateway


class ControllerColaboradores:
    """Coordina la vista con SQLite local o la API central, nunca con ambas."""

    def __init__(self):
        self.modelo = None if self._central() else Colaborador()

    @staticmethod
    def _central():
        return WorkforceCentralGateway.is_central()

    def listar(self, estado=None):
        if self._central():
            return WorkforceCentralGateway.collaborators(status=estado)
        return self.modelo.listar(estado)

    def listar_activos(self):
        return self.listar("ACTIVO")

    def buscar(self, texto, estado=None):
        if self._central():
            return WorkforceCentralGateway.collaborators(str(texto or "").strip(), estado)
        return self.modelo.buscar((texto or "").strip(), estado)

    def obtener_por_id(self, id_colaborador):
        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")
        if self._central():
            return WorkforceCentralGateway.collaborator(id_colaborador)
        return self.modelo.obtener_por_id(id_colaborador)

    def obtener_por_dni(self, dni):
        dni = (dni or "").strip()
        if not dni:
            return None
        if self._central():
            return WorkforceCentralGateway.collaborator_by_dni(dni)
        return self.modelo.obtener_por_dni(dni)

    def obtener_por_correo(self, correo):
        correo = (correo or "").strip()
        if not correo:
            return None
        if self._central():
            return WorkforceCentralGateway.collaborator_by_email(correo)
        return self.modelo.obtener_por_correo(correo)

    @staticmethod
    def _payload(dni, nombres, apellido_paterno, apellido_materno, fecha_nacimiento, correo, telefono, fecha_ingreso_mainin, estado):
        return {
            "dni": str(dni or "").strip(),
            "first_names": str(nombres or "").strip(),
            "paternal_last_name": str(apellido_paterno or "").strip(),
            "maternal_last_name": str(apellido_materno or "").strip(),
            "birth_date": str(fecha_nacimiento or "").strip(),
            "email": str(correo or "").strip(),
            "phone": str(telefono or "").strip(),
            "mainin_join_date": str(fecha_ingreso_mainin or "").strip(),
            "status": str(estado or "ACTIVO").strip().upper(),
        }

    def registrar(self, dni, nombres, apellido_paterno, apellido_materno, fecha_nacimiento=None, correo=None, telefono=None, fecha_ingreso_mainin=None, estado="ACTIVO"):
        if self._central():
            WorkforceCentralGateway.create_collaborator(
                self._payload(dni, nombres, apellido_paterno, apellido_materno, fecha_nacimiento, correo, telefono, fecha_ingreso_mainin, estado)
            )
            return True
        return self.modelo.registrar(dni, nombres, apellido_paterno, apellido_materno, fecha_nacimiento, correo, telefono, fecha_ingreso_mainin, estado)

    def actualizar(self, id_colaborador, dni, nombres, apellido_paterno, apellido_materno, fecha_nacimiento=None, correo=None, telefono=None, fecha_ingreso_mainin=None, estado="ACTIVO"):
        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")
        if self._central():
            WorkforceCentralGateway.update_collaborator(
                id_colaborador,
                self._payload(dni, nombres, apellido_paterno, apellido_materno, fecha_nacimiento, correo, telefono, fecha_ingreso_mainin, estado),
            )
            return True
        return self.modelo.actualizar(id_colaborador, dni, nombres, apellido_paterno, apellido_materno, fecha_nacimiento, correo, telefono, fecha_ingreso_mainin, estado)

    def tiene_participaciones(self, id_colaborador):
        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")
        if self._central():
            return WorkforceCentralGateway.collaborator_has_participations(id_colaborador)
        return self.modelo.tiene_participaciones(id_colaborador)

    def _cambiar_estado_central(self, id_colaborador, estado):
        actual = self.obtener_por_id(id_colaborador)
        if not actual:
            raise ValueError("El colaborador no existe.")
        WorkforceCentralGateway.update_collaborator(
            id_colaborador,
            self._payload(actual[1], actual[2], actual[3], actual[4], actual[5], actual[6], actual[7], actual[8], estado),
        )
        return True

    def desactivar(self, id_colaborador):
        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")
        if self._central():
            return self._cambiar_estado_central(id_colaborador, "INACTIVO")
        return self.modelo.desactivar(id_colaborador)

    def reactivar(self, id_colaborador):
        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")
        if self._central():
            return self._cambiar_estado_central(id_colaborador, "ACTIVO")
        return self.modelo.reactivar(id_colaborador)

    def eliminar(self, id_colaborador):
        return self.desactivar(id_colaborador) if self._central() else self.modelo.eliminar(id_colaborador)

    def refrescar(self):
        return self.listar()
