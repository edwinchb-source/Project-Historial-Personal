import customtkinter as ctk

from assets.colores import (
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_TEXTO,
    AZUL_PRINCIPAL,
)

from assets.estilos import (
    FUENTE_TEXTO,
    RADIO_PANEL,
)


class BarraBusqueda(ctk.CTkFrame):

    def __init__(
        self,
        master,
        placeholder="Buscar...",
        comando_buscar=None,
        comando_limpiar=None,
    ):

        super().__init__(
            master,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
            height=65,
        )

        self.comando_buscar = comando_buscar
        self.comando_limpiar = comando_limpiar

        self.grid_columnconfigure(0, weight=1)

        self.variable = ctk.StringVar()

        # ==========================================
        # CAMPO DE BÚSQUEDA
        # ==========================================

        self.entry = ctk.CTkEntry(
            self,
            textvariable=self.variable,
            placeholder_text=placeholder,
            height=40,
            font=FUENTE_TEXTO,
            border_width=1,
        )

        self.entry.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(18, 10),
            pady=12,
        )

        self.entry.bind(
            "<Return>",
            self._buscar_enter
        )

        # ==========================================
        # BOTÓN BUSCAR
        # ==========================================

        self.boton_buscar = ctk.CTkButton(
            self,
            text="Buscar",
            width=110,
            height=40,
            fg_color=AZUL_PRINCIPAL,
            command=self.buscar,
        )

        self.boton_buscar.grid(
            row=0,
            column=1,
            padx=(0, 10),
            pady=12,
        )

        # ==========================================
        # BOTÓN LIMPIAR
        # ==========================================

        self.boton_limpiar = ctk.CTkButton(
            self,
            text="Limpiar",
            width=110,
            height=40,
            fg_color=GRIS_TEXTO,
            hover_color="#455A64",
            command=self.limpiar,
        )

        self.boton_limpiar.grid(
            row=0,
            column=2,
            padx=(0, 18),
            pady=12,
        )

    # ==================================================
    # EVENTO ENTER
    # ==================================================

    def _buscar_enter(
        self,
        event=None,
    ):

        self.buscar()

    # ==================================================
    # EJECUTAR BÚSQUEDA
    # ==================================================

    def buscar(self):

        if self.comando_buscar:

            self.comando_buscar(
                self.variable.get()
            )

    # ==================================================
    # LIMPIAR
    # ==================================================

    def limpiar(self):

        self.variable.set("")

        self.entry.focus()

        if self.comando_limpiar:

            self.comando_limpiar()

    # ==================================================
    # OBTENER TEXTO
    # ==================================================

    def obtener_texto(self):

        return self.variable.get()

    # ==================================================
    # ESTABLECER TEXTO
    # ==================================================

    def establecer_texto(
        self,
        texto,
    ):

        self.variable.set(texto)

    # ==================================================
    # LIMPIAR SIN EVENTOS
    # ==================================================

    def limpiar_texto(self):

        self.variable.set("")

    # ==================================================
    # CAMBIAR PLACEHOLDER
    # ==================================================

    def cambiar_placeholder(
        self,
        texto,
    ):

        self.entry.configure(
            placeholder_text=texto
        )

    # ==================================================
    # HABILITAR
    # ==================================================

    def habilitar(self):

        self.entry.configure(
            state="normal"
        )

        self.boton_buscar.configure(
            state="normal"
        )

        self.boton_limpiar.configure(
            state="normal"
        )

    # ==================================================
    # DESHABILITAR
    # ==================================================

    def deshabilitar(self):

        self.entry.configure(
            state="disabled"
        )

        self.boton_buscar.configure(
            state="disabled"
        )

        self.boton_limpiar.configure(
            state="disabled"
        )

    # ==================================================
    # ENFOCAR
    # ==================================================

    def enfocar(self):

        self.entry.focus()