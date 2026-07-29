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

from controllers.especialidades import (
    ControllerEspecialidades,
)

from views.components.especialidad_form import (
    EspecialidadForm,
)


class EspecialidadesView(ctk.CTkFrame):

    def __init__(
        self,
        master,
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
            corner_radius=0,
        )

        self.controlador = ControllerEspecialidades()

        self.id_especialidad = None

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

        self.cargar_especialidades()

    # =====================================================
    # ESTILO DEL TREEVIEW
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

            "Especialidad.Treeview",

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

            "Especialidad.Treeview.Heading",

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

            "Especialidad.Treeview",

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

            text="Gestión de Especialidades",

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
                "de especialidades."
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
                "Buscar por código, nombre o descripción..."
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

            lambda event: self.buscar_especialidades(),

        )

        ctk.CTkButton(

            barra,

            text="Buscar",

            width=90,

            command=self.buscar_especialidades,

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

            text="Nueva Especialidad",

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

            "codigo",

            "nombre",

            "descripcion",

            "estado",

        )

        self.tabla = ttk.Treeview(

            contenedor,

            columns=columnas,

            show="headings",

            style="Especialidad.Treeview",

        )

        encabezados = {

            "id": "ID",

            "codigo": "Código",

            "nombre": "Especialidad",

            "descripcion": "Descripción",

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

            "codigo",

            width=120,

            anchor="center",

        )

        self.tabla.column(

            "nombre",

            width=240,

        )

        self.tabla.column(

            "descripcion",

            width=420,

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
    # CARGAR ESPECIALIDADES
    # =====================================================

    def cargar_especialidades(self):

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

        self.id_especialidad = None

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar_especialidades(self):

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

        self.cargar_especialidades()

    # =====================================================
    # SELECCIONAR
    # =====================================================

    def _seleccionar(
        self,
        event=None,
    ):

        seleccion = self.tabla.selection()

        if not seleccion:

            self.id_especialidad = None

            return

        valores = self.tabla.item(

            seleccion[0]

        )["values"]

        self.id_especialidad = valores[0]

    # =====================================================
    # NUEVO
    # =====================================================

    def nuevo(self):

        EspecialidadForm(

            self,

            controlador=self.controlador,

            al_guardar=self.cargar_especialidades,

        )

    # =====================================================
    # EDITAR
    # =====================================================

    def editar(self):

        if self.id_especialidad is None:

            messagebox.showwarning(

                "Especialidades",

                "Seleccione una especialidad.",

                parent=self,

            )

            return

        especialidad = self.controlador.obtener_por_id(

            self.id_especialidad

        )

        if especialidad is None:

            messagebox.showerror(

                "Especialidades",

                "No se encontró el registro.",

                parent=self,

            )

            self.cargar_especialidades()

            return

        EspecialidadForm(

            self,

            controlador=self.controlador,

            especialidad=especialidad,

            al_guardar=self.cargar_especialidades,

        )

    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar(self):

        if self.id_especialidad is None:

            messagebox.showwarning(

                "Especialidades",

                "Seleccione una especialidad.",

                parent=self,

            )

            return

        respuesta = messagebox.askyesno(

            "Confirmar",

            "¿Desea desactivar la especialidad seleccionada?",

            parent=self,

        )

        if not respuesta:

            return

        try:

            self.controlador.eliminar(

                self.id_especialidad

            )

            messagebox.showinfo(

                "Especialidades",

                "Especialidad desactivada correctamente.",

                parent=self,

            )

            self.cargar_especialidades()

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

        self.cargar_especialidades()

    # =====================================================
    # DESTROY
    # =====================================================

    def destroy(self):

        try:

            self.tabla.unbind(

                "<<TreeviewSelect>>"

            )

        except Exception:

            pass

        super().destroy()