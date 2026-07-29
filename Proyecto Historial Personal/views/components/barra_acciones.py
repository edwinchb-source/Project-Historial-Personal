import customtkinter as ctk

from assets.colores import (
    FONDO_PANEL,
    GRIS_BORDE,
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    ROJO_ALERTA,
    VERDE_ESTADO,
    GRIS_TEXTO,
)

from assets.estilos import (
    RADIO_PANEL,
)


class BarraAcciones(ctk.CTkFrame):

    def __init__(
        self,
        master,
        comando_nuevo=None,
        comando_editar=None,
        comando_eliminar=None,
        comando_actualizar=None,
        comando_excel=None,
        comando_pdf=None,
        mostrar_excel=True,
        mostrar_pdf=True,
    ):

        super().__init__(
            master,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
            height=65,
        )

        self.grid_columnconfigure(
            20,
            weight=1,
        )

        columna = 0

        # ==========================================
        # NUEVO
        # ==========================================

        self.btn_nuevo = ctk.CTkButton(
            self,
            text="+ Nuevo",
            width=120,
            height=40,
            fg_color=AZUL_PRINCIPAL,
            hover_color=AZUL_SECUNDARIO,
            command=comando_nuevo,
        )

        self.btn_nuevo.grid(
            row=0,
            column=columna,
            padx=(18, 8),
            pady=12,
        )

        columna += 1

        # ==========================================
        # EDITAR
        # ==========================================

        self.btn_editar = ctk.CTkButton(
            self,
            text="Editar",
            width=110,
            height=40,
            fg_color=VERDE_ESTADO,
            hover_color="#1B5E20",
            command=comando_editar,
        )

        self.btn_editar.grid(
            row=0,
            column=columna,
            padx=8,
            pady=12,
        )

        columna += 1

        # ==========================================
        # ELIMINAR
        # ==========================================

        self.btn_eliminar = ctk.CTkButton(
            self,
            text="Eliminar",
            width=110,
            height=40,
            fg_color=ROJO_ALERTA,
            hover_color="#B71C1C",
            command=comando_eliminar,
        )

        self.btn_eliminar.grid(
            row=0,
            column=columna,
            padx=8,
            pady=12,
        )

        columna += 1

        # ==========================================
        # ACTUALIZAR
        # ==========================================

        self.btn_actualizar = ctk.CTkButton(
            self,
            text="Actualizar",
            width=120,
            height=40,
            fg_color=GRIS_TEXTO,
            hover_color="#455A64",
            command=comando_actualizar,
        )

        self.btn_actualizar.grid(
            row=0,
            column=columna,
            padx=8,
            pady=12,
        )

        columna += 1

        # ==========================================
        # ESPACIO FLEXIBLE
        # ==========================================

        separador = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        separador.grid(
            row=0,
            column=20,
            sticky="ew",
        )

        columna = 21

        # ==========================================
        # EXCEL
        # ==========================================

        if mostrar_excel:

            self.btn_excel = ctk.CTkButton(
                self,
                text="Excel",
                width=100,
                height=40,
                fg_color="#2E7D32",
                hover_color="#1B5E20",
                command=comando_excel,
            )

            self.btn_excel.grid(
                row=0,
                column=columna,
                padx=8,
                pady=12,
            )

            columna += 1

        else:

            self.btn_excel = None

        # ==========================================
        # PDF
        # ==========================================

        if mostrar_pdf:

            self.btn_pdf = ctk.CTkButton(
                self,
                text="PDF",
                width=100,
                height=40,
                fg_color="#C62828",
                hover_color="#8E0000",
                command=comando_pdf,
            )

            self.btn_pdf.grid(
                row=0,
                column=columna,
                padx=(8, 18),
                pady=12,
            )

        else:

            self.btn_pdf = None

    # =====================================================
    # HABILITAR BOTONES
    # =====================================================

    def habilitar_todos(self):

        for boton in self._botones():

            boton.configure(
                state="normal"
            )

    # =====================================================
    # DESHABILITAR BOTONES
    # =====================================================

    def deshabilitar_todos(self):

        for boton in self._botones():

            boton.configure(
                state="disabled"
            )

    # =====================================================
    # HABILITAR SOLO EDICIÓN
    # =====================================================

    def habilitar_edicion(self):

        if self.btn_editar:

            self.btn_editar.configure(
                state="normal"
            )

        if self.btn_eliminar:

            self.btn_eliminar.configure(
                state="normal"
            )

    # =====================================================
    # DESHABILITAR SOLO EDICIÓN
    # =====================================================

    def deshabilitar_edicion(self):

        if self.btn_editar:

            self.btn_editar.configure(
                state="disabled"
            )

        if self.btn_eliminar:

            self.btn_eliminar.configure(
                state="disabled"
            )

    # =====================================================
    # CAMBIAR TEXTO
    # =====================================================

    def cambiar_texto(
        self,
        boton,
        texto,
    ):

        if hasattr(
            self,
            boton,
        ):

            getattr(
                self,
                boton,
            ).configure(
                text=texto
            )

    # =====================================================
    # MOSTRAR BOTÓN
    # =====================================================

    def mostrar(
        self,
        boton,
    ):

        if hasattr(
            self,
            boton,
        ):

            getattr(
                self,
                boton,
            ).grid()

    # =====================================================
    # OCULTAR BOTÓN
    # =====================================================

    def ocultar(
        self,
        boton,
    ):

        if hasattr(
            self,
            boton,
        ):

            getattr(
                self,
                boton,
            ).grid_remove()

    # =====================================================
    # CAMBIAR COMANDO
    # =====================================================

    def cambiar_comando(
        self,
        boton,
        comando,
    ):

        if hasattr(
            self,
            boton,
        ):

            getattr(
                self,
                boton,
            ).configure(
                command=comando
            )

    # =====================================================
    # LISTA DE BOTONES
    # =====================================================

    def _botones(self):

        botones = [
            self.btn_nuevo,
            self.btn_editar,
            self.btn_eliminar,
            self.btn_actualizar,
        ]

        if self.btn_excel:

            botones.append(
                self.btn_excel
            )

        if self.btn_pdf:

            botones.append(
                self.btn_pdf
            )

        return botones