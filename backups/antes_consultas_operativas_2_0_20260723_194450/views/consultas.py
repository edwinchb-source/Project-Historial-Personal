import customtkinter as ctk

from tkinter import ttk
from tkinter import messagebox

from controllers.consultas import (
    ControllerConsultas,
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


class ConsultasView(ctk.CTkFrame):

    OPCIONES_CRITERIO = {
        "Cliente": "buscar_por_cliente",
        "Proyecto": "buscar_por_proyecto",
        "Cargo": "buscar_por_cargo",
        "Supervisor": "buscar_por_supervisor",
    }

    PLACEHOLDERS = {
        "Cliente": "Nombre del cliente...",
        "Proyecto": "Nombre o código del proyecto...",
        "Cargo": "Nombre o código del cargo...",
        "Supervisor": "Nombre del supervisor...",
    }

    def __init__(
        self,
        master,
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
        )

        self.controlador = ControllerConsultas()

        self._crear_encabezado()

        self._crear_tarjeta_busqueda()

        self._crear_tabla()

    # =====================================================
    # ENCABEZADO
    # =====================================================

    def _crear_encabezado(self):

        self.lbl_titulo = ctk.CTkLabel(
            self,
            text="Consultas Avanzadas",
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        )

        self.lbl_titulo.pack(
            fill="x",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 15),
        )

    # =====================================================
    # TARJETA DE BÚSQUEDA
    # =====================================================

    def _crear_tarjeta_busqueda(self):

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
            pady=(0, 15),
        )

        ctk.CTkLabel(
            tarjeta,
            text="Buscar experiencias registradas",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).pack(
            fill="x",
            padx=20,
            pady=(18, 4),
        )

        ctk.CTkLabel(
            tarjeta,
            text=(
                "Encuentra rápidamente en qué proyectos, con qué "
                "cliente o bajo qué supervisor ha trabajado el personal."
            ),
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).pack(
            fill="x",
            padx=20,
            pady=(0, 15),
        )

        frame_controles = ctk.CTkFrame(
            tarjeta,
            fg_color="transparent",
        )

        frame_controles.pack(
            fill="x",
            padx=20,
            pady=(0, 20),
        )

        ctk.CTkLabel(
            frame_controles,
            text="Buscar por:",
        ).pack(
            side="left",
            padx=(0, 8),
        )

        self.cbo_criterio = ctk.CTkComboBox(
            frame_controles,
            values=list(self.OPCIONES_CRITERIO.keys()),
            state="readonly",
            width=140,
            command=self._cambiar_criterio,
        )

        self.cbo_criterio.set(
            list(self.OPCIONES_CRITERIO.keys())[0]
        )

        self.cbo_criterio.pack(
            side="left",
            padx=(0, 10),
        )

        self.txt_busqueda = ctk.CTkEntry(
            frame_controles,
            width=280,
            placeholder_text=self.PLACEHOLDERS["Cliente"],
        )

        self.txt_busqueda.pack(
            side="left",
            padx=(0, 10),
        )

        self.txt_busqueda.bind(
            "<Return>",
            lambda evento: self.buscar(),
        )

        self.btn_buscar = ctk.CTkButton(
            frame_controles,
            text="Buscar",
            fg_color=AZUL_PRINCIPAL,
            command=self.buscar,
        )

        self.btn_buscar.pack(
            side="left",
        )

    # =====================================================
    # CAMBIAR CRITERIO (actualiza el texto de ayuda)
    # =====================================================

    def _cambiar_criterio(
        self,
        valor=None,
    ):

        criterio = self.cbo_criterio.get()

        self.txt_busqueda.configure(
            placeholder_text=self.PLACEHOLDERS[criterio]
        )

    # =====================================================
    # TABLA DE RESULTADOS
    # =====================================================

    def _crear_tabla(self):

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

        frame_titulo = ctk.CTkFrame(
            tarjeta,
            fg_color="transparent",
        )

        frame_titulo.pack(
            fill="x",
            padx=15,
            pady=(15, 8),
        )

        self.lbl_resultado = ctk.CTkLabel(
            frame_titulo,
            text="Ingrese un criterio y presione Buscar.",
            text_color=GRIS_TEXTO,
        )

        self.lbl_resultado.pack(
            side="left",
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
            "cliente",
            "proyecto",
            "cargo",
            "inicio",
            "fin",
            "dias",
            "supervisor",
            "desempeno",
        )

        self.tabla = ttk.Treeview(
            frame_tabla,
            columns=columnas,
            show="headings",
            height=16,
        )

        encabezados = {
            "dni": "DNI",
            "colaborador": "Colaborador",
            "cliente": "Cliente",
            "proyecto": "Proyecto",
            "cargo": "Cargo",
            "inicio": "Inicio",
            "fin": "Fin",
            "dias": "Días",
            "supervisor": "Supervisor",
            "desempeno": "Desemp.",
        }

        anchos = {
            "dni": 80,
            "colaborador": 170,
            "cliente": 120,
            "proyecto": 170,
            "cargo": 130,
            "inicio": 80,
            "fin": 80,
            "dias": 55,
            "supervisor": 120,
            "desempeno": 65,
        }

        for columna in columnas:

            self.tabla.heading(
                columna,
                text=encabezados[columna],
            )

            self.tabla.column(
                columna,
                width=anchos[columna],
                anchor="center",
            )

        self.tabla.pack(
            fill="both",
            expand=True,
        )

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar(self):

        criterio = self.cbo_criterio.get()

        texto = self.txt_busqueda.get().strip()

        if not texto:

            messagebox.showwarning(
                "Consultas",
                "Ingrese un criterio de búsqueda.",
                parent=self,
            )

            return

        nombre_metodo = self.OPCIONES_CRITERIO[criterio]

        metodo = getattr(
            self.controlador,
            nombre_metodo,
        )

        try:

            datos = metodo(texto)

        except Exception as error:

            messagebox.showerror(
                "Consultas",
                str(error),
                parent=self,
            )

            return

        for item in self.tabla.get_children():

            self.tabla.delete(item)

        for fila in datos:

            self.tabla.insert(
                "",
                "end",
                values=fila,
            )

        if datos:

            self.lbl_resultado.configure(
                text=f"{len(datos)} experiencia(s) encontrada(s)."
            )

        else:

            self.lbl_resultado.configure(
                text="No se encontraron experiencias con ese criterio."
            )
