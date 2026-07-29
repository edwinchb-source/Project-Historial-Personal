import os
import subprocess
import sys
from tkinter import messagebox, ttk

import customtkinter as ctk

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_OSCURO,
    GRIS_TEXTO,
    ROJO_ALERTA,
    VERDE_ESTADO,
)
from assets.estilos import (
    FUENTE_KPI,
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    FUENTE_TITULO_VISTA,
    PADDING_GENERAL,
    RADIO_PANEL,
)
from controllers.calidad_datos import ControllerCalidadDatos


class CalidadDatosView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL)
        self.controlador = ControllerCalidadDatos()
        self.resultado = None
        self.observaciones_visibles = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        self._crear_encabezado()
        self._crear_acciones()
        self._crear_kpis()
        self._crear_filtros()
        self._crear_tabla()
        self._crear_detalle()

        self.after(200, self.analizar_base)

    # =====================================================
    # CONSTRUCCIÓN
    # =====================================================

    def _crear_encabezado(self):
        encabezado = ctk.CTkFrame(self, fg_color="transparent")
        encabezado.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 10),
        )
        encabezado.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            encabezado,
            text="Control de Calidad de Datos",
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            encabezado,
            text=(
                "Analiza consistencia, duplicados, relaciones, fechas y completitud "
                "sin modificar la base."
            ),
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

    def _crear_acciones(self):
        marco = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        marco.grid(row=1, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10))

        self.lbl_estado = ctk.CTkLabel(
            marco,
            text="Pendiente de análisis",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.lbl_estado.pack(side="left", fill="x", expand=True, padx=14, pady=12)

        self.btn_analizar = ctk.CTkButton(
            marco,
            text="Analizar base",
            command=self.analizar_base,
            width=120,
            fg_color=AZUL_PRINCIPAL,
        )
        self.btn_analizar.pack(side="right", padx=(6, 14), pady=9)

        self.btn_exportar = ctk.CTkButton(
            marco,
            text="Exportar Excel",
            command=self.exportar_excel,
            width=120,
            fg_color=AZUL_SECUNDARIO,
        )
        self.btn_exportar.pack(side="right", padx=6, pady=9)

    def _crear_kpis(self):
        marco = ctk.CTkFrame(self, fg_color="transparent")
        marco.grid(row=2, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10))
        for columna in range(5):
            marco.grid_columnconfigure(columna, weight=1)

        configuracion = (
            ("calidad", "Calidad general"),
            ("registros", "Registros analizados"),
            ("criticos", "Críticos"),
            ("advertencias", "Advertencias"),
            ("informativos", "Informativos"),
        )
        self.kpis = {}
        for columna, (clave, titulo) in enumerate(configuracion):
            tarjeta = ctk.CTkFrame(
                marco,
                fg_color=FONDO_PANEL,
                corner_radius=RADIO_PANEL,
                border_width=1,
                border_color=GRIS_BORDE,
            )
            tarjeta.grid(
                row=0,
                column=columna,
                sticky="nsew",
                padx=(0 if columna == 0 else 5, 0 if columna == 4 else 5),
            )
            ctk.CTkLabel(
                tarjeta,
                text=titulo,
                font=FUENTE_TEXTO,
                text_color=GRIS_TEXTO,
            ).pack(pady=(14, 2))
            valor = ctk.CTkLabel(
                tarjeta,
                text="—",
                font=FUENTE_KPI,
                text_color=GRIS_OSCURO,
            )
            valor.pack(pady=(0, 14))
            self.kpis[clave] = valor

    def _crear_filtros(self):
        marco = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        marco.grid(row=3, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10))

        ctk.CTkLabel(marco, text="Módulo", font=FUENTE_TEXTO).pack(
            side="left", padx=(14, 6), pady=10
        )
        self.cbo_modulo = ctk.CTkComboBox(
            marco,
            values=["TODOS"],
            state="readonly",
            width=175,
            command=lambda _: self.aplicar_filtros(),
        )
        self.cbo_modulo.set("TODOS")
        self.cbo_modulo.pack(side="left", padx=(0, 10), pady=10)

        ctk.CTkLabel(marco, text="Severidad", font=FUENTE_TEXTO).pack(
            side="left", padx=(0, 6), pady=10
        )
        self.cbo_severidad = ctk.CTkComboBox(
            marco,
            values=["TODAS", "CRÍTICO", "ADVERTENCIA", "INFORMATIVO"],
            state="readonly",
            width=150,
            command=lambda _: self.aplicar_filtros(),
        )
        self.cbo_severidad.set("TODAS")
        self.cbo_severidad.pack(side="left", padx=(0, 10), pady=10)

        self.txt_busqueda = ctk.CTkEntry(
            marco,
            placeholder_text="Buscar DNI, código, nombre, regla o problema",
            width=330,
        )
        self.txt_busqueda.pack(side="left", fill="x", expand=True, padx=(0, 8), pady=10)
        self.txt_busqueda.bind("<Return>", lambda _: self.aplicar_filtros())

        ctk.CTkButton(
            marco,
            text="Filtrar",
            width=80,
            command=self.aplicar_filtros,
        ).pack(side="left", padx=(0, 14), pady=10)

    def _crear_tabla(self):
        marco = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        marco.grid(row=4, column=0, sticky="nsew", padx=PADDING_GENERAL, pady=(0, 10))
        marco.grid_rowconfigure(0, weight=1)
        marco.grid_columnconfigure(0, weight=1)

        columnas = (
            "severidad",
            "modulo",
            "codigo",
            "registro",
            "regla",
            "problema",
        )
        self.tabla = ttk.Treeview(
            marco,
            columns=columnas,
            show="headings",
            selectmode="browse",
        )
        encabezados = {
            "severidad": "Severidad",
            "modulo": "Módulo",
            "codigo": "DNI / Código",
            "registro": "Registro",
            "regla": "Regla",
            "problema": "Problema detectado",
        }
        anchos = {
            "severidad": 105,
            "modulo": 135,
            "codigo": 115,
            "registro": 245,
            "regla": 175,
            "problema": 470,
        }
        for columna in columnas:
            self.tabla.heading(columna, text=encabezados[columna])
            self.tabla.column(
                columna,
                width=anchos[columna],
                minwidth=80,
                anchor="w",
            )

        barra_y = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview)
        barra_x = ttk.Scrollbar(marco, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=barra_y.set, xscrollcommand=barra_x.set)
        self.tabla.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=(12, 0))
        barra_y.grid(row=0, column=1, sticky="ns", pady=(12, 0), padx=(0, 12))
        barra_x.grid(row=1, column=0, sticky="ew", padx=(12, 0), pady=(0, 12))

        self.tabla.tag_configure("CRÍTICO", background="#FDECEC")
        self.tabla.tag_configure("ADVERTENCIA", background="#FFF7E0")
        self.tabla.tag_configure("INFORMATIVO", background="#EEF7EE")
        self.tabla.bind("<<TreeviewSelect>>", self._mostrar_detalle)

    def _crear_detalle(self):
        marco = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        marco.grid(
            row=5,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(0, PADDING_GENERAL),
        )
        marco.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            marco,
            text="Detalle y acción recomendada",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))
        self.txt_detalle = ctk.CTkTextbox(marco, height=105, wrap="word")
        self.txt_detalle.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 12))
        self.txt_detalle.configure(state="disabled")

    # =====================================================
    # ACCIONES
    # =====================================================

    def analizar_base(self):
        self.btn_analizar.configure(state="disabled", text="Analizando...")
        self.lbl_estado.configure(text="Ejecutando controles de calidad...")
        self.update_idletasks()
        try:
            self.resultado = self.controlador.analizar()
            resumen = self.resultado["resumen"]
            self.kpis["calidad"].configure(
                text=f"{resumen['calidad_general']:.1f}%",
                text_color=self._color_calidad(resumen["calidad_general"]),
            )
            self.kpis["registros"].configure(text=str(resumen["registros_analizados"]))
            self.kpis["criticos"].configure(
                text=str(resumen["criticos"]),
                text_color=ROJO_ALERTA,
            )
            self.kpis["advertencias"].configure(
                text=str(resumen["advertencias"]),
                text_color="#A66A00",
            )
            self.kpis["informativos"].configure(
                text=str(resumen["informativos"]),
                text_color=VERDE_ESTADO,
            )

            modulos = sorted({o["modulo"] for o in self.resultado["observaciones"]})
            valores = ["TODOS"] + modulos
            self.cbo_modulo.configure(values=valores)
            if self.cbo_modulo.get() not in valores:
                self.cbo_modulo.set("TODOS")
            self.aplicar_filtros()
            self.lbl_estado.configure(
                text=(
                    f"Último análisis: {self.resultado['fecha_analisis']} · "
                    "La base no fue modificada."
                )
            )
        except Exception as error:
            self.lbl_estado.configure(text="No fue posible completar el análisis.")
            messagebox.showerror(
                "Calidad de Datos",
                f"No fue posible analizar la base.\n\n{error}",
                parent=self,
            )
        finally:
            self.btn_analizar.configure(state="normal", text="Analizar base")

    def aplicar_filtros(self):
        if self.resultado is None:
            return
        self.observaciones_visibles = self.controlador.filtrar(
            modulo=self.cbo_modulo.get(),
            severidad=self.cbo_severidad.get(),
            texto=self.txt_busqueda.get(),
        )
        for item in self.tabla.get_children():
            self.tabla.delete(item)
        for observacion in self.observaciones_visibles:
            self.tabla.insert(
                "",
                "end",
                iid=str(observacion["id"]),
                values=(
                    observacion["severidad"],
                    observacion["modulo"],
                    observacion.get("codigo", observacion.get("registro_id", "—")),
                    observacion.get("nombre_registro", observacion.get("identificador", "")),
                    observacion["regla"],
                    observacion["problema"],
                ),
                tags=(observacion["severidad"],),
            )
        self.lbl_estado.configure(
            text=(
                f"{len(self.observaciones_visibles)} observaciones visibles de "
                f"{len(self.resultado['observaciones'])}."
            )
        )
        self._escribir_detalle(
            "Seleccione una observación para revisar su detalle y la acción recomendada."
        )

    def _mostrar_detalle(self, _evento=None):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        id_observacion = int(seleccion[0])
        observacion = next(
            (o for o in self.observaciones_visibles if o["id"] == id_observacion),
            None,
        )
        if observacion is None:
            return
        codigo = observacion.get("codigo", observacion.get("registro_id", "—"))
        registro = observacion.get(
            "nombre_registro",
            observacion.get("identificador", "Registro sin nombre"),
        )
        texto = (
            f"Módulo: {observacion['modulo']}\n"
            f"DNI / Código: {codigo}\n"
            f"Registro: {registro}\n"
            f"Severidad: {observacion['severidad']}\n"
            f"Regla: {observacion['regla']}\n\n"
            f"Problema: {observacion['problema']}\n\n"
            f"Acción recomendada: {observacion['recomendacion']}"
        )
        self._escribir_detalle(texto)

    def _escribir_detalle(self, texto):
        self.txt_detalle.configure(state="normal")
        self.txt_detalle.delete("1.0", "end")
        self.txt_detalle.insert("1.0", texto)
        self.txt_detalle.configure(state="disabled")

    def exportar_excel(self):
        try:
            ruta = self.controlador.exportar_excel()
            abrir = messagebox.askyesno(
                "Informe generado",
                f"El informe se generó correctamente:\n\n{ruta}\n\n¿Desea abrirlo?",
                parent=self,
            )
            if abrir:
                self._abrir_archivo(ruta)
        except Exception as error:
            messagebox.showerror(
                "Exportación",
                f"No fue posible generar el Excel.\n\n{error}",
                parent=self,
            )

    @staticmethod
    def _abrir_archivo(ruta):
        ruta = str(ruta)
        if sys.platform == "darwin":
            subprocess.Popen(["open", ruta])
        elif os.name == "nt":
            os.startfile(ruta)
        else:
            subprocess.Popen(["xdg-open", ruta])

    @staticmethod
    def _color_calidad(valor):
        if valor >= 90:
            return VERDE_ESTADO
        if valor >= 70:
            return "#A66A00"
        return ROJO_ALERTA
