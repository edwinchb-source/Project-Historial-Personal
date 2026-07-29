import customtkinter as ctk
from tkinter import messagebox, ttk

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_TEXTO,
    ROJO_ALERTA,
)
from assets.estilos import FUENTE_SUBTITULO, FUENTE_TEXTO, FUENTE_TITULO_VISTA
from controllers.historial_tecnico import ControllerHistorialTecnico


class HistorialTecnicoManager(ctk.CTkToplevel):
    """Gestiona los detalles técnicos asociados a una experiencia."""

    def __init__(self, master, id_participacion, descripcion_experiencia=""):
        super().__init__(master)
        self.id_participacion = id_participacion
        self.descripcion_experiencia = descripcion_experiencia
        self.controlador = ControllerHistorialTecnico()
        self.id_historial = None

        self.title("Detalle técnico de la experiencia")
        self.geometry("1180x720")
        self.minsize(980, 620)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._configurar_estilo()
        self._crear_encabezado()
        self._crear_acciones()
        self._crear_tabla()
        self._crear_resumen()
        self.cargar()
        self.after(100, self._centrar)

    def _configurar_estilo(self):
        estilo = ttk.Style()
        try:
            estilo.theme_use("clam")
        except Exception:
            pass
        estilo.configure(
            "HistorialTecnico.Treeview",
            background=BLANCO,
            foreground="#263238",
            fieldbackground=BLANCO,
            rowheight=32,
            borderwidth=0,
            font=("Arial", 10),
        )
        estilo.configure(
            "HistorialTecnico.Treeview.Heading",
            background=AZUL_PRINCIPAL,
            foreground=BLANCO,
            font=("Arial", 10, "bold"),
            relief="flat",
        )
        estilo.map(
            "HistorialTecnico.Treeview",
            background=[("selected", AZUL_SECUNDARIO)],
            foreground=[("selected", BLANCO)],
        )

    def _crear_encabezado(self):
        encabezado = ctk.CTkFrame(self, fg_color="transparent")
        encabezado.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        encabezado.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            encabezado,
            text="Detalle técnico de la experiencia",
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        texto = self.descripcion_experiencia or f"Experiencia ID {self.id_participacion}"
        ctk.CTkLabel(
            encabezado,
            text=texto,
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

    def _crear_acciones(self):
        barra = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=10,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        barra.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        barra.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            barra,
            text=(
                "Registre una o varias actividades y equipos para documentar "
                "qué trabajo realizó realmente el colaborador."
            ),
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=15, pady=14)

        ctk.CTkButton(barra, text="Agregar detalle", width=120, command=self.nuevo).grid(
            row=0, column=1, padx=4
        )
        ctk.CTkButton(barra, text="Editar", width=85, command=self.editar).grid(
            row=0, column=2, padx=4
        )
        ctk.CTkButton(
            barra,
            text="Eliminar",
            width=85,
            fg_color=ROJO_ALERTA,
            command=self.eliminar,
        ).grid(row=0, column=3, padx=(4, 15))

    def _crear_tabla(self):
        marco = ctk.CTkFrame(self, fg_color=BLANCO, corner_radius=10)
        marco.grid(row=2, column=0, sticky="nsew", padx=20, pady=0)
        marco.grid_rowconfigure(0, weight=1)
        marco.grid_columnconfigure(0, weight=1)

        columnas = (
            "id",
            "actividad",
            "equipo",
            "fecha",
            "horas",
            "rol",
            "resultado",
            "observaciones",
        )
        self.tabla = ttk.Treeview(
            marco,
            columns=columnas,
            show="headings",
            style="HistorialTecnico.Treeview",
        )
        encabezados = {
            "id": "ID",
            "actividad": "Actividad técnica",
            "equipo": "Equipo",
            "fecha": "Fecha",
            "horas": "Horas",
            "rol": "Rol",
            "resultado": "Resultado",
            "observaciones": "Observaciones",
        }
        anchos = {
            "id": 50,
            "actividad": 240,
            "equipo": 210,
            "fecha": 95,
            "horas": 70,
            "rol": 150,
            "resultado": 150,
            "observaciones": 300,
        }
        for columna in columnas:
            self.tabla.heading(columna, text=encabezados[columna])
            self.tabla.column(
                columna,
                width=anchos[columna],
                minwidth=50,
                anchor="center" if columna in {"id", "fecha", "horas"} else "w",
                stretch=columna in {"actividad", "equipo", "observaciones"},
            )

        sy = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview)
        sx = ttk.Scrollbar(marco, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.tabla.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        self.tabla.bind("<<TreeviewSelect>>", self._seleccionar)
        self.tabla.bind("<Double-1>", lambda _e: self.editar())

    def _crear_resumen(self):
        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.grid(row=3, column=0, sticky="ew", padx=20, pady=(8, 18))
        pie.grid_columnconfigure(0, weight=1)
        self.lbl_resumen = ctk.CTkLabel(
            pie,
            text="0 detalle(s)",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.lbl_resumen.grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(pie, text="Cerrar", width=100, command=self.destroy).grid(
            row=0, column=1, sticky="e"
        )

    def cargar(self):
        try:
            filas = self.controlador.listar(self.id_participacion)
            for item in self.tabla.get_children():
                self.tabla.delete(item)
            for fila in filas:
                # id, participación, idActividad, codAct, act, idEquipo,
                # codEq, eq, fecha, horas, rol, resultado, observaciones
                self.tabla.insert(
                    "",
                    "end",
                    values=(
                        fila[0],
                        f"{fila[3]} - {fila[4]}",
                        (
                            f"{fila[6]} - {fila[7]}"
                            if fila[5] is not None and fila[6]
                            else fila[7]
                        ),
                        fila[8] or "",
                        "" if fila[9] is None else fila[9],
                        fila[10] or "",
                        fila[11] or "",
                        fila[12] or "",
                    ),
                )
            resumen = self.controlador.resumen(self.id_participacion) or (0, 0, 0, 0)
            self.lbl_resumen.configure(
                text=(
                    f"{resumen[0]} detalle(s) | {float(resumen[1] or 0):g} hora(s) | "
                    f"{resumen[2]} actividad(es) | {resumen[3]} equipo(s)"
                )
            )
            self.id_historial = None
        except Exception as error:
            messagebox.showerror("Detalle técnico", str(error), parent=self)

    def _seleccionar(self, _event=None):
        seleccion = self.tabla.selection()
        self.id_historial = self.tabla.item(seleccion[0])["values"][0] if seleccion else None

    def nuevo(self):
        DetalleTecnicoForm(
            self,
            controlador=self.controlador,
            id_participacion=self.id_participacion,
            al_guardar=self.cargar,
        )

    def editar(self):
        if not self.id_historial:
            messagebox.showwarning("Detalle técnico", "Seleccione un registro.", parent=self)
            return
        try:
            detalle = self.controlador.obtener_por_id(self.id_historial)
            if detalle is None:
                raise ValueError("No se encontró el detalle técnico.")
            DetalleTecnicoForm(
                self,
                controlador=self.controlador,
                id_participacion=self.id_participacion,
                detalle=detalle,
                al_guardar=self.cargar,
            )
        except Exception as error:
            messagebox.showerror("Detalle técnico", str(error), parent=self)

    def eliminar(self):
        if not self.id_historial:
            messagebox.showwarning("Detalle técnico", "Seleccione un registro.", parent=self)
            return
        if not messagebox.askyesno(
            "Confirmar eliminación",
            "¿Desea eliminar el detalle técnico seleccionado?",
            parent=self,
        ):
            return
        try:
            self.controlador.eliminar(self.id_historial)
            self.cargar()
        except Exception as error:
            messagebox.showerror("Detalle técnico", str(error), parent=self)

    def _centrar(self):
        try:
            self.update_idletasks()
            ancho, alto = self.winfo_width(), self.winfo_height()
            x = max((self.winfo_screenwidth() - ancho) // 2, 0)
            y = max((self.winfo_screenheight() - alto) // 2, 0)
            self.geometry(f"+{x}+{y}")
        except Exception:
            pass


class DetalleTecnicoForm(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        controlador,
        id_participacion,
        detalle=None,
        al_guardar=None,
    ):
        super().__init__(master)
        self.controlador = controlador
        self.id_participacion = id_participacion
        self.detalle = detalle
        self.al_guardar = al_guardar
        self.actividades = []
        self.equipos = []
        self._guardando = False

        self.title("Editar detalle técnico" if detalle else "Agregar detalle técnico")
        self.geometry("720x760")
        self.minsize(650, 640)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._crear_interfaz()
        self._cargar_catalogos()
        if detalle:
            self._cargar_datos()
        self.after(100, self._centrar)

    def _crear_interfaz(self):
        contenido = ctk.CTkScrollableFrame(
            self,
            fg_color=BLANCO,
            corner_radius=10,
        )
        contenido.grid(row=0, column=0, sticky="nsew", padx=20, pady=(20, 8))
        contenido.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            contenido,
            text="Editar detalle técnico" if self.detalle else "Agregar detalle técnico",
            font=FUENTE_TITULO_VISTA,
        ).grid(row=0, column=0, sticky="ew", padx=25, pady=(18, 20))

        ctk.CTkLabel(contenido, text="Actividad técnica", font=FUENTE_TEXTO).grid(
            row=1, column=0, sticky="w", padx=25, pady=(0, 4)
        )
        self.cbo_actividad = ctk.CTkComboBox(contenido, values=[], state="readonly")
        self.cbo_actividad.grid(row=2, column=0, sticky="ew", padx=25, pady=(0, 12))

        ctk.CTkLabel(contenido, text="Equipo relacionado", font=FUENTE_TEXTO).grid(
            row=3, column=0, sticky="w", padx=25, pady=(8, 4)
        )
        self.cbo_equipo = ctk.CTkComboBox(contenido, values=[], state="readonly")
        self.cbo_equipo.grid(row=4, column=0, sticky="ew", padx=25, pady=(0, 12))

        fila_datos = ctk.CTkFrame(contenido, fg_color="transparent")
        fila_datos.grid(row=5, column=0, sticky="ew", padx=25, pady=(8, 12))
        fila_datos.grid_columnconfigure((0, 1), weight=1)

        bloque_fecha = ctk.CTkFrame(fila_datos, fg_color="transparent")
        bloque_fecha.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(
            bloque_fecha,
            text="Fecha de actividad (DD-MM-AAAA)",
            font=FUENTE_TEXTO,
        ).pack(anchor="w")
        self.txt_fecha = ctk.CTkEntry(bloque_fecha, placeholder_text="DD-MM-AAAA")
        self.txt_fecha.pack(fill="x", pady=(4, 0))

        bloque_horas = ctk.CTkFrame(fila_datos, fg_color="transparent")
        bloque_horas.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        ctk.CTkLabel(bloque_horas, text="Horas trabajadas", font=FUENTE_TEXTO).pack(anchor="w")
        self.txt_horas = ctk.CTkEntry(bloque_horas, placeholder_text="Ejemplo: 12")
        self.txt_horas.pack(fill="x", pady=(4, 0))

        self.txt_rol = self._campo(contenido, 6, "Rol desempeñado", "Ejemplo: Soldador 6G / Técnico mecánico")
        self.txt_resultado = self._campo(contenido, 7, "Resultado", "Ejemplo: Trabajo completado sin observaciones")

        ctk.CTkLabel(contenido, text="Observaciones técnicas", font=FUENTE_TEXTO).grid(
            row=8, column=0, sticky="w", padx=25, pady=(8, 4)
        )
        self.txt_observaciones = ctk.CTkTextbox(contenido, height=130)
        self.txt_observaciones.grid(row=9, column=0, sticky="ew", padx=25, pady=(0, 20))

        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 18))
        pie.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            pie,
            text="Cancelar",
            fg_color="#607D8B",
            command=self.destroy,
        ).grid(row=0, column=0, padx=(0, 8), sticky="ew")
        ctk.CTkButton(
            pie,
            text="Guardar cambios" if self.detalle else "Agregar detalle",
            command=self.guardar,
        ).grid(row=0, column=1, padx=(8, 0), sticky="ew")

    def _campo(self, master, fila, etiqueta, placeholder):
        bloque = ctk.CTkFrame(master, fg_color="transparent")
        bloque.grid(row=fila, column=0, sticky="ew", padx=25, pady=(0, 12))
        bloque.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bloque, text=etiqueta, font=FUENTE_TEXTO).grid(
            row=0, column=0, sticky="w", pady=(0, 4)
        )
        entrada = ctk.CTkEntry(bloque, placeholder_text=placeholder)
        entrada.grid(row=1, column=0, sticky="ew")
        return entrada

    def _cargar_catalogos(self):
        self.actividades = self.controlador.listar_actividades()
        self.equipos = self.controlador.listar_equipos()

        valores_actividades = [f"{fila[1]} - {fila[2]}" for fila in self.actividades]
        self.cbo_actividad.configure(values=valores_actividades)
        if valores_actividades:
            self.cbo_actividad.set(valores_actividades[0])

        valores_equipos = ["SIN EQUIPO"] + [f"{fila[1]} - {fila[2]}" for fila in self.equipos]
        self.cbo_equipo.configure(values=valores_equipos)
        self.cbo_equipo.set("SIN EQUIPO")

    def _cargar_datos(self):
        # id, participación, actividad, equipo, fecha, horas, rol, resultado, obs
        id_actividad = self.detalle[2]
        id_equipo = self.detalle[3]
        for fila in self.actividades:
            if int(fila[0]) == int(id_actividad):
                self.cbo_actividad.set(f"{fila[1]} - {fila[2]}")
                break
        if id_equipo is not None:
            for fila in self.equipos:
                if int(fila[0]) == int(id_equipo):
                    self.cbo_equipo.set(f"{fila[1]} - {fila[2]}")
                    break
        self._poner(self.txt_fecha, self.detalle[4])
        self._poner(self.txt_horas, self.detalle[5])
        self._poner(self.txt_rol, self.detalle[6])
        self._poner(self.txt_resultado, self.detalle[7])
        self.txt_observaciones.insert("1.0", self.detalle[8] or "")

    @staticmethod
    def _poner(entrada, valor):
        entrada.delete(0, "end")
        if valor not in (None, ""):
            entrada.insert(0, str(valor))

    def guardar(self):
        if self._guardando:
            return
        if not self.actividades:
            messagebox.showwarning(
                "Detalle técnico",
                "Primero registre al menos una actividad en Catálogo Técnico.",
                parent=self,
            )
            return

        self._guardando = True
        try:
            indice_actividad = self.cbo_actividad.cget("values").index(self.cbo_actividad.get())
            id_actividad = self.actividades[indice_actividad][0]

            equipo_texto = self.cbo_equipo.get()
            id_equipo = None
            if equipo_texto != "SIN EQUIPO":
                indice_equipo = self.cbo_equipo.cget("values").index(equipo_texto) - 1
                id_equipo = self.equipos[indice_equipo][0]

            datos = dict(
                id_participacion=self.id_participacion,
                id_actividad=id_actividad,
                id_equipo=id_equipo,
                fecha_actividad=self.txt_fecha.get(),
                horas=self.txt_horas.get(),
                rol=self.txt_rol.get(),
                resultado=self.txt_resultado.get(),
                observaciones=self.txt_observaciones.get("1.0", "end").strip(),
            )
            if self.detalle:
                self.controlador.actualizar(self.detalle[0], **datos)
                mensaje = "Detalle técnico actualizado correctamente."
            else:
                self.controlador.registrar(**datos)
                mensaje = "Detalle técnico registrado correctamente."

            messagebox.showinfo("Detalle técnico", mensaje, parent=self)
            if callable(self.al_guardar):
                self.al_guardar()
            self.destroy()
        except ValueError as error:
            messagebox.showwarning("Validación", str(error), parent=self)
        except Exception as error:
            messagebox.showerror("Detalle técnico", str(error), parent=self)
        finally:
            self._guardando = False

    def _centrar(self):
        try:
            self.update_idletasks()
            ancho, alto = self.winfo_width(), self.winfo_height()
            x = max((self.winfo_screenwidth() - ancho) // 2, 0)
            y = max((self.winfo_screenheight() - alto) // 2, 0)
            self.geometry(f"+{x}+{y}")
        except Exception:
            pass
