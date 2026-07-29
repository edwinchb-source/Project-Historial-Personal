import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_TEXTO,
    ROJO_ALERTA,
)
from assets.estilos import (
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    FUENTE_TITULO_VISTA,
    PADDING_GENERAL,
    RADIO_PANEL,
)
from controllers.catalogo_tecnico import ControllerCatalogoTecnico
from reports.catalogo_tecnico_excel import CatalogoTecnicoExcel
from views.components.equipo_form import EquipoForm
from views.components.actividad_tecnica_form import ActividadTecnicaForm


class CatalogoTecnicoView(ctk.CTkFrame):
    """Administración de equipos y actividades técnicas corporativas."""

    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL, corner_radius=0)
        self.controlador = ControllerCatalogoTecnico()
        self.id_equipo = None
        self.id_actividad = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._configurar_estilo()
        self._crear_encabezado()
        self._crear_resumen()
        self._crear_tabs()
        self.refrescar_todo()

    def _configurar_estilo(self):
        estilo = ttk.Style()
        try:
            estilo.theme_use("clam")
        except Exception:
            pass
        estilo.configure(
            "Catalogo.Treeview",
            background=BLANCO,
            foreground="#263238",
            fieldbackground=BLANCO,
            rowheight=32,
            borderwidth=0,
            font=("Arial", 10),
        )
        estilo.configure(
            "Catalogo.Treeview.Heading",
            background=AZUL_PRINCIPAL,
            foreground=BLANCO,
            font=("Arial", 10, "bold"),
            relief="flat",
        )
        estilo.map(
            "Catalogo.Treeview",
            background=[("selected", AZUL_SECUNDARIO)],
            foreground=[("selected", BLANCO)],
        )

    def _crear_encabezado(self):
        encabezado = ctk.CTkFrame(self, fg_color="transparent")
        encabezado.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(18, 10),
        )
        encabezado.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            encabezado,
            text="Catálogo Técnico Corporativo",
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            encabezado,
            text=(
                "Estandariza equipos y actividades para enriquecer experiencias, "
                "consultas, ranking y planificación de cuadrillas."
            ),
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

        ctk.CTkButton(
            encabezado,
            text="Exportar Excel",
            width=125,
            command=self.exportar_excel,
        ).grid(row=0, column=1, rowspan=2, padx=(12, 0), sticky="e")

    def _crear_resumen(self):
        resumen = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        resumen.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(0, 10),
        )
        resumen.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.lbl_total_equipos = self._tarjeta_resumen(resumen, 0, "Equipos", "0")
        self.lbl_equipos_activos = self._tarjeta_resumen(resumen, 1, "Equipos activos", "0")
        self.lbl_total_actividades = self._tarjeta_resumen(resumen, 2, "Actividades", "0")
        self.lbl_actividades_activas = self._tarjeta_resumen(resumen, 3, "Actividades activas", "0")

    @staticmethod
    def _tarjeta_resumen(master, columna, titulo, valor):
        marco = ctk.CTkFrame(master, fg_color="transparent")
        marco.grid(row=0, column=columna, sticky="ew", padx=10, pady=10)
        ctk.CTkLabel(marco, text=titulo, font=FUENTE_TEXTO, text_color=GRIS_TEXTO).pack()
        etiqueta = ctk.CTkLabel(marco, text=valor, font=("Arial", 24, "bold"))
        etiqueta.pack(pady=(2, 0))
        return etiqueta

    def _crear_tabs(self):
        self.tabs = ctk.CTkTabview(self, fg_color=FONDO_PANEL, corner_radius=RADIO_PANEL)
        self.tabs.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=PADDING_GENERAL,
            pady=(0, PADDING_GENERAL),
        )
        tab_equipos = self.tabs.add("Equipos")
        tab_actividades = self.tabs.add("Actividades técnicas")
        self._crear_tab_equipos(tab_equipos)
        self._crear_tab_actividades(tab_actividades)

    def _crear_tab_equipos(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        barra = ctk.CTkFrame(tab, fg_color="transparent")
        barra.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 10))
        barra.grid_columnconfigure(0, weight=1)

        self.txt_buscar_equipo = ctk.CTkEntry(
            barra,
            placeholder_text="Buscar por código, equipo, tipo, fabricante o modelo...",
        )
        self.txt_buscar_equipo.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.txt_buscar_equipo.bind("<Return>", lambda _e: self.buscar_equipos())

        ctk.CTkButton(barra, text="Buscar", width=85, command=self.buscar_equipos).grid(
            row=0, column=1, padx=4
        )
        ctk.CTkButton(
            barra,
            text="Refrescar",
            width=90,
            fg_color=AZUL_SECUNDARIO,
            command=self.cargar_equipos,
        ).grid(row=0, column=2, padx=4)
        ctk.CTkButton(barra, text="Nuevo equipo", width=115, command=self.nuevo_equipo).grid(
            row=0, column=3, padx=(12, 4)
        )
        ctk.CTkButton(barra, text="Editar", width=80, command=self.editar_equipo).grid(
            row=0, column=4, padx=4
        )
        ctk.CTkButton(
            barra,
            text="Activar / desactivar",
            width=135,
            fg_color=ROJO_ALERTA,
            command=self.cambiar_estado_equipo,
        ).grid(row=0, column=5, padx=(4, 0))

        columnas = ("id", "codigo", "nombre", "tipo", "fabricante", "modelo", "descripcion", "estado")
        encabezados = {
            "id": "ID",
            "codigo": "Código",
            "nombre": "Equipo",
            "tipo": "Tipo",
            "fabricante": "Fabricante",
            "modelo": "Modelo",
            "descripcion": "Descripción",
            "estado": "Estado",
        }
        anchos = {"id": 50, "codigo": 105, "nombre": 220, "tipo": 150, "fabricante": 120, "modelo": 110, "descripcion": 260, "estado": 80}
        self.tabla_equipos = self._crear_tree(tab, 1, columnas, encabezados, anchos)
        self.tabla_equipos.bind("<<TreeviewSelect>>", self._seleccionar_equipo)
        self.tabla_equipos.bind("<Double-1>", lambda _e: self.editar_equipo())

        self.lbl_estado_equipos = ctk.CTkLabel(tab, text="0 equipo(s)", text_color=GRIS_TEXTO)
        self.lbl_estado_equipos.grid(row=2, column=0, sticky="w", padx=8, pady=(4, 8))

    def _crear_tab_actividades(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        barra = ctk.CTkFrame(tab, fg_color="transparent")
        barra.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 10))
        barra.grid_columnconfigure(0, weight=1)

        self.txt_buscar_actividad = ctk.CTkEntry(
            barra,
            placeholder_text="Buscar por código, actividad, tipo, criticidad o descripción...",
        )
        self.txt_buscar_actividad.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.txt_buscar_actividad.bind("<Return>", lambda _e: self.buscar_actividades())

        ctk.CTkButton(barra, text="Buscar", width=85, command=self.buscar_actividades).grid(
            row=0, column=1, padx=4
        )
        ctk.CTkButton(
            barra,
            text="Refrescar",
            width=90,
            fg_color=AZUL_SECUNDARIO,
            command=self.cargar_actividades,
        ).grid(row=0, column=2, padx=4)
        ctk.CTkButton(
            barra,
            text="Nueva actividad",
            width=120,
            command=self.nueva_actividad,
        ).grid(row=0, column=3, padx=(12, 4))
        ctk.CTkButton(barra, text="Editar", width=80, command=self.editar_actividad).grid(
            row=0, column=4, padx=4
        )
        ctk.CTkButton(
            barra,
            text="Activar / desactivar",
            width=135,
            fg_color=ROJO_ALERTA,
            command=self.cambiar_estado_actividad,
        ).grid(row=0, column=5, padx=(4, 0))

        columnas = ("id", "codigo", "nombre", "tipo", "criticidad", "descripcion", "estado")
        encabezados = {
            "id": "ID",
            "codigo": "Código",
            "nombre": "Actividad técnica",
            "tipo": "Tipo",
            "criticidad": "Criticidad",
            "descripcion": "Descripción",
            "estado": "Estado",
        }
        anchos = {"id": 50, "codigo": 110, "nombre": 250, "tipo": 180, "criticidad": 95, "descripcion": 330, "estado": 80}
        self.tabla_actividades = self._crear_tree(tab, 1, columnas, encabezados, anchos)
        self.tabla_actividades.bind("<<TreeviewSelect>>", self._seleccionar_actividad)
        self.tabla_actividades.bind("<Double-1>", lambda _e: self.editar_actividad())

        self.lbl_estado_actividades = ctk.CTkLabel(tab, text="0 actividad(es)", text_color=GRIS_TEXTO)
        self.lbl_estado_actividades.grid(row=2, column=0, sticky="w", padx=8, pady=(4, 8))

    @staticmethod
    def _crear_tree(master, fila, columnas, encabezados, anchos):
        marco = ctk.CTkFrame(master, fg_color=BLANCO, corner_radius=0)
        marco.grid(row=fila, column=0, sticky="nsew", padx=8, pady=0)
        marco.grid_rowconfigure(0, weight=1)
        marco.grid_columnconfigure(0, weight=1)
        tabla = ttk.Treeview(marco, columns=columnas, show="headings", style="Catalogo.Treeview")
        for columna in columnas:
            tabla.heading(columna, text=encabezados[columna])
            tabla.column(
                columna,
                width=anchos[columna],
                minwidth=50,
                anchor="center" if columna in {"id", "estado", "criticidad"} else "w",
                stretch=columna in {"nombre", "descripcion", "tipo"},
            )
        sy = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
        sx = ttk.Scrollbar(marco, orient="horizontal", command=tabla.xview)
        tabla.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        tabla.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        return tabla

    def refrescar_todo(self):
        self.cargar_equipos()
        self.cargar_actividades()

    def cargar_equipos(self):
        try:
            self.txt_buscar_equipo.delete(0, "end")
            self._llenar_equipos(self.controlador.listar_equipos())
        except Exception as error:
            messagebox.showerror("Catálogo técnico", str(error), parent=self)

    def buscar_equipos(self):
        try:
            self._llenar_equipos(
                self.controlador.buscar_equipos(self.txt_buscar_equipo.get())
            )
        except Exception as error:
            messagebox.showerror("Catálogo técnico", str(error), parent=self)

    def _llenar_equipos(self, filas):
        for item in self.tabla_equipos.get_children():
            self.tabla_equipos.delete(item)
        activos = 0
        for fila in filas:
            self.tabla_equipos.insert("", "end", values=fila[:8])
            if str(fila[7]).upper() == "ACTIVO":
                activos += 1
        self.id_equipo = None
        self.lbl_estado_equipos.configure(text=f"{len(filas)} equipo(s)")
        totales = self.controlador.listar_equipos()
        self.lbl_total_equipos.configure(text=str(len(totales)))
        self.lbl_equipos_activos.configure(
            text=str(sum(1 for f in totales if str(f[7]).upper() == "ACTIVO"))
        )

    def cargar_actividades(self):
        try:
            self.txt_buscar_actividad.delete(0, "end")
            self._llenar_actividades(self.controlador.listar_actividades())
        except Exception as error:
            messagebox.showerror("Catálogo técnico", str(error), parent=self)

    def buscar_actividades(self):
        try:
            self._llenar_actividades(
                self.controlador.buscar_actividades(self.txt_buscar_actividad.get())
            )
        except Exception as error:
            messagebox.showerror("Catálogo técnico", str(error), parent=self)

    def _llenar_actividades(self, filas):
        for item in self.tabla_actividades.get_children():
            self.tabla_actividades.delete(item)
        for fila in filas:
            self.tabla_actividades.insert("", "end", values=fila[:7])
        self.id_actividad = None
        self.lbl_estado_actividades.configure(text=f"{len(filas)} actividad(es)")
        totales = self.controlador.listar_actividades()
        self.lbl_total_actividades.configure(text=str(len(totales)))
        self.lbl_actividades_activas.configure(
            text=str(sum(1 for f in totales if str(f[6]).upper() == "ACTIVO"))
        )

    def _seleccionar_equipo(self, _event=None):
        seleccion = self.tabla_equipos.selection()
        self.id_equipo = self.tabla_equipos.item(seleccion[0])["values"][0] if seleccion else None

    def _seleccionar_actividad(self, _event=None):
        seleccion = self.tabla_actividades.selection()
        self.id_actividad = self.tabla_actividades.item(seleccion[0])["values"][0] if seleccion else None

    def nuevo_equipo(self):
        EquipoForm(self, self.controlador, al_guardar=self.cargar_equipos)

    def editar_equipo(self):
        if not self.id_equipo:
            messagebox.showwarning("Catálogo técnico", "Seleccione un equipo.", parent=self)
            return
        try:
            equipo = self.controlador.obtener_equipo(self.id_equipo)
            EquipoForm(self, self.controlador, equipo=equipo, al_guardar=self.cargar_equipos)
        except Exception as error:
            messagebox.showerror("Catálogo técnico", str(error), parent=self)

    def cambiar_estado_equipo(self):
        if not self.id_equipo:
            messagebox.showwarning("Catálogo técnico", "Seleccione un equipo.", parent=self)
            return
        try:
            equipo = self.controlador.obtener_equipo(self.id_equipo)
            nuevo = "INACTIVO" if str(equipo[7]).upper() == "ACTIVO" else "ACTIVO"
            if messagebox.askyesno(
                "Confirmar estado",
                f"¿Desea cambiar el equipo '{equipo[2]}' a {nuevo}?",
                parent=self,
            ):
                self.controlador.cambiar_estado_equipo(self.id_equipo, nuevo)
                self.cargar_equipos()
        except Exception as error:
            messagebox.showerror("Catálogo técnico", str(error), parent=self)

    def nueva_actividad(self):
        ActividadTecnicaForm(self, self.controlador, al_guardar=self.cargar_actividades)

    def editar_actividad(self):
        if not self.id_actividad:
            messagebox.showwarning("Catálogo técnico", "Seleccione una actividad técnica.", parent=self)
            return
        try:
            actividad = self.controlador.obtener_actividad(self.id_actividad)
            ActividadTecnicaForm(
                self,
                self.controlador,
                actividad=actividad,
                al_guardar=self.cargar_actividades,
            )
        except Exception as error:
            messagebox.showerror("Catálogo técnico", str(error), parent=self)

    def cambiar_estado_actividad(self):
        if not self.id_actividad:
            messagebox.showwarning("Catálogo técnico", "Seleccione una actividad técnica.", parent=self)
            return
        try:
            actividad = self.controlador.obtener_actividad(self.id_actividad)
            nuevo = "INACTIVO" if str(actividad[6]).upper() == "ACTIVO" else "ACTIVO"
            if messagebox.askyesno(
                "Confirmar estado",
                f"¿Desea cambiar la actividad '{actividad[2]}' a {nuevo}?",
                parent=self,
            ):
                self.controlador.cambiar_estado_actividad(self.id_actividad, nuevo)
                self.cargar_actividades()
        except Exception as error:
            messagebox.showerror("Catálogo técnico", str(error), parent=self)

    def exportar_excel(self):
        try:
            ruta = filedialog.asksaveasfilename(
                parent=self,
                title="Guardar catálogo técnico",
                defaultextension=".xlsx",
                filetypes=[("Excel", "*.xlsx")],
                initialfile="Catalogo_Tecnico_MAININ.xlsx",
            )
            if not ruta:
                return
            archivo = CatalogoTecnicoExcel.generar(
                self.controlador.listar_equipos(),
                self.controlador.listar_actividades(),
                ruta,
            )
            messagebox.showinfo(
                "Catálogo técnico",
                f"Archivo generado correctamente:\n\n{archivo}",
                parent=self,
            )
        except Exception as error:
            messagebox.showerror("Catálogo técnico", str(error), parent=self)
