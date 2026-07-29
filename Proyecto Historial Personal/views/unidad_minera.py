import customtkinter as ctk

from tkinter import ttk
from tkinter import messagebox

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_TEXTO,
)

from assets.estilos import (
    FUENTE_TITULO_VISTA,
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    PADDING_GENERAL,
    RADIO_PANEL,
)

from controllers.unidad_minera import (
    ControllerUnidadMinera,
)

from views.components.unidad_form import (
    UnidadForm,
)


class UnidadMineraView(ctk.CTkFrame):

    def __init__(
        self,
        master,
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
            corner_radius=0,
        )

        self.controlador = ControllerUnidadMinera()

        self.id_unidad = None

        self.grid_columnconfigure(
            0,
            weight=1,
        )

        self.grid_rowconfigure(
            2,
            weight=1,
        )

        self._configurar_estilo()

        self._crear_encabezado()

        self._crear_barra_acciones()

        self._crear_tabla()

        self._crear_estado()

        self.cargar_unidades()

    # =====================================================
    # ESTILO TABLA
    # =====================================================

    def _configurar_estilo(self):

        estilo = ttk.Style()

        try:

            estilo.theme_use("clam")

        except Exception:

            pass

        estilo.configure(

            "Unidad.Treeview",

            background=BLANCO,

            foreground="#263238",

            rowheight=34,

            fieldbackground=BLANCO,

            borderwidth=0,

            font=("Arial", 11),

        )

        estilo.configure(

            "Unidad.Treeview.Heading",

            background=AZUL_PRINCIPAL,

            foreground=BLANCO,

            relief="flat",

            font=(

                "Arial",

                11,

                "bold",

            ),

        )

        estilo.map(

            "Unidad.Treeview",

            background=[

                (

                    "selected",

                    AZUL_SECUNDARIO,

                )

            ],

            foreground=[

                (

                    "selected",

                    BLANCO,

                )

            ],

        )

    # =====================================================
    # ENCABEZADO
    # =====================================================

    def _crear_encabezado(self):

        encabezado = ctk.CTkFrame(

            self,

            fg_color="transparent",

        )

        encabezado.grid(

            row=0,

            column=0,

            sticky="ew",

            padx=PADDING_GENERAL,

            pady=(20, 10),

        )

        encabezado.grid_columnconfigure(

            0,

            weight=1,

        )

        titulo = ctk.CTkLabel(

            encabezado,

            text="Gestión de Unidades Mineras",

            font=FUENTE_TITULO_VISTA,

            anchor="w",

        )

        titulo.grid(

            row=0,

            column=0,

            sticky="ew",

        )

        subtitulo = ctk.CTkLabel(

            encabezado,

            text=(
                "Administración del catálogo de "
                "unidades mineras."
            ),

            font=FUENTE_SUBTITULO,

            text_color=GRIS_TEXTO,

            anchor="w",

        )

        subtitulo.grid(

            row=1,

            column=0,

            sticky="ew",

            pady=(4, 0),

        )

    # =====================================================
    # BARRA DE ACCIONES
    # =====================================================

    def _crear_barra_acciones(self):

        barra = ctk.CTkFrame(

            self,

            fg_color=FONDO_PANEL,

            corner_radius=RADIO_PANEL,

        )

        barra.grid(

            row=1,

            column=0,

            sticky="ew",

            padx=PADDING_GENERAL,

            pady=(0, 10),

        )

        barra.grid_columnconfigure(

            0,

            weight=1,

        )

        self.txt_busqueda = ctk.CTkEntry(

            barra,

            placeholder_text=(
                "Buscar por código, unidad, "
                "departamento, provincia..."
            ),

            width=420,

        )

        self.txt_busqueda.grid(

            row=0,

            column=0,

            padx=(15, 8),

            pady=15,

            sticky="ew",

        )

        self.txt_busqueda.bind(

            "<Return>",

            lambda event: self.buscar_unidades(),

        )

        boton_buscar = ctk.CTkButton(

            barra,

            text="Buscar",

            width=90,

            command=self.buscar_unidades,

        )

        boton_buscar.grid(

            row=0,

            column=1,

            padx=(0, 8),

        )

        boton_limpiar = ctk.CTkButton(

            barra,

            text="Limpiar",

            width=90,

            fg_color=AZUL_SECUNDARIO,

            command=self.limpiar_busqueda,

        )

        boton_limpiar.grid(

            row=0,

            column=2,

            padx=(0, 20),

        )

        boton_nuevo = ctk.CTkButton(

            barra,

            text="Nueva Unidad",

            width=120,

            command=self.nueva_unidad,

        )

        boton_nuevo.grid(

            row=0,

            column=3,

            padx=(0, 8),

        )

        boton_editar = ctk.CTkButton(

            barra,

            text="Editar",

            width=90,

            fg_color=AZUL_SECUNDARIO,

            command=self.editar_unidad,

        )

        boton_editar.grid(

            row=0,

            column=4,

            padx=(0, 8),

        )

        boton_eliminar = ctk.CTkButton(

            barra,

            text="Desactivar",

            width=110,

            fg_color="#C62828",

            hover_color="#B71C1C",

            command=self.eliminar_unidad,

        )

        boton_eliminar.grid(

            row=0,

            column=5,

            padx=(0, 15),

        )

    # =====================================================
    # TABLA
    # =====================================================

    def _crear_tabla(self):

        contenedor = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
        )

        contenedor.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=PADDING_GENERAL,
            pady=(0, 10),
        )

        contenedor.grid_rowconfigure(
            0,
            weight=1,
        )

        contenedor.grid_columnconfigure(
            0,
            weight=1,
        )

        columnas = (
            "id",
            "cliente",
            "codigo",
            "unidad",
            "departamento",
            "provincia",
            "distrito",
            "estado",
        )

        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            style="Unidad.Treeview",
        )

        self.tabla.heading(
            "id",
            text="ID",
        )

        self.tabla.heading(
            "cliente",
            text="Cliente",
        )

        self.tabla.heading(
            "codigo",
            text="Código",
        )

        self.tabla.heading(
            "unidad",
            text="Unidad Minera",
        )

        self.tabla.heading(
            "departamento",
            text="Departamento",
        )

        self.tabla.heading(
            "provincia",
            text="Provincia",
        )

        self.tabla.heading(
            "distrito",
            text="Distrito",
        )

        self.tabla.heading(
            "estado",
            text="Estado",
        )

        self.tabla.column(
            "id",
            width=60,
            anchor="center",
        )

        self.tabla.column(
            "cliente",
            width=160,
        )

        self.tabla.column(
            "codigo",
            width=100,
            anchor="center",
        )

        self.tabla.column(
            "unidad",
            width=220,
        )

        self.tabla.column(
            "departamento",
            width=150,
        )

        self.tabla.column(
            "provincia",
            width=150,
        )

        self.tabla.column(
            "distrito",
            width=150,
        )

        self.tabla.column(
            "estado",
            width=90,
            anchor="center",
        )

        scroll_vertical = ttk.Scrollbar(
            contenedor,
            orient="vertical",
            command=self.tabla.yview,
        )

        scroll_horizontal = ttk.Scrollbar(
            contenedor,
            orient="horizontal",
            command=self.tabla.xview,
        )

        self.tabla.configure(
            yscrollcommand=scroll_vertical.set,
            xscrollcommand=scroll_horizontal.set,
        )

        self.tabla.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        scroll_vertical.grid(
            row=0,
            column=1,
            sticky="ns",
        )

        scroll_horizontal.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        self.tabla.bind(
            "<<TreeviewSelect>>",
            self._seleccionar_unidad,
        )

        self.tabla.bind(
            "<Double-1>",
            lambda event: self.editar_unidad(),
        )

    # =====================================================
    # BARRA DE ESTADO
    # =====================================================

    def _crear_estado(self):

        frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        frame.grid(
            row=3,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(0, PADDING_GENERAL),
        )

        frame.grid_columnconfigure(
            0,
            weight=1,
        )

        self.lbl_estado = ctk.CTkLabel(
            frame,
            text="0 registros",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )

        self.lbl_estado.grid(
            row=0,
            column=0,
            sticky="w",
        )

    # =====================================================
    # CARGAR INFORMACIÓN
    # =====================================================

    def cargar_unidades(self):

        try:

            registros = self.controlador.listar()

            self._llenar_tabla(
                registros
            )

        except Exception as error:

            messagebox.showerror(
                "Error",
                (
                    "No fue posible cargar las "
                    "Unidades Mineras.\n\n"
                    f"{error}"
                ),
            )

    # =====================================================
    # LLENAR TABLA
    # =====================================================

    def _llenar_tabla(
        self,
        registros,
    ):

        for item in self.tabla.get_children():

            self.tabla.delete(item)

        for fila in registros:

            self.tabla.insert(
                "",
                "end",
                values=fila,
            )

        self.lbl_estado.configure(
            text=f"{len(registros)} registro(s)"
        )

        self.id_unidad = None

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar_unidades(self):

        texto = (
            self.txt_busqueda
            .get()
            .strip()
        )

        try:

            registros = (
                self.controlador.buscar(
                    texto
                )
            )

            self._llenar_tabla(
                registros
            )

        except Exception as error:

            messagebox.showerror(
                "Buscar",
                str(error),
            )

    # =====================================================
    # LIMPIAR
    # =====================================================

    def limpiar_busqueda(self):

        self.txt_busqueda.delete(
            0,
            "end",
        )

        self.cargar_unidades()

    # =====================================================
    # SELECCIÓN
    # =====================================================

    def _seleccionar_unidad(
        self,
        event=None,
    ):

        seleccion = (
            self.tabla.selection()
        )

        if not seleccion:

            self.id_unidad = None

            return

        valores = self.tabla.item(
            seleccion[0],
            "values",
        )

        self.id_unidad = int(
            valores[0]
        )

    # =====================================================
    # NUEVO
    # =====================================================

    def nueva_unidad(self):

        UnidadForm(

            master=self,

            controlador=self.controlador,

            al_guardar=self.cargar_unidades,

        )

    # =====================================================
    # EDITAR
    # =====================================================

    def editar_unidad(self):

        if self.id_unidad is None:

            messagebox.showwarning(

                "Editar",

                "Seleccione una unidad minera.",

                parent=self,

            )

            return

        try:

            unidad = self.controlador.obtener_por_id(

                self.id_unidad

            )

            UnidadForm(

                master=self,

                controlador=self.controlador,

                unidad=unidad,

                al_guardar=self.cargar_unidades,

            )

        except Exception as error:

            messagebox.showerror(

                "Error",

                str(error),

                parent=self,

            )

    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar_unidad(self):

        if self.id_unidad is None:

            messagebox.showwarning(

                "Eliminar",

                "Seleccione una unidad minera.",

                parent=self,

            )

            return

        confirmar = messagebox.askyesno(

            "Confirmar",

            "¿Desea desactivar la unidad minera seleccionada?",

            parent=self,

        )

        if not confirmar:

            return

        try:

            self.controlador.eliminar(

                self.id_unidad

            )

            messagebox.showinfo(

                "Correcto",

                "Unidad minera desactivada correctamente.",

                parent=self,

            )

            self.cargar_unidades()

        except Exception as error:

            messagebox.showerror(

                "Error",

                str(error),

                parent=self,

            )

    # =====================================================
    # REFRESCAR
    # =====================================================

    def refrescar(self):

        self.id_unidad = None

        self.cargar_unidades()

    # =====================================================
    # UTILIDADES
    # =====================================================

    def obtener_id_seleccionado(self):

        return self.id_unidad

    def limpiar_seleccion(self):

        self.id_unidad = None

        seleccion = self.tabla.selection()

        if seleccion:

            self.tabla.selection_remove(
                seleccion
            )

    def actualizar(self):

        self.limpiar_seleccion()

        self.cargar_unidades()

    def formulario_guardado(self):

        self.actualizar()

    def recargar(self):

        self.actualizar()

    # =====================================================
    # EVENTOS
    # =====================================================

    def on_show(self):

        self.actualizar()

    def on_hide(self):

        self.limpiar_seleccion()

    # =====================================================
    # DESTRUCTOR
    # =====================================================

    def destroy(self):

        try:

            self.tabla.unbind(
                "<<TreeviewSelect>>"
            )

            self.tabla.unbind(
                "<Double-1>"
            )

        except Exception:

            pass

        super().destroy()