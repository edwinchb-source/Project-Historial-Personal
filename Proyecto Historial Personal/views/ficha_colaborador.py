import os
import subprocess
import sys

import customtkinter as ctk
from tkinter import ttk, messagebox

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    AZUL_SUAVE,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_TEXTO,
    VERDE_ESTADO,
)
from assets.estilos import FUENTE_SUBTITULO, FUENTE_TEXTO, FUENTE_TITULO_VISTA
from controllers.colaboradores import ControllerColaboradores
from controllers.ficha_colaborador import ControllerFichaColaborador
from views.components.colaborador_form import ColaboradorForm
from views.components.participacion_form import ParticipacionForm
from services.connection_config import ConnectionConfigService


class FichaColaboradorView(ctk.CTkToplevel):
    """Ficha técnica consolidada de un colaborador."""

    def __init__(self, master, id_colaborador, al_actualizar=None):
        super().__init__(master)

        self.id_colaborador = id_colaborador
        self.al_actualizar = al_actualizar
        self.controlador = ControllerFichaColaborador()
        self.controlador_colaboradores = ControllerColaboradores()
        self.connection_config = ConnectionConfigService.load()
        self.datos = None
        self.historial_por_id = {}

        self.title("Ficha Técnica del Colaborador")
        self.geometry("1280x820")
        self.minsize(1080, 700)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.cerrar)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._configurar_estilo_tabla()
        self._crear_interfaz()
        self.cargar_datos()

    # =====================================================
    # INTERFAZ
    # =====================================================

    def _configurar_estilo_tabla(self):
        estilo = ttk.Style()

        try:
            estilo.theme_use("clam")
        except Exception:
            pass

        estilo.configure(
            "Ficha.Treeview",
            background=BLANCO,
            foreground="#263238",
            fieldbackground=BLANCO,
            borderwidth=0,
            rowheight=30,
            font=("Arial", 10),
        )
        estilo.configure(
            "Ficha.Treeview.Heading",
            background=AZUL_PRINCIPAL,
            foreground=BLANCO,
            relief="flat",
            font=("Arial", 10, "bold"),
        )
        estilo.map(
            "Ficha.Treeview",
            background=[("selected", AZUL_SECUNDARIO)],
            foreground=[("selected", BLANCO)],
        )

    def _crear_interfaz(self):
        contenedor = ctk.CTkFrame(self, fg_color=FONDO_GENERAL)
        contenedor.grid(row=0, column=0, sticky="nsew")
        contenedor.grid_columnconfigure(0, weight=1)
        contenedor.grid_rowconfigure(3, weight=1)

        self._crear_encabezado(contenedor)
        self._crear_kpis(contenedor)
        self._crear_perfil(contenedor)
        self._crear_historial(contenedor)
        self._crear_botones(contenedor)

    def _crear_encabezado(self, master):
        panel = ctk.CTkFrame(
            master,
            fg_color=FONDO_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 10))
        panel.grid_columnconfigure(0, weight=1)

        self.lbl_nombre = ctk.CTkLabel(
            panel,
            text="Ficha Técnica del Colaborador",
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        )
        self.lbl_nombre.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 2))

        self.lbl_datos = ctk.CTkLabel(
            panel,
            text="Cargando información...",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
            justify="left",
        )
        self.lbl_datos.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 14))

        self.lbl_estado = ctk.CTkLabel(
            panel,
            text="",
            width=110,
            corner_radius=8,
            fg_color=AZUL_SUAVE,
            text_color=AZUL_PRINCIPAL,
            font=("Arial", 11, "bold"),
        )
        self.lbl_estado.grid(row=0, column=1, rowspan=2, padx=18, pady=14)

    def _crear_kpis(self, master):
        panel = ctk.CTkFrame(master, fg_color="transparent")
        panel.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 10))

        for columna in range(6):
            panel.grid_columnconfigure(columna, weight=1, uniform="kpi")

        titulos = (
            "Experiencias",
            "Proyectos",
            "Clientes",
            "Unidades",
            "Días trabajados",
            "Desempeño promedio",
        )
        self.kpi_labels = {}

        for indice, titulo in enumerate(titulos):
            tarjeta = ctk.CTkFrame(
                panel,
                fg_color=FONDO_PANEL,
                corner_radius=10,
                border_width=1,
                border_color=GRIS_BORDE,
            )
            tarjeta.grid(
                row=0,
                column=indice,
                sticky="nsew",
                padx=(0 if indice == 0 else 5, 0 if indice == 5 else 5),
            )
            ctk.CTkLabel(
                tarjeta,
                text=titulo,
                font=("Arial", 10, "bold"),
                text_color=GRIS_TEXTO,
            ).pack(pady=(10, 2))
            valor = ctk.CTkLabel(
                tarjeta,
                text="0",
                font=("Arial", 23, "bold"),
                text_color=AZUL_PRINCIPAL,
            )
            valor.pack(pady=(0, 10))
            self.kpi_labels[titulo] = valor

    def _crear_perfil(self, master):
        panel = ctk.CTkFrame(
            master,
            fg_color=FONDO_PANEL,
            corner_radius=10,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 10))

        for columna in range(4):
            panel.grid_columnconfigure(columna, weight=1)

        campos = (
            ("Especialidad principal", "especialidad_principal"),
            ("Cargo principal", "cargo_principal"),
            ("Último cliente", "ultimo_cliente"),
            ("Última unidad", "ultima_unidad"),
            ("Último proyecto", "ultimo_proyecto"),
            ("Último supervisor", "ultimo_supervisor"),
            ("Última fecha", "ultima_fecha_fin"),
            ("Recomendaciones positivas", "recomendado"),
        )
        self.perfil_labels = {}

        for indice, (titulo, clave) in enumerate(campos):
            fila = (indice // 4) * 2
            columna = indice % 4
            ctk.CTkLabel(
                panel,
                text=titulo,
                font=("Arial", 10, "bold"),
                text_color=GRIS_TEXTO,
                anchor="w",
            ).grid(
                row=fila,
                column=columna,
                sticky="ew",
                padx=14,
                pady=(10, 1),
            )
            etiqueta = ctk.CTkLabel(
                panel,
                text="-",
                font=FUENTE_TEXTO,
                anchor="w",
                justify="left",
                wraplength=250,
            )
            etiqueta.grid(
                row=fila + 1,
                column=columna,
                sticky="ew",
                padx=14,
                pady=(0, 10),
            )
            self.perfil_labels[clave] = etiqueta

    def _crear_historial(self, master):
        panel = ctk.CTkFrame(
            master,
            fg_color=FONDO_PANEL,
            corner_radius=10,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(row=3, column=0, sticky="nsew", padx=18, pady=(0, 10))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            panel,
            text="Historial laboral",
            font=("Arial", 14, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 8))

        cuerpo = ctk.CTkFrame(panel, fg_color="transparent")
        cuerpo.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        cuerpo.grid_columnconfigure(0, weight=3)
        cuerpo.grid_columnconfigure(1, weight=2)
        cuerpo.grid_rowconfigure(0, weight=1)

        tabla_frame = ctk.CTkFrame(cuerpo, fg_color=BLANCO)
        tabla_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tabla_frame.grid_columnconfigure(0, weight=1)
        tabla_frame.grid_rowconfigure(0, weight=1)

        columnas = (
            "id",
            "cliente",
            "unidad",
            "proyecto",
            "cargo",
            "inicio",
            "fin",
            "dias",
            "desempeno",
        )
        self.tabla = ttk.Treeview(
            tabla_frame,
            columns=columnas,
            show="headings",
            style="Ficha.Treeview",
        )
        encabezados = {
            "id": "ID",
            "cliente": "Cliente",
            "unidad": "Unidad",
            "proyecto": "Proyecto",
            "cargo": "Cargo",
            "inicio": "Inicio",
            "fin": "Fin",
            "dias": "Días",
            "desempeno": "Nota",
        }
        anchos = {
            "id": 50,
            "cliente": 130,
            "unidad": 125,
            "proyecto": 190,
            "cargo": 150,
            "inicio": 90,
            "fin": 90,
            "dias": 55,
            "desempeno": 60,
        }

        for columna in columnas:
            self.tabla.heading(columna, text=encabezados[columna])
            self.tabla.column(
                columna,
                width=anchos[columna],
                anchor=("center" if columna in {"id", "inicio", "fin", "dias", "desempeno"} else "w"),
                stretch=(columna not in {"id", "inicio", "fin", "dias", "desempeno"}),
            )

        scroll_y = ttk.Scrollbar(tabla_frame, orient="vertical", command=self.tabla.yview)
        scroll_x = ttk.Scrollbar(tabla_frame, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tabla.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        self.tabla.bind("<<TreeviewSelect>>", self._mostrar_detalle)

        detalle_frame = ctk.CTkFrame(
            cuerpo,
            fg_color=AZUL_SUAVE,
            corner_radius=8,
        )
        detalle_frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        detalle_frame.grid_columnconfigure(0, weight=1)
        detalle_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            detalle_frame,
            text="Detalle de la experiencia",
            font=("Arial", 12, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 6))

        self.txt_detalle = ctk.CTkTextbox(
            detalle_frame,
            wrap="word",
            font=("Arial", 11),
            fg_color=BLANCO,
        )
        self.txt_detalle.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.txt_detalle.insert("1.0", "Seleccione una experiencia para ver el detalle.")
        self.txt_detalle.configure(state="disabled")

    def _crear_botones(self, master):
        panel = ctk.CTkFrame(master, fg_color="transparent")
        panel.grid(row=4, column=0, sticky="ew", padx=18, pady=(0, 18))
        panel.grid_columnconfigure(0, weight=1)

        self.btn_editar = ctk.CTkButton(
            panel,
            text="Editar colaborador",
            width=145,
            fg_color=AZUL_SECUNDARIO,
            command=self.editar_colaborador,
        )
        self.btn_editar.grid(row=0, column=1, padx=5)

        self.btn_nueva_experiencia = ctk.CTkButton(
            panel,
            text="Nueva experiencia",
            width=145,
            command=self.nueva_experiencia,
        )
        self.btn_nueva_experiencia.grid(row=0, column=2, padx=5)

        self.btn_pdf = ctk.CTkButton(
            panel,
            text="Exportar PDF",
            width=130,
            command=self.exportar_pdf,
        )
        self.btn_pdf.grid(row=0, column=3, padx=5)

        self.btn_excel = ctk.CTkButton(
            panel,
            text="Exportar Excel",
            width=130,
            command=self.exportar_excel,
        )
        self.btn_excel.grid(row=0, column=4, padx=5)

        ctk.CTkButton(
            panel,
            text="Actualizar",
            width=110,
            fg_color=AZUL_SECUNDARIO,
            command=self.cargar_datos,
        ).grid(row=0, column=5, padx=5)

        ctk.CTkButton(
            panel,
            text="Cerrar",
            width=100,
            fg_color="#6B7280",
            hover_color="#4B5563",
            command=self.cerrar,
        ).grid(row=0, column=6, padx=(5, 0))

        if self.connection_config.is_test:
            self.btn_editar.configure(state="disabled")
            self.btn_nueva_experiencia.configure(state="disabled")

    # =====================================================
    # DATOS
    # =====================================================

    def cargar_datos(self):
        try:
            self.datos = self.controlador.cargar(self.id_colaborador)
            self._actualizar_encabezado()
            self._actualizar_kpis()
            self._actualizar_perfil()
            self._actualizar_historial()
        except Exception as error:
            messagebox.showerror(
                "Ficha técnica",
                str(error),
                parent=self,
            )

    def _actualizar_encabezado(self):
        colaborador = self.datos["colaborador"]
        self.lbl_nombre.configure(text=colaborador["nombre_completo"])
        self.lbl_datos.configure(
            text=(
                f'DNI: {colaborador["dni"]}   |   '
                f'Teléfono: {colaborador["telefono"]}   |   '
                f'Correo: {colaborador["correo"]}   |   '
                f'Ingreso MAININ: {colaborador["fecha_ingreso"]}'
            )
        )

        activo = colaborador["estado"] == "ACTIVO"
        self.lbl_estado.configure(
            text=colaborador["estado"],
            fg_color=("#E8F5E9" if activo else "#FDECEC"),
            text_color=(VERDE_ESTADO if activo else "#C62828"),
        )

    def _actualizar_kpis(self):
        resumen = self.datos["resumen"]
        valores = {
            "Experiencias": resumen["experiencias"],
            "Proyectos": resumen["proyectos"],
            "Clientes": resumen["clientes"],
            "Unidades": resumen["unidades"],
            "Días trabajados": resumen["dias"],
            "Desempeño promedio": resumen["desempeno"],
        }

        for titulo, valor in valores.items():
            self.kpi_labels[titulo].configure(text=str(valor))

    def _actualizar_perfil(self):
        perfil = dict(self.datos["perfil"])
        perfil["recomendado"] = self.datos["resumen"]["recomendado"]

        for clave, etiqueta in self.perfil_labels.items():
            etiqueta.configure(text=str(perfil.get(clave, "-")))

    def _actualizar_historial(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        self.historial_por_id = {}

        for experiencia in self.datos["historial"]:
            item = self.tabla.insert(
                "",
                "end",
                values=(
                    experiencia["id"],
                    experiencia["cliente"],
                    experiencia["unidad"],
                    experiencia["proyecto"],
                    experiencia["cargo"],
                    experiencia["fecha_inicio"],
                    experiencia["fecha_fin"],
                    experiencia["dias"],
                    experiencia["desempeno"],
                ),
            )
            self.historial_por_id[item] = experiencia

        tiene_historial = bool(self.datos["historial"])
        self.btn_pdf.configure(state=("normal" if tiene_historial else "disabled"))
        self._establecer_detalle(
            "Seleccione una experiencia para ver el detalle."
            if tiene_historial
            else "El colaborador todavía no tiene experiencias registradas."
        )

    def _mostrar_detalle(self, event=None):
        seleccion = self.tabla.selection()

        if not seleccion:
            return

        experiencia = self.historial_por_id.get(seleccion[0])

        if experiencia is None:
            return

        detalle = (
            f'CLIENTE: {experiencia["cliente"]}\n'
            f'UNIDAD MINERA: {experiencia["unidad"]}\n'
            f'CONTRATO: {experiencia["codigo_contrato"]} - {experiencia["contrato"]}\n'
            f'PROYECTO: {experiencia["codigo_proyecto"]} - {experiencia["proyecto"]}\n'
            f'ESPECIALIDAD: {experiencia["especialidad"]}\n'
            f'CARGO: {experiencia["cargo"]}\n'
            f'PERIODO: {experiencia["fecha_inicio"]} al {experiencia["fecha_fin"]}\n'
            f'DÍAS TRABAJADOS: {experiencia["dias"]}\n'
            f'TURNO: {experiencia["turno"]}\n'
            f'SUPERVISOR: {experiencia["supervisor"]}\n'
            f'PLANIFICADOR: {experiencia["planificador"]}\n'
            f'RESIDENTE: {experiencia["residente"]}\n'
            f'DESEMPEÑO: {experiencia["desempeno"]}\n'
            f'CALIFICACIÓN TÉCNICA: {experiencia["calificacion_tecnica"]}\n'
            f'CALIFICACIÓN SEGURIDAD: {experiencia["calificacion_seguridad"]}\n'
            f'CALIFICACIÓN DISCIPLINA: {experiencia["calificacion_disciplina"]}\n'
            f'RECOMENDADO: {experiencia["recomendado"]}\n'
            f'MOTIVO DE SALIDA: {experiencia["motivo_salida"]}\n'
            f'ESTADO: {experiencia["estado"]}\n\n'
            f'OBSERVACIONES:\n{experiencia["observaciones"]}'
        )
        self._establecer_detalle(detalle)

    def _establecer_detalle(self, texto):
        self.txt_detalle.configure(state="normal")
        self.txt_detalle.delete("1.0", "end")
        self.txt_detalle.insert("1.0", texto)
        self.txt_detalle.configure(state="disabled")

    # =====================================================
    # ACCIONES
    # =====================================================

    def editar_colaborador(self):
        try:
            colaborador = self.controlador_colaboradores.obtener_por_id(
                self.id_colaborador
            )

            if colaborador is None:
                raise ValueError("No se encontró el colaborador.")

            ColaboradorForm(
                self,
                controlador=self.controlador_colaboradores,
                colaborador=colaborador,
                al_guardar=self._despues_de_actualizar,
            )
        except Exception as error:
            messagebox.showerror("Ficha técnica", str(error), parent=self)

    def nueva_experiencia(self):
        ParticipacionForm(
            self,
            id_colaborador_preseleccionado=self.id_colaborador,
            al_guardar=self.cargar_datos,
        )

    def exportar_pdf(self):
        try:
            ruta = self.controlador.exportar_pdf(self.id_colaborador)
            messagebox.showinfo(
                "Ficha técnica",
                f"PDF generado correctamente:\n\n{ruta}",
                parent=self,
            )
            self._abrir_archivo(ruta)
        except Exception as error:
            messagebox.showerror("Ficha técnica", str(error), parent=self)

    def exportar_excel(self):
        try:
            ruta = self.controlador.exportar_excel(self.id_colaborador)
            messagebox.showinfo(
                "Ficha técnica",
                f"Excel generado correctamente:\n\n{ruta}",
                parent=self,
            )
            self._abrir_archivo(ruta)
        except Exception as error:
            messagebox.showerror("Ficha técnica", str(error), parent=self)

    def _despues_de_actualizar(self):
        self.cargar_datos()

        if callable(self.al_actualizar):
            self.al_actualizar()

    @staticmethod
    def _abrir_archivo(ruta):
        ruta = str(ruta)

        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", ruta])
            elif os.name == "nt":
                os.startfile(ruta)
            else:
                subprocess.Popen(["xdg-open", ruta])
        except Exception:
            pass

    def cerrar(self):
        try:
            self.grab_release()
        except Exception:
            pass

        self.destroy()
