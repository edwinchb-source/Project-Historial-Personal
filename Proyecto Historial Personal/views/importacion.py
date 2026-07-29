from __future__ import annotations

from pathlib import Path
import shutil

import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_OSCURO,
    GRIS_TEXTO,
    ROJO_ALERTA,
    VERDE_ESTADO,
)
from assets.estilos import (
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    FUENTE_TITULO_VISTA,
    PADDING_GENERAL,
    RADIO_PANEL,
)
from controllers.importacion import ControllerImportacion
from services.importador_excel import ImportadorExcel


class ImportacionView(ctk.CTkFrame):
    """Vista para analizar e importar colaboradores y experiencias."""

    TIPOS_VISIBLES = {
        "Colaboradores": ImportadorExcel.TIPO_COLABORADORES,
        "Experiencias": ImportadorExcel.TIPO_EXPERIENCIAS,
    }

    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL, corner_radius=0)

        self.controlador = ControllerImportacion()
        self.archivo = None
        self.analisis = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._configurar_treeview()
        self._crear_encabezado()
        self._crear_panel_configuracion()
        self._crear_resumen()
        self._crear_tabla()
        self._crear_estado()
        self._actualizar_controles()

    # =====================================================
    # CONSTRUCCIÓN
    # =====================================================

    def _crear_encabezado(self):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 10),
        )
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame,
            text="Importación Masiva de Datos",
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            frame,
            text=(
                "Analiza un archivo Excel antes de registrar información. "
                "Las filas observadas no se insertan en la base de datos."
            ),
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

    def _crear_panel_configuracion(self):
        panel = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(0, 10),
        )
        panel.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            panel,
            text="Tipo de información",
            font=FUENTE_TEXTO,
            text_color=GRIS_OSCURO,
        ).grid(row=0, column=0, sticky="w", padx=(16, 8), pady=(14, 5))

        self.cbo_tipo = ctk.CTkComboBox(
            panel,
            values=list(self.TIPOS_VISIBLES),
            state="readonly",
            width=190,
            command=self._cambiar_tipo,
        )
        self.cbo_tipo.grid(row=1, column=0, sticky="w", padx=(16, 8), pady=(0, 14))
        self.cbo_tipo.set("Colaboradores")

        ctk.CTkLabel(
            panel,
            text="Archivo Excel",
            font=FUENTE_TEXTO,
            text_color=GRIS_OSCURO,
        ).grid(row=0, column=1, sticky="w", padx=8, pady=(14, 5))

        self.txt_archivo = ctk.CTkEntry(panel, state="disabled")
        self.txt_archivo.grid(row=1, column=1, sticky="ew", padx=8, pady=(0, 14))

        self.btn_seleccionar = ctk.CTkButton(
            panel,
            text="Seleccionar Excel",
            width=135,
            command=self.seleccionar_archivo,
        )
        self.btn_seleccionar.grid(row=1, column=2, padx=8, pady=(0, 14))

        self.btn_plantilla = ctk.CTkButton(
            panel,
            text="Guardar plantilla",
            width=130,
            fg_color=AZUL_SECUNDARIO,
            command=self.guardar_plantilla,
        )
        self.btn_plantilla.grid(row=1, column=3, padx=8, pady=(0, 14))

        self.btn_analizar = ctk.CTkButton(
            panel,
            text="Analizar archivo",
            width=125,
            fg_color=AZUL_PRINCIPAL,
            command=self.analizar_archivo,
        )
        self.btn_analizar.grid(row=1, column=4, padx=(8, 16), pady=(0, 14))

        self.chk_actualizar = ctk.CTkCheckBox(
            panel,
            text="Actualizar colaboradores existentes",
            onvalue=True,
            offvalue=False,
        )
        self.chk_actualizar.grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="w",
            padx=16,
            pady=(0, 14),
        )
        self.chk_actualizar.deselect()

        acciones = ctk.CTkFrame(panel, fg_color="transparent")
        acciones.grid(
            row=2,
            column=3,
            columnspan=2,
            sticky="e",
            padx=16,
            pady=(0, 14),
        )

        self.btn_exportar = ctk.CTkButton(
            acciones,
            text="Exportar resultado",
            width=140,
            fg_color=AZUL_SECUNDARIO,
            command=self.exportar_resultado,
        )
        self.btn_exportar.pack(side="left", padx=(0, 8))

        self.btn_importar = ctk.CTkButton(
            acciones,
            text="Importar válidos",
            width=135,
            fg_color=VERDE_ESTADO,
            command=self.importar_validos,
        )
        self.btn_importar.pack(side="left")

    def _crear_resumen(self):
        self.frame_resumen = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_resumen.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(0, 10),
        )

        for columna in range(5):
            self.frame_resumen.grid_columnconfigure(columna, weight=1)

        self.kpis = {}
        datos = (
            ("total", "Total", AZUL_PRINCIPAL),
            ("validos", "Válidos", VERDE_ESTADO),
            ("nuevos", "Nuevos", AZUL_SECUNDARIO),
            ("actualizaciones", "Por actualizar", "#B7791F"),
            ("errores", "Observados", ROJO_ALERTA),
        )

        for columna, (clave, titulo, color) in enumerate(datos):
            tarjeta = ctk.CTkFrame(
                self.frame_resumen,
                fg_color=FONDO_PANEL,
                corner_radius=RADIO_PANEL,
                border_width=1,
                border_color=GRIS_BORDE,
            )
            tarjeta.grid(
                row=0,
                column=columna,
                sticky="ew",
                padx=(0 if columna == 0 else 5, 0 if columna == 4 else 5),
            )

            ctk.CTkLabel(
                tarjeta,
                text=titulo,
                font=FUENTE_TEXTO,
                text_color=GRIS_TEXTO,
            ).pack(pady=(9, 1))

            etiqueta = ctk.CTkLabel(
                tarjeta,
                text="0",
                font=("Arial", 22, "bold"),
                text_color=color,
            )
            etiqueta.pack(pady=(0, 9))
            self.kpis[clave] = etiqueta

    def _crear_tabla(self):
        contenedor = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        contenedor.grid(
            row=3,
            column=0,
            sticky="nsew",
            padx=PADDING_GENERAL,
            pady=(0, 10),
        )
        contenedor.grid_rowconfigure(0, weight=1)
        contenedor.grid_columnconfigure(0, weight=1)

        columnas = ("fila", "clave", "accion", "resultado", "observacion")
        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            style="Importacion.Treeview",
        )

        titulos = {
            "fila": "Fila",
            "clave": "Clave",
            "accion": "Acción",
            "resultado": "Resultado",
            "observacion": "Observación",
        }
        anchos = {
            "fila": 60,
            "clave": 250,
            "accion": 115,
            "resultado": 115,
            "observacion": 620,
        }

        for columna in columnas:
            self.tabla.heading(columna, text=titulos[columna])
            self.tabla.column(
                columna,
                width=anchos[columna],
                minwidth=50,
                anchor="center" if columna != "observacion" else "w",
            )

        scroll_y = ttk.Scrollbar(contenedor, orient="vertical", command=self.tabla.yview)
        scroll_x = ttk.Scrollbar(contenedor, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(
            yscrollcommand=scroll_y.set,
            xscrollcommand=scroll_x.set,
        )

        self.tabla.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

        self.tabla.tag_configure("valido", background="#E8F5E9")
        self.tabla.tag_configure("actualizar", background="#FFF8E1")
        self.tabla.tag_configure("error", background="#FDECEC")
        self.tabla.tag_configure("sin_cambios", background="#F4F6F8")

    def _crear_estado(self):
        self.lbl_estado = ctk.CTkLabel(
            self,
            text="Seleccione una plantilla o un archivo Excel para iniciar.",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.lbl_estado.grid(
            row=4,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(0, PADDING_GENERAL),
        )

    def _configurar_treeview(self):
        estilo = ttk.Style()
        try:
            estilo.theme_use("clam")
        except Exception:
            pass

        estilo.configure(
            "Importacion.Treeview",
            background=BLANCO,
            foreground=GRIS_OSCURO,
            fieldbackground=BLANCO,
            rowheight=32,
            borderwidth=0,
        )
        estilo.configure(
            "Importacion.Treeview.Heading",
            background=AZUL_PRINCIPAL,
            foreground=BLANCO,
            font=("Arial", 10, "bold"),
            relief="flat",
        )

    # =====================================================
    # ACCIONES
    # =====================================================

    def _tipo_actual(self):
        return self.TIPOS_VISIBLES.get(
            self.cbo_tipo.get(),
            ImportadorExcel.TIPO_COLABORADORES,
        )

    def _cambiar_tipo(self, _valor=None):
        self.archivo = None
        self.analisis = None
        self._mostrar_ruta("")
        self._limpiar_tabla()
        self._actualizar_resumen()
        self._actualizar_controles()
        self.lbl_estado.configure(
            text="Tipo de importación cambiado. Seleccione el archivo correspondiente."
        )

    def seleccionar_archivo(self):
        ruta = filedialog.askopenfilename(
            parent=self,
            title="Seleccionar archivo Excel",
            filetypes=[
                ("Archivos Excel", "*.xlsx *.xlsm"),
                ("Todos los archivos", "*.*"),
            ],
        )

        if not ruta:
            return

        self.archivo = Path(ruta)
        self.analisis = None
        self._mostrar_ruta(str(self.archivo))
        self._limpiar_tabla()
        self._actualizar_resumen()
        self._actualizar_controles()
        self.lbl_estado.configure(text="Archivo seleccionado. Presione Analizar archivo.")

    def guardar_plantilla(self):
        try:
            origen = self.controlador.obtener_plantilla(self._tipo_actual())
            destino = filedialog.asksaveasfilename(
                parent=self,
                title="Guardar plantilla Excel",
                initialfile=origen.name,
                defaultextension=".xlsx",
                filetypes=[("Archivo Excel", "*.xlsx")],
            )

            if not destino:
                return

            shutil.copy2(origen, destino)
            messagebox.showinfo(
                "Plantilla",
                f"Plantilla guardada correctamente:\n{destino}",
                parent=self,
            )
        except Exception as error:
            messagebox.showerror("Plantilla", str(error), parent=self)

    def analizar_archivo(self):
        if self.archivo is None:
            messagebox.showwarning(
                "Importación",
                "Seleccione un archivo Excel.",
                parent=self,
            )
            return

        try:
            self._estado_proceso(True, "Analizando...")
            self.update_idletasks()

            self.analisis = self.controlador.analizar(
                self.archivo,
                self._tipo_actual(),
            )
            self._mostrar_analisis()
            self.lbl_estado.configure(
                text=(
                    f"Análisis completado: {self.analisis['validos']} fila(s) válida(s) "
                    f"y {self.analisis['errores']} observada(s)."
                )
            )
        except Exception as error:
            self.analisis = None
            self._limpiar_tabla()
            self._actualizar_resumen()
            messagebox.showerror("Análisis de Excel", str(error), parent=self)
        finally:
            self._estado_proceso(False)
            self._actualizar_controles()

    def importar_validos(self):
        if not self.analisis:
            messagebox.showwarning(
                "Importación",
                "Primero debe analizar el archivo.",
                parent=self,
            )
            return

        actualizar = bool(self.chk_actualizar.get())
        mensaje = (
            "Se importarán únicamente las filas válidas. "
            "Las filas observadas serán omitidas."
        )

        if self._tipo_actual() == ImportadorExcel.TIPO_COLABORADORES:
            mensaje += (
                "\n\nLos colaboradores existentes "
                + ("serán actualizados." if actualizar else "no serán modificados.")
            )

        if not messagebox.askyesno(
            "Confirmar importación",
            mensaje,
            parent=self,
        ):
            return

        try:
            self._estado_proceso(True, "Importando...")
            self.update_idletasks()

            resultado = self.controlador.importar(
                self.analisis,
                actualizar_existentes=actualizar,
            )

            messagebox.showinfo(
                "Importación completada",
                (
                    f"Registros insertados: {resultado['insertados']}\n"
                    f"Registros actualizados: {resultado['actualizados']}\n"
                    f"Registros omitidos: {resultado['omitidos']}"
                ),
                parent=self,
            )

            # Reanalizar evita una segunda importación accidental.
            self.analisis = self.controlador.analizar(
                self.archivo,
                self._tipo_actual(),
            )
            self._mostrar_analisis()
            self.lbl_estado.configure(text="Importación terminada y archivo reanalizado.")
        except Exception as error:
            messagebox.showerror("Importación", str(error), parent=self)
        finally:
            self._estado_proceso(False)
            self._actualizar_controles()

    def exportar_resultado(self):
        if not self.analisis:
            messagebox.showwarning(
                "Resultado",
                "Primero debe analizar un archivo.",
                parent=self,
            )
            return

        destino = filedialog.asksaveasfilename(
            parent=self,
            title="Exportar resultado del análisis",
            initialfile="resultado_importacion.xlsx",
            defaultextension=".xlsx",
            filetypes=[("Archivo Excel", "*.xlsx")],
        )

        if not destino:
            return

        try:
            ruta = self.controlador.exportar_resultado(self.analisis, destino)
            messagebox.showinfo(
                "Resultado",
                f"Resultado exportado correctamente:\n{ruta}",
                parent=self,
            )
        except Exception as error:
            messagebox.showerror("Resultado", str(error), parent=self)

    # =====================================================
    # PRESENTACIÓN DE DATOS
    # =====================================================

    def _mostrar_analisis(self):
        self._limpiar_tabla()

        for fila in self.analisis.get("filas", []):
            if not fila["valido"]:
                etiqueta = "error"
            elif fila["accion"] == ImportadorExcel.ACCION_ACTUALIZAR:
                etiqueta = "actualizar"
            elif fila["accion"] == ImportadorExcel.ACCION_SIN_CAMBIOS:
                etiqueta = "sin_cambios"
            else:
                etiqueta = "valido"

            self.tabla.insert(
                "",
                "end",
                values=(
                    fila["numero_fila"],
                    fila["clave"],
                    fila["accion"],
                    "VÁLIDO" if fila["valido"] else "OBSERVADO",
                    fila["observacion"],
                ),
                tags=(etiqueta,),
            )

        self._actualizar_resumen()

    def _actualizar_resumen(self):
        datos = self.analisis or {}
        for clave, etiqueta in self.kpis.items():
            etiqueta.configure(text=str(datos.get(clave, 0)))

    def _limpiar_tabla(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

    def _mostrar_ruta(self, ruta):
        self.txt_archivo.configure(state="normal")
        self.txt_archivo.delete(0, "end")
        self.txt_archivo.insert(0, ruta)
        self.txt_archivo.configure(state="disabled")

    def _actualizar_controles(self):
        es_colaboradores = (
            self._tipo_actual() == ImportadorExcel.TIPO_COLABORADORES
        )
        self.chk_actualizar.configure(
            state="normal" if es_colaboradores else "disabled"
        )
        if not es_colaboradores:
            self.chk_actualizar.deselect()

        tiene_analisis = bool(self.analisis)
        permitir_importar = tiene_analisis and self.controlador.permite_importar
        self.btn_importar.configure(
            state="normal" if permitir_importar else "disabled"
        )
        self.btn_exportar.configure(
            state="normal" if tiene_analisis else "disabled"
        )

    def _estado_proceso(self, procesando, texto=None):
        estado = "disabled" if procesando else "normal"
        self.btn_seleccionar.configure(state=estado)
        self.btn_plantilla.configure(state=estado)
        self.btn_analizar.configure(
            state=estado,
            text=texto if procesando and texto else "Analizar archivo",
        )
        if procesando:
            self.btn_importar.configure(state="disabled")
            self.btn_exportar.configure(state="disabled")
        else:
            self._actualizar_controles()
