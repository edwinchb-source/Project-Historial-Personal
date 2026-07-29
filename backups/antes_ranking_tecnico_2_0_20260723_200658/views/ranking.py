import customtkinter as ctk

from tkinter import ttk
from tkinter import messagebox

from controllers.ranking import (
    ControllerRanking,
)

from controllers.clientes import (
    ControllerClientes,
)

from controllers.proyectos import (
    ControllerProyectos,
)

from controllers.especialidades import (
    ControllerEspecialidades,
)

from assets.colores import (
    FONDO_GENERAL,
    FONDO_PANEL,
    BLANCO,
    GRIS_BORDE,
    GRIS_OSCURO,
)

from assets.estilos import (
    FUENTE_TITULO_VISTA,
    FUENTE_SUBTITULO,
    PADDING_GENERAL,
    RADIO_PANEL,
)


class RankingView(ctk.CTkFrame):

    OPCIONES_FILTRO = (
        "Cliente",
        "Proyecto",
        "Especialidad",
        "Supervisor",
    )

    def __init__(
        self,
        master,
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
        )

        self.controlador = ControllerRanking()

        self.controlador_clientes = ControllerClientes()

        self.controlador_proyectos = ControllerProyectos()

        self.controlador_especialidades = (
            ControllerEspecialidades()
        )

        self.clientes = []

        self.proyectos = []

        self.especialidades = []

        self._crear_encabezado()

        self._crear_tabla_general()

        self._crear_seccion_filtrado()

        self.cargar_general()

    # =====================================================
    # ENCABEZADO
    # =====================================================

    def _crear_encabezado(self):

        self.lbl_titulo = ctk.CTkLabel(
            self,
            text="Ranking de Experiencia",
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        )

        self.lbl_titulo.pack(
            fill="x",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 15),
        )

    # =====================================================
    # TABLA: RANKING GENERAL
    # =====================================================

    def _crear_tabla_general(self):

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
            text="Ranking General",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
        ).pack(
            side="left",
        )

        ctk.CTkButton(
            frame_titulo,
            text="Actualizar",
            width=90,
            command=self.cargar_general,
        ).pack(
            side="right",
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
            "pos",
            "dni",
            "colaborador",
            "participaciones",
            "dias",
            "desempeno",
            "proyectos",
            "clientes",
            "indice",
        )

        self.tabla_general = ttk.Treeview(
            frame_tabla,
            columns=columnas,
            show="headings",
            height=9,
        )

        encabezados = {
            "pos": "#",
            "dni": "DNI",
            "colaborador": "Colaborador",
            "participaciones": "Part.",
            "dias": "Días",
            "desempeno": "Desemp.",
            "proyectos": "Proyectos",
            "clientes": "Clientes",
            "indice": "Índice",
        }

        anchos = {
            "pos": 35,
            "dni": 85,
            "colaborador": 220,
            "participaciones": 60,
            "dias": 60,
            "desempeno": 70,
            "proyectos": 75,
            "clientes": 70,
            "indice": 70,
        }

        for columna in columnas:

            self.tabla_general.heading(
                columna,
                text=encabezados[columna],
            )

            self.tabla_general.column(
                columna,
                width=anchos[columna],
                anchor="center",
            )

        self.tabla_general.pack(
            fill="both",
            expand=True,
        )

    # =====================================================
    # SECCIÓN: RANKING FILTRADO
    # =====================================================

    def _crear_seccion_filtrado(self):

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
            pady=(0, 15),
        )

        ctk.CTkLabel(
            tarjeta,
            text="Ranking Filtrado",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).pack(
            fill="x",
            padx=15,
            pady=(15, 8),
        )

        frame_controles = ctk.CTkFrame(
            tarjeta,
            fg_color="transparent",
        )

        frame_controles.pack(
            fill="x",
            padx=15,
            pady=(0, 10),
        )

        ctk.CTkLabel(
            frame_controles,
            text="Filtrar por:",
        ).pack(
            side="left",
            padx=(0, 8),
        )

        self.cbo_tipo_filtro = ctk.CTkComboBox(
            frame_controles,
            values=list(self.OPCIONES_FILTRO),
            state="readonly",
            width=150,
            command=self._cambiar_tipo_filtro,
        )

        self.cbo_tipo_filtro.set(
            self.OPCIONES_FILTRO[0]
        )

        self.cbo_tipo_filtro.pack(
            side="left",
            padx=(0, 10),
        )

        self.cbo_valor_cliente = ctk.CTkComboBox(
            frame_controles,
            values=[],
            state="readonly",
            width=220,
        )

        self.cbo_valor_proyecto = ctk.CTkComboBox(
            frame_controles,
            values=[],
            state="readonly",
            width=220,
        )

        self.cbo_valor_especialidad = ctk.CTkComboBox(
            frame_controles,
            values=[],
            state="readonly",
            width=220,
        )

        self.txt_valor_supervisor = ctk.CTkEntry(
            frame_controles,
            width=220,
            placeholder_text="Nombre del supervisor",
        )

        self.selector_actual = self.cbo_valor_cliente

        self.selector_actual.pack(
            side="left",
            padx=(0, 10),
        )

        ctk.CTkButton(
            frame_controles,
            text="Consultar",
            width=90,
            command=self.consultar_filtrado,
        ).pack(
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
            "dias",
            "desempeno",
        )

        self.tabla_filtrada = ttk.Treeview(
            frame_tabla,
            columns=columnas,
            show="headings",
            height=6,
        )

        encabezados = {
            "dni": "DNI",
            "colaborador": "Colaborador",
            "dias": "Días",
            "desempeno": "Desemp.",
        }

        anchos = {
            "dni": 100,
            "colaborador": 280,
            "dias": 80,
            "desempeno": 90,
        }

        for columna in columnas:

            self.tabla_filtrada.heading(
                columna,
                text=encabezados[columna],
            )

            self.tabla_filtrada.column(
                columna,
                width=anchos[columna],
                anchor="center",
            )

        self.tabla_filtrada.pack(
            fill="both",
            expand=True,
        )

        self._cargar_combos_filtro()

    # =====================================================
    # CARGAR COMBOS DE FILTRO
    # =====================================================

    def _cargar_combos_filtro(self):

        try:

            self.clientes = self.controlador_clientes.listar()

        except Exception:

            self.clientes = []

        self.cbo_valor_cliente.configure(
            values=[
                f"{cliente[1]} - {cliente[2]}"
                for cliente in self.clientes
            ]
        )

        try:

            self.proyectos = self.controlador_proyectos.listar()

        except Exception:

            self.proyectos = []

        self.cbo_valor_proyecto.configure(
            values=[
                f"{proyecto[4]} - {proyecto[5]}"
                for proyecto in self.proyectos
            ]
        )

        try:

            self.especialidades = (
                self.controlador_especialidades.listar()
            )

        except Exception:

            self.especialidades = []

        self.cbo_valor_especialidad.configure(
            values=[
                f"{especialidad[1]} - {especialidad[2]}"
                for especialidad in self.especialidades
            ]
        )

        if self.clientes:

            self.cbo_valor_cliente.set(
                f"{self.clientes[0][1]} - {self.clientes[0][2]}"
            )

        if self.proyectos:

            self.cbo_valor_proyecto.set(
                f"{self.proyectos[0][4]} - {self.proyectos[0][5]}"
            )

        if self.especialidades:

            self.cbo_valor_especialidad.set(
                f"{self.especialidades[0][1]} - {self.especialidades[0][2]}"
            )

    # =====================================================
    # CAMBIAR TIPO DE FILTRO (muestra el selector adecuado)
    # =====================================================

    def _cambiar_tipo_filtro(
        self,
        valor=None,
    ):

        self.selector_actual.pack_forget()

        tipo = self.cbo_tipo_filtro.get()

        if tipo == "Cliente":

            self.selector_actual = self.cbo_valor_cliente

        elif tipo == "Proyecto":

            self.selector_actual = self.cbo_valor_proyecto

        elif tipo == "Especialidad":

            self.selector_actual = self.cbo_valor_especialidad

        else:

            self.selector_actual = self.txt_valor_supervisor

        self.selector_actual.pack(
            side="left",
            padx=(0, 10),
            before=self.selector_actual.master.winfo_children()[-1],
        )

    # =====================================================
    # CARGAR RANKING GENERAL
    # =====================================================

    def cargar_general(self):

        try:

            datos = self.controlador.general()

        except Exception as error:

            messagebox.showerror(
                "Ranking",
                str(error),
                parent=self,
            )

            datos = []

        for item in self.tabla_general.get_children():

            self.tabla_general.delete(item)

        for pos, fila in enumerate(datos, start=1):

            self.tabla_general.insert(
                "",
                "end",
                values=(
                    pos,
                    fila[0],
                    fila[1],
                    fila[2],
                    fila[3],
                    fila[4],
                    fila[5],
                    fila[6],
                    fila[7],
                ),
            )

    # =====================================================
    # CONSULTAR RANKING FILTRADO
    # =====================================================

    def consultar_filtrado(self):

        tipo = self.cbo_tipo_filtro.get()

        try:

            if tipo == "Cliente":

                id_cliente = self._id_seleccionado(
                    self.cbo_valor_cliente,
                    self.clientes,
                )

                if id_cliente is None:

                    messagebox.showwarning(
                        "Ranking",
                        "Seleccione un cliente.",
                        parent=self,
                    )

                    return

                datos = self.controlador.por_cliente(
                    id_cliente,
                )

            elif tipo == "Proyecto":

                id_proyecto = self._id_seleccionado(
                    self.cbo_valor_proyecto,
                    self.proyectos,
                    columnas_texto=(4, 5),
                )

                if id_proyecto is None:

                    messagebox.showwarning(
                        "Ranking",
                        "Seleccione un proyecto.",
                        parent=self,
                    )

                    return

                datos = self.controlador.por_proyecto(
                    id_proyecto,
                )

            elif tipo == "Especialidad":

                id_especialidad = self._id_seleccionado(
                    self.cbo_valor_especialidad,
                    self.especialidades,
                )

                if id_especialidad is None:

                    messagebox.showwarning(
                        "Ranking",
                        "Seleccione una especialidad.",
                        parent=self,
                    )

                    return

                datos = self.controlador.por_especialidad(
                    id_especialidad,
                )

            else:

                supervisor = (
                    self.txt_valor_supervisor.get().strip()
                )

                if not supervisor:

                    messagebox.showwarning(
                        "Ranking",
                        "Ingrese el nombre del supervisor.",
                        parent=self,
                    )

                    return

                datos = self.controlador.por_supervisor(
                    supervisor,
                )

        except Exception as error:

            messagebox.showerror(
                "Ranking",
                str(error),
                parent=self,
            )

            return

        for item in self.tabla_filtrada.get_children():

            self.tabla_filtrada.delete(item)

        for fila in datos:

            self.tabla_filtrada.insert(
                "",
                "end",
                values=fila,
            )

        if not datos:

            messagebox.showinfo(
                "Ranking",
                "No se encontraron registros para ese filtro.",
                parent=self,
            )

    # =====================================================
    # OBTENER ID SELECCIONADO EN UN COMBO (id, cod, nombre)
    # =====================================================

    def _id_seleccionado(
        self,
        combo,
        lista,
        columnas_texto=(1, 2),
    ):

        seleccion = combo.get()

        col_codigo, col_nombre = columnas_texto

        for elemento in lista:

            texto = f"{elemento[col_codigo]} - {elemento[col_nombre]}"

            if texto == seleccion:

                return elemento[0]

        return None
