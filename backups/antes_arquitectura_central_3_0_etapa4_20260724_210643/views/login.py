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
from controllers.seguridad import ControllerSeguridad
from views.components.mensaje import Mensaje


class VentanaLogin(ctk.CTk):
    """Ventana de acceso adaptable a pantallas pequeñas y escalado Retina."""

    def __init__(self):
        super().__init__()
        self.controlador = ControllerSeguridad()
        self.usuario_autenticado = False
        self.es_configuracion_inicial = self.controlador.requiere_configuracion_inicial()

        self.title("Acceso - MAININ Workforce Planner")
        self.configure(fg_color=FONDO_GENERAL)
        self.protocol("WM_DELETE_WINDOW", self._cerrar)

        self._configurar_dimension_responsiva()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._crear_interfaz()
        self.after(100, self._centrar)
        self.after(180, self._enfocar_primer_campo)

    def _configurar_dimension_responsiva(self):
        ancho_pantalla = max(640, self.winfo_screenwidth())
        alto_pantalla = max(600, self.winfo_screenheight())

        ancho_deseado = 610 if self.es_configuracion_inicial else 540
        alto_deseado = 760 if self.es_configuracion_inicial else 520

        ancho = min(ancho_deseado, max(480, ancho_pantalla - 80))
        alto = min(alto_deseado, max(500, alto_pantalla - 110))

        self.geometry(f"{ancho}x{alto}")
        self.minsize(min(480, ancho), min(500, alto))
        self.resizable(True, True)

    def _centrar(self):
        self.update_idletasks()
        x = max(0, (self.winfo_screenwidth() - self.winfo_width()) // 2)
        y = max(0, (self.winfo_screenheight() - self.winfo_height()) // 2)
        self.geometry(f"+{x}+{y}")

    def _crear_interfaz(self):
        contenedor = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=14,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        contenedor.grid(row=0, column=0, sticky="nsew", padx=22, pady=22)
        contenedor.grid_columnconfigure(0, weight=1)
        contenedor.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            contenedor,
            text="MAININ WORKFORCE PLANNER",
            font=("Arial", 23, "bold"),
            text_color=AZUL_PRINCIPAL,
        ).grid(row=0, column=0, padx=26, pady=(24, 4))

        subtitulo = (
            "Configuración del primer administrador"
            if self.es_configuracion_inicial
            else "Inicio de sesión"
        )
        ctk.CTkLabel(
            contenedor,
            text=subtitulo,
            font=("Arial", 15),
            text_color=GRIS_TEXTO,
        ).grid(row=1, column=0, padx=26, pady=(0, 14))

        # El formulario es desplazable, pero el botón principal permanece fijo.
        contenido = ctk.CTkScrollableFrame(
            contenedor,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=GRIS_BORDE,
            scrollbar_button_hover_color=AZUL_SECUNDARIO,
        )
        contenido.grid(row=2, column=0, sticky="nsew", padx=(18, 10), pady=(0, 4))
        contenido.grid_columnconfigure(0, weight=1)

        self.campos = {}
        fila = 0
        if self.es_configuracion_inicial:
            fila = self._campo(contenido, fila, "Nombres", "nombres")
            fila = self._campo(contenido, fila, "Apellidos", "apellidos")
            fila = self._campo(contenido, fila, "Correo (opcional)", "correo")

        fila = self._campo(contenido, fila, "Usuario", "usuario")
        fila = self._campo(contenido, fila, "Contraseña", "password", mostrar="•")

        if self.es_configuracion_inicial:
            fila = self._campo(
                contenido,
                fila,
                "Confirmar contraseña",
                "confirmar",
                mostrar="•",
            )

        ctk.CTkLabel(
            contenido,
            text=(
                "Complete los datos y presione Crear administrador. "
                "Después se abrirá automáticamente la aplicación."
                if self.es_configuracion_inicial
                else "Ingrese con un usuario activo del sistema."
            ),
            font=("Arial", 11),
            text_color=GRIS_TEXTO,
            wraplength=430,
            justify="center",
        ).grid(row=fila, column=0, sticky="ew", padx=24, pady=(12, 16))

        pie = ctk.CTkFrame(contenedor, fg_color="transparent")
        pie.grid(row=3, column=0, sticky="ew", padx=24, pady=(8, 20))
        pie.grid_columnconfigure(0, weight=1)

        texto_boton = "Crear administrador" if self.es_configuracion_inicial else "Ingresar"
        self.boton_principal = ctk.CTkButton(
            pie,
            text=texto_boton,
            command=self._procesar,
            height=44,
            fg_color=AZUL_SECUNDARIO,
            hover_color=AZUL_PRINCIPAL,
            text_color=BLANCO,
            font=("Arial", 14, "bold"),
        )
        self.boton_principal.grid(row=0, column=0, sticky="ew", padx=18)

        ctk.CTkLabel(
            pie,
            text="Acceso local protegido · MAININ Workforce Planner",
            font=("Arial", 10),
            text_color=GRIS_TEXTO,
        ).grid(row=1, column=0, pady=(8, 0))

        self.bind("<Return>", lambda _e: self._procesar())
        self.bind("<Escape>", lambda _e: self._cerrar())

    def _campo(self, master, fila, etiqueta, clave, mostrar=None):
        ctk.CTkLabel(
            master,
            text=etiqueta,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=fila, column=0, sticky="ew", padx=30, pady=(5, 4))

        entrada = ctk.CTkEntry(master, height=40, show=mostrar or "")
        entrada.grid(row=fila + 1, column=0, sticky="ew", padx=30, pady=(0, 8))
        self.campos[clave] = entrada
        return fila + 2

    def _enfocar_primer_campo(self):
        clave = "nombres" if self.es_configuracion_inicial else "usuario"
        entrada = self.campos.get(clave)
        if entrada is not None:
            entrada.focus_set()

    def _procesar(self):
        try:
            self.boton_principal.configure(state="disabled")
            usuario = self.campos["usuario"].get().strip()
            password = self.campos["password"].get()

            if self.es_configuracion_inicial:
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
            self.boton_principal.configure(state="normal")
            Mensaje.error(str(error), titulo="Acceso no autorizado", parent=self)

    def _cerrar(self):
        self.usuario_autenticado = False
        self.destroy()
