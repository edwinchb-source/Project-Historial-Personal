from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
import re
import unicodedata
import uuid

from openpyxl import load_workbook

from models.conexion import Conexion
from services.availability_engine import AvailabilityEngine
from services.compatibility_engine import CompatibilityEngine
from services.experience_engine import ExperienceEngine


class PlanificadorCuadrillasService:
    """Motor temporal de planificación de cuadrillas.

    No crea experiencias ni modifica ParticipacionProyecto. Las actividades,
    candidatos y asignaciones se mantienen en memoria o en borradores JSON.
    """

    CATEGORIAS = ("LIDER", "T1", "T2", "T3", "T4")
    RANGO_CATEGORIA = {
        "LIDER": 5,
        "T1": 4,
        "T2": 3,
        "T3": 2,
        "T4": 1,
    }
    TURNOS = ("DIA", "NOCHE", "AMBOS")
    CRITICIDADES = ("ALTA", "MEDIA", "BAJA")
    FORMATOS_FECHA = ("%Y-%m-%d", "%d-%m-%Y")

    def __init__(self):
        self.bd = Conexion()
        self.motor_compatibilidad = CompatibilityEngine()
        self.motor_disponibilidad = AvailabilityEngine()

    # =====================================================
    # IDENTIFICADORES Y NORMALIZACIÓN
    # =====================================================

    @staticmethod
    def nuevo_id(prefijo: str) -> str:
        return f"{prefijo}-{uuid.uuid4().hex[:10].upper()}"

    @staticmethod
    def _texto(valor) -> str:
        if valor is None:
            return ""
        return str(valor).strip()

    @classmethod
    def normalizar_dni(cls, valor) -> str:
        """Devuelve el DNI como texto de 8 dígitos.

        Tolera celdas numéricas de Excel, espacios, puntos y guiones. Cuando
        Excel elimina un cero inicial (por ejemplo 9204104), lo repone.
        """
        texto = cls._texto(valor)
        if texto.endswith(".0"):
            texto = texto[:-2]
        digitos = re.sub(r"\D", "", texto)
        if 1 <= len(digitos) <= 8:
            return digitos.zfill(8)
        return digitos

    @classmethod
    def normalizar_texto(cls, valor) -> str:
        texto = cls._texto(valor).upper()
        texto = unicodedata.normalize("NFKD", texto)
        texto = "".join(c for c in texto if not unicodedata.combining(c))
        texto = re.sub(r"[^A-Z0-9]+", " ", texto)
        return " ".join(texto.split())

    @classmethod
    def normalizar_categoria(cls, valor, permitir_vacio=True) -> str:
        categoria = cls.normalizar_texto(valor).replace(" ", "")
        aliases = {
            "LIDER": "LIDER",
            "LÍDER": "LIDER",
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
    def normalizar_turno(cls, valor) -> str:
        turno = cls.normalizar_texto(valor).replace(" ", "")
        aliases = {
            "DIA": "DIA",
            "DIURNO": "DIA",
            "NOCHE": "NOCHE",
            "NOCTURNO": "NOCHE",
            "AMBOS": "AMBOS",
            "MIXTO": "AMBOS",
        }
        resultado = aliases.get(turno)
        if resultado is None:
            raise ValueError("El turno debe ser DÍA, NOCHE o AMBOS.")
        return resultado

    @classmethod
    def normalizar_fecha(cls, valor, nombre="La fecha") -> str:
        if isinstance(valor, datetime):
            return valor.strftime("%Y-%m-%d")
        try:
            # openpyxl puede devolver date sin hora.
            if hasattr(valor, "strftime") and not isinstance(valor, str):
                return valor.strftime("%Y-%m-%d")
        except Exception:
            pass

        texto = cls._texto(valor)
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
    def validar_periodo(cls, fecha_inicio, fecha_fin):
        inicio = cls.normalizar_fecha(fecha_inicio, "La fecha de inicio")
        fin = cls.normalizar_fecha(fecha_fin, "La fecha de fin")
        if inicio > fin:
            raise ValueError(
                "La fecha de inicio no puede ser mayor que la fecha de fin."
            )
        return inicio, fin

    # =====================================================
    # ACTIVIDADES Y REQUERIMIENTOS
    # =====================================================

    def validar_actividad(self, actividad: dict) -> dict:
        codigo = self._texto(actividad.get("codigo"))
        nombre = self._texto(actividad.get("nombre"))
        if not codigo:
            raise ValueError("Debe ingresar el código de la actividad.")
        if not nombre:
            raise ValueError("Debe ingresar el nombre de la actividad.")

        inicio, fin = self.validar_periodo(
            actividad.get("fecha_inicio"),
            actividad.get("fecha_fin"),
        )
        turno = self.normalizar_turno(actividad.get("turno"))
        criticidad = self.normalizar_texto(
            actividad.get("criticidad") or "MEDIA"
        )
        if criticidad not in self.CRITICIDADES:
            raise ValueError("La criticidad debe ser ALTA, MEDIA o BAJA.")

        requerimientos = []
        for requerimiento in actividad.get("requerimientos", []):
            requerimientos.append(self.validar_requerimiento(requerimiento))
        if not requerimientos:
            raise ValueError(
                "La actividad debe contener al menos un requerimiento de personal."
            )

        return {
            "id": actividad.get("id") or self.nuevo_id("ACT"),
            "codigo": codigo.upper(),
            "nombre": nombre,
            "descripcion": self._texto(actividad.get("descripcion")),
            "fecha_inicio": inicio,
            "fecha_fin": fin,
            "turno": turno,
            "cliente": self._texto(actividad.get("cliente")),
            "unidad": self._texto(actividad.get("unidad")),
            "area": self._texto(actividad.get("area")),
            "criticidad": criticidad,
            "observaciones": self._texto(actividad.get("observaciones")),
            "requerimientos": requerimientos,
        }

    def validar_requerimiento(self, requerimiento: dict) -> dict:
        cargo = self._texto(requerimiento.get("cargo"))
        especialidad = self._texto(requerimiento.get("especialidad"))
        if not cargo:
            raise ValueError("Debe ingresar el cargo requerido.")
        try:
            cantidad = int(requerimiento.get("cantidad"))
        except (TypeError, ValueError) as error:
            raise ValueError("La cantidad requerida debe ser un número entero.") from error
        if cantidad <= 0:
            raise ValueError("La cantidad requerida debe ser mayor que cero.")

        nivel_minimo = self.normalizar_categoria(
            requerimiento.get("nivel_minimo"),
            permitir_vacio=True,
        )
        return {
            "id": requerimiento.get("id") or self.nuevo_id("REQ"),
            "cargo": cargo,
            "especialidad": especialidad,
            "cantidad": cantidad,
            "nivel_minimo": nivel_minimo,
        }

    # =====================================================
    # CARGA DE CANDIDATOS DESDE EXCEL
    # =====================================================

    def cargar_candidatos_excel(self, ruta_archivo: str) -> dict:
        ruta = Path(ruta_archivo).expanduser().resolve()
        if not ruta.exists():
            raise ValueError("El archivo Excel seleccionado no existe.")
        if ruta.suffix.lower() not in {".xlsx", ".xlsm"}:
            raise ValueError("Seleccione un archivo Excel .xlsx o .xlsm.")

        libro = load_workbook(ruta, read_only=True, data_only=True)
        hoja = libro.active
        filas = hoja.iter_rows(values_only=True)
        try:
            encabezados = next(filas)
        except StopIteration as error:
            raise ValueError("El archivo Excel está vacío.") from error

        mapa = self._mapear_encabezados_candidatos(encabezados)
        if "dni" not in mapa:
            raise ValueError("La plantilla debe contener la columna DNI.")

        candidatos_crudos = []
        observados = []
        dnis_vistos = set()

        for numero_fila, valores in enumerate(filas, start=2):
            if all(self._texto(v) == "" for v in valores):
                continue
            datos = {
                campo: valores[indice] if indice < len(valores) else None
                for campo, indice in mapa.items()
            }
            dni = self.normalizar_dni(datos.get("dni"))
            if len(dni) != 8 or not dni.isdigit():
                observados.append(
                    {
                        "fila": numero_fila,
                        "dni": dni,
                        "observacion": "DNI inválido; debe contener 8 dígitos.",
                    }
                )
                continue
            if dni in dnis_vistos:
                observados.append(
                    {
                        "fila": numero_fila,
                        "dni": dni,
                        "observacion": "DNI duplicado dentro del archivo.",
                    }
                )
                continue
            dnis_vistos.add(dni)

            try:
                categoria = self.normalizar_categoria(
                    datos.get("categoria"),
                    permitir_vacio=True,
                )
            except ValueError as error:
                observados.append(
                    {
                        "fila": numero_fila,
                        "dni": dni,
                        "observacion": str(error),
                    }
                )
                continue

            candidatos_crudos.append(
                {
                    "dni": dni,
                    "nombre_excel": self._construir_nombre_excel(datos),
                    "categoria_excel": categoria,
                    "cargo_excel": self._texto(datos.get("cargo")),
                    "especialidad_excel": self._texto(
                        datos.get("especialidad")
                    ),
                    "observacion_excel": self._texto(
                        datos.get("observacion")
                    ),
                    "fila_excel": numero_fila,
                }
            )

        libro.close()
        candidatos = self._enriquecer_candidatos(candidatos_crudos)
        return {
            "archivo": str(ruta),
            "candidatos": candidatos,
            "observados": observados,
            "total": len(candidatos_crudos) + len(observados),
            "validos": len(candidatos),
            "no_encontrados": sum(1 for c in candidatos if not c["encontrado"]),
        }

    def _mapear_encabezados_candidatos(self, encabezados):
        """Relaciona las columnas del Excel con los campos del planificador.

        La bolsa de candidatos suele provenir de formatos operativos distintos.
        Por ello se reconocen nombres completos y también nombres/apellidos en
        columnas separadas, sin depender de una sola plantilla rígida.
        """
        aliases = {
            "dni": {
                "dni", "documento", "numero documento", "nro documento",
                "numero de documento", "documento identidad", "doc identidad",
            },
            "colaborador": {
                "colaborador", "nombre completo", "nombres completos",
                "nombres y apellidos", "nombre y apellidos",
                "nombre y apellido", "apellidos y nombres",
                "apellidos y nombre", "apellidos nombres",
                "trabajador", "nombre trabajador", "nombre del trabajador",
                "personal", "nombre personal", "nombre del personal",
                "empleado", "nombre empleado", "nombre del empleado",
                "nombre colaborador", "nombre del colaborador",
            },
            "nombres": {
                "nombres", "nombre", "primer nombre", "nombres del trabajador",
                "nombres del colaborador",
            },
            "apellidos": {
                "apellidos", "apellido", "apellidos completos",
                "apellido completo", "apellidos del trabajador",
                "apellidos del colaborador",
            },
            "apellido_paterno": {
                "apellido paterno", "ap paterno", "ape paterno",
                "paterno", "primer apellido",
            },
            "apellido_materno": {
                "apellido materno", "ap materno", "ape materno",
                "materno", "segundo apellido",
            },
            "categoria": {
                "categoria", "nivel", "clasificacion", "categoria tecnica",
                "nivel tecnico",
            },
            "cargo": {"cargo", "puesto", "cargo principal", "ocupacion"},
            "especialidad": {
                "especialidad", "especialidad principal", "disciplina",
            },
            "observacion": {
                "observacion", "observaciones", "restriccion", "comentario",
                "comentarios",
            },
        }
        reverso = {}
        for campo, nombres in aliases.items():
            for nombre in nombres | {campo}:
                reverso[self.normalizar_texto(nombre)] = campo

        mapa = {}
        for indice, encabezado in enumerate(encabezados):
            normalizado = self.normalizar_texto(encabezado)
            campo = reverso.get(normalizado)

            # Segunda capa: reconoce encabezados corporativos más extensos,
            # por ejemplo "APELLIDOS Y NOMBRES DEL PERSONAL".
            if campo is None:
                tiene_nombre = "NOMBRE" in normalizado
                tiene_apellido = "APELLIDO" in normalizado
                if "DNI" in normalizado or (
                    "DOCUMENTO" in normalizado and "NUMERO" in normalizado
                ):
                    campo = "dni"
                elif tiene_nombre and tiene_apellido:
                    campo = "colaborador"
                elif any(
                    palabra in normalizado
                    for palabra in ("COLABORADOR", "TRABAJADOR", "EMPLEADO")
                ) and (tiene_nombre or normalizado in {
                    "COLABORADOR", "TRABAJADOR", "EMPLEADO"
                }):
                    campo = "colaborador"
                elif normalizado == "PERSONAL" or (
                    "PERSONAL" in normalizado and tiene_nombre
                ):
                    campo = "colaborador"
                elif "APELLIDO" in normalizado and "PATERNO" in normalizado:
                    campo = "apellido_paterno"
                elif "APELLIDO" in normalizado and "MATERNO" in normalizado:
                    campo = "apellido_materno"
                elif normalizado.startswith("APELLIDO"):
                    campo = "apellidos"
                elif normalizado.startswith("NOMBRE"):
                    campo = "nombres"

            if campo and campo not in mapa:
                mapa[campo] = indice
        return mapa

    @classmethod
    def _limpiar_nombre_persona(cls, valor) -> str:
        texto = cls._texto(valor)
        texto = re.sub(r"\s+", " ", texto).strip(" ,;|-_")
        return texto

    @classmethod
    def _construir_nombre_excel(cls, datos: dict) -> str:
        """Obtiene el nombre aun cuando el Excel use columnas separadas.

        El orden de salida es Apellidos + Nombres, que es el formato definido
        para MAININ Workforce Planner.
        """
        nombre_completo = cls._limpiar_nombre_persona(
            datos.get("colaborador")
        )
        if nombre_completo:
            return nombre_completo

        nombres = cls._limpiar_nombre_persona(datos.get("nombres"))
        apellidos = cls._limpiar_nombre_persona(datos.get("apellidos"))
        paterno = cls._limpiar_nombre_persona(datos.get("apellido_paterno"))
        materno = cls._limpiar_nombre_persona(datos.get("apellido_materno"))

        partes_apellido = []
        if apellidos:
            partes_apellido.append(apellidos)
        else:
            if paterno:
                partes_apellido.append(paterno)
            if materno:
                partes_apellido.append(materno)

        return " ".join(
            parte for parte in (*partes_apellido, nombres) if parte
        ).strip()

    # =====================================================
    # ENRIQUECIMIENTO HISTÓRICO
    # =====================================================

    def _enriquecer_candidatos(self, candidatos_crudos):
        if not candidatos_crudos:
            return []

        conexion = self.bd.conectar()
        try:
            conexion.row_factory = None
            cursor = conexion.cursor()

            # Se carga el maestro completo y se normaliza el DNI en Python.
            # Esto evita fallas cuando la base contiene espacios, guiones,
            # valores numéricos o DNI cuyo cero inicial fue retirado por Excel.
            cursor.execute(
                """
                SELECT
                    c.idColaborador,
                    c.dni,
                    c.nombres,
                    c.apellidoPaterno,
                    c.apellidoMaterno,
                    IFNULL(c.estado, 'ACTIVO')
                FROM Colaborador c
                """
            )
            colaboradores = {}
            for fila in cursor.fetchall():
                dni_bd = self.normalizar_dni(fila[1])
                if len(dni_bd) != 8:
                    continue
                nombre_bd = " ".join(
                    parte
                    for parte in (
                        self._texto(fila[3]),
                        self._texto(fila[4]),
                        self._texto(fila[2]),
                    )
                    if parte
                )
                colaboradores[dni_bd] = {
                    "id_colaborador": fila[0],
                    "nombre_bd": nombre_bd,
                    "estado_bd": fila[5],
                }

            ids_colaboradores = sorted(
                {
                    colaboradores[c["dni"]]["id_colaborador"]
                    for c in candidatos_crudos
                    if c["dni"] in colaboradores
                }
            )

            historial = defaultdict(list)
            if ids_colaboradores:
                placeholders = ",".join("?" for _ in ids_colaboradores)
                cursor.execute(
                    f"""
                    SELECT
                        c.idColaborador,
                        pp.idParticipacion,
                        IFNULL(pp.diasTrabajados, 0),
                        CAST(IFNULL(NULLIF(TRIM(pp.desempeno), ''), '0') AS REAL),
                        ca.nombre,
                        e.nombre,
                        cli.nombre,
                        um.nombre,
                        p.nombre,
                        IFNULL(pp.observaciones, '')
                    FROM Colaborador c
                    LEFT JOIN ParticipacionProyecto pp
                        ON c.idColaborador = pp.idColaborador
                    LEFT JOIN Cargo ca ON pp.idCargo = ca.idCargo
                    LEFT JOIN Especialidad e ON ca.idEspecialidad = e.idEspecialidad
                    LEFT JOIN Proyecto p ON pp.idProyecto = p.idProyecto
                    LEFT JOIN Contrato co ON p.idContrato = co.idContrato
                    LEFT JOIN Cliente cli ON co.idCliente = cli.idCliente
                    LEFT JOIN UnidadMinera um ON p.idUnidad = um.idUnidad
                    WHERE c.idColaborador IN ({placeholders})
                    """,
                    ids_colaboradores,
                )
                for fila in cursor.fetchall():
                    historial[fila[0]].append(fila[1:])
        finally:
            conexion.close()

        candidatos = []
        for crudo in candidatos_crudos:
            dni = self.normalizar_dni(crudo["dni"])
            base = colaboradores.get(dni)
            id_colaborador = base["id_colaborador"] if base else None
            filas_historial = historial.get(id_colaborador, [])
            participaciones = [f for f in filas_historial if f[0] is not None]
            total_participaciones = len(participaciones)
            total_dias = sum(int(f[1] or 0) for f in participaciones)
            desempenos = [float(f[2]) for f in participaciones if f[2] is not None]
            promedio = round(sum(desempenos) / len(desempenos), 2) if desempenos else 0

            cargos = Counter(self._texto(f[3]) for f in participaciones if f[3])
            especialidades = Counter(
                self._texto(f[4]) for f in participaciones if f[4]
            )
            clientes = Counter(self._texto(f[5]) for f in participaciones if f[5])
            unidades = Counter(self._texto(f[6]) for f in participaciones if f[6])
            textos = " ".join(
                self._texto(valor)
                for f in participaciones
                for valor in (f[3], f[4], f[5], f[6], f[7], f[8])
                if valor
            )

            categoria_auto = self.clasificar_por_participaciones(
                total_participaciones
            )
            categoria = crudo["categoria_excel"] or categoria_auto
            fuente_categoria = "EXCEL" if crudo["categoria_excel"] else "HISTORIAL"

            # El nombre oficial de la base prevalece sobre el nombre del Excel.
            # El formato solicitado es: Apellido paterno + apellido materno + nombres.
            if base and base["nombre_bd"]:
                nombre = base["nombre_bd"]
            elif crudo["nombre_excel"]:
                nombre = crudo["nombre_excel"]
            else:
                nombre = f"NO REGISTRADO - DNI {dni}"

            candidato = {
                **crudo,
                "dni": dni,
                "id": self.nuevo_id("CAN"),
                "id_colaborador": id_colaborador,
                "nombre": nombre,
                "encontrado": base is not None,
                "estado_bd": base["estado_bd"] if base else "NO REGISTRADO",
                "categoria": categoria,
                "categoria_auto": categoria_auto,
                "fuente_categoria": fuente_categoria,
                "participaciones": total_participaciones,
                "dias": total_dias,
                "desempeno": promedio,
                "cargos": dict(cargos),
                "especialidades": dict(especialidades),
                "clientes": dict(clientes),
                "unidades": dict(unidades),
                "texto_historial": textos,
                "asignaciones": [],
            }
            candidato.update(
                self.motor_compatibilidad.enriquecer_candidato(candidato)
            )
            candidatos.append(candidato)

        candidatos.sort(
            key=lambda c: (
                -self.RANGO_CATEGORIA.get(c["categoria"], 1),
                -c["participaciones"],
                -c["desempeno"],
                c["nombre"],
            )
        )
        return candidatos

    @classmethod
    def clasificar_por_participaciones(cls, participaciones: int) -> str:
        return ExperienceEngine.clasificar_por_participaciones(participaciones)

    # =====================================================
    # DISTRIBUCIÓN
    # =====================================================

    def distribuir(
        self,
        actividades: list[dict],
        candidatos: list[dict],
        asignaciones_bloqueadas: list[dict] | None = None,
    ) -> dict:
        if not actividades:
            raise ValueError("Debe registrar al menos una actividad.")
        if not candidatos:
            raise ValueError("Debe cargar una bolsa de candidatos.")

        actividades_validadas = [self.validar_actividad(a) for a in actividades]
        candidatos_trabajo = deepcopy(candidatos)
        candidatos_por_dni = {c["dni"]: c for c in candidatos_trabajo}

        asignaciones = []
        vacantes = []
        bloqueadas = deepcopy(asignaciones_bloqueadas or [])

        # Reconstituir disponibilidad a partir de bloqueos válidos.
        for asignacion in bloqueadas:
            dni = asignacion.get("dni")
            candidato = candidatos_por_dni.get(dni)
            actividad = next(
                (a for a in actividades_validadas if a["id"] == asignacion.get("actividad_id")),
                None,
            )
            if candidato is None or actividad is None:
                continue
            asignacion["bloqueado"] = True
            asignaciones.append(asignacion)
            candidato["asignaciones"].append(
                {
                    "actividad_id": actividad["id"],
                    "fecha_inicio": actividad["fecha_inicio"],
                    "fecha_fin": actividad["fecha_fin"],
                    "turno": actividad["turno"],
                }
            )

        slots = self._construir_slots(actividades_validadas, asignaciones)
        categoria_por_actividad = defaultdict(Counter)
        for asignacion in asignaciones:
            categoria_por_actividad[asignacion["actividad_id"]][
                asignacion.get("categoria", "T4")
            ] += 1

        for slot in slots:
            actividad = slot["actividad"]
            requerimiento = slot["requerimiento"]
            ranking = self.motor_compatibilidad.ordenar_candidatos(
                candidatos_trabajo,
                actividad,
                requerimiento,
                categorias_actividad=categoria_por_actividad[actividad["id"]],
            )

            if not ranking:
                vacantes.append(
                    self._crear_vacante(slot, "Sin candidatos disponibles.")
                )
                continue

            seleccionado = ranking[0]
            candidato = seleccionado["candidato"]
            evaluacion = seleccionado["evaluacion"]
            cumple_nivel = evaluacion["cumple_nivel"]
            puntaje = evaluacion["compatibilidad"]
            observacion = evaluacion["detalle"]
            if not cumple_nivel and requerimiento.get("nivel_minimo"):
                observacion += (
                    f" | Nivel mínimo {requerimiento['nivel_minimo']} no cubierto; "
                    f"se asignó {candidato['categoria']}."
                )

            asignacion = {
                "id": self.nuevo_id("ASI"),
                "slot_id": slot["slot_id"],
                "actividad_id": actividad["id"],
                "actividad_codigo": actividad["codigo"],
                "actividad_nombre": actividad["nombre"],
                "fecha_inicio": actividad["fecha_inicio"],
                "fecha_fin": actividad["fecha_fin"],
                "turno": actividad["turno"],
                "requerimiento_id": requerimiento["id"],
                "cargo_requerido": requerimiento["cargo"],
                "especialidad_requerida": requerimiento["especialidad"],
                "nivel_minimo": requerimiento["nivel_minimo"],
                "dni": candidato["dni"],
                "colaborador": candidato["nombre"],
                "categoria": candidato["categoria"],
                "participaciones": candidato["participaciones"],
                "dias": candidato["dias"],
                "desempeno": candidato["desempeno"],
                "puntaje": round(puntaje, 2),
                "compatibilidad": evaluacion["compatibilidad"],
                "confianza": evaluacion["confianza"],
                "riesgo": evaluacion["riesgo"],
                "score_operativo": evaluacion["score_operativo"],
                "completitud_datos": evaluacion["completitud_datos"],
                "factores": evaluacion["componentes"],
                "alertas": evaluacion["alertas"],
                "observacion": observacion,
                "bloqueado": False,
                "manual": False,
            }
            asignaciones.append(asignacion)
            candidato["asignaciones"].append(
                {
                    "actividad_id": actividad["id"],
                    "fecha_inicio": actividad["fecha_inicio"],
                    "fecha_fin": actividad["fecha_fin"],
                    "turno": actividad["turno"],
                }
            )
            categoria_por_actividad[actividad["id"]][candidato["categoria"]] += 1

        resumen = self._construir_resumen(
            actividades_validadas,
            candidatos_trabajo,
            asignaciones,
            vacantes,
        )
        return {
            "actividades": actividades_validadas,
            "candidatos": candidatos_trabajo,
            "asignaciones": asignaciones,
            "vacantes": vacantes,
            "resumen": resumen,
        }

    def _construir_slots(self, actividades, asignaciones_existentes):
        ocupados = Counter(
            (a.get("actividad_id"), a.get("requerimiento_id"))
            for a in asignaciones_existentes
        )
        criticidad_orden = {"ALTA": 0, "MEDIA": 1, "BAJA": 2}
        actividades_ordenadas = sorted(
            actividades,
            key=lambda a: (
                criticidad_orden.get(a["criticidad"], 1),
                a["fecha_inicio"],
                a["codigo"],
            ),
        )

        # Round-robin para no completar toda una actividad antes de pasar a otra.
        colas = []
        for actividad in actividades_ordenadas:
            slots_actividad = []
            for req in actividad["requerimientos"]:
                faltantes = max(
                    0,
                    req["cantidad"] - ocupados[(actividad["id"], req["id"])],
                )
                for indice in range(faltantes):
                    slots_actividad.append(
                        {
                            "slot_id": self.nuevo_id("SLOT"),
                            "actividad": actividad,
                            "requerimiento": req,
                            "numero": indice + 1,
                        }
                    )
            colas.append(slots_actividad)

        slots = []
        while any(colas):
            for cola in colas:
                if cola:
                    slots.append(cola.pop(0))
        return slots

    def _puntuar(self, candidato, actividad, requerimiento, categorias_actividad):
        """Compatibilidad conservada para llamadas anteriores."""
        evaluacion = self.motor_compatibilidad.evaluar_candidato(
            candidato,
            actividad,
            requerimiento,
            categorias_actividad=categorias_actividad,
        )
        return (
            evaluacion["compatibilidad"],
            evaluacion["detalle"],
            evaluacion["cumple_nivel"],
        )

    @staticmethod
    def _coincide(requerido, opciones):
        if not requerido:
            return True
        for opcion in opciones:
            if not opcion:
                continue
            if requerido == opcion or requerido in opcion or opcion in requerido:
                return True
        return False

    @classmethod
    def _turnos_conflictivos(cls, turno_a, turno_b):
        a = cls.normalizar_turno(turno_a)
        b = cls.normalizar_turno(turno_b)
        return a == "AMBOS" or b == "AMBOS" or a == b

    @classmethod
    def _periodos_superpuestos(cls, inicio_a, fin_a, inicio_b, fin_b):
        return inicio_a <= fin_b and fin_a >= inicio_b

    def _tiene_conflicto(self, candidato, actividad):
        return self.motor_disponibilidad.tiene_conflicto(candidato, actividad)

    def _crear_vacante(self, slot, motivo):
        actividad = slot["actividad"]
        req = slot["requerimiento"]
        return {
            "id": self.nuevo_id("VAC"),
            "slot_id": slot["slot_id"],
            "actividad_id": actividad["id"],
            "actividad_codigo": actividad["codigo"],
            "actividad_nombre": actividad["nombre"],
            "fecha_inicio": actividad["fecha_inicio"],
            "fecha_fin": actividad["fecha_fin"],
            "turno": actividad["turno"],
            "requerimiento_id": req["id"],
            "cargo_requerido": req["cargo"],
            "especialidad_requerida": req["especialidad"],
            "nivel_minimo": req["nivel_minimo"],
            "motivo": motivo,
        }

    def _construir_resumen(self, actividades, candidatos, asignaciones, vacantes):
        resumen_actividades = []
        for actividad in actividades:
            requeridos = sum(r["cantidad"] for r in actividad["requerimientos"])
            asignados = sum(
                1 for a in asignaciones if a["actividad_id"] == actividad["id"]
            )
            vacantes_actividad = sum(
                1 for v in vacantes if v["actividad_id"] == actividad["id"]
            )
            categorias = Counter(
                a["categoria"]
                for a in asignaciones
                if a["actividad_id"] == actividad["id"]
            )
            desempenos = [
                float(a.get("desempeno", 0))
                for a in asignaciones
                if a["actividad_id"] == actividad["id"]
            ]
            resumen_actividades.append(
                {
                    "actividad_id": actividad["id"],
                    "codigo": actividad["codigo"],
                    "actividad": actividad["nombre"],
                    "requeridos": requeridos,
                    "asignados": asignados,
                    "vacantes": vacantes_actividad,
                    "promedio_desempeno": round(
                        sum(desempenos) / len(desempenos), 2
                    ) if desempenos else 0,
                    "categorias": dict(categorias),
                }
            )

        dnis_asignados = {a["dni"] for a in asignaciones}
        no_asignados = [c for c in candidatos if c["dni"] not in dnis_asignados]
        return {
            "total_actividades": len(actividades),
            "total_requeridos": sum(
                sum(r["cantidad"] for r in a["requerimientos"])
                for a in actividades
            ),
            "total_asignaciones": len(asignaciones),
            "total_vacantes": len(vacantes),
            "candidatos_bolsa": len(candidatos),
            "candidatos_no_asignados": len(no_asignados),
            "actividades": resumen_actividades,
            "no_asignados": no_asignados,
        }

    # =====================================================
    # AJUSTE MANUAL
    # =====================================================

    def candidatos_disponibles_para_slot(
        self,
        actividad,
        candidatos,
        asignaciones,
        excluir_asignacion_id=None,
    ):
        actividad = self.validar_actividad(actividad)
        disponibles = []
        for candidato_original in candidatos:
            candidato = deepcopy(candidato_original)
            candidato["asignaciones"] = []
            for asignacion in asignaciones:
                if asignacion.get("id") == excluir_asignacion_id:
                    continue
                if asignacion.get("dni") != candidato["dni"]:
                    continue
                candidato["asignaciones"].append(
                    {
                        "actividad_id": asignacion["actividad_id"],
                        "fecha_inicio": asignacion["fecha_inicio"],
                        "fecha_fin": asignacion["fecha_fin"],
                        "turno": asignacion["turno"],
                    }
                )
            if not self._tiene_conflicto(candidato, actividad):
                disponibles.append(candidato)
        return disponibles

    def evaluar_candidato_para_asignacion(
        self,
        candidato,
        actividad,
        requerimiento,
        asignaciones=None,
    ):
        categorias = Counter(
            a.get("categoria", "T4")
            for a in (asignaciones or [])
            if a.get("actividad_id") == actividad.get("id")
        )
        candidato_trabajo = deepcopy(candidato)
        candidato_trabajo.update(
            self.motor_compatibilidad.enriquecer_candidato(candidato_trabajo)
        )
        return self.motor_compatibilidad.evaluar_candidato(
            candidato_trabajo,
            actividad,
            requerimiento,
            categorias_actividad=categorias,
        )

    def construir_resumen(self, actividades, candidatos, asignaciones, vacantes):
        return self._construir_resumen(
            actividades, candidatos, asignaciones, vacantes
        )

    # =====================================================
    # BORRADORES JSON
    # =====================================================

    def guardar_borrador(self, ruta, plan):
        ruta = Path(ruta).expanduser().resolve()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        contenido = deepcopy(plan)
        contenido["version_borrador"] = 1
        contenido["guardado_en"] = datetime.now().isoformat(timespec="seconds")
        with ruta.open("w", encoding="utf-8") as archivo:
            json.dump(contenido, archivo, ensure_ascii=False, indent=2)
        return str(ruta)

    def abrir_borrador(self, ruta):
        ruta = Path(ruta).expanduser().resolve()
        if not ruta.exists():
            raise ValueError("El borrador seleccionado no existe.")
        with ruta.open("r", encoding="utf-8") as archivo:
            contenido = json.load(archivo)
        if not isinstance(contenido, dict):
            raise ValueError("El borrador no tiene una estructura válida.")
        return contenido
