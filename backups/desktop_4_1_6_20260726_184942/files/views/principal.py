import customtkinter as ctk

from assets.colores import (
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_OSCURO,
    GRIS_TEXTO,
)

from assets.estilos import (
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    FUENTE_TITULO_VISTA,
    PADDING_GENERAL,
    RADIO_PANEL,
)

from controllers.dashboard import (
    ControllerDashboard,
)

from views.clientes import (
    ClientesView,
)

from views.unidad_minera import (
    UnidadMineraView,
)

from views.contratos import (

    ContratosView,

)

from views.especialidades import (
    EspecialidadesView,
)

from views.cargos import (

    CargosView,

)

from views.certificaciones import (
    CertificacionesView,
)

from views.colaboradores import (
    ColaboradoresView,
)

from views.proyectos import (
    ProyectosView,
)

from views.participaciones import (
    ParticipacionesView,
)

from views.importacion import (
    ImportacionView,
)

from views.cuadrilla import (
    CuadrillaView,
)

from views.reportes import (
    ReportesView,
)

from views.ranking import (
    RankingView,
)

from views.recomendador import (
    RecomendadorView,
)

from views.planes_guardados import (
    PlanesGuardadosView,
)

from views.habilitaciones import (
    HabilitacionesView,
)

from views.disponibilidad import (
    DisponibilidadView,
)

from views.reportes_gerenciales import (
    ReportesGerencialesView,
)

from views.backup import (
    BackupView,
)

from views.consultas import (
    ConsultasView,
)

from views.calidad_datos import (
    CalidadDatosView,
)

from views.catalogo_tecnico import (
    CatalogoTecnicoView,
)

from views.administracion import (
    AdministracionView,
)

from views.diagnostico import (
    DiagnosticoView,
)

from views.conexion_central import (
    ConexionCentralView,
)

from services.connection_config import ConnectionConfigService
from services.central_session import CentralSession

from views.dashboard import (

    DashboardView,

)

from views.components.barra_estado import (
    BarraEstado,
)

from views.components.barra_superior import (
    BarraSuperior,
)

from views.components.menu_lateral import (
    MenuLateral,
)

from views.components.mensaje import (
    Mensaje,
)

from views.components.panel_contenido import (
    PanelContenido,
)


class VentanaPrincipal(ctk.CTk):

    TITULOS = {
        "dashboard": "Dashboard Ejecutivo",
        "clientes": "Gestión de Clientes",
        "unidad_minera": "Unidades Mineras",
        "contratos": "Contratos",
        "especialidades": "Especialidades",
        "cargos": "Cargos",
        "certificaciones": "Certificaciones Técnicas",
        "colaboradores": "Colaboradores",
        "proyectos": "Proyectos",
        "participaciones": "Experiencias",
        "importacion": "Importación Masiva",
        "cuadrilla": "Asignación de Cuadrilla",
        "consultas": "Consultas",
        "ranking": "Ranking",
        "recomendador": "Planificador de Cuadrillas",
        "planes_guardados": "Planes Guardados",
        "habilitaciones": "Habilitaciones del Personal",
        "disponibilidad": "Disponibilidad del Personal",
        "calidad_datos": "Calidad de Datos",
        "catalogo_tecnico": "Catálogo Técnico Corporativo",
        "reportes": "Reportes",
        "reportes_gerenciales": "Reportes e Indicadores Gerenciales",
        "backup": "Copias de Seguridad",
        "diagnostico": "Estabilidad, Auditoría y Diagnóstico",
        "conexion_central": "Conexión Central",
        "administracion": "Administración y Seguridad",
    }

    def __init__(self):

        super().__init__()

        self.title(
            "MAININ Workforce Planner"
        )

        self.geometry(
            "1600x900"
        )

        self.minsize(
            1280,
            720,
        )

        self.configure(
            fg_color=FONDO_GENERAL,
        )

        self.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar_aplicacion,
        )

        self.grid_rowconfigure(
            1,
            weight=1,
        )

        self.grid_columnconfigure(
            1,
            weight=1,
        )

        self.vista_actual = None

        self.vistas = {}

        self._crear_barra_superior()

        self._crear_menu_lateral()

        self._crear_panel_contenido()

        self._crear_barra_estado()

        self.actualizar_barra_estado(
            "Sistema iniciado correctamente."
        )

        config = ConnectionConfigService.load()
        vista_inicial = "clientes" if config.is_central else "dashboard"
        self.after(
            100,
            lambda: self.menu_lateral.seleccionar(
                vista_inicial
            ),
        )

    # =====================================================
    # CONSTRUCCIÓN DE LA VENTANA
    # =====================================================

    def _crear_barra_superior(self):

        self.barra_superior = BarraSuperior(
            self
        )

        self.barra_superior.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="nsew",
        )

    def _crear_menu_lateral(self):

        self.menu_lateral = MenuLateral(
            self,
            al_navegar=self.mostrar_vista,
            al_salir=self.cerrar_aplicacion,
        )

        self.menu_lateral.grid(
            row=1,
            column=0,
            sticky="nsew",
        )

    def _crear_panel_contenido(self):

        self.panel_contenido = PanelContenido(
            self
        )

        self.panel_contenido.grid(
            row=1,
            column=1,
            sticky="nsew",
        )

    def _crear_barra_estado(self):

        self.barra_estado = BarraEstado(
            self
        )

        self.barra_estado.grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="nsew",
        )

    # =====================================================
    # NAVEGACIÓN
    # =====================================================

    def mostrar_vista(
        self,
        nombre_vista,
    ):

        if self.vista_actual == nombre_vista:
            return

        config = ConnectionConfigService.load()
        if config.is_central:
            permitidas = {
                "dashboard",
                "clientes",
                "unidad_minera",
                "contratos",
                "especialidades",
                "cargos",
                "catalogo_tecnico",
                "colaboradores",
                "proyectos",
                "participaciones",
                "certificaciones",
                "importacion",
                "cuadrilla",
                "consultas",
                "ranking",
                "recomendador",
                "planes_guardados",
                "habilitaciones",
                "disponibilidad",
                "calidad_datos",
                "reportes",
                "reportes_gerenciales",
                "backup",
                "administracion",
                "diagnostico",
                "conexion_central",
            }
            if nombre_vista not in permitidas:
                Mensaje.advertencia(
                    "Este módulo todavía no ha sido adaptado para la API central. "
                    "No se abrirá la base SQLite local para evitar mezclar fuentes de datos.\n\n"
                    "Vuelva a modo LOCAL desde Conexión central para utilizarlo.",
                    titulo="Módulo central pendiente",
                    parent=self,
                )
                self.actualizar_barra_estado(
                    f"Módulo bloqueado en {config.display_mode}: {self.TITULOS.get(nombre_vista, nombre_vista)}"
                )
                return

        try:

            vista = self._construir_vista(
                nombre_vista
            )

            self.panel_contenido.mostrar(
                vista
            )

            self.vista_actual = nombre_vista

            titulo = self.TITULOS.get(
                nombre_vista,
                "Módulo",
            )

            self.actualizar_barra_estado(
                f"Módulo activo: {titulo}"
            )

        except Exception as error:

            Mensaje.error(
                mensaje=(
                    "No fue posible abrir "
                    f"el módulo.\n\n{error}"
                ),
                titulo="Error de navegación",
                parent=self,
            )

    def _construir_vista(
        self,
        nombre_vista,
    ):

        if nombre_vista in self.vistas:

            return self.vistas[nombre_vista]

        if nombre_vista == "dashboard":

            controlador = ControllerDashboard()

            vista = DashboardView(
                self.panel_contenido,
                controlador,
            )

        elif nombre_vista == "clientes":

            vista = ClientesView(
                self.panel_contenido,
            )

        elif nombre_vista == "unidad_minera":

            vista = UnidadMineraView(
                self.panel_contenido,
            )

        elif nombre_vista == "contratos":

            vista = ContratosView(

                self.panel_contenido,

            )

        elif nombre_vista == "especialidades":

            vista = EspecialidadesView(
                self.panel_contenido,
            )

        elif nombre_vista == "cargos":

            vista = CargosView(

                self.panel_contenido,

            )

        elif nombre_vista == "certificaciones":

            vista = CertificacionesView(
                self.panel_contenido,
            )

        elif nombre_vista == "colaboradores":

            vista = ColaboradoresView(
                self.panel_contenido,
            )

        elif nombre_vista == "proyectos":

            vista = ProyectosView(
                self.panel_contenido,
            )

        elif nombre_vista == "participaciones":

            vista = ParticipacionesView(
                self.panel_contenido,
            )

        elif nombre_vista == "importacion":

            vista = ImportacionView(
                self.panel_contenido,
            )

        elif nombre_vista == "cuadrilla":

            vista = CuadrillaView(
                self.panel_contenido,
            )

        elif nombre_vista == "catalogo_tecnico":

            vista = CatalogoTecnicoView(
                self.panel_contenido,
            )

        elif nombre_vista == "calidad_datos":

            vista = CalidadDatosView(
                self.panel_contenido,
            )

        elif nombre_vista == "reportes":

            vista = ReportesView(
                self.panel_contenido,
            )

        elif nombre_vista == "ranking":

            vista = RankingView(
                self.panel_contenido,
            )

        elif nombre_vista == "recomendador":

            vista = RecomendadorView(
                self.panel_contenido,
            )

        elif nombre_vista == "planes_guardados":

            vista = PlanesGuardadosView(
                self.panel_contenido,
            )

        elif nombre_vista == "habilitaciones":

            vista = HabilitacionesView(
                self.panel_contenido,
            )

        elif nombre_vista == "disponibilidad":

            vista = DisponibilidadView(
                self.panel_contenido,
            )

        elif nombre_vista == "reportes_gerenciales":

            vista = ReportesGerencialesView(
                self.panel_contenido,
            )

        elif nombre_vista == "backup":

            vista = BackupView(
                self.panel_contenido,
            )

        elif nombre_vista == "consultas":

            vista = ConsultasView(
                self.panel_contenido,
            )

        elif nombre_vista == "diagnostico":

            vista = DiagnosticoView(
                self.panel_contenido,
            )

        elif nombre_vista == "conexion_central":

            vista = ConexionCentralView(
                self.panel_contenido,
            )

        elif nombre_vista == "administracion":

            vista = AdministracionView(
                self.panel_contenido,
            )

        else:

            titulo = self.TITULOS.get(
                nombre_vista,
                "Módulo",
            )

            vista = self._crear_vista_temporal(
                titulo,
                nombre_vista,
            )

        self.vistas[nombre_vista] = vista

        return vista

    # =====================================================
    # VISTA TEMPORAL
    # =====================================================

    def _crear_vista_temporal(
        self,
        titulo,
        nombre_vista,
    ):

        contenedor = ctk.CTkFrame(
            self.panel_contenido,
            fg_color=FONDO_GENERAL,
            corner_radius=0,
        )

        contenedor.grid_columnconfigure(
            0,
            weight=1,
        )

        contenedor.grid_rowconfigure(
            2,
            weight=1,
        )

        encabezado = ctk.CTkLabel(
            contenedor,
            text=titulo,
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        )

        encabezado.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(
                PADDING_GENERAL,
                8,
            ),
        )

        descripcion = ctk.CTkLabel(
            contenedor,
            text=(
                "Este módulo todavía no está "
                "integrado en la versión Desktop."
            ),
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )

        descripcion.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(
                0,
                16,
            ),
        )

        tarjeta = ctk.CTkFrame(
            contenedor,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )

        tarjeta.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=PADDING_GENERAL,
            pady=(
                0,
                PADDING_GENERAL,
            ),
        )

        tarjeta.grid_columnconfigure(
            0,
            weight=1,
        )

        tarjeta.grid_rowconfigure(
            0,
            weight=1,
        )

        mensaje = ctk.CTkLabel(
            tarjeta,
            text=(
                f"Vista activa: {titulo}\n\n"
                f"Identificador técnico: {nombre_vista}\n\n"
                "La navegación ya está operativa. "
                "La funcionalidad de este módulo "
                "se incorporará en los siguientes "
                "bloques de desarrollo."
            ),
            justify="center",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
        )

        mensaje.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=30,
            pady=80,
        )

        return contenedor

    # =====================================================
    # BARRA DE ESTADO
    # =====================================================

    def actualizar_barra_estado(
        self,
        mensaje,
    ):

        config = ConnectionConfigService.load()
        conectado = True if config.is_local else CentralSession.active()
        if hasattr(self.barra_estado, "actualizar_estado"):
            self.barra_estado.actualizar_estado(mensaje, conectado=conectado)
        elif hasattr(self.barra_estado, "actualizar"):
            self.barra_estado.actualizar(mensaje)

    # =====================================================
    # MÉTODOS PÚBLICOS
    # =====================================================

    def obtener_panel(self):

        return self.panel_contenido

    # =====================================================
    # CIERRE DEL SISTEMA
    # =====================================================

    def cerrar_aplicacion(self):

        respuesta = Mensaje.confirmar(
            mensaje=(
                "¿Desea cerrar MAININ "
                "Workforce Planner?"
            ),
            titulo="Cerrar aplicación",
            parent=self,
        )

        if respuesta:

            self.destroy()


# ==========================================================
# EJECUCIÓN DIRECTA
# ==========================================================

if __name__ == "__main__":

    ventana = VentanaPrincipal()

    ventana.mainloop()
