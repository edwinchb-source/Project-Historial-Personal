from __future__ import annotations

from datetime import date, datetime


class AvailabilityEngine:
    """Reglas comunes de disponibilidad para planificación de personal."""

    FORMATOS_FECHA = ("%Y-%m-%d", "%d-%m-%Y")
    TURNOS = ("DIA", "NOCHE", "AMBOS")

    @classmethod
    def normalizar_fecha(cls, valor, nombre="La fecha") -> str:
        if isinstance(valor, datetime):
            return valor.strftime("%Y-%m-%d")
        if isinstance(valor, date):
            return valor.strftime("%Y-%m-%d")

        texto = "" if valor is None else str(valor).strip()
        if not texto:
            raise ValueError(f"{nombre} es obligatoria.")

        for formato in cls.FORMATOS_FECHA:
            try:
                return datetime.strptime(texto, formato).strftime("%Y-%m-%d")
            except ValueError:
                continue
        raise ValueError(
            f"{nombre} debe tener formato AAAA-MM-DD o DD-MM-AAAA."
        )

    @classmethod
    def normalizar_turno(cls, valor) -> str:
        texto = "" if valor is None else str(valor).strip().upper()
        reemplazos = {
            "Í": "I",
            "Á": "A",
            "É": "E",
            "Ó": "O",
            "Ú": "U",
        }
        for origen, destino in reemplazos.items():
            texto = texto.replace(origen, destino)
        texto = "".join(c for c in texto if c.isalnum())

        aliases = {
            "DIA": "DIA",
            "DIURNO": "DIA",
            "NOCHE": "NOCHE",
            "NOCTURNO": "NOCHE",
            "AMBOS": "AMBOS",
            "MIXTO": "AMBOS",
        }
        resultado = aliases.get(texto)
        if resultado is None:
            raise ValueError("El turno debe ser DÍA, NOCHE o AMBOS.")
        return resultado

    @classmethod
    def validar_periodo(cls, fecha_inicio, fecha_fin) -> tuple[str, str]:
        inicio = cls.normalizar_fecha(fecha_inicio, "La fecha de inicio")
        fin = cls.normalizar_fecha(fecha_fin, "La fecha de fin")
        if inicio > fin:
            raise ValueError(
                "La fecha de inicio no puede ser mayor que la fecha de fin."
            )
        return inicio, fin

    @staticmethod
    def periodos_superpuestos(
        inicio_a: str,
        fin_a: str,
        inicio_b: str,
        fin_b: str,
    ) -> bool:
        return inicio_a <= fin_b and fin_a >= inicio_b

    @classmethod
    def turnos_conflictivos(cls, turno_a, turno_b) -> bool:
        a = cls.normalizar_turno(turno_a)
        b = cls.normalizar_turno(turno_b)
        return a == "AMBOS" or b == "AMBOS" or a == b

    @classmethod
    def asignaciones_conflictivas(cls, asignacion, actividad) -> bool:
        inicio_a, fin_a = cls.validar_periodo(
            asignacion.get("fecha_inicio"),
            asignacion.get("fecha_fin"),
        )
        inicio_b, fin_b = cls.validar_periodo(
            actividad.get("fecha_inicio"),
            actividad.get("fecha_fin"),
        )
        return cls.periodos_superpuestos(
            inicio_a,
            fin_a,
            inicio_b,
            fin_b,
        ) and cls.turnos_conflictivos(
            asignacion.get("turno"),
            actividad.get("turno"),
        )

    @classmethod
    def tiene_conflicto(cls, candidato, actividad) -> bool:
        for asignacion in candidato.get("asignaciones", []):
            if cls.asignaciones_conflictivas(asignacion, actividad):
                return True
        return False

    @classmethod
    def obtener_conflictos(cls, candidato, actividad) -> list[dict]:
        conflictos = []
        for asignacion in candidato.get("asignaciones", []):
            if cls.asignaciones_conflictivas(asignacion, actividad):
                conflictos.append(asignacion)
        return conflictos
