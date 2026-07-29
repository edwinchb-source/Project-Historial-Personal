import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

from assets.colores import AZUL_PRINCIPAL, AZUL_SECUNDARIO, FONDO_GENERAL, FONDO_PANEL, GRIS_BORDE, GRIS_OSCURO, GRIS_TEXTO, ROJO_ALERTA
from controllers.seguridad import ControllerSeguridad
from services.sesion_actual import SesionActual
from views.components.mensaje import Mensaje
from views.components.usuario_form import UsuarioForm


class AdministracionView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL, corner_radius=0)
        self.controlador = ControllerSeguridad()
        self.usuario_seleccionado = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._crear_interfaz()
        self._cargar_usuarios()
        self._cargar_auditoria()

    def _crear_interfaz(self):
        ctk.CTkLabel(self, text="Administración, Usuarios y Auditoría", font=("Arial", 26, "bold"), text_color=GRIS_OSCURO, anchor="w").grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 4))
        ctk.CTkLabel(self, text="Controla accesos locales, roles y trazabilidad de acciones de seguridad.", font=("Arial", 14), text_color=GRIS_TEXTO, anchor="w").grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 12))
        self.tabs = ctk.CTkTabview(self, fg_color=FONDO_PANEL, border_width=1, border_color=GRIS_BORDE)
        self.tabs.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.tabs.add("Usuarios")
        self.tabs.add("Auditoría")
        self._crear_tab_usuarios(self.tabs.tab("Usuarios"))
        self._crear_tab_auditoria(self.tabs.tab("Auditoría"))

    def _crear_tab_usuarios(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)
        acciones = ctk.CTkFrame(tab, fg_color="transparent")
        acciones.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkButton(acciones, text="Nuevo usuario", command=self._nuevo, fg_color=AZUL_SECUNDARIO).pack(side="left", padx=4)
        ctk.CTkButton(acciones, text="Editar", command=self._editar, fg_color=AZUL_SECUNDARIO).pack(side="left", padx=4)
        ctk.CTkButton(acciones, text="Restablecer contraseña", command=self._restablecer, fg_color=AZUL_SECUNDARIO).pack(side="left", padx=4)
        ctk.CTkButton(acciones, text="Actualizar", command=self._cargar_usuarios, fg_color="#607D8B").pack(side="left", padx=4)
        columnas = ("id", "usuario", "nombre", "rol", "estado", "ultimo")
        self.tabla_usuarios = ttk.Treeview(tab, columns=columnas, show="headings")
        titulos = {"id":"ID", "usuario":"Usuario", "nombre":"Apellidos y nombres", "rol":"Rol", "estado":"Estado", "ultimo":"Último acceso"}
        anchos = {"id":60, "usuario":150, "nombre":300, "rol":150, "estado":100, "ultimo":170}
        for col in columnas:
            self.tabla_usuarios.heading(col, text=titulos[col])
            self.tabla_usuarios.column(col, width=anchos[col], anchor="w")
        self.tabla_usuarios.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.tabla_usuarios.bind("<<TreeviewSelect>>", self._seleccionar_usuario)

    def _crear_tab_auditoria(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)
        filtros = ctk.CTkFrame(tab, fg_color="transparent")
        filtros.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        filtros.grid_columnconfigure(0, weight=1)
        self.buscar_auditoria = ctk.CTkEntry(filtros, placeholder_text="Buscar usuario, módulo, acción o detalle")
        self.buscar_auditoria.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkButton(filtros, text="Buscar", command=self._cargar_auditoria, fg_color=AZUL_SECUNDARIO).grid(row=0, column=1)
        columnas = ("fecha", "usuario", "modulo", "accion", "entidad", "registro", "detalle", "equipo")
        self.tabla_auditoria = ttk.Treeview(tab, columns=columnas, show="headings")
        titulos = {"fecha":"Fecha y hora", "usuario":"Usuario", "modulo":"Módulo", "accion":"Acción", "entidad":"Entidad", "registro":"Registro", "detalle":"Detalle", "equipo":"Equipo"}
        anchos = {"fecha":160, "usuario":120, "modulo":120, "accion":170, "entidad":100, "registro":90, "detalle":360, "equipo":160}
        for col in columnas:
            self.tabla_auditoria.heading(col, text=titulos[col])
            self.tabla_auditoria.column(col, width=anchos[col], anchor="w")
        self.tabla_auditoria.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

    def _cargar_usuarios(self):
        for item in self.tabla_usuarios.get_children():
            self.tabla_usuarios.delete(item)
        for u in self.controlador.listar_usuarios():
            nombre = f"{u['apellidos']} {u['nombres']}".strip()
            self.tabla_usuarios.insert("", "end", iid=str(u["idUsuario"]), values=(u["idUsuario"], u["usuario"], nombre, u["rol"], u["estado"], u.get("ultimoAcceso") or "—"))
        self.usuario_seleccionado = None

    def _seleccionar_usuario(self, _event=None):
        seleccion = self.tabla_usuarios.selection()
        self.usuario_seleccionado = int(seleccion[0]) if seleccion else None

    def _nuevo(self):
        UsuarioForm(self, self.controlador, al_guardar=self._cargar_usuarios)

    def _editar(self):
        if not self.usuario_seleccionado:
            return Mensaje.seleccion_requerida("usuario", parent=self)
        datos = self.controlador.obtener_usuario(self.usuario_seleccionado)
        UsuarioForm(self, self.controlador, usuario=datos, al_guardar=self._cargar_usuarios)

    def _restablecer(self):
        if not self.usuario_seleccionado:
            return Mensaje.seleccion_requerida("usuario", parent=self)
        dialogo = ctk.CTkInputDialog(text="Ingrese la nueva contraseña (mínimo 8 caracteres):", title="Restablecer contraseña")
        password = dialogo.get_input()
        if not password:
            return
        try:
            self.controlador.cambiar_password(self.usuario_seleccionado, password)
            Mensaje.exito("Contraseña actualizada correctamente.", parent=self)
            self._cargar_auditoria()
        except Exception as error:
            Mensaje.error(str(error), parent=self)

    def _cargar_auditoria(self):
        if not hasattr(self, "tabla_auditoria"):
            return
        for item in self.tabla_auditoria.get_children():
            self.tabla_auditoria.delete(item)
        texto = self.buscar_auditoria.get() if hasattr(self, "buscar_auditoria") else ""
        for a in self.controlador.listar_auditoria(500, texto):
            self.tabla_auditoria.insert("", "end", values=(a["fechaHora"].replace("T", " "), a["usuario"], a["modulo"], a["accion"], a["entidad"], a["registroId"], a["detalle"], a["equipo"]))
