from services.planificador_cuadrillas import PlanificadorCuadrillasService


class ControllerPlanificadorCuadrillas:

    def __init__(self):
        self.servicio = PlanificadorCuadrillasService()

    def validar_actividad(self, actividad):
        return self.servicio.validar_actividad(actividad)

    def validar_requerimiento(self, requerimiento):
        return self.servicio.validar_requerimiento(requerimiento)

    def cargar_candidatos_excel(self, ruta):
        return self.servicio.cargar_candidatos_excel(ruta)

    def distribuir(self, actividades, candidatos, asignaciones_bloqueadas=None):
        return self.servicio.distribuir(
            actividades,
            candidatos,
            asignaciones_bloqueadas=asignaciones_bloqueadas,
        )

    def candidatos_disponibles_para_slot(
        self,
        actividad,
        candidatos,
        asignaciones,
        excluir_asignacion_id=None,
    ):
        return self.servicio.candidatos_disponibles_para_slot(
            actividad,
            candidatos,
            asignaciones,
            excluir_asignacion_id=excluir_asignacion_id,
        )

    def guardar_borrador(self, ruta, plan):
        return self.servicio.guardar_borrador(ruta, plan)

    def abrir_borrador(self, ruta):
        return self.servicio.abrir_borrador(ruta)

    def nuevo_id(self, prefijo):
        return self.servicio.nuevo_id(prefijo)

    def evaluar_candidato_para_asignacion(
        self,
        candidato,
        actividad,
        requerimiento,
        asignaciones=None,
    ):
        return self.servicio.evaluar_candidato_para_asignacion(
            candidato,
            actividad,
            requerimiento,
            asignaciones=asignaciones,
        )

    def construir_resumen(self, actividades, candidatos, asignaciones, vacantes):
        return self.servicio.construir_resumen(
            actividades, candidatos, asignaciones, vacantes
        )
