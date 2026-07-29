from models.equipo import Equipo
from models.actividad_tecnica import ActividadTecnica
from services.technical_central_gateway import TechnicalCentralGateway


class ControllerCatalogoTecnico:
    """Coordina catálogos técnicos locales o centrales sin mezclar fuentes."""

    def __init__(self):
        central = self._central()
        self.equipos = None if central else Equipo()
        self.actividades = None if central else ActividadTecnica()

    @staticmethod
    def _central():
        return TechnicalCentralGateway.is_central()

    # EQUIPOS
    def listar_equipos(self):
        if self._central():
            return TechnicalCentralGateway.equipment()
        return self.equipos.listar()

    def listar_equipos_activos(self):
        if self._central():
            return TechnicalCentralGateway.equipment(only_active=True)
        return self.equipos.listar_activos()

    def buscar_equipos(self, texto):
        if self._central():
            return TechnicalCentralGateway.equipment(str(texto or "").strip())
        return self.equipos.buscar(texto)

    def obtener_equipo(self, id_equipo):
        if not id_equipo:
            raise ValueError("Debe seleccionar un equipo.")
        if self._central():
            return TechnicalCentralGateway.equipment_item(id_equipo)
        return self.equipos.obtener_por_id(id_equipo)

    @staticmethod
    def _payload_equipo(datos):
        return {
            "code": str(datos.get("codigo") or "").strip().upper(),
            "name": str(datos.get("nombre") or "").strip(),
            "equipment_type": str(datos.get("tipo_equipo") or "").strip(),
            "manufacturer": str(datos.get("fabricante") or "").strip(),
            "model": str(datos.get("modelo") or "").strip(),
            "description": str(datos.get("descripcion") or "").strip(),
            "status": str(datos.get("estado") or "ACTIVO").strip().upper(),
        }

    def registrar_equipo(self, **datos):
        if self._central():
            TechnicalCentralGateway.create_equipment(self._payload_equipo(datos))
            return True
        return self.equipos.registrar(**datos)

    def actualizar_equipo(self, id_equipo, **datos):
        if not id_equipo:
            raise ValueError("Debe seleccionar un equipo.")
        if self._central():
            TechnicalCentralGateway.update_equipment(id_equipo, self._payload_equipo(datos))
            return True
        return self.equipos.actualizar(id_equipo, **datos)

    def cambiar_estado_equipo(self, id_equipo, estado):
        if not id_equipo:
            raise ValueError("Debe seleccionar un equipo.")
        if self._central():
            row = self.obtener_equipo(id_equipo)
            TechnicalCentralGateway.update_equipment(
                id_equipo,
                {
                    "code": row[1],
                    "name": row[2],
                    "equipment_type": row[3],
                    "manufacturer": row[4],
                    "model": row[5],
                    "description": row[6],
                    "status": str(estado or "ACTIVO").upper(),
                },
            )
            return True
        return self.equipos.cambiar_estado(id_equipo, estado)

    # ACTIVIDADES
    def listar_actividades(self):
        if self._central():
            return TechnicalCentralGateway.activities()
        return self.actividades.listar()

    def listar_actividades_activas(self):
        if self._central():
            return TechnicalCentralGateway.activities(only_active=True)
        return self.actividades.listar_activos()

    def buscar_actividades(self, texto):
        if self._central():
            return TechnicalCentralGateway.activities(str(texto or "").strip())
        return self.actividades.buscar(texto)

    def obtener_actividad(self, id_actividad):
        if not id_actividad:
            raise ValueError("Debe seleccionar una actividad técnica.")
        if self._central():
            return TechnicalCentralGateway.activity(id_actividad)
        return self.actividades.obtener_por_id(id_actividad)

    @staticmethod
    def _payload_actividad(datos):
        return {
            "code": str(datos.get("codigo") or "").strip().upper(),
            "name": str(datos.get("nombre") or "").strip(),
            "activity_type": str(datos.get("tipo_actividad") or "").strip(),
            "criticality": str(datos.get("criticidad") or "NO APLICA").strip().upper(),
            "description": str(datos.get("descripcion") or "").strip(),
            "status": str(datos.get("estado") or "ACTIVO").strip().upper(),
        }

    def registrar_actividad(self, **datos):
        if self._central():
            TechnicalCentralGateway.create_activity(self._payload_actividad(datos))
            return True
        return self.actividades.registrar(**datos)

    def actualizar_actividad(self, id_actividad, **datos):
        if not id_actividad:
            raise ValueError("Debe seleccionar una actividad técnica.")
        if self._central():
            TechnicalCentralGateway.update_activity(
                id_actividad,
                self._payload_actividad(datos),
            )
            return True
        return self.actividades.actualizar(id_actividad, **datos)

    def cambiar_estado_actividad(self, id_actividad, estado):
        if not id_actividad:
            raise ValueError("Debe seleccionar una actividad técnica.")
        if self._central():
            row = self.obtener_actividad(id_actividad)
            TechnicalCentralGateway.update_activity(
                id_actividad,
                {
                    "code": row[1],
                    "name": row[2],
                    "activity_type": row[3],
                    "criticality": row[4],
                    "description": row[5],
                    "status": str(estado or "ACTIVO").upper(),
                },
            )
            return True
        return self.actividades.cambiar_estado(id_actividad, estado)
