from __future__ import annotations

from collections import Counter

from models.consulta_operativa import ConsultaOperativa
from services.compatibility_engine import CompatibilityEngine
from services.experience_engine import ExperienceEngine


class Ranking:
    """Ranking técnico operativo construido sobre el historial y el motor común."""

    ORDENES = {
        "INDICE": lambda item: (
            -item["indice_ranking"],
            -item["compatibilidad"],
            -item["confianza"],
            item["colaborador"],
        ),
        "COMPATIBILIDAD": lambda item: (
            -item["compatibilidad"],
            -item["indice_ranking"],
            -item["confianza"],
            item["colaborador"],
        ),
        "SCORE": lambda item: (
            -item["score_operativo"],
            -item["confianza"],
            item["colaborador"],
        ),
        "PARTICIPACIONES": lambda item: (
            -item["participaciones"],
            -item["dias"],
            -item["indice_ranking"],
            item["colaborador"],
        ),
        "DIAS": lambda item: (
            -item["dias"],
            -item["participaciones"],
            item["colaborador"],
        ),
        "DESEMPENO": lambda item: (
            -item["desempeno"],
            -item["confianza"],
            item["colaborador"],
        ),
        "CONFIANZA": lambda item: (
            -item["confianza"],
            -item["indice_ranking"],
            item["colaborador"],
        ),
    }

    def __init__(self):
        self.consulta = ConsultaOperativa()
        self.compatibilidad = CompatibilityEngine()
        self.experiencia = ExperienceEngine()
        self.ultimos_resultados: list[dict] = []
        self.ultimos_filtros: dict = {}

    # =====================================================
    # CATÁLOGOS
    # =====================================================

    def catalogos(self) -> dict:
        return self.consulta.catalogos()

    # =====================================================
    # GENERACIÓN DEL RANKING
    # =====================================================

    def generar(self, filtros: dict | None = None) -> list[dict]:
        filtros = dict(filtros or {})
        limite = self._entero(filtros.get("limite"), 50)
        if not 1 <= limite <= 500:
            raise ValueError("El límite del ranking debe estar entre 1 y 500.")

        nivel_minimo = self._normalizar_nivel(filtros.get("nivel_minimo"))
        filtros_consulta = self._filtros_consulta(filtros)
        base = self.consulta.buscar(filtros_consulta)

        if nivel_minimo:
            rango_minimo = self.experiencia.RANGO_CATEGORIA[nivel_minimo]
            base = [
                item
                for item in base
                if self.experiencia.RANGO_CATEGORIA.get(item["categoria"], 1)
                >= rango_minimo
            ]

        contexto = self._tiene_contexto(filtros)
        resultados = [
            self._evaluar(item, filtros, contexto)
            for item in base
        ]

        orden = self._texto(filtros.get("orden")).upper() or "INDICE"
        orden = orden.replace("Í", "I").replace("Ñ", "N")
        resultados.sort(key=self.ORDENES.get(orden, self.ORDENES["INDICE"]))
        resultados = resultados[:limite]

        for posicion, item in enumerate(resultados, start=1):
            item["posicion"] = posicion

        self.ultimos_resultados = resultados
        self.ultimos_filtros = filtros
        return resultados

    def _evaluar(self, item: dict, filtros: dict, contexto: bool) -> dict:
        candidato = {
            "id_colaborador": item["id_colaborador"],
            "dni": item["dni"],
            "nombre": item["colaborador"],
            "encontrado": True,
            "fuente_categoria": "HISTORIAL",
            "categoria": item["categoria"],
            "participaciones": item["participaciones"],
            "dias": item["dias"],
            "desempeno": item["desempeno"],
            "cargos": item["cargos"],
            "especialidades": item["especialidades"],
            "clientes": item["clientes"],
            "unidades": item["unidades"],
            "proyectos": item["proyectos_historial"],
            "supervisores": item["supervisores"],
            "texto_historial": " ".join(
                list(item["cargos"].keys())
                + list(item["especialidades"].keys())
                + list(item["clientes"].keys())
                + list(item["unidades"].keys())
                + list(item["proyectos_historial"].keys())
                + list(item["supervisores"].keys())
            ),
            "asignaciones": [],
        }
        candidato.update(self.experiencia.enriquecer(candidato))

        if item.get("disponibilidad") == "CONFLICTO":
            evaluacion = {
                "compatibilidad": 0.0,
                "confianza": candidato["confianza_datos"],
                "riesgo": "ALTO",
                "cumple_nivel": False,
                "detalle": "No disponible por conflicto de fechas y turno.",
                "razones": [],
                "alertas": ["conflicto de fechas y turno"],
                "componentes": {},
            }
        elif contexto:
            actividad = {
                "nombre": self._texto(filtros.get("proyecto"))
                or self._texto(filtros.get("texto"))
                or "Ranking técnico",
                "descripcion": self._texto(filtros.get("texto")),
                "cliente": self._texto(filtros.get("cliente")),
                "unidad": self._texto(filtros.get("unidad")),
                "area": "",
                "fecha_inicio": self._texto(filtros.get("fecha_inicio")),
                "fecha_fin": self._texto(filtros.get("fecha_fin")),
                "turno": self._texto(filtros.get("turno")) or "AMBOS",
            }
            requerimiento = {
                "cargo": self._texto(filtros.get("cargo")),
                "especialidad": self._texto(filtros.get("especialidad")),
                "nivel_minimo": self._normalizar_nivel(filtros.get("nivel_minimo")),
            }
            evaluacion = self.compatibilidad.evaluar_candidato(
                candidato,
                actividad,
                requerimiento,
                categorias_actividad=Counter(),
            )
        else:
            score = float(item["score_operativo"] or 0)
            confianza = float(item["confianza"] or 0)
            evaluacion = {
                "compatibilidad": score,
                "confianza": confianza,
                "riesgo": item["riesgo"],
                "cumple_nivel": True,
                "detalle": "Ranking general basado en score operativo y evidencia histórica.",
                "razones": ["score operativo general"],
                "alertas": [],
                "componentes": {},
            }

        compatibilidad = round(float(evaluacion.get("compatibilidad", 0) or 0), 2)
        confianza = round(float(evaluacion.get("confianza", item["confianza"]) or 0), 2)
        score = round(float(item["score_operativo"] or 0), 2)
        desempeno_normalizado = min(max(float(item["desempeno"] or 0), 0), 20) * 5

        if contexto:
            indice = compatibilidad * 0.65 + score * 0.20 + confianza * 0.15
        else:
            indice = score * 0.70 + confianza * 0.20 + desempeno_normalizado * 0.10

        salida = dict(item)
        salida.update(
            {
                "compatibilidad": compatibilidad,
                "confianza": confianza,
                "indice_ranking": round(min(max(indice, 0), 100), 2),
                "riesgo": evaluacion.get("riesgo", item["riesgo"]),
                "cumple_nivel": bool(evaluacion.get("cumple_nivel", True)),
                "detalle": evaluacion.get("detalle", ""),
                "razones": list(evaluacion.get("razones", [])),
                "alertas": list(evaluacion.get("alertas", [])),
                "componentes": dict(evaluacion.get("componentes", {})),
                "contextual": contexto,
            }
        )
        return salida

    # =====================================================
    # EVIDENCIA Y RESUMEN
    # =====================================================

    def obtener_evidencias(self, id_colaborador: int) -> list[dict]:
        return self.consulta.obtener_evidencias(
            id_colaborador,
            self._filtros_consulta(self.ultimos_filtros),
        )

    def obtener_evidencias_multiples(self, ids_colaborador) -> list[dict]:
        return self.consulta.obtener_evidencias_multiples(
            ids_colaborador,
            self._filtros_consulta(self.ultimos_filtros),
        )

    @staticmethod
    def resumen(resultados: list[dict]) -> dict:
        cantidad = len(resultados)
        if not cantidad:
            return {
                "evaluados": 0,
                "lider_t1": 0,
                "score_promedio": 0,
                "compatibilidad_promedio": 0,
                "riesgo_bajo": 0,
                "disponibles": 0,
            }
        return {
            "evaluados": cantidad,
            "lider_t1": sum(1 for item in resultados if item["categoria"] in {"LIDER", "T1"}),
            "score_promedio": round(sum(item["score_operativo"] for item in resultados) / cantidad, 2),
            "compatibilidad_promedio": round(sum(item["compatibilidad"] for item in resultados) / cantidad, 2),
            "riesgo_bajo": sum(1 for item in resultados if item["riesgo"] == "BAJO"),
            "disponibles": sum(1 for item in resultados if item["disponibilidad"] in {"DISPONIBLE", "NO EVALUADA"}),
        }

    # =====================================================
    # UTILIDADES
    # =====================================================

    def _filtros_consulta(self, filtros: dict) -> dict:
        return {
            "texto": "",
            "cliente": self._texto(filtros.get("cliente")),
            "unidad": self._texto(filtros.get("unidad")),
            "proyecto": self._texto(filtros.get("proyecto")),
            "cargo": self._texto(filtros.get("cargo")),
            "especialidad": self._texto(filtros.get("especialidad")),
            "supervisor": self._texto(filtros.get("supervisor")),
            "min_participaciones": self._texto(filtros.get("min_participaciones")),
            "min_dias": self._texto(filtros.get("min_dias")),
            "min_desempeno": self._texto(filtros.get("min_desempeno")),
            "estado": self._texto(filtros.get("estado")) or "ACTIVO",
            "fecha_inicio": self._texto(filtros.get("fecha_inicio")),
            "fecha_fin": self._texto(filtros.get("fecha_fin")),
            "turno": self._texto(filtros.get("turno")) or "AMBOS",
            "solo_disponibles": bool(filtros.get("solo_disponibles")),
            "orden": "SCORE",
        }

    def _tiene_contexto(self, filtros: dict) -> bool:
        return any(
            self._texto(filtros.get(clave)) not in {"", "TODOS", "TODAS"}
            for clave in (
                "texto",
                "cliente",
                "unidad",
                "proyecto",
                "cargo",
                "especialidad",
                "supervisor",
                "nivel_minimo",
            )
        )

    def _normalizar_nivel(self, valor) -> str:
        texto = self._texto(valor).upper().replace("Í", "I")
        if texto in {"", "TODOS", "TODAS", "SIN MINIMO", "SIN MÍNIMO"}:
            return ""
        return self.experiencia.normalizar_categoria(texto, permitir_vacio=False)

    @staticmethod
    def _texto(valor) -> str:
        return "" if valor is None else str(valor).strip()

    @staticmethod
    def _entero(valor, predeterminado=0) -> int:
        texto = "" if valor is None else str(valor).strip()
        if not texto:
            return predeterminado
        try:
            return int(float(texto))
        except (TypeError, ValueError) as error:
            raise ValueError(f"El valor '{texto}' debe ser un número entero.") from error
