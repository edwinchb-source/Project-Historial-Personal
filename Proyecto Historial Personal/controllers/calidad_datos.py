from models.calidad_datos import CalidadDatos
from reports.calidad_datos_excel import generar_informe_calidad_excel
from services.central_mirror import CentralReadOnlyMirror
from services.connection_config import ConnectionConfigService


class ControllerCalidadDatos:
    def __init__(self):
        self.central = ConnectionConfigService.load().is_central
        self.modelo = None if self.central else CalidadDatos()
        self.resultado = None

    def analizar(self):
        if self.central:
            with CentralReadOnlyMirror.environment(force=True):
                self.resultado = CalidadDatos().analizar()
        else:
            self.resultado = self.modelo.analizar()
        return self.resultado

    def filtrar(self, modulo="TODOS", severidad="TODAS", texto=""):
        if self.resultado is None:
            self.analizar()
        texto = (texto or "").strip().upper()
        salida = []
        for observacion in self.resultado["observaciones"]:
            if modulo != "TODOS" and observacion["modulo"] != modulo:
                continue
            if severidad != "TODAS" and observacion["severidad"] != severidad:
                continue
            if texto:
                bolsa = " ".join(
                    str(observacion.get(campo, ""))
                    for campo in (
                        "modulo", "codigo", "nombre_registro", "identificador",
                        "severidad", "regla", "problema", "recomendacion",
                    )
                ).upper()
                if texto not in bolsa:
                    continue
            salida.append(observacion)
        return salida

    def exportar_excel(self):
        if self.resultado is None:
            self.analizar()
        return generar_informe_calidad_excel(self.resultado)
