from __future__ import annotations

from collections import Counter

from services.experience_engine import ExperienceEngine


class ScoreEngine:
    """Puntaje contextual auditable para un candidato y requerimiento."""

    RIESGO_ORDEN = {"BAJO": 0, "MEDIO": 1, "ALTO": 2}

    def __init__(self):
        self.experiencia = ExperienceEngine()

    @staticmethod
    def _coincide(requerido: str, opciones: list[str]) -> bool:
        if not requerido:
            return True
        for opcion in opciones:
            if not opcion:
                continue
            if requerido == opcion or requerido in opcion or opcion in requerido:
                return True
        return False

    def evaluar(
        self,
        candidato: dict,
        actividad: dict,
        requerimiento: dict,
        categorias_actividad: Counter | dict | None = None,
    ) -> dict:
        categorias_actividad = Counter(categorias_actividad or {})
        candidato = {**candidato, **self.experiencia.enriquecer(candidato)}

        componentes = {}
        razones = []
        alertas = []

        cargo_req = self.experiencia.normalizar_texto(
            requerimiento.get("cargo")
        )
        esp_req = self.experiencia.normalizar_texto(
            requerimiento.get("especialidad")
        )
        cargo_excel = self.experiencia.normalizar_texto(
            candidato.get("cargo_excel")
        )
        esp_excel = self.experiencia.normalizar_texto(
            candidato.get("especialidad_excel")
        )
        cargos_hist = [
            self.experiencia.normalizar_texto(k)
            for k in candidato.get("cargos", {})
        ]
        esp_hist = [
            self.experiencia.normalizar_texto(k)
            for k in candidato.get("especialidades", {})
        ]

        cargo_conocido = bool(cargo_excel or cargos_hist)
        esp_conocida = bool(esp_excel or esp_hist)
        cargo_coincide = self._coincide(cargo_req, [cargo_excel] + cargos_hist)
        esp_coincide = self._coincide(esp_req, [esp_excel] + esp_hist)

        if not cargo_req:
            componentes["cargo"] = 25
        elif cargo_coincide:
            componentes["cargo"] = 25
            razones.append("cargo compatible")
        elif not cargo_conocido:
            componentes["cargo"] = 6
            alertas.append("cargo sin evidencia histórica")
        else:
            componentes["cargo"] = 0
            alertas.append("cargo no coincidente")

        if not esp_req:
            componentes["especialidad"] = 20
        elif esp_coincide:
            componentes["especialidad"] = 20
            razones.append("especialidad compatible")
        elif not esp_conocida:
            componentes["especialidad"] = 5
            alertas.append("especialidad sin evidencia histórica")
        else:
            componentes["especialidad"] = 0
            alertas.append("especialidad no coincidente")

        nivel_minimo = self.experiencia.normalizar_categoria(
            requerimiento.get("nivel_minimo"),
            permitir_vacio=True,
        )
        nivel_candidato = self.experiencia.RANGO_CATEGORIA.get(
            candidato["categoria"], 1
        )
        nivel_requerido = self.experiencia.RANGO_CATEGORIA.get(
            nivel_minimo, 0
        )
        cumple_nivel = not nivel_minimo or nivel_candidato >= nivel_requerido
        if cumple_nivel:
            componentes["nivel"] = min(15, 8 + nivel_candidato * 1.4)
            razones.append(f"nivel {candidato['categoria']}")
        else:
            diferencia = nivel_requerido - nivel_candidato
            componentes["nivel"] = max(0, 8 - diferencia * 4)
            alertas.append(
                f"nivel {candidato['categoria']} inferior al mínimo {nivel_minimo}"
            )

        componentes["score_operativo"] = candidato["score_operativo"] * 0.15

        desempeno = min(
            max(float(candidato.get("desempeno", 0) or 0), 0),
            20,
        )
        componentes["desempeno"] = (desempeno / 20) * 10
        if desempeno >= 17:
            razones.append("desempeño histórico alto")
        elif desempeno == 0:
            alertas.append("sin evaluación de desempeño")

        texto_actividad = self.experiencia.normalizar_texto(
            " ".join(
                [
                    actividad.get("nombre", ""),
                    actividad.get("descripcion", ""),
                    actividad.get("cliente", ""),
                    actividad.get("unidad", ""),
                    actividad.get("area", ""),
                ]
            )
        )
        historial = self.experiencia.normalizar_texto(
            candidato.get("texto_historial", "")
        )
        palabras = {p for p in texto_actividad.split() if len(p) >= 4}
        coincidencias = sum(1 for palabra in palabras if palabra in historial)
        componentes["contexto"] = min(coincidencias * 2, 10)
        if coincidencias:
            razones.append(f"{coincidencias} coincidencia(s) con el historial")

        cliente = self.experiencia.normalizar_texto(actividad.get("cliente"))
        clientes = [
            self.experiencia.normalizar_texto(k)
            for k in candidato.get("clientes", {})
        ]
        cliente_coincide = bool(cliente) and self._coincide(cliente, clientes)
        componentes["cliente"] = 5 if cliente_coincide else 0
        if cliente_coincide:
            razones.append("experiencia con el cliente")

        unidad = self.experiencia.normalizar_texto(actividad.get("unidad"))
        unidades = [
            self.experiencia.normalizar_texto(k)
            for k in candidato.get("unidades", {})
        ]
        unidad_coincide = bool(unidad) and self._coincide(unidad, unidades)
        componentes["unidad"] = 5 if unidad_coincide else 0
        if unidad_coincide:
            razones.append("experiencia en la unidad minera")

        misma_categoria = categorias_actividad.get(candidato["categoria"], 0)
        factor_balance = 5 if misma_categoria == 0 else max(-5, 3 - misma_categoria * 2)
        if candidato["categoria"] in {"LIDER", "T1"}:
            experimentados = (
                categorias_actividad.get("LIDER", 0)
                + categorias_actividad.get("T1", 0)
            )
            factor_balance -= min(experimentados * 1.5, 5)
        componentes["balance"] = factor_balance
        if factor_balance > 0:
            razones.append("mejora el balance de la cuadrilla")
        elif factor_balance < 0:
            alertas.append("categoría ya concentrada en la actividad")

        reutilizaciones = len(candidato.get("asignaciones", []))
        componentes["reutilizacion"] = -min(reutilizaciones * 2, 6)
        if reutilizaciones:
            alertas.append(
                f"ya tiene {reutilizaciones} asignación(es) en otros periodos"
            )

        compatibilidad = round(
            min(max(sum(componentes.values()), 0), 100),
            2,
        )

        confianza = float(candidato.get("confianza_datos", 0) or 0)
        if cargo_coincide:
            confianza += 4
        if esp_coincide:
            confianza += 4
        if coincidencias:
            confianza += min(coincidencias, 4)
        confianza = round(min(max(confianza, 0), 100), 2)

        incompatibilidades = sum(
            1 for texto in alertas if "no coincidente" in texto
        )
        if (
            not cumple_nivel
            or incompatibilidades >= 2
            or compatibilidad < 45
            or confianza < 35
        ):
            riesgo = "ALTO"
        elif (
            incompatibilidades == 1
            or compatibilidad < 70
            or confianza < 60
            or not candidato.get("encontrado")
        ):
            riesgo = "MEDIO"
        else:
            riesgo = "BAJO"

        detalle = ", ".join(razones) or "compatibilidad general"
        if alertas:
            detalle += " | Alertas: " + "; ".join(alertas)

        return {
            "compatibilidad": compatibilidad,
            "puntaje": compatibilidad,
            "score_operativo": candidato["score_operativo"],
            "confianza": confianza,
            "completitud_datos": candidato["completitud_datos"],
            "riesgo": riesgo,
            "cumple_nivel": cumple_nivel,
            "cargo_coincide": cargo_coincide,
            "especialidad_coincide": esp_coincide,
            "razones": razones,
            "alertas": alertas,
            "detalle": detalle,
            "componentes": {
                clave: round(valor, 2)
                for clave, valor in componentes.items()
            },
        }
