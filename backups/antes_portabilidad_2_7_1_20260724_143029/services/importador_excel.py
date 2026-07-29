from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
import re
import sqlite3
import unicodedata

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from models.conexion import Conexion
from services.runtime_paths import resource_root, templates_dir


class ImportadorExcel:
    """Analiza e importa colaboradores y experiencias desde Excel.

    La importación se ejecuta mediante una transacción SQLite por lote.
    El análisis no modifica la base de datos.
    """

    TIPO_COLABORADORES = "COLABORADORES"
    TIPO_EXPERIENCIAS = "EXPERIENCIAS"

    ACCION_NUEVO = "NUEVO"
    ACCION_ACTUALIZAR = "ACTUALIZAR"
    ACCION_SIN_CAMBIOS = "SIN CAMBIOS"
    ACCION_IMPORTAR = "IMPORTAR"
    ACCION_RECHAZAR = "RECHAZAR"

    FORMATO_FECHA = "%Y-%m-%d"
    FORMATOS_FECHA_ACEPTADOS = ("%Y-%m-%d", "%d-%m-%Y")
    ESTADOS_VALIDOS = {"ACTIVO", "INACTIVO"}
    RECOMENDADO_VALIDO = {"SI", "NO", ""}

    ENCABEZADOS_COLABORADORES = {
        "dni": {"dni", "documento", "numero_documento", "nro_documento"},
        "nombres": {"nombres", "nombre"},
        "apellido_paterno": {
            "apellido_paterno",
            "apellidopaterno",
            "paterno",
        },
        "apellido_materno": {
            "apellido_materno",
            "apellidomaterno",
            "materno",
        },
        "fecha_nacimiento": {
            "fecha_nacimiento",
            "fechanacimiento",
            "nacimiento",
        },
        "correo": {"correo", "email", "correo_electronico"},
        "telefono": {"telefono", "celular", "movil"},
        "fecha_ingreso_mainin": {
            "fecha_ingreso_mainin",
            "fechaingresomainin",
            "fecha_ingreso",
            "ingreso_mainin",
        },
        "estado": {"estado", "status"},
    }

    ENCABEZADOS_EXPERIENCIAS = {
        "dni": {"dni", "documento", "numero_documento"},
        "codigo_proyecto": {
            "codigo_proyecto",
            "codigoproyecto",
            "proyecto_codigo",
        },
        "codigo_cargo": {
            "codigo_cargo",
            "codigocargo",
            "cargo_codigo",
        },
        "fecha_inicio": {"fecha_inicio", "fechainicio", "inicio"},
        "fecha_fin": {"fecha_fin", "fechafin", "fin"},
        "dias_trabajados": {
            "dias_trabajados",
            "diastrabajados",
            "dias",
        },
        "turno": {"turno"},
        "supervisor": {"supervisor"},
        "observaciones": {"observaciones", "observacion"},
        "desempeno": {"desempeno", "desempeño", "calificacion"},
        "planificador": {"planificador"},
        "residente": {"residente"},
        "motivo_salida": {"motivo_salida", "motivosalida"},
        "calificacion_tecnica": {
            "calificacion_tecnica",
            "calificaciontecnica",
        },
        "calificacion_seguridad": {
            "calificacion_seguridad",
            "calificacionseguridad",
        },
        "calificacion_disciplina": {
            "calificacion_disciplina",
            "calificaciondisciplina",
        },
        "recomendado": {"recomendado", "recomendacion"},
    }

    REQUERIDOS_COLABORADORES = {
        "dni",
        "nombres",
        "apellido_paterno",
        "apellido_materno",
    }

    REQUERIDOS_EXPERIENCIAS = {
        "dni",
        "codigo_proyecto",
        "codigo_cargo",
        "fecha_inicio",
        "fecha_fin",
        "dias_trabajados",
        "turno",
        "supervisor",
        "desempeno",
    }

    def __init__(self):
        self.bd = Conexion()
        self.proyecto = resource_root()

    # =====================================================
    # API PÚBLICA
    # =====================================================

    def analizar(self, archivo, tipo):
        tipo = self._validar_tipo(tipo)
        archivo = Path(archivo).expanduser().resolve()

        if not archivo.exists():
            raise ValueError("El archivo seleccionado no existe.")

        if archivo.suffix.lower() not in {".xlsx", ".xlsm"}:
            raise ValueError("Seleccione un archivo Excel .xlsx o .xlsm.")

        filas = self._leer_excel(archivo, tipo)

        if tipo == self.TIPO_COLABORADORES:
            resultados = self._analizar_colaboradores(filas)
        else:
            resultados = self._analizar_experiencias(filas)

        return self._construir_resumen(archivo, tipo, resultados)

    def importar(self, analisis, actualizar_existentes=False):
        if not analisis or not analisis.get("filas"):
            raise ValueError("Primero debe analizar un archivo Excel.")

        tipo = self._validar_tipo(analisis.get("tipo"))

        if tipo == self.TIPO_COLABORADORES:
            return self._importar_colaboradores(
                analisis,
                actualizar_existentes=actualizar_existentes,
            )

        return self._importar_experiencias(analisis)

    def exportar_resultado(self, analisis, ruta_salida):
        if not analisis:
            raise ValueError("No existe un análisis para exportar.")

        ruta_salida = Path(ruta_salida).expanduser().resolve()
        ruta_salida.parent.mkdir(parents=True, exist_ok=True)

        libro = Workbook()
        hoja = libro.active
        hoja.title = "Resultado"
        hoja.sheet_view.showGridLines = False

        encabezados = [
            "Fila",
            "Clave",
            "Acción",
            "Resultado",
            "Observación",
        ]
        hoja.append(encabezados)

        for fila in analisis.get("filas", []):
            hoja.append(
                [
                    fila["numero_fila"],
                    fila["clave"],
                    fila["accion"],
                    "VÁLIDO" if fila["valido"] else "OBSERVADO",
                    fila["observacion"],
                ]
            )

        azul = "0B3A63"
        blanco = "FFFFFF"
        rojo = "FDECEC"
        verde = "E8F5E9"
        amarillo = "FFF8E1"

        for celda in hoja[1]:
            celda.fill = PatternFill("solid", fgColor=azul)
            celda.font = Font(color=blanco, bold=True)
            celda.alignment = Alignment(horizontal="center")

        for numero_fila in range(2, hoja.max_row + 1):
            resultado = hoja.cell(numero_fila, 4).value
            accion = hoja.cell(numero_fila, 3).value

            color = verde
            if resultado == "OBSERVADO":
                color = rojo
            elif accion in {self.ACCION_ACTUALIZAR, self.ACCION_SIN_CAMBIOS}:
                color = amarillo

            for columna in range(1, 6):
                hoja.cell(numero_fila, columna).fill = PatternFill(
                    "solid",
                    fgColor=color,
                )
                hoja.cell(numero_fila, columna).alignment = Alignment(
                    vertical="top",
                    wrap_text=True,
                )

        anchos = [10, 28, 18, 16, 70]
        for indice, ancho in enumerate(anchos, start=1):
            hoja.column_dimensions[get_column_letter(indice)].width = ancho

        hoja.freeze_panes = "A2"
        hoja.auto_filter.ref = f"A1:E{hoja.max_row}"

        resumen = libro.create_sheet("Resumen")
        resumen.sheet_view.showGridLines = False
        resumen.append(["Indicador", "Cantidad"])
        resumen.append(["Total de filas", analisis.get("total", 0)])
        resumen.append(["Válidos", analisis.get("validos", 0)])
        resumen.append(["Observados", analisis.get("errores", 0)])
        resumen.append(["Nuevos", analisis.get("nuevos", 0)])
        resumen.append(["Actualizaciones", analisis.get("actualizaciones", 0)])
        resumen.append(["Sin cambios", analisis.get("sin_cambios", 0)])

        for celda in resumen[1]:
            celda.fill = PatternFill("solid", fgColor=azul)
            celda.font = Font(color=blanco, bold=True)
        resumen.column_dimensions["A"].width = 28
        resumen.column_dimensions["B"].width = 16

        libro.save(ruta_salida)
        return str(ruta_salida)

    def ruta_plantilla(self, tipo):
        tipo = self._validar_tipo(tipo)
        nombre = (
            "plantilla_colaboradores.xlsx"
            if tipo == self.TIPO_COLABORADORES
            else "plantilla_experiencias.xlsx"
        )
        ruta = templates_dir() / nombre

        if not ruta.exists():
            raise FileNotFoundError(
                f"No se encontró la plantilla esperada: {ruta}"
            )

        return ruta

    # =====================================================
    # LECTURA DE EXCEL
    # =====================================================

    def _leer_excel(self, archivo, tipo):
        libro = load_workbook(
            filename=archivo,
            read_only=True,
            data_only=True,
        )
        hoja = libro.active

        filas_iterador = hoja.iter_rows(values_only=True)

        try:
            encabezado_original = next(filas_iterador)
        except StopIteration as error:
            raise ValueError("El archivo Excel está vacío.") from error

        aliases = (
            self.ENCABEZADOS_COLABORADORES
            if tipo == self.TIPO_COLABORADORES
            else self.ENCABEZADOS_EXPERIENCIAS
        )
        requeridos = (
            self.REQUERIDOS_COLABORADORES
            if tipo == self.TIPO_COLABORADORES
            else self.REQUERIDOS_EXPERIENCIAS
        )

        mapa_encabezados = self._mapear_encabezados(
            encabezado_original,
            aliases,
        )

        faltantes = sorted(requeridos - set(mapa_encabezados))
        if faltantes:
            raise ValueError(
                "Faltan columnas obligatorias: " + ", ".join(faltantes)
            )

        filas = []

        for numero_fila, valores in enumerate(filas_iterador, start=2):
            if all(self._texto(valor) == "" for valor in valores):
                continue

            datos = {}
            for campo, indice in mapa_encabezados.items():
                datos[campo] = valores[indice] if indice < len(valores) else None

            filas.append(
                {
                    "numero_fila": numero_fila,
                    "datos_originales": datos,
                }
            )

        libro.close()

        if not filas:
            raise ValueError("El archivo no contiene filas de información.")

        return filas

    def _mapear_encabezados(self, encabezado_original, aliases):
        mapa_alias = {}
        for campo, nombres in aliases.items():
            mapa_alias[self._normalizar_encabezado(campo)] = campo
            for nombre in nombres:
                mapa_alias[self._normalizar_encabezado(nombre)] = campo

        resultado = {}
        for indice, valor in enumerate(encabezado_original):
            normalizado = self._normalizar_encabezado(valor)
            campo = mapa_alias.get(normalizado)
            if campo and campo not in resultado:
                resultado[campo] = indice

        return resultado

    # =====================================================
    # ANÁLISIS DE COLABORADORES
    # =====================================================

    def _analizar_colaboradores(self, filas):
        conexion = self.bd.conectar()
        try:
            existentes = {
                fila[1]: fila
                for fila in conexion.execute(
                    """
                    SELECT
                        idColaborador,
                        dni,
                        nombres,
                        apellidoPaterno,
                        apellidoMaterno,
                        fechaNacimiento,
                        correo,
                        telefono,
                        fechaIngresoMainin,
                        estado
                    FROM Colaborador
                    """
                ).fetchall()
            }
            correos_existentes = {
                str(fila[6]).strip().lower(): fila[1]
                for fila in existentes.values()
                if fila[6]
            }
        finally:
            conexion.close()

        dnis_archivo = set()
        correos_archivo = set()
        resultados = []

        for fila in filas:
            numero = fila["numero_fila"]
            original = fila["datos_originales"]
            errores = []

            dni = self._texto(original.get("dni"))
            nombres = self._texto(original.get("nombres"))
            apellido_paterno = self._texto(original.get("apellido_paterno"))
            apellido_materno = self._texto(original.get("apellido_materno"))
            correo = self._texto(original.get("correo")).lower() or None
            telefono = self._texto(original.get("telefono")) or None
            existente = existentes.get(dni)
            estado_ingresado = self._texto(original.get("estado")).upper()
            estado = (
                estado_ingresado
                or (existente[9] if existente else "ACTIVO")
            )

            if len(dni) != 8 or not dni.isdigit():
                errores.append("El DNI debe contener exactamente 8 dígitos.")

            if not nombres:
                errores.append("Los nombres son obligatorios.")
            if not apellido_paterno:
                errores.append("El apellido paterno es obligatorio.")
            if not apellido_materno:
                errores.append("El apellido materno es obligatorio.")

            if dni and dni in dnis_archivo:
                errores.append("DNI duplicado dentro del archivo.")
            dnis_archivo.add(dni)

            if correo:
                if not self._correo_valido(correo):
                    errores.append("El correo no tiene un formato válido.")
                if correo in correos_archivo:
                    errores.append("Correo duplicado dentro del archivo.")
                correos_archivo.add(correo)

            if estado not in self.ESTADOS_VALIDOS:
                errores.append("El estado debe ser ACTIVO o INACTIVO.")

            fecha_nacimiento = self._fecha_opcional(
                original.get("fecha_nacimiento"),
                "La fecha de nacimiento",
                errores,
            )
            fecha_ingreso = self._fecha_opcional(
                original.get("fecha_ingreso_mainin"),
                "La fecha de ingreso a MAININ",
                errores,
            )

            if correo:
                dni_correo = correos_existentes.get(correo)
                if dni_correo and dni_correo != dni:
                    errores.append(
                        "El correo ya está registrado para otro colaborador."
                    )

            datos = {
                "dni": dni,
                "nombres": nombres,
                "apellido_paterno": apellido_paterno,
                "apellido_materno": apellido_materno,
                "fecha_nacimiento": fecha_nacimiento,
                "correo": correo,
                "telefono": telefono,
                "fecha_ingreso_mainin": fecha_ingreso,
                "estado": estado,
            }

            accion = self.ACCION_NUEVO

            if existente:
                datos = self._preservar_opcionales_colaborador(
                    datos,
                    existente,
                )
                if self._colaborador_tiene_cambios(datos, existente):
                    accion = self.ACCION_ACTUALIZAR
                else:
                    accion = self.ACCION_SIN_CAMBIOS

            valido = not errores
            if not valido:
                accion = self.ACCION_RECHAZAR

            resultados.append(
                self._resultado_fila(
                    numero,
                    dni or "Sin DNI",
                    accion,
                    valido,
                    datos,
                    errores,
                )
            )

        return resultados

    def _preservar_opcionales_colaborador(self, datos, existente):
        # Posiciones de la consulta de análisis de colaboradores.
        resultado = dict(datos)
        if not resultado["fecha_nacimiento"]:
            resultado["fecha_nacimiento"] = existente[5]
        if not resultado["correo"]:
            resultado["correo"] = existente[6]
        if not resultado["telefono"]:
            resultado["telefono"] = existente[7]
        if not resultado["fecha_ingreso_mainin"]:
            resultado["fecha_ingreso_mainin"] = existente[8]
        return resultado

    @staticmethod
    def _colaborador_tiene_cambios(datos, existente):
        actual = (
            existente[1],
            existente[2],
            existente[3],
            existente[4] or "",
            existente[5] or None,
            (existente[6] or None),
            existente[7] or None,
            existente[8] or None,
            existente[9] or "ACTIVO",
        )
        nuevo = (
            datos["dni"],
            datos["nombres"],
            datos["apellido_paterno"],
            datos["apellido_materno"],
            datos["fecha_nacimiento"],
            datos["correo"],
            datos["telefono"],
            datos["fecha_ingreso_mainin"],
            datos["estado"],
        )
        return actual != nuevo

    # =====================================================
    # ANÁLISIS DE EXPERIENCIAS
    # =====================================================

    def _analizar_experiencias(self, filas):
        conexion = self.bd.conectar()
        try:
            colaboradores = {
                fila[0]: (fila[1], fila[2])
                for fila in conexion.execute(
                    "SELECT dni, idColaborador, estado FROM Colaborador"
                ).fetchall()
            }
            proyectos = {
                str(fila[0]).strip().upper(): (fila[1], fila[2])
                for fila in conexion.execute(
                    "SELECT codigoProyecto, idProyecto, estado FROM Proyecto"
                ).fetchall()
                if fila[0]
            }
            cargos = {
                str(fila[0]).strip().upper(): (fila[1], fila[2])
                for fila in conexion.execute(
                    "SELECT codigo, idCargo, estado FROM Cargo"
                ).fetchall()
                if fila[0]
            }

            periodos_existentes = defaultdict(list)
            for fila in conexion.execute(
                """
                SELECT idColaborador, fechaInicio, fechaFin
                FROM ParticipacionProyecto
                """
            ).fetchall():
                periodos_existentes[fila[0]].append((fila[1], fila[2] or fila[1]))
        finally:
            conexion.close()

        claves_archivo = set()
        periodos_archivo = defaultdict(list)
        resultados = []

        for fila in filas:
            numero = fila["numero_fila"]
            original = fila["datos_originales"]
            errores = []

            dni = self._texto(original.get("dni"))
            codigo_proyecto = self._texto(
                original.get("codigo_proyecto")
            ).upper()
            codigo_cargo = self._texto(original.get("codigo_cargo")).upper()

            if len(dni) != 8 or not dni.isdigit():
                errores.append("El DNI debe contener exactamente 8 dígitos.")

            colaborador = colaboradores.get(dni)
            proyecto = proyectos.get(codigo_proyecto)
            cargo = cargos.get(codigo_cargo)

            if colaborador is None:
                errores.append("El DNI no está registrado como colaborador.")
            if proyecto is None:
                errores.append("El código de proyecto no existe.")
            if cargo is None:
                errores.append("El código de cargo no existe.")

            fecha_inicio = self._fecha_obligatoria(
                original.get("fecha_inicio"),
                "La fecha de inicio",
                errores,
            )
            fecha_fin = self._fecha_obligatoria(
                original.get("fecha_fin"),
                "La fecha fin",
                errores,
            )

            if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
                errores.append(
                    "La fecha de inicio no puede ser posterior a la fecha fin."
                )

            dias = self._entero_rango(
                original.get("dias_trabajados"),
                "Los días trabajados",
                errores,
                minimo=1,
            )
            desempeno = self._decimal_rango(
                original.get("desempeno"),
                "El desempeño",
                errores,
                minimo=0,
                maximo=20,
            )

            turno = self._texto(original.get("turno"))
            supervisor = self._texto(original.get("supervisor"))
            observaciones = self._texto(original.get("observaciones"))

            if not turno:
                errores.append("El turno es obligatorio.")
            if not supervisor:
                errores.append("El supervisor es obligatorio.")

            calificacion_tecnica = self._entero_opcional_rango(
                original.get("calificacion_tecnica"),
                "La calificación técnica",
                errores,
                0,
                20,
            )
            calificacion_seguridad = self._entero_opcional_rango(
                original.get("calificacion_seguridad"),
                "La calificación de seguridad",
                errores,
                0,
                20,
            )
            calificacion_disciplina = self._entero_opcional_rango(
                original.get("calificacion_disciplina"),
                "La calificación de disciplina",
                errores,
                0,
                20,
            )
            recomendado = self._texto(original.get("recomendado")).upper()
            if recomendado not in self.RECOMENDADO_VALIDO:
                errores.append("Recomendado debe ser SI, NO o quedar vacío.")

            id_colaborador = colaborador[0] if colaborador else None
            id_proyecto = proyecto[0] if proyecto else None
            id_cargo = cargo[0] if cargo else None

            clave_tupla = (
                dni,
                codigo_proyecto,
                codigo_cargo,
                fecha_inicio,
                fecha_fin,
            )
            if clave_tupla in claves_archivo:
                errores.append("Experiencia duplicada dentro del archivo.")
            claves_archivo.add(clave_tupla)

            if id_colaborador and fecha_inicio and fecha_fin:
                periodos = (
                    periodos_existentes[id_colaborador]
                    + periodos_archivo[id_colaborador]
                )
                if any(
                    fecha_inicio <= fin and fecha_fin >= inicio
                    for inicio, fin in periodos
                ):
                    errores.append(
                        "El colaborador ya tiene una experiencia superpuesta "
                        "en ese período."
                    )

            datos = {
                "id_colaborador": id_colaborador,
                "id_proyecto": id_proyecto,
                "id_cargo": id_cargo,
                "dni": dni,
                "codigo_proyecto": codigo_proyecto,
                "codigo_cargo": codigo_cargo,
                "fecha_inicio": fecha_inicio,
                "fecha_fin": fecha_fin,
                "dias_trabajados": dias,
                "turno": turno,
                "supervisor": supervisor,
                "observaciones": observaciones,
                "desempeno": desempeno,
                "planificador": self._texto(original.get("planificador")),
                "residente": self._texto(original.get("residente")),
                "motivo_salida": self._texto(original.get("motivo_salida")),
                "calificacion_tecnica": calificacion_tecnica,
                "calificacion_seguridad": calificacion_seguridad,
                "calificacion_disciplina": calificacion_disciplina,
                "recomendado": recomendado or None,
            }

            valido = not errores
            accion = self.ACCION_IMPORTAR if valido else self.ACCION_RECHAZAR

            if valido and id_colaborador:
                periodos_archivo[id_colaborador].append(
                    (fecha_inicio, fecha_fin)
                )

            clave = f"{dni} | {codigo_proyecto}"
            resultados.append(
                self._resultado_fila(
                    numero,
                    clave,
                    accion,
                    valido,
                    datos,
                    errores,
                )
            )

        return resultados

    # =====================================================
    # IMPORTACIÓN TRANSACCIONAL
    # =====================================================

    def _importar_colaboradores(self, analisis, actualizar_existentes):
        candidatos = [
            fila
            for fila in analisis["filas"]
            if fila["valido"]
            and fila["accion"]
            in {self.ACCION_NUEVO, self.ACCION_ACTUALIZAR}
        ]

        nuevos = [f for f in candidatos if f["accion"] == self.ACCION_NUEVO]
        actualizaciones = [
            f for f in candidatos if f["accion"] == self.ACCION_ACTUALIZAR
        ]

        if not actualizar_existentes:
            actualizaciones = []

        if not nuevos and not actualizaciones:
            raise ValueError("No hay colaboradores válidos pendientes de importar.")

        conexion = self.bd.conectar()
        try:
            conexion.execute("BEGIN")
            cursor = conexion.cursor()
            fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            for fila in nuevos:
                d = fila["datos"]
                cursor.execute(
                    """
                    INSERT INTO Colaborador
                    (
                        dni, nombres, apellidoPaterno, apellidoMaterno,
                        fechaNacimiento, correo, telefono,
                        fechaIngresoMainin, estado, fechaCreacion
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        d["dni"],
                        d["nombres"],
                        d["apellido_paterno"],
                        d["apellido_materno"],
                        d["fecha_nacimiento"],
                        d["correo"],
                        d["telefono"],
                        d["fecha_ingreso_mainin"],
                        d["estado"],
                        fecha_actual,
                    ),
                )

            for fila in actualizaciones:
                d = fila["datos"]
                cursor.execute(
                    """
                    UPDATE Colaborador
                    SET nombres = ?,
                        apellidoPaterno = ?,
                        apellidoMaterno = ?,
                        fechaNacimiento = ?,
                        correo = ?,
                        telefono = ?,
                        fechaIngresoMainin = ?,
                        estado = ?,
                        fechaActualizacion = ?
                    WHERE dni = ?
                    """,
                    (
                        d["nombres"],
                        d["apellido_paterno"],
                        d["apellido_materno"],
                        d["fecha_nacimiento"],
                        d["correo"],
                        d["telefono"],
                        d["fecha_ingreso_mainin"],
                        d["estado"],
                        fecha_actual,
                        d["dni"],
                    ),
                )

            conexion.commit()
        except sqlite3.IntegrityError as error:
            conexion.rollback()
            raise ValueError(
                "La importación fue cancelada por un DNI o correo duplicado."
            ) from error
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

        return {
            "insertados": len(nuevos),
            "actualizados": len(actualizaciones),
            "omitidos": (
                analisis.get("total", 0)
                - len(nuevos)
                - len(actualizaciones)
            ),
        }

    def _importar_experiencias(self, analisis):
        candidatos = [
            fila
            for fila in analisis["filas"]
            if fila["valido"] and fila["accion"] == self.ACCION_IMPORTAR
        ]

        if not candidatos:
            raise ValueError("No hay experiencias válidas pendientes de importar.")

        conexion = self.bd.conectar()
        try:
            conexion.execute("BEGIN")
            cursor = conexion.cursor()

            for fila in candidatos:
                d = fila["datos"]
                cursor.execute(
                    """
                    INSERT INTO ParticipacionProyecto
                    (
                        idColaborador,
                        idProyecto,
                        idCargo,
                        fechaInicio,
                        fechaFin,
                        diasTrabajados,
                        turno,
                        supervisor,
                        observaciones,
                        desempeno,
                        estado,
                        planificador,
                        residente,
                        motivoSalida,
                        calificacionTecnica,
                        calificacionSeguridad,
                        calificacionDisciplina,
                        recomendado
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVO', ?, ?, ?, ?, ?, ?, ?)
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
                        d["recomendado"],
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
            "actualizados": 0,
            "omitidos": analisis.get("total", 0) - len(candidatos),
        }

    # =====================================================
    # RESÚMENES Y VALIDADORES
    # =====================================================

    def _construir_resumen(self, archivo, tipo, resultados):
        return {
            "archivo": str(archivo),
            "tipo": tipo,
            "filas": resultados,
            "total": len(resultados),
            "validos": sum(1 for fila in resultados if fila["valido"]),
            "errores": sum(1 for fila in resultados if not fila["valido"]),
            "nuevos": sum(
                1 for fila in resultados if fila["accion"] == self.ACCION_NUEVO
            ),
            "actualizaciones": sum(
                1
                for fila in resultados
                if fila["accion"] == self.ACCION_ACTUALIZAR
            ),
            "sin_cambios": sum(
                1
                for fila in resultados
                if fila["accion"] == self.ACCION_SIN_CAMBIOS
            ),
        }

    @staticmethod
    def _resultado_fila(numero, clave, accion, valido, datos, errores):
        return {
            "numero_fila": numero,
            "clave": clave,
            "accion": accion,
            "valido": valido,
            "datos": datos,
            "observacion": " | ".join(errores) if errores else "Sin observaciones",
        }

    def _validar_tipo(self, tipo):
        tipo = self._texto(tipo).upper()
        permitidos = {self.TIPO_COLABORADORES, self.TIPO_EXPERIENCIAS}
        if tipo not in permitidos:
            raise ValueError("Tipo de importación no permitido.")
        return tipo

    @staticmethod
    def _texto(valor):
        if valor is None:
            return ""
        if isinstance(valor, float) and valor.is_integer():
            return str(int(valor)).strip()
        return str(valor).strip()

    @staticmethod
    def _normalizar_encabezado(valor):
        texto = "" if valor is None else str(valor).strip().lower()
        texto = "".join(
            caracter
            for caracter in unicodedata.normalize("NFD", texto)
            if unicodedata.category(caracter) != "Mn"
        )
        texto = re.sub(r"[^a-z0-9]+", "_", texto).strip("_")
        return texto

    @staticmethod
    def _correo_valido(correo):
        return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo) is not None

    def _fecha_opcional(self, valor, nombre, errores):
        if valor is None or self._texto(valor) == "":
            return None
        return self._fecha_obligatoria(valor, nombre, errores)

    def _fecha_obligatoria(self, valor, nombre, errores):
        if isinstance(valor, datetime):
            return valor.strftime(self.FORMATO_FECHA)
        if isinstance(valor, date):
            return valor.strftime(self.FORMATO_FECHA)

        texto = self._texto(valor)
        if not texto:
            errores.append(f"{nombre} es obligatoria.")
            return None

        for formato in self.FORMATOS_FECHA_ACEPTADOS:
            try:
                return datetime.strptime(texto, formato).strftime(
                    self.FORMATO_FECHA
                )
            except ValueError:
                continue

        errores.append(
            f"{nombre} debe tener el formato AAAA-MM-DD o DD-MM-AAAA."
        )
        return None

    def _entero_rango(self, valor, nombre, errores, minimo=None, maximo=None):
        try:
            numero_decimal = float(valor)
        except (TypeError, ValueError):
            errores.append(f"{nombre} debe ser un número entero.")
            return None

        if not numero_decimal.is_integer():
            errores.append(f"{nombre} debe ser un número entero.")
            return None

        numero = int(numero_decimal)

        if minimo is not None and numero < minimo:
            errores.append(f"{nombre} debe ser mayor o igual que {minimo}.")
        if maximo is not None and numero > maximo:
            errores.append(f"{nombre} debe ser menor o igual que {maximo}.")
        return numero

    def _entero_opcional_rango(
        self,
        valor,
        nombre,
        errores,
        minimo=None,
        maximo=None,
    ):
        if valor is None or self._texto(valor) == "":
            return None
        return self._entero_rango(valor, nombre, errores, minimo, maximo)

    @staticmethod
    def _decimal_rango(valor, nombre, errores, minimo=None, maximo=None):
        try:
            numero = float(valor)
        except (TypeError, ValueError):
            errores.append(f"{nombre} debe ser un número.")
            return None

        if minimo is not None and numero < minimo:
            errores.append(f"{nombre} debe ser mayor o igual que {minimo}.")
        if maximo is not None and numero > maximo:
            errores.append(f"{nombre} debe ser menor o igual que {maximo}.")
        return numero
