import os
import platform
import subprocess

import customtkinter as ctk

from tkinter import messagebox

from controllers.reportes import (
    ControllerReportes,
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


class ReportesView(ctk.CTkFrame):

    def __init__(
        self,
        master,
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
        )

        self.controlador = ControllerReportes()

        self.colaboradores = []

        self._crear_encabezado()

        self._crear_tarjeta_general()

        self._crear_tarjeta_hoja_vida()

        self._crear_estado()

        self._cargar_colaboradores()

    # =====================================================
    # ENCABEZADO
    # =====================================================

    def _crear_encabezado(self):

        self.lbl_titulo = ctk.CTkLabel(
            self,
            text="Reportes",
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        )

        self.lbl_titulo.pack(
            fill="x",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 15),
        )

    # =====================================================
    # TARJETA: REPORTE GENERAL
    # =====================================================

    def _crear_tarjeta_general(self):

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
            text="Reporte General del Historial",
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
                "Incluye a todos los colaboradores y sus "
                "experiencias registradas."
            ),
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
            justify="left",
        ).pack(
            fill="x",
            padx=20,
            pady=(0, 15),
        )

        frame_botones = ctk.CTkFrame(
            tarjeta,
            fg_color="transparent",
        )

        frame_botones.pack(
            fill="x",
            padx=20,
            pady=(0, 20),
        )

        self.btn_excel_general = ctk.CTkButton(
            frame_botones,
            text="Generar Excel (Dashboard completo)",
            fg_color=AZUL_PRINCIPAL,
            command=self.generar_excel_general,
        )

        self.btn_excel_general.pack(
            side="left",
            padx=(0, 10),
        )

        self.btn_pdf_general = ctk.CTkButton(
            frame_botones,
            text="Generar PDF (Tabla general)",
            command=self.generar_pdf_general,
        )

        self.btn_pdf_general.pack(
            side="left",
        )

    # =====================================================
    # TARJETA: HOJA DE VIDA INDIVIDUAL
    # =====================================================

    def _crear_tarjeta_hoja_vida(self):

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
            text="Hoja de Vida de un Colaborador",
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
                "Genera un PDF con el historial laboral completo "
                "de un colaborador específico."
            ),
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
            justify="left",
        ).pack(
            fill="x",
            padx=20,
            pady=(0, 15),
        )

        frame_seleccion = ctk.CTkFrame(
            tarjeta,
            fg_color="transparent",
        )

        frame_seleccion.pack(
            fill="x",
            padx=20,
            pady=(0, 20),
        )

        self.cbo_colaborador = ctk.CTkComboBox(
            frame_seleccion,
            values=[],
            state="readonly",
            width=320,
        )

        self.cbo_colaborador.pack(
            side="left",
            padx=(0, 10),
        )

        self.btn_hoja_vida = ctk.CTkButton(
            frame_seleccion,
            text="Generar Hoja de Vida",
            fg_color=AZUL_PRINCIPAL,
            command=self.generar_hoja_vida,
        )

        self.btn_hoja_vida.pack(
            side="left",
        )

    # =====================================================
    # BARRA DE ESTADO
    # =====================================================

    def _crear_estado(self):

        self.lbl_estado = ctk.CTkLabel(
            self,
            text="",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )

        self.lbl_estado.pack(
            fill="x",
            padx=PADDING_GENERAL,
            pady=(0, 15),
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
                "Colaboradores",
                str(error),
                parent=self,
            )

        valores = [
            self._texto_colaborador(colaborador)
            for colaborador in self.colaboradores
        ]

        self.cbo_colaborador.configure(
            values=valores
        )

        if valores:

            self.cbo_colaborador.set(
                valores[0]
            )

    def _texto_colaborador(self, colaborador):

        nombre_completo = " ".join(
            parte
            for parte in (
                colaborador[2],
                colaborador[3],
                colaborador[4],
            )
            if parte
        )

        return f"{colaborador[1]} - {nombre_completo}"

    def _obtener_dni_seleccionado(self):

        seleccion = self.cbo_colaborador.get()

        for colaborador in self.colaboradores:

            if self._texto_colaborador(colaborador) == seleccion:

                return colaborador[1]

        return None

    # =====================================================
    # ABRIR CARPETA CONTENEDORA
    # =====================================================

    def _abrir_carpeta(self, ruta):

        carpeta = str(ruta.parent)

        try:

            sistema = platform.system()

            if sistema == "Windows":

                os.startfile(carpeta)

            elif sistema == "Darwin":

                subprocess.Popen(["open", carpeta])

            else:

                subprocess.Popen(["xdg-open", carpeta])

        except Exception:

            pass

    # =====================================================
    # GENERAR EXCEL GENERAL
    # =====================================================

    def generar_excel_general(self):

        self.lbl_estado.configure(
            text="Generando Excel, un momento..."
        )

        self.update_idletasks()

        try:

            ruta = self.controlador.generar_dashboard_excel()

            self.lbl_estado.configure(
                text=f"Último archivo generado: {ruta}"
            )

            if messagebox.askyesno(
                "Reporte generado",
                f"Excel generado correctamente en:\n\n{ruta}"
                "\n\n¿Desea abrir la carpeta?",
                parent=self,
            ):

                self._abrir_carpeta(ruta)

        except Exception as error:

            self.lbl_estado.configure(text="")

            messagebox.showerror(
                "Error",
                str(error),
                parent=self,
            )

    # =====================================================
    # GENERAR PDF GENERAL
    # =====================================================

    def generar_pdf_general(self):

        self.lbl_estado.configure(
            text="Generando PDF, un momento..."
        )

        self.update_idletasks()

        try:

            ruta = self.controlador.generar_reporte_general_pdf()

            self.lbl_estado.configure(
                text=f"Último archivo generado: {ruta}"
            )

            if messagebox.askyesno(
                "Reporte generado",
                f"PDF generado correctamente en:\n\n{ruta}"
                "\n\n¿Desea abrir la carpeta?",
                parent=self,
            ):

                self._abrir_carpeta(ruta)

        except Exception as error:

            self.lbl_estado.configure(text="")

            messagebox.showerror(
                "Error",
                str(error),
                parent=self,
            )

    # =====================================================
    # GENERAR HOJA DE VIDA
    # =====================================================

    def generar_hoja_vida(self):

        dni = self._obtener_dni_seleccionado()

        if dni is None:

            messagebox.showwarning(
                "Reportes",
                "Seleccione un colaborador.",
                parent=self,
            )

            return

        self.lbl_estado.configure(
            text="Generando Hoja de Vida, un momento..."
        )

        self.update_idletasks()

        try:

            ruta = self.controlador.generar_hoja_vida(dni)

            self.lbl_estado.configure(
                text=f"Último archivo generado: {ruta}"
            )

            if messagebox.askyesno(
                "Reporte generado",
                f"Hoja de Vida generada correctamente en:\n\n{ruta}"
                "\n\n¿Desea abrir la carpeta?",
                parent=self,
            ):

                self._abrir_carpeta(ruta)

        except Exception as error:

            self.lbl_estado.configure(text="")

            messagebox.showerror(
                "Error",
                str(error),
                parent=self,
            )
