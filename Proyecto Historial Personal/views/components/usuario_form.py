import customtkinter as ctk

from assets.colores import AZUL_PRINCIPAL, AZUL_SECUNDARIO, BLANCO, FONDO_PANEL, GRIS_BORDE, GRIS_OSCURO
from views.components.mensaje import Mensaje


class UsuarioForm(ctk.CTkToplevel):
    def __init__(self, master, controlador, usuario=None, al_guardar=None):
        super().__init__(master)
        self.controlador = controlador
        self.usuario = usuario
        self.al_guardar = al_guardar
        self.title("Editar usuario" if usuario else "Nuevo usuario")
        self.geometry("640x680" if not usuario else "640x600")
        self.minsize(600, 560)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.configure(fg_color=FONDO_PANEL)
        self.grid_columnconfigure(0, weight=1)
        self._crear()

    def _crear(self):
        titulo = "Editar usuario" if self.usuario else "Registrar usuario"
        ctk.CTkLabel(self, text=titulo, font=("Arial", 24, "bold"), text_color=AZUL_PRINCIPAL).grid(row=0, column=0, pady=(26, 18))
        cuerpo = ctk.CTkScrollableFrame(self, fg_color=FONDO_PANEL, border_width=1, border_color=GRIS_BORDE)
        cuerpo.grid(row=1, column=0, sticky="nsew", padx=26, pady=(0, 12))
        cuerpo.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.campos = {}
        datos = self.usuario or {}
        fila = 0
        fila = self._campo(cuerpo, fila, "Usuario", "usuario", datos.get("usuario", ""), bloqueado=bool(self.usuario))
        fila = self._campo(cuerpo, fila, "Nombres", "nombres", datos.get("nombres", ""))
        fila = self._campo(cuerpo, fila, "Apellidos", "apellidos", datos.get("apellidos", ""))
        fila = self._campo(cuerpo, fila, "Correo", "correo", datos.get("correo", ""))

        ctk.CTkLabel(cuerpo, text="Rol", text_color=GRIS_OSCURO, anchor="w").grid(row=fila, column=0, sticky="ew", padx=18, pady=(8, 4))
        roles = [r["codigo"] for r in self.controlador.listar_roles() if r["estado"] == "ACTIVO"]
        self.rol = ctk.CTkComboBox(cuerpo, values=roles, state="readonly")
        self.rol.grid(row=fila+1, column=0, sticky="ew", padx=18, pady=(0, 6))
        self.rol.set(datos.get("rol") or (roles[0] if roles else "CONSULTA"))
        fila += 2

        ctk.CTkLabel(cuerpo, text="Estado", text_color=GRIS_OSCURO, anchor="w").grid(row=fila, column=0, sticky="ew", padx=18, pady=(8, 4))
        self.estado = ctk.CTkComboBox(cuerpo, values=["ACTIVO", "INACTIVO"], state="readonly")
        self.estado.grid(row=fila+1, column=0, sticky="ew", padx=18, pady=(0, 6))
        self.estado.set(datos.get("estado") or "ACTIVO")
        fila += 2

        if not self.usuario:
            fila = self._campo(cuerpo, fila, "Contraseña inicial", "password", "", mostrar="•")
            fila = self._campo(cuerpo, fila, "Confirmar contraseña", "confirmar", "", mostrar="•")

        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.grid(row=2, column=0, sticky="ew", padx=26, pady=(0, 22))
        pie.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(pie, text="Cancelar", command=self.destroy, fg_color="#607D8B").grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkButton(pie, text="Guardar", command=self._guardar, fg_color=AZUL_SECUNDARIO, hover_color=AZUL_PRINCIPAL, text_color=BLANCO).grid(row=0, column=1, sticky="ew", padx=(8, 0))

    def _campo(self, master, fila, etiqueta, clave, valor, bloqueado=False, mostrar=None):
        ctk.CTkLabel(master, text=etiqueta, text_color=GRIS_OSCURO, anchor="w").grid(row=fila, column=0, sticky="ew", padx=18, pady=(8, 4))
        entrada = ctk.CTkEntry(master, show=mostrar or "")
        entrada.grid(row=fila+1, column=0, sticky="ew", padx=18, pady=(0, 6))
        entrada.insert(0, str(valor or ""))
        if bloqueado:
            entrada.configure(state="disabled")
        self.campos[clave] = entrada
        return fila + 2

    def _guardar(self):
        try:
            datos = {
                "nombres": self.campos["nombres"].get(),
                "apellidos": self.campos["apellidos"].get(),
                "correo": self.campos["correo"].get(),
                "rol_codigo": self.rol.get(),
                "estado": self.estado.get(),
            }
            if self.usuario:
                self.controlador.actualizar_usuario(id_usuario=self.usuario["idUsuario"], **datos)
            else:
                password = self.campos["password"].get()
                if password != self.campos["confirmar"].get():
                    raise ValueError("Las contraseñas no coinciden.")
                self.controlador.crear_usuario(
                    usuario=self.campos["usuario"].get(),
                    password=password,
                    nombres=datos["nombres"],
                    apellidos=datos["apellidos"],
                    correo=datos["correo"],
                    rol_codigo=datos["rol_codigo"],
                )
            Mensaje.exito("Usuario guardado correctamente.", parent=self)
            if self.al_guardar:
                self.al_guardar()
            self.destroy()
        except Exception as error:
            Mensaje.error(str(error), titulo="No fue posible guardar", parent=self)
