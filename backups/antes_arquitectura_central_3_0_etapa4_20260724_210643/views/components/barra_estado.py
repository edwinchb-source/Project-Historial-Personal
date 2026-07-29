import customtkinter as ctk

from assets.colores import (
    BLANCO,
    GRIS_OSCURO,
    VERDE_ESTADO,
)
from config.version import DISPLAY_VERSION

from assets.estilos import (
    ALTO_BARRA_ESTADO,
    FUENTE_ESTADO,
)


class BarraEstado(ctk.CTkFrame):

    def __init__(self, master):
        super().__init__(
            master,
            height=ALTO_BARRA_ESTADO,
            corner_radius=0,
            fg_color=GRIS_OSCURO,
        )

        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)

        self.estado_bd = ctk.CTkLabel(
            self,
            text="● Base de datos conectada",
            text_color=VERDE_ESTADO,
            font=FUENTE_ESTADO,
        )
        self.estado_bd.grid(
            row=0,
            column=0,
            sticky="w",
            padx=18,
        )

        self.version = ctk.CTkLabel(
            self,
            text=f"SQLite | {DISPLAY_VERSION}",
            text_color=BLANCO,
            font=FUENTE_ESTADO,
        )
        self.version.grid(
            row=0,
            column=1,
            sticky="e",
            padx=18,
        )

    def actualizar_estado(
        self,
        texto,
        conectado=True,
    ):
        color = (
            VERDE_ESTADO
            if conectado
            else "#FF5252"
        )

        self.estado_bd.configure(
            text=texto,
            text_color=color,
        )
