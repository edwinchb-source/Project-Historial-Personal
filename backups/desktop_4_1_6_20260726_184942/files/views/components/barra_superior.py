import customtkinter as ctk

from assets.colores import AZUL_PRINCIPAL, BLANCO
from assets.estilos import ALTO_BARRA_SUPERIOR, FUENTE_SUBTITULO, FUENTE_TITULO_APP
from config.version import DISPLAY_VERSION
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService
from services.sesion_actual import SesionActual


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

        bloque = ctk.CTkFrame(self, fg_color="transparent")
        bloque.grid(row=0, column=0, sticky="w", padx=24, pady=10)
        ctk.CTkLabel(
            bloque,
            text="MAININ WORKFORCE PLANNER",
            text_color=BLANCO,
            font=FUENTE_TITULO_APP,
        ).pack(anchor="w")
        ctk.CTkLabel(
            bloque,
            text="Gestión histórica, compatibilidad y planificación de personal operativo",
            text_color=BLANCO,
            font=FUENTE_SUBTITULO,
        ).pack(anchor="w")

        sesion = SesionActual.obtener()
        usuario = f"{sesion.nombre_completo} · {sesion.rol}" if sesion else "Sesión de desarrollo"
        config = ConnectionConfigService.load()
        if config.is_local:
            conexion = "LOCAL · SQLite"
        else:
            estado = "CONECTADO" if CentralSession.active() else "SIN SESIÓN"
            conexion = f"{config.display_mode} · {estado}"

        derecha = ctk.CTkFrame(self, fg_color="transparent")
        derecha.grid(row=0, column=1, sticky="e", padx=24)
        ctk.CTkLabel(
            derecha,
            text=f"Versión {DISPLAY_VERSION}",
            text_color=BLANCO,
            font=FUENTE_SUBTITULO,
        ).pack(anchor="e")
        ctk.CTkLabel(
            derecha,
            text=usuario,
            text_color=BLANCO,
            font=(FUENTE_SUBTITULO[0], 11),
        ).pack(anchor="e")
        ctk.CTkLabel(
            derecha,
            text=conexion,
            text_color="#BDE5FF" if config.is_central else "#C8E6C9",
            font=(FUENTE_SUBTITULO[0], 10, "bold"),
        ).pack(anchor="e")
