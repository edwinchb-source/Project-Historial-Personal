from services.planificador_cuadrillas import PlanificadorCuadrillasService
from services.central_mirror import CentralReadOnlyMirror
from services.connection_config import ConnectionConfigService


class ControllerPlanificadorCuadrillas:
    def __init__(self):
        self.central = ConnectionConfigService.load().is_central
        self.servicio = None if self.central else PlanificadorCuadrillasService()

    def _servicio_memoria(self):
        if self.servicio is None:
            if self.central:
                with CentralReadOnlyMirror.environment():
                    self.servicio = PlanificadorCuadrillasService()
            else:
                self.servicio = PlanificadorCuadrillasService()
        return self.servicio

    def validar_actividad(self, actividad):
        return self._servicio_memoria().validar_actividad(actividad)

    def validar_requerimiento(self, requerimiento):
        return self._servicio_memoria().validar_requerimiento(requerimiento)

    def cargar_candidatos_excel(self, ruta):
        if self.central:
            with CentralReadOnlyMirror.environment(force=True):
                self.servicio = PlanificadorCuadrillasService()
                return self.servicio.cargar_candidatos_excel(ruta)
        return self._servicio_memoria().cargar_candidatos_excel(ruta)

    def distribuir(self, actividades, candidatos, asignaciones_bloqueadas=None):
        return self._servicio_memoria().distribuir(
            actividades,
            candidatos,
            asignaciones_bloqueadas=asignaciones_bloqueadas,
        )

    def candidatos_disponibles_para_slot(self, actividad, candidatos, asignaciones, excluir_asignacion_id=None):
        return self._servicio_memoria().candidatos_disponibles_para_slot(
            actividad,
            candidatos,
            asignaciones,
            excluir_asignacion_id=excluir_asignacion_id,
        )

    def guardar_borrador(self, ruta, plan):
        return self._servicio_memoria().guardar_borrador(ruta, plan)

    def abrir_borrador(self, ruta):
        return self._servicio_memoria().abrir_borrador(ruta)

    def nuevo_id(self, prefijo):
        return self._servicio_memoria().nuevo_id(prefijo)

    def evaluar_candidato_para_asignacion(self, candidato, actividad, requerimiento, asignaciones=None):
        return self._servicio_memoria().evaluar_candidato_para_asignacion(
            candidato,
            actividad,
            requerimiento,
            asignaciones=asignaciones,
        )

    def construir_resumen(self, actividades, candidatos, asignaciones, vacantes):
        return self._servicio_memoria().construir_resumen(
            actividades, candidatos, asignaciones, vacantes
        )
