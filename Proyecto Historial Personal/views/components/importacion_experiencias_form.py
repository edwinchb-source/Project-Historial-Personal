from pathlib import Path
import shutil

import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk

from controllers.importacion_experiencias import ControllerImportacionExperiencias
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
from assets.estilos import FUENTE_SUBTITULO, FUENTE_TEXTO


class ImportacionExperienciasDialog(ctk.CTkToplevel):
    """Ventana de análisis e importación masiva de experiencias."""

    def __init__(self, master, al_importar=None):
        super().__init__(master)
        self.title("Importación masiva de experiencias")
        self.geometry("1240x760")
        self.minsize(1060, 650)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master.winfo_toplevel())
        self.grab_set()

        self.controlador = ControllerImportacionExperiencias()
        self.al_importar = al_importar
        self.archivo = None
        self.analisis = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._configurar_estilo_tabla()
        self._crear_encabezado()
        self._crear_panel_archivo()
        self._crear_kpis()
        self._crear_tabla()
        self._crear_pie()
        self._actualizar_controles()

    # =====================================================
    # CONSTRUCCIÓN
    # =====================================================

    def _crear_encabezado(self):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame,
            text="Importación Masiva de Experiencias / Participaciones",
            font=("Arial", 24, "bold"),
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            frame,
            text=(
                "Analiza el Excel antes de registrar. Los duplicados exactos se consideran una sola vez "
                "y las filas observadas no se importan."
            ),
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

    def _crear_panel_archivo(self):
        panel = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=10,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)

        self.txt_archivo = ctk.CTkEntry(
            panel,
            placeholder_text="Seleccione la plantilla de experiencias completada...",
            state="disabled",
        )
        self.txt_archivo.grid(row=0, column=0, sticky="ew", padx=(16, 8), pady=(14, 8))

        self.btn_seleccionar = ctk.CTkButton(
            panel,
            text="Seleccionar Excel",
            width=140,
            command=self.seleccionar_archivo,
        )
        self.btn_seleccionar.grid(row=0, column=1, padx=6, pady=(14, 8))

        self.btn_plantilla = ctk.CTkButton(
            panel,
            text="Guardar plantilla",
            width=135,
            fg_color=AZUL_SECUNDARIO,
            command=self.guardar_plantilla,
        )
        self.btn_plantilla.grid(row=0, column=2, padx=6, pady=(14, 8))

        self.btn_analizar = ctk.CTkButton(
            panel,
            text="Analizar archivo",
            width=130,
            fg_color=AZUL_PRINCIPAL,
            command=self.analizar_archivo,
        )
        self.btn_analizar.grid(row=0, column=3, padx=(6, 16), pady=(14, 8))

        self.chk_superposicion = ctk.CTkCheckBox(
            panel,
            text=(
                "Autorizar superposiciones revisadas. No permite duplicados exactos; "
                "solo habilita experiencias diferentes que coinciden en fechas."
            ),
            onvalue=True,
            offvalue=False,
        )
        self.chk_superposicion.grid(
            row=1,
            column=0,
            columnspan=4,
            sticky="w",
            padx=16,
            pady=(4, 14),
        )
        self.chk_superposicion.deselect()

    def _crear_kpis(self):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 10))
        for columna in range(5):
            frame.grid_columnconfigure(columna, weight=1)

        definiciones = (
            ("total", "Filas", AZUL_PRINCIPAL),
            ("validos", "Importables", VERDE_ESTADO),
            ("duplicados", "Duplicados", "#B7791F"),
            ("observados", "Observados", ROJO_ALERTA),
            ("advertencias", "Con advertencias", AZUL_SECUNDARIO),
        )
        self.kpis = {}
        for columna, (clave, titulo, color) in enumerate(definiciones):
            tarjeta = ctk.CTkFrame(
                frame,
                fg_color=FONDO_PANEL,
                corner_radius=10,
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
                font=("Arial", 24, "bold"),
                text_color=color,
            )
            etiqueta.pack(pady=(0, 9))
            self.kpis[clave] = etiqueta

    def _crear_tabla(self):
        contenedor = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=10,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        contenedor.grid(row=3, column=0, sticky="nsew", padx=20, pady=(0, 10))
        contenedor.grid_columnconfigure(0, weight=1)
        contenedor.grid_rowconfigure(0, weight=1)

        columnas = (
            "fila", "dni", "colaborador", "proyecto", "cargo",
            "actividad", "accion", "resultado", "observacion",
        )
        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            style="ExpImport.Treeview",
        )
        titulos = {
            "fila": "Fila",
            "dni": "DNI",
            "colaborador": "Colaborador",
            "proyecto": "Proyecto",
            "cargo": "Cargo",
            "actividad": "Actividad",
            "accion": "Acción",
            "resultado": "Resultado",
            "observacion": "Observación",
        }
        anchos = {
            "fila": 55,
            "dni": 90,
            "colaborador": 220,
            "proyecto": 115,
            "cargo": 105,
            "actividad": 250,
            "accion": 175,
            "resultado": 105,
            "observacion": 430,
        }
        for columna in columnas:
            self.tabla.heading(columna, text=titulos[columna])
            self.tabla.column(
                columna,
                width=anchos[columna],
                minwidth=50,
                anchor="w" if columna in {"colaborador", "actividad", "observacion"} else "center",
            )

        scroll_y = ttk.Scrollbar(contenedor, orient="vertical", command=self.tabla.yview)
        scroll_x = ttk.Scrollbar(contenedor, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tabla.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

        self.tabla.tag_configure("valido", background="#E8F5E9")
        self.tabla.tag_configure("duplicado", background="#FFF8E1")
        self.tabla.tag_configure("observado", background="#FDECEC")
        self.tabla.tag_configure("autorizada", background="#EAF2F8")

    def _crear_pie(self):
        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.grid(row=4, column=0, sticky="ew", padx=20, pady=(0, 18))
        pie.grid_columnconfigure(0, weight=1)

        self.lbl_estado = ctk.CTkLabel(
            pie,
            text="Seleccione un archivo Excel para iniciar.",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.lbl_estado.grid(row=0, column=0, sticky="ew")

        self.btn_exportar = ctk.CTkButton(
            pie,
            text="Exportar análisis",
            width=135,
            fg_color=AZUL_SECUNDARIO,
            command=self.exportar_resultado,
        )
        self.btn_exportar.grid(row=0, column=1, padx=6)

        self.btn_importar = ctk.CTkButton(
            pie,
            text="Importar válidos",
            width=135,
            fg_color=VERDE_ESTADO,
            command=self.importar_validos,
        )
        self.btn_importar.grid(row=0, column=2, padx=6)

        ctk.CTkButton(
            pie,
            text="Cerrar",
            width=100,
            fg_color="#657786",
            command=self.destroy,
        ).grid(row=0, column=3, padx=(6, 0))

    # =====================================================
    # ACCIONES
    # =====================================================

    def seleccionar_archivo(self):
        ruta = filedialog.askopenfilename(
            parent=self,
            title="Seleccionar experiencias en Excel",
            filetypes=[("Archivos Excel", "*.xlsx *.xlsm"), ("Todos", "*.*")],
        )
        if not ruta:
            return
        self.archivo = Path(ruta)
        self.analisis = None
        self._mostrar_ruta(str(self.archivo))
        self._limpiar_tabla()
        self._actualizar_kpis()
        self._actualizar_controles()
        self.lbl_estado.configure(text="Archivo seleccionado. Presione Analizar archivo.")

    def guardar_plantilla(self):
        try:
            origen = Path(self.controlador.obtener_plantilla())
            ruta = filedialog.asksaveasfilename(
                parent=self,
                title="Guardar plantilla de experiencias",
                initialfile="Plantilla_Importacion_Masiva_Experiencias_MAININ.xlsx",
                defaultextension=".xlsx",
                filetypes=[("Archivo Excel", "*.xlsx")],
            )
            if not ruta:
                return
            shutil.copy2(origen, ruta)
            messagebox.showinfo(
                "Plantilla",
                f"Plantilla guardada correctamente:\n{ruta}",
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
            self.configure(cursor="watch")
            self.update_idletasks()
            self.analisis = self.controlador.analizar(
                self.archivo,
                permitir_superposiciones=self.chk_superposicion.get(),
            )
            self._mostrar_analisis()
            self.lbl_estado.configure(
                text=(
                    f"Análisis terminado: {self.analisis['validos']} fila(s) importable(s), "
                    f"{self.analisis['observados']} observada(s)."
                )
            )
        except Exception as error:
            self.analisis = None
            self._limpiar_tabla()
            self._actualizar_kpis()
            messagebox.showerror("Análisis de experiencias", str(error), parent=self)
        finally:
            self.configure(cursor="")
            self._actualizar_controles()

    def exportar_resultado(self):
        if not self.analisis:
            messagebox.showwarning(
                "Importación",
                "Primero analice un archivo Excel.",
                parent=self,
            )
            return
        ruta = filedialog.asksaveasfilename(
            parent=self,
            title="Exportar análisis",
            initialfile="Resultado_Importacion_Experiencias.xlsx",
            defaultextension=".xlsx",
            filetypes=[("Archivo Excel", "*.xlsx")],
        )
        if not ruta:
            return
        try:
            salida = self.controlador.exportar_resultado(self.analisis, ruta)
            messagebox.showinfo(
                "Exportación",
                f"Resultado exportado correctamente:\n{salida}",
                parent=self,
            )
        except Exception as error:
            messagebox.showerror("Exportación", str(error), parent=self)

    def importar_validos(self):
        if not self.analisis or self.analisis.get("validos", 0) == 0:
            messagebox.showwarning(
                "Importación",
                "No existen filas válidas para importar.",
                parent=self,
            )
            return
        confirmar = messagebox.askyesno(
            "Confirmar importación",
            (
                f"Se registrarán {self.analisis['validos']} experiencia(s).\n\n"
                "Los duplicados y observados serán omitidos. "
                "Antes de importar se creará una copia de seguridad.\n\n"
                "¿Desea continuar?"
            ),
            parent=self,
        )
        if not confirmar:
            return
        try:
            resultado = self.controlador.importar(self.analisis)
            messagebox.showinfo(
                "Importación completada",
                (
                    f"Experiencias registradas: {resultado['insertados']}\n"
                    f"Filas omitidas: {resultado['omitidos']}\n\n"
                    f"Respaldo: {resultado['respaldo']}"
                ),
                parent=self,
            )
            if callable(self.al_importar):
                self.al_importar()
            self.destroy()
        except Exception as error:
            messagebox.showerror("Importación", str(error), parent=self)

    # =====================================================
    # APOYO VISUAL
    # =====================================================

    def _mostrar_analisis(self):
        self._limpiar_tabla()
        for fila in self.analisis.get("filas", []):
            d = fila["datos"]
            accion = fila["accion"]
            if accion in {"DUPLICADO_EXCEL", "DUPLICADO_BASE"}:
                tag = "duplicado"
            elif accion == "OBSERVADO":
                tag = "observado"
            elif accion == "SUPERPOSICION_AUTORIZADA":
                tag = "autorizada"
            else:
                tag = "valido"
            observacion = fila["observacion"]
            if fila.get("advertencias"):
                observacion += " | ADVERTENCIA: " + " | ".join(fila["advertencias"])
            self.tabla.insert(
                "",
                "end",
                values=(
                    fila["numero_fila"],
                    d.get("dni", ""),
                    d.get("nombre_oficial", d.get("nombre_excel", "")),
                    d.get("codigo_proyecto", ""),
                    d.get("codigo_cargo", ""),
                    d.get("actividad", ""),
                    accion,
                    "VÁLIDO" if fila["valido"] else "NO IMPORTAR",
                    observacion,
                ),
                tags=(tag,),
            )
        self._actualizar_kpis()

    def _actualizar_kpis(self):
        a = self.analisis or {}
        self.kpis["total"].configure(text=str(a.get("total", 0)))
        self.kpis["validos"].configure(text=str(a.get("validos", 0)))
        duplicados = a.get("duplicados_excel", 0) + a.get("duplicados_base", 0)
        self.kpis["duplicados"].configure(text=str(duplicados))
        self.kpis["observados"].configure(text=str(a.get("observados", 0)))
        self.kpis["advertencias"].configure(text=str(a.get("con_advertencias", 0)))

    def _actualizar_controles(self):
        tiene_analisis = bool(self.analisis)
        tiene_validos = tiene_analisis and self.analisis.get("validos", 0) > 0
        self.btn_exportar.configure(state="normal" if tiene_analisis else "disabled")
        self.btn_importar.configure(state="normal" if tiene_validos else "disabled")

    def _mostrar_ruta(self, texto):
        self.txt_archivo.configure(state="normal")
        self.txt_archivo.delete(0, "end")
        self.txt_archivo.insert(0, texto)
        self.txt_archivo.configure(state="disabled")

    def _limpiar_tabla(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

    @staticmethod
    def _configurar_estilo_tabla():
        estilo = ttk.Style()
        try:
            estilo.theme_use("clam")
        except Exception:
            pass
        estilo.configure(
            "ExpImport.Treeview",
            background=BLANCO,
            foreground=GRIS_OSCURO,
            fieldbackground=BLANCO,
            rowheight=30,
            borderwidth=0,
        )
        estilo.configure(
            "ExpImport.Treeview.Heading",
            background=AZUL_PRINCIPAL,
            foreground=BLANCO,
            font=("Arial", 10, "bold"),
            relief="flat",
        )
