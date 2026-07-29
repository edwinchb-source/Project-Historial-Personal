import customtkinter as ctk

from assets.colores import (
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_OSCURO,
    GRIS_TEXTO,
    AZUL_PRINCIPAL,
)

from assets.estilos import (
    FUENTE_TEXTO,
    FUENTE_SUBTITULO,
    FUENTE_TITULO_VISTA,
    RADIO_PANEL,
)


class TarjetaKPI(ctk.CTkFrame):

    def __init__(
        self,
        master,
        titulo,
        valor="0",
        descripcion="",
        color=AZUL_PRINCIPAL,
        ancho=230,
        alto=135,
    ):

        super().__init__(
            master,
            width=ancho,
            height=alto,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )

        self.grid_propagate(False)

        self.grid_columnconfigure(
            0,
            weight=1,
        )

        self.titulo = titulo
        self.color = color

        # ============================================
        # BARRA SUPERIOR
        # ============================================

        self.barra = ctk.CTkFrame(
            self,
            height=6,
            fg_color=self.color,
            corner_radius=RADIO_PANEL,
        )

        self.barra.grid(
            row=0,
            column=0,
            sticky="ew",
        )

        # ============================================
        # VALOR
        # ============================================

        self.lbl_valor = ctk.CTkLabel(
            self,
            text=str(valor),
            font=(
                FUENTE_TITULO_VISTA[0],
                30,
                "bold",
            ),
            text_color=GRIS_OSCURO,
        )

        self.lbl_valor.grid(
            row=1,
            column=0,
            pady=(18, 2),
        )

        # ============================================
        # TITULO
        # ============================================

        self.lbl_titulo = ctk.CTkLabel(
            self,
            text=titulo,
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
        )

        self.lbl_titulo.grid(
            row=2,
            column=0,
            pady=(0, 6),
        )

        # ============================================
        # DESCRIPCION
        # ============================================

        self.lbl_descripcion = ctk.CTkLabel(
            self,
            text=descripcion,
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
        )

        self.lbl_descripcion.grid(
            row=3,
            column=0,
            pady=(0, 16),
        )

    # ====================================================
    # ACTUALIZAR VALOR
    # ====================================================

    def actualizar_valor(
        self,
        valor,
    ):

        self.lbl_valor.configure(
            text=str(valor)
        )

    # ====================================================
    # ACTUALIZAR TITULO
    # ====================================================

    def actualizar_titulo(
        self,
        titulo,
    ):

        self.lbl_titulo.configure(
            text=titulo
        )

    # ====================================================
    # ACTUALIZAR DESCRIPCION
    # ====================================================

    def actualizar_descripcion(
        self,
        descripcion,
    ):

        self.lbl_descripcion.configure(
            text=descripcion
        )

    # ====================================================
    # ACTUALIZAR COLOR
    # ====================================================

    def actualizar_color(
        self,
        color,
    ):

        self.color = color

        self.barra.configure(
            fg_color=color
        )

    # ====================================================
    # ACTUALIZAR COMPLETO
    # ====================================================

    def actualizar(
        self,
        valor=None,
        titulo=None,
        descripcion=None,
        color=None,
    ):

        if valor is not None:

            self.actualizar_valor(
                valor
            )

        if titulo is not None:

            self.actualizar_titulo(
                titulo
            )

        if descripcion is not None:

            self.actualizar_descripcion(
                descripcion
            )

        if color is not None:

            self.actualizar_color(
                color
            )