from __future__ import annotations

import customtkinter as ctk

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_OSCURO,
    GRIS_TEXTO,
)
from services.api_client import MaininApiClient
from services.connection_config import (
    ConnectionConfig,
    ConnectionConfigService,
    MODO_LOCAL,
    MODO_PRUEBA_CENTRAL,
    MODO_REMOTO,
)
from views.components.mensaje import Mensaje


class ConfiguracionConexionDialog(ctk.CTkToplevel):
    LABEL_TO_MODE = {
        "LOCAL — SQLite de este equipo": MODO_LOCAL,
        "PRUEBA CENTRAL — API solo lectura": MODO_PRUEBA_CENTRAL,
        "REMOTO — API central lectura y escritura": MODO_REMOTO,
    }
    MODE_TO_LABEL = {value: key for key, value in LABEL_TO_MODE.items()}

    def __init__(self, master):
        super().__init__(master)
        self.changed = False
        self.config = ConnectionConfigService.load()
        self.title("Configuración de conexión central")
        self.geometry("650x520")
        self.minsize(600, 480)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._crear_interfaz()
        self.after(80, self._centrar)

    def _centrar(self):
        self.update_idletasks()
        master = self.master
        x = master.winfo_rootx() + max(0, (master.winfo_width() - self.winfo_width()) // 2)
        y = master.winfo_rooty() + max(0, (master.winfo_height() - self.winfo_height()) // 2)
        self.geometry(f"+{x}+{y}")

    def _crear_interfaz(self):
        panel = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(row=0, column=0, sticky="nsew", padx=22, pady=22)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel,
            text="Conexión de MAININ Workforce Planner",
            font=("Arial", 22, "bold"),
            text_color=AZUL_PRINCIPAL,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=26, pady=(24, 4))
        ctk.CTkLabel(
            panel,
            text=(
                "LOCAL conserva la operación actual. PRUEBA CENTRAL consulta la API sin "
                "permitir modificaciones. REMOTO escribe únicamente en la API central."
            ),
            font=("Arial", 12),
            text_color=GRIS_TEXTO,
            wraplength=560,
            justify="left",
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=26, pady=(0, 18))

        ctk.CTkLabel(panel, text="Modo", text_color=GRIS_OSCURO, anchor="w").grid(
            row=2, column=0, sticky="ew", padx=26, pady=(4, 4)
        )
        self.mode_var = ctk.StringVar(
            value=self.MODE_TO_LABEL.get(self.config.mode, self.MODE_TO_LABEL[MODO_LOCAL])
        )
        self.mode_menu = ctk.CTkOptionMenu(
            panel,
            values=list(self.LABEL_TO_MODE.keys()),
            variable=self.mode_var,
            command=lambda _value: self._actualizar_campos(),
            height=40,
            fg_color=AZUL_SECUNDARIO,
            button_color=AZUL_PRINCIPAL,
        )
        self.mode_menu.grid(row=3, column=0, sticky="ew", padx=26, pady=(0, 12))

        ctk.CTkLabel(panel, text="Dirección de la API", text_color=GRIS_OSCURO, anchor="w").grid(
            row=4, column=0, sticky="ew", padx=26, pady=(4, 4)
        )
        self.api_entry = ctk.CTkEntry(panel, height=40)
        self.api_entry.grid(row=5, column=0, sticky="ew", padx=26, pady=(0, 12))
        self.api_entry.insert(0, self.config.api_url)

        ctk.CTkLabel(panel, text="Tiempo de espera (segundos)", text_color=GRIS_OSCURO, anchor="w").grid(
            row=6, column=0, sticky="ew", padx=26, pady=(4, 4)
        )
        self.timeout_entry = ctk.CTkEntry(panel, height=40)
        self.timeout_entry.grid(row=7, column=0, sticky="ew", padx=26, pady=(0, 12))
        self.timeout_entry.insert(0, str(self.config.timeout_seconds))

        self.status_label = ctk.CTkLabel(
            panel,
            text=f"Dispositivo: {self.config.device_code}",
            text_color=GRIS_TEXTO,
            wraplength=560,
            justify="left",
            anchor="w",
        )
        self.status_label.grid(row=8, column=0, sticky="ew", padx=26, pady=(4, 12))

        acciones = ctk.CTkFrame(panel, fg_color="transparent")
        acciones.grid(row=9, column=0, sticky="ew", padx=22, pady=(8, 22))
        acciones.grid_columnconfigure((0, 1, 2), weight=1)
        self.test_button = ctk.CTkButton(
            acciones,
            text="Probar conexión",
            command=self._probar,
            fg_color="#607D8B",
        )
        self.test_button.grid(row=0, column=0, sticky="ew", padx=4)
        ctk.CTkButton(
            acciones,
            text="Cancelar",
            command=self.destroy,
            fg_color="#607D8B",
        ).grid(row=0, column=1, sticky="ew", padx=4)
        ctk.CTkButton(
            acciones,
            text="Guardar configuración",
            command=self._guardar,
            fg_color=AZUL_SECUNDARIO,
            hover_color=AZUL_PRINCIPAL,
            text_color=BLANCO,
        ).grid(row=0, column=2, sticky="ew", padx=4)
        self._actualizar_campos()

    def _modo(self) -> str:
        return self.LABEL_TO_MODE[self.mode_var.get()]

    def _actualizar_campos(self):
        central = self._modo() != MODO_LOCAL
        state = "normal" if central else "disabled"
        self.api_entry.configure(state=state)
        self.timeout_entry.configure(state=state)
        self.test_button.configure(state=state)

    def _temporal_config(self) -> ConnectionConfig:
        try:
            timeout = int(self.timeout_entry.get().strip() or "8")
        except ValueError as error:
            raise ValueError("El tiempo de espera debe ser un número entero.") from error
        config = ConnectionConfigService.load()
        config.mode = self._modo()
        config.api_url = ConnectionConfigService.normalize_url(self.api_entry.get())
        config.timeout_seconds = max(2, min(timeout, 60))
        return config

    def _probar(self):
        try:
            config = self._temporal_config()
            health = MaininApiClient(config).health()
            self.status_label.configure(
                text=(
                    f"Conexión correcta · API {health.get('api_version', 'sin versión')} · "
                    f"Base {health.get('database', 'desconocida')}"
                ),
                text_color="#2E7D32",
            )
        except Exception as error:
            self.status_label.configure(text=str(error), text_color="#C62828")
            Mensaje.error(str(error), titulo="Conexión no disponible", parent=self)

    def _guardar(self):
        try:
            config = self._temporal_config()
            if config.mode == MODO_REMOTO:
                confirmar = Mensaje.confirmar(
                    "El modo REMOTO enviará las modificaciones de los catálogos adaptados "
                    "exclusivamente a la API central. Los módulos aún no centralizados quedarán "
                    "bloqueados. ¿Desea continuar?",
                    titulo="Activar modo remoto",
                    parent=self,
                )
                if not confirmar:
                    return
            ConnectionConfigService.configure(
                config.mode,
                config.api_url,
                config.timeout_seconds,
            )
            self.changed = True
            self.destroy()
        except Exception as error:
            Mensaje.error(str(error), titulo="Configuración no guardada", parent=self)
