from __future__ import annotations

from tkinter import ttk

import customtkinter as ctk

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_OSCURO,
    GRIS_TEXTO,
)
from services.api_client import MaininApiClient
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService
from views.components.mensaje import Mensaje
from views.configuracion_conexion import ConfiguracionConexionDialog


class ConexionCentralView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL, corner_radius=0)
        self.dispositivo_seleccionado = ""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._crear_interfaz()
        self._actualizar()

    def _crear_interfaz(self):
        ctk.CTkLabel(
            self,
            text="Conexión Central",
            font=("Arial", 26, "bold"),
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 4))
        ctk.CTkLabel(
            self,
            text=(
                "Controla LOCAL, PRUEBA CENTRAL y REMOTO. Los cambios de modo "
                "se aplican al cerrar y volver a abrir la aplicación."
            ),
            font=("Arial", 14),
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 12))

        self.tabs = ctk.CTkTabview(
            self,
            fg_color=FONDO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        self.tabs.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.tabs.add("Estado")
        self.tabs.add("Dispositivos")
        self._crear_estado(self.tabs.tab("Estado"))
        self._crear_dispositivos(self.tabs.tab("Dispositivos"))

    def _crear_estado(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)
        acciones = ctk.CTkFrame(tab, fg_color="transparent")
        acciones.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkButton(
            acciones,
            text="Probar API",
            command=self._probar,
            fg_color=AZUL_SECUNDARIO,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Configurar",
            command=self._configurar,
            fg_color=AZUL_PRINCIPAL,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Actualizar",
            command=self._actualizar,
            fg_color="#607D8B",
        ).pack(side="left", padx=4)
        self.detalle = ctk.CTkTextbox(tab, font=("Consolas", 13), wrap="word")
        self.detalle.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

    def _crear_dispositivos(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)
        acciones = ctk.CTkFrame(tab, fg_color="transparent")
        acciones.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkButton(
            acciones,
            text="Actualizar lista",
            command=self._cargar_dispositivos,
            fg_color="#607D8B",
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Autorizar",
            command=lambda: self._cambiar_estado_dispositivo("AUTORIZADO"),
            fg_color="#2E7D32",
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Bloquear",
            command=lambda: self._cambiar_estado_dispositivo("BLOQUEADO"),
            fg_color="#C62828",
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Dejar pendiente",
            command=lambda: self._cambiar_estado_dispositivo("PENDIENTE"),
            fg_color="#EF6C00",
        ).pack(side="left", padx=4)

        columnas = ("codigo", "nombre", "estado", "sistema", "version", "ultimo")
        self.tabla_dispositivos = ttk.Treeview(tab, columns=columnas, show="headings")
        titulos = {
            "codigo": "Código",
            "nombre": "Equipo",
            "estado": "Estado",
            "sistema": "Sistema operativo",
            "version": "Versión",
            "ultimo": "Última conexión",
        }
        anchos = {
            "codigo": 260,
            "nombre": 160,
            "estado": 110,
            "sistema": 260,
            "version": 180,
            "ultimo": 170,
        }
        for col in columnas:
            self.tabla_dispositivos.heading(col, text=titulos[col])
            self.tabla_dispositivos.column(col, width=anchos[col], anchor="w")
        self.tabla_dispositivos.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.tabla_dispositivos.bind("<<TreeviewSelect>>", self._seleccionar_dispositivo)

    def _texto_estado(self, health=None, error=""):
        config = ConnectionConfigService.load()
        session = CentralSession.status()
        lineas = [
            f"Modo configurado: {config.display_mode}",
            f"API: {config.api_url}",
            f"Tiempo de espera: {config.timeout_seconds} segundos",
            f"Código de dispositivo: {config.device_code}",
            f"Nombre de equipo: {config.device_name}",
            f"Sesión central activa: {'SÍ' if session['active'] else 'NO'}",
            f"Estado del dispositivo: {session.get('device_status') or 'SIN SESIÓN'}",
        ]
        data = health or session.get("health") or {}
        if data:
            lineas.extend(
                [
                    "",
                    f"Estado API: {data.get('status', '')}",
                    f"Versión API: {data.get('api_version', '')}",
                    f"Base central: {data.get('database', '')}",
                    f"Autenticación: {data.get('authentication', '')}",
                ]
            )
        if error:
            lineas.extend(["", "ERROR:", error])
        if config.is_test:
            lineas.extend(
                [
                    "",
                    "PRUEBA CENTRAL: cinco catálogos adaptados en solo lectura.",
                    "No existe escritura simultánea en SQLite y API.",
                ]
            )
        elif config.is_remote:
            lineas.extend(
                [
                    "",
                    "REMOTO: cinco catálogos adaptados leen y escriben solo en la API.",
                    "Los módulos aún no centralizados están bloqueados.",
                ]
            )
        else:
            lineas.extend(
                [
                    "",
                    "LOCAL: todos los módulos utilizan SQLite de este equipo.",
                ]
            )
        return "\n".join(lineas)

    def _mostrar(self, texto):
        self.detalle.configure(state="normal")
        self.detalle.delete("1.0", "end")
        self.detalle.insert("1.0", texto)
        self.detalle.configure(state="disabled")

    def _actualizar(self):
        self._mostrar(self._texto_estado())
        if CentralSession.active():
            self._cargar_dispositivos(silencioso=True)

    def _probar(self):
        config = ConnectionConfigService.load()
        if config.is_local:
            return Mensaje.informacion(
                "El modo LOCAL no requiere API. Configure PRUEBA CENTRAL para validar "
                "el servidor sin permitir escritura.",
                parent=self,
            )
        try:
            health = MaininApiClient(config).health()
            self._mostrar(self._texto_estado(health=health))
            Mensaje.exito("La API central respondió correctamente.", parent=self)
        except Exception as error:
            self._mostrar(self._texto_estado(error=str(error)))
            Mensaje.error(str(error), titulo="API no disponible", parent=self)

    def _configurar(self):
        dialogo = ConfiguracionConexionDialog(self)
        self.wait_window(dialogo)
        self._actualizar()
        if dialogo.changed:
            Mensaje.informacion(
                "La configuración fue guardada. Cierre la sesión y vuelva a abrir la "
                "aplicación para aplicar el nuevo modo sin mezclar fuentes de datos.",
                titulo="Reinicio requerido",
                parent=self,
            )

    def _seleccionar_dispositivo(self, _event=None):
        seleccion = self.tabla_dispositivos.selection()
        self.dispositivo_seleccionado = seleccion[0] if seleccion else ""

    def _cargar_dispositivos(self, silencioso=False):
        for item in self.tabla_dispositivos.get_children():
            self.tabla_dispositivos.delete(item)
        self.dispositivo_seleccionado = ""
        try:
            if not CentralSession.active():
                raise ValueError("Debe iniciar sesión mediante la API central.")
            for row in CentralSession.client().list_devices():
                code = str(row.get("device_code") or "")
                self.tabla_dispositivos.insert(
                    "",
                    "end",
                    iid=code,
                    values=(
                        code,
                        row.get("name") or "",
                        row.get("status") or "",
                        row.get("operating_system") or "",
                        row.get("app_version") or "",
                        str(row.get("last_seen_at") or "").replace("T", " "),
                    ),
                )
        except Exception as error:
            if not silencioso:
                Mensaje.error(
                    "No fue posible consultar dispositivos. La operación requiere una "
                    f"sesión central con permisos administrativos.\n\n{error}",
                    parent=self,
                )

    def _cambiar_estado_dispositivo(self, estado):
        if not self.dispositivo_seleccionado:
            return Mensaje.seleccion_requerida("dispositivo", parent=self)
        try:
            CentralSession.client().update_device_status(
                self.dispositivo_seleccionado,
                estado,
            )
            self._cargar_dispositivos()
            Mensaje.exito(
                f"Dispositivo actualizado a {estado}.",
                parent=self,
            )
        except Exception as error:
            Mensaje.error(str(error), titulo="Dispositivo no actualizado", parent=self)
