from models.colaborador import Colaborador


class ControllerColaboradores:
    """Coordina la vista de colaboradores con el modelo."""

    def __init__(self):
        self.modelo = Colaborador()

    # =====================================================
    # CONSULTAS
    # =====================================================

    def listar(self, estado=None):
        return self.modelo.listar(estado)

    def listar_activos(self):
        return self.modelo.listar_activos()

    def buscar(self, texto, estado=None):
        return self.modelo.buscar((texto or "").strip(), estado)

    def obtener_por_id(self, id_colaborador):
        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")

        return self.modelo.obtener_por_id(id_colaborador)

    def obtener_por_dni(self, dni):
        dni = (dni or "").strip()
        return self.modelo.obtener_por_dni(dni) if dni else None

    def obtener_por_correo(self, correo):
        correo = (correo or "").strip()
        return self.modelo.obtener_por_correo(correo) if correo else None

    # =====================================================
    # CRUD
    # =====================================================

    def registrar(
        self,
        dni,
        nombres,
        apellido_paterno,
        apellido_materno,
        fecha_nacimiento=None,
        correo=None,
        telefono=None,
        fecha_ingreso_mainin=None,
        estado="ACTIVO",
    ):
        return self.modelo.registrar(
            dni,
            nombres,
            apellido_paterno,
            apellido_materno,
            fecha_nacimiento,
            correo,
            telefono,
            fecha_ingreso_mainin,
            estado,
        )

    def actualizar(
        self,
        id_colaborador,
        dni,
        nombres,
        apellido_paterno,
        apellido_materno,
        fecha_nacimiento=None,
        correo=None,
        telefono=None,
        fecha_ingreso_mainin=None,
        estado="ACTIVO",
    ):
        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")

        return self.modelo.actualizar(
            id_colaborador,
            dni,
            nombres,
            apellido_paterno,
            apellido_materno,
            fecha_nacimiento,
            correo,
            telefono,
            fecha_ingreso_mainin,
            estado,
        )

    # =====================================================
    # ESTADO E HISTORIAL
    # =====================================================

    def tiene_participaciones(self, id_colaborador):
        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")

        return self.modelo.tiene_participaciones(id_colaborador)

    def desactivar(self, id_colaborador):
        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")

        return self.modelo.desactivar(id_colaborador)

    def reactivar(self, id_colaborador):
        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")

        return self.modelo.reactivar(id_colaborador)

    def eliminar(self, id_colaborador):
        """Se mantiene por compatibilidad; la GUI utiliza desactivar."""

        if not id_colaborador:
            raise ValueError("Debe seleccionar un colaborador.")

        return self.modelo.eliminar(id_colaborador)

    def refrescar(self):
        return self.modelo.listar()
