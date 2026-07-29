from contextlib import contextmanager

from models.ficha_colaborador import FichaColaborador
from reports.ficha_colaborador_excel import generar_ficha_colaborador_excel
from reports.hoja_vida_pdf import generar_hoja_vida_pdf
from services.central_mirror import CentralReadOnlyMirror
from services.connection_config import ConnectionConfigService


class ControllerFichaColaborador:
    """Prepara la ficha técnica desde SQLite local o desde la fotografía central."""

    FORMATOS_FECHA = (
        ("%Y-%m-%d", "%d-%m-%Y"),
        ("%d-%m-%Y", "%d-%m-%Y"),
    )

    def __init__(self):
        self.central = ConnectionConfigService.load().is_central
        self.modelo = None if self.central else FichaColaborador()

    @contextmanager
    def _modelo_activo(self, force=False):
        if self.central:
            with CentralReadOnlyMirror.environment(force=force):
                yield FichaColaborador()
        else:
            yield self.modelo

    @classmethod
    def _mostrar_fecha(cls, valor):
        if valor is None or str(valor).strip() == "":
            return "-"
        return str(valor).strip()

    @staticmethod
    def _texto(valor, defecto="-"):
        if valor is None or str(valor).strip() == "":
            return defecto
        return str(valor).strip()

    @staticmethod
    def _numero(valor, defecto=0):
        if valor is None or str(valor).strip() == "":
            return defecto
        try:
            numero = float(valor)
            return int(numero) if numero.is_integer() else numero
        except (TypeError, ValueError):
            return valor

    def cargar(self, id_colaborador):
        try:
            id_colaborador = int(id_colaborador)
        except (TypeError, ValueError) as error:
            raise ValueError("El colaborador seleccionado no es válido.") from error

        if id_colaborador <= 0:
            raise ValueError("El colaborador seleccionado no es válido.")

        with self._modelo_activo(force=True) as modelo:
            return self._cargar_desde_modelo(modelo, id_colaborador)

    def _cargar_desde_modelo(self, modelo, id_colaborador):
        fila = modelo.obtener_colaborador(id_colaborador)
        if fila is None:
            raise ValueError("No se encontró el colaborador seleccionado.")

        colaborador = {
            "id": fila[0],
            "dni": self._texto(fila[1]),
            "nombres": self._texto(fila[2]),
            "apellido_paterno": self._texto(fila[3]),
            "apellido_materno": self._texto(fila[4], ""),
            "fecha_nacimiento": self._mostrar_fecha(fila[5]),
            "correo": self._texto(fila[6]),
            "telefono": self._texto(fila[7]),
            "fecha_ingreso": self._mostrar_fecha(fila[8]),
            "estado": self._texto(fila[9], "ACTIVO").upper(),
            "fecha_creacion": self._mostrar_fecha(
                str(fila[10]).split(" ")[0] if fila[10] else None
            ),
            "fecha_actualizacion": self._mostrar_fecha(
                str(fila[11]).split(" ")[0] if fila[11] else None
            ),
        }
        colaborador["nombre_completo"] = " ".join(
            parte
            for parte in (
                colaborador["nombres"],
                colaborador["apellido_paterno"],
                colaborador["apellido_materno"],
            )
            if parte and parte != "-"
        )

        resumen_fila = modelo.obtener_resumen(id_colaborador)
        resumen = {
            "experiencias": self._numero(resumen_fila[0] if resumen_fila else 0),
            "proyectos": self._numero(resumen_fila[1] if resumen_fila else 0),
            "clientes": self._numero(resumen_fila[2] if resumen_fila else 0),
            "unidades": self._numero(resumen_fila[3] if resumen_fila else 0),
            "dias": self._numero(resumen_fila[4] if resumen_fila else 0),
            "desempeno": self._numero(resumen_fila[5] if resumen_fila else 0),
            "recomendado": self._numero(resumen_fila[6] if resumen_fila else 0),
        }

        cargo_fila = modelo.obtener_cargo_principal(id_colaborador)
        ultima_fila = modelo.obtener_ultima_experiencia(id_colaborador)
        perfil = {
            "cargo_principal": self._texto(cargo_fila[0] if cargo_fila else None),
            "especialidad_principal": self._texto(cargo_fila[1] if cargo_fila else None),
            "experiencias_cargo": self._numero(cargo_fila[2] if cargo_fila else 0),
            "dias_cargo": self._numero(cargo_fila[3] if cargo_fila else 0),
            "ultimo_proyecto": self._texto(ultima_fila[0] if ultima_fila else None),
            "ultimo_cliente": self._texto(ultima_fila[1] if ultima_fila else None),
            "ultima_unidad": self._texto(ultima_fila[2] if ultima_fila else None),
            "ultimo_cargo": self._texto(ultima_fila[3] if ultima_fila else None),
            "ultimo_supervisor": self._texto(ultima_fila[4] if ultima_fila else None),
            "ultima_fecha_inicio": self._mostrar_fecha(ultima_fila[5] if ultima_fila else None),
            "ultima_fecha_fin": self._mostrar_fecha(ultima_fila[6] if ultima_fila else None),
        }

        historial = []
        for registro in modelo.listar_historial(id_colaborador):
            historial.append(
                {
                    "id": registro[0],
                    "cliente": self._texto(registro[1]),
                    "unidad": self._texto(registro[2]),
                    "codigo_contrato": self._texto(registro[3]),
                    "contrato": self._texto(registro[4]),
                    "codigo_proyecto": self._texto(registro[5]),
                    "proyecto": self._texto(registro[6]),
                    "especialidad": self._texto(registro[7]),
                    "cargo": self._texto(registro[8]),
                    "fecha_inicio": self._mostrar_fecha(registro[9]),
                    "fecha_fin": self._mostrar_fecha(registro[10]),
                    "dias": self._numero(registro[11]),
                    "turno": self._texto(registro[12]),
                    "supervisor": self._texto(registro[13]),
                    "planificador": self._texto(registro[14]),
                    "residente": self._texto(registro[15]),
                    "desempeno": self._numero(registro[16], "-"),
                    "calificacion_tecnica": self._numero(registro[17], "-"),
                    "calificacion_seguridad": self._numero(registro[18], "-"),
                    "calificacion_disciplina": self._numero(registro[19], "-"),
                    "recomendado": self._texto(registro[20]),
                    "motivo_salida": self._texto(registro[21]),
                    "observaciones": self._texto(registro[22], "Sin observaciones"),
                    "estado": self._texto(registro[23], "ACTIVO"),
                }
            )

        return {
            "colaborador": colaborador,
            "resumen": resumen,
            "perfil": perfil,
            "historial": historial,
        }

    def exportar_pdf(self, id_colaborador):
        datos = self.cargar(id_colaborador)
        if not datos["historial"]:
            raise ValueError(
                "El colaborador todavía no tiene experiencias para generar el PDF."
            )
        if self.central:
            with CentralReadOnlyMirror.environment():
                return generar_hoja_vida_pdf(datos["colaborador"]["dni"])
        return generar_hoja_vida_pdf(datos["colaborador"]["dni"])

    def exportar_excel(self, id_colaborador):
        datos = self.cargar(id_colaborador)
        return generar_ficha_colaborador_excel(datos)
