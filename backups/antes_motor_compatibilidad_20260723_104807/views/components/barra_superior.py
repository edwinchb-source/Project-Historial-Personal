import customtkinter as ctk

from assets.colores import AZUL_PRINCIPAL, BLANCO
from assets.estilos import (
    ALTO_BARRA_SUPERIOR,
    FUENTE_SUBTITULO,
    FUENTE_TITULO_APP,
)


class BarraSuperior(ctk.CTkFrame):

    def __init__(self, master):
        super().__init__(
            master,
            height=ALTO_BARRA_SUPERIOR,
            corner_radius=0,
            fg_color=AZUL_PRINCIPAL,
        )

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_propagate(False)

        bloque_titulo = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        bloque_titulo.grid(
            row=0,
            column=0,
            sticky="w",
            padx=24,
            pady=10,
        )

        titulo = ctk.CTkLabel(
            bloque_titulo,
            text="SISTEMA HISTÓRICO DE PERSONAL",
            text_color=BLANCO,
            font=FUENTE_TITULO_APP,
        )
        titulo.pack(anchor="w")

        subtitulo = ctk.CTkLabel(
            bloque_titulo,
            text="Gestión de experiencia operativa - MAININ",
            text_color=BLANCO,
            font=FUENTE_SUBTITULO,
        )
        subtitulo.pack(anchor="w")

        version = ctk.CTkLabel(
            self,
            text="Versión Desktop 2.0",
            text_color=BLANCO,
            font=FUENTE_SUBTITULO,
        )
        version.grid(
            row=0,
            column=1,
            sticky="e",
            padx=24,
        )
