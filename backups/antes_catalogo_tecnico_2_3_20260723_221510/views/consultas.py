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
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    FUENTE_TITULO_VISTA,
    PADDING_GENERAL,
    RADIO_PANEL,
)
from controllers.consultas import ControllerConsultas
from views.ficha_colaborador import FichaColaboradorView


class ConsultasView(ctk.CTkFrame):
    """Consulta combinada de experiencia, desempeño y disponibilidad."""

    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL)
        self.controlador = ControllerConsultas()
        self.resultados = []
        self.resultados_por_iid = {}
        self.catalogos = {}
        self._configurar_tabla()
        self._crear_interfaz()
        self._cargar_catalogos()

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
            "Consultas.Treeview",
            background=BLANCO,
            foreground=GRIS_OSCURO,
            fieldbackground=BLANCO,
            rowheight=29,
            borderwidth=0,
            font=("Arial", 10),
        )
        estilo.configure(
            "Consultas.Treeview.Heading",
            background=AZUL_PRINCIPAL,
            foreground=BLANCO,
            relief="flat",
            font=("Arial", 10, "bold"),
        )
        estilo.map(
            "Consultas.Treeview",
            background=[("selected", AZUL_SECUNDARIO)],
            foreground=[("selected", BLANCO)],
        )

    def _crear_interfaz(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        encabezado = ctk.CTkFrame(self, fg_color="transparent")
        encabezado.grid(row=0, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(PADDING_GENERAL, 8))
        encabezado.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            encabezado,
            text="Consultas Operativas Avanzadas 2.0",
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            encabezado,
            text="Filtra el historial, compara evidencia técnica y genera una bolsa compatible con el Planificador.",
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

        self.txt_texto = self._campo(panel, "Texto libre", 0, 0, placeholder="DNI, persona, proyecto, equipo u observación...")
        self.cbo_cliente = self._combo(panel, "Cliente", 0, 2)
        self.cbo_unidad = self._combo(panel, "Unidad minera", 0, 4)
        self.cbo_proyecto = self._combo(panel, "Proyecto", 0, 6)

        self.cbo_cargo = self._combo(panel, "Cargo", 2, 0)
        self.cbo_especialidad = self._combo(panel, "Especialidad", 2, 2)
        self.cbo_supervisor = self._combo(panel, "Supervisor", 2, 4)
        self.cbo_categoria = self._combo(panel, "Categoría", 2, 6, values=["TODAS", "LÍDER", "T1", "T2", "T3", "T4"])

        self.txt_min_participaciones = self._campo(panel, "Participaciones mín.", 4, 0, placeholder="0")
        self.txt_min_dias = self._campo(panel, "Días mínimos", 4, 2, placeholder="0")
        self.txt_min_desempeno = self._campo(panel, "Desempeño mínimo", 4, 4, placeholder="0 a 20")
        self.cbo_estado = self._combo(panel, "Estado", 4, 6, values=["ACTIVO", "TODOS", "INACTIVO"])

        self.txt_fecha_inicio = self._campo(panel, "Disponibilidad desde", 6, 0, placeholder="DD-MM-AAAA")
        self.txt_fecha_fin = self._campo(panel, "Disponibilidad hasta", 6, 2, placeholder="DD-MM-AAAA")
        self.cbo_turno = self._combo(panel, "Turno", 6, 4, values=["AMBOS", "DÍA", "NOCHE"])
        self.cbo_orden = self._combo(
            panel,
            "Ordenar por",
            6,
            6,
            values=["SCORE", "PARTICIPACIONES", "DÍAS", "DESEMPEÑO", "NOMBRE"],
        )

        opciones = ctk.CTkFrame(panel, fg_color="transparent")
        opciones.grid(row=8, column=0, columnspan=8, sticky="ew", padx=14, pady=(8, 14))
        self.var_solo_disponibles = ctk.BooleanVar(value=False)
        self.var_solo_sin_historial = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            opciones,
            text="Solo disponibles en el periodo",
            variable=self.var_solo_disponibles,
            font=FUENTE_TEXTO,
        ).pack(side="left", padx=(0, 18))
        ctk.CTkCheckBox(
            opciones,
            text="Solo personal sin historial",
            variable=self.var_solo_sin_historial,
            font=FUENTE_TEXTO,
        ).pack(side="left", padx=(0, 18))

        ctk.CTkButton(
            opciones,
            text="Buscar",
            width=120,
            fg_color=AZUL_PRINCIPAL,
            command=self.buscar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            opciones,
            text="Limpiar",
            width=110,
            fg_color=GRIS_TEXTO,
            command=self.limpiar,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            opciones,
            text="Mayor experiencia",
            width=145,
            fg_color=AZUL_SECUNDARIO,
            command=self.consulta_mayor_experiencia,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            opciones,
            text="Desempeño alto",
            width=135,
            fg_color=AZUL_SECUNDARIO,
            command=self.consulta_desempeno_alto,
        ).pack(side="right", padx=(8, 0))

        self.txt_texto.bind("<Return>", lambda evento: self.buscar())

    def _campo(self, master, titulo, fila, columna, placeholder=""):
        ctk.CTkLabel(master, text=titulo, font=("Arial", 10, "bold"), text_color=GRIS_TEXTO, anchor="w").grid(
            row=fila, column=columna, columnspan=2, sticky="ew", padx=14, pady=(10, 2)
        )
        entrada = ctk.CTkEntry(master, placeholder_text=placeholder)
        entrada.grid(row=fila + 1, column=columna, columnspan=2, sticky="ew", padx=14, pady=(0, 3))
        return entrada

    def _combo(self, master, titulo, fila, columna, values=None):
        ctk.CTkLabel(master, text=titulo, font=("Arial", 10, "bold"), text_color=GRIS_TEXTO, anchor="w").grid(
            row=fila, column=columna, columnspan=2, sticky="ew", padx=14, pady=(10, 2)
        )
        combo = ctk.CTkComboBox(master, values=values or ["TODOS"], state="readonly")
        combo.grid(row=fila + 1, column=columna, columnspan=2, sticky="ew", padx=14, pady=(0, 3))
        combo.set((values or ["TODOS"])[0])
        return combo

    def _crear_kpis(self):
        panel = ctk.CTkFrame(self, fg_color="transparent")
        panel.grid(row=2, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10))
        for columna in range(5):
            panel.grid_columnconfigure(columna, weight=1, uniform="kpi")
        titulos = ("Resultados", "Participaciones", "Días", "Score promedio", "Disponibles")
        self.kpis = {}
        for indice, titulo in enumerate(titulos):
            tarjeta = ctk.CTkFrame(panel, fg_color=FONDO_PANEL, corner_radius=9, border_width=1, border_color=GRIS_BORDE)
            tarjeta.grid(row=0, column=indice, sticky="nsew", padx=(0 if indice == 0 else 5, 0 if indice == 4 else 5))
            ctk.CTkLabel(tarjeta, text=titulo, font=("Arial", 10, "bold"), text_color=GRIS_TEXTO).pack(pady=(8, 1))
            valor = ctk.CTkLabel(tarjeta, text="0", font=("Arial", 20, "bold"), text_color=AZUL_PRINCIPAL)
            valor.pack(pady=(0, 8))
            self.kpis[titulo] = valor

    def _crear_resultados(self):
        panel = ctk.CTkFrame(self, fg_color=FONDO_PANEL, corner_radius=RADIO_PANEL, border_width=1, border_color=GRIS_BORDE)
        panel.grid(row=3, column=0, sticky="nsew", padx=PADDING_GENERAL, pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        self.lbl_resultado = ctk.CTkLabel(panel, text="Presione Buscar para analizar la base histórica.", font=FUENTE_TEXTO, text_color=GRIS_TEXTO, anchor="w")
        self.lbl_resultado.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 6))

        marco = ctk.CTkFrame(panel, fg_color=BLANCO)
        marco.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(0, weight=1)

        columnas = (
            "dni", "colaborador", "categoria", "cargo", "especialidad",
            "participaciones", "dias", "desempeno", "score", "confianza",
            "disponibilidad", "riesgo",
        )
        self.tabla = ttk.Treeview(
            marco,
            columns=columnas,
            show="headings",
            selectmode="extended",
            style="Consultas.Treeview",
        )
        encabezados = {
            "dni": "DNI", "colaborador": "Apellidos y nombres", "categoria": "Categoría",
            "cargo": "Cargo principal", "especialidad": "Especialidad principal",
            "participaciones": "Particip.", "dias": "Días", "desempeno": "Desemp.",
            "score": "Score", "confianza": "Confianza", "disponibilidad": "Disponibilidad",
            "riesgo": "Riesgo",
        }
        anchos = {
            "dni": 85, "colaborador": 210, "categoria": 75, "cargo": 155,
            "especialidad": 145, "participaciones": 70, "dias": 65,
            "desempeno": 70, "score": 65, "confianza": 75,
            "disponibilidad": 105, "riesgo": 70,
        }
        for columna in columnas:
            self.tabla.heading(columna, text=encabezados[columna])
            self.tabla.column(columna, width=anchos[columna], minwidth=55, anchor="center")
        self.tabla.column("colaborador", anchor="w")
        self.tabla.column("cargo", anchor="w")
        self.tabla.column("especialidad", anchor="w")

        vertical = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview)
        horizontal = ttk.Scrollbar(marco, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tabla.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        self.tabla.tag_configure("BAJO", background="#EAF6EA")
        self.tabla.tag_configure("MEDIO", background="#FFF8E1")
        self.tabla.tag_configure("ALTO", background="#FDECEC")
        self.tabla.bind("<Double-1>", lambda evento: self.ver_evidencia())

    def _crear_acciones(self):
        panel = ctk.CTkFrame(self, fg_color="transparent")
        panel.grid(row=4, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, PADDING_GENERAL))
        ctk.CTkButton(panel, text="Ver evidencia", width=125, fg_color=AZUL_PRINCIPAL, command=self.ver_evidencia).pack(side="left", padx=(0, 8))
        ctk.CTkButton(panel, text="Ver ficha técnica", width=135, fg_color=AZUL_SECUNDARIO, command=self.ver_ficha).pack(side="left", padx=(0, 8))
        ctk.CTkButton(panel, text="Exportar consulta", width=135, fg_color=VERDE_ESTADO, command=self.exportar_consulta).pack(side="right", padx=(8, 0))
        ctk.CTkButton(panel, text="Exportar bolsa para Planificador", width=210, fg_color=VERDE_ESTADO, command=self.exportar_bolsa).pack(side="right", padx=(8, 0))

    # =====================================================
    # DATOS Y BÚSQUEDA
    # =====================================================

    def _cargar_catalogos(self):
        try:
            self.catalogos = self.controlador.cargar_catalogos()
        except Exception as error:
            messagebox.showerror("Consultas", f"No fue posible cargar los catálogos.\n\n{error}", parent=self)
            return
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

    def _filtros(self):
        return {
            "texto": self.txt_texto.get().strip(),
            "cliente": self.cbo_cliente.get(),
            "unidad": self.cbo_unidad.get(),
            "proyecto": self.cbo_proyecto.get(),
            "cargo": self.cbo_cargo.get(),
            "especialidad": self.cbo_especialidad.get(),
            "supervisor": self.cbo_supervisor.get(),
            "categoria": self.cbo_categoria.get(),
            "min_participaciones": self.txt_min_participaciones.get().strip(),
            "min_dias": self.txt_min_dias.get().strip(),
            "min_desempeno": self.txt_min_desempeno.get().strip(),
            "estado": self.cbo_estado.get(),
            "fecha_inicio": self.txt_fecha_inicio.get().strip(),
            "fecha_fin": self.txt_fecha_fin.get().strip(),
            "turno": self.cbo_turno.get(),
            "orden": self.cbo_orden.get().replace("Í", "I"),
            "solo_disponibles": self.var_solo_disponibles.get(),
            "solo_sin_historial": self.var_solo_sin_historial.get(),
        }

    def buscar(self):
        try:
            self.resultados = self.controlador.buscar(self._filtros())
        except Exception as error:
            messagebox.showerror("Consultas", str(error), parent=self)
            return
        self._mostrar_resultados()

    def _mostrar_resultados(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)
        self.resultados_por_iid = {}
        for resultado in self.resultados:
            iid = str(resultado["id_colaborador"])
            self.resultados_por_iid[iid] = resultado
            self.tabla.insert(
                "",
                "end",
                iid=iid,
                values=(
                    resultado["dni"], resultado["colaborador"], resultado["categoria"],
                    resultado["cargo_principal"], resultado["especialidad_principal"],
                    resultado["participaciones"], resultado["dias"],
                    f"{resultado['desempeno']:.2f}", f"{resultado['score_operativo']:.1f}",
                    f"{resultado['confianza']:.1f}", resultado["disponibilidad"],
                    resultado["riesgo"],
                ),
                tags=(resultado["riesgo"],),
            )
        self.lbl_resultado.configure(text=f"{len(self.resultados)} colaborador(es) encontrado(s). Seleccione uno o varios para exportar.")
        total_participaciones = sum(item["participaciones"] for item in self.resultados)
        total_dias = sum(item["dias"] for item in self.resultados)
        score = sum(item["score_operativo"] for item in self.resultados) / len(self.resultados) if self.resultados else 0
        disponibles = sum(1 for item in self.resultados if item["disponibilidad"] == "DISPONIBLE")
        valores = {
            "Resultados": len(self.resultados),
            "Participaciones": total_participaciones,
            "Días": total_dias,
            "Score promedio": f"{score:.1f}",
            "Disponibles": disponibles,
        }
        for titulo, valor in valores.items():
            self.kpis[titulo].configure(text=str(valor))

    def limpiar(self):
        for entrada in (self.txt_texto, self.txt_min_participaciones, self.txt_min_dias, self.txt_min_desempeno, self.txt_fecha_inicio, self.txt_fecha_fin):
            entrada.delete(0, "end")
        for combo in (self.cbo_cliente, self.cbo_unidad, self.cbo_proyecto, self.cbo_cargo, self.cbo_especialidad, self.cbo_supervisor):
            combo.set("TODOS")
        self.cbo_categoria.set("TODAS")
        self.cbo_estado.set("ACTIVO")
        self.cbo_turno.set("AMBOS")
        self.cbo_orden.set("SCORE")
        self.var_solo_disponibles.set(False)
        self.var_solo_sin_historial.set(False)
        self.resultados = []
        self._mostrar_resultados()
        self.lbl_resultado.configure(text="Filtros limpiados. Presione Buscar para consultar la base.")

    def consulta_mayor_experiencia(self):
        self.limpiar()
        self.txt_min_participaciones.insert(0, "1")
        self.cbo_orden.set("PARTICIPACIONES")
        self.buscar()

    def consulta_desempeno_alto(self):
        self.limpiar()
        self.txt_min_desempeno.insert(0, "17")
        self.cbo_orden.set("DESEMPEÑO")
        self.buscar()

    # =====================================================
    # ACCIONES
    # =====================================================

    def _seleccion(self, permitir_todos=False):
        iids = self.tabla.selection()
        if iids:
            return [self.resultados_por_iid[iid] for iid in iids if iid in self.resultados_por_iid]
        if permitir_todos and self.resultados:
            return list(self.resultados)
        messagebox.showwarning("Consultas", "Seleccione al menos un colaborador.", parent=self)
        return []

    def ver_ficha(self):
        seleccion = self._seleccion()
        if not seleccion:
            return
        if len(seleccion) > 1:
            messagebox.showwarning("Consultas", "Seleccione solo un colaborador para abrir su ficha técnica.", parent=self)
            return
        FichaColaboradorView(self, seleccion[0]["id_colaborador"])

    def ver_evidencia(self):
        seleccion = self._seleccion()
        if not seleccion:
            return
        if len(seleccion) > 1:
            messagebox.showwarning("Consultas", "Seleccione solo un colaborador para revisar su evidencia.", parent=self)
            return
        try:
            evidencias = self.controlador.obtener_evidencias(seleccion[0]["id_colaborador"])
        except Exception as error:
            messagebox.showerror("Consultas", str(error), parent=self)
            return
        EvidenciaConsultaDialog(self, seleccion[0], evidencias)

    def exportar_consulta(self):
        seleccion = self._seleccion(permitir_todos=True)
        if not seleccion:
            return
        try:
            ruta = self.controlador.exportar_excel(seleccion)
            self._abrir_archivo(ruta)
            messagebox.showinfo("Consultas", f"Consulta exportada correctamente.\n\n{ruta}", parent=self)
        except Exception as error:
            messagebox.showerror("Consultas", f"No fue posible exportar.\n\n{error}", parent=self)

    def exportar_bolsa(self):
        seleccion = self._seleccion(permitir_todos=True)
        if not seleccion:
            return
        try:
            ruta = self.controlador.exportar_bolsa_planificador(seleccion)
            self._abrir_archivo(ruta)
            messagebox.showinfo(
                "Consultas",
                "Bolsa generada con formato compatible con el Planificador.\n\n"
                f"{ruta}",
                parent=self,
            )
        except Exception as error:
            messagebox.showerror("Consultas", f"No fue posible generar la bolsa.\n\n{error}", parent=self)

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


class EvidenciaConsultaDialog(ctk.CTkToplevel):
    def __init__(self, master, colaborador, evidencias):
        super().__init__(master)
        self.title("Evidencia histórica")
        self.geometry("1380x620")
        self.minsize(1000, 500)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self,
            text=f"{colaborador['colaborador']} · DNI {colaborador['dni']}",
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 10))

        marco = ctk.CTkFrame(self, fg_color=FONDO_PANEL, corner_radius=10, border_width=1, border_color=GRIS_BORDE)
        marco.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 10))
        marco.grid_columnconfigure(0, weight=1)
        marco.grid_rowconfigure(0, weight=1)

        columnas = ("cliente", "unidad", "proyecto", "cargo", "especialidad", "inicio", "fin", "dias", "supervisor", "desempeno")
        tabla = ttk.Treeview(marco, columns=columnas, show="headings", style="Consultas.Treeview")
        encabezados = {
            "cliente": "Cliente", "unidad": "Unidad", "proyecto": "Proyecto",
            "cargo": "Cargo", "especialidad": "Especialidad", "inicio": "Inicio",
            "fin": "Fin", "dias": "Días", "supervisor": "Supervisor",
            "desempeno": "Desempeño",
        }
        for columna in columnas:
            tabla.heading(columna, text=encabezados[columna])
            tabla.column(columna, width=130, anchor="center")
        tabla.column("proyecto", width=210, anchor="w")
        tabla.column("cargo", width=160, anchor="w")
        tabla.column("especialidad", width=150, anchor="w")
        tabla.column("supervisor", width=150, anchor="w")

        vertical = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
        horizontal = ttk.Scrollbar(marco, orient="horizontal", command=tabla.xview)
        tabla.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        tabla.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        for item in evidencias:
            tabla.insert("", "end", values=(
                item["cliente"], item["unidad"], item["proyecto"], item["cargo"],
                item["especialidad"], item["fecha_inicio"], item["fecha_fin"],
                item["dias"], item["supervisor"], item["desempeno"],
            ))

        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 18))
        ctk.CTkLabel(
            pie,
            text=f"{len(evidencias)} experiencia(s) que sustentan la consulta.",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
        ).pack(side="left")
        ctk.CTkButton(pie, text="Cerrar", width=110, fg_color=GRIS_TEXTO, command=self.destroy).pack(side="right")
