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
from services.connection_config import ConnectionConfigService
from views.components.mensaje import Mensaje
from views.configuracion_conexion import ConfiguracionConexionDialog


class VentanaLogin(ctk.CTk):
    """Ventana de acceso local o central, adaptable a pantallas pequeñas."""

    def __init__(self):
        super().__init__()
        self.controlador = ControllerSeguridad()
        self.usuario_autenticado = False
        self.config = ConnectionConfigService.load()
        self.es_configuracion_inicial = self.controlador.requiere_configuracion_inicial()

        self.title("Acceso - Workforce Planner")
        self.configure(fg_color=FONDO_GENERAL)
        self.protocol("WM_DELETE_WINDOW", self._cerrar)

        self._configurar_dimension_responsiva()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._after_ids = []
        self._crear_interfaz()
        self._programar(100, self._centrar)
        self._programar(180, self._enfocar_primer_campo)


    def _programar(self, milisegundos, callback):
        identificador = self.after(milisegundos, callback)
        self._after_ids.append(identificador)
        return identificador

    def _cancelar_callbacks_propios(self):
        for identificador in list(getattr(self, "_after_ids", [])):
            try:
                self.after_cancel(identificador)
            except Exception:
                pass
        self._after_ids = []

    def _finalizar_ventana(self, autenticado):
        self.usuario_autenticado = bool(autenticado)
        self._cancelar_callbacks_propios()
        try:
            self.quit()
        except Exception:
            pass

    def _configurar_dimension_responsiva(self):
        ancho_pantalla = max(640, self.winfo_screenwidth())
        alto_pantalla = max(600, self.winfo_screenheight())
        ancho_deseado = 610 if self.es_configuracion_inicial else 560
        alto_deseado = 780 if self.es_configuracion_inicial else 610
        ancho = min(ancho_deseado, max(480, ancho_pantalla - 80))
        alto = min(alto_deseado, max(520, alto_pantalla - 110))
        self.geometry(f"{ancho}x{alto}")
        self.minsize(min(480, ancho), min(520, alto))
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
        contenedor.grid_rowconfigure(4, weight=1)

        ctk.CTkLabel(
            contenedor,
            text="Workforce Planner",
            font=("Arial", 23, "bold"),
            text_color=AZUL_PRINCIPAL,
        ).grid(row=0, column=0, padx=26, pady=(24, 4))
        ctk.CTkLabel(
            contenedor,
            text="Empujar · Sostener · Mantener",
            font=("Arial", 12, "bold"),
            text_color=AZUL_SECUNDARIO,
        ).grid(row=1, column=0, padx=26, pady=(0, 8))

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
        ).grid(row=2, column=0, padx=26, pady=(0, 8))

        modo_color = "#2E7D32" if self.config.is_local else "#EF6C00"
        ctk.CTkLabel(
            contenedor,
            text=f"Modo activo: {self.config.display_mode}",
            font=("Arial", 12, "bold"),
            text_color=modo_color,
        ).grid(row=3, column=0, padx=26, pady=(0, 10))

        contenido = ctk.CTkScrollableFrame(
            contenedor,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=GRIS_BORDE,
            scrollbar_button_hover_color=AZUL_SECUNDARIO,
        )
        contenido.grid(row=4, column=0, sticky="nsew", padx=(18, 10), pady=(0, 4))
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

        descripcion = (
            "Complete los datos y presione Crear administrador. Después se abrirá "
            "automáticamente la aplicación."
            if self.es_configuracion_inicial
            else (
                "Ingrese con un usuario de la base local."
                if self.config.is_local
                else f"La autenticación se realizará mediante {self.config.api_url}."
            )
        )
        ctk.CTkLabel(
            contenido,
            text=descripcion,
            font=("Arial", 11),
            text_color=GRIS_TEXTO,
            wraplength=450,
            justify="center",
        ).grid(row=fila, column=0, sticky="ew", padx=24, pady=(12, 16))

        pie = ctk.CTkFrame(contenedor, fg_color="transparent")
        pie.grid(row=5, column=0, sticky="ew", padx=24, pady=(8, 20))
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

        ctk.CTkButton(
            pie,
            text="Configurar conexión",
            command=self._configurar_conexion,
            height=36,
            fg_color="#607D8B",
        ).grid(row=1, column=0, sticky="ew", padx=18, pady=(8, 0))

        ctk.CTkLabel(
            pie,
            text=(
                "Acceso local protegido · Workforce Planner"
                if self.config.is_local
                else f"Acceso central protegido · {self.config.display_mode}"
            ),
            font=("Arial", 10),
            text_color=GRIS_TEXTO,
        ).grid(row=2, column=0, pady=(8, 0))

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

    def _configurar_conexion(self):
        dialogo = ConfiguracionConexionDialog(self)
        self.wait_window(dialogo)
        if dialogo.changed:
            self.config = ConnectionConfigService.load()
            self.es_configuracion_inicial = self.controlador.requiere_configuracion_inicial()
            for widget in self.winfo_children():
                widget.destroy()
            self._configurar_dimension_responsiva()
            self._crear_interfaz()
            self._programar(100, self._centrar)
            self._programar(160, self._enfocar_primer_campo)

    def _procesar(self):
        try:
            self.boton_principal.configure(state="disabled")
            usuario = self.campos["usuario"].get().strip()
            password = self.campos["password"].get()
            if not usuario or not password:
                raise ValueError("Ingrese usuario y contraseña.")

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

            self._finalizar_ventana(True)
        except Exception as error:
            self.boton_principal.configure(state="normal")
            Mensaje.error(str(error), titulo="Acceso no autorizado", parent=self)

    def _cerrar(self):
        self._finalizar_ventana(False)
