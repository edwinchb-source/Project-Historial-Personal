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
    ROJO_ALERTA,
)
from controllers.seguridad import ControllerSeguridad
from services.connection_config import ConnectionConfigService
from views.components.mensaje import Mensaje
from views.components.usuario_form import UsuarioForm


class AdministracionView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL, corner_radius=0)
        self.controlador = ControllerSeguridad()
        self.central = ConnectionConfigService.load().is_central
        self.usuario_seleccionado = None
        self.dispositivo_seleccionado = None
        self.sesion_seleccionada = None
        self.roles_por_codigo = {}
        self.permisos_checks = {}
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._crear_interfaz()
        self._cargar_usuarios()
        self._cargar_auditoria()
        if self.central:
            self._cargar_roles()
            self._cargar_dispositivos()
            self._cargar_sesiones()

    def _crear_interfaz(self):
        ctk.CTkLabel(
            self,
            text="Administración Central, Usuarios y Auditoría",
            font=("Arial", 26, "bold"),
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 4))
        texto = (
            "Controla usuarios, roles, permisos, dispositivos, sesiones y trazabilidad central."
            if self.central
            else "Controla accesos locales, roles y trazabilidad de acciones de seguridad."
        )
        ctk.CTkLabel(
            self,
            text=texto,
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
        self.tabs.add("Usuarios")
        if self.central:
            self.tabs.add("Roles y permisos")
            self.tabs.add("Dispositivos")
            self.tabs.add("Sesiones")
        self.tabs.add("Auditoría")
        self._crear_tab_usuarios(self.tabs.tab("Usuarios"))
        if self.central:
            self._crear_tab_roles(self.tabs.tab("Roles y permisos"))
            self._crear_tab_dispositivos(self.tabs.tab("Dispositivos"))
            self._crear_tab_sesiones(self.tabs.tab("Sesiones"))
        self._crear_tab_auditoria(self.tabs.tab("Auditoría"))

    def _crear_tab_usuarios(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)
        acciones = ctk.CTkFrame(tab, fg_color="transparent")
        acciones.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkButton(
            acciones,
            text="Nuevo usuario",
            command=self._nuevo,
            fg_color=AZUL_SECUNDARIO,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Editar",
            command=self._editar,
            fg_color=AZUL_SECUNDARIO,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Restablecer contraseña",
            command=self._restablecer,
            fg_color=AZUL_SECUNDARIO,
        ).pack(side="left", padx=4)
        if self.central:
            ctk.CTkButton(
                acciones,
                text="Revocar sus sesiones",
                command=self._revocar_sesiones_usuario,
                fg_color=ROJO_ALERTA,
            ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Actualizar",
            command=self._cargar_usuarios,
            fg_color="#607D8B",
        ).pack(side="left", padx=4)
        columnas = ("id", "usuario", "nombre", "rol", "estado", "ultimo")
        self.tabla_usuarios = ttk.Treeview(tab, columns=columnas, show="headings")
        titulos = {
            "id": "ID",
            "usuario": "Usuario",
            "nombre": "Apellidos y nombres",
            "rol": "Rol",
            "estado": "Estado",
            "ultimo": "Último acceso",
        }
        anchos = {
            "id": 60,
            "usuario": 150,
            "nombre": 300,
            "rol": 150,
            "estado": 100,
            "ultimo": 190,
        }
        for col in columnas:
            self.tabla_usuarios.heading(col, text=titulos[col])
            self.tabla_usuarios.column(col, width=anchos[col], anchor="w")
        self.tabla_usuarios.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.tabla_usuarios.bind("<<TreeviewSelect>>", self._seleccionar_usuario)

    def _crear_tab_roles(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)
        cabecera = ctk.CTkFrame(tab, fg_color="transparent")
        cabecera.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 4))
        ctk.CTkLabel(cabecera, text="Rol", text_color=GRIS_OSCURO).pack(side="left", padx=(0, 8))
        self.combo_rol_permisos = ctk.CTkComboBox(
            cabecera,
            values=["—"],
            state="readonly",
            width=260,
            command=lambda _value: self._cargar_permisos_rol(),
        )
        self.combo_rol_permisos.pack(side="left", padx=4)
        ctk.CTkButton(
            cabecera,
            text="Guardar permisos",
            command=self._guardar_permisos_rol,
            fg_color=AZUL_SECUNDARIO,
        ).pack(side="left", padx=8)
        ctk.CTkButton(
            cabecera,
            text="Actualizar",
            command=self._cargar_roles,
            fg_color="#607D8B",
        ).pack(side="left", padx=4)
        self.etiqueta_rol = ctk.CTkLabel(
            tab,
            text="Seleccione un rol. El rol ADMINISTRADOR está protegido.",
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.etiqueta_rol.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 6))
        self.marco_permisos = ctk.CTkScrollableFrame(
            tab,
            fg_color=FONDO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        self.marco_permisos.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.marco_permisos.grid_columnconfigure(0, weight=1)

    def _crear_tab_dispositivos(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)
        acciones = ctk.CTkFrame(tab, fg_color="transparent")
        acciones.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkButton(
            acciones,
            text="Autorizar",
            command=lambda: self._cambiar_dispositivo("AUTORIZADO"),
            fg_color=AZUL_SECUNDARIO,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Marcar pendiente",
            command=lambda: self._cambiar_dispositivo("PENDIENTE"),
            fg_color="#607D8B",
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Bloquear",
            command=lambda: self._cambiar_dispositivo("BLOQUEADO"),
            fg_color=ROJO_ALERTA,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Actualizar",
            command=self._cargar_dispositivos,
            fg_color="#607D8B",
        ).pack(side="left", padx=4)
        columnas = ("codigo", "nombre", "sistema", "version", "estado", "ultimo")
        self.tabla_dispositivos = ttk.Treeview(tab, columns=columnas, show="headings")
        titulos = {
            "codigo": "Código del dispositivo",
            "nombre": "Equipo",
            "sistema": "Sistema operativo",
            "version": "Versión",
            "estado": "Estado",
            "ultimo": "Última conexión",
        }
        anchos = {"codigo": 260, "nombre": 180, "sistema": 260, "version": 160, "estado": 110, "ultimo": 190}
        for col in columnas:
            self.tabla_dispositivos.heading(col, text=titulos[col])
            self.tabla_dispositivos.column(col, width=anchos[col], anchor="w")
        self.tabla_dispositivos.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.tabla_dispositivos.bind("<<TreeviewSelect>>", self._seleccionar_dispositivo)

    def _crear_tab_sesiones(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)
        acciones = ctk.CTkFrame(tab, fg_color="transparent")
        acciones.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkButton(
            acciones,
            text="Revocar sesión seleccionada",
            command=self._revocar_sesion,
            fg_color=ROJO_ALERTA,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Actualizar",
            command=self._cargar_sesiones,
            fg_color="#607D8B",
        ).pack(side="left", padx=4)
        columnas = ("id", "usuario", "equipo", "creada", "vence", "estado")
        self.tabla_sesiones = ttk.Treeview(tab, columns=columnas, show="headings")
        titulos = {"id": "ID", "usuario": "Usuario", "equipo": "Dispositivo", "creada": "Creada", "vence": "Vence", "estado": "Estado"}
        anchos = {"id": 70, "usuario": 150, "equipo": 280, "creada": 190, "vence": 190, "estado": 110}
        for col in columnas:
            self.tabla_sesiones.heading(col, text=titulos[col])
            self.tabla_sesiones.column(col, width=anchos[col], anchor="w")
        self.tabla_sesiones.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.tabla_sesiones.bind("<<TreeviewSelect>>", self._seleccionar_sesion)

    def _crear_tab_auditoria(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)
        filtros = ctk.CTkFrame(tab, fg_color="transparent")
        filtros.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        filtros.grid_columnconfigure(0, weight=1)
        self.buscar_auditoria = ctk.CTkEntry(
            filtros,
            placeholder_text="Buscar usuario, módulo, acción o detalle",
        )
        self.buscar_auditoria.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkButton(
            filtros,
            text="Buscar",
            command=self._cargar_auditoria,
            fg_color=AZUL_SECUNDARIO,
        ).grid(row=0, column=1)
        columnas = ("fecha", "usuario", "modulo", "accion", "entidad", "registro", "detalle", "equipo")
        self.tabla_auditoria = ttk.Treeview(tab, columns=columnas, show="headings")
        titulos = {"fecha": "Fecha y hora", "usuario": "Usuario", "modulo": "Módulo", "accion": "Acción", "entidad": "Entidad", "registro": "Registro", "detalle": "Detalle", "equipo": "Equipo"}
        anchos = {"fecha": 170, "usuario": 120, "modulo": 120, "accion": 190, "entidad": 100, "registro": 90, "detalle": 360, "equipo": 180}
        for col in columnas:
            self.tabla_auditoria.heading(col, text=titulos[col])
            self.tabla_auditoria.column(col, width=anchos[col], anchor="w")
        self.tabla_auditoria.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

    def _cargar_usuarios(self):
        for item in self.tabla_usuarios.get_children():
            self.tabla_usuarios.delete(item)
        try:
            usuarios = self.controlador.listar_usuarios()
        except Exception as error:
            Mensaje.error(str(error), parent=self)
            return
        for u in usuarios:
            nombre = f"{u['apellidos']} {u['nombres']}".strip()
            self.tabla_usuarios.insert(
                "",
                "end",
                iid=str(u["idUsuario"]),
                values=(u["idUsuario"], u["usuario"], nombre, u["rol"], u["estado"], u.get("ultimoAcceso") or "—"),
            )
        self.usuario_seleccionado = None

    def _seleccionar_usuario(self, _event=None):
        seleccion = self.tabla_usuarios.selection()
        self.usuario_seleccionado = int(seleccion[0]) if seleccion else None

    def _nuevo(self):
        UsuarioForm(self, self.controlador, al_guardar=self._recargar_seguridad)

    def _editar(self):
        if not self.usuario_seleccionado:
            return Mensaje.seleccion_requerida("usuario", parent=self)
        datos = self.controlador.obtener_usuario(self.usuario_seleccionado)
        UsuarioForm(self, self.controlador, usuario=datos, al_guardar=self._recargar_seguridad)

    def _restablecer(self):
        if not self.usuario_seleccionado:
            return Mensaje.seleccion_requerida("usuario", parent=self)
        dialogo = ctk.CTkInputDialog(
            text="Ingrese la nueva contraseña (mínimo 8 caracteres):",
            title="Restablecer contraseña",
        )
        password = dialogo.get_input()
        if not password:
            return
        try:
            self.controlador.cambiar_password(self.usuario_seleccionado, password)
            Mensaje.exito(
                "Contraseña actualizada. Las sesiones anteriores del usuario fueron revocadas.",
                parent=self,
            )
            self._recargar_seguridad()
        except Exception as error:
            Mensaje.error(str(error), parent=self)

    def _revocar_sesiones_usuario(self):
        if not self.usuario_seleccionado:
            return Mensaje.seleccion_requerida("usuario", parent=self)
        try:
            result = self.controlador.revocar_sesiones_usuario(self.usuario_seleccionado)
            Mensaje.exito(
                f"Sesiones revocadas: {result.get('sessions_revoked', 0)}.",
                parent=self,
            )
            self._cargar_sesiones()
            self._cargar_auditoria()
        except Exception as error:
            Mensaje.error(str(error), parent=self)

    def _cargar_roles(self):
        try:
            roles = self.controlador.listar_roles()
            self.roles_por_codigo = {r["codigo"]: r for r in roles if r["estado"] == "ACTIVO"}
            valores = list(self.roles_por_codigo) or ["—"]
            self.combo_rol_permisos.configure(values=valores)
            actual = self.combo_rol_permisos.get()
            if actual not in self.roles_por_codigo:
                self.combo_rol_permisos.set(valores[0])
            self._cargar_permisos_rol()
        except Exception as error:
            Mensaje.error(str(error), parent=self)

    def _cargar_permisos_rol(self):
        for child in self.marco_permisos.winfo_children():
            child.destroy()
        self.permisos_checks = {}
        codigo = self.combo_rol_permisos.get()
        rol = self.roles_por_codigo.get(codigo)
        if not rol:
            return
        try:
            seleccionados = set(self.controlador.permisos_rol(rol["idRol"]))
            permisos = self.controlador.listar_permisos()
        except Exception as error:
            Mensaje.error(str(error), parent=self)
            return
        protegidos = codigo == "ADMINISTRADOR"
        self.etiqueta_rol.configure(
            text=(
                "El rol ADMINISTRADOR está protegido y conserva acceso completo."
                if protegidos
                else "Seleccione los permisos que tendrá el rol. Los cambios afectan el próximo inicio de sesión."
            )
        )
        fila = 0
        modulo_actual = None
        for permiso in permisos:
            if permiso.get("status") != "ACTIVO":
                continue
            modulo = permiso.get("module") or "GENERAL"
            if modulo != modulo_actual:
                ctk.CTkLabel(
                    self.marco_permisos,
                    text=modulo,
                    font=("Arial", 15, "bold"),
                    text_color=AZUL_PRINCIPAL,
                    anchor="w",
                ).grid(row=fila, column=0, sticky="ew", padx=12, pady=(12, 4))
                fila += 1
                modulo_actual = modulo
            variable = ctk.BooleanVar(value=permiso["code"] in seleccionados or protegidos)
            check = ctk.CTkCheckBox(
                self.marco_permisos,
                text=f"{permiso['code']} — {permiso.get('name') or permiso['code']}",
                variable=variable,
            )
            check.grid(row=fila, column=0, sticky="w", padx=22, pady=3)
            if protegidos:
                check.configure(state="disabled")
            self.permisos_checks[permiso["code"]] = variable
            fila += 1

    def _guardar_permisos_rol(self):
        codigo = self.combo_rol_permisos.get()
        rol = self.roles_por_codigo.get(codigo)
        if not rol:
            return
        if codigo == "ADMINISTRADOR":
            return Mensaje.advertencia(
                "Los permisos del administrador están protegidos.",
                parent=self,
            )
        codigos = [codigo_permiso for codigo_permiso, variable in self.permisos_checks.items() if variable.get()]
        try:
            self.controlador.actualizar_permisos_rol(rol["idRol"], codigos)
            Mensaje.exito("Permisos del rol actualizados correctamente.", parent=self)
            self._cargar_auditoria()
        except Exception as error:
            Mensaje.error(str(error), parent=self)

    def _cargar_dispositivos(self):
        if not hasattr(self, "tabla_dispositivos"):
            return
        for item in self.tabla_dispositivos.get_children():
            self.tabla_dispositivos.delete(item)
        try:
            rows = self.controlador.listar_dispositivos()
        except Exception as error:
            Mensaje.error(str(error), parent=self)
            return
        for row in rows:
            codigo = str(row.get("device_code") or "")
            self.tabla_dispositivos.insert(
                "",
                "end",
                iid=codigo,
                values=(
                    codigo,
                    row.get("name") or "",
                    row.get("operating_system") or "",
                    row.get("app_version") or "",
                    row.get("status") or "",
                    str(row.get("last_seen_at") or "").replace("T", " "),
                ),
            )
        self.dispositivo_seleccionado = None

    def _seleccionar_dispositivo(self, _event=None):
        seleccion = self.tabla_dispositivos.selection()
        self.dispositivo_seleccionado = seleccion[0] if seleccion else None

    def _cambiar_dispositivo(self, estado):
        if not self.dispositivo_seleccionado:
            return Mensaje.seleccion_requerida("dispositivo", parent=self)
        try:
            result = self.controlador.cambiar_estado_dispositivo(
                self.dispositivo_seleccionado,
                estado,
            )
            Mensaje.exito(
                f"Dispositivo actualizado a {result.get('status', estado)}. "
                f"Sesiones revocadas: {result.get('sessions_revoked', 0)}.",
                parent=self,
            )
            self._cargar_dispositivos()
            self._cargar_sesiones()
            self._cargar_auditoria()
        except Exception as error:
            Mensaje.error(str(error), parent=self)

    def _cargar_sesiones(self):
        if not hasattr(self, "tabla_sesiones"):
            return
        for item in self.tabla_sesiones.get_children():
            self.tabla_sesiones.delete(item)
        try:
            rows = self.controlador.listar_sesiones()
        except Exception as error:
            Mensaje.error(str(error), parent=self)
            return
        for row in rows:
            session_id = str(row.get("id") or "")
            self.tabla_sesiones.insert(
                "",
                "end",
                iid=session_id,
                values=(
                    session_id,
                    row.get("username") or "",
                    row.get("device_code") or "",
                    str(row.get("created_at") or "").replace("T", " "),
                    str(row.get("expires_at") or "").replace("T", " "),
                    row.get("status") or "",
                ),
            )
        self.sesion_seleccionada = None

    def _seleccionar_sesion(self, _event=None):
        seleccion = self.tabla_sesiones.selection()
        self.sesion_seleccionada = int(seleccion[0]) if seleccion else None

    def _revocar_sesion(self):
        if not self.sesion_seleccionada:
            return Mensaje.seleccion_requerida("sesión", parent=self)
        try:
            self.controlador.revocar_sesion(self.sesion_seleccionada)
            Mensaje.exito("Sesión revocada correctamente.", parent=self)
            self._cargar_sesiones()
            self._cargar_auditoria()
        except Exception as error:
            Mensaje.error(str(error), parent=self)

    def _cargar_auditoria(self):
        if not hasattr(self, "tabla_auditoria"):
            return
        for item in self.tabla_auditoria.get_children():
            self.tabla_auditoria.delete(item)
        texto = self.buscar_auditoria.get() if hasattr(self, "buscar_auditoria") else ""
        try:
            rows = self.controlador.listar_auditoria(500, texto)
        except Exception as error:
            Mensaje.error(str(error), parent=self)
            return
        for a in rows:
            self.tabla_auditoria.insert(
                "",
                "end",
                values=(
                    a["fechaHora"].replace("T", " "),
                    a["usuario"],
                    a["modulo"],
                    a["accion"],
                    a["entidad"],
                    a["registroId"],
                    a["detalle"],
                    a["equipo"],
                ),
            )

    def _recargar_seguridad(self):
        self._cargar_usuarios()
        if self.central:
            self._cargar_sesiones()
        self._cargar_auditoria()
