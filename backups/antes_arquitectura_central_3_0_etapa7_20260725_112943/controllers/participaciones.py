from datetime import datetime

from models.participacion import Participacion


class ControllerParticipaciones:
    """Coordina la vista de experiencias con el modelo de participaciones.

    La interfaz trabaja con fechas en formato DD-MM-AAAA.
    El modelo y SQLite conservan el formato ISO AAAA-MM-DD para asegurar
    ordenamiento, comparaciones y validación de superposición correctos.
    """

    FORMATO_INTERFAZ = "%d-%m-%Y"
    FORMATO_BD = "%Y-%m-%d"

    def __init__(self):
        self.modelo = Participacion()

    # =====================================================
    # FECHAS
    # =====================================================

    def _fecha_a_bd(self, valor, nombre_campo):
        """Convierte DD-MM-AAAA a AAAA-MM-DD antes de llamar al modelo."""

        if valor is None or str(valor).strip() == "":
            raise ValueError(f"{nombre_campo} es obligatoria.")

        valor = str(valor).strip()

        try:
            fecha = datetime.strptime(
                valor,
                self.FORMATO_INTERFAZ,
            )
        except ValueError as error:
            raise ValueError(
                f"{nombre_campo} debe tener el formato DD-MM-AAAA."
            ) from error

        return fecha.strftime(self.FORMATO_BD)

    def _fecha_desde_bd(self, valor):
        """Convierte AAAA-MM-DD a DD-MM-AAAA para la interfaz."""

        if valor is None or str(valor).strip() == "":
            return ""

        valor = str(valor).strip()

        try:
            fecha = datetime.strptime(
                valor,
                self.FORMATO_BD,
            )
        except ValueError:
            # Mantiene el valor para no ocultar información histórica
            # que pudiera tener un formato distinto.
            return valor

        return fecha.strftime(self.FORMATO_INTERFAZ)

    def _convertir_fila_detallada(self, fila):
        """Convierte las fechas de listar_detallado/buscar_detallado."""

        if fila is None:
            return None

        datos = list(fila)

        # Estructura detallada:
        # 0 idParticipacion, 1 idColaborador, 2 idProyecto, 3 idCargo,
        # 4 colaborador, 5 proyecto, 6 cargo, 7 fechaInicio, 8 fechaFin...
        if len(datos) > 8:
            datos[7] = self._fecha_desde_bd(datos[7])
            datos[8] = self._fecha_desde_bd(datos[8])

        return tuple(datos)

    def _convertir_fila_edicion(self, fila):
        """Convierte las fechas del registro cargado para edición."""

        if fila is None:
            return None

        datos = list(fila)

        # Estructura buscar_por_id:
        # 0 idParticipacion, 1 idColaborador, 2 idProyecto, 3 idCargo,
        # 4 fechaInicio, 5 fechaFin...
        if len(datos) > 5:
            datos[4] = self._fecha_desde_bd(datos[4])
            datos[5] = self._fecha_desde_bd(datos[5])

        return tuple(datos)

    # =====================================================
    # LISTAR
    # =====================================================

    def listar(self):
        datos = self.modelo.listar_detallado()

        return [
            self._convertir_fila_detallada(fila)
            for fila in datos
        ]

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar(self, texto):
        texto = str(texto or "").strip()

        if not texto:
            return self.listar()

        datos = self.modelo.buscar_detallado(texto)

        return [
            self._convertir_fila_detallada(fila)
            for fila in datos
        ]

    # =====================================================
    # OBTENER POR ID
    # =====================================================

    def obtener_por_id(self, id_participacion):
        if not id_participacion:
            raise ValueError(
                "Debe seleccionar una participación."
            )

        fila = self.modelo.buscar_por_id(id_participacion)

        return self._convertir_fila_edicion(fila)

    # =====================================================
    # REGISTRAR
    # =====================================================

    def registrar(
        self,
        id_colaborador,
        id_proyecto,
        id_cargo,
        fecha_inicio,
        fecha_fin,
        dias_trabajados,
        turno,
        supervisor,
        observaciones,
        desempeno,
    ):
        fecha_inicio_bd = self._fecha_a_bd(
            fecha_inicio,
            "La fecha de inicio",
        )
        fecha_fin_bd = self._fecha_a_bd(
            fecha_fin,
            "La fecha fin",
        )

        return self.modelo.registrar(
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
        )

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_participacion,
        id_colaborador,
        id_proyecto,
        id_cargo,
        fecha_inicio,
        fecha_fin,
        dias_trabajados,
        turno,
        supervisor,
        observaciones,
        desempeno,
    ):
        fecha_inicio_bd = self._fecha_a_bd(
            fecha_inicio,
            "La fecha de inicio",
        )
        fecha_fin_bd = self._fecha_a_bd(
            fecha_fin,
            "La fecha fin",
        )

        return self.modelo.actualizar(
            id_participacion,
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
        )

    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar(self, id_participacion):
        if not id_participacion:
            raise ValueError(
                "Debe seleccionar una participación."
            )

        return self.modelo.eliminar(id_participacion)

    # =====================================================
    # REFRESCAR
    # =====================================================

    def refrescar(self):
        return self.listar()
