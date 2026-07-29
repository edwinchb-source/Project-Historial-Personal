from __future__ import annotations

import os
import subprocess
import sys

import customtkinter as ctk
from tkinter import messagebox, ttk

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
    FUENTE_TEXTO,
    FUENTE_TITULO_VISTA,
    PADDING_GENERAL,
    RADIO_PANEL,
)
from controllers.ranking import ControllerRanking
from views.consultas import EvidenciaConsultaDialog
from views.ficha_colaborador import FichaColaboradorView


class RankingView(ctk.CTkFrame):
    """Ranking general y contextual del personal técnico."""

    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL)
        self.controlador = ControllerRanking()
        self.catalogos = {}
        self.resultados = []
        self.resultados_por_iid = {}
        self._configurar_tabla()
        self._crear_interfaz()
        self._cargar_catalogos()
        self.generar_ranking()

    # =====================================================
    # INTERFAZ
    # =====================================================

    def _configurar_tabla(self):
        estilo = ttk.Style()
        try:
            estilo.theme_use("clam")
        except Exception:
            pass
        estilo.configure(
            "Ranking2.Treeview",
            background=BLANCO,
            foreground=GRIS_OSCURO,
            fieldbackground=BLANCO,
            rowheight=29,
            borderwidth=0,
            font=("Arial", 10),
        )
        estilo.configure(
            "Ranking2.Treeview.Heading",
            background=AZUL_PRINCIPAL,
            foreground=BLANCO,
            relief="flat",
            font=("Arial", 10, "bold"),
        )
        estilo.map(
            "Ranking2.Treeview",
            background=[("selected", AZUL_SECUNDARIO)],
            foreground=[("selected", BLANCO)],
        )

    def _crear_interfaz(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        encabezado = ctk.CTkFrame(self, fg_color="transparent")
        encabezado.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 8),
        )
        encabezado.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            encabezado,
            text="Ranking Técnico Operativo 2.0",
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            encabezado,
            text=(
                "Clasifica al personal por evidencia histórica, desempeño, score operativo "
                "y compatibilidad con un contexto de trabajo."
            ),
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(3, 0))

        self._crear_filtros()
        self._crear_kpis()
        self._crear_resultados()
        self._crear_acciones()

    def _crear_filtros(self):
        panel = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(row=1, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10))
        for columna in range(8):
            panel.grid_columnconfigure(columna, weight=1)

        self.txt_texto = self._campo(
            panel,
            "Contexto / palabra clave",
            0,
            0,
            placeholder="Molino SAG, Larox, bomba, alineamiento...",
        )
        self.cbo_cliente = self._combo(panel, "Cliente", 0, 2)
        self.cbo_unidad = self._combo(panel, "Unidad minera", 0, 4)
        self.cbo_proyecto = self._combo(panel, "Proyecto", 0, 6)

        self.cbo_cargo = self._combo(panel, "Cargo requerido", 2, 0)
        self.cbo_especialidad = self._combo(panel, "Especialidad", 2, 2)
        self.cbo_supervisor = self._combo(panel, "Supervisor", 2, 4)
        self.cbo_nivel = self._combo(
            panel,
            "Nivel mínimo",
            2,
            6,
            values=["SIN MÍNIMO", "LÍDER", "T1", "T2", "T3", "T4"],
        )

        self.txt_min_participaciones = self._campo(panel, "Participaciones mín.", 4, 0, placeholder="0")
        self.txt_min_dias = self._campo(panel, "Días mínimos", 4, 2, placeholder="0")
        self.txt_min_desempeno = self._campo(panel, "Desempeño mínimo", 4, 4, placeholder="0 a 20")
        self.txt_limite = self._campo(panel, "Cantidad a mostrar", 4, 6, placeholder="50")
        self.txt_limite.insert(0, "50")

        self.txt_fecha_inicio = self._campo(panel, "Disponibilidad desde", 6, 0, placeholder="DD-MM-AAAA")
        self.txt_fecha_fin = self._campo(panel, "Disponibilidad hasta", 6, 2, placeholder="DD-MM-AAAA")
        self.cbo_turno = self._combo(panel, "Turno", 6, 4, values=["AMBOS", "DÍA", "NOCHE"])
        self.cbo_orden = self._combo(
            panel,
            "Ordenar por",
            6,
            6,
            values=[
                "ÍNDICE",
                "COMPATIBILIDAD",
                "SCORE",
                "PARTICIPACIONES",
                "DÍAS",
                "DESEMPEÑO",
                "CONFIANZA",
            ],
        )

        acciones = ctk.CTkFrame(panel, fg_color="transparent")
        acciones.grid(row=8, column=0, columnspan=8, sticky="ew", padx=14, pady=(8, 14))
        self.var_solo_disponibles = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            acciones,
            text="Solo disponibles en el periodo",
            variable=self.var_solo_disponibles,
            font=FUENTE_TEXTO,
        ).pack(side="left", padx=(0, 18))

        ctk.CTkButton(
            acciones,
            text="Generar ranking",
            width=140,
            fg_color=AZUL_PRINCIPAL,
            command=self.generar_ranking,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            acciones,
            text="Limpiar",
            width=95,
            fg_color=GRIS_TEXTO,
            command=self.limpiar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            acciones,
            text="Top desempeño",
            width=125,
            fg_color=AZUL_SECUNDARIO,
            command=self.top_desempeno,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            acciones,
            text="Top experiencia",
            width=125,
            fg_color=AZUL_SECUNDARIO,
            command=self.top_experiencia,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            acciones,
            text="Ranking general",
            width=125,
            fg_color=AZUL_SECUNDARIO,
            command=self.ranking_general,
        ).pack(side="right", padx=(8, 0))

        self.txt_texto.bind("<Return>", lambda evento: self.generar_ranking())

    def _campo(self, master, titulo, fila, columna, placeholder=""):
        ctk.CTkLabel(
            master,
            text=titulo,
            font=("Arial", 10, "bold"),
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=fila, column=columna, columnspan=2, sticky="ew", padx=14, pady=(10, 2))
        entrada = ctk.CTkEntry(master, placeholder_text=placeholder)
        entrada.grid(row=fila + 1, column=columna, columnspan=2, sticky="ew", padx=14, pady=(0, 3))
        return entrada

    def _combo(self, master, titulo, fila, columna, values=None):
        ctk.CTkLabel(
            master,
            text=titulo,
            font=("Arial", 10, "bold"),
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=fila, column=columna, columnspan=2, sticky="ew", padx=14, pady=(10, 2))
        valores = values or ["TODOS"]
        combo = ctk.CTkComboBox(master, values=valores, state="readonly")
        combo.grid(row=fila + 1, column=columna, columnspan=2, sticky="ew", padx=14, pady=(0, 3))
        combo.set(valores[0])
        return combo

    def _crear_kpis(self):
        panel = ctk.CTkFrame(self, fg_color="transparent")
        panel.grid(row=2, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10))
        titulos = (
            "Evaluados",
            "Líder / T1",
            "Score promedio",
            "Compatibilidad",
            "Riesgo bajo",
            "Disponibles",
        )
        self.kpis = {}
        for columna, titulo in enumerate(titulos):
            panel.grid_columnconfigure(columna, weight=1, uniform="ranking_kpi")
            tarjeta = ctk.CTkFrame(
                panel,
                fg_color=FONDO_PANEL,
                corner_radius=9,
                border_width=1,
                border_color=GRIS_BORDE,
            )
            tarjeta.grid(
                row=0,
                column=columna,
                sticky="nsew",
                padx=(0 if columna == 0 else 4, 0 if columna == len(titulos) - 1 else 4),
            )
            ctk.CTkLabel(
                tarjeta,
                text=titulo,
                font=("Arial", 10, "bold"),
                text_color=GRIS_TEXTO,
            ).pack(pady=(8, 1))
            valor = ctk.CTkLabel(
                tarjeta,
                text="0",
                font=("Arial", 20, "bold"),
                text_color=AZUL_PRINCIPAL,
            )
            valor.pack(pady=(0, 8))
            self.kpis[titulo] = valor

    def _crear_resultados(self):
        panel = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(row=3, column=0, sticky="nsew", padx=PADDING_GENERAL, pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        self.lbl_resultado = ctk.CTkLabel(
            panel,
            text="Generando ranking general...",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.lbl_resultado.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 6))

        marco = ctk.CTkFrame(panel, fg_color=BLANCO)
        marco.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(0, weight=1)

        columnas = (
            "posicion",
            "dni",
            "colaborador",
            "categoria",
            "cargo",
            "especialidad",
            "participaciones",
            "dias",
            "desempeno",
            "score",
            "compatibilidad",
            "confianza",
            "indice",
            "disponibilidad",
            "riesgo",
        )
        self.tabla = ttk.Treeview(
            marco,
            columns=columnas,
            show="headings",
            selectmode="extended",
            style="Ranking2.Treeview",
        )
        encabezados = {
            "posicion": "#",
            "dni": "DNI",
            "colaborador": "Apellidos y nombres",
            "categoria": "Nivel",
            "cargo": "Cargo principal",
            "especialidad": "Especialidad",
            "participaciones": "Part.",
            "dias": "Días",
            "desempeno": "Desemp.",
            "score": "Score",
            "compatibilidad": "Compat.",
            "confianza": "Confianza",
            "indice": "Índice",
            "disponibilidad": "Disponibilidad",
            "riesgo": "Riesgo",
        }
        anchos = {
            "posicion": 42,
            "dni": 85,
            "colaborador": 215,
            "categoria": 65,
            "cargo": 150,
            "especialidad": 135,
            "participaciones": 58,
            "dias": 58,
            "desempeno": 65,
            "score": 62,
            "compatibilidad": 68,
            "confianza": 72,
            "indice": 62,
            "disponibilidad": 105,
            "riesgo": 65,
        }
        for columna in columnas:
            self.tabla.heading(columna, text=encabezados[columna])
            ancla = "w" if columna in {"colaborador", "cargo", "especialidad"} else "center"
            self.tabla.column(columna, width=anchos[columna], minwidth=45, anchor=ancla)

        scroll_y = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview)
        scroll_x = ttk.Scrollbar(marco, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tabla.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        self.tabla.tag_configure("BAJO", background="#EAF6EA")
        self.tabla.tag_configure("MEDIO", background="#FFF7DD")
        self.tabla.tag_configure("ALTO", background="#FDECEC")
        self.tabla.bind("<Double-1>", lambda evento: self.ver_evidencia())

    def _crear_acciones(self):
        panel = ctk.CTkFrame(self, fg_color="transparent")
        panel.grid(row=4, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, PADDING_GENERAL))
        self.lbl_seleccion = ctk.CTkLabel(
            panel,
            text="Doble clic para revisar la evidencia de un colaborador.",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
        )
        self.lbl_seleccion.pack(side="left")
        ctk.CTkButton(
            panel,
            text="Ver ficha técnica",
            width=130,
            fg_color=AZUL_SECUNDARIO,
            command=self.ver_ficha,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            panel,
            text="Ver evidencia",
            width=120,
            fg_color=AZUL_PRINCIPAL,
            command=self.ver_evidencia,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            panel,
            text="Exportar ranking",
            width=135,
            fg_color=VERDE_ESTADO,
            command=self.exportar_ranking,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            panel,
            text="Exportar bolsa para Planificador",
            width=205,
            fg_color=VERDE_ESTADO,
            command=self.exportar_bolsa,
        ).pack(side="right", padx=(8, 0))

    # =====================================================
    # CATÁLOGOS Y FILTROS
    # =====================================================

    def _cargar_catalogos(self):
        try:
            self.catalogos = self.controlador.cargar_catalogos()
        except Exception as error:
            self.catalogos = {}
            messagebox.showwarning(
                "Ranking",
                f"No fue posible cargar todos los catálogos.\n\n{error}",
                parent=self,
            )
        self._asignar_combo(self.cbo_cliente, self.catalogos.get("clientes", []))
        self._asignar_combo(self.cbo_unidad, self.catalogos.get("unidades", []))
        self._asignar_combo(self.cbo_proyecto, self.catalogos.get("proyectos", []))
        self._asignar_combo(self.cbo_cargo, self.catalogos.get("cargos", []))
        self._asignar_combo(self.cbo_especialidad, self.catalogos.get("especialidades", []))
        self._asignar_combo(self.cbo_supervisor, self.catalogos.get("supervisores", []))

    @staticmethod
    def _asignar_combo(combo, valores):
        opciones = ["TODOS"] + list(valores)
        combo.configure(values=opciones)
        combo.set("TODOS")

    def _obtener_filtros(self):
        return {
            "texto": self.txt_texto.get().strip(),
            "cliente": self.cbo_cliente.get(),
            "unidad": self.cbo_unidad.get(),
            "proyecto": self.cbo_proyecto.get(),
            "cargo": self.cbo_cargo.get(),
            "especialidad": self.cbo_especialidad.get(),
            "supervisor": self.cbo_supervisor.get(),
            "nivel_minimo": self.cbo_nivel.get(),
            "min_participaciones": self.txt_min_participaciones.get().strip(),
            "min_dias": self.txt_min_dias.get().strip(),
            "min_desempeno": self.txt_min_desempeno.get().strip(),
            "limite": self.txt_limite.get().strip() or "50",
            "estado": "ACTIVO",
            "fecha_inicio": self.txt_fecha_inicio.get().strip(),
            "fecha_fin": self.txt_fecha_fin.get().strip(),
            "turno": self.cbo_turno.get(),
            "solo_disponibles": self.var_solo_disponibles.get(),
            "orden": self.cbo_orden.get(),
        }

    # =====================================================
    # OPERACIONES
    # =====================================================

    def generar_ranking(self):
        try:
            resultados = self.controlador.generar(self._obtener_filtros())
        except Exception as error:
            messagebox.showerror("Ranking", str(error), parent=self)
            return
        self.resultados = resultados
        self._mostrar_resultados()

    def _mostrar_resultados(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)
        self.resultados_por_iid = {}

        for resultado in self.resultados:
            categoria = "LÍDER" if resultado["categoria"] == "LIDER" else resultado["categoria"]
            iid = self.tabla.insert(
                "",
                "end",
                values=(
                    resultado["posicion"],
                    resultado["dni"],
                    resultado["colaborador"],
                    categoria,
                    resultado["cargo_principal"],
                    resultado["especialidad_principal"],
                    resultado["participaciones"],
                    resultado["dias"],
                    resultado["desempeno"],
                    resultado["score_operativo"],
                    resultado["compatibilidad"],
                    resultado["confianza"],
                    resultado["indice_ranking"],
                    resultado["disponibilidad"],
                    resultado["riesgo"],
                ),
                tags=(resultado["riesgo"],),
            )
            self.resultados_por_iid[iid] = resultado

        resumen = self.controlador.resumen(self.resultados)
        self.kpis["Evaluados"].configure(text=str(resumen["evaluados"]))
        self.kpis["Líder / T1"].configure(text=str(resumen["lider_t1"]))
        self.kpis["Score promedio"].configure(text=f"{resumen['score_promedio']:.1f}")
        self.kpis["Compatibilidad"].configure(text=f"{resumen['compatibilidad_promedio']:.1f}")
        self.kpis["Riesgo bajo"].configure(text=str(resumen["riesgo_bajo"]))
        self.kpis["Disponibles"].configure(text=str(resumen["disponibles"]))
        self.lbl_resultado.configure(
            text=(
                f"{len(self.resultados)} colaborador(es) clasificado(s). "
                "El índice combina score, compatibilidad, desempeño y confianza."
            )
        )

    def limpiar(self):
        self.txt_texto.delete(0, "end")
        for combo in (
            self.cbo_cliente,
            self.cbo_unidad,
            self.cbo_proyecto,
            self.cbo_cargo,
            self.cbo_especialidad,
            self.cbo_supervisor,
        ):
            combo.set("TODOS")
        self.cbo_nivel.set("SIN MÍNIMO")
        for entrada in (
            self.txt_min_participaciones,
            self.txt_min_dias,
            self.txt_min_desempeno,
            self.txt_fecha_inicio,
            self.txt_fecha_fin,
        ):
            entrada.delete(0, "end")
        self.txt_limite.delete(0, "end")
        self.txt_limite.insert(0, "50")
        self.cbo_turno.set("AMBOS")
        self.cbo_orden.set("ÍNDICE")
        self.var_solo_disponibles.set(False)

    def ranking_general(self):
        self.limpiar()
        self.generar_ranking()

    def top_experiencia(self):
        self.limpiar()
        self.txt_min_participaciones.insert(0, "1")
        self.cbo_orden.set("PARTICIPACIONES")
        self.generar_ranking()

    def top_desempeno(self):
        self.limpiar()
        self.txt_min_desempeno.insert(0, "16")
        self.cbo_orden.set("DESEMPEÑO")
        self.generar_ranking()

    # =====================================================
    # SELECCIÓN, DETALLE Y EXPORTACIÓN
    # =====================================================

    def _seleccionados(self):
        seleccion = [
            self.resultados_por_iid[iid]
            for iid in self.tabla.selection()
            if iid in self.resultados_por_iid
        ]
        return seleccion or list(self.resultados)

    def _seleccion_unica(self):
        ids = self.tabla.selection()
        if len(ids) != 1:
            messagebox.showwarning(
                "Ranking",
                "Seleccione exactamente un colaborador.",
                parent=self,
            )
            return None
        return self.resultados_por_iid.get(ids[0])

    def ver_ficha(self):
        item = self._seleccion_unica()
        if not item:
            return
        FichaColaboradorView(self, item["id_colaborador"])

    def ver_evidencia(self):
        item = self._seleccion_unica()
        if not item:
            return
        try:
            evidencias = self.controlador.obtener_evidencias(item["id_colaborador"])
        except Exception as error:
            messagebox.showerror("Ranking", str(error), parent=self)
            return
        EvidenciaConsultaDialog(self, item, evidencias)

    def exportar_ranking(self):
        datos = self._seleccionados()
        if not datos:
            messagebox.showwarning("Ranking", "No existen resultados para exportar.", parent=self)
            return
        try:
            ruta = self.controlador.exportar_excel(datos)
        except Exception as error:
            messagebox.showerror("Ranking", f"No fue posible exportar.\n\n{error}", parent=self)
            return
        self._exportacion_correcta(ruta, "Ranking exportado correctamente.")

    def exportar_bolsa(self):
        datos = self._seleccionados()
        if not datos:
            messagebox.showwarning("Ranking", "No existen candidatos para exportar.", parent=self)
            return
        try:
            ruta = self.controlador.exportar_bolsa_planificador(datos)
        except Exception as error:
            messagebox.showerror("Ranking", f"No fue posible generar la bolsa.\n\n{error}", parent=self)
            return
        self._exportacion_correcta(ruta, "Bolsa para el Planificador generada correctamente.")

    def _exportacion_correcta(self, ruta, mensaje):
        abrir = messagebox.askyesno(
            "Ranking",
            f"{mensaje}\n\n{ruta}\n\n¿Desea abrir el archivo?",
            parent=self,
        )
        if abrir:
            self._abrir_archivo(ruta)

    @staticmethod
    def _abrir_archivo(ruta):
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", str(ruta)])
            elif os.name == "nt":
                os.startfile(str(ruta))
            else:
                subprocess.Popen(["xdg-open", str(ruta)])
        except Exception:
            pass
