import customtkinter as ctk

from assets.colores import (
    AZUL_ACTIVO,
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
)
from assets.estilos import (
    ANCHO_MENU,
    FUENTE_MENU,
)


class MenuLateral(ctk.CTkFrame):

    OPCIONES = (
        ("Dashboard", "dashboard"),
        ("Clientes", "clientes"),
        ("Unidades mineras", "unidad_minera"),
        ("Contratos", "contratos"),
        ("Especialidades", "especialidades"),
        ("Cargos", "cargos"),
        ("Certificaciones", "certificaciones"),
        ("Catálogo Técnico", "catalogo_tecnico"),
        ("Colaboradores", "colaboradores"),
        ("Proyectos", "proyectos"),
        ("Experiencias", "participaciones"),
        ("Importación Excel", "importacion"),
        ("Asignación de Cuadrilla", "cuadrilla"),
        ("Consultas", "consultas"),
        ("Ranking", "ranking"),
        ("Planificador de Cuadrillas", "recomendador"),
        ("Calidad de Datos", "calidad_datos"),
        ("Reportes", "reportes"),
        ("Copias de Seguridad", "backup"),
    )

    def __init__(self, master, al_navegar, al_salir):
        super().__init__(
            master,
            width=ANCHO_MENU,
            corner_radius=0,
            fg_color=AZUL_PRINCIPAL,
        )

        self.al_navegar = al_navegar
        self.al_salir = al_salir
        self.botones = {}
        self.opcion_activa = None

        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.contenedor_opciones = ctk.CTkScrollableFrame(
            self,
            width=ANCHO_MENU - 12,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=AZUL_SECUNDARIO,
            scrollbar_button_hover_color=AZUL_ACTIVO,
        )
        self.contenedor_opciones.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 3),
            pady=(8, 4),
        )
        self.contenedor_opciones.grid_columnconfigure(0, weight=1)

        for fila, (texto, clave) in enumerate(self.OPCIONES):
            boton = ctk.CTkButton(
                self.contenedor_opciones,
                text=texto,
                command=lambda opcion=clave: self.seleccionar(opcion),
                height=38,
                corner_radius=6,
                fg_color="transparent",
                hover_color=AZUL_SECUNDARIO,
                text_color=BLANCO,
                anchor="w",
                font=FUENTE_MENU,
            )
            boton.grid(
                row=fila,
                column=0,
                sticky="ew",
                padx=9,
                pady=(2, 0),
            )
            self.botones[clave] = boton

        boton_salir = ctk.CTkButton(
            self,
            text="Salir",
            command=self.al_salir,
            height=42,
            corner_radius=6,
            fg_color=AZUL_SECUNDARIO,
            hover_color=AZUL_ACTIVO,
            text_color=BLANCO,
            font=FUENTE_MENU,
        )
        boton_salir.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=12,
            pady=(4, 14),
        )

    def seleccionar(self, opcion):
        if self.opcion_activa in self.botones:
            self.botones[self.opcion_activa].configure(
                fg_color="transparent"
            )

        self.opcion_activa = opcion

        if opcion in self.botones:
            self.botones[opcion].configure(
                fg_color=AZUL_ACTIVO
            )

        self.al_navegar(opcion)
