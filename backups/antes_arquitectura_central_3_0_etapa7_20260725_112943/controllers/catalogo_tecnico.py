from models.equipo import Equipo
from models.actividad_tecnica import ActividadTecnica


class ControllerCatalogoTecnico:
    """Coordina los catálogos de equipos y actividades técnicas."""

    def __init__(self):
        self.equipos = Equipo()
        self.actividades = ActividadTecnica()

    # EQUIPOS
    def listar_equipos(self):
        return self.equipos.listar()

    def listar_equipos_activos(self):
        return self.equipos.listar_activos()

    def buscar_equipos(self, texto):
        return self.equipos.buscar(texto)

    def obtener_equipo(self, id_equipo):
        if not id_equipo:
            raise ValueError("Debe seleccionar un equipo.")
        return self.equipos.obtener_por_id(id_equipo)

    def registrar_equipo(self, **datos):
        return self.equipos.registrar(**datos)

    def actualizar_equipo(self, id_equipo, **datos):
        if not id_equipo:
            raise ValueError("Debe seleccionar un equipo.")
        return self.equipos.actualizar(id_equipo, **datos)

    def cambiar_estado_equipo(self, id_equipo, estado):
        if not id_equipo:
            raise ValueError("Debe seleccionar un equipo.")
        return self.equipos.cambiar_estado(id_equipo, estado)

    # ACTIVIDADES
    def listar_actividades(self):
        return self.actividades.listar()

    def listar_actividades_activas(self):
        return self.actividades.listar_activos()

    def buscar_actividades(self, texto):
        return self.actividades.buscar(texto)

    def obtener_actividad(self, id_actividad):
        if not id_actividad:
            raise ValueError("Debe seleccionar una actividad técnica.")
        return self.actividades.obtener_por_id(id_actividad)

    def registrar_actividad(self, **datos):
        return self.actividades.registrar(**datos)

    def actualizar_actividad(self, id_actividad, **datos):
        if not id_actividad:
            raise ValueError("Debe seleccionar una actividad técnica.")
        return self.actividades.actualizar(id_actividad, **datos)

    def cambiar_estado_actividad(self, id_actividad, estado):
        if not id_actividad:
            raise ValueError("Debe seleccionar una actividad técnica.")
        return self.actividades.cambiar_estado(id_actividad, estado)
