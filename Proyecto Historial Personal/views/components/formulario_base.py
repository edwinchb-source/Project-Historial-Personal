import customtkinter as ctk

from tkinter import messagebox

from assets.colores import (
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    GRIS_TEXTO,
)

from assets.estilos import (
    FUENTE_TITULO_VISTA,
    FUENTE_TEXTO,
    PADDING_GENERAL,
    RADIO_PANEL,
)


class FormularioBase(ctk.CTkToplevel):

    def __init__(
        self,
        master,
        titulo="Formulario",
        ancho=700,
        alto=650,
    ):

        super().__init__(master)

        self.title(titulo)

        self.geometry(
            f"{ancho}x{alto}"
        )

        self.resizable(
            False,
            False,
        )

        self.configure(
            fg_color=FONDO_GENERAL,
        )

        self.transient(
            master.winfo_toplevel()
        )

        self.grab_set()

        self.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar
        )

        self.grid_rowconfigure(
            1,
            weight=1,
        )

        self.grid_columnconfigure(
            0,
            weight=1,
        )

        self.campos = {}

        self._crear_encabezado(
            titulo
        )

        self._crear_contenedor()

        self._crear_botones()

    # =====================================================
    # ENCABEZADO
    # =====================================================

    def _crear_encabezado(
        self,
        titulo,
    ):

        encabezado = ctk.CTkFrame(
            self,
            fg_color=AZUL_PRINCIPAL,
            height=60,
            corner_radius=0,
        )

        encabezado.grid(
            row=0,
            column=0,
            sticky="ew",
        )

        encabezado.grid_columnconfigure(
            0,
            weight=1,
        )

        lbl = ctk.CTkLabel(
            encabezado,
            text=titulo,
            font=FUENTE_TITULO_VISTA,
            text_color="white",
        )

        lbl.grid(
            row=0,
            column=0,
            padx=PADDING_GENERAL,
            pady=16,
            sticky="w",
        )

    # =====================================================
    # CONTENEDOR
    # =====================================================

    def _crear_contenedor(self):

        self.panel = ctk.CTkScrollableFrame(
            self,
            fg_color=FONDO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
            corner_radius=RADIO_PANEL,
        )

        self.panel.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=PADDING_GENERAL,
            pady=PADDING_GENERAL,
        )

        self.panel.grid_columnconfigure(
            1,
            weight=1,
        )

        self.fila = 0

    # =====================================================
    # LABEL
    # =====================================================

    def agregar_label(
        self,
        texto,
    ):

        lbl = ctk.CTkLabel(
            self.panel,
            text=texto,
            font=FUENTE_TEXTO,
            anchor="w",
        )

        lbl.grid(
            row=self.fila,
            column=0,
            sticky="w",
            padx=15,
            pady=(12, 4),
        )

    # =====================================================
    # ENTRY
    # =====================================================

    def agregar_entry(
        self,
        nombre,
        texto="",
        readonly=False,
    ):

        self.agregar_label(
            nombre
        )

        variable = ctk.StringVar(
            value=texto
        )

        entry = ctk.CTkEntry(
            self.panel,
            textvariable=variable,
            height=38,
            font=FUENTE_TEXTO,
        )

        if readonly:

            entry.configure(
                state="readonly"
            )

        entry.grid(
            row=self.fila + 1,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=15,
        )

        self.campos[nombre] = (
            variable,
            entry,
        )

        self.fila += 2

        return variable

    # =====================================================
    # OPTION MENU
    # =====================================================

    def agregar_combo(
        self,
        nombre,
        valores,
        seleccionado=None,
    ):

        self.agregar_label(
            nombre
        )

        variable = ctk.StringVar()

        if seleccionado:

            variable.set(
                seleccionado
            )

        else:

            variable.set(
                valores[0]
            )

        combo = ctk.CTkOptionMenu(
            self.panel,
            values=valores,
            variable=variable,
            height=38,
        )

        combo.grid(
            row=self.fila + 1,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=15,
        )

        self.campos[nombre] = (
            variable,
            combo,
        )

        self.fila += 2

        return variable

    # =====================================================
    # TEXTBOX
    # =====================================================

    def agregar_textbox(
        self,
        nombre,
        texto="",
        altura=120,
    ):

        self.agregar_label(
            nombre
        )

        caja = ctk.CTkTextbox(
            self.panel,
            height=altura,
            font=FUENTE_TEXTO,
        )

        caja.grid(
            row=self.fila + 1,
            column=0,
            columnspan=2,
            sticky="nsew",
            padx=15,
        )

        caja.insert(
            "1.0",
            texto
        )

        self.campos[nombre] = caja

        self.fila += 2

        return caja

    # =====================================================
    # CHECKBOX
    # =====================================================

    def agregar_check(
        self,
        nombre,
        valor=False,
    ):

        variable = ctk.BooleanVar(
            value=valor
        )

        check = ctk.CTkCheckBox(
            self.panel,
            text=nombre,
            variable=variable,
        )

        check.grid(
            row=self.fila,
            column=0,
            sticky="w",
            padx=15,
            pady=10,
        )

        self.campos[nombre] = (
            variable,
            check,
        )

        self.fila += 1

        return variable

    # =====================================================
    # BOTONES
    # =====================================================

    def _crear_botones(self):

        panel = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        panel.grid(
            row=2,
            column=0,
            sticky="e",
            padx=PADDING_GENERAL,
            pady=(0, PADDING_GENERAL),
        )

        self.btn_cancelar = ctk.CTkButton(
            panel,
            text="Cancelar",
            width=120,
            fg_color=GRIS_TEXTO,
            hover_color="#455A64",
            command=self.cerrar,
        )

        self.btn_cancelar.grid(
            row=0,
            column=0,
            padx=(0, 10),
        )

        self.btn_guardar = ctk.CTkButton(
            panel,
            text="Guardar",
            width=120,
            fg_color=AZUL_PRINCIPAL,
            hover_color=AZUL_SECUNDARIO,
            command=self.guardar,
        )

        self.btn_guardar.grid(
            row=0,
            column=1,
        )

    # =====================================================
    # OBTENER VALOR
    # =====================================================

    def obtener(
        self,
        nombre,
    ):

        campo = self.campos.get(
            nombre
        )

        if campo is None:

            return None

        if isinstance(
            campo,
            ctk.CTkTextbox,
        ):

            return campo.get(
                "1.0",
                "end",
            ).strip()

        return campo[0].get()

    # =====================================================
    # ESTABLECER VALOR
    # =====================================================

    def establecer(
        self,
        nombre,
        valor,
    ):

        campo = self.campos.get(
            nombre
        )

        if campo is None:

            return

        if isinstance(
            campo,
            ctk.CTkTextbox,
        ):

            campo.delete(
                "1.0",
                "end",
            )

            campo.insert(
                "1.0",
                valor,
            )

        else:

            campo[0].set(
                valor
            )

    # =====================================================
    # HABILITAR
    # =====================================================

    def habilitar_guardar(
        self,
        estado=True,
    ):

        self.btn_guardar.configure(
            state=(
                "normal"
                if estado
                else "disabled"
            )
        )

    # =====================================================
    # MENSAJES
    # =====================================================

    def error(
        self,
        mensaje,
    ):

        messagebox.showerror(
            "Error",
            mensaje,
            parent=self,
        )

    def informacion(
        self,
        mensaje,
    ):

        messagebox.showinfo(
            "Información",
            mensaje,
            parent=self,
        )

    def confirmar(
        self,
        mensaje,
    ):

        return messagebox.askyesno(
            "Confirmar",
            mensaje,
            parent=self,
        )

    # =====================================================
    # MÉTODOS A SOBREESCRIBIR
    # =====================================================

    def guardar(self):

        raise NotImplementedError(
            "Debe implementar guardar()."
        )

    # =====================================================
    # CERRAR
    # =====================================================

    def cerrar(self):

        self.grab_release()

        self.destroy()