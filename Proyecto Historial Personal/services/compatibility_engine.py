from __future__ import annotations

from collections import Counter

from services.availability_engine import AvailabilityEngine
from services.experience_engine import ExperienceEngine
from services.score_engine import ScoreEngine


class CompatibilityEngine:
    """Motor único de compatibilidad para planificador, ranking y futuras IA."""

    def __init__(self):
        self.disponibilidad = AvailabilityEngine()
        self.experiencia = ExperienceEngine()
        self.puntajes = ScoreEngine()

    def enriquecer_candidato(self, candidato: dict) -> dict:
        return self.experiencia.enriquecer(candidato)

    def evaluar_candidato(
        self,
        candidato: dict,
        actividad: dict,
        requerimiento: dict,
        categorias_actividad: Counter | dict | None = None,
    ) -> dict:
        if self.disponibilidad.tiene_conflicto(candidato, actividad):
            return {
                "disponible": False,
                "compatibilidad": 0,
                "puntaje": 0,
                "score_operativo": candidato.get("score_operativo", 0),
                "confianza": candidato.get("confianza_datos", 0),
                "completitud_datos": candidato.get("completitud_datos", 0),
                "riesgo": "ALTO",
                "cumple_nivel": False,
                "razones": [],
                "alertas": ["conflicto de fechas y turno"],
                "detalle": "No disponible por conflicto de fechas y turno.",
                "componentes": {},
            }

        evaluacion = self.puntajes.evaluar(
            candidato,
            actividad,
            requerimiento,
            categorias_actividad=categorias_actividad,
        )
        evaluacion["disponible"] = True
        return evaluacion

    def ordenar_candidatos(
        self,
        candidatos: list[dict],
        actividad: dict,
        requerimiento: dict,
        categorias_actividad: Counter | dict | None = None,
    ) -> list[dict]:
        resultados = []
        for candidato in candidatos:
            evaluacion = self.evaluar_candidato(
                candidato,
                actividad,
                requerimiento,
                categorias_actividad=categorias_actividad,
            )
            if not evaluacion["disponible"]:
                continue
            resultados.append(
                {
                    "candidato": candidato,
                    "evaluacion": evaluacion,
                }
            )

        riesgo_orden = self.puntajes.RIESGO_ORDEN
        rango_categoria = self.experiencia.RANGO_CATEGORIA
        resultados.sort(
            key=lambda item: (
                0 if item["evaluacion"]["cumple_nivel"] else 1,
                riesgo_orden.get(item["evaluacion"]["riesgo"], 9),
                -item["evaluacion"]["compatibilidad"],
                -item["evaluacion"]["confianza"],
                len(item["candidato"].get("asignaciones", [])),
                -rango_categoria.get(item["candidato"].get("categoria"), 1),
                -int(item["candidato"].get("participaciones", 0) or 0),
                item["candidato"].get("nombre", ""),
            )
        )
        return resultados
