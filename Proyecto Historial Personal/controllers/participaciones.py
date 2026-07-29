from datetime import datetime

from models.participacion import Participacion
from services.workforce_central_gateway import WorkforceCentralGateway


class ControllerParticipaciones:
    """Coordina experiencias con SQLite local o PostgreSQL central."""

    FORMATO_INTERFAZ = "%d-%m-%Y"
    FORMATO_BD = "%Y-%m-%d"

    def __init__(self):
        self.modelo = None if self._central() else Participacion()

    @staticmethod
    def _central():
        return WorkforceCentralGateway.is_central()

    def _fecha_a_bd(self, valor, nombre_campo):
        if valor is None or str(valor).strip() == "":
            raise ValueError(f"{nombre_campo} es obligatoria.")
        valor = str(valor).strip()
        try:
            fecha = datetime.strptime(valor, self.FORMATO_INTERFAZ)
        except ValueError as error:
            raise ValueError(
                f"{nombre_campo} debe tener el formato DD-MM-AAAA."
            ) from error
        return fecha.strftime(self.FORMATO_BD)

    def _fecha_desde_bd(self, valor):
        if valor is None or str(valor).strip() == "":
            return ""
        valor = str(valor).strip()
        try:
            fecha = datetime.strptime(valor[:10], self.FORMATO_BD)
        except ValueError:
            return valor
        return fecha.strftime(self.FORMATO_INTERFAZ)

    def _convertir_fila_detallada(self, fila):
        if fila is None:
            return None
        datos = list(fila)
        if len(datos) > 9:
            datos[8] = self._fecha_desde_bd(datos[8])
            datos[9] = self._fecha_desde_bd(datos[9])
        return tuple(datos)

    def _convertir_fila_edicion(self, fila):
        if fila is None:
            return None
        datos = list(fila)
        if len(datos) > 5:
            datos[4] = self._fecha_desde_bd(datos[4])
            datos[5] = self._fecha_desde_bd(datos[5])
        return tuple(datos)

    def listar(self):
        datos = (
            WorkforceCentralGateway.participations()
            if self._central()
            else self.modelo.listar_detallado()
        )
        return [self._convertir_fila_detallada(fila) for fila in datos]

    def buscar(self, texto):
        texto = str(texto or "").strip()
        if not texto:
            return self.listar()
        datos = (
            WorkforceCentralGateway.participations(texto)
            if self._central()
            else self.modelo.buscar_detallado(texto)
        )
        return [self._convertir_fila_detallada(fila) for fila in datos]

    def obtener_por_id(self, id_participacion):
        if not id_participacion:
            raise ValueError("Debe seleccionar una participación.")
        fila = (
            WorkforceCentralGateway.participation(id_participacion)
            if self._central()
            else self.modelo.buscar_por_id(id_participacion)
        )
        return self._convertir_fila_edicion(fila)

    @staticmethod
    def _payload(
        id_colaborador,
        id_proyecto,
        id_cargo,
        fecha_inicio_bd,
        fecha_fin_bd,
        dias_trabajados,
        turno,
        supervisor,
        observaciones,
        desempeno,
        estado="ACTIVO",
    ):
        try:
            dias = int(dias_trabajados) if str(dias_trabajados or "").strip() else None
        except (TypeError, ValueError) as error:
            raise ValueError("Los días trabajados deben ser numéricos.") from error
        return {
            "id_collaborator": int(id_colaborador),
            "id_project": int(id_proyecto),
            "id_position": int(id_cargo),
            "start_date": fecha_inicio_bd,
            "end_date": fecha_fin_bd,
            "days_worked": dias,
            "shift": str(turno or "").strip(),
            "supervisor": str(supervisor or "").strip(),
            "observations": str(observaciones or "").strip(),
            "performance": str(desempeno or "").strip(),
            "status": str(estado or "ACTIVO").strip().upper(),
            "planner": "",
            "resident": "",
            "exit_reason": "",
            "technical_rating": None,
            "safety_rating": None,
            "discipline_rating": None,
            "recommended": "",
            "imported_activity": "",
            "allow_overlap": False,
        }

    def registrar(self, id_colaborador, id_proyecto, id_cargo, fecha_inicio, fecha_fin, dias_trabajados, turno, supervisor, observaciones, desempeno):
        fecha_inicio_bd = self._fecha_a_bd(fecha_inicio, "La fecha de inicio")
        fecha_fin_bd = self._fecha_a_bd(fecha_fin, "La fecha fin")
        if self._central():
            WorkforceCentralGateway.create_participation(
                self._payload(id_colaborador, id_proyecto, id_cargo, fecha_inicio_bd, fecha_fin_bd, dias_trabajados, turno, supervisor, observaciones, desempeno)
            )
            return True
        return self.modelo.registrar(id_colaborador, id_proyecto, id_cargo, fecha_inicio_bd, fecha_fin_bd, dias_trabajados, turno, supervisor, observaciones, desempeno)

    def actualizar(self, id_participacion, id_colaborador, id_proyecto, id_cargo, fecha_inicio, fecha_fin, dias_trabajados, turno, supervisor, observaciones, desempeno):
        fecha_inicio_bd = self._fecha_a_bd(fecha_inicio, "La fecha de inicio")
        fecha_fin_bd = self._fecha_a_bd(fecha_fin, "La fecha fin")
        if self._central():
            actual = WorkforceCentralGateway.participation_raw(id_participacion)
            payload = self._payload(id_colaborador, id_proyecto, id_cargo, fecha_inicio_bd, fecha_fin_bd, dias_trabajados, turno, supervisor, observaciones, desempeno, actual.get("status", "ACTIVO"))
            for key in (
                "planner", "resident", "exit_reason", "technical_rating",
                "safety_rating", "discipline_rating", "recommended",
                "imported_activity",
            ):
                payload[key] = actual.get(key)
            WorkforceCentralGateway.update_participation(id_participacion, payload)
            return True
        return self.modelo.actualizar(id_participacion, id_colaborador, id_proyecto, id_cargo, fecha_inicio_bd, fecha_fin_bd, dias_trabajados, turno, supervisor, observaciones, desempeno)

    def eliminar(self, id_participacion):
        if not id_participacion:
            raise ValueError("Debe seleccionar una participación.")
        if self._central():
            actual = WorkforceCentralGateway.participation_raw(id_participacion)
            payload = {
                "id_collaborator": actual["id_collaborator"],
                "id_project": actual["id_project"],
                "id_position": actual["id_position"],
                "start_date": actual.get("start_date", ""),
                "end_date": actual.get("end_date", ""),
                "days_worked": actual.get("days_worked"),
                "shift": actual.get("shift", ""),
                "supervisor": actual.get("supervisor", ""),
                "observations": actual.get("observations", ""),
                "performance": actual.get("performance", ""),
                "status": "INACTIVO",
                "planner": actual.get("planner", ""),
                "resident": actual.get("resident", ""),
                "exit_reason": actual.get("exit_reason", ""),
                "technical_rating": actual.get("technical_rating"),
                "safety_rating": actual.get("safety_rating"),
                "discipline_rating": actual.get("discipline_rating"),
                "recommended": actual.get("recommended", ""),
                "imported_activity": actual.get("imported_activity", ""),
                "allow_overlap": True,
            }
            WorkforceCentralGateway.update_participation(id_participacion, payload)
            return True
        return self.modelo.eliminar(id_participacion)

    def refrescar(self):
        return self.listar()
