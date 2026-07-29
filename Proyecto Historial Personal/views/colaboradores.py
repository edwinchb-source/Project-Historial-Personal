import customtkinter as ctk
from tkinter import ttk, messagebox

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_TEXTO,
)

from assets.estilos import (
    FUENTE_TITULO_VISTA,
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    PADDING_GENERAL,
    RADIO_PANEL,
)

from controllers.colaboradores import ControllerColaboradores
from services.connection_config import ConnectionConfigService
from views.components.colaborador_form import ColaboradorForm
from views.ficha_colaborador import FichaColaboradorView


class ColaboradoresView(ctk.CTkFrame):
    """Vista del maestro de colaboradores con desactivación lógica."""

    FILTROS_ESTADO = {
        "ACTIVOS": "ACTIVO",
        "INACTIVOS": "INACTIVO",
        "TODOS": None,
    }

    def __init__(self, master):
        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
            corner_radius=0,
        )

        self.controlador = ControllerColaboradores()
        self.id_colaborador = None
        self.estado_colaborador = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._configurar_estilo()
        self._crear_encabezado()
        self._crear_barra_acciones()
        self._crear_tabla()
        self._crear_estado()
        self.cargar_colaboradores()

    # =====================================================
    # ESTILO
    # =====================================================

    def _configurar_estilo(self):
        estilo = ttk.Style()

        try:
            estilo.theme_use("clam")
        except Exception:
            pass

        estilo.configure(
            "Colaborador.Treeview",
            background=BLANCO,
            foreground="#263238",
            fieldbackground=BLANCO,
            borderwidth=0,
            rowheight=34,
            font=("Arial", 11),
        )
        estilo.configure(
            "Colaborador.Treeview.Heading",
            background=AZUL_PRINCIPAL,
            foreground=BLANCO,
            relief="flat",
            font=("Arial", 11, "bold"),
        )
        estilo.map(
            "Colaborador.Treeview",
            background=[("selected", AZUL_SECUNDARIO)],
            foreground=[("selected", BLANCO)],
        )

    # =====================================================
    # ENCABEZADO Y ACCIONES
    # =====================================================

    def _crear_encabezado(self):
        encabezado = ctk.CTkFrame(self, fg_color="transparent")
        encabezado.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(20, 10),
        )
        encabezado.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            encabezado,
            text="Gestión de Colaboradores",
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            encabezado,
            text=(
                "Registro, consulta, actualización y control de estado "
                "del personal."
            ),
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

    def _crear_barra_acciones(self):
        barra = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
        )
        barra.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(0, 10),
        )
        barra.grid_columnconfigure(0, weight=1)

        self.txt_busqueda = ctk.CTkEntry(
            barra,
            placeholder_text=(
                "Buscar por DNI, nombres, apellidos, correo o teléfono..."
            ),
            width=380,
        )
        self.txt_busqueda.grid(
            row=0,
            column=0,
            padx=(15, 8),
            pady=15,
            sticky="ew",
        )
        self.txt_busqueda.bind(
            "<Return>",
            lambda event: self.buscar_colaboradores(),
        )

        self.cbo_filtro_estado = ctk.CTkComboBox(
            barra,
            values=list(self.FILTROS_ESTADO.keys()),
            state="readonly",
            width=125,
            command=lambda _valor: self.cargar_colaboradores(),
        )
        self.cbo_filtro_estado.grid(
            row=0,
            column=1,
            padx=(0, 8),
        )
        self.cbo_filtro_estado.set("ACTIVOS")

        ctk.CTkButton(
            barra,
            text="Buscar",
            width=90,
            command=self.buscar_colaboradores,
        ).grid(row=0, column=2, padx=(0, 8))

        ctk.CTkButton(
            barra,
            text="Limpiar",
            width=90,
            fg_color=AZUL_SECUNDARIO,
            command=self.limpiar_busqueda,
        ).grid(row=0, column=3, padx=(0, 14))

        ctk.CTkButton(
            barra,
            text="Nuevo Colaborador",
            width=160,
            command=self.nuevo,
        ).grid(row=0, column=4, padx=(0, 8))

        ctk.CTkButton(
            barra,
            text="Editar",
            width=90,
            fg_color=AZUL_SECUNDARIO,
            command=self.editar,
        ).grid(row=0, column=5, padx=(0, 8))

        self.btn_estado = ctk.CTkButton(
            barra,
            text="Desactivar",
            width=110,
            fg_color="#C62828",
            hover_color="#B71C1C",
            command=self.cambiar_estado,
        )
        self.btn_estado.grid(row=0, column=6, padx=(0, 15))

    # =====================================================
    # TABLA
    # =====================================================

    def _crear_tabla(self):
        contenedor = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
        )
        contenedor.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=PADDING_GENERAL,
            pady=(0, 10),
        )
        contenedor.grid_rowconfigure(0, weight=1)
        contenedor.grid_columnconfigure(0, weight=1)

        columnas = (
            "id",
            "dni",
            "nombres",
            "apellido_paterno",
            "apellido_materno",
            "telefono",
            "correo",
            "estado",
        )

        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            style="Colaborador.Treeview",
        )

        encabezados = {
            "id": "ID",
            "dni": "DNI",
            "nombres": "Nombres",
            "apellido_paterno": "Apellido paterno",
            "apellido_materno": "Apellido materno",
            "telefono": "Teléfono",
            "correo": "Correo",
            "estado": "Estado",
        }

        anchos = {
            "id": 55,
            "dni": 100,
            "nombres": 200,
            "apellido_paterno": 145,
            "apellido_materno": 145,
            "telefono": 115,
            "correo": 220,
            "estado": 90,
        }

        for columna, titulo in encabezados.items():
            self.tabla.heading(columna, text=titulo)
            self.tabla.column(
                columna,
                width=anchos[columna],
                anchor=("center" if columna in {"id", "dni", "estado"} else "w"),
                stretch=(columna not in {"id", "dni", "estado"}),
            )

        scroll_y = ttk.Scrollbar(
            contenedor,
            orient="vertical",
            command=self.tabla.yview,
        )
        scroll_x = ttk.Scrollbar(
            contenedor,
            orient="horizontal",
            command=self.tabla.xview,
        )

        self.tabla.configure(
            yscrollcommand=scroll_y.set,
            xscrollcommand=scroll_x.set,
        )
        self.tabla.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

        self.tabla.bind("<<TreeviewSelect>>", self._seleccionar)
        self.tabla.bind("<Double-1>", lambda event: self.editar())

    # =====================================================
    # ESTADO INFERIOR
    # =====================================================

    def _crear_estado(self):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(
            row=3,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(0, PADDING_GENERAL),
        )
        frame.grid_columnconfigure(0, weight=1)

        self.lbl_estado = ctk.CTkLabel(
            frame,
            text="0 registro(s)",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.lbl_estado.grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            frame,
            text="Ver ficha técnica",
            width=145,
            fg_color=AZUL_SECUNDARIO,
            command=self.ver_ficha,
        ).grid(row=0, column=1, padx=(0, 8), sticky="e")

        ctk.CTkButton(
            frame,
            text="Actualizar tabla",
            width=130,
            command=self.cargar_colaboradores,
        ).grid(row=0, column=2, sticky="e")

    # =====================================================
    # DATOS
    # =====================================================

    def _estado_filtro(self):
        etiqueta = self.cbo_filtro_estado.get() or "ACTIVOS"
        return self.FILTROS_ESTADO.get(etiqueta)

    def cargar_colaboradores(self):
        texto = self.txt_busqueda.get().strip()
        estado = self._estado_filtro()

        datos = (
            self.controlador.buscar(texto, estado)
            if texto
            else self.controlador.listar(estado)
        )
        self._llenar_tabla(datos)

    def _llenar_tabla(self, datos):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        total = 0

        for fila in datos:
            self.tabla.insert(
                "",
                "end",
                values=(
                    fila[0],
                    fila[1],
                    fila[2],
                    fila[3],
                    fila[4],
                    fila[7] or "",
                    fila[6] or "",
                    fila[9] or "ACTIVO",
                ),
            )
            total += 1

        self.lbl_estado.configure(text=f"Total de registros: {total}")
        self.id_colaborador = None
        self.estado_colaborador = None
        self._actualizar_boton_estado()

    def buscar_colaboradores(self):
        self.cargar_colaboradores()

    def limpiar_busqueda(self):
        self.txt_busqueda.delete(0, "end")
        self.cbo_filtro_estado.set("ACTIVOS")
        self.cargar_colaboradores()

    def _seleccionar(self, event=None):
        seleccion = self.tabla.selection()

        if not seleccion:
            self.id_colaborador = None
            self.estado_colaborador = None
            self._actualizar_boton_estado()
            return

        valores = self.tabla.item(seleccion[0])["values"]
        self.id_colaborador = valores[0]
        self.estado_colaborador = str(valores[7]).upper()
        self._actualizar_boton_estado()

    def _actualizar_boton_estado(self):
        if self.estado_colaborador == "INACTIVO":
            self.btn_estado.configure(
                text="Reactivar",
                fg_color="#2E7D32",
                hover_color="#1B5E20",
            )
        else:
            self.btn_estado.configure(
                text="Desactivar",
                fg_color="#C62828",
                hover_color="#B71C1C",
            )

    # =====================================================
    # ACCIONES
    # =====================================================

    def nuevo(self):
        ColaboradorForm(
            self,
            controlador=self.controlador,
            al_guardar=self.cargar_colaboradores,
        )

    def editar(self):
        if self.id_colaborador is None:
            messagebox.showwarning(
                "Colaboradores",
                "Seleccione un colaborador.",
                parent=self,
            )
            return

        colaborador = self.controlador.obtener_por_id(
            self.id_colaborador
        )

        if colaborador is None:
            messagebox.showerror(
                "Colaboradores",
                "No se encontró el registro.",
                parent=self,
            )
            self.cargar_colaboradores()
            return

        ColaboradorForm(
            self,
            controlador=self.controlador,
            colaborador=colaborador,
            al_guardar=self.cargar_colaboradores,
        )

    def ver_ficha(self):
        if ConnectionConfigService.load().is_central:
            messagebox.showinfo(
                "Ficha técnica central",
                "La lista maestra de colaboradores ya consulta PostgreSQL. "
                "La ficha técnica consolidada se habilitará en la siguiente "
                "etapa porque integra experiencias, detalle técnico, "
                "certificaciones y reportes derivados.",
                parent=self,
            )
            return

        if self.id_colaborador is None:
            messagebox.showwarning(
                "Colaboradores",
                "Seleccione un colaborador para abrir su ficha técnica.",
                parent=self,
            )
            return

        FichaColaboradorView(
            self,
            id_colaborador=self.id_colaborador,
            al_actualizar=self.cargar_colaboradores,
        )

    def cambiar_estado(self):
        if self.id_colaborador is None:
            messagebox.showwarning(
                "Colaboradores",
                "Seleccione un colaborador.",
                parent=self,
            )
            return

        es_inactivo = self.estado_colaborador == "INACTIVO"
        accion = "reactivar" if es_inactivo else "desactivar"

        confirmar = messagebox.askyesno(
            "Confirmar",
            f"¿Desea {accion} al colaborador seleccionado?",
            parent=self,
        )

        if not confirmar:
            return

        try:
            if es_inactivo:
                self.controlador.reactivar(self.id_colaborador)
                mensaje = "Colaborador reactivado correctamente."
            else:
                self.controlador.desactivar(self.id_colaborador)
                mensaje = (
                    "Colaborador desactivado correctamente. "
                    "Su historial se conserva."
                )

            messagebox.showinfo(
                "Colaboradores",
                mensaje,
                parent=self,
            )
            self.cargar_colaboradores()

        except Exception as error:
            messagebox.showerror(
                "Error",
                str(error),
                parent=self,
            )

    def refrescar(self):
        self.cargar_colaboradores()

    def destroy(self):
        try:
            self.tabla.unbind("<<TreeviewSelect>>")
        except Exception:
            pass

        super().destroy()
