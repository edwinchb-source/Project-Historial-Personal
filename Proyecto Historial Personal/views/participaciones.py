import customtkinter as ctk

from pathlib import Path
import shutil

from tkinter import filedialog, messagebox, ttk

from controllers.participaciones import ControllerParticipaciones
from services.connection_config import ConnectionConfigService
from views.components.participacion_form import ParticipacionForm
from views.components.historial_tecnico_form import HistorialTecnicoManager
from views.components.importacion_experiencias_form import ImportacionExperienciasDialog
from controllers.importacion_experiencias import ControllerImportacionExperiencias

from assets.colores import (
    FONDO_GENERAL,
    BLANCO,
)

from assets.estilos import FUENTE_TITULO_VISTA


class ParticipacionesView(ctk.CTkFrame):
    """Vista principal del módulo de experiencias/participaciones."""

    def __init__(self, master):
        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
        )

        self.controlador = ControllerParticipaciones()
        self.id_participacion = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._crear_encabezado()
        self._crear_barra_acciones()
        self._crear_tabla()
        self._crear_estado()

        self.cargar_participaciones()

    # =====================================================
    # ENCABEZADO
    # =====================================================

    def _crear_encabezado(self):
        self.lbl_titulo = ctk.CTkLabel(
            self,
            text="Experiencias / Participaciones",
            font=FUENTE_TITULO_VISTA,
        )
        self.lbl_titulo.grid(
            row=0,
            column=0,
            pady=(20, 15),
        )

    # =====================================================
    # BARRA DE ACCIONES
    # =====================================================

    def _crear_barra_acciones(self):
        self.frame_acciones = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        self.frame_acciones.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=20,
            pady=(0, 10),
        )
        self.frame_acciones.grid_columnconfigure(0, weight=1)

        self.txt_busqueda = ctk.CTkEntry(
            self.frame_acciones,
            placeholder_text=(
                "Buscar por colaborador, proyecto, cargo, "
                "turno o supervisor..."
            ),
        )
        self.txt_busqueda.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 8),
        )
        self.txt_busqueda.bind(
            "<Return>",
            lambda _event: self.buscar_participaciones(),
        )

        self.btn_buscar = ctk.CTkButton(
            self.frame_acciones,
            text="Buscar",
            width=90,
            command=self.buscar_participaciones,
        )
        self.btn_buscar.grid(row=0, column=1, padx=4)

        self.btn_refrescar = ctk.CTkButton(
            self.frame_acciones,
            text="Refrescar",
            width=90,
            command=self.refrescar,
        )
        self.btn_refrescar.grid(row=0, column=2, padx=(4, 0))

        self.frame_botones = ctk.CTkFrame(
            self.frame_acciones,
            fg_color="transparent",
        )
        self.frame_botones.grid(
            row=1,
            column=0,
            columnspan=3,
            sticky="e",
            pady=(8, 0),
        )

        self.btn_plantilla_excel = ctk.CTkButton(
            self.frame_botones,
            text="Plantilla Excel",
            width=115,
            fg_color="#145A8D",
            command=self.guardar_plantilla_excel,
        )
        self.btn_plantilla_excel.pack(side="left", padx=4)

        self.btn_importar_excel = ctk.CTkButton(
            self.frame_botones,
            text="Importar Excel",
            width=115,
            fg_color="#1D6FA5",
            command=self.importar_excel,
        )
        self.btn_importar_excel.pack(side="left", padx=4)

        self.btn_nuevo = ctk.CTkButton(
            self.frame_botones,
            text="Nueva experiencia",
            width=140,
            command=self.nuevo,
        )
        self.btn_nuevo.pack(side="left", padx=(12, 4))

        self.btn_editar = ctk.CTkButton(
            self.frame_botones,
            text="Editar",
            width=90,
            command=self.editar,
        )
        self.btn_editar.pack(side="left", padx=4)

        self.btn_detalle_tecnico = ctk.CTkButton(
            self.frame_botones,
            text="Detalle técnico",
            width=125,
            fg_color="#2E7D32",
            hover_color="#1B5E20",
            command=self.detalle_tecnico,
        )
        self.btn_detalle_tecnico.pack(side="left", padx=4)

        self.btn_eliminar = ctk.CTkButton(
            self.frame_botones,
            text="Eliminar",
            width=90,
            fg_color="#C62828",
            hover_color="#B71C1C",
            command=self.eliminar,
        )
        self.btn_eliminar.pack(side="left", padx=(4, 0))

    # =====================================================
    # TABLA
    # =====================================================

    def _crear_tabla(self):
        self.frame_tabla = ctk.CTkFrame(
            self,
            fg_color=BLANCO,
        )
        self.frame_tabla.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=20,
            pady=10,
        )
        self.frame_tabla.grid_columnconfigure(0, weight=1)
        self.frame_tabla.grid_rowconfigure(0, weight=1)

        columnas = (
            "id",
            "dni",
            "colaborador",
            "proyecto",
            "cargo",
            "inicio",
            "fin",
            "dias",
            "turno",
            "supervisor",
            "desempeno",
        )

        self.tabla = ttk.Treeview(
            self.frame_tabla,
            columns=columnas,
            show="headings",
        )

        encabezados = {
            "id": "ID",
            "dni": "DNI",
            "colaborador": "Colaborador",
            "proyecto": "Proyecto",
            "cargo": "Cargo",
            "inicio": "Inicio",
            "fin": "Fin",
            "dias": "Días",
            "turno": "Turno",
            "supervisor": "Supervisor",
            "desempeno": "Desemp.",
        }

        anchos = {
            "id": 50,
            "dni": 90,
            "colaborador": 245,
            "proyecto": 230,
            "cargo": 160,
            "inicio": 95,
            "fin": 95,
            "dias": 60,
            "turno": 90,
            "supervisor": 150,
            "desempeno": 75,
        }

        for columna in columnas:
            self.tabla.heading(
                columna,
                text=encabezados[columna],
            )
            self.tabla.column(
                columna,
                width=anchos[columna],
                anchor="center",
                stretch=columna in {
                    "colaborador",
                    "proyecto",
                    "cargo",
                    "supervisor",
                },
            )

        scroll_y = ttk.Scrollbar(
            self.frame_tabla,
            orient="vertical",
            command=self.tabla.yview,
        )
        scroll_x = ttk.Scrollbar(
            self.frame_tabla,
            orient="horizontal",
            command=self.tabla.xview,
        )

        self.tabla.configure(
            yscrollcommand=scroll_y.set,
            xscrollcommand=scroll_x.set,
        )

        self.tabla.grid(
            row=0,
            column=0,
            sticky="nsew",
        )
        scroll_y.grid(
            row=0,
            column=1,
            sticky="ns",
        )
        scroll_x.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        self.tabla.bind(
            "<<TreeviewSelect>>",
            self._seleccionar,
        )
        self.tabla.bind(
            "<Double-1>",
            lambda _event: self.editar(),
        )

    # =====================================================
    # BARRA DE ESTADO
    # =====================================================

    def _crear_estado(self):
        self.lbl_estado = ctk.CTkLabel(
            self,
            text="0 registro(s)",
        )
        self.lbl_estado.grid(
            row=3,
            column=0,
            sticky="w",
            padx=20,
            pady=(5, 15),
        )

    # =====================================================
    # CARGAR / LLENAR
    # =====================================================

    def cargar_participaciones(self):
        try:
            datos = self.controlador.listar()
            self._llenar_tabla(datos)
        except Exception as error:
            messagebox.showerror(
                "Experiencias",
                str(error),
                parent=self,
            )
            self._llenar_tabla([])

    def _llenar_tabla(self, datos):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        total = 0

        for fila in datos:
            # listar_detallado entrega 15 columnas. El controlador
            # ya convierte las fechas a DD-MM-AAAA para la interfaz.
            valores = (
                fila[0],
                fila[4],
                fila[5],
                fila[6],
                fila[7],
                fila[8],
                fila[9],
                fila[10],
                fila[11],
                fila[12],
                fila[14],
            )

            self.tabla.insert(
                "",
                "end",
                values=valores,
            )
            total += 1

        self.lbl_estado.configure(
            text=f"{total} registro(s)"
        )
        self.id_participacion = None

    # =====================================================
    # BUSCAR / SELECCIONAR
    # =====================================================

    def buscar_participaciones(self):
        try:
            texto = self.txt_busqueda.get().strip()
            datos = self.controlador.buscar(texto)
            self._llenar_tabla(datos)
        except ValueError as error:
            messagebox.showwarning(
                "Validación",
                str(error),
                parent=self,
            )
        except Exception as error:
            messagebox.showerror(
                "Experiencias",
                str(error),
                parent=self,
            )

    def _seleccionar(self, event=None):
        seleccion = self.tabla.selection()

        if not seleccion:
            self.id_participacion = None
            return

        valores = self.tabla.item(
            seleccion[0]
        )["values"]

        self.id_participacion = valores[0]

    def guardar_plantilla_excel(self):
        try:
            controlador = ControllerImportacionExperiencias()
            origen = Path(controlador.obtener_plantilla())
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
                "Plantilla de experiencias",
                f"Plantilla guardada correctamente:\n{ruta}",
                parent=self,
            )
        except Exception as error:
            messagebox.showerror(
                "Plantilla de experiencias",
                str(error),
                parent=self,
            )

    def importar_excel(self):
        if ConnectionConfigService.load().is_central:
            messagebox.showinfo(
                "Importación central pendiente",
                "La consulta de experiencias ya usa PostgreSQL. La importación "
                "masiva central se habilitará después de incorporar transacciones "
                "por lote y reporte de errores del servidor.",
                parent=self,
            )
            return
        ImportacionExperienciasDialog(
            self,
            al_importar=self.cargar_participaciones,
        )

    # =====================================================
    # NUEVO / EDITAR / ELIMINAR
    # =====================================================

    def nuevo(self):
        ParticipacionForm(
            self,
            controlador=self.controlador,
            participacion=None,
            al_guardar=self.cargar_participaciones,
        )

    def editar(self):
        if self.id_participacion is None:
            messagebox.showwarning(
                "Experiencias",
                "Seleccione una participación.",
                parent=self,
            )
            return

        try:
            participacion = self.controlador.obtener_por_id(
                self.id_participacion,
            )

            if participacion is None:
                raise ValueError(
                    "No se encontró el registro."
                )

            ParticipacionForm(
                self,
                controlador=self.controlador,
                participacion=participacion,
                al_guardar=self.cargar_participaciones,
            )

        except ValueError as error:
            messagebox.showwarning(
                "Experiencias",
                str(error),
                parent=self,
            )
            self.cargar_participaciones()

        except Exception as error:
            messagebox.showerror(
                "Experiencias",
                str(error),
                parent=self,
            )

    def detalle_tecnico(self):
        if ConnectionConfigService.load().is_central:
            messagebox.showinfo(
                "Detalle técnico central pendiente",
                "La experiencia principal ya se consulta desde PostgreSQL. "
                "El detalle de equipos y actividades por experiencia se "
                "centralizará en la siguiente etapa.",
                parent=self,
            )
            return

        if self.id_participacion is None:
            messagebox.showwarning(
                "Experiencias",
                "Seleccione una participación.",
                parent=self,
            )
            return

        seleccion = self.tabla.selection()
        descripcion = f"Experiencia ID {self.id_participacion}"
        if seleccion:
            valores = self.tabla.item(seleccion[0])["values"]
            if len(valores) >= 3:
                descripcion = (
                    f"{valores[1]} | {valores[2]} | "
                    f"{valores[4]} al {valores[5]}"
                )

        HistorialTecnicoManager(
            self,
            id_participacion=self.id_participacion,
            descripcion_experiencia=descripcion,
        )

    def eliminar(self):
        if self.id_participacion is None:
            messagebox.showwarning(
                "Experiencias",
                "Seleccione una participación.",
                parent=self,
            )
            return

        confirmar = messagebox.askyesno(
            "Confirmar eliminación",
            (
                "¿Desea eliminar la experiencia seleccionada?\n\n"
                "Esta acción no se puede deshacer."
            ),
            parent=self,
        )

        if not confirmar:
            return

        try:
            self.controlador.eliminar(
                self.id_participacion,
            )

            messagebox.showinfo(
                "Experiencias",
                "Experiencia eliminada correctamente.",
                parent=self,
            )

            self.cargar_participaciones()

        except Exception as error:
            messagebox.showerror(
                "Experiencias",
                str(error),
                parent=self,
            )

    # =====================================================
    # REFRESCAR / DESTRUCTOR
    # =====================================================

    def refrescar(self):
        self.txt_busqueda.delete(0, "end")
        self.cargar_participaciones()

    def destroy(self):
        try:
            self.tabla.unbind("<<TreeviewSelect>>")
            self.tabla.unbind("<Double-1>")
        except Exception:
            pass

        super().destroy()
