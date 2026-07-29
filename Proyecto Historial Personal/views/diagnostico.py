from __future__ import annotations

import os
import platform
import subprocess
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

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
from assets.estilos import FUENTE_SUBTITULO, FUENTE_TEXTO, FUENTE_TITULO_VISTA, PADDING_GENERAL, RADIO_PANEL
from controllers.diagnostico import ControllerDiagnostico
from services.app_logger import ruta_logs


class DiagnosticoView(ctk.CTkFrame):
    """Panel de estabilidad, integridad y soporte de la aplicación local."""

    COLOR_ADVERTENCIA = "#B26A00"

    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL)
        self.controlador = ControllerDiagnostico()
        self.resultado = None
        self.items_por_iid = {}
        self.errores_por_iid = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._crear_encabezado()
        self._crear_acciones()
        self._crear_indicadores()
        self._crear_pestanas()
        self.after(100, self.analizar)

    def _crear_encabezado(self):
        ctk.CTkLabel(
            self,
            text="Estabilidad, Auditoría y Diagnóstico",
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(PADDING_GENERAL, 2))
        ctk.CTkLabel(
            self,
            text=(
                "Verifica la base, respaldos, dependencias, auditoría y errores sin modificar "
                "los registros operativos."
            ),
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10))

    def _crear_acciones(self):
        frame = ctk.CTkFrame(
            self, fg_color=FONDO_PANEL, corner_radius=RADIO_PANEL,
            border_width=1, border_color=GRIS_BORDE,
        )
        frame.grid(row=2, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10))
        frame.grid_columnconfigure(0, weight=1)

        self.lbl_ultimo = ctk.CTkLabel(
            frame, text="Diagnóstico pendiente", text_color=GRIS_TEXTO,
            font=FUENTE_TEXTO, anchor="w",
        )
        self.lbl_ultimo.grid(row=0, column=0, sticky="ew", padx=16, pady=14)

        ctk.CTkButton(
            frame, text="Abrir carpeta de logs", width=150,
            fg_color=AZUL_SECUNDARIO, command=self.abrir_logs,
        ).grid(row=0, column=1, padx=(4, 4), pady=10)
        ctk.CTkButton(
            frame, text="Exportar reporte", width=140,
            fg_color=AZUL_SECUNDARIO, command=self.exportar,
        ).grid(row=0, column=2, padx=(4, 4), pady=10)
        ctk.CTkButton(
            frame, text="Analizar sistema", width=140,
            fg_color=AZUL_PRINCIPAL, command=self.analizar,
        ).grid(row=0, column=3, padx=(4, 14), pady=10)

    def _crear_indicadores(self):
        # Los indicadores quedan dentro de la primera pestaña para mantener una interfaz compacta.
        pass

    def _crear_pestanas(self):
        self.tabs = ctk.CTkTabview(self, fg_color=FONDO_GENERAL)
        self.tabs.grid(row=3, column=0, sticky="nsew", padx=PADDING_GENERAL, pady=(0, PADDING_GENERAL))
        self.tabs.add("Verificaciones")
        self.tabs.add("Errores registrados")
        self._crear_tab_verificaciones(self.tabs.tab("Verificaciones"))
        self._crear_tab_errores(self.tabs.tab("Errores registrados"))

    def _crear_tab_verificaciones(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        indicadores = ctk.CTkFrame(tab, fg_color="transparent")
        indicadores.grid(row=0, column=0, sticky="ew", pady=(4, 10))
        for i in range(4):
            indicadores.grid_columnconfigure(i, weight=1)

        self.kpis = {}
        for col, (clave, titulo) in enumerate((
            ("estado_general", "Estado general"),
            ("correctos", "Controles correctos"),
            ("advertencias", "Advertencias"),
            ("criticos", "Críticos"),
        )):
            card = ctk.CTkFrame(
                indicadores, fg_color=FONDO_PANEL, corner_radius=RADIO_PANEL,
                border_width=1, border_color=GRIS_BORDE,
            )
            card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 5, 5 if col < 3 else 0))
            valor = ctk.CTkLabel(card, text="-", font=(FUENTE_TITULO_VISTA[0], 28, "bold"), text_color=AZUL_PRINCIPAL)
            valor.pack(pady=(14, 2))
            ctk.CTkLabel(card, text=titulo, font=FUENTE_TEXTO, text_color=GRIS_TEXTO).pack(pady=(0, 14))
            self.kpis[clave] = valor

        panel = ctk.CTkFrame(
            tab, fg_color=FONDO_PANEL, corner_radius=RADIO_PANEL,
            border_width=1, border_color=GRIS_BORDE,
        )
        panel.grid(row=1, column=0, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(0, weight=1)

        columnas = ("estado", "componente", "resultado", "detalle", "accion")
        self.tabla = ttk.Treeview(panel, columns=columnas, show="headings", height=15)
        textos = {
            "estado": "Estado", "componente": "Componente", "resultado": "Resultado",
            "detalle": "Detalle", "accion": "Acción recomendada",
        }
        anchos = {"estado": 105, "componente": 210, "resultado": 210, "detalle": 390, "accion": 390}
        for col in columnas:
            self.tabla.heading(col, text=textos[col])
            self.tabla.column(col, width=anchos[col], minwidth=80, anchor="w")
        self.tabla.tag_configure("OK", background="#EAF6EC")
        self.tabla.tag_configure("ADVERTENCIA", background="#FFF6DF")
        self.tabla.tag_configure("CRITICO", background="#FDEBEC")

        scroll_y = ttk.Scrollbar(panel, orient="vertical", command=self.tabla.yview)
        scroll_x = ttk.Scrollbar(panel, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tabla.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=(12, 0))
        scroll_y.grid(row=0, column=1, sticky="ns", pady=(12, 0), padx=(0, 12))
        scroll_x.grid(row=1, column=0, sticky="ew", padx=(12, 0), pady=(0, 12))
        self.tabla.bind("<<TreeviewSelect>>", self._mostrar_detalle_item)

        self.detalle = ctk.CTkTextbox(panel, height=105, wrap="word", fg_color="#F8FAFB", text_color=GRIS_OSCURO)
        self.detalle.grid(row=2, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 12))
        self.detalle.configure(state="disabled")

    def _crear_tab_errores(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        barra = ctk.CTkFrame(tab, fg_color="transparent")
        barra.grid(row=0, column=0, sticky="ew", pady=(4, 8))
        barra.grid_columnconfigure(0, weight=1)
        self.chk_pendientes = ctk.CTkCheckBox(
            barra, text="Mostrar solo pendientes", command=self.cargar_errores,
            onvalue=True, offvalue=False,
        )
        self.chk_pendientes.grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            barra, text="Marcar como revisado", width=170,
            command=self.marcar_error_revisado,
        ).grid(row=0, column=1, padx=(8, 0))
        ctk.CTkButton(
            barra, text="Actualizar", width=100,
            command=self.cargar_errores,
        ).grid(row=0, column=2, padx=(8, 0))

        panel = ctk.CTkFrame(
            tab, fg_color=FONDO_PANEL, corner_radius=RADIO_PANEL,
            border_width=1, border_color=GRIS_BORDE,
        )
        panel.grid(row=1, column=0, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(0, weight=1)

        columnas = ("fecha", "usuario", "modulo", "tipo", "mensaje", "revisado")
        self.tabla_errores = ttk.Treeview(panel, columns=columnas, show="headings", height=14)
        encabezados = {
            "fecha": "Fecha", "usuario": "Usuario", "modulo": "Módulo",
            "tipo": "Tipo", "mensaje": "Mensaje", "revisado": "Revisado",
        }
        anchos = {"fecha": 155, "usuario": 130, "modulo": 150, "tipo": 190, "mensaje": 520, "revisado": 90}
        for col in columnas:
            self.tabla_errores.heading(col, text=encabezados[col])
            self.tabla_errores.column(col, width=anchos[col], minwidth=80, anchor="w")
        self.tabla_errores.tag_configure("PENDIENTE", background="#FDEBEC")
        self.tabla_errores.tag_configure("REVISADO", background="#EAF6EC")
        sy = ttk.Scrollbar(panel, orient="vertical", command=self.tabla_errores.yview)
        sx = ttk.Scrollbar(panel, orient="horizontal", command=self.tabla_errores.xview)
        self.tabla_errores.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.tabla_errores.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=(12, 0))
        sy.grid(row=0, column=1, sticky="ns", padx=(0, 12), pady=(12, 0))
        sx.grid(row=1, column=0, sticky="ew", padx=(12, 0), pady=(0, 12))
        self.tabla_errores.bind("<<TreeviewSelect>>", self._mostrar_detalle_error)

        self.detalle_error = ctk.CTkTextbox(panel, height=120, wrap="word", fg_color="#F8FAFB", text_color=GRIS_OSCURO)
        self.detalle_error.grid(row=2, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 12))
        self.detalle_error.configure(state="disabled")

    def analizar(self):
        try:
            self.configure(cursor="watch")
            self.update_idletasks()
            resultado = self.controlador.analizar()
            self.resultado = resultado
            self.lbl_ultimo.configure(
                text=(
                    f"Último análisis: {resultado['entorno']['fecha_diagnostico'].replace('T', ' ')} · "
                    "La base no fue modificada."
                )
            )
            colores = {"OK": VERDE_ESTADO, "ADVERTENCIA": self.COLOR_ADVERTENCIA, "CRITICO": ROJO_ALERTA}
            self.kpis["estado_general"].configure(
                text=resultado["estado_general"], text_color=colores.get(resultado["estado_general"], AZUL_PRINCIPAL)
            )
            self.kpis["correctos"].configure(text=str(resultado["correctos"]), text_color=VERDE_ESTADO)
            self.kpis["advertencias"].configure(text=str(resultado["advertencias"]), text_color=self.COLOR_ADVERTENCIA)
            self.kpis["criticos"].configure(text=str(resultado["criticos"]), text_color=ROJO_ALERTA)

            for iid in self.tabla.get_children():
                self.tabla.delete(iid)
            self.items_por_iid.clear()
            for pos, item in enumerate(resultado["items"]):
                iid = f"i{pos}"
                self.items_por_iid[iid] = item
                self.tabla.insert(
                    "", "end", iid=iid,
                    values=(item["estado"], item["componente"], item["resultado"], item["detalle"], item["accion"]),
                    tags=(item["estado"],),
                )
            self.cargar_errores()
        except Exception as error:
            messagebox.showerror("Diagnóstico", str(error), parent=self)
        finally:
            self.configure(cursor="")

    def cargar_errores(self):
        try:
            solo = bool(self.chk_pendientes.get())
            filas = self.controlador.listar_errores(500, solo)
            for iid in self.tabla_errores.get_children():
                self.tabla_errores.delete(iid)
            self.errores_por_iid.clear()
            for fila in filas:
                iid = f"e{fila['idError']}"
                self.errores_por_iid[iid] = fila
                revisado = "SI" if fila.get("revisado") else "NO"
                self.tabla_errores.insert(
                    "", "end", iid=iid,
                    values=(
                        str(fila.get("fechaHora", "")).replace("T", " "),
                        fila.get("usuario", ""), fila.get("modulo", ""),
                        fila.get("tipoError", ""), fila.get("mensaje", ""), revisado,
                    ),
                    tags=("REVISADO" if fila.get("revisado") else "PENDIENTE",),
                )
        except Exception as error:
            messagebox.showerror("Errores registrados", str(error), parent=self)

    def _mostrar_detalle_item(self, _event=None):
        seleccion = self.tabla.selection()
        if not seleccion:
            return
        item = self.items_por_iid.get(seleccion[0], {})
        texto = (
            f"Estado: {item.get('estado', '')}\n"
            f"Componente: {item.get('componente', '')}\n"
            f"Resultado: {item.get('resultado', '')}\n\n"
            f"Detalle:\n{item.get('detalle', '')}\n\n"
            f"Acción recomendada:\n{item.get('accion', '')}"
        )
        self._poner_texto(self.detalle, texto)

    def _mostrar_detalle_error(self, _event=None):
        seleccion = self.tabla_errores.selection()
        if not seleccion:
            return
        fila = self.errores_por_iid.get(seleccion[0], {})
        texto = (
            f"Fecha: {fila.get('fechaHora', '')}\nUsuario: {fila.get('usuario', '')}\n"
            f"Módulo: {fila.get('modulo', '')}\nTipo: {fila.get('tipoError', '')}\n"
            f"Mensaje: {fila.get('mensaje', '')}\n\nTraceback:\n{fila.get('traceback', '')}"
        )
        self._poner_texto(self.detalle_error, texto)

    @staticmethod
    def _poner_texto(widget, texto):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", texto)
        widget.configure(state="disabled")

    def marcar_error_revisado(self):
        seleccion = self.tabla_errores.selection()
        if not seleccion:
            messagebox.showwarning("Errores", "Seleccione un error.", parent=self)
            return
        fila = self.errores_por_iid.get(seleccion[0])
        if not fila:
            return
        self.controlador.marcar_error_revisado(fila["idError"], "Revisado desde Diagnóstico 2.6")
        self.cargar_errores()

    def exportar(self):
        try:
            ruta = filedialog.asksaveasfilename(
                parent=self,
                title="Guardar diagnóstico",
                defaultextension=".xlsx",
                filetypes=[("Excel", "*.xlsx")],
                initialfile="Diagnostico_MAININ_Workforce_Planner.xlsx",
            )
            if not ruta:
                return
            salida = self.controlador.exportar(ruta)
            messagebox.showinfo("Diagnóstico", f"Reporte generado:\n\n{salida}", parent=self)
        except Exception as error:
            messagebox.showerror("Diagnóstico", str(error), parent=self)

    def abrir_logs(self):
        carpeta = ruta_logs()
        try:
            if platform.system() == "Darwin":
                subprocess.Popen(["open", str(carpeta)])
            elif platform.system() == "Windows":
                os.startfile(str(carpeta))  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", str(carpeta)])
        except Exception as error:
            messagebox.showinfo("Carpeta de logs", f"Ruta:\n{carpeta}\n\n{error}", parent=self)
