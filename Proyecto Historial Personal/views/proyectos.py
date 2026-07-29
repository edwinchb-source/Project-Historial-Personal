import customtkinter as ctk

from tkinter import ttk
from tkinter import messagebox

from controllers.proyectos import (
    ControllerProyectos,
)

from views.components.proyecto_form import (
    ProyectoForm,
)

from assets.colores import (
    FONDO_GENERAL,
    BLANCO,
)

from assets.estilos import (
    FUENTE_TITULO_VISTA,
)


class ProyectosView(ctk.CTkFrame):

    def __init__(
        self,
        master,
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
        )

        self.controlador = ControllerProyectos()

        self.id_proyecto = None

        self._crear_encabezado()

        self._crear_barra_acciones()

        self._crear_tabla()

        self._crear_estado()

        self.cargar_proyectos()

    # =====================================================
    # ENCABEZADO
    # =====================================================

    def _crear_encabezado(self):

        self.lbl_titulo = ctk.CTkLabel(

            self,

            text="Gestión de Proyectos",

            font=FUENTE_TITULO_VISTA,

        )

        self.lbl_titulo.pack(

            pady=(20, 15),

        )

    # =====================================================
    # BARRA DE ACCIONES
    # =====================================================

    def _crear_barra_acciones(self):

        self.frame_acciones = ctk.CTkFrame(

            self,

            fg_color="transparent",

        )

        self.frame_acciones.pack(

            fill="x",

            padx=20,

            pady=(0, 10),

        )

    # =====================================================
    # CONTROLES
    # =====================================================

        self.txt_busqueda = ctk.CTkEntry(

            self.frame_acciones,

            width=260,

            placeholder_text="Buscar proyecto...",

        )

        self.txt_busqueda.pack(

            side="left",

            padx=(0, 10),

        )

        self.btn_buscar = ctk.CTkButton(

            self.frame_acciones,

            text="Buscar",

            width=90,

            command=self.buscar_proyectos,

        )

        self.btn_buscar.pack(

            side="left",

            padx=5,

        )

        self.btn_nuevo = ctk.CTkButton(

            self.frame_acciones,

            text="Nuevo",

            width=90,

            command=self.nuevo,

        )

        self.btn_nuevo.pack(

            side="right",

            padx=5,

        )

        self.btn_editar = ctk.CTkButton(

            self.frame_acciones,

            text="Editar",

            width=90,

            command=self.editar,

        )

        self.btn_editar.pack(

            side="right",

            padx=5,

        )

        self.btn_eliminar = ctk.CTkButton(

            self.frame_acciones,

            text="Eliminar",

            width=90,

            command=self.eliminar,

        )

        self.btn_eliminar.pack(

            side="right",

            padx=5,

        )

        self.btn_refrescar = ctk.CTkButton(

            self.frame_acciones,

            text="Refrescar",

            width=90,

            command=self.refrescar,

        )

        self.btn_refrescar.pack(

            side="right",

            padx=5,

        )

    # =====================================================
    # TABLA
    # =====================================================

    def _crear_tabla(self):

        self.frame_tabla = ctk.CTkFrame(

            self,

            fg_color=BLANCO,

        )

        self.frame_tabla.pack(

            fill="both",

            expand=True,

            padx=20,

            pady=10,

        )

        columnas = (

            "id",

            "cliente",

            "unidad",

            "contrato",

            "codigo",

            "proyecto",

            "inicio",

            "fin",

            "estado",

        )

        self.tabla = ttk.Treeview(

            self.frame_tabla,

            columns=columnas,

            show="headings",

            height=16,

        )

        encabezados = {

            "id": "ID",

            "cliente": "Cliente",

            "unidad": "Unidad",

            "contrato": "Contrato",

            "codigo": "Código",

            "proyecto": "Proyecto",

            "inicio": "Inicio",

            "fin": "Fin",

            "estado": "Estado",

        }

        anchos = {

            "id": 60,

            "cliente": 140,

            "unidad": 130,

            "contrato": 180,

            "codigo": 90,

            "proyecto": 220,

            "inicio": 90,

            "fin": 90,

            "estado": 90,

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

        self.tabla.bind(

            "<<TreeviewSelect>>",

            self._seleccionar,

        )

    # =====================================================
    # BARRA DE ESTADO
    # =====================================================

    def _crear_estado(self):

        self.lbl_estado = ctk.CTkLabel(

            self,

            text="0 registro(s)",

        )

        self.lbl_estado.pack(

            anchor="w",

            padx=20,

            pady=(5, 15),

        )

    # =====================================================
    # CARGAR PROYECTOS
    # =====================================================

    def cargar_proyectos(self):

        datos = self.controlador.listar()

        self._llenar_tabla(datos)

    # =====================================================
    # LLENAR TABLA
    # =====================================================

    def _llenar_tabla(
        self,
        datos,
    ):

        for item in self.tabla.get_children():

            self.tabla.delete(item)

        total = 0

        for fila in datos:

            self.tabla.insert(

                "",

                "end",

                values=fila,

            )

            total += 1

        self.lbl_estado.configure(

            text=f"{total} registro(s)"

        )

        self.id_proyecto = None

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar_proyectos(self):

        texto = self.txt_busqueda.get().strip()

        datos = self.controlador.buscar(

            texto,

        )

        self._llenar_tabla(

            datos,

        )

    # =====================================================
    # SELECCIONAR
    # =====================================================

    def _seleccionar(
        self,
        event=None,
    ):

        seleccion = self.tabla.selection()

        if not seleccion:

            self.id_proyecto = None

            return

        valores = self.tabla.item(

            seleccion[0]

        )["values"]

        self.id_proyecto = valores[0]

    # =====================================================
    # NUEVO
    # =====================================================

    def nuevo(self):

        ProyectoForm(

            self,

            controlador=self.controlador,

            proyecto=None,

            al_guardar=self.cargar_proyectos,

        )

    # =====================================================
    # EDITAR
    # =====================================================

    def editar(self):

        if self.id_proyecto is None:

            messagebox.showwarning(

                "Proyectos",

                "Seleccione un proyecto.",

                parent=self,

            )

            return

        proyecto = self.controlador.obtener_por_id(

            self.id_proyecto,

        )

        if proyecto is None:

            messagebox.showerror(

                "Proyectos",

                "No se encontró el registro.",

                parent=self,

            )

            self.cargar_proyectos()

            return

        ProyectoForm(

            self,

            controlador=self.controlador,

            proyecto=proyecto,

            al_guardar=self.cargar_proyectos,

        )

    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar(self):

        if self.id_proyecto is None:

            messagebox.showwarning(

                "Proyectos",

                "Seleccione un proyecto.",

                parent=self,

            )

            return

        confirmar = messagebox.askyesno(

            "Confirmar",

            "¿Desea eliminar el proyecto seleccionado?",

            parent=self,

        )

        if not confirmar:

            return

        try:

            self.controlador.eliminar(

                self.id_proyecto,

            )

            messagebox.showinfo(

                "Proyectos",

                "Proyecto eliminado correctamente.",

                parent=self,

            )

            self.cargar_proyectos()

        except Exception as error:

            messagebox.showerror(

                "Error",

                str(error),

                parent=self,

            )

    # =====================================================
    # REFRESCAR
    # =====================================================

    def refrescar(self):

        self.txt_busqueda.delete(

            0,

            "end",

        )

        self.cargar_proyectos()

    # =====================================================
    # DESTRUCTOR
    # =====================================================

    def destroy(self):

        try:

            self.tabla.unbind(

                "<<TreeviewSelect>>"

            )

        except Exception:

            pass

        super().destroy()