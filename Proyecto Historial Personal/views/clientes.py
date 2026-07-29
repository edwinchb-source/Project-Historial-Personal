import customtkinter as ctk

from tkinter import messagebox
from tkinter import ttk

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_TEXTO,
)

from assets.estilos import (
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    FUENTE_TITULO_VISTA,
    PADDING_GENERAL,
    RADIO_PANEL,
)

from controllers.clientes import ControllerClientes


class ClientesView(ctk.CTkFrame):

    def __init__(
        self,
        master,
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
            corner_radius=0,
        )

        self.controlador = ControllerClientes()

        self.id_cliente_seleccionado = None

        self.variable_busqueda = ctk.StringVar()

        self.grid_columnconfigure(
            0,
            weight=1,
        )

        self.grid_rowconfigure(
            2,
            weight=1,
        )

        self._configurar_estilo_tabla()

        self._crear_encabezado()

        self._crear_barra_acciones()

        self._crear_tabla()

        self._crear_barra_inferior()

        self.cargar_clientes()

    # =====================================================
    # ESTILOS DE LA TABLA
    # =====================================================

    def _configurar_estilo_tabla(self):

        estilo = ttk.Style()

        estilo.theme_use(
            "default"
        )

        estilo.configure(
            "Clientes.Treeview",
            background=FONDO_PANEL,
            foreground="#263238",
            rowheight=34,
            fieldbackground=FONDO_PANEL,
            borderwidth=0,
            font=(
                "Arial",
                11,
            ),
        )

        estilo.configure(
            "Clientes.Treeview.Heading",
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
            "Clientes.Treeview",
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
            pady=(
                PADDING_GENERAL,
                10,
            ),
        )

        encabezado.grid_columnconfigure(
            0,
            weight=1,
        )

        titulo = ctk.CTkLabel(
            encabezado,
            text="Gestión de Clientes",
            font=FUENTE_TITULO_VISTA,
            text_color="#263238",
            anchor="w",
        )

        titulo.grid(
            row=0,
            column=0,
            sticky="ew",
        )

        descripcion = ctk.CTkLabel(
            encabezado,
            text=(
                "Registro, consulta, actualización "
                "y desactivación de clientes."
            ),
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )

        descripcion.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(
                4,
                0,
            ),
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
            pady=(
                0,
                12,
            ),
        )

        barra.grid_columnconfigure(
            0,
            weight=1,
        )

        campo_busqueda = ctk.CTkEntry(
            barra,
            textvariable=self.variable_busqueda,
            placeholder_text=(
                "Buscar por código, nombre, "
                "razón social o RUC"
            ),
            height=38,
            font=FUENTE_TEXTO,
        )

        campo_busqueda.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=12,
            pady=12,
        )

        campo_busqueda.bind(
            "<Return>",
            lambda evento: self.buscar_clientes(),
        )

        boton_buscar = ctk.CTkButton(
            barra,
            text="Buscar",
            command=self.buscar_clientes,
            width=100,
            height=38,
        )

        boton_buscar.grid(
            row=0,
            column=1,
            padx=(
                0,
                8,
            ),
            pady=12,
        )

        boton_limpiar = ctk.CTkButton(
            barra,
            text="Limpiar",
            command=self.limpiar_busqueda,
            width=100,
            height=38,
            fg_color=GRIS_TEXTO,
            hover_color="#3E4C59",
        )

        boton_limpiar.grid(
            row=0,
            column=2,
            padx=(
                0,
                16,
            ),
            pady=12,
        )

        boton_nuevo = ctk.CTkButton(
            barra,
            text="Nuevo cliente",
            command=self.abrir_formulario_nuevo,
            width=125,
            height=38,
            fg_color=AZUL_PRINCIPAL,
        )

        boton_nuevo.grid(
            row=1,
            column=0,
            sticky="w",
            padx=12,
            pady=(
                0,
                12,
            ),
        )

        boton_editar = ctk.CTkButton(
            barra,
            text="Editar",
            command=self.abrir_formulario_editar,
            width=100,
            height=38,
        )

        boton_editar.grid(
            row=1,
            column=1,
            padx=(
                0,
                8,
            ),
            pady=(
                0,
                12,
            ),
        )

        boton_eliminar = ctk.CTkButton(
            barra,
            text="Desactivar",
            command=self.desactivar_cliente,
            width=100,
            height=38,
            fg_color="#C62828",
            hover_color="#A61F1F",
        )

        boton_eliminar.grid(
            row=1,
            column=2,
            padx=(
                0,
                16,
            ),
            pady=(
                0,
                12,
            ),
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
            pady=(
                0,
                12,
            ),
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
            "razon_social",
            "ruc",
            "estado",
            "fecha_creacion",
        )

        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            style="Clientes.Treeview",
            selectmode="browse",
        )

        self.tabla.heading(
            "id",
            text="ID",
        )

        self.tabla.heading(
            "codigo",
            text="Código",
        )

        self.tabla.heading(
            "nombre",
            text="Nombre",
        )

        self.tabla.heading(
            "razon_social",
            text="Razón social",
        )

        self.tabla.heading(
            "ruc",
            text="RUC",
        )

        self.tabla.heading(
            "estado",
            text="Estado",
        )

        self.tabla.heading(
            "fecha_creacion",
            text="Fecha de creación",
        )

        self.tabla.column(
            "id",
            width=60,
            minwidth=50,
            anchor="center",
            stretch=False,
        )

        self.tabla.column(
            "codigo",
            width=110,
            minwidth=90,
            anchor="center",
            stretch=False,
        )

        self.tabla.column(
            "nombre",
            width=190,
            minwidth=150,
            anchor="w",
        )

        self.tabla.column(
            "razon_social",
            width=250,
            minwidth=180,
            anchor="w",
        )

        self.tabla.column(
            "ruc",
            width=125,
            minwidth=110,
            anchor="center",
            stretch=False,
        )

        self.tabla.column(
            "estado",
            width=100,
            minwidth=90,
            anchor="center",
            stretch=False,
        )

        self.tabla.column(
            "fecha_creacion",
            width=160,
            minwidth=140,
            anchor="center",
            stretch=False,
        )

        barra_vertical = ttk.Scrollbar(
            contenedor,
            orient="vertical",
            command=self.tabla.yview,
        )

        barra_horizontal = ttk.Scrollbar(
            contenedor,
            orient="horizontal",
            command=self.tabla.xview,
        )

        self.tabla.configure(
            yscrollcommand=barra_vertical.set,
            xscrollcommand=barra_horizontal.set,
        )

        self.tabla.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=12,
            pady=12,
        )

        barra_vertical.grid(
            row=0,
            column=1,
            sticky="ns",
            pady=12,
        )

        barra_horizontal.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=12,
        )

        self.tabla.bind(
            "<<TreeviewSelect>>",
            self._seleccionar_cliente,
        )

        self.tabla.bind(
            "<Double-1>",
            lambda evento: (
                self.abrir_formulario_editar()
            ),
        )

    # =====================================================
    # BARRA INFERIOR
    # =====================================================

    def _crear_barra_inferior(self):

        barra = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        barra.grid(
            row=3,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(
                0,
                PADDING_GENERAL,
            ),
        )

        barra.grid_columnconfigure(
            0,
            weight=1,
        )

        self.etiqueta_total = ctk.CTkLabel(
            barra,
            text="Total de registros: 0",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )

        self.etiqueta_total.grid(
            row=0,
            column=0,
            sticky="w",
        )

        boton_actualizar = ctk.CTkButton(
            barra,
            text="Actualizar tabla",
            command=self.cargar_clientes,
            width=130,
        )

        boton_actualizar.grid(
            row=0,
            column=1,
            sticky="e",
        )

    # =====================================================
    # CARGA DE DATOS
    # =====================================================

    def cargar_clientes(
        self,
        datos=None,
    ):

        try:

            if datos is None:

                datos = self.controlador.listar()

            self._limpiar_tabla()

            for fila in datos:

                self.tabla.insert(
                    "",
                    "end",
                    values=(
                        fila[0],
                        fila[1],
                        fila[2],
                        fila[3],
                        fila[4],
                        fila[5],
                        fila[6],
                    ),
                )

            self.id_cliente_seleccionado = None

            self.etiqueta_total.configure(
                text=(
                    f"Total de registros: {len(datos)}"
                )
            )

        except Exception as error:

            messagebox.showerror(
                "Error",
                (
                    "No fue posible cargar "
                    f"los clientes.\n\n{error}"
                ),
            )

    def _limpiar_tabla(self):

        for item in self.tabla.get_children():

            self.tabla.delete(
                item
            )

    # =====================================================
    # BÚSQUEDA
    # =====================================================

    def buscar_clientes(self):

        try:

            texto = self.variable_busqueda.get()

            datos = self.controlador.buscar(
                texto
            )

            self.cargar_clientes(
                datos
            )

        except Exception as error:

            messagebox.showerror(
                "Error",
                (
                    "No fue posible realizar "
                    f"la búsqueda.\n\n{error}"
                ),
            )

    def limpiar_busqueda(self):

        self.variable_busqueda.set(
            ""
        )

        self.cargar_clientes()

    # =====================================================
    # SELECCIÓN
    # =====================================================

    def _seleccionar_cliente(
        self,
        evento=None,
    ):

        seleccion = self.tabla.selection()

        if not seleccion:

            self.id_cliente_seleccionado = None

            return

        valores = self.tabla.item(
            seleccion[0],
            "values",
        )

        if valores:

            self.id_cliente_seleccionado = int(
                valores[0]
            )

    # =====================================================
    # NUEVO
    # =====================================================

    def abrir_formulario_nuevo(self):

        FormularioCliente(
            master=self,
            controlador=self.controlador,
            al_guardar=self.cargar_clientes,
        )

    # =====================================================
    # EDITAR
    # =====================================================

    def abrir_formulario_editar(self):

        if self.id_cliente_seleccionado is None:

            messagebox.showwarning(
                "Selección requerida",
                (
                    "Seleccione un cliente "
                    "para editar."
                ),
            )

            return

        try:

            cliente = (
                self.controlador.obtener_por_id(
                    self.id_cliente_seleccionado
                )
            )

            if cliente is None:

                messagebox.showwarning(
                    "Registro no encontrado",
                    (
                        "El cliente seleccionado "
                        "ya no existe."
                    ),
                )

                self.cargar_clientes()

                return

            FormularioCliente(
                master=self,
                controlador=self.controlador,
                al_guardar=self.cargar_clientes,
                cliente=cliente,
            )

        except Exception as error:

            messagebox.showerror(
                "Error",
                (
                    "No fue posible abrir "
                    f"el cliente.\n\n{error}"
                ),
            )

    # =====================================================
    # DESACTIVAR
    # =====================================================

    def desactivar_cliente(self):

        if self.id_cliente_seleccionado is None:

            messagebox.showwarning(
                "Selección requerida",
                (
                    "Seleccione un cliente "
                    "para desactivar."
                ),
            )

            return

        confirmar = messagebox.askyesno(
            "Desactivar cliente",
            (
                "¿Confirma la desactivación "
                "del cliente seleccionado?"
            ),
        )

        if not confirmar:

            return

        try:

            self.controlador.eliminar(
                self.id_cliente_seleccionado
            )

            messagebox.showinfo(
                "Operación correcta",
                (
                    "El cliente fue desactivado "
                    "correctamente."
                ),
            )

            self.cargar_clientes()

        except Exception as error:

            messagebox.showerror(
                "Error",
                (
                    "No fue posible desactivar "
                    f"el cliente.\n\n{error}"
                ),
            )


class FormularioCliente(ctk.CTkToplevel):

    def __init__(
        self,
        master,
        controlador,
        al_guardar,
        cliente=None,
    ):

        super().__init__(
            master
        )

        self.controlador = controlador

        self.al_guardar = al_guardar

        self.cliente = cliente

        self.id_cliente = (
            cliente[0]
            if cliente
            else None
        )

        self.title(
            (
                "Editar cliente"
                if cliente
                else "Nuevo cliente"
            )
        )

        self.geometry(
            "600x560"
        )

        self.resizable(
            False,
            False,
        )

        self.transient(
            master.winfo_toplevel()
        )

        self.grab_set()

        self.grid_columnconfigure(
            0,
            weight=1,
        )

        self.variable_codigo = ctk.StringVar()

        self.variable_nombre = ctk.StringVar()

        self.variable_razon_social = (
            ctk.StringVar()
        )

        self.variable_ruc = ctk.StringVar()

        self.variable_estado = ctk.StringVar(
            value="ACTIVO"
        )

        self._crear_formulario()

        if cliente:

            self._cargar_cliente()

        self.after(
            100,
            self.campo_codigo.focus_set,
        )

    # =====================================================
    # FORMULARIO
    # =====================================================

    def _crear_formulario(self):

        contenedor = ctk.CTkFrame(
            self,
            fg_color=FONDO_GENERAL,
            corner_radius=0,
        )

        contenedor.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        contenedor.grid_columnconfigure(
            0,
            weight=1,
        )

        titulo = ctk.CTkLabel(
            contenedor,
            text=(
                "Editar cliente"
                if self.cliente
                else "Registrar cliente"
            ),
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        )

        titulo.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=24,
            pady=(
                22,
                18,
            ),
        )

        formulario = ctk.CTkFrame(
            contenedor,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
        )

        formulario.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=24,
            pady=(
                0,
                18,
            ),
        )

        formulario.grid_columnconfigure(
            0,
            weight=1,
        )

        ctk.CTkLabel(
            formulario,
            text="Código",
            font=FUENTE_TEXTO,
            anchor="w",
        ).grid(
            row=0,
            column=0,
            sticky="ew",
            padx=18,
            pady=(
                16,
                4,
            ),
        )

        self.campo_codigo = ctk.CTkEntry(
            formulario,
            textvariable=self.variable_codigo,
            height=38,
        )

        self.campo_codigo.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=18,
        )

        ctk.CTkLabel(
            formulario,
            text="Nombre comercial",
            font=FUENTE_TEXTO,
            anchor="w",
        ).grid(
            row=2,
            column=0,
            sticky="ew",
            padx=18,
            pady=(
                14,
                4,
            ),
        )

        ctk.CTkEntry(
            formulario,
            textvariable=self.variable_nombre,
            height=38,
        ).grid(
            row=3,
            column=0,
            sticky="ew",
            padx=18,
        )

        ctk.CTkLabel(
            formulario,
            text="Razón social",
            font=FUENTE_TEXTO,
            anchor="w",
        ).grid(
            row=4,
            column=0,
            sticky="ew",
            padx=18,
            pady=(
                14,
                4,
            ),
        )

        ctk.CTkEntry(
            formulario,
            textvariable=(
                self.variable_razon_social
            ),
            height=38,
        ).grid(
            row=5,
            column=0,
            sticky="ew",
            padx=18,
        )

        ctk.CTkLabel(
            formulario,
            text="RUC",
            font=FUENTE_TEXTO,
            anchor="w",
        ).grid(
            row=6,
            column=0,
            sticky="ew",
            padx=18,
            pady=(
                14,
                4,
            ),
        )

        ctk.CTkEntry(
            formulario,
            textvariable=self.variable_ruc,
            height=38,
        ).grid(
            row=7,
            column=0,
            sticky="ew",
            padx=18,
        )

        ctk.CTkLabel(
            formulario,
            text="Estado",
            font=FUENTE_TEXTO,
            anchor="w",
        ).grid(
            row=8,
            column=0,
            sticky="ew",
            padx=18,
            pady=(
                14,
                4,
            ),
        )

        campo_estado = ctk.CTkOptionMenu(
            formulario,
            variable=self.variable_estado,
            values=[
                "ACTIVO",
                "INACTIVO",
            ],
            height=38,
        )

        campo_estado.grid(
            row=9,
            column=0,
            sticky="ew",
            padx=18,
            pady=(
                0,
                18,
            ),
        )

        botones = ctk.CTkFrame(
            contenedor,
            fg_color="transparent",
        )

        botones.grid(
            row=2,
            column=0,
            sticky="e",
            padx=24,
            pady=(
                0,
                20,
            ),
        )

        boton_cancelar = ctk.CTkButton(
            botones,
            text="Cancelar",
            command=self.destroy,
            width=110,
            fg_color=GRIS_TEXTO,
            hover_color="#3E4C59",
        )

        boton_cancelar.grid(
            row=0,
            column=0,
            padx=(
                0,
                10,
            ),
        )

        boton_guardar = ctk.CTkButton(
            botones,
            text="Guardar",
            command=self.guardar,
            width=110,
            fg_color=AZUL_PRINCIPAL,
        )

        boton_guardar.grid(
            row=0,
            column=1,
        )

    # =====================================================
    # CARGAR CLIENTE
    # =====================================================

    def _cargar_cliente(self):

        self.variable_codigo.set(
            self.cliente[1]
        )

        self.variable_nombre.set(
            self.cliente[2]
        )

        self.variable_razon_social.set(
            self.cliente[3]
        )

        self.variable_ruc.set(
            self.cliente[4]
        )

        self.variable_estado.set(
            self.cliente[5]
        )

    # =====================================================
    # GUARDAR
    # =====================================================

    def guardar(self):

        try:

            codigo = (
                self.variable_codigo
                .get()
                .strip()
            )

            nombre = (
                self.variable_nombre
                .get()
                .strip()
            )

            razon_social = (
                self.variable_razon_social
                .get()
                .strip()
            )

            ruc = (
                self.variable_ruc
                .get()
                .strip()
            )

            estado = (
                self.variable_estado
                .get()
                .strip()
            )

            if self.id_cliente is None:

                self.controlador.registrar(
                    codigo,
                    nombre,
                    razon_social,
                    ruc,
                )

                mensaje = (
                    "Cliente registrado correctamente."
                )

            else:

                self.controlador.actualizar(
                    self.id_cliente,
                    codigo,
                    nombre,
                    razon_social,
                    ruc,
                    estado,
                )

                mensaje = (
                    "Cliente actualizado correctamente."
                )

            messagebox.showinfo(
                "Operación correcta",
                mensaje,
            )

            self.al_guardar()

            self.destroy()

        except Exception as error:

            messagebox.showerror(
                "Error",
                str(error),
            )