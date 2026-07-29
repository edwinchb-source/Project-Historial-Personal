from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import unicodedata

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from models.conexion import Conexion
from services.runtime_paths import resource_root, templates_dir
from utils.backup import realizar_backup


class ImportadorExperienciasMasivo:
    """Analiza e importa experiencias desde una plantilla controlada.

    Reglas centrales:
    - El análisis no modifica la base.
    - Los duplicados exactos solo se consideran una vez.
    - Los registros observados no se importan.
    - La importación se ejecuta en una sola transacción.
    """

    HOJA = "EXPERIENCIAS"
    FORMATOS_FECHA = ("%d-%m-%Y", "%Y-%m-%d")
    TURNOS_VALIDOS = {"DIA", "NOCHE", "AMBOS"}
    RECOMENDADO_VALIDO = {"", "SI", "NO"}

    ACCION_IMPORTAR = "IMPORTAR"
    ACCION_DUPLICADO_EXCEL = "DUPLICADO_EXCEL"
    ACCION_DUPLICADO_BASE = "DUPLICADO_BASE"
    ACCION_OBSERVADO = "OBSERVADO"
    ACCION_SUPERPOSICION_AUTORIZADA = "SUPERPOSICION_AUTORIZADA"

    ENCABEZADOS = {
        "dni": {"dni", "documento", "numero_documento"},
        "nombre_completo": {
            "apellidos_y_nombres",
            "apellidos_nombres",
            "nombres_y_apellidos",
            "colaborador",
            "nombre_completo",
        },
        "codigo_proyecto": {"codigo_proyecto", "codigoproyecto", "proyecto_codigo"},
        "nombre_proyecto": {"nombre_proyecto", "proyecto"},
        "codigo_cargo": {"codigo_cargo", "codigocargo", "cargo_codigo"},
        "nombre_cargo": {"nombre_cargo", "cargo"},
        "fecha_inicio": {"fecha_inicio", "fechainicio", "inicio"},
        "fecha_fin": {"fecha_fin", "fechafin", "fin"},
        "dias_trabajados": {"dias_trabajados", "diastrabajados", "dias"},
        "turno": {"turno"},
        "supervisor": {"supervisor"},
        "actividad": {"actividad", "actividad_realizada", "servicio_realizado"},
        "desempeno": {"desempeno", "desempeño", "calificacion", "calificación"},
        "observaciones": {"observaciones", "observacion"},
        "planificador": {"planificador"},
        "residente": {"residente"},
        "recomendado": {"recomendado", "recomendacion"},
        "calificacion_tecnica": {"calificacion_tecnica", "calificaciontecnica"},
        "calificacion_seguridad": {"calificacion_seguridad", "calificacionseguridad"},
        "calificacion_disciplina": {"calificacion_disciplina", "calificaciondisciplina"},
        "motivo_salida": {"motivo_salida", "motivosalida"},
    }

    REQUERIDOS = {
        "dni",
        "nombre_completo",
        "codigo_proyecto",
        "codigo_cargo",
        "fecha_inicio",
        "fecha_fin",
        "dias_trabajados",
        "turno",
        "supervisor",
        "actividad",
        "desempeno",
    }

    def __init__(self, ruta_bd=None):
        self.bd = Conexion()
        if ruta_bd is not None:
            self.bd.bd = Path(ruta_bd)
        self.proyecto = resource_root()
        self._asegurar_columna_actividad()

    # =====================================================
    # API PÚBLICA
    # =====================================================

    def ruta_plantilla(self):
        ruta = templates_dir() / "plantilla_importacion_experiencias_masiva.xlsx"
        if not ruta.exists():
            raise FileNotFoundError(f"No se encontró la plantilla: {ruta}")
        return ruta

    def analizar(self, archivo, permitir_superposiciones=False):
        archivo = Path(archivo).expanduser().resolve()
        if not archivo.exists():
            raise ValueError("El archivo seleccionado no existe.")
        if archivo.suffix.lower() not in {".xlsx", ".xlsm"}:
            raise ValueError("Seleccione un archivo Excel .xlsx o .xlsm.")

        filas = self._leer_excel(archivo)
        resultados = self._analizar_filas(
            filas,
            permitir_superposiciones=bool(permitir_superposiciones),
        )
        return self._construir_resumen(archivo, resultados, permitir_superposiciones)

    def importar(self, analisis):
        if not analisis or not analisis.get("filas"):
            raise ValueError("Primero debe analizar un archivo Excel.")

        candidatos = [
            fila
            for fila in analisis["filas"]
            if fila["valido"]
            and fila["accion"]
            in {self.ACCION_IMPORTAR, self.ACCION_SUPERPOSICION_AUTORIZADA}
        ]
        if not candidatos:
            raise ValueError("No existen experiencias válidas pendientes de importar.")

        respaldo = realizar_backup()
        conexion = self.bd.conectar()
        try:
            self._asegurar_columna_actividad(conexion)
            cursor = conexion.cursor()
            conexion.execute("BEGIN")

            for fila in candidatos:
                d = fila["datos"]
                cursor.execute(
                    """
                    INSERT INTO ParticipacionProyecto(
                        idColaborador, idProyecto, idCargo,
                        fechaInicio, fechaFin, diasTrabajados,
                        turno, supervisor, observaciones, desempeno,
                        estado, planificador, residente, motivoSalida,
                        calificacionTecnica, calificacionSeguridad,
                        calificacionDisciplina, recomendado,
                        actividadImportada
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVO', ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        d["id_colaborador"],
                        d["id_proyecto"],
                        d["id_cargo"],
                        d["fecha_inicio"],
                        d["fecha_fin"],
                        d["dias_trabajados"],
                        d["turno"],
                        d["supervisor"],
                        d["observaciones"],
                        d["desempeno"],
                        d["planificador"] or None,
                        d["residente"] or None,
                        d["motivo_salida"] or None,
                        d["calificacion_tecnica"],
                        d["calificacion_seguridad"],
                        d["calificacion_disciplina"],
                        d["recomendado"] or None,
                        d["actividad"],
                    ),
                )

            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

        return {
            "insertados": len(candidatos),
            "omitidos": analisis.get("total", 0) - len(candidatos),
            "respaldo": str(respaldo),
        }

    def exportar_resultado(self, analisis, ruta_salida):
        if not analisis:
            raise ValueError("No existe un análisis para exportar.")

        ruta = Path(ruta_salida).expanduser().resolve()
        ruta.parent.mkdir(parents=True, exist_ok=True)

        libro = Workbook()
        resumen = libro.active
        resumen.title = "Resumen"
        resumen.sheet_view.showGridLines = False
        resumen.append(["Indicador", "Cantidad"])
        indicadores = (
            ("Total de filas", analisis.get("total", 0)),
            ("Importables", analisis.get("validos", 0)),
            ("Duplicados Excel", analisis.get("duplicados_excel", 0)),
            ("Duplicados base", analisis.get("duplicados_base", 0)),
            ("Observados", analisis.get("observados", 0)),
            ("Superposiciones autorizadas", analisis.get("superposiciones_autorizadas", 0)),
            ("Filas con advertencias", analisis.get("con_advertencias", 0)),
        )
        for indicador in indicadores:
            resumen.append(list(indicador))

        detalle = libro.create_sheet("Detalle")
        detalle.sheet_view.showGridLines = False
        detalle.append([
            "Fila", "DNI", "Colaborador", "Proyecto", "Cargo",
            "Inicio", "Fin", "Actividad", "Desempeño", "Acción",
            "Resultado", "Observación", "Advertencias",
        ])
        for fila in analisis.get("filas", []):
            d = fila["datos"]
            detalle.append([
                fila["numero_fila"],
                d.get("dni", ""),
                d.get("nombre_oficial", d.get("nombre_excel", "")),
                d.get("codigo_proyecto", ""),
                d.get("codigo_cargo", ""),
                d.get("fecha_inicio", ""),
                d.get("fecha_fin", ""),
                d.get("actividad", ""),
                d.get("desempeno", ""),
                fila["accion"],
                "VÁLIDO" if fila["valido"] else "NO IMPORTAR",
                fila["observacion"],
                " | ".join(fila.get("advertencias", [])),
            ])

        self._estilizar_hoja(resumen, [28, 18])
        self._estilizar_hoja(
            detalle,
            [8, 14, 32, 18, 18, 14, 14, 38, 14, 26, 16, 54, 54],
        )
        libro.save(ruta)
        return str(ruta)

    # =====================================================
    # LECTURA Y ANÁLISIS
    # =====================================================

    def _leer_excel(self, archivo):
        libro = load_workbook(archivo, read_only=True, data_only=True)
        try:
            hoja = libro[self.HOJA] if self.HOJA in libro.sheetnames else libro.active
            iterador = hoja.iter_rows(values_only=True)
            encabezados_originales = next(iterador, None)
            if not encabezados_originales:
                raise ValueError("El archivo no contiene encabezados.")

            mapa = self._mapear_encabezados(encabezados_originales)
            faltantes = sorted(self.REQUERIDOS - set(mapa))
            if faltantes:
                raise ValueError(
                    "Faltan columnas obligatorias: " + ", ".join(faltantes)
                )

            filas = []
            for numero, valores in enumerate(iterador, start=2):
                if all(self._texto(v) == "" for v in valores):
                    continue
                datos = {
                    campo: valores[indice] if indice < len(valores) else None
                    for campo, indice in mapa.items()
                }
                filas.append({"numero_fila": numero, "datos_originales": datos})
        finally:
            libro.close()

        if not filas:
            raise ValueError("El archivo no contiene experiencias para analizar.")
        return filas

    def _analizar_filas(self, filas, permitir_superposiciones):
        conexion = self.bd.conectar()
        try:
            self._asegurar_columna_actividad(conexion)
            colaboradores = {}
            for row in conexion.execute(
                """
                SELECT idColaborador, dni, nombres, apellidoPaterno,
                       apellidoMaterno, estado
                FROM Colaborador
                """
            ).fetchall():
                nombre = self._nombre_oficial(row[3], row[4], row[2])
                colaboradores[str(row[1]).strip()] = {
                    "id": row[0], "nombre": nombre, "estado": row[5]
                }

            proyectos = {
                self._normalizar_codigo(row[1]): {
                    "id": row[0], "nombre": row[2], "estado": row[3]
                }
                for row in conexion.execute(
                    "SELECT idProyecto, codigoProyecto, nombreProyecto, estado FROM Proyecto"
                ).fetchall()
                if row[1]
            }
            cargos = {
                self._normalizar_codigo(row[1]): {
                    "id": row[0], "nombre": row[2], "estado": row[3]
                }
                for row in conexion.execute(
                    "SELECT idCargo, codigo, nombre, estado FROM Cargo"
                ).fetchall()
                if row[1]
            }

            exactos_base = set()
            periodos_base = defaultdict(list)
            for row in conexion.execute(
                """
                SELECT pp.idParticipacion, c.dni, c.apellidoPaterno,
                       c.apellidoMaterno, c.nombres, pp.fechaInicio,
                       COALESCE(pp.fechaFin, pp.fechaInicio),
                       COALESCE(pp.actividadImportada, ''),
                       pp.desempeno
                FROM ParticipacionProyecto pp
                INNER JOIN Colaborador c ON c.idColaborador=pp.idColaborador
                """
            ).fetchall():
                nombre = self._nombre_oficial(row[2], row[3], row[4])
                clave = self._clave_duplicado(
                    str(row[1]).strip(), nombre, row[5], row[6], row[7], row[8]
                )
                if self._normalizar_texto(row[7]):
                    exactos_base.add(clave)
                periodos_base[str(row[1]).strip()].append(
                    {"inicio": row[5], "fin": row[6], "id": row[0], "actividad": row[7]}
                )
        finally:
            conexion.close()

        exactos_archivo = set()
        periodos_archivo = defaultdict(list)
        resultados = []

        for fila in filas:
            numero = fila["numero_fila"]
            o = fila["datos_originales"]
            errores = []
            advertencias = []

            dni = self._solo_digitos(o.get("dni"))
            nombre_excel = self._texto(o.get("nombre_completo"))
            codigo_proyecto = self._normalizar_codigo(o.get("codigo_proyecto"))
            codigo_cargo = self._normalizar_codigo(o.get("codigo_cargo"))
            actividad = self._texto(o.get("actividad"))

            if len(dni) != 8:
                errores.append("El DNI debe contener exactamente 8 dígitos.")

            colaborador = colaboradores.get(dni)
            proyecto = proyectos.get(codigo_proyecto)
            cargo = cargos.get(codigo_cargo)

            if colaborador is None:
                errores.append("El DNI no está registrado como colaborador.")
                nombre_oficial = nombre_excel
            else:
                nombre_oficial = colaborador["nombre"]
                if nombre_excel and self._normalizar_texto(nombre_excel) != self._normalizar_texto(nombre_oficial):
                    advertencias.append(
                        f"El nombre del Excel no coincide con la base. Se usará: {nombre_oficial}."
                    )

            if proyecto is None:
                errores.append("El código de proyecto no existe.")
            if cargo is None:
                errores.append("El código de cargo no existe.")
            if not actividad:
                errores.append("La actividad es obligatoria.")

            fecha_inicio = self._fecha(o.get("fecha_inicio"), "La fecha de inicio", errores)
            fecha_fin = self._fecha(o.get("fecha_fin"), "La fecha fin", errores)
            if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
                errores.append("La fecha de inicio no puede ser posterior a la fecha fin.")

            dias = self._entero(o.get("dias_trabajados"), "Los días trabajados", errores, 1, None)
            desempeno = self._decimal(o.get("desempeno"), "El desempeño", errores, 0, 20)

            turno = self._normalizar_texto(o.get("turno"))
            supervisor = self._texto(o.get("supervisor"))
            if turno not in self.TURNOS_VALIDOS:
                errores.append("El turno debe ser DIA, NOCHE o AMBOS.")
            if not supervisor:
                errores.append("El supervisor es obligatorio.")

            if fecha_inicio and fecha_fin and dias is not None:
                dias_calendario = (
                    datetime.strptime(fecha_fin, "%Y-%m-%d").date()
                    - datetime.strptime(fecha_inicio, "%Y-%m-%d").date()
                ).days + 1
                if dias != dias_calendario:
                    advertencias.append(
                        f"Días ingresados: {dias}; periodo calendario: {dias_calendario}."
                    )

            cal_tecnica = self._entero(o.get("calificacion_tecnica"), "La calificación técnica", errores, 0, 20, opcional=True)
            cal_seguridad = self._entero(o.get("calificacion_seguridad"), "La calificación de seguridad", errores, 0, 20, opcional=True)
            cal_disciplina = self._entero(o.get("calificacion_disciplina"), "La calificación de disciplina", errores, 0, 20, opcional=True)
            recomendado = self._normalizar_texto(o.get("recomendado"))
            if recomendado not in self.RECOMENDADO_VALIDO:
                errores.append("Recomendado debe ser SI, NO o quedar vacío.")

            clave = self._clave_duplicado(
                dni, nombre_oficial, fecha_inicio, fecha_fin, actividad, desempeno
            )

            accion = self.ACCION_IMPORTAR
            valido = not errores

            if not errores and clave in exactos_archivo:
                accion = self.ACCION_DUPLICADO_EXCEL
                valido = False
                errores.append("Duplicado exacto dentro del Excel. Solo se considerará la primera fila.")
            elif not errores and clave in exactos_base:
                accion = self.ACCION_DUPLICADO_BASE
                valido = False
                errores.append("La experiencia exacta ya existe en la base de datos.")
            elif not errores:
                exactos_archivo.add(clave)

                conflictos = []
                for periodo in periodos_base[dni] + periodos_archivo[dni]:
                    if fecha_inicio <= periodo["fin"] and fecha_fin >= periodo["inicio"]:
                        conflictos.append(periodo)

                if conflictos:
                    if permitir_superposiciones:
                        accion = self.ACCION_SUPERPOSICION_AUTORIZADA
                        advertencias.append(
                            "La fila presenta superposición, autorizada explícitamente por el usuario."
                        )
                    else:
                        accion = self.ACCION_OBSERVADO
                        valido = False
                        errores.append(
                            "Existe una experiencia superpuesta en ese periodo. Revise antes de autorizar."
                        )

            datos = {
                "id_colaborador": colaborador["id"] if colaborador else None,
                "id_proyecto": proyecto["id"] if proyecto else None,
                "id_cargo": cargo["id"] if cargo else None,
                "dni": dni,
                "nombre_excel": nombre_excel,
                "nombre_oficial": nombre_oficial,
                "codigo_proyecto": codigo_proyecto,
                "codigo_cargo": codigo_cargo,
                "fecha_inicio": fecha_inicio,
                "fecha_fin": fecha_fin,
                "dias_trabajados": dias,
                "turno": turno,
                "supervisor": supervisor,
                "actividad": actividad,
                "desempeno": float(desempeno) if desempeno is not None else None,
                "observaciones": self._texto(o.get("observaciones")),
                "planificador": self._texto(o.get("planificador")),
                "residente": self._texto(o.get("residente")),
                "recomendado": recomendado,
                "calificacion_tecnica": cal_tecnica,
                "calificacion_seguridad": cal_seguridad,
                "calificacion_disciplina": cal_disciplina,
                "motivo_salida": self._texto(o.get("motivo_salida")),
            }

            if valido:
                periodos_archivo[dni].append(
                    {"inicio": fecha_inicio, "fin": fecha_fin, "id": numero, "actividad": actividad}
                )
            elif accion == self.ACCION_IMPORTAR:
                accion = self.ACCION_OBSERVADO

            observacion = " | ".join(errores) if errores else "Fila válida para importar."
            resultados.append({
                "numero_fila": numero,
                "accion": accion,
                "valido": valido,
                "observacion": observacion,
                "advertencias": advertencias,
                "datos": datos,
            })

        return resultados

    # =====================================================
    # RESUMEN / UTILIDADES
    # =====================================================

    def _construir_resumen(self, archivo, filas, permitir_superposiciones):
        return {
            "archivo": str(archivo),
            "permitir_superposiciones": bool(permitir_superposiciones),
            "filas": filas,
            "total": len(filas),
            "validos": sum(1 for f in filas if f["valido"]),
            "duplicados_excel": sum(1 for f in filas if f["accion"] == self.ACCION_DUPLICADO_EXCEL),
            "duplicados_base": sum(1 for f in filas if f["accion"] == self.ACCION_DUPLICADO_BASE),
            "observados": sum(1 for f in filas if f["accion"] == self.ACCION_OBSERVADO),
            "superposiciones_autorizadas": sum(1 for f in filas if f["accion"] == self.ACCION_SUPERPOSICION_AUTORIZADA),
            "con_advertencias": sum(1 for f in filas if f.get("advertencias")),
        }

    def _asegurar_columna_actividad(self, conexion=None):
        propia = conexion is None
        conexion = conexion or self.bd.conectar()
        try:
            columnas = {
                row[1]
                for row in conexion.execute("PRAGMA table_info(ParticipacionProyecto)").fetchall()
            }
            if "actividadImportada" not in columnas:
                conexion.execute(
                    "ALTER TABLE ParticipacionProyecto ADD COLUMN actividadImportada TEXT"
                )
                conexion.execute(
                    "CREATE INDEX IF NOT EXISTS idx_participacion_actividad_importada "
                    "ON ParticipacionProyecto(actividadImportada)"
                )
                conexion.commit()
        finally:
            if propia:
                conexion.close()

    def _mapear_encabezados(self, encabezados):
        aliases = {}
        for campo, nombres in self.ENCABEZADOS.items():
            aliases[self._normalizar_encabezado(campo)] = campo
            for nombre in nombres:
                aliases[self._normalizar_encabezado(nombre)] = campo
        resultado = {}
        for indice, valor in enumerate(encabezados):
            campo = aliases.get(self._normalizar_encabezado(valor))
            if campo and campo not in resultado:
                resultado[campo] = indice
        return resultado

    @classmethod
    def _clave_duplicado(cls, dni, nombre, inicio, fin, actividad, desempeno):
        return (
            cls._solo_digitos(dni),
            cls._normalizar_texto(nombre),
            str(inicio or ""),
            str(fin or ""),
            cls._normalizar_texto(actividad),
            cls._decimal_clave(desempeno),
        )

    @staticmethod
    def _nombre_oficial(apellido_paterno, apellido_materno, nombres):
        return " ".join(
            parte.strip()
            for parte in (apellido_paterno or "", apellido_materno or "", nombres or "")
            if str(parte or "").strip()
        )

    @staticmethod
    def _texto(valor):
        if valor is None:
            return ""
        if isinstance(valor, float) and valor.is_integer():
            return str(int(valor))
        return str(valor).strip()

    @classmethod
    def _solo_digitos(cls, valor):
        return re.sub(r"\D", "", cls._texto(valor))

    @classmethod
    def _normalizar_codigo(cls, valor):
        return cls._normalizar_texto(valor).replace(" ", "")

    @staticmethod
    def _normalizar_texto(valor):
        texto = str(valor or "").strip().upper()
        texto = unicodedata.normalize("NFKD", texto)
        texto = "".join(c for c in texto if not unicodedata.combining(c))
        return re.sub(r"\s+", " ", texto)

    @classmethod
    def _normalizar_encabezado(cls, valor):
        texto = cls._normalizar_texto(valor).lower()
        return re.sub(r"[^a-z0-9]+", "_", texto).strip("_")

    @staticmethod
    def _decimal_clave(valor):
        if valor in (None, ""):
            return ""
        try:
            return format(Decimal(str(valor)).quantize(Decimal("0.01")), "f")
        except (InvalidOperation, ValueError):
            return str(valor)

    @classmethod
    def _fecha(cls, valor, nombre, errores):
        if valor is None or cls._texto(valor) == "":
            errores.append(f"{nombre} es obligatoria.")
            return None
        if isinstance(valor, datetime):
            return valor.strftime("%Y-%m-%d")
        if isinstance(valor, date):
            return valor.strftime("%Y-%m-%d")
        texto = cls._texto(valor)
        for formato in cls.FORMATOS_FECHA:
            try:
                return datetime.strptime(texto, formato).strftime("%Y-%m-%d")
            except ValueError:
                continue
        errores.append(f"{nombre} debe tener formato DD-MM-AAAA o AAAA-MM-DD.")
        return None

    @classmethod
    def _entero(cls, valor, nombre, errores, minimo=None, maximo=None, opcional=False):
        if valor is None or cls._texto(valor) == "":
            if opcional:
                return None
            errores.append(f"{nombre} es obligatorio.")
            return None
        try:
            numero = int(float(str(valor)))
        except ValueError:
            errores.append(f"{nombre} debe ser un número entero.")
            return None
        if minimo is not None and numero < minimo:
            errores.append(f"{nombre} no puede ser menor que {minimo}.")
        if maximo is not None and numero > maximo:
            errores.append(f"{nombre} no puede ser mayor que {maximo}.")
        return numero

    @classmethod
    def _decimal(cls, valor, nombre, errores, minimo=None, maximo=None):
        if valor is None or cls._texto(valor) == "":
            errores.append(f"{nombre} es obligatorio.")
            return None
        try:
            numero = Decimal(str(valor))
        except InvalidOperation:
            errores.append(f"{nombre} debe ser numérico.")
            return None
        if minimo is not None and numero < Decimal(str(minimo)):
            errores.append(f"{nombre} no puede ser menor que {minimo}.")
        if maximo is not None and numero > Decimal(str(maximo)):
            errores.append(f"{nombre} no puede ser mayor que {maximo}.")
        return numero

    @staticmethod
    def _estilizar_hoja(hoja, anchos):
        azul = "0B3A63"
        blanco = "FFFFFF"
        for celda in hoja[1]:
            celda.fill = PatternFill("solid", fgColor=azul)
            celda.font = Font(color=blanco, bold=True)
            celda.alignment = Alignment(horizontal="center", vertical="center")
        for indice, ancho in enumerate(anchos, start=1):
            hoja.column_dimensions[chr(64 + indice)].width = ancho
        hoja.freeze_panes = "A2"
        for fila in hoja.iter_rows(min_row=2):
            for celda in fila:
                celda.alignment = Alignment(vertical="top", wrap_text=True)
