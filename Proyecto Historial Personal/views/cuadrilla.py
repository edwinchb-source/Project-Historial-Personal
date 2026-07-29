import customtkinter as ctk

from tkinter import ttk
from tkinter import messagebox

from controllers.cuadrilla import (
    ControllerCuadrilla,
)

from assets.colores import (
    FONDO_GENERAL,
    FONDO_PANEL,
    BLANCO,
    GRIS_BORDE,
    GRIS_OSCURO,
    GRIS_TEXTO,
    AZUL_PRINCIPAL,
)

from assets.estilos import (
    FUENTE_TITULO_VISTA,
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    PADDING_GENERAL,
    RADIO_PANEL,
)


class CuadrillaView(ctk.CTkFrame):

    def __init__(
        self,
        master,
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
        )

        self.controlador = ControllerCuadrilla()

        self.colaboradores = []

        self._crear_encabezado()

        self._crear_panel_seleccion()

        self._crear_panel_resultados()

        self._cargar_colaboradores()

    # =====================================================
    # ENCABEZADO
    # =====================================================

    def _crear_encabezado(self):

        self.lbl_titulo = ctk.CTkLabel(
            self,
            text="Asignación de Cuadrilla",
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        )

        self.lbl_titulo.pack(
            fill="x",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 4),
        )

        ctk.CTkLabel(
            self,
            text=(
                "Selecciona al personal que llega en este periodo "
                "(mantén Ctrl o Shift para elegir varios) y revisa su "
                "experiencia para asignarlos rápidamente."
            ),
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).pack(
            fill="x",
            padx=PADDING_GENERAL,
            pady=(0, 12),
        )

    # =====================================================
    # PANEL DE SELECCIÓN
    # =====================================================

    def _crear_panel_seleccion(self):

        tarjeta = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )

        tarjeta.pack(
            fill="x",
            padx=PADDING_GENERAL,
            pady=(0, 12),
        )

        frame_titulo = ctk.CTkFrame(
            tarjeta,
            fg_color="transparent",
        )

        frame_titulo.pack(
            fill="x",
            padx=15,
            pady=(15, 8),
        )

        ctk.CTkLabel(
            frame_titulo,
            text="Personal disponible",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
        ).pack(
            side="left",
        )

        ctk.CTkButton(
            frame_titulo,
            text="Ver experiencia de seleccionados",
            fg_color=AZUL_PRINCIPAL,
            command=self.consultar_cuadrilla,
        ).pack(
            side="right",
        )

        frame_lista = ctk.CTkFrame(
            tarjeta,
            fg_color=BLANCO,
        )

        frame_lista.pack(
            fill="x",
            padx=15,
            pady=(0, 15),
        )

        columnas = (
            "dni",
            "colaborador",
        )

        self.tabla_personal = ttk.Treeview(
            frame_lista,
            columns=columnas,
            show="headings",
            height=8,
            selectmode="extended",
        )

        self.tabla_personal.heading(
            "dni",
            text="DNI",
        )

        self.tabla_personal.heading(
            "colaborador",
            text="Colaborador",
        )

        self.tabla_personal.column(
            "dni",
            width=100,
            anchor="center",
        )

        self.tabla_personal.column(
            "colaborador",
            width=320,
            anchor="w",
        )

        self.tabla_personal.pack(
            fill="both",
            expand=True,
        )

    # =====================================================
    # PANEL DE RESULTADOS
    # =====================================================

    def _crear_panel_resultados(self):

        tarjeta = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )

        tarjeta.pack(
            fill="both",
            expand=True,
            padx=PADDING_GENERAL,
            pady=(0, 20),
        )

        ctk.CTkLabel(
            tarjeta,
            text="Experiencia de la cuadrilla seleccionada",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).pack(
            fill="x",
            padx=15,
            pady=(15, 8),
        )

        frame_tabla = ctk.CTkFrame(
            tarjeta,
            fg_color=BLANCO,
        )

        frame_tabla.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=(0, 15),
        )

        columnas = (
            "dni",
            "colaborador",
            "cargo_sugerido",
            "especialidad",
            "dias",
            "desempeno",
            "ultimo_proyecto",
            "ultimo_cliente",
            "ultimo_supervisor",
            "ultima_fecha",
        )

        self.tabla_resultados = ttk.Treeview(
            frame_tabla,
            columns=columnas,
            show="headings",
            height=10,
        )

        encabezados = {
            "dni": "DNI",
            "colaborador": "Colaborador",
            "cargo_sugerido": "Cargo Sugerido",
            "especialidad": "Especialidad",
            "dias": "Días Tot.",
            "desempeno": "Desemp.",
            "ultimo_proyecto": "Último Proyecto",
            "ultimo_cliente": "Último Cliente",
            "ultimo_supervisor": "Últ. Supervisor",
            "ultima_fecha": "Última Fecha",
        }

        anchos = {
            "dni": 75,
            "colaborador": 160,
            "cargo_sugerido": 140,
            "especialidad": 110,
            "dias": 65,
            "desempeno": 65,
            "ultimo_proyecto": 200,
            "ultimo_cliente": 110,
            "ultimo_supervisor": 110,
            "ultima_fecha": 90,
        }

        for columna in columnas:

            self.tabla_resultados.heading(
                columna,
                text=encabezados[columna],
            )

            self.tabla_resultados.column(
                columna,
                width=anchos[columna],
                anchor="center",
            )

        self.tabla_resultados.pack(
            fill="both",
            expand=True,
        )

    # =====================================================
    # CARGAR COLABORADORES
    # =====================================================

    def _cargar_colaboradores(self):

        try:

            self.colaboradores = (
                self.controlador.listar_colaboradores()
            )

        except Exception as error:

            self.colaboradores = []

            messagebox.showerror(
                "Cuadrilla",
                str(error),
                parent=self,
            )

        for item in self.tabla_personal.get_children():

            self.tabla_personal.delete(item)

        # Se guarda el DNI real (como texto) por separado, en vez de
        # leerlo de vuelta desde la tabla: Treeview convierte valores
        # que parecen números a entero y así se perdería un DNI que
        # empiece con 0.
        self.dni_por_item = {}

        for colaborador in self.colaboradores:

            nombre_completo = " ".join(
                parte
                for parte in (
                    colaborador[2],
                    colaborador[3],
                    colaborador[4],
                )
                if parte
            )

            item_id = self.tabla_personal.insert(
                "",
                "end",
                values=(
                    colaborador[1],
                    nombre_completo,
                ),
            )

            self.dni_por_item[item_id] = str(
                colaborador[1]
            )

    # =====================================================
    # CONSULTAR CUADRILLA
    # =====================================================

    def consultar_cuadrilla(self):

        seleccion = self.tabla_personal.selection()

        if not seleccion:

            messagebox.showwarning(
                "Cuadrilla",
                "Seleccione al menos un colaborador de la lista.",
                parent=self,
            )

            return

        lista_dni = [
            self.dni_por_item[item]
            for item in seleccion
            if item in self.dni_por_item
        ]

        try:

            perfiles = self.controlador.perfiles(
                lista_dni,
            )

        except Exception as error:

            messagebox.showerror(
                "Cuadrilla",
                str(error),
                parent=self,
            )

            return

        for item in self.tabla_resultados.get_children():

            self.tabla_resultados.delete(item)

        for perfil in perfiles:

            self.tabla_resultados.insert(
                "",
                "end",
                values=(
                    perfil["dni"],
                    perfil["colaborador"],
                    perfil["cargo_principal"],
                    perfil["especialidad_principal"],
                    perfil["total_dias"],
                    perfil["desempeno_promedio"],
                    perfil["ultimo_proyecto"],
                    perfil["ultimo_cliente"],
                    perfil["ultimo_supervisor"],
                    perfil["ultima_fecha"],
                ),
            )
