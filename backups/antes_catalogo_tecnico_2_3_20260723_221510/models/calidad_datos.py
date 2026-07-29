import re
import sqlite3
from collections import defaultdict
from datetime import date, datetime

from models.conexion import Conexion


class CalidadDatos:
    """Analiza la consistencia de la base sin modificar ningún registro."""

    SEVERIDADES = ("CRÍTICO", "ADVERTENCIA", "INFORMATIVO")
    ESTADOS_VALIDOS = {
        "Colaborador": {"ACTIVO", "INACTIVO"},
        "Cliente": {"ACTIVO", "INACTIVO"},
        "UnidadMinera": {"ACTIVO", "INACTIVO"},
        "Contrato": {"ACTIVO", "INACTIVO", "FINALIZADO", "VENCIDO"},
        "Especialidad": {"ACTIVO", "INACTIVO"},
        "Cargo": {"ACTIVO", "INACTIVO"},
        "Proyecto": {"PLANIFICADO", "ACTIVO", "FINALIZADO", "CANCELADO", "INACTIVO"},
        "ParticipacionProyecto": {"ACTIVO", "INACTIVO"},
        "Equipo": {"ACTIVO", "INACTIVO"},
        "Actividad": {"ACTIVO", "INACTIVO"},
    }

    def __init__(self):
        self.bd = Conexion()
        self._observaciones = []
        self._contador = 0
        self._tablas = set()
        self._columnas = {}
        self._conteos = {}

    # =====================================================
    # API PÚBLICA
    # =====================================================

    def analizar(self):
        self._observaciones = []
        self._contador = 0

        conexion = self.bd.conectar()
        conexion.row_factory = sqlite3.Row

        try:
            self._cargar_metadatos(conexion)
            self._conteos = self._contar_registros(conexion)

            self._analizar_colaboradores(conexion)
            self._analizar_clientes(conexion)
            self._analizar_unidades(conexion)
            self._analizar_contratos(conexion)
            self._analizar_especialidades(conexion)
            self._analizar_cargos(conexion)
            self._analizar_proyectos(conexion)
            self._analizar_participaciones(conexion)
            self._analizar_catalogos_tecnicos(conexion)

            resumen = self._construir_resumen()

            return {
                "fecha_analisis": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
                "resumen": resumen,
                "observaciones": list(self._observaciones),
                "conteos": dict(self._conteos),
            }
        finally:
            conexion.close()

    # =====================================================
    # METADATOS
    # =====================================================

    def _cargar_metadatos(self, conexion):
        filas = conexion.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        self._tablas = {fila[0] for fila in filas}
        self._columnas = {}
        for tabla in self._tablas:
            if tabla.startswith("sqlite_"):
                continue
            columnas = conexion.execute(f'PRAGMA table_info("{tabla}")').fetchall()
            self._columnas[tabla] = {fila[1] for fila in columnas}

    def _contar_registros(self, conexion):
        conteos = {}
        for tabla in sorted(self._tablas):
            if tabla.startswith("sqlite_"):
                continue
            try:
                conteos[tabla] = conexion.execute(
                    f'SELECT COUNT(*) FROM "{tabla}"'
                ).fetchone()[0]
            except sqlite3.Error:
                conteos[tabla] = 0
        return conteos

    def _existe_tabla(self, tabla):
        return tabla in self._tablas

    def _tiene_columnas(self, tabla, *columnas):
        existentes = self._columnas.get(tabla, set())
        return all(columna in existentes for columna in columnas)

    # =====================================================
    # UTILIDADES
    # =====================================================

    @staticmethod
    def _texto(valor):
        return "" if valor is None else str(valor).strip()

    @staticmethod
    def _normalizar(valor):
        texto = "" if valor is None else str(valor).strip().upper()
        return " ".join(texto.split())

    @staticmethod
    def _solo_digitos(valor):
        return re.sub(r"\D", "", "" if valor is None else str(valor))

    @staticmethod
    def _parse_fecha(valor):
        texto = CalidadDatos._texto(valor)
        if not texto:
            return None
        formatos = (
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%d/%m/%Y",
            "%Y/%m/%d",
        )
        for formato in formatos:
            try:
                return datetime.strptime(texto[:10], formato).date()
            except ValueError:
                continue
        return None

    @staticmethod
    def _numero(valor):
        if valor is None or str(valor).strip() == "":
            return None
        try:
            return float(str(valor).replace(",", "."))
        except (TypeError, ValueError):
            return None

    def _separar_identificador(self, registro_id, identificador):
        """
        Separa el identificador visible en dos campos: código/DNI y nombre.

        Mantiene también el identificador original para conservar compatibilidad
        con reportes o módulos instalados anteriormente.
        """
        texto = self._texto(identificador)
        codigo = ""
        nombre = ""

        if " - " in texto:
            izquierda, derecha = texto.split(" - ", 1)
            codigo = self._texto(izquierda)
            nombre = self._texto(derecha)
        elif texto.upper().startswith("EXPERIENCIA "):
            codigo = self._texto(registro_id)
            nombre = texto
        elif texto.upper().startswith("DETALLE TÉCNICO "):
            codigo = self._texto(registro_id)
            nombre = texto
        else:
            codigo = self._texto(registro_id)
            nombre = texto

        if codigo in {"", "-", "NONE"}:
            codigo = "—"
        if not nombre or nombre in {"-", "—"}:
            nombre = "Registro sin nombre"

        return codigo, nombre

    def _agregar(
        self,
        modulo,
        registro_id,
        identificador,
        severidad,
        regla,
        problema,
        recomendacion,
    ):
        self._contador += 1
        identificador_visible = self._texto(identificador) or f"ID {registro_id}"
        codigo, nombre_registro = self._separar_identificador(
            registro_id, identificador_visible
        )
        self._observaciones.append(
            {
                "id": self._contador,
                "modulo": modulo,
                "registro_id": registro_id,
                "codigo": codigo,
                "nombre_registro": nombre_registro,
                "identificador": identificador_visible,
                "severidad": severidad,
                "regla": regla,
                "problema": problema,
                "recomendacion": recomendacion,
            }
        )

    def _validar_estado(self, tabla, fila, id_columna, identificador):
        if not self._tiene_columnas(tabla, "estado", id_columna):
            return
        estado = self._normalizar(fila["estado"])
        permitidos = self.ESTADOS_VALIDOS.get(tabla)
        if permitidos and estado not in permitidos:
            self._agregar(
                self._modulo_tabla(tabla),
                fila[id_columna],
                identificador,
                "ADVERTENCIA",
                "ESTADO_NO_ESTANDAR",
                f"El estado '{self._texto(fila['estado'])}' no corresponde al catálogo esperado.",
                f"Utilizar uno de estos estados: {', '.join(sorted(permitidos))}.",
            )

    @staticmethod
    def _modulo_tabla(tabla):
        mapa = {
            "Colaborador": "Colaboradores",
            "Cliente": "Clientes",
            "UnidadMinera": "Unidades mineras",
            "Contrato": "Contratos",
            "Especialidad": "Especialidades",
            "Cargo": "Cargos",
            "Proyecto": "Proyectos",
            "ParticipacionProyecto": "Experiencias",
            "Equipo": "Catálogo técnico",
            "Actividad": "Catálogo técnico",
            "HistorialActividad": "Catálogo técnico",
        }
        return mapa.get(tabla, tabla)

    # =====================================================
    # COLABORADORES
    # =====================================================

    def _analizar_colaboradores(self, conexion):
        tabla = "Colaborador"
        if not self._existe_tabla(tabla):
            self._agregar("Sistema", "-", tabla, "CRÍTICO", "TABLA_AUSENTE", "No existe la tabla Colaborador.", "Restaurar o migrar la base de datos.")
            return

        filas = conexion.execute('SELECT * FROM "Colaborador"').fetchall()
        nombres_normalizados = defaultdict(list)
        correos = defaultdict(list)

        for fila in filas:
            registro_id = fila["idColaborador"]
            dni = self._solo_digitos(fila["dni"])
            nombre = " ".join(
                parte for parte in (
                    self._texto(fila["apellidoPaterno"]),
                    self._texto(fila["apellidoMaterno"]),
                    self._texto(fila["nombres"]),
                ) if parte
            )
            identificador = f"{dni or 'SIN DNI'} - {nombre or 'SIN NOMBRE'}"

            if len(dni) != 8:
                self._agregar("Colaboradores", registro_id, identificador, "CRÍTICO", "DNI_INVALIDO", "El DNI debe contener exactamente 8 dígitos.", "Corregir el DNI en el módulo Colaboradores.")

            if not self._texto(fila["nombres"]):
                self._agregar("Colaboradores", registro_id, identificador, "CRÍTICO", "NOMBRES_VACIOS", "El colaborador no tiene nombres registrados.", "Completar los nombres.")
            if not self._texto(fila["apellidoPaterno"]):
                self._agregar("Colaboradores", registro_id, identificador, "CRÍTICO", "APELLIDO_PATERNO_VACIO", "El colaborador no tiene apellido paterno.", "Completar el apellido paterno.")

            correo = self._texto(fila["correo"]) if "correo" in fila.keys() else ""
            if correo and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", correo):
                self._agregar("Colaboradores", registro_id, identificador, "ADVERTENCIA", "CORREO_INVALIDO", f"El correo '{correo}' no tiene un formato válido.", "Corregir o retirar el correo.")
            if correo:
                correos[self._normalizar(correo)].append((registro_id, identificador))

            telefono = self._solo_digitos(fila["telefono"]) if "telefono" in fila.keys() else ""
            if not telefono:
                self._agregar("Colaboradores", registro_id, identificador, "INFORMATIVO", "TELEFONO_PENDIENTE", "No se registró teléfono.", "Completar el teléfono cuando esté disponible.")

            clave_nombre = self._normalizar(nombre)
            if clave_nombre:
                nombres_normalizados[clave_nombre].append((registro_id, identificador))

            if self._existe_tabla("ParticipacionProyecto"):
                total = conexion.execute(
                    "SELECT COUNT(*) FROM ParticipacionProyecto WHERE idColaborador = ?",
                    (registro_id,),
                ).fetchone()[0]
                if total == 0 and self._normalizar(fila["estado"]) == "ACTIVO":
                    self._agregar("Colaboradores", registro_id, identificador, "INFORMATIVO", "SIN_EXPERIENCIAS", "El colaborador activo todavía no tiene experiencias registradas.", "Registrar su historial cuando se encuentre disponible.")

            self._validar_estado(tabla, fila, "idColaborador", identificador)

        for clave, registros in nombres_normalizados.items():
            if len(registros) > 1:
                for registro_id, identificador in registros:
                    self._agregar("Colaboradores", registro_id, identificador, "ADVERTENCIA", "POSIBLE_DUPLICADO_NOMBRE", f"Existen {len(registros)} colaboradores con el mismo nombre normalizado.", "Verificar DNI y confirmar que no sean registros duplicados.")

        for clave, registros in correos.items():
            if len(registros) > 1:
                for registro_id, identificador in registros:
                    self._agregar("Colaboradores", registro_id, identificador, "CRÍTICO", "CORREO_DUPLICADO", "El correo se repite en más de un colaborador.", "Asignar un correo único o dejarlo vacío si no corresponde.")

    # =====================================================
    # MAESTROS
    # =====================================================

    def _analizar_clientes(self, conexion):
        if not self._existe_tabla("Cliente"):
            return
        filas = conexion.execute('SELECT * FROM "Cliente"').fetchall()
        nombres = defaultdict(list)
        for fila in filas:
            rid = fila["idCliente"]
            ident = f"{self._texto(fila['codigo'])} - {self._texto(fila['nombre'])}"
            if not self._texto(fila["codigo"]):
                self._agregar("Clientes", rid, ident, "CRÍTICO", "CODIGO_VACIO", "El cliente no tiene código.", "Asignar un código corporativo único.")
            if not self._texto(fila["nombre"]):
                self._agregar("Clientes", rid, ident, "CRÍTICO", "NOMBRE_VACIO", "El cliente no tiene nombre corto.", "Completar el nombre.")
            ruc = self._solo_digitos(fila["ruc"]) if "ruc" in fila.keys() else ""
            if ruc and len(ruc) != 11:
                self._agregar("Clientes", rid, ident, "ADVERTENCIA", "RUC_INVALIDO", "El RUC debe contener 11 dígitos.", "Verificar el RUC con la documentación corporativa.")
            nombres[self._normalizar(fila["nombre"])].append((rid, ident))
            self._validar_estado("Cliente", fila, "idCliente", ident)
        self._marcar_duplicados(nombres, "Clientes", "CLIENTE_DUPLICADO", "nombre normalizado")

    def _analizar_unidades(self, conexion):
        if not self._existe_tabla("UnidadMinera"):
            return
        filas = conexion.execute('SELECT * FROM "UnidadMinera"').fetchall()
        claves = defaultdict(list)
        clientes = self._ids(conexion, "Cliente", "idCliente")
        for fila in filas:
            rid = fila["idUnidad"]
            ident = f"{self._texto(fila['codigo'])} - {self._texto(fila['nombre'])}"
            if fila["idCliente"] not in clientes:
                self._agregar("Unidades mineras", rid, ident, "CRÍTICO", "CLIENTE_INEXISTENTE", "La unidad minera referencia un cliente inexistente.", "Corregir la relación con el cliente.")
            if not self._texto(fila["codigo"]):
                self._agregar("Unidades mineras", rid, ident, "CRÍTICO", "CODIGO_VACIO", "La unidad no tiene código.", "Asignar un código único.")
            if not self._texto(fila["nombre"]):
                self._agregar("Unidades mineras", rid, ident, "CRÍTICO", "NOMBRE_VACIO", "La unidad no tiene nombre.", "Completar el nombre.")
            claves[(fila["idCliente"], self._normalizar(fila["nombre"]))].append((rid, ident))
            self._validar_estado("UnidadMinera", fila, "idUnidad", ident)
        self._marcar_duplicados(claves, "Unidades mineras", "UNIDAD_DUPLICADA", "cliente y nombre")

    def _analizar_contratos(self, conexion):
        if not self._existe_tabla("Contrato"):
            return
        filas = conexion.execute('SELECT * FROM "Contrato"').fetchall()
        clientes = self._ids(conexion, "Cliente", "idCliente")
        for fila in filas:
            rid = fila["idContrato"]
            ident = f"{self._texto(fila['codigo'])} - {self._texto(fila['nombre'])}"
            if fila["idCliente"] not in clientes:
                self._agregar("Contratos", rid, ident, "CRÍTICO", "CLIENTE_INEXISTENTE", "El contrato referencia un cliente inexistente.", "Corregir la relación con el cliente.")
            for campo, etiqueta in (("codigo", "código"), ("nombre", "nombre"), ("tipoContrato", "tipo de contrato")):
                if not self._texto(fila[campo]):
                    self._agregar("Contratos", rid, ident, "CRÍTICO", f"{campo.upper()}_VACIO", f"El {etiqueta} está vacío.", f"Completar el {etiqueta}.")
            self._validar_rango_fechas("Contratos", rid, ident, fila["fechaInicio"], fila["fechaFin"])
            fin = self._parse_fecha(fila["fechaFin"])
            if fin and fin < date.today() and self._normalizar(fila["estado"]) == "ACTIVO":
                self._agregar("Contratos", rid, ident, "ADVERTENCIA", "CONTRATO_VENCIDO_ACTIVO", "La fecha fin ya venció, pero el contrato continúa ACTIVO.", "Actualizar el estado o la fecha de vigencia.")
            self._validar_estado("Contrato", fila, "idContrato", ident)

    def _analizar_especialidades(self, conexion):
        if not self._existe_tabla("Especialidad"):
            return
        filas = conexion.execute('SELECT * FROM "Especialidad"').fetchall()
        for fila in filas:
            rid = fila["idEspecialidad"]
            ident = f"{self._texto(fila['codigo'])} - {self._texto(fila['nombre'])}"
            if not self._texto(fila["codigo"]) or not self._texto(fila["nombre"]):
                self._agregar("Especialidades", rid, ident, "CRÍTICO", "DATOS_OBLIGATORIOS", "La especialidad no tiene código o nombre completo.", "Completar los campos obligatorios.")
            if self._existe_tabla("Cargo"):
                total = conexion.execute("SELECT COUNT(*) FROM Cargo WHERE idEspecialidad = ?", (rid,)).fetchone()[0]
                if total == 0 and self._normalizar(fila["estado"]) == "ACTIVO":
                    self._agregar("Especialidades", rid, ident, "INFORMATIVO", "SIN_CARGOS", "La especialidad activa no tiene cargos asociados.", "Registrar cargos cuando corresponda.")
            self._validar_estado("Especialidad", fila, "idEspecialidad", ident)

    def _analizar_cargos(self, conexion):
        if not self._existe_tabla("Cargo"):
            return
        filas = conexion.execute('SELECT * FROM "Cargo"').fetchall()
        especialidades = self._ids(conexion, "Especialidad", "idEspecialidad")
        claves = defaultdict(list)
        for fila in filas:
            rid = fila["idCargo"]
            ident = f"{self._texto(fila['codigo'])} - {self._texto(fila['nombre'])}"
            if fila["idEspecialidad"] not in especialidades:
                self._agregar("Cargos", rid, ident, "CRÍTICO", "ESPECIALIDAD_INEXISTENTE", "El cargo referencia una especialidad inexistente.", "Corregir la especialidad asociada.")
            if not self._texto(fila["codigo"]) or not self._texto(fila["nombre"]):
                self._agregar("Cargos", rid, ident, "CRÍTICO", "DATOS_OBLIGATORIOS", "El cargo no tiene código o nombre completo.", "Completar los campos obligatorios.")
            if "categoria" in fila.keys() and not self._texto(fila["categoria"]):
                self._agregar("Cargos", rid, ident, "ADVERTENCIA", "CATEGORIA_PENDIENTE", "El cargo no tiene categoría registrada.", "Definir la categoría corporativa del cargo.")
            claves[(fila["idEspecialidad"], self._normalizar(fila["nombre"]))].append((rid, ident))
            if self._normalizar(fila["estado"]) == "INACTIVO" and self._existe_tabla("ParticipacionProyecto"):
                total = conexion.execute("SELECT COUNT(*) FROM ParticipacionProyecto WHERE idCargo = ?", (rid,)).fetchone()[0]
                if total:
                    self._agregar("Cargos", rid, ident, "ADVERTENCIA", "CARGO_INACTIVO_EN_USO", f"El cargo inactivo aparece en {total} experiencias.", "Mantenerlo por trazabilidad o revisar su estado.")
            self._validar_estado("Cargo", fila, "idCargo", ident)
        self._marcar_duplicados(claves, "Cargos", "CARGO_DUPLICADO", "especialidad y nombre")

    # =====================================================
    # PROYECTOS Y EXPERIENCIAS
    # =====================================================

    def _analizar_proyectos(self, conexion):
        if not self._existe_tabla("Proyecto"):
            return
        filas = conexion.execute('SELECT * FROM "Proyecto"').fetchall()
        contratos = self._mapa(conexion, "Contrato", "idContrato", "idCliente")
        unidades = self._mapa(conexion, "UnidadMinera", "idUnidad", "idCliente")
        for fila in filas:
            rid = fila["idProyecto"]
            ident = f"{self._texto(fila['codigoProyecto'])} - {self._texto(fila['nombre'])}"
            if fila["idContrato"] not in contratos:
                self._agregar("Proyectos", rid, ident, "CRÍTICO", "CONTRATO_INEXISTENTE", "El proyecto referencia un contrato inexistente.", "Corregir el contrato asociado.")
            if fila["idUnidad"] not in unidades:
                self._agregar("Proyectos", rid, ident, "CRÍTICO", "UNIDAD_INEXISTENTE", "El proyecto referencia una unidad inexistente.", "Corregir la unidad asociada.")
            if fila["idContrato"] in contratos and fila["idUnidad"] in unidades:
                if contratos[fila["idContrato"]] != unidades[fila["idUnidad"]]:
                    self._agregar("Proyectos", rid, ident, "CRÍTICO", "CLIENTE_INCONSISTENTE", "El contrato y la unidad minera pertenecen a clientes distintos.", "Seleccionar contrato y unidad del mismo cliente.")
            if not self._texto(fila["nombre"]):
                self._agregar("Proyectos", rid, ident, "CRÍTICO", "NOMBRE_VACIO", "El proyecto no tiene nombre.", "Completar el nombre del proyecto.")
            if not self._texto(fila["codigoProyecto"]):
                self._agregar("Proyectos", rid, ident, "ADVERTENCIA", "CODIGO_PENDIENTE", "El proyecto no tiene código.", "Asignar un código trazable.")
            self._validar_rango_fechas("Proyectos", rid, ident, fila["fechaInicio"], fila["fechaFin"])
            if self._existe_tabla("ParticipacionProyecto"):
                total = conexion.execute("SELECT COUNT(*) FROM ParticipacionProyecto WHERE idProyecto = ?", (rid,)).fetchone()[0]
                if total == 0:
                    self._agregar("Proyectos", rid, ident, "INFORMATIVO", "SIN_EXPERIENCIAS", "El proyecto todavía no tiene experiencias asociadas.", "Registrar participaciones cuando exista evidencia.")
            self._validar_estado("Proyecto", fila, "idProyecto", ident)

    def _analizar_participaciones(self, conexion):
        tabla = "ParticipacionProyecto"
        if not self._existe_tabla(tabla):
            return

        filas = conexion.execute('SELECT * FROM "ParticipacionProyecto"').fetchall()
        colaboradores = self._ids(conexion, "Colaborador", "idColaborador")
        proyectos = self._ids(conexion, "Proyecto", "idProyecto")
        cargos = self._ids(conexion, "Cargo", "idCargo")
        duplicados = defaultdict(list)
        por_colaborador = defaultdict(list)

        for fila in filas:
            rid = fila["idParticipacion"]
            ident = f"Experiencia {rid}"
            if fila["idColaborador"] not in colaboradores:
                self._agregar("Experiencias", rid, ident, "CRÍTICO", "COLABORADOR_INEXISTENTE", "La experiencia referencia un colaborador inexistente.", "Corregir o eliminar el registro huérfano.")
            if fila["idProyecto"] not in proyectos:
                self._agregar("Experiencias", rid, ident, "CRÍTICO", "PROYECTO_INEXISTENTE", "La experiencia referencia un proyecto inexistente.", "Corregir el proyecto asociado.")
            if fila["idCargo"] not in cargos:
                self._agregar("Experiencias", rid, ident, "CRÍTICO", "CARGO_INEXISTENTE", "La experiencia referencia un cargo inexistente.", "Corregir el cargo asociado.")

            inicio = self._parse_fecha(fila["fechaInicio"])
            fin = self._parse_fecha(fila["fechaFin"])
            if not inicio:
                self._agregar("Experiencias", rid, ident, "CRÍTICO", "FECHA_INICIO_INVALIDA", "La fecha de inicio está vacía o no tiene formato válido.", "Registrar una fecha válida.")
            if self._texto(fila["fechaFin"]) and not fin:
                self._agregar("Experiencias", rid, ident, "CRÍTICO", "FECHA_FIN_INVALIDA", "La fecha fin no tiene formato válido.", "Corregir la fecha fin.")
            if inicio and fin and fin < inicio:
                self._agregar("Experiencias", rid, ident, "CRÍTICO", "RANGO_FECHAS_INVALIDO", "La fecha fin es anterior a la fecha de inicio.", "Corregir el periodo de la experiencia.")

            dias = self._numero(fila["diasTrabajados"])
            if dias is None or dias <= 0:
                self._agregar("Experiencias", rid, ident, "ADVERTENCIA", "DIAS_INVALIDOS", "Los días trabajados están vacíos o son menores o iguales a cero.", "Registrar los días efectivamente trabajados.")
            elif inicio and fin:
                dias_calendario = (fin - inicio).days + 1
                if abs(dias - dias_calendario) > max(2, dias_calendario * 0.25):
                    self._agregar("Experiencias", rid, ident, "INFORMATIVO", "DIAS_NO_COINCIDEN", f"Se registraron {dias:g} días para un periodo calendario de {dias_calendario} días.", "Verificar si corresponde al régimen o a días efectivos.")

            desempeno = self._numero(fila["desempeno"])
            if self._texto(fila["desempeno"]) and desempeno is None:
                self._agregar("Experiencias", rid, ident, "CRÍTICO", "DESEMPENO_NO_NUMERICO", "El desempeño no es numérico.", "Registrar un valor entre 0 y 20.")
            elif desempeno is not None and not 0 <= desempeno <= 20:
                self._agregar("Experiencias", rid, ident, "CRÍTICO", "DESEMPENO_FUERA_RANGO", "El desempeño está fuera del rango 0 a 20.", "Corregir la evaluación.")
            elif desempeno is None:
                self._agregar("Experiencias", rid, ident, "ADVERTENCIA", "DESEMPENO_PENDIENTE", "La experiencia no tiene desempeño registrado.", "Completar la evaluación cuando corresponda.")

            if not self._texto(fila["supervisor"]):
                self._agregar("Experiencias", rid, ident, "ADVERTENCIA", "SUPERVISOR_PENDIENTE", "No se registró supervisor.", "Completar el supervisor para mejorar la trazabilidad.")

            clave = (
                fila["idColaborador"],
                fila["idProyecto"],
                fila["idCargo"],
                self._texto(fila["fechaInicio"]),
                self._texto(fila["fechaFin"]),
            )
            duplicados[clave].append((rid, ident))
            if inicio:
                por_colaborador[fila["idColaborador"]].append((inicio, fin or inicio, rid))
            self._validar_estado(tabla, fila, "idParticipacion", ident)

        self._marcar_duplicados(duplicados, "Experiencias", "EXPERIENCIA_DUPLICADA", "colaborador, proyecto, cargo y fechas")

        for id_colaborador, periodos in por_colaborador.items():
            periodos.sort(key=lambda elemento: (elemento[0], elemento[1], elemento[2]))
            for indice, actual in enumerate(periodos):
                inicio_a, fin_a, id_a = actual
                for siguiente in periodos[indice + 1:]:
                    inicio_b, fin_b, id_b = siguiente
                    if inicio_b > fin_a:
                        break
                    if inicio_a <= fin_b and inicio_b <= fin_a:
                        self._agregar("Experiencias", id_a, f"Experiencia {id_a}", "CRÍTICO", "SUPERPOSICION_FECHAS", f"Se superpone con la experiencia {id_b} del mismo colaborador.", "Revisar fechas o confirmar si uno de los registros debe corregirse.")
                        self._agregar("Experiencias", id_b, f"Experiencia {id_b}", "CRÍTICO", "SUPERPOSICION_FECHAS", f"Se superpone con la experiencia {id_a} del mismo colaborador.", "Revisar fechas o confirmar si uno de los registros debe corregirse.")

    # =====================================================
    # CATÁLOGOS TÉCNICOS
    # =====================================================

    def _analizar_catalogos_tecnicos(self, conexion):
        for tabla, id_columna in (("Equipo", "idEquipo"), ("Actividad", "idActividad")):
            if not self._existe_tabla(tabla):
                continue
            filas = conexion.execute(f'SELECT * FROM "{tabla}"').fetchall()
            for fila in filas:
                rid = fila[id_columna]
                ident = f"{self._texto(fila['codigo'])} - {self._texto(fila['nombre'])}"
                if not self._texto(fila["nombre"]):
                    self._agregar("Catálogo técnico", rid, ident, "CRÍTICO", "NOMBRE_VACIO", f"El registro de {tabla.lower()} no tiene nombre.", "Completar el nombre.")
                if not self._texto(fila["codigo"]):
                    self._agregar("Catálogo técnico", rid, ident, "ADVERTENCIA", "CODIGO_PENDIENTE", f"El registro de {tabla.lower()} no tiene código.", "Asignar un código único.")
                self._validar_estado(tabla, fila, id_columna, ident)

        if self._existe_tabla("HistorialActividad"):
            participaciones = self._ids(conexion, "ParticipacionProyecto", "idParticipacion")
            actividades = self._ids(conexion, "Actividad", "idActividad")
            equipos = self._ids(conexion, "Equipo", "idEquipo")
            filas = conexion.execute('SELECT * FROM "HistorialActividad"').fetchall()
            for fila in filas:
                rid = fila["idHistorial"]
                ident = f"Detalle técnico {rid}"
                if fila["idParticipacion"] not in participaciones:
                    self._agregar("Catálogo técnico", rid, ident, "CRÍTICO", "EXPERIENCIA_INEXISTENTE", "El detalle técnico referencia una experiencia inexistente.", "Corregir la relación.")
                if fila["idActividad"] not in actividades:
                    self._agregar("Catálogo técnico", rid, ident, "CRÍTICO", "ACTIVIDAD_INEXISTENTE", "El detalle técnico referencia una actividad inexistente.", "Corregir la actividad.")
                if fila["idEquipo"] is not None and fila["idEquipo"] not in equipos:
                    self._agregar("Catálogo técnico", rid, ident, "CRÍTICO", "EQUIPO_INEXISTENTE", "El detalle técnico referencia un equipo inexistente.", "Corregir el equipo.")

    # =====================================================
    # AYUDANTES DE ANÁLISIS
    # =====================================================

    def _ids(self, conexion, tabla, columna):
        if not self._existe_tabla(tabla):
            return set()
        return {fila[0] for fila in conexion.execute(f'SELECT "{columna}" FROM "{tabla}"').fetchall()}

    def _mapa(self, conexion, tabla, clave, valor):
        if not self._existe_tabla(tabla):
            return {}
        return {fila[0]: fila[1] for fila in conexion.execute(f'SELECT "{clave}", "{valor}" FROM "{tabla}"').fetchall()}

    def _validar_rango_fechas(self, modulo, rid, ident, inicio_valor, fin_valor):
        inicio = self._parse_fecha(inicio_valor)
        fin = self._parse_fecha(fin_valor)
        if self._texto(inicio_valor) and not inicio:
            self._agregar(modulo, rid, ident, "ADVERTENCIA", "FECHA_INICIO_INVALIDA", "La fecha de inicio no tiene un formato reconocido.", "Usar DD-MM-AAAA o AAAA-MM-DD.")
        if self._texto(fin_valor) and not fin:
            self._agregar(modulo, rid, ident, "ADVERTENCIA", "FECHA_FIN_INVALIDA", "La fecha fin no tiene un formato reconocido.", "Usar DD-MM-AAAA o AAAA-MM-DD.")
        if inicio and fin and fin < inicio:
            self._agregar(modulo, rid, ident, "CRÍTICO", "RANGO_FECHAS_INVALIDO", "La fecha fin es anterior a la fecha de inicio.", "Corregir el periodo.")

    def _marcar_duplicados(self, grupos, modulo, regla, descripcion_clave):
        for _, registros in grupos.items():
            if not _ or len(registros) <= 1:
                continue
            for rid, ident in registros:
                self._agregar(modulo, rid, ident, "ADVERTENCIA", regla, f"Existen {len(registros)} registros con el mismo {descripcion_clave}.", "Revisar si se trata de duplicados reales.")

    # =====================================================
    # RESUMEN E INDICADORES
    # =====================================================

    def _construir_resumen(self):
        por_severidad = {severidad: 0 for severidad in self.SEVERIDADES}
        por_modulo = defaultdict(lambda: {severidad: 0 for severidad in self.SEVERIDADES})
        for obs in self._observaciones:
            por_severidad[obs["severidad"]] += 1
            por_modulo[obs["modulo"]][obs["severidad"]] += 1

        total_registros = sum(
            cantidad for tabla, cantidad in self._conteos.items()
            if tabla not in {"sqlite_sequence"}
        )
        penalidad = (
            por_severidad["CRÍTICO"] * 5
            + por_severidad["ADVERTENCIA"] * 2
            + por_severidad["INFORMATIVO"] * 0.5
        )
        capacidad = max(total_registros * 5, 1)
        calidad = round(max(0.0, 100.0 * (1 - penalidad / capacidad)), 1)

        modulos = {}
        for modulo, conteo in por_modulo.items():
            penalidad_modulo = conteo["CRÍTICO"] * 5 + conteo["ADVERTENCIA"] * 2 + conteo["INFORMATIVO"] * 0.5
            registros_modulo = self._registros_modulo(modulo)
            capacidad_modulo = max(registros_modulo * 5, 1)
            modulos[modulo] = {
                **conteo,
                "total": sum(conteo.values()),
                "registros": registros_modulo,
                "calidad": round(max(0.0, 100.0 * (1 - penalidad_modulo / capacidad_modulo)), 1),
            }

        return {
            "calidad_general": calidad,
            "registros_analizados": total_registros,
            "observaciones": len(self._observaciones),
            "criticos": por_severidad["CRÍTICO"],
            "advertencias": por_severidad["ADVERTENCIA"],
            "informativos": por_severidad["INFORMATIVO"],
            "modulos": modulos,
        }

    def _registros_modulo(self, modulo):
        tablas = {
            "Colaboradores": ("Colaborador",),
            "Clientes": ("Cliente",),
            "Unidades mineras": ("UnidadMinera",),
            "Contratos": ("Contrato",),
            "Especialidades": ("Especialidad",),
            "Cargos": ("Cargo",),
            "Proyectos": ("Proyecto",),
            "Experiencias": ("ParticipacionProyecto",),
            "Catálogo técnico": ("Equipo", "Actividad", "HistorialActividad"),
            "Sistema": (),
        }.get(modulo, ())
        return sum(self._conteos.get(tabla, 0) for tabla in tablas)
