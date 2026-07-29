from datetime import datetime

from models.historial_tecnico import HistorialTecnico
from models.equipo import Equipo
from models.actividad_tecnica import ActividadTecnica


class ControllerHistorialTecnico:
    FORMATO_UI = "%d-%m-%Y"
    FORMATO_BD = "%Y-%m-%d"

    def __init__(self):
        self.modelo = HistorialTecnico()
        self.equipos = Equipo()
        self.actividades = ActividadTecnica()

    def listar(self, id_participacion):
        filas = self.modelo.listar_por_participacion(id_participacion)
        salida = []
        for fila in filas:
            fila = list(fila)
            fila[8] = self._fecha_a_ui(fila[8])
            salida.append(tuple(fila))
        return salida

    def obtener_por_id(self, id_historial):
        fila = self.modelo.obtener_por_id(id_historial)
        if fila is None:
            return None
        fila = list(fila)
        fila[4] = self._fecha_a_ui(fila[4])
        return tuple(fila)

    def listar_actividades(self):
        return self.actividades.listar_activos()

    def listar_equipos(self):
        return self.equipos.listar_activos()

    def registrar(self, id_participacion, id_actividad, id_equipo, fecha_actividad, horas, rol, resultado, observaciones):
        return self.modelo.registrar(
            id_participacion,
            id_actividad,
            id_equipo,
            self._fecha_a_bd(fecha_actividad),
            horas,
            rol,
            resultado,
            observaciones,
        )

    def actualizar(self, id_historial, id_participacion, id_actividad, id_equipo, fecha_actividad, horas, rol, resultado, observaciones):
        return self.modelo.actualizar(
            id_historial,
            id_participacion,
            id_actividad,
            id_equipo,
            self._fecha_a_bd(fecha_actividad),
            horas,
            rol,
            resultado,
            observaciones,
        )

    def eliminar(self, id_historial):
        if not id_historial:
            raise ValueError("Debe seleccionar un detalle técnico.")
        return self.modelo.eliminar(id_historial)

    def resumen(self, id_participacion):
        return self.modelo.resumen_participacion(id_participacion)

    @classmethod
    def _fecha_a_bd(cls, fecha):
        fecha = (fecha or "").strip()
        if not fecha:
            return None
        try:
            return datetime.strptime(fecha, cls.FORMATO_UI).strftime(cls.FORMATO_BD)
        except ValueError as error:
            raise ValueError("La fecha debe tener formato DD-MM-AAAA.") from error

    @classmethod
    def _fecha_a_ui(cls, fecha):
        fecha = (fecha or "").strip()
        if not fecha:
            return ""
        try:
            return datetime.strptime(fecha, cls.FORMATO_BD).strftime(cls.FORMATO_UI)
        except ValueError:
            return fecha
