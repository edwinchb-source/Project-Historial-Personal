from __future__ import annotations

import re
import unicodedata


class ExperienceEngine:
    """Calcula categoría, completitud, evidencia y score operativo."""

    CATEGORIAS = ("LIDER", "T1", "T2", "T3", "T4")
    RANGO_CATEGORIA = {
        "LIDER": 5,
        "T1": 4,
        "T2": 3,
        "T3": 2,
        "T4": 1,
    }

    @staticmethod
    def texto(valor) -> str:
        return "" if valor is None else str(valor).strip()

    @classmethod
    def normalizar_texto(cls, valor) -> str:
        texto = cls.texto(valor).upper()
        texto = unicodedata.normalize("NFKD", texto)
        texto = "".join(c for c in texto if not unicodedata.combining(c))
        texto = re.sub(r"[^A-Z0-9]+", " ", texto)
        return " ".join(texto.split())

    @classmethod
    def normalizar_categoria(cls, valor, permitir_vacio=True) -> str:
        categoria = cls.normalizar_texto(valor).replace(" ", "")
        aliases = {
            "LIDER": "LIDER",
            "LEADER": "LIDER",
            "T1": "T1",
            "T2": "T2",
            "T3": "T3",
            "T4": "T4",
        }
        if categoria == "" and permitir_vacio:
            return ""
        resultado = aliases.get(categoria)
        if resultado is None:
            raise ValueError(
                "La categoría debe ser LÍDER, T1, T2, T3 o T4."
            )
        return resultado

    @classmethod
    def clasificar_por_participaciones(cls, participaciones: int) -> str:
        participaciones = max(int(participaciones or 0), 0)
        if participaciones >= 10:
            return "LIDER"
        if participaciones >= 7:
            return "T1"
        if participaciones >= 4:
            return "T2"
        if participaciones >= 2:
            return "T3"
        return "T4"

    @classmethod
    def calcular_completitud(cls, candidato: dict) -> float:
        """Porcentaje de datos disponibles para sustentar decisiones."""
        criterios = (
            (bool(candidato.get("dni")), 10),
            (bool(candidato.get("nombre")), 10),
            (bool(candidato.get("categoria")), 10),
            (
                bool(candidato.get("cargo_excel"))
                or bool(candidato.get("cargos")),
                15,
            ),
            (
                bool(candidato.get("especialidad_excel"))
                or bool(candidato.get("especialidades")),
                15,
            ),
            (int(candidato.get("participaciones", 0) or 0) > 0, 15),
            (int(candidato.get("dias", 0) or 0) > 0, 10),
            (float(candidato.get("desempeno", 0) or 0) > 0, 10),
            (
                bool(candidato.get("clientes"))
                or bool(candidato.get("unidades")),
                5,
            ),
        )
        return round(sum(peso for cumple, peso in criterios if cumple), 2)

    @classmethod
    def calcular_confianza_datos(cls, candidato: dict) -> float:
        participaciones = max(int(candidato.get("participaciones", 0) or 0), 0)
        dias = max(int(candidato.get("dias", 0) or 0), 0)
        desempeno = max(float(candidato.get("desempeno", 0) or 0), 0)

        puntaje = 0.0
        if candidato.get("encontrado"):
            puntaje += 15
        if candidato.get("fuente_categoria") == "EXCEL":
            puntaje += 10
        elif participaciones > 0:
            puntaje += 8

        puntaje += min(participaciones / 10, 1) * 25
        puntaje += min(dias / 365, 1) * 20
        if desempeno > 0:
            puntaje += 10
        if candidato.get("cargos") or candidato.get("especialidades"):
            puntaje += 10
        if candidato.get("clientes") or candidato.get("unidades"):
            puntaje += 5
        puntaje += cls.calcular_completitud(candidato) * 0.05
        return round(min(max(puntaje, 0), 100), 2)

    @classmethod
    def calcular_score_operativo(cls, candidato: dict) -> float:
        categoria = cls.normalizar_categoria(
            candidato.get("categoria") or "T4",
            permitir_vacio=False,
        )
        rango = cls.RANGO_CATEGORIA.get(categoria, 1)
        participaciones = max(int(candidato.get("participaciones", 0) or 0), 0)
        dias = max(int(candidato.get("dias", 0) or 0), 0)
        desempeno = min(max(float(candidato.get("desempeno", 0) or 0), 0), 20)

        amplitud = sum(
            1
            for campo in ("cargos", "especialidades", "clientes", "unidades")
            if candidato.get(campo)
        )
        completitud = cls.calcular_completitud(candidato)

        score = (
            (rango / 5) * 25
            + min(participaciones / 10, 1) * 20
            + min(dias / 365, 1) * 20
            + (desempeno / 20) * 20
            + min(amplitud / 4, 1) * 10
            + (completitud / 100) * 5
        )
        return round(min(max(score, 0), 100), 2)

    @classmethod
    def enriquecer(cls, candidato: dict) -> dict:
        categoria = cls.normalizar_categoria(
            candidato.get("categoria")
            or cls.clasificar_por_participaciones(
                candidato.get("participaciones", 0)
            ),
            permitir_vacio=False,
        )
        temporal = dict(candidato)
        temporal["categoria"] = categoria
        return {
            "categoria": categoria,
            "completitud_datos": cls.calcular_completitud(temporal),
            "confianza_datos": cls.calcular_confianza_datos(temporal),
            "score_operativo": cls.calcular_score_operativo(temporal),
        }
