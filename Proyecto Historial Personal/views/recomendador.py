import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from datetime import datetime

from services.runtime_paths import templates_dir
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService
from services.desktop_plan_adapter import DesktopPlanAdapter

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_TEXTO,
    VERDE_ESTADO,
)
from assets.estilos import (
    FUENTE_KPI,
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    FUENTE_TITULO_VISTA,
    PADDING_GENERAL,
    RADIO_PANEL,
)
from controllers.planificador_cuadrillas import ControllerPlanificadorCuadrillas
from reports.planificador_cuadrillas_excel import ReportePlanificadorCuadrillasExcel
from views.components.planificador_forms import (
    ActividadPlanForm,
    AsignacionManualForm,
)


class RecomendadorView(ctk.CTkFrame):
    """Planificador temporal de personal y cuadrillas.

    Mantiene el nombre de la vista para conservar compatibilidad con la
    navegación existente, pero reemplaza el recomendador simple por un
    planificador multi-actividad.
    """

    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL)
        self.controlador = ControllerPlanificadorCuadrillas()
        self.reporte = ReportePlanificadorCuadrillasExcel()

        self.actividades = []
        self.candidatos = []
        self.candidatos_observados = []
        self.asignaciones = []
        self.vacantes = []
        self.resumen = {}
        self.archivo_candidatos = ""

        self.id_actividad = None
        self.id_resultado = None
        self.mapa_resultados = {}
        self.id_plan_central = None
        self.codigo_plan_central = ""
        self.estado_plan_central = "BORRADOR"
        self.version_plan_central = 0

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._crear_encabezado()
        self._crear_barra_plan()
        self._crear_pestanas()
        self._actualizar_todo()

    # =====================================================
    # ENCABEZADO Y PLAN
    # =====================================================

    def _crear_encabezado(self):
        encabezado = ctk.CTkFrame(self, fg_color="transparent")
        encabezado.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 10),
        )
        encabezado.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            encabezado,
            text="Planificador de Personal y Cuadrillas",
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            encabezado,
            text=(
                "Distribuye una bolsa de candidatos entre múltiples actividades, "
                "evitando conflictos y equilibrando experiencia."
            ),
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

    def _crear_barra_plan(self):
        panel = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(0, 10),
        )
        panel.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(panel, text="Nombre del plan", font=FUENTE_TEXTO).grid(
            row=0, column=0, sticky="w", padx=(16, 8), pady=(14, 4)
        )
        self.txt_nombre_plan = ctk.CTkEntry(
            panel,
            placeholder_text="Ejemplo: PDP Toromocho - Agosto 2026",
        )
        self.txt_nombre_plan.grid(
            row=0, column=1, sticky="ew", padx=(0, 12), pady=(14, 4)
        )

        ctk.CTkLabel(panel, text="Descripción", font=FUENTE_TEXTO).grid(
            row=1, column=0, sticky="w", padx=(16, 8), pady=(4, 14)
        )
        self.txt_descripcion_plan = ctk.CTkEntry(
            panel,
            placeholder_text="Servicio, parada de planta, alcance u observaciones",
        )
        self.txt_descripcion_plan.grid(
            row=1, column=1, sticky="ew", padx=(0, 12), pady=(4, 14)
        )

        botones = ctk.CTkFrame(panel, fg_color="transparent")
        botones.grid(row=0, column=2, rowspan=2, padx=(0, 14), pady=12)
        self.btn_guardar_plan = ctk.CTkButton(
            botones,
            text="Guardar plan" if self._es_central() else "Guardar borrador",
            width=135,
            fg_color=AZUL_SECUNDARIO,
            command=self.guardar_borrador,
        )
        self.btn_guardar_plan.grid(row=0, column=0, padx=4, pady=3)
        self.btn_abrir_plan = ctk.CTkButton(
            botones,
            text="Planes guardados" if self._es_central() else "Abrir borrador",
            width=135,
            fg_color=AZUL_SECUNDARIO,
            command=self.abrir_borrador,
        )
        self.btn_abrir_plan.grid(row=1, column=0, padx=4, pady=3)
        ctk.CTkButton(
            botones,
            text="Limpiar plan",
            width=120,
            fg_color="#C62828",
            command=self.limpiar_plan,
        ).grid(row=0, column=1, rowspan=2, padx=4, pady=3, sticky="ns")
        self.lbl_estado_plan = ctk.CTkLabel(
            panel,
            text="Plan temporal" if not self._es_central() else "Central · BORRADOR",
            text_color=GRIS_TEXTO,
            font=FUENTE_TEXTO,
            anchor="e",
        )
        self.lbl_estado_plan.grid(
            row=2, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 10)
        )

    # =====================================================
    # PESTAÑAS
    # =====================================================

    def _crear_pestanas(self):
        self.tabs = ctk.CTkTabview(self, fg_color=FONDO_GENERAL)
        self.tabs.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=PADDING_GENERAL,
            pady=(0, PADDING_GENERAL),
        )
        self.tabs.add("1. Actividades")
        self.tabs.add("2. Candidatos")
        self.tabs.add("3. Distribución")
        self._crear_tab_actividades(self.tabs.tab("1. Actividades"))
        self._crear_tab_candidatos(self.tabs.tab("2. Candidatos"))
        self._crear_tab_resultado(self.tabs.tab("3. Distribución"))

    # =====================================================
    # TAB ACTIVIDADES
    # =====================================================

    def _crear_tab_actividades(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=3)
        tab.grid_rowconfigure(3, weight=2)

        acciones = ctk.CTkFrame(tab, fg_color=FONDO_PANEL, corner_radius=8)
        acciones.grid(row=0, column=0, sticky="ew", pady=(6, 8))
        acciones.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            acciones,
            text="Registre las actividades y sus requerimientos por cargo.",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
        ).grid(row=0, column=0, sticky="w", padx=14, pady=12)
        ctk.CTkButton(
            acciones, text="Nueva actividad", width=135, command=self.nueva_actividad
        ).grid(row=0, column=1, padx=4)
        ctk.CTkButton(
            acciones,
            text="Editar",
            width=90,
            fg_color=AZUL_SECUNDARIO,
            command=self.editar_actividad,
        ).grid(row=0, column=2, padx=4)
        ctk.CTkButton(
            acciones,
            text="Eliminar",
            width=90,
            fg_color="#C62828",
            command=self.eliminar_actividad,
        ).grid(row=0, column=3, padx=(4, 14))

        frame_tabla = ctk.CTkFrame(tab, fg_color=BLANCO)
        frame_tabla.grid(row=1, column=0, sticky="nsew")
        frame_tabla.grid_columnconfigure(0, weight=1)
        frame_tabla.grid_rowconfigure(0, weight=1)
        columnas = (
            "codigo", "actividad", "inicio", "fin", "turno", "criticidad",
            "requeridos", "cliente", "unidad",
        )
        self.tabla_actividades = ttk.Treeview(
            frame_tabla, columns=columnas, show="headings"
        )
        definiciones = (
            ("codigo", "Código", 105),
            ("actividad", "Actividad", 250),
            ("inicio", "Inicio", 105),
            ("fin", "Fin", 105),
            ("turno", "Turno", 85),
            ("criticidad", "Criticidad", 90),
            ("requeridos", "Personal", 75),
            ("cliente", "Cliente", 145),
            ("unidad", "Unidad", 145),
        )
        for col, titulo, ancho in definiciones:
            self.tabla_actividades.heading(col, text=titulo)
            self.tabla_actividades.column(col, width=ancho, anchor="center")
        scroll_y = ttk.Scrollbar(
            frame_tabla, orient="vertical", command=self.tabla_actividades.yview
        )
        scroll_x = ttk.Scrollbar(
            frame_tabla, orient="horizontal", command=self.tabla_actividades.xview
        )
        self.tabla_actividades.configure(
            yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set
        )
        self.tabla_actividades.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        self.tabla_actividades.bind("<<TreeviewSelect>>", self._seleccionar_actividad)
        self.tabla_actividades.bind("<Double-1>", lambda _e: self.editar_actividad())

        ctk.CTkLabel(
            tab,
            text="Requerimientos de la actividad seleccionada",
            font=FUENTE_SUBTITULO,
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", pady=(10, 6))

        frame_req = ctk.CTkFrame(tab, fg_color=BLANCO)
        frame_req.grid(row=3, column=0, sticky="nsew")
        frame_req.grid_columnconfigure(0, weight=1)
        frame_req.grid_rowconfigure(0, weight=1)
        columnas_req = ("cargo", "especialidad", "cantidad", "nivel")
        self.tabla_requerimientos = ttk.Treeview(
            frame_req, columns=columnas_req, show="headings", height=6
        )
        for col, titulo, ancho in (
            ("cargo", "Cargo", 280),
            ("especialidad", "Especialidad", 250),
            ("cantidad", "Cantidad", 90),
            ("nivel", "Nivel mínimo", 120),
        ):
            self.tabla_requerimientos.heading(col, text=titulo)
            self.tabla_requerimientos.column(col, width=ancho, anchor="center")
        self.tabla_requerimientos.grid(row=0, column=0, sticky="nsew")

    # =====================================================
    # TAB CANDIDATOS
    # =====================================================

    def _crear_tab_candidatos(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        acciones = ctk.CTkFrame(tab, fg_color=FONDO_PANEL, corner_radius=8)
        acciones.grid(row=0, column=0, sticky="ew", pady=(6, 8))
        acciones.grid_columnconfigure(0, weight=1)
        self.lbl_archivo = ctk.CTkLabel(
            acciones,
            text="No se ha cargado una bolsa de candidatos.",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.lbl_archivo.grid(row=0, column=0, sticky="ew", padx=14, pady=12)
        ctk.CTkButton(
            acciones,
            text="Guardar plantilla",
            width=135,
            fg_color=AZUL_SECUNDARIO,
            command=self.guardar_plantilla,
        ).grid(row=0, column=1, padx=4)
        ctk.CTkButton(
            acciones,
            text="Cargar Excel",
            width=120,
            command=self.cargar_candidatos,
        ).grid(row=0, column=2, padx=4)
        ctk.CTkButton(
            acciones,
            text="Limpiar bolsa",
            width=115,
            fg_color="#C62828",
            command=self.limpiar_candidatos,
        ).grid(row=0, column=3, padx=(4, 14))

        self.frame_kpis_candidatos = ctk.CTkFrame(tab, fg_color="transparent")
        self.frame_kpis_candidatos.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        for columna in range(5):
            self.frame_kpis_candidatos.grid_columnconfigure(columna, weight=1)
        self.kpi_candidatos = {}
        for indice, (clave, titulo) in enumerate(
            (
                ("total", "Candidatos"),
                ("encontrados", "Con historial"),
                ("no_encontrados", "Sin historial"),
                ("lider_t1", "Líder / T1"),
                ("observados", "Observados Excel"),
            )
        ):
            tarjeta = ctk.CTkFrame(
                self.frame_kpis_candidatos,
                fg_color=FONDO_PANEL,
                border_width=1,
                border_color=GRIS_BORDE,
            )
            tarjeta.grid(row=0, column=indice, sticky="ew", padx=4)
            ctk.CTkLabel(tarjeta, text=titulo, text_color=GRIS_TEXTO).pack(
                pady=(10, 2)
            )
            valor = ctk.CTkLabel(tarjeta, text="0", font=FUENTE_KPI)
            valor.pack(pady=(0, 10))
            self.kpi_candidatos[clave] = valor

        frame_tabla = ctk.CTkFrame(tab, fg_color=BLANCO)
        frame_tabla.grid(row=2, column=0, sticky="nsew")
        frame_tabla.grid_columnconfigure(0, weight=1)
        frame_tabla.grid_rowconfigure(0, weight=1)
        columnas = (
            "dni", "colaborador", "categoria", "fuente", "cargo",
            "especialidad", "participaciones", "dias", "desempeno",
            "score_operativo", "confianza", "completitud", "estado",
        )
        self.tabla_candidatos = ttk.Treeview(
            frame_tabla, columns=columnas, show="headings"
        )
        definiciones = (
            ("dni", "DNI", 100),
            ("colaborador", "Colaborador", 250),
            ("categoria", "Categoría", 90),
            ("fuente", "Fuente", 90),
            ("cargo", "Cargo Excel", 170),
            ("especialidad", "Especialidad Excel", 160),
            ("participaciones", "Particip.", 75),
            ("dias", "Días", 75),
            ("desempeno", "Desemp.", 75),
            ("score_operativo", "Score operativo", 105),
            ("confianza", "Confianza", 90),
            ("completitud", "Completitud", 95),
            ("estado", "Estado BD", 100),
        )
        for col, titulo, ancho in definiciones:
            self.tabla_candidatos.heading(col, text=titulo)
            self.tabla_candidatos.column(col, width=ancho, anchor="center")
        scroll_y = ttk.Scrollbar(
            frame_tabla, orient="vertical", command=self.tabla_candidatos.yview
        )
        scroll_x = ttk.Scrollbar(
            frame_tabla, orient="horizontal", command=self.tabla_candidatos.xview
        )
        self.tabla_candidatos.configure(
            yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set
        )
        self.tabla_candidatos.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

    # =====================================================
    # TAB RESULTADO
    # =====================================================

    def _crear_tab_resultado(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        acciones = ctk.CTkFrame(tab, fg_color=FONDO_PANEL, corner_radius=8)
        acciones.grid(row=0, column=0, sticky="ew", pady=(6, 8))
        acciones.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            acciones,
            text=(
                "La distribución es temporal: no registra experiencias ni modifica "
                "la base histórica."
            ),
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
        ).grid(row=0, column=0, sticky="w", padx=14, pady=12)
        ctk.CTkButton(
            acciones,
            text="Distribuir / Recalcular",
            width=175,
            command=self.distribuir,
        ).grid(row=0, column=1, padx=4)
        ctk.CTkButton(
            acciones,
            text="Asignación manual",
            width=145,
            fg_color=AZUL_SECUNDARIO,
            command=self.asignar_manual,
        ).grid(row=0, column=2, padx=4)
        ctk.CTkButton(
            acciones,
            text="Bloquear / liberar",
            width=140,
            fg_color=AZUL_SECUNDARIO,
            command=self.alternar_bloqueo,
        ).grid(row=0, column=3, padx=4)
        ctk.CTkButton(
            acciones,
            text="Quitar asignación",
            width=135,
            fg_color="#C62828",
            command=self.quitar_asignacion,
        ).grid(row=0, column=4, padx=4)
        ctk.CTkButton(
            acciones,
            text="Exportar Excel",
            width=125,
            fg_color=VERDE_ESTADO,
            command=self.exportar_excel,
        ).grid(row=0, column=5, padx=(4, 14))
        ctk.CTkButton(
            acciones,
            text="Validar habilitación",
            width=150,
            fg_color="#6A1B9A",
            command=self.validar_habilitacion,
        ).grid(row=0, column=6, padx=(4, 14))

        self.frame_kpis_resultado = ctk.CTkFrame(tab, fg_color="transparent")
        self.frame_kpis_resultado.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        for columna in range(5):
            self.frame_kpis_resultado.grid_columnconfigure(columna, weight=1)
        self.kpi_resultado = {}
        for indice, (clave, titulo) in enumerate(
            (
                ("actividades", "Actividades"),
                ("requeridos", "Puestos requeridos"),
                ("asignados", "Asignados"),
                ("vacantes", "Vacantes"),
                ("no_asignados", "Personal no asignado"),
            )
        ):
            tarjeta = ctk.CTkFrame(
                self.frame_kpis_resultado,
                fg_color=FONDO_PANEL,
                border_width=1,
                border_color=GRIS_BORDE,
            )
            tarjeta.grid(row=0, column=indice, sticky="ew", padx=4)
            ctk.CTkLabel(tarjeta, text=titulo, text_color=GRIS_TEXTO).pack(
                pady=(10, 2)
            )
            valor = ctk.CTkLabel(tarjeta, text="0", font=FUENTE_KPI)
            valor.pack(pady=(0, 10))
            self.kpi_resultado[clave] = valor

        frame_tabla = ctk.CTkFrame(tab, fg_color=BLANCO)
        frame_tabla.grid(row=2, column=0, sticky="nsew")
        frame_tabla.grid_columnconfigure(0, weight=1)
        frame_tabla.grid_rowconfigure(0, weight=1)
        columnas = (
            "tipo", "actividad", "periodo", "turno", "cargo", "nivel",
            "dni", "colaborador", "categoria", "participaciones", "desempeno",
            "compatibilidad", "confianza", "riesgo", "bloqueo", "observacion",
        )
        self.tabla_resultado = ttk.Treeview(
            frame_tabla, columns=columnas, show="headings"
        )
        definiciones = (
            ("tipo", "Estado", 85),
            ("actividad", "Actividad", 210),
            ("periodo", "Periodo", 180),
            ("turno", "Turno", 75),
            ("cargo", "Cargo", 190),
            ("nivel", "Nivel mín.", 85),
            ("dni", "DNI", 95),
            ("colaborador", "Colaborador", 220),
            ("categoria", "Categoría", 85),
            ("participaciones", "Particip.", 70),
            ("desempeno", "Desemp.", 70),
            ("compatibilidad", "Compatibilidad", 100),
            ("confianza", "Confianza", 85),
            ("riesgo", "Riesgo", 75),
            ("bloqueo", "Bloqueo", 75),
            ("observacion", "Motivo / observación", 350),
        )
        for col, titulo, ancho in definiciones:
            self.tabla_resultado.heading(col, text=titulo)
            self.tabla_resultado.column(col, width=ancho, anchor="center")
        self.tabla_resultado.tag_configure("vacante", background="#FDECEC")
        self.tabla_resultado.tag_configure("bloqueada", background="#FFF8E1")
        self.tabla_resultado.tag_configure("riesgo_alto", background="#FADBD8")
        self.tabla_resultado.tag_configure("riesgo_medio", background="#FFF4CC")
        scroll_y = ttk.Scrollbar(
            frame_tabla, orient="vertical", command=self.tabla_resultado.yview
        )
        scroll_x = ttk.Scrollbar(
            frame_tabla, orient="horizontal", command=self.tabla_resultado.xview
        )
        self.tabla_resultado.configure(
            yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set
        )
        self.tabla_resultado.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        self.tabla_resultado.bind("<<TreeviewSelect>>", self._seleccionar_resultado)

    # =====================================================
    # ACTIVIDADES
    # =====================================================

    def nueva_actividad(self):
        if not self._permite_editar():
            return
        ActividadPlanForm(
            self,
            self.controlador,
            al_guardar=self._agregar_actividad,
        )

    def _agregar_actividad(self, actividad):
        if any(a["codigo"] == actividad["codigo"] for a in self.actividades):
            messagebox.showwarning(
                "Actividades", "Ya existe una actividad con ese código.", parent=self
            )
            return
        self.actividades.append(actividad)
        self._invalidar_distribucion()
        self._actualizar_actividades()

    def editar_actividad(self):
        if not self._permite_editar():
            return
        actividad = self._actividad_seleccionada()
        if actividad is None:
            messagebox.showwarning(
                "Actividades", "Seleccione una actividad.", parent=self
            )
            return
        ActividadPlanForm(
            self,
            self.controlador,
            actividad=actividad,
            al_guardar=self._actualizar_actividad,
        )

    def _actualizar_actividad(self, actividad):
        for otra in self.actividades:
            if otra["id"] != actividad["id"] and otra["codigo"] == actividad["codigo"]:
                messagebox.showwarning(
                    "Actividades", "Ya existe otra actividad con ese código.", parent=self
                )
                return
        for indice, actual in enumerate(self.actividades):
            if actual["id"] == actividad["id"]:
                self.actividades[indice] = actividad
                break
        self._invalidar_distribucion()
        self._actualizar_actividades()

    def eliminar_actividad(self):
        if not self._permite_editar():
            return
        actividad = self._actividad_seleccionada()
        if actividad is None:
            messagebox.showwarning(
                "Actividades", "Seleccione una actividad.", parent=self
            )
            return
        if not messagebox.askyesno(
            "Confirmar",
            f"¿Desea quitar la actividad {actividad['codigo']} del plan?",
            parent=self,
        ):
            return
        self.actividades = [a for a in self.actividades if a["id"] != actividad["id"]]
        self._invalidar_distribucion()
        self._actualizar_actividades()

    def _seleccionar_actividad(self, _event=None):
        seleccion = self.tabla_actividades.selection()
        self.id_actividad = seleccion[0] if seleccion else None
        self._actualizar_requerimientos()

    def _actividad_seleccionada(self):
        return next(
            (a for a in self.actividades if a["id"] == self.id_actividad),
            None,
        )

    # =====================================================
    # CANDIDATOS
    # =====================================================

    def guardar_plantilla(self):
        origen = templates_dir() / "plantilla_candidatos_planificador.xlsx"
        if not origen.exists():
            messagebox.showerror(
                "Plantilla", f"No se encontró la plantilla:\n{origen}", parent=self
            )
            return
        destino = filedialog.asksaveasfilename(
            parent=self,
            title="Guardar plantilla de candidatos",
            defaultextension=".xlsx",
            initialfile="plantilla_candidatos_planificador.xlsx",
            filetypes=[("Excel", "*.xlsx")],
        )
        if not destino:
            return
        Path(destino).write_bytes(origen.read_bytes())
        messagebox.showinfo("Plantilla", "Plantilla guardada correctamente.", parent=self)

    def cargar_candidatos(self):
        if not self._permite_editar():
            return
        ruta = filedialog.askopenfilename(
            parent=self,
            title="Seleccionar bolsa de candidatos",
            filetypes=[("Archivos Excel", "*.xlsx *.xlsm")],
        )
        if not ruta:
            return
        try:
            analisis = self.controlador.cargar_candidatos_excel(ruta)
            self.candidatos = analisis["candidatos"]
            self.candidatos_observados = analisis["observados"]
            self.archivo_candidatos = ruta
            self._invalidar_distribucion()
            self._actualizar_candidatos()
            detalle = ""
            if self.candidatos_observados:
                detalle = (
                    f"\n\nSe observaron {len(self.candidatos_observados)} fila(s); "
                    "no fueron incluidas."
                )
            messagebox.showinfo(
                "Candidatos",
                f"Se cargaron {len(self.candidatos)} candidato(s).{detalle}",
                parent=self,
            )
        except Exception as error:
            messagebox.showerror("Candidatos", str(error), parent=self)

    def limpiar_candidatos(self):
        if not self._permite_editar():
            return
        if self.candidatos and not messagebox.askyesno(
            "Confirmar", "¿Desea limpiar la bolsa de candidatos?", parent=self
        ):
            return
        self.candidatos = []
        self.candidatos_observados = []
        self.archivo_candidatos = ""
        self._invalidar_distribucion()
        self._actualizar_candidatos()

    # =====================================================
    # DISTRIBUCIÓN Y AJUSTES
    # =====================================================

    def distribuir(self):
        if not self._permite_editar():
            return
        try:
            bloqueadas = [a for a in self.asignaciones if a.get("bloqueado")]
            resultado = self.controlador.distribuir(
                self.actividades,
                self.candidatos,
                asignaciones_bloqueadas=bloqueadas,
            )
            self.actividades = resultado["actividades"]
            self.asignaciones = resultado["asignaciones"]
            self.vacantes = resultado["vacantes"]
            self.resumen = resultado["resumen"]
            self._actualizar_resultado()
            self.tabs.set("3. Distribución")
            mensaje = (
                f"Asignaciones: {len(self.asignaciones)}\n"
                f"Vacantes: {len(self.vacantes)}"
            )
            messagebox.showinfo("Distribución completada", mensaje, parent=self)
        except Exception as error:
            messagebox.showwarning("Planificador", str(error), parent=self)

    def _seleccionar_resultado(self, _event=None):
        seleccion = self.tabla_resultado.selection()
        self.id_resultado = seleccion[0] if seleccion else None

    def _resultado_seleccionado(self):
        return self.mapa_resultados.get(self.id_resultado)

    def alternar_bloqueo(self):
        if not self._permite_editar():
            return
        seleccionado = self._resultado_seleccionado()
        if not seleccionado or seleccionado["tipo"] != "ASIGNACION":
            messagebox.showwarning(
                "Distribución", "Seleccione una asignación.", parent=self
            )
            return
        asignacion = seleccionado["datos"]
        asignacion["bloqueado"] = not asignacion.get("bloqueado", False)
        self._actualizar_resultado()

    def quitar_asignacion(self):
        if not self._permite_editar():
            return
        seleccionado = self._resultado_seleccionado()
        if not seleccionado or seleccionado["tipo"] != "ASIGNACION":
            messagebox.showwarning(
                "Distribución", "Seleccione una asignación.", parent=self
            )
            return
        asignacion = seleccionado["datos"]
        self.asignaciones = [a for a in self.asignaciones if a["id"] != asignacion["id"]]
        self.vacantes.append(
            {
                "id": self.controlador.nuevo_id("VAC"),
                "slot_id": asignacion.get("slot_id"),
                "actividad_id": asignacion["actividad_id"],
                "actividad_codigo": asignacion["actividad_codigo"],
                "actividad_nombre": asignacion["actividad_nombre"],
                "fecha_inicio": asignacion["fecha_inicio"],
                "fecha_fin": asignacion["fecha_fin"],
                "turno": asignacion["turno"],
                "requerimiento_id": asignacion["requerimiento_id"],
                "cargo_requerido": asignacion["cargo_requerido"],
                "especialidad_requerida": asignacion["especialidad_requerida"],
                "nivel_minimo": asignacion["nivel_minimo"],
                "motivo": "Asignación retirada manualmente.",
            }
        )
        self._reconstruir_resumen_local()
        self._actualizar_resultado()

    def asignar_manual(self):
        if not self._permite_editar():
            return
        seleccionado = self._resultado_seleccionado()
        if not seleccionado:
            messagebox.showwarning(
                "Distribución", "Seleccione una asignación o vacante.", parent=self
            )
            return
        datos = seleccionado["datos"]
        actividad = next(
            (a for a in self.actividades if a["id"] == datos["actividad_id"]),
            None,
        )
        if actividad is None:
            return
        excluir = datos.get("id") if seleccionado["tipo"] == "ASIGNACION" else None
        disponibles = self.controlador.candidatos_disponibles_para_slot(
            actividad,
            self.candidatos,
            self.asignaciones,
            excluir_asignacion_id=excluir,
        )
        AsignacionManualForm(
            self,
            actividad=f"{actividad['codigo']} - {actividad['nombre']}",
            cargo=datos["cargo_requerido"],
            candidatos=disponibles,
            candidato_actual=datos.get("dni"),
            al_guardar=lambda candidato: self._aplicar_asignacion_manual(
                seleccionado, candidato
            ),
        )

    def _aplicar_asignacion_manual(self, seleccionado, candidato):
        datos = seleccionado["datos"]
        if seleccionado["tipo"] == "ASIGNACION":
            self.asignaciones = [a for a in self.asignaciones if a["id"] != datos["id"]]
        else:
            self.vacantes = [v for v in self.vacantes if v["id"] != datos["id"]]

        actividad = next(
            (a for a in self.actividades if a["id"] == datos["actividad_id"]),
            None,
        )
        requerimiento = None
        if actividad is not None:
            requerimiento = next(
                (
                    r for r in actividad.get("requerimientos", [])
                    if r["id"] == datos["requerimiento_id"]
                ),
                None,
            )
        if actividad is None or requerimiento is None:
            messagebox.showerror(
                "Asignación manual",
                "No se encontró la actividad o el requerimiento seleccionado.",
                parent=self,
            )
            return

        evaluacion = self.controlador.evaluar_candidato_para_asignacion(
            candidato,
            actividad,
            requerimiento,
            asignaciones=self.asignaciones,
        )

        asignacion = {
            "id": self.controlador.nuevo_id("ASI"),
            "slot_id": datos.get("slot_id"),
            "actividad_id": datos["actividad_id"],
            "actividad_codigo": datos["actividad_codigo"],
            "actividad_nombre": datos["actividad_nombre"],
            "fecha_inicio": datos["fecha_inicio"],
            "fecha_fin": datos["fecha_fin"],
            "turno": datos["turno"],
            "requerimiento_id": datos["requerimiento_id"],
            "cargo_requerido": datos["cargo_requerido"],
            "especialidad_requerida": datos["especialidad_requerida"],
            "nivel_minimo": datos["nivel_minimo"],
            "dni": candidato["dni"],
            "colaborador": candidato["nombre"],
            "categoria": candidato["categoria"],
            "participaciones": candidato["participaciones"],
            "dias": candidato["dias"],
            "desempeno": candidato["desempeno"],
            "puntaje": evaluacion["compatibilidad"],
            "compatibilidad": evaluacion["compatibilidad"],
            "confianza": evaluacion["confianza"],
            "riesgo": evaluacion["riesgo"],
            "score_operativo": evaluacion["score_operativo"],
            "completitud_datos": evaluacion["completitud_datos"],
            "factores": evaluacion["componentes"],
            "alertas": evaluacion["alertas"],
            "observacion": (
                "Asignación manual realizada por el usuario. | "
                + evaluacion["detalle"]
            ),
            "bloqueado": True,
            "manual": True,
        }
        self.asignaciones.append(asignacion)
        self._reconstruir_resumen_local()
        self._actualizar_resultado()

    def _reconstruir_resumen_local(self):
        self.resumen = self.controlador.construir_resumen(
            self.actividades,
            self.candidatos,
            self.asignaciones,
            self.vacantes,
        )

    # =====================================================
    # BORRADORES Y EXPORTACIÓN
    # =====================================================

    def _plan_actual(self):
        return {
            "nombre_plan": self.txt_nombre_plan.get().strip(),
            "descripcion_plan": self.txt_descripcion_plan.get().strip(),
            "archivo_candidatos": self.archivo_candidatos,
            "actividades": self.actividades,
            "candidatos": self.candidatos,
            "candidatos_observados": self.candidatos_observados,
            "asignaciones": self.asignaciones,
            "vacantes": self.vacantes,
            "resumen": self.resumen,
        }

    def guardar_borrador(self):
        if self._es_central():
            self._guardar_plan_central()
            return
        ruta = filedialog.asksaveasfilename(
            parent=self,
            title="Guardar borrador del plan",
            defaultextension=".json",
            initialfile="plan_cuadrillas.json",
            filetypes=[("Borrador JSON", "*.json")],
        )
        if not ruta:
            return
        try:
            self.controlador.guardar_borrador(ruta, self._plan_actual())
            messagebox.showinfo(
                "Borrador", "El plan fue guardado fuera de la base de datos.", parent=self
            )
        except Exception as error:
            messagebox.showerror("Borrador", str(error), parent=self)

    def abrir_borrador(self):
        if self._es_central():
            self._abrir_selector_central()
            return
        ruta = filedialog.askopenfilename(
            parent=self,
            title="Abrir borrador del plan",
            filetypes=[("Borrador JSON", "*.json")],
        )
        if not ruta:
            return
        try:
            plan = self.controlador.abrir_borrador(ruta)
            self.txt_nombre_plan.delete(0, "end")
            self.txt_nombre_plan.insert(0, plan.get("nombre_plan", ""))
            self.txt_descripcion_plan.delete(0, "end")
            self.txt_descripcion_plan.insert(0, plan.get("descripcion_plan", ""))
            self.archivo_candidatos = plan.get("archivo_candidatos", "")
            self.actividades = plan.get("actividades", [])
            self.candidatos = plan.get("candidatos", [])
            self.candidatos_observados = plan.get("candidatos_observados", [])
            self.asignaciones = plan.get("asignaciones", [])
            self.vacantes = plan.get("vacantes", [])
            self.resumen = plan.get("resumen", {})
            self._actualizar_todo()
            messagebox.showinfo("Borrador", "Borrador abierto correctamente.", parent=self)
        except Exception as error:
            messagebox.showerror("Borrador", str(error), parent=self)

    def exportar_excel(self):
        if not self.asignaciones and not self.vacantes:
            messagebox.showwarning(
                "Exportación", "Primero debe generar una distribución.", parent=self
            )
            return
        nombre = self.txt_nombre_plan.get().strip() or "Plan_Cuadrillas"
        nombre_seguro = "_".join(nombre.split())
        ruta = filedialog.asksaveasfilename(
            parent=self,
            title="Exportar plan de cuadrillas",
            defaultextension=".xlsx",
            initialfile=f"{nombre_seguro}.xlsx",
            filetypes=[("Excel", "*.xlsx")],
        )
        if not ruta:
            return
        try:
            salida = self.reporte.exportar(ruta, self._plan_actual())
            messagebox.showinfo(
                "Exportación", f"Archivo generado correctamente:\n{salida}", parent=self
            )
        except Exception as error:
            messagebox.showerror("Exportación", str(error), parent=self)

    def limpiar_plan(self):
        if not messagebox.askyesno(
            "Confirmar",
            "¿Desea limpiar actividades, candidatos y distribución?",
            parent=self,
        ):
            return
        self.txt_nombre_plan.delete(0, "end")
        self.txt_descripcion_plan.delete(0, "end")
        self.actividades = []
        self.candidatos = []
        self.candidatos_observados = []
        self.asignaciones = []
        self.vacantes = []
        self.resumen = {}
        self.archivo_candidatos = ""
        self.id_plan_central = None
        self.codigo_plan_central = ""
        self.estado_plan_central = "BORRADOR"
        self.version_plan_central = 0
        self._actualizar_todo()
        self._actualizar_estado_plan()

    # =====================================================
    # DESKTOP 4.0 · PERSISTENCIA Y HABILITACIÓN CENTRAL
    # =====================================================

    @staticmethod
    def _es_central():
        return ConnectionConfigService.load().is_central

    def _permite_editar(self):
        if (
            self._es_central()
            and self.id_plan_central
            and self.estado_plan_central in {"APROBADO", "EJECUTADO", "CANCELADO"}
        ):
            messagebox.showwarning(
                "Plan bloqueado",
                f"El plan está en estado {self.estado_plan_central} y no admite cambios.",
                parent=self,
            )
            return False
        return True

    def _actualizar_estado_plan(self):
        if not hasattr(self, "lbl_estado_plan"):
            return
        if not self._es_central():
            self.lbl_estado_plan.configure(text="Plan temporal")
            return
        code = self.codigo_plan_central or "SIN CÓDIGO"
        version = f" · v{self.version_plan_central}" if self.version_plan_central else ""
        self.lbl_estado_plan.configure(
            text=f"Central · {code}{version} · {self.estado_plan_central}"
        )

    def _guardar_plan_central(self):
        if not self._permite_editar():
            return
        name = self.txt_nombre_plan.get().strip()
        if not name:
            messagebox.showwarning(
                "Planificación", "Ingrese el nombre del plan.", parent=self
            )
            return
        if not self.actividades:
            messagebox.showwarning(
                "Planificación", "Registre al menos una actividad.", parent=self
            )
            return
        if not self.codigo_plan_central:
            self.codigo_plan_central = datetime.now().strftime("PLAN-%Y%m%d-%H%M%S")
        state = self._plan_actual()
        payload = {
            "code": self.codigo_plan_central,
            "name": name,
            "observations": self.txt_descripcion_plan.get().strip(),
            "change_note": (
                "Actualización desde Desktop 4.0"
                if self.id_plan_central
                else "Creación desde Desktop 4.0"
            ),
            "snapshot": DesktopPlanAdapter.to_snapshot(state),
        }
        try:
            client = CentralSession.client()
            if self.id_plan_central:
                saved = client.update_plan(self.id_plan_central, payload)
            else:
                saved = client.create_plan(payload)
            self.id_plan_central = int(saved.get("id_plan"))
            self.codigo_plan_central = str(saved.get("code") or "")
            self.estado_plan_central = str(saved.get("status") or "BORRADOR")
            self.version_plan_central = int(saved.get("current_version") or 1)
            self._actualizar_estado_plan()
            messagebox.showinfo(
                "Plan guardado",
                f"El plan quedó registrado en PostgreSQL como "
                f"{self.codigo_plan_central}, versión {self.version_plan_central}.",
                parent=self,
            )
        except Exception as error:
            messagebox.showerror("Guardar plan", str(error), parent=self)

    def _abrir_selector_central(self):
        try:
            plans = CentralSession.client().list_plans()
        except Exception as error:
            messagebox.showerror("Planes guardados", str(error), parent=self)
            return
        if not plans:
            messagebox.showinfo(
                "Planes guardados", "Todavía no existen planes centrales.", parent=self
            )
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title("Abrir plan guardado")
        dialog.geometry("900x520")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        dialog.grid_columnconfigure(0, weight=1)
        dialog.grid_rowconfigure(0, weight=1)
        columns = ("code", "name", "status", "version", "updated")
        table = ttk.Treeview(dialog, columns=columns, show="headings")
        for key, title, width in (
            ("code", "Código", 140),
            ("name", "Plan", 300),
            ("status", "Estado", 110),
            ("version", "Versión", 70),
            ("updated", "Última modificación", 180),
        ):
            table.heading(key, text=title)
            table.column(key, width=width, anchor="w")
        for row in plans:
            table.insert(
                "",
                "end",
                iid=str(row.get("id_plan")),
                values=(
                    row.get("code", ""),
                    row.get("name", ""),
                    row.get("status", ""),
                    row.get("current_version", 0),
                    str(row.get("updated_at", "")).replace("T", " ")[:19],
                ),
            )
        table.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)

        def open_selected():
            selection = table.selection()
            if not selection:
                messagebox.showwarning(
                    "Planes guardados", "Seleccione un plan.", parent=dialog
                )
                return
            dialog.destroy()
            self._cargar_plan_central(int(selection[0]))

        footer = ctk.CTkFrame(dialog)
        footer.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
        ctk.CTkButton(footer, text="Cancelar", command=dialog.destroy).pack(
            side="right", padx=4
        )
        ctk.CTkButton(footer, text="Abrir", command=open_selected).pack(
            side="right", padx=4
        )
        table.bind("<Double-1>", lambda _event: open_selected())

    def _cargar_plan_central(self, plan_id):
        try:
            saved = CentralSession.client().get_plan(plan_id)
            state = DesktopPlanAdapter.from_snapshot(saved.get("snapshot") or {})
            state["nombre_plan"] = saved.get("name") or state.get("nombre_plan", "")
            state["descripcion_plan"] = saved.get("observations") or state.get(
                "descripcion_plan", ""
            )
            self.txt_nombre_plan.delete(0, "end")
            self.txt_nombre_plan.insert(0, state.get("nombre_plan", ""))
            self.txt_descripcion_plan.delete(0, "end")
            self.txt_descripcion_plan.insert(0, state.get("descripcion_plan", ""))
            self.archivo_candidatos = state.get("archivo_candidatos", "")
            self.actividades = state.get("actividades", [])
            self.candidatos = state.get("candidatos", [])
            self.candidatos_observados = state.get("candidatos_observados", [])
            self.asignaciones = state.get("asignaciones", [])
            self.vacantes = state.get("vacantes", [])
            self.resumen = state.get("resumen", {})
            self.id_plan_central = int(saved.get("id_plan"))
            self.codigo_plan_central = str(saved.get("code") or "")
            self.estado_plan_central = str(saved.get("status") or "BORRADOR")
            self.version_plan_central = int(saved.get("current_version") or 0)
            self._actualizar_todo()
            self._actualizar_estado_plan()
            messagebox.showinfo(
                "Plan abierto",
                f"{self.codigo_plan_central} quedó abierto en Desktop 4.0.",
                parent=self,
            )
        except Exception as error:
            messagebox.showerror("Abrir plan", str(error), parent=self)

    def validar_habilitacion(self):
        if not self._es_central():
            messagebox.showwarning(
                "Habilitación",
                "La validación requiere conexión con la API central.",
                parent=self,
            )
            return
        if not self.asignaciones:
            messagebox.showwarning(
                "Habilitación",
                "Primero genere una distribución con personas asignadas.",
                parent=self,
            )
            return
        people = {
            str(person.get("dni") or ""): person for person in self.candidatos
        }
        results = []
        client = CentralSession.client()
        for assignment in self.asignaciones:
            person = people.get(str(assignment.get("dni") or ""), {})
            collaborator_id = (
                assignment.get("id_colaborador")
                or person.get("id_colaborador")
                or person.get("id_collaborator")
            )
            if not collaborator_id:
                results.append(
                    (
                        assignment.get("dni", ""),
                        assignment.get("colaborador", ""),
                        assignment.get("actividad_nombre", ""),
                        "OBSERVADO",
                        "El candidato no tiene identificador central.",
                    )
                )
                continue
            try:
                response = client.evaluate_eligibility(
                    int(collaborator_id),
                    assignment.get("fecha_inicio") or "",
                    assignment.get("fecha_fin") or "",
                )
                detail = " · ".join(
                    [
                        *(response.get("blocking_reasons") or []),
                        *(response.get("warnings") or []),
                    ]
                )
                results.append(
                    (
                        response.get("dni", ""),
                        response.get("collaborator", ""),
                        assignment.get("actividad_nombre", ""),
                        response.get("classification", ""),
                        detail or "Sin observaciones.",
                    )
                )
            except Exception as error:
                results.append(
                    (
                        assignment.get("dni", ""),
                        assignment.get("colaborador", ""),
                        assignment.get("actividad_nombre", ""),
                        "ERROR",
                        str(error),
                    )
                )
        dialog = ctk.CTkToplevel(self)
        dialog.title("Validación de habilitación")
        dialog.geometry("1180x620")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        dialog.grid_columnconfigure(0, weight=1)
        dialog.grid_rowconfigure(0, weight=1)
        columns = ("dni", "person", "activity", "result", "detail")
        table = ttk.Treeview(dialog, columns=columns, show="headings")
        for key, title, width in (
            ("dni", "DNI", 90),
            ("person", "Colaborador", 230),
            ("activity", "Actividad", 230),
            ("result", "Resultado", 210),
            ("detail", "Observaciones", 390),
        ):
            table.heading(key, text=title)
            table.column(key, width=width, anchor="w")
        for row in results:
            table.insert("", "end", values=row)
        table.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        ctk.CTkButton(dialog, text="Cerrar", command=dialog.destroy).grid(
            row=1, column=0, pady=(0, 12)
        )

    # =====================================================
    # ACTUALIZACIÓN DE TABLAS Y KPI
    # =====================================================

    def _invalidar_distribucion(self):
        self.asignaciones = []
        self.vacantes = []
        self.resumen = {}
        self._actualizar_resultado()

    def _actualizar_todo(self):
        self._actualizar_actividades()
        self._actualizar_candidatos()
        self._actualizar_resultado()

    def _actualizar_actividades(self):
        for item in self.tabla_actividades.get_children():
            self.tabla_actividades.delete(item)
        for actividad in self.actividades:
            requeridos = sum(r["cantidad"] for r in actividad.get("requerimientos", []))
            self.tabla_actividades.insert(
                "",
                "end",
                iid=actividad["id"],
                values=(
                    actividad["codigo"], actividad["nombre"],
                    actividad["fecha_inicio"], actividad["fecha_fin"],
                    actividad["turno"], actividad["criticidad"], requeridos,
                    actividad.get("cliente", ""), actividad.get("unidad", ""),
                ),
            )
        self.id_actividad = None
        self._actualizar_requerimientos()

    def _actualizar_requerimientos(self):
        for item in self.tabla_requerimientos.get_children():
            self.tabla_requerimientos.delete(item)
        actividad = self._actividad_seleccionada()
        if not actividad:
            return
        for req in actividad.get("requerimientos", []):
            nivel = "LÍDER" if req.get("nivel_minimo") == "LIDER" else (
                req.get("nivel_minimo") or "SIN MÍNIMO"
            )
            self.tabla_requerimientos.insert(
                "",
                "end",
                values=(req["cargo"], req["especialidad"], req["cantidad"], nivel),
            )

    def _actualizar_candidatos(self):
        for item in self.tabla_candidatos.get_children():
            self.tabla_candidatos.delete(item)
        for c in self.candidatos:
            self.tabla_candidatos.insert(
                "",
                "end",
                iid=c["id"],
                values=(
                    c["dni"], c["nombre"],
                    "LÍDER" if c["categoria"] == "LIDER" else c["categoria"],
                    c["fuente_categoria"], c.get("cargo_excel", ""),
                    c.get("especialidad_excel", ""), c["participaciones"],
                    c["dias"], c["desempeno"], c.get("score_operativo", 0),
                    c.get("confianza_datos", 0), c.get("completitud_datos", 0),
                    c["estado_bd"],
                ),
            )
        total = len(self.candidatos)
        encontrados = sum(1 for c in self.candidatos if c.get("encontrado"))
        lider_t1 = sum(1 for c in self.candidatos if c.get("categoria") in {"LIDER", "T1"})
        self.kpi_candidatos["total"].configure(text=str(total))
        self.kpi_candidatos["encontrados"].configure(text=str(encontrados))
        self.kpi_candidatos["no_encontrados"].configure(text=str(total - encontrados))
        self.kpi_candidatos["lider_t1"].configure(text=str(lider_t1))
        self.kpi_candidatos["observados"].configure(
            text=str(len(self.candidatos_observados))
        )
        texto = self.archivo_candidatos or "No se ha cargado una bolsa de candidatos."
        self.lbl_archivo.configure(text=texto)

    def _actualizar_resultado(self):
        for item in self.tabla_resultado.get_children():
            self.tabla_resultado.delete(item)
        self.mapa_resultados = {}
        for a in self.asignaciones:
            iid = a["id"]
            tags = []
            if a.get("bloqueado"):
                tags.append("bloqueada")
            if a.get("riesgo") == "ALTO":
                tags.append("riesgo_alto")
            elif a.get("riesgo") == "MEDIO":
                tags.append("riesgo_medio")
            self.tabla_resultado.insert(
                "",
                "end",
                iid=iid,
                tags=tuple(tags),
                values=(
                    "ASIGNADO",
                    f"{a['actividad_codigo']} - {a['actividad_nombre']}",
                    f"{a['fecha_inicio']} a {a['fecha_fin']}",
                    a["turno"], a["cargo_requerido"],
                    "LÍDER" if a.get("nivel_minimo") == "LIDER" else a.get("nivel_minimo", ""),
                    a["dni"], a["colaborador"],
                    "LÍDER" if a["categoria"] == "LIDER" else a["categoria"],
                    a["participaciones"], a["desempeno"],
                    a.get("compatibilidad", a.get("puntaje", 0)),
                    a.get("confianza", 0), a.get("riesgo", ""),
                    "SÍ" if a.get("bloqueado") else "NO", a.get("observacion", ""),
                ),
            )
            self.mapa_resultados[iid] = {"tipo": "ASIGNACION", "datos": a}
        for v in self.vacantes:
            iid = v["id"]
            self.tabla_resultado.insert(
                "",
                "end",
                iid=iid,
                tags=("vacante",),
                values=(
                    "VACANTE",
                    f"{v['actividad_codigo']} - {v['actividad_nombre']}",
                    f"{v['fecha_inicio']} a {v['fecha_fin']}",
                    v["turno"], v["cargo_requerido"],
                    "LÍDER" if v.get("nivel_minimo") == "LIDER" else v.get("nivel_minimo", ""),
                    "", "VACANTE", "", "", "", "", "", "", "", v.get("motivo", ""),
                ),
            )
            self.mapa_resultados[iid] = {"tipo": "VACANTE", "datos": v}
        r = self.resumen or {}
        self.kpi_resultado["actividades"].configure(
            text=str(r.get("total_actividades", len(self.actividades)))
        )
        self.kpi_resultado["requeridos"].configure(
            text=str(r.get("total_requeridos", 0))
        )
        self.kpi_resultado["asignados"].configure(text=str(len(self.asignaciones)))
        self.kpi_resultado["vacantes"].configure(text=str(len(self.vacantes)))
        self.kpi_resultado["no_asignados"].configure(
            text=str(r.get("candidatos_no_asignados", 0))
        )
        self.id_resultado = None
