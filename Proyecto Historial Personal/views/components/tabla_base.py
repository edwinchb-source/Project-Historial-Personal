from tkinter import ttk

import customtkinter as ctk

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_OSCURO,
)

from assets.estilos import (
    FUENTE_TEXTO,
    RADIO_PANEL,
)


class TablaBase(ctk.CTkFrame):

    def __init__(
        self,
        master,
        columnas,
        comando_seleccion=None,
        comando_doble_click=None,
        columna_id=0,
        alto_fila=34,
    ):

        super().__init__(
            master,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )

        self.columnas = columnas
        self.comando_seleccion = comando_seleccion
        self.comando_doble_click = comando_doble_click
        self.columna_id = columna_id
        self.alto_fila = alto_fila

        self.registro_seleccionado = None

        self.grid_rowconfigure(
            0,
            weight=1,
        )

        self.grid_columnconfigure(
            0,
            weight=1,
        )

        self._configurar_estilo()

        self._crear_tabla()

    # =====================================================
    # ESTILO
    # =====================================================

    def _configurar_estilo(self):

        estilo = ttk.Style()

        try:

            estilo.theme_use(
                "default"
            )

        except Exception:

            pass

        estilo.configure(
            "TablaBase.Treeview",
            background=FONDO_PANEL,
            foreground=GRIS_OSCURO,
            fieldbackground=FONDO_PANEL,
            borderwidth=0,
            relief="flat",
            rowheight=self.alto_fila,
            font=FUENTE_TEXTO,
        )

        estilo.configure(
            "TablaBase.Treeview.Heading",
            background=AZUL_PRINCIPAL,
            foreground=BLANCO,
            borderwidth=0,
            relief="flat",
            font=(
                FUENTE_TEXTO[0],
                FUENTE_TEXTO[1],
                "bold",
            ),
        )

        estilo.map(
            "TablaBase.Treeview",
            background=[
                (
                    "selected",
                    AZUL_SECUNDARIO,
                ),
            ],
            foreground=[
                (
                    "selected",
                    BLANCO,
                ),
            ],
        )

        estilo.map(
            "TablaBase.Treeview.Heading",
            background=[
                (
                    "active",
                    AZUL_SECUNDARIO,
                ),
            ],
        )

    # =====================================================
    # CREAR TABLA
    # =====================================================

    def _crear_tabla(self):

        nombres_columnas = []

        for columna in self.columnas:

            if isinstance(
                columna,
                dict,
            ):

                nombres_columnas.append(
                    columna["id"]
                )

            else:

                nombres_columnas.append(
                    str(columna)
                )

        self.tabla = ttk.Treeview(
            self,
            columns=nombres_columnas,
            show="headings",
            selectmode="browse",
            style="TablaBase.Treeview",
        )

        self._configurar_columnas()

        self.scroll_vertical = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.tabla.yview,
        )

        self.scroll_horizontal = ttk.Scrollbar(
            self,
            orient="horizontal",
            command=self.tabla.xview,
        )

        self.tabla.configure(
            yscrollcommand=(
                self.scroll_vertical.set
            ),
            xscrollcommand=(
                self.scroll_horizontal.set
            ),
        )

        self.tabla.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=12,
            pady=12,
        )

        self.scroll_vertical.grid(
            row=0,
            column=1,
            sticky="ns",
            pady=12,
        )

        self.scroll_horizontal.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=12,
            pady=(
                0,
                12,
            ),
        )

        self.tabla.bind(
            "<<TreeviewSelect>>",
            self._evento_seleccion,
        )

        self.tabla.bind(
            "<Double-1>",
            self._evento_doble_click,
        )

    # =====================================================
    # CONFIGURAR COLUMNAS
    # =====================================================

    def _configurar_columnas(self):

        for columna in self.columnas:

            if isinstance(
                columna,
                dict,
            ):

                identificador = columna["id"]

                titulo = columna.get(
                    "titulo",
                    identificador,
                )

                ancho = columna.get(
                    "ancho",
                    140,
                )

                ancho_minimo = columna.get(
                    "ancho_minimo",
                    80,
                )

                alineacion = columna.get(
                    "alineacion",
                    "w",
                )

                expandible = columna.get(
                    "expandible",
                    True,
                )

            else:

                identificador = str(
                    columna
                )

                titulo = str(
                    columna
                )

                ancho = 140

                ancho_minimo = 80

                alineacion = "w"

                expandible = True

            self.tabla.heading(
                identificador,
                text=titulo,
                anchor=alineacion,
            )

            self.tabla.column(
                identificador,
                width=ancho,
                minwidth=ancho_minimo,
                anchor=alineacion,
                stretch=expandible,
            )

    # =====================================================
    # CARGAR DATOS
    # =====================================================

    def cargar(
        self,
        datos,
    ):

        self.limpiar()

        if datos is None:

            return

        for indice, fila in enumerate(
            datos
        ):

            etiqueta = (
                "fila_par"
                if indice % 2 == 0
                else "fila_impar"
            )

            self.tabla.insert(
                "",
                "end",
                values=fila,
                tags=(
                    etiqueta,
                ),
            )

        self.tabla.tag_configure(
            "fila_par",
            background=FONDO_PANEL,
        )

        self.tabla.tag_configure(
            "fila_impar",
            background="#F8FAFC",
        )

        self.registro_seleccionado = None

    # =====================================================
    # AGREGAR REGISTRO
    # =====================================================

    def agregar(
        self,
        valores,
    ):

        indice = len(
            self.tabla.get_children()
        )

        etiqueta = (
            "fila_par"
            if indice % 2 == 0
            else "fila_impar"
        )

        return self.tabla.insert(
            "",
            "end",
            values=valores,
            tags=(
                etiqueta,
            ),
        )

    # =====================================================
    # ACTUALIZAR FILA
    # =====================================================

    def actualizar_fila(
        self,
        item,
        valores,
    ):

        if not item:

            return False

        self.tabla.item(
            item,
            values=valores,
        )

        return True

    # =====================================================
    # ELIMINAR FILA
    # =====================================================

    def eliminar_fila(
        self,
        item=None,
    ):

        if item is None:

            item = self.obtener_item_seleccionado()

        if not item:

            return False

        self.tabla.delete(
            item
        )

        self.registro_seleccionado = None

        return True

    # =====================================================
    # LIMPIAR TABLA
    # =====================================================

    def limpiar(self):

        for item in self.tabla.get_children():

            self.tabla.delete(
                item
            )

        self.registro_seleccionado = None

    def vaciar(self):

        self.limpiar()

    # =====================================================
    # OBTENER ITEM SELECCIONADO
    # =====================================================

    def obtener_item_seleccionado(self):

        seleccion = self.tabla.selection()

        if not seleccion:

            return None

        return seleccion[0]

    # =====================================================
    # OBTENER VALORES
    # =====================================================

    def obtener_valores(self):

        item = (
            self.obtener_item_seleccionado()
        )

        if item is None:

            return None

        valores = self.tabla.item(
            item,
            "values",
        )

        if not valores:

            return None

        return valores

    # =====================================================
    # OBTENER FILA
    # =====================================================

    def obtener_fila(self):

        return self.obtener_valores()

    # =====================================================
    # OBTENER ID
    # =====================================================

    def obtener_id(self):

        valores = self.obtener_valores()

        if valores is None:

            return None

        try:

            return int(
                valores[
                    self.columna_id
                ]
            )

        except (
            TypeError,
            ValueError,
            IndexError,
        ):

            return valores[
                self.columna_id
            ]

    # =====================================================
    # OBTENER TODAS LAS FILAS
    # =====================================================

    def obtener_datos(self):

        datos = []

        for item in self.tabla.get_children():

            valores = self.tabla.item(
                item,
                "values",
            )

            datos.append(
                valores
            )

        return datos

    # =====================================================
    # TOTAL DE REGISTROS
    # =====================================================

    def total_registros(self):

        return len(
            self.tabla.get_children()
        )

    # =====================================================
    # SELECCIONAR POR ID
    # =====================================================

    def seleccionar_por_id(
        self,
        id_registro,
    ):

        for item in self.tabla.get_children():

            valores = self.tabla.item(
                item,
                "values",
            )

            if not valores:

                continue

            if str(
                valores[
                    self.columna_id
                ]
            ) == str(
                id_registro
            ):

                self.tabla.selection_set(
                    item
                )

                self.tabla.focus(
                    item
                )

                self.tabla.see(
                    item
                )

                self.registro_seleccionado = (
                    valores
                )

                return True

        return False

    # =====================================================
    # DESELECCIONAR
    # =====================================================

    def limpiar_seleccion(self):

        seleccion = self.tabla.selection()

        for item in seleccion:

            self.tabla.selection_remove(
                item
            )

        self.registro_seleccionado = None

    # =====================================================
    # EVENTO SELECCIÓN
    # =====================================================

    def _evento_seleccion(
        self,
        event=None,
    ):

        self.registro_seleccionado = (
            self.obtener_valores()
        )

        if self.comando_seleccion:

            self.comando_seleccion(
                self.registro_seleccionado
            )

    # =====================================================
    # EVENTO DOBLE CLIC
    # =====================================================

    def _evento_doble_click(
        self,
        event=None,
    ):

        valores = self.obtener_valores()

        if (
            valores is not None
            and self.comando_doble_click
        ):

            self.comando_doble_click(
                valores
            )

    # =====================================================
    # HABILITAR
    # =====================================================

    def habilitar(self):

        self.tabla.configure(
            selectmode="browse"
        )

    # =====================================================
    # DESHABILITAR
    # =====================================================

    def deshabilitar(self):

        self.tabla.configure(
            selectmode="none"
        )

        self.limpiar_seleccion()

    # =====================================================
    # ENFOCAR
    # =====================================================

    def enfocar(self):

        self.tabla.focus_set()

    # =====================================================
    # MOSTRAR / OCULTAR COLUMNA
    # =====================================================

    def cambiar_ancho_columna(
        self,
        columna,
        ancho,
    ):

        self.tabla.column(
            columna,
            width=ancho,
        )

    # =====================================================
    # ACTUALIZAR ENCABEZADO
    # =====================================================

    def cambiar_titulo_columna(
        self,
        columna,
        titulo,
    ):

        self.tabla.heading(
            columna,
            text=titulo,
        )