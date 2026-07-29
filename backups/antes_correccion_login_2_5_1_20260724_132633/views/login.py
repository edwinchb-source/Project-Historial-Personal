import customtkinter as ctk

from assets.colores import AZUL_PRINCIPAL, AZUL_SECUNDARIO, BLANCO, FONDO_GENERAL, FONDO_PANEL, GRIS_BORDE, GRIS_OSCURO, GRIS_TEXTO
from controllers.seguridad import ControllerSeguridad
from views.components.mensaje import Mensaje


class VentanaLogin(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.controlador = ControllerSeguridad()
        self.usuario_autenticado = False
        self.title("Acceso - MAININ Workforce Planner")
        self.geometry("560x650" if self.controlador.requiere_configuracion_inicial() else "520x500")
        self.resizable(False, False)
        self.configure(fg_color=FONDO_GENERAL)
        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._crear_interfaz()
        self.after(100, self._centrar)

    def _centrar(self):
        self.update_idletasks()
        x = max(0, (self.winfo_screenwidth() - self.winfo_width()) // 2)
        y = max(0, (self.winfo_screenheight() - self.winfo_height()) // 2)
        self.geometry(f"+{x}+{y}")

    def _crear_interfaz(self):
        contenedor = ctk.CTkFrame(self, fg_color=FONDO_PANEL, corner_radius=14, border_width=1, border_color=GRIS_BORDE)
        contenedor.grid(row=0, column=0, sticky="nsew", padx=28, pady=28)
        contenedor.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(contenedor, text="MAININ WORKFORCE PLANNER", font=("Arial", 23, "bold"), text_color=AZUL_PRINCIPAL).grid(row=0, column=0, padx=30, pady=(30, 4))
        es_inicial = self.controlador.requiere_configuracion_inicial()
        subtitulo = "Configuración del primer administrador" if es_inicial else "Inicio de sesión"
        ctk.CTkLabel(contenedor, text=subtitulo, font=("Arial", 15), text_color=GRIS_TEXTO).grid(row=1, column=0, padx=30, pady=(0, 24))

        self.campos = {}
        fila = 2
        if es_inicial:
            fila = self._campo(contenedor, fila, "Nombres", "nombres")
            fila = self._campo(contenedor, fila, "Apellidos", "apellidos")
            fila = self._campo(contenedor, fila, "Correo (opcional)", "correo")
        fila = self._campo(contenedor, fila, "Usuario", "usuario")
        fila = self._campo(contenedor, fila, "Contraseña", "password", mostrar="•")
        if es_inicial:
            fila = self._campo(contenedor, fila, "Confirmar contraseña", "confirmar", mostrar="•")

        texto_boton = "Crear administrador" if es_inicial else "Ingresar"
        ctk.CTkButton(
            contenedor, text=texto_boton, command=self._procesar,
            height=42, fg_color=AZUL_SECUNDARIO, hover_color=AZUL_PRINCIPAL,
            text_color=BLANCO, font=("Arial", 14, "bold")
        ).grid(row=fila, column=0, sticky="ew", padx=42, pady=(24, 12))
        ctk.CTkLabel(
            contenedor,
            text="Acceso local protegido. La centralización multiusuario se realizará en la siguiente fase.",
            font=("Arial", 11), text_color=GRIS_TEXTO, wraplength=390, justify="center"
        ).grid(row=fila+1, column=0, padx=30, pady=(0, 24))
        self.bind("<Return>", lambda _e: self._procesar())

    def _campo(self, master, fila, etiqueta, clave, mostrar=None):
        ctk.CTkLabel(master, text=etiqueta, text_color=GRIS_OSCURO, anchor="w").grid(row=fila, column=0, sticky="ew", padx=42, pady=(5, 4))
        entrada = ctk.CTkEntry(master, height=38, show=mostrar or "")
        entrada.grid(row=fila+1, column=0, sticky="ew", padx=42, pady=(0, 6))
        self.campos[clave] = entrada
        return fila + 2

    def _procesar(self):
        try:
            usuario = self.campos["usuario"].get().strip()
            password = self.campos["password"].get()
            if self.controlador.requiere_configuracion_inicial():
                if password != self.campos["confirmar"].get():
                    raise ValueError("Las contraseñas no coinciden.")
                self.controlador.crear_administrador_inicial(
                    usuario=usuario,
                    password=password,
                    nombres=self.campos["nombres"].get(),
                    apellidos=self.campos["apellidos"].get(),
                    correo=self.campos["correo"].get(),
                )
            datos = self.controlador.autenticar(usuario, password)
            if not datos:
                raise ValueError("Usuario o contraseña incorrectos, o usuario inactivo.")
            self.usuario_autenticado = True
            self.destroy()
        except Exception as error:
            Mensaje.error(str(error), titulo="Acceso no autorizado", parent=self)

    def _cerrar(self):
        self.usuario_autenticado = False
        self.destroy()
