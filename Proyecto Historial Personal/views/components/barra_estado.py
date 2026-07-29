import customtkinter as ctk

from assets.colores import BLANCO, GRIS_OSCURO, VERDE_ESTADO
from assets.estilos import ALTO_BARRA_ESTADO, FUENTE_ESTADO
from config.version import DISPLAY_VERSION
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService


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
            text="● Sistema listo",
            text_color=VERDE_ESTADO,
            font=FUENTE_ESTADO,
        )
        self.estado_bd.grid(row=0, column=0, sticky="w", padx=18)

        self.version = ctk.CTkLabel(
            self,
            text=self._texto_backend(),
            text_color=BLANCO,
            font=FUENTE_ESTADO,
        )
        self.version.grid(row=0, column=1, sticky="e", padx=18)

    @staticmethod
    def _texto_backend():
        config = ConnectionConfigService.load()
        if config.is_local:
            return f"SQLite local | {DISPLAY_VERSION}"
        estado = "API conectada" if CentralSession.active() else "API sin sesión"
        return f"{config.display_mode} · {estado} | {DISPLAY_VERSION}"

    def actualizar_estado(self, texto, conectado=True):
        color = VERDE_ESTADO if conectado else "#FF5252"
        self.estado_bd.configure(text=texto, text_color=color)
        self.version.configure(text=self._texto_backend())
