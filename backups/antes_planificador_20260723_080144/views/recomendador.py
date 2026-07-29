import customtkinter as ctk

from tkinter import ttk
from tkinter import messagebox

from controllers.recomendador import (
    ControllerRecomendador,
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


class RecomendadorView(ctk.CTkFrame):

    OPCIONES_FILTRO = (
        "General",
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

        self.controlador = ControllerRecomendador()

        self.controlador_clientes = ControllerClientes()

        self.controlador_proyectos = ControllerProyectos()

        self.controlador_especialidades = (
            ControllerEspecialidades()
        )

        self.clientes = []

        self.proyectos = []

        self.especialidades = []

        self._crear_encabezado()

        self._crear_tarjeta_busqueda()

        self._crear_tabla()

        self._cargar_combos()

    # =====================================================
    # ENCABEZADO
    # =====================================================

    def _crear_encabezado(self):

        self.lbl_titulo = ctk.CTkLabel(
            self,
            text="Recomendador de Personal",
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
            text="¿Buscas personal con experiencia comprobada?",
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
                "Elige un criterio y obtén los colaboradores mejor "
                "posicionados según su historial."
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

        self.cbo_tipo_filtro = ctk.CTkComboBox(
            frame_controles,
            values=list(self.OPCIONES_FILTRO),
            state="readonly",
            width=140,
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
            width=210,
        )

        self.cbo_valor_proyecto = ctk.CTkComboBox(
            frame_controles,
            values=[],
            state="readonly",
            width=210,
        )

        self.cbo_valor_especialidad = ctk.CTkComboBox(
            frame_controles,
            values=[],
            state="readonly",
            width=210,
        )

        self.txt_valor_supervisor = ctk.CTkEntry(
            frame_controles,
            width=210,
            placeholder_text="Nombre del supervisor",
        )

        self.selector_actual = None

        ctk.CTkLabel(
            frame_controles,
            text="Cantidad:",
        ).pack(
            side="left",
            padx=(0, 8),
        )

        self.txt_cantidad = ctk.CTkEntry(
            frame_controles,
            width=60,
        )

        self.txt_cantidad.insert(0, "10")

        self.txt_cantidad.pack(
            side="left",
            padx=(0, 10),
        )

        self.btn_recomendar = ctk.CTkButton(
            frame_controles,
            text="Recomendar",
            fg_color=AZUL_PRINCIPAL,
            command=self.recomendar,
        )

        self.btn_recomendar.pack(
            side="left",
        )

    # =====================================================
    # TABLA DE RESULTADOS
    # =====================================================

    def _crear_tabla(self):

        self.frame_tabla = ctk.CTkFrame(
            self,
            fg_color=BLANCO,
        )

        self.frame_tabla.pack(
            fill="both",
            expand=True,
            padx=PADDING_GENERAL,
            pady=(0, 20),
        )

        columnas = (
            "pos",
            "dni",
            "colaborador",
            "dias",
            "desempeno",
        )

        self.tabla = ttk.Treeview(
            self.frame_tabla,
            columns=columnas,
            show="headings",
            height=14,
        )

        encabezados = {
            "pos": "#",
            "dni": "DNI",
            "colaborador": "Colaborador",
            "dias": "Días",
            "desempeno": "Desemp.",
        }

        anchos = {
            "pos": 40,
            "dni": 100,
            "colaborador": 280,
            "dias": 80,
            "desempeno": 90,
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
    # CARGAR COMBOS
    # =====================================================

    def _cargar_combos(self):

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
    # CAMBIAR TIPO DE FILTRO
    # =====================================================

    def _cambiar_tipo_filtro(
        self,
        valor=None,
    ):

        if self.selector_actual is not None:

            self.selector_actual.pack_forget()

        tipo = self.cbo_tipo_filtro.get()

        if tipo == "Cliente":

            self.selector_actual = self.cbo_valor_cliente

        elif tipo == "Proyecto":

            self.selector_actual = self.cbo_valor_proyecto

        elif tipo == "Especialidad":

            self.selector_actual = self.cbo_valor_especialidad

        elif tipo == "Supervisor":

            self.selector_actual = self.txt_valor_supervisor

        else:

            self.selector_actual = None

        if self.selector_actual is not None:

            self.selector_actual.pack(
                side="left",
                padx=(0, 10),
                before=self.cbo_tipo_filtro.master.winfo_children()[-3],
            )

    # =====================================================
    # RECOMENDAR
    # =====================================================

    def recomendar(self):

        tipo = self.cbo_tipo_filtro.get()

        cantidad_texto = self.txt_cantidad.get().strip()

        if not cantidad_texto.isdigit() or int(cantidad_texto) <= 0:

            messagebox.showwarning(
                "Recomendador",
                "La cantidad debe ser un número entero mayor que cero.",
                parent=self,
            )

            return

        cantidad = int(cantidad_texto)

        id_cliente = None

        id_proyecto = None

        id_especialidad = None

        supervisor = None

        try:

            if tipo == "Cliente":

                id_cliente = self._id_seleccionado(
                    self.cbo_valor_cliente,
                    self.clientes,
                )

                if id_cliente is None:

                    messagebox.showwarning(
                        "Recomendador",
                        "Seleccione un cliente.",
                        parent=self,
                    )

                    return

            elif tipo == "Proyecto":

                id_proyecto = self._id_seleccionado(
                    self.cbo_valor_proyecto,
                    self.proyectos,
                    columnas_texto=(4, 5),
                )

                if id_proyecto is None:

                    messagebox.showwarning(
                        "Recomendador",
                        "Seleccione un proyecto.",
                        parent=self,
                    )

                    return

            elif tipo == "Especialidad":

                id_especialidad = self._id_seleccionado(
                    self.cbo_valor_especialidad,
                    self.especialidades,
                )

                if id_especialidad is None:

                    messagebox.showwarning(
                        "Recomendador",
                        "Seleccione una especialidad.",
                        parent=self,
                    )

                    return

            elif tipo == "Supervisor":

                supervisor = (
                    self.txt_valor_supervisor.get().strip()
                )

                if not supervisor:

                    messagebox.showwarning(
                        "Recomendador",
                        "Ingrese el nombre del supervisor.",
                        parent=self,
                    )

                    return

            datos = self.controlador.recomendar(
                id_cliente=id_cliente,
                id_proyecto=id_proyecto,
                id_especialidad=id_especialidad,
                supervisor=supervisor,
                cantidad=cantidad,
            )

        except Exception as error:

            messagebox.showerror(
                "Recomendador",
                str(error),
                parent=self,
            )

            return

        for item in self.tabla.get_children():

            self.tabla.delete(item)

        for pos, fila in enumerate(datos, start=1):

            self.tabla.insert(
                "",
                "end",
                values=(pos,) + tuple(fila),
            )

        if not datos:

            messagebox.showinfo(
                "Recomendador",
                "No se encontraron recomendaciones para ese criterio.",
                parent=self,
            )

    # =====================================================
    # OBTENER ID SELECCIONADO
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
