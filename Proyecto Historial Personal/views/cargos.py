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

from controllers.cargos import (
    ControllerCargos,
)

from views.components.cargo_form import (
    CargoForm,
)


class CargosView(ctk.CTkFrame):

    def __init__(
        self,
        master,
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
            corner_radius=0,
        )

        self.controlador = ControllerCargos()

        self.id_cargo = None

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

        self.cargar_cargos()

    # =====================================================
    # CONFIGURACIÓN DEL TREEVIEW
    # =====================================================

    def _configurar_estilo(self):

        estilo = ttk.Style()

        try:

            estilo.theme_use(
                "clam"
            )

        except Exception:

            pass

        estilo.configure(

            "Cargo.Treeview",

            background=BLANCO,

            foreground="#263238",

            fieldbackground=BLANCO,

            borderwidth=0,

            rowheight=34,

            font=(
                "Arial",
                11,
            ),

        )

        estilo.configure(

            "Cargo.Treeview.Heading",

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

            "Cargo.Treeview",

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

            text="Gestión de Cargos",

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
                "Administración del catálogo "
                "de cargos."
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
                "Buscar por código, cargo, categoría o especialidad..."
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

            lambda event: self.buscar_cargos(),

        )

        ctk.CTkButton(

            barra,

            text="Buscar",

            width=90,

            command=self.buscar_cargos,

        ).grid(

            row=0,

            column=1,

            padx=(0, 8),

        )

        ctk.CTkButton(

            barra,

            text="Limpiar",

            width=90,

            fg_color=AZUL_SECUNDARIO,

            command=self.limpiar_busqueda,

        ).grid(

            row=0,

            column=2,

            padx=(0, 20),

        )

        ctk.CTkButton(

            barra,

            text="Nuevo Cargo",

            width=150,

            command=self.nuevo,

        ).grid(

            row=0,

            column=3,

            padx=(0, 8),

        )

        ctk.CTkButton(

            barra,

            text="Editar",

            width=90,

            fg_color=AZUL_SECUNDARIO,

            command=self.editar,

        ).grid(

            row=0,

            column=4,

            padx=(0, 8),

        )

        ctk.CTkButton(

            barra,

            text="Desactivar",

            width=110,

            fg_color="#C62828",

            hover_color="#B71C1C",

            command=self.eliminar,

        ).grid(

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

            "especialidad",

            "codigo",

            "cargo",

            "categoria",

            "estado",

        )

        self.tabla = ttk.Treeview(

            contenedor,

            columns=columnas,

            show="headings",

            style="Cargo.Treeview",

        )

        encabezados = {

            "id": "ID",

            "especialidad": "Especialidad",

            "codigo": "Código",

            "cargo": "Cargo",

            "categoria": "Categoría",

            "estado": "Estado",

        }

        for columna, titulo in encabezados.items():

            self.tabla.heading(

                columna,

                text=titulo,

            )

        self.tabla.column(

            "id",

            width=60,

            anchor="center",

        )

        self.tabla.column(

            "especialidad",

            width=180,

        )

        self.tabla.column(

            "codigo",

            width=110,

            anchor="center",

        )

        self.tabla.column(

            "cargo",

            width=240,

        )

        self.tabla.column(

            "categoria",

            width=170,

        )

        self.tabla.column(

            "estado",

            width=100,

            anchor="center",

        )

        scroll_y = ttk.Scrollbar(

            contenedor,

            orient="vertical",

            command=self.tabla.yview,

        )

        scroll_x = ttk.Scrollbar(

            contenedor,

            orient="horizontal",

            command=self.tabla.xview,

        )

        self.tabla.configure(

            yscrollcommand=scroll_y.set,

            xscrollcommand=scroll_x.set,

        )

        self.tabla.grid(

            row=0,

            column=0,

            sticky="nsew",

        )

        scroll_y.grid(

            row=0,

            column=1,

            sticky="ns",

        )

        scroll_x.grid(

            row=1,

            column=0,

            sticky="ew",

        )

        self.tabla.bind(

            "<<TreeviewSelect>>",

            self._seleccionar,

        )

        self.tabla.bind(

            "<Double-1>",

            lambda event: self.editar(),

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

            text="0 registro(s)",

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
    # CARGAR CARGOS
    # =====================================================

    def cargar_cargos(self):

        datos = self.controlador.listar()

        self._llenar_tabla(datos)

    # =====================================================
    # LLENAR TABLA
    # =====================================================

    def _llenar_tabla(
        self,
        datos,
    ):

        for item in self.tabla.get_children():

            self.tabla.delete(item)

        total = 0

        for fila in datos:

            self.tabla.insert(

                "",

                "end",

                values=fila,

            )

            total += 1

        self.lbl_estado.configure(

            text=f"{total} registro(s)"

        )

        self.id_cargo = None

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar_cargos(self):

        texto = self.txt_busqueda.get().strip()

        datos = self.controlador.buscar(

            texto

        )

        self._llenar_tabla(datos)

    # =====================================================
    # LIMPIAR
    # =====================================================

    def limpiar_busqueda(self):

        self.txt_busqueda.delete(

            0,

            "end",

        )

        self.cargar_cargos()

    # =====================================================
    # SELECCIONAR
    # =====================================================

    def _seleccionar(
        self,
        event=None,
    ):

        seleccion = self.tabla.selection()

        if not seleccion:

            self.id_cargo = None

            return

        valores = self.tabla.item(

            seleccion[0]

        )["values"]

        self.id_cargo = valores[0]

    # =====================================================
    # NUEVO
    # =====================================================

    def nuevo(self):

        CargoForm(

            self,

            controlador=self.controlador,

            al_guardar=self.cargar_cargos,

        )

    # =====================================================
    # EDITAR
    # =====================================================

    def editar(self):

        if self.id_cargo is None:

            messagebox.showwarning(

                "Cargos",

                "Seleccione un cargo.",

                parent=self,

            )

            return

        cargo = self.controlador.obtener_por_id(

            self.id_cargo

        )

        if cargo is None:

            messagebox.showerror(

                "Cargos",

                "No se encontró el registro.",

                parent=self,

            )

            self.cargar_cargos()

            return

        CargoForm(

            self,

            controlador=self.controlador,

            cargo=cargo,

            al_guardar=self.cargar_cargos,

        )

    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar(self):

        if self.id_cargo is None:

            messagebox.showwarning(

                "Cargos",

                "Seleccione un cargo.",

                parent=self,

            )

            return

        confirmar = messagebox.askyesno(

            "Confirmar",

            "¿Desea desactivar el cargo seleccionado?",

            parent=self,

        )

        if not confirmar:

            return

        try:

            self.controlador.eliminar(

                self.id_cargo

            )

            messagebox.showinfo(

                "Cargos",

                "Cargo desactivado correctamente.",

                parent=self,

            )

            self.cargar_cargos()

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

        self.cargar_cargos()

    # =====================================================
    # DESTRUCTOR
    # =====================================================

    def destroy(self):

        try:

            self.tabla.unbind(

                "<<TreeviewSelect>>"

            )

        except Exception:

            pass

        super().destroy()

