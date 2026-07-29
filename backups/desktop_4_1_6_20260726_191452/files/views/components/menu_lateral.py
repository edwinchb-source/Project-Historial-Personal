from pathlib import Path

import customtkinter as ctk

from assets.colores import AZUL_ACTIVO, AZUL_PRINCIPAL, AZUL_SECUNDARIO, BLANCO
from assets.estilos import ANCHO_MENU, FUENTE_MENU
from services.sesion_actual import SesionActual
from services.runtime_paths import resource_root


class MenuLateral(ctk.CTkFrame):
    OPCIONES_BASE = (
        ("Dashboard", "dashboard", "DASHBOARD.VER"),
        ("Clientes", "clientes", "CLIENTES.VER"),
        ("Unidades mineras", "unidad_minera", "UNIDADES.VER"),
        ("Contratos", "contratos", "CONTRATOS.VER"),
        ("Especialidades", "especialidades", "ESPECIALIDADES.VER"),
        ("Cargos", "cargos", "CARGOS.VER"),
        ("Catálogo Técnico", "catalogo_tecnico", "CATALOGO_TECNICO.VER"),
        ("Colaboradores", "colaboradores", "COLABORADORES.VER"),
        ("Proyectos", "proyectos", "PROYECTOS.VER"),
        ("Experiencias", "participaciones", "EXPERIENCIAS.VER"),
        ("Importación Excel", "importacion", "IMPORTACION.VER"),
        ("Asignación de Cuadrilla", "cuadrilla", "CUADRILLA.VER"),
        ("Consultas", "consultas", "CONSULTAS.VER"),
        ("Ranking", "ranking", "RANKING.VER"),
        ("Planificador de Cuadrillas", "recomendador", "PLANIFICADOR.VER"),
        ("Planes guardados", "planes_guardados", "PLANIFICADOR.VER"),
        ("Habilitaciones", "habilitaciones", "CERTIFICACIONES.VER"),
        ("Disponibilidad", "disponibilidad", "COLABORADORES.VER"),
        ("Calidad de Datos", "calidad_datos", "CALIDAD.VER"),
        ("Certificaciones", "certificaciones", "CERTIFICACIONES.VER"),
        ("Reportes", "reportes", "REPORTES.VER"),
        ("Indicadores gerenciales", "reportes_gerenciales", "REPORTES.VER"),
        ("Copias de Seguridad", "backup", "BACKUP.VER"),
        ("Diagnóstico", "diagnostico", "DIAGNOSTICO.VER"),
        ("Conexión central", "conexion_central", "DIAGNOSTICO.VER"),
        ("Administración", "administracion", "ADMINISTRACION.VER"),
    )

    def __init__(self, master, al_navegar, al_salir):
        super().__init__(master, width=ANCHO_MENU, corner_radius=0, fg_color=AZUL_PRINCIPAL)
        self.al_navegar = al_navegar
        self.al_salir = al_salir
        self.botones = {}
        self.opcion_activa = None
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.contenedor_opciones = ctk.CTkScrollableFrame(
            self, width=ANCHO_MENU - 12, fg_color="transparent", corner_radius=0,
            scrollbar_button_color=AZUL_SECUNDARIO, scrollbar_button_hover_color=AZUL_ACTIVO,
        )
        self.contenedor_opciones.grid(row=0, column=0, sticky="nsew", padx=(0, 3), pady=(8, 4))
        self.contenedor_opciones.grid_columnconfigure(0, weight=1)

        opciones = []
        raiz = resource_root()
        for texto, clave, permiso in self.OPCIONES_BASE:
            if clave == "certificaciones" and not (raiz / "views" / "certificaciones.py").exists():
                continue
            if SesionActual.puede(permiso):
                opciones.append((texto, clave))

        for fila, (texto, clave) in enumerate(opciones):
            boton = ctk.CTkButton(
                self.contenedor_opciones, text=texto,
                command=lambda opcion=clave: self.seleccionar(opcion),
                height=38, corner_radius=6, fg_color="transparent", hover_color=AZUL_SECUNDARIO,
                text_color=BLANCO, anchor="w", font=FUENTE_MENU,
            )
            boton.grid(row=fila, column=0, sticky="ew", padx=9, pady=(2, 0))
            self.botones[clave] = boton

        ctk.CTkButton(
            self, text="Cerrar sesión y salir", command=self.al_salir,
            height=42, corner_radius=6, fg_color=AZUL_SECUNDARIO,
            hover_color=AZUL_ACTIVO, text_color=BLANCO, font=FUENTE_MENU,
        ).grid(row=1, column=0, sticky="ew", padx=12, pady=(4, 14))

    def seleccionar(self, opcion):
        if self.opcion_activa in self.botones:
            self.botones[self.opcion_activa].configure(fg_color="transparent")
        self.opcion_activa = opcion
        if opcion in self.botones:
            self.botones[opcion].configure(fg_color=AZUL_ACTIVO)
        self.al_navegar(opcion)
