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


class DashboardView(ctk.CTkFrame):
    def __init__(self, master, controller):
        super().__init__(master, fg_color=FONDO_GENERAL)
        self.controller = controller
        self.datos = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._crear_encabezado()
        self._crear_kpis()
        self._crear_preparacion()
        self._crear_paneles()

        self.after(150, self.cargar_datos)

    # =====================================================
    # CONSTRUCCIÓN
    # =====================================================

    def _crear_encabezado(self):
        marco = ctk.CTkFrame(self, fg_color="transparent")
        marco.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 10),
        )
        marco.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            marco,
            text="Dashboard Ejecutivo",
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        self.lbl_estado = ctk.CTkLabel(
            marco,
            text="Consolidando indicadores operativos...",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.lbl_estado.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        self.btn_actualizar = ctk.CTkButton(
            marco,
            text="Actualizar",
            width=110,
            command=self.cargar_datos,
            fg_color=AZUL_PRINCIPAL,
        )
        self.btn_actualizar.grid(row=0, column=1, rowspan=2, padx=(10, 0))

        self.btn_exportar = ctk.CTkButton(
            marco,
            text="Exportar Excel",
            width=120,
            command=self.exportar_excel,
            fg_color=AZUL_SECUNDARIO,
        )
        self.btn_exportar.grid(row=0, column=2, rowspan=2, padx=(8, 0))

    def _crear_kpis(self):
        marco = ctk.CTkFrame(self, fg_color="transparent")
        marco.grid(row=1, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10))
        for columna in range(4):
            marco.grid_columnconfigure(columna, weight=1)

        configuracion = (
            ("colaboradores", "Colaboradores activos"),
            ("con_historial", "Con historial"),
            ("sin_historial", "Sin historial"),
            ("experiencias", "Experiencias"),
            ("desempeno", "Desempeño promedio"),
            ("calidad", "Calidad de datos"),
            ("criticos", "Observaciones críticas"),
            ("proyectos", "Proyectos activos"),
        )
        self.kpis = {}
        for indice, (clave, titulo) in enumerate(configuracion):
            fila, columna = divmod(indice, 4)
            tarjeta = ctk.CTkFrame(
                marco,
                fg_color=FONDO_PANEL,
                corner_radius=RADIO_PANEL,
                border_width=1,
                border_color=GRIS_BORDE,
            )
            tarjeta.grid(
                row=fila,
                column=columna,
                sticky="nsew",
                padx=(0 if columna == 0 else 5, 0 if columna == 3 else 5),
                pady=(0 if fila == 0 else 5, 5 if fila == 0 else 0),
            )
            ctk.CTkLabel(
                tarjeta,
                text=titulo,
                font=FUENTE_TEXTO,
                text_color=GRIS_TEXTO,
            ).pack(pady=(12, 2))
            valor = ctk.CTkLabel(
                tarjeta,
                text="—",
                font=FUENTE_KPI,
                text_color=AZUL_PRINCIPAL,
            )
            valor.pack(pady=(0, 12))
            self.kpis[clave] = valor

    def _crear_preparacion(self):
        marco = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        marco.grid(row=2, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10))
        marco.grid_columnconfigure((1, 3), weight=1)

        ctk.CTkLabel(
            marco,
            text="Preparación operativa de la base",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
        ).grid(row=0, column=0, columnspan=4, sticky="w", padx=14, pady=(12, 8))

        ctk.CTkLabel(marco, text="Cobertura de historial", font=FUENTE_TEXTO).grid(
            row=1, column=0, sticky="w", padx=(14, 8), pady=(0, 12)
        )
        self.barra_historial = ctk.CTkProgressBar(marco, height=14)
        self.barra_historial.grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=(0, 12))
        self.lbl_historial = ctk.CTkLabel(marco, text="0.0%", width=65, font=FUENTE_TEXTO)
        self.lbl_historial.grid(row=1, column=2, sticky="w", padx=(0, 20), pady=(0, 12))

        ctk.CTkLabel(marco, text="Calidad general", font=FUENTE_TEXTO).grid(
            row=1, column=3, sticky="e", padx=(0, 8), pady=(0, 12)
        )
        self.barra_calidad = ctk.CTkProgressBar(marco, height=14)
        self.barra_calidad.grid(row=1, column=4, sticky="ew", padx=(0, 8), pady=(0, 12))
        self.lbl_calidad = ctk.CTkLabel(marco, text="0.0%", width=65, font=FUENTE_TEXTO)
        self.lbl_calidad.grid(row=1, column=5, sticky="w", padx=(0, 14), pady=(0, 12))
        marco.grid_columnconfigure(4, weight=1)

    def _crear_paneles(self):
        marco = ctk.CTkFrame(self, fg_color="transparent")
        marco.grid(row=3, column=0, sticky="nsew", padx=PADDING_GENERAL, pady=(0, PADDING_GENERAL))
        marco.grid_columnconfigure((0, 1, 2), weight=1)
        marco.grid_rowconfigure(0, weight=1)

        self.tabla_categorias = self._crear_panel_tabla(
            marco,
            0,
            "Distribución por categoría",
            ("categoria", "cantidad", "porcentaje"),
            {"categoria": "Categoría", "cantidad": "Cantidad", "porcentaje": "%"},
            {"categoria": 100, "cantidad": 75, "porcentaje": 75},
        )
        self.tabla_clientes = self._crear_panel_tabla(
            marco,
            1,
            "Clientes con mayor experiencia",
            ("nombre", "colaboradores", "experiencias"),
            {"nombre": "Cliente", "colaboradores": "Personal", "experiencias": "Exper."},
            {"nombre": 160, "colaboradores": 75, "experiencias": 75},
        )
        self.tabla_alertas = self._crear_panel_tabla(
            marco,
            2,
            "Alertas de calidad",
            ("modulo", "calidad", "criticos", "advertencias"),
            {
                "modulo": "Módulo",
                "calidad": "Calidad",
                "criticos": "Crít.",
                "advertencias": "Adv.",
            },
            {"modulo": 145, "calidad": 75, "criticos": 60, "advertencias": 60},
        )

    def _crear_panel_tabla(self, master, columna, titulo, columnas, encabezados, anchos):
        panel = ctk.CTkFrame(
            master,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(
            row=0,
            column=columna,
            sticky="nsew",
            padx=(0 if columna == 0 else 5, 0 if columna == 2 else 5),
        )
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel,
            text=titulo,
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))

        tabla = ttk.Treeview(panel, columns=columnas, show="headings", height=10)
        for campo in columnas:
            tabla.heading(campo, text=encabezados[campo])
            tabla.column(campo, width=anchos[campo], minwidth=55, anchor="w")
        tabla.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        return tabla

    # =====================================================
    # DATOS
    # =====================================================

    def cargar_datos(self):
        self.btn_actualizar.configure(state="disabled", text="Actualizando...")
        self.lbl_estado.configure(text="Consolidando indicadores operativos...")
        self.update_idletasks()
        try:
            self.datos = self.controller.obtener_dashboard_ejecutivo()
            resumen = self.datos["resumen"]

            self.kpis["colaboradores"].configure(text=str(resumen.get("colaboradores", 0)))
            self.kpis["con_historial"].configure(text=str(resumen.get("con_historial", 0)))
            self.kpis["sin_historial"].configure(
                text=str(resumen.get("sin_historial", 0)),
                text_color="#A66A00" if resumen.get("sin_historial", 0) else VERDE_ESTADO,
            )
            self.kpis["experiencias"].configure(text=str(resumen.get("experiencias", 0)))
            self.kpis["desempeno"].configure(text=f"{resumen.get('promedio_desempeno', 0):.2f}")
            self.kpis["calidad"].configure(
                text=f"{resumen.get('calidad_general', 0):.1f}%",
                text_color=self._color_porcentaje(resumen.get("calidad_general", 0)),
            )
            self.kpis["criticos"].configure(
                text=str(resumen.get("criticos", 0)),
                text_color=ROJO_ALERTA if resumen.get("criticos", 0) else VERDE_ESTADO,
            )
            self.kpis["proyectos"].configure(text=str(resumen.get("proyectos", 0)))

            cobertura = float(resumen.get("cobertura_historial", 0))
            calidad = float(resumen.get("calidad_general", 0))
            self.barra_historial.set(max(0, min(1, cobertura / 100)))
            self.lbl_historial.configure(text=f"{cobertura:.1f}%")
            self.barra_calidad.set(max(0, min(1, calidad / 100)))
            self.lbl_calidad.configure(text=f"{calidad:.1f}%")

            self._llenar_categorias(self.datos.get("categorias", []))
            self._llenar_clientes(self.datos.get("top_clientes", []))
            self._llenar_alertas(self.datos.get("alertas_calidad", []))

            self.lbl_estado.configure(
                text=(
                    f"Cobertura histórica: {cobertura:.1f}% · "
                    f"Promedio de participaciones por colaborador: "
                    f"{resumen.get('promedio_participaciones', 0):.2f}"
                )
            )
        except Exception as error:
            self.lbl_estado.configure(text="No fue posible actualizar el Dashboard.")
            messagebox.showerror(
                "Dashboard Ejecutivo",
                f"No fue posible consolidar los indicadores.\n\n{error}",
                parent=self,
            )
        finally:
            self.btn_actualizar.configure(state="normal", text="Actualizar")

    def _llenar_categorias(self, filas):
        self._limpiar(self.tabla_categorias)
        for fila in filas:
            self.tabla_categorias.insert(
                "",
                "end",
                values=(fila["categoria"], fila["cantidad"], f"{fila['porcentaje']:.1f}%"),
            )

    def _llenar_clientes(self, filas):
        self._limpiar(self.tabla_clientes)
        for fila in filas:
            self.tabla_clientes.insert(
                "",
                "end",
                values=(fila["nombre"], fila["colaboradores"], fila["experiencias"]),
            )
        if not filas:
            self.tabla_clientes.insert("", "end", values=("Sin experiencias", 0, 0))

    def _llenar_alertas(self, filas):
        self._limpiar(self.tabla_alertas)
        for fila in filas:
            self.tabla_alertas.insert(
                "",
                "end",
                values=(
                    fila["modulo"],
                    f"{fila['calidad']:.1f}%",
                    fila["criticos"],
                    fila["advertencias"],
                ),
            )
        if not filas:
            self.tabla_alertas.insert("", "end", values=("Sin alertas", "100.0%", 0, 0))

    @staticmethod
    def _limpiar(tabla):
        for item in tabla.get_children():
            tabla.delete(item)

    # =====================================================
    # EXPORTACIÓN
    # =====================================================

    def exportar_excel(self):
        try:
            ruta = self.controller.exportar_excel()
            abrir = messagebox.askyesno(
                "Dashboard exportado",
                f"El resumen ejecutivo se generó correctamente:\n\n{ruta}\n\n¿Desea abrirlo?",
                parent=self,
            )
            if abrir:
                self._abrir_archivo(ruta)
        except Exception as error:
            messagebox.showerror(
                "Dashboard Ejecutivo",
                f"No fue posible exportar el resumen.\n\n{error}",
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
    def _color_porcentaje(valor):
        if valor >= 90:
            return VERDE_ESTADO
        if valor >= 70:
            return "#A66A00"
        return ROJO_ALERTA
