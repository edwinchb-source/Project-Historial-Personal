import customtkinter as ctk

from assets.colores import (
    FONDO_GENERAL,
    FONDO_PANEL,
    AZUL_PRINCIPAL,
    GRIS_TEXTO,
)

from assets.estilos import (
    FUENTE_TITULO_VISTA,
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    FUENTE_KPI,
    PADDING_GENERAL,
    RADIO_PANEL,
)

class DashboardView(ctk.CTkFrame):

    def __init__(
        self,
        master,
        controller
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL
        )

        self.controller = controller

        for fila in range(5):

            self.grid_rowconfigure(
                fila,
                weight=1
            )

        self.grid_columnconfigure(
            (0, 1, 2),
            weight=1
        )

        self.crear_encabezado()

        self.after(
            50,
            self.cargar_datos
        )

        self.after(
            100,
            self.crear_paneles
        )

    # =====================================================

    # ENCABEZADO

    # =====================================================

    def crear_encabezado(self):

        titulo = ctk.CTkLabel(

            self,

            text="Dashboard Ejecutivo",

            font=FUENTE_TITULO_VISTA,

            anchor="w"

        )

        titulo.grid(

            row=0,

            column=0,

            columnspan=3,

            sticky="ew",

            padx=PADDING_GENERAL,

            pady=(20, 10)

        )

    def cargar_datos(self):

        try:

            datos = self.controller.obtener_resumen()

            if not isinstance(datos, dict):

                raise ValueError(
                    "El resumen del Dashboard es inválido."
                )

            self.crear_tarjetas(datos)

        except Exception as error:

            print(
                f"Error cargando Dashboard: {error}"
            )
    # =====================================================

    # TARJETAS

    # =====================================================
                
    def crear_tarjetas(self, datos):

        for widget in self.grid_slaves():

            info = widget.grid_info()

            fila = int(info["row"])

            if fila in (1, 2, 3):

                widget.destroy()

        tarjetas = [

            ("Colaboradores", datos.get("colaboradores", 0)),

            ("Clientes", datos.get("clientes", 0)),

            ("Unidades", datos.get("unidades", 0)),

            ("Contratos", datos.get("contratos", 0)),

            ("Especialidades", datos.get("especialidades", 0)),

            ("Cargos", datos.get("cargos", 0)),

            ("Proyectos", datos.get("proyectos", 0)),

            ("Experiencias", datos.get("experiencias", 0)),

            (

                "Promedio",

                round(

                    datos.get("promedio_desempeno", 0),

                    2

                )

            )

        ]

        fila = 1

        columna = 0

        for titulo, valor in tarjetas:

            tarjeta = self.crear_tarjeta(

                titulo,

                valor

            )

            tarjeta.grid(

                row=fila,

                column=columna,

                padx=10,

                pady=10,

                sticky="nsew"

            )

            columna += 1

            if columna == 3:

                columna = 0

                fila += 1

    # =====================================================

    # TARJETA

    # =====================================================

    def crear_tarjeta(

        self,

        titulo,

        valor

    ):

        frame = ctk.CTkFrame(

            self,

            fg_color=FONDO_PANEL,

            corner_radius=RADIO_PANEL

        )

        titulo_lbl = ctk.CTkLabel(

            frame,

            text=titulo,

            font=FUENTE_SUBTITULO,

            text_color=GRIS_TEXTO

        )

        titulo_lbl.pack(

            pady=(15, 5)

        )

        valor_lbl = ctk.CTkLabel(

            frame,

            text=str(valor),

            font=FUENTE_KPI,

            text_color=AZUL_PRINCIPAL

        )

        valor_lbl.pack(

            pady=(0, 15)

        )

        return frame

    # =====================================================

    # PANELES INFERIORES

    # =====================================================

    def crear_paneles(self):

        panel1 = self.panel_top_colaboradores()

        panel2 = self.panel_top_clientes()

        panel3 = self.panel_top_especialidades()

        panel1.grid(

            row=4,

            column=0,

            sticky="nsew",

            padx=10,

            pady=10

        )

        panel2.grid(

            row=4,

            column=1,

            sticky="nsew",

            padx=10,

            pady=10

        )

        panel3.grid(

            row=4,

            column=2,

            sticky="nsew",

            padx=10,

            pady=10

        )

    # =====================================================

    # PANEL

    # =====================================================

    def crear_panel(

        self,

        titulo,

        datos

    ):

        frame = ctk.CTkFrame(

            self,

            fg_color=FONDO_PANEL,

            corner_radius=RADIO_PANEL

        )

        lbl = ctk.CTkLabel(

            frame,

            text=titulo,

            font=FUENTE_SUBTITULO

        )

        lbl.pack(

            pady=10

        )

        if not datos:

            ctk.CTkLabel(

                frame,

                text="Sin información"

            ).pack(

                pady=15

            )

            return frame

        for fila in datos:

            ctk.CTkLabel(

                frame,

                text=str(fila),

                anchor="w",

                justify="left",

                font=FUENTE_TEXTO

            ).pack(

                fill="x",

                padx=10,

                pady=3

            )

        return frame

    # =====================================================

    # TOP

    # =====================================================

    def panel_top_colaboradores(self):

        return self.crear_panel(

            "Top Colaboradores",

            self.controller.obtener_top_colaboradores()

        )

    def panel_top_clientes(self):

        return self.crear_panel(

            "Top Clientes",

            self.controller.obtener_top_clientes()

        )

    def panel_top_especialidades(self):

        return self.crear_panel(

            "Top Especialidades",

            self.controller.obtener_top_especialidades()

        )