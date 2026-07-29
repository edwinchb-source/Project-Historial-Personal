import customtkinter as ctk
from tkinter import ttk, messagebox

from controllers.cargos import ControllerCargos
from controllers.especialidades import ControllerEspecialidades

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_TEXTO,
)
from assets.estilos import FUENTE_SUBTITULO, FUENTE_TEXTO, FUENTE_TITULO_VISTA


class RequerimientoForm(ctk.CTkToplevel):
    """Formulario para agregar o editar un requerimiento de personal.

    El pie de acciones se mantiene fuera del contenido desplazable para que
    los botones Cancelar y Guardar permanezcan visibles en cualquier tamaño
    de pantalla.
    """

    def __init__(
        self,
        master,
        controlador,
        requerimiento=None,
        al_guardar=None,
        modo=None,
    ):
        super().__init__(master)
        self.controlador = controlador
        self.requerimiento = requerimiento
        self.al_guardar = al_guardar
        self.modo = modo or ("editar" if requerimiento else "nuevo")

        self.controlador_cargos = ControllerCargos()
        self.controlador_especialidades = ControllerEspecialidades()
        self.cargos = []
        self.especialidades = []
        self.mapa_cargos = {}
        self.mapa_especialidades = {}

        titulos = {
            "nuevo": "Nuevo requerimiento",
            "editar": "Editar requerimiento",
            "duplicar": "Duplicar requerimiento",
        }
        self.title(titulos.get(self.modo, "Nuevo requerimiento"))
        self.geometry("640x610")
        self.minsize(560, 500)
        self.resizable(True, True)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master)
        self.grab_set()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._cargar_catalogos()
        self._crear_componentes()
        if requerimiento:
            self._cargar_datos()

        self.after(120, self.cbo_cargo.focus_set)

    def _cargar_catalogos(self):
        try:
            self.especialidades = self.controlador_especialidades.listar()
        except Exception:
            self.especialidades = []

        for especialidad in self.especialidades:
            if len(especialidad) >= 3:
                self.mapa_especialidades[especialidad[0]] = especialidad[2]

        try:
            cargos = self.controlador_cargos.listar()
        except Exception:
            cargos = []

        self.cargos = [
            cargo
            for cargo in cargos
            if len(cargo) >= 7 and str(cargo[6] or "").upper() == "ACTIVO"
        ]

        for cargo in self.cargos:
            codigo = str(cargo[2] or "").strip()
            nombre = str(cargo[3] or "").strip()
            etiqueta = f"{codigo} - {nombre}" if codigo else nombre
            self.mapa_cargos[etiqueta] = {
                "cargo": nombre,
                "especialidad": self.mapa_especialidades.get(cargo[1], ""),
            }

    def _crear_componentes(self):
        contenido = ctk.CTkScrollableFrame(
            self,
            fg_color=FONDO_GENERAL,
            corner_radius=0,
        )
        contenido.grid(row=0, column=0, sticky="nsew")
        contenido.grid_columnconfigure(0, weight=1)

        panel = ctk.CTkFrame(
            contenido,
            fg_color=FONDO_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(row=0, column=0, sticky="ew", padx=18, pady=18)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel,
            text=self.title(),
            font=FUENTE_TITULO_VISTA,
        ).grid(row=0, column=0, sticky="ew", padx=25, pady=(22, 8))

        ctk.CTkLabel(
            panel,
            text=(
                "Seleccione un cargo del catálogo. Puede volver a usar "
                "Agregar cargo para incluir mecánicos, soldadores, "
                "electricistas u otros dentro de la misma actividad."
            ),
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            justify="left",
            wraplength=540,
        ).grid(row=1, column=0, sticky="w", padx=25, pady=(0, 18))

        ctk.CTkLabel(panel, text="Cargo requerido", font=FUENTE_TEXTO).grid(
            row=2, column=0, sticky="w", padx=25
        )
        valores_cargo = list(self.mapa_cargos.keys())
        self.cbo_cargo = ctk.CTkComboBox(
            panel,
            values=valores_cargo or ["Escriba el cargo requerido"],
            state="normal",
            command=self._al_seleccionar_cargo,
        )
        self.cbo_cargo.grid(row=3, column=0, sticky="ew", padx=25, pady=(5, 14))
        if valores_cargo:
            self.cbo_cargo.set(valores_cargo[0])

        ctk.CTkLabel(panel, text="Especialidad", font=FUENTE_TEXTO).grid(
            row=4, column=0, sticky="w", padx=25
        )
        self.txt_especialidad = ctk.CTkEntry(panel)
        self.txt_especialidad.grid(
            row=5, column=0, sticky="ew", padx=25, pady=(5, 14)
        )

        ctk.CTkLabel(panel, text="Cantidad", font=FUENTE_TEXTO).grid(
            row=6, column=0, sticky="w", padx=25
        )
        self.txt_cantidad = ctk.CTkEntry(
            panel,
            placeholder_text="Ejemplo: 8",
        )
        self.txt_cantidad.grid(
            row=7, column=0, sticky="ew", padx=25, pady=(5, 14)
        )

        ctk.CTkLabel(panel, text="Nivel mínimo", font=FUENTE_TEXTO).grid(
            row=8, column=0, sticky="w", padx=25
        )
        self.cbo_nivel = ctk.CTkComboBox(
            panel,
            values=["SIN MÍNIMO", "LÍDER", "T1", "T2", "T3", "T4"],
            state="readonly",
        )
        self.cbo_nivel.set("SIN MÍNIMO")
        self.cbo_nivel.grid(
            row=9, column=0, sticky="ew", padx=25, pady=(5, 24)
        )

        if valores_cargo:
            self._al_seleccionar_cargo(valores_cargo[0])

        pie = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=0,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        pie.grid(row=1, column=0, sticky="ew")
        pie.grid_columnconfigure(0, weight=1)

        botones = ctk.CTkFrame(pie, fg_color="transparent")
        botones.grid(row=0, column=0, pady=16)

        ctk.CTkButton(
            botones,
            text="Cancelar",
            width=145,
            fg_color=AZUL_SECUNDARIO,
            command=self.destroy,
        ).pack(side="left", padx=8)

        textos_guardar = {
            "nuevo": "Agregar requerimiento",
            "editar": "Guardar cambios",
            "duplicar": "Agregar como nuevo",
        }
        self.btn_guardar = ctk.CTkButton(
            botones,
            text=textos_guardar.get(self.modo, "Agregar requerimiento"),
            width=185,
            fg_color=AZUL_PRINCIPAL,
            command=self.guardar,
        )
        self.btn_guardar.pack(side="left", padx=8)

    def _al_seleccionar_cargo(self, seleccion):
        datos = self.mapa_cargos.get(seleccion)
        if not datos:
            return
        self.txt_especialidad.delete(0, "end")
        self.txt_especialidad.insert(0, datos.get("especialidad", ""))

    def _cargar_datos(self):
        cargo_actual = str(self.requerimiento.get("cargo", "")).strip()
        especialidad_actual = str(
            self.requerimiento.get("especialidad", "")
        ).strip()

        etiqueta_encontrada = None
        for etiqueta, datos in self.mapa_cargos.items():
            if datos["cargo"].casefold() == cargo_actual.casefold():
                etiqueta_encontrada = etiqueta
                break

        if etiqueta_encontrada is None and cargo_actual:
            etiqueta_encontrada = cargo_actual
            valores = list(self.mapa_cargos.keys())
            valores.append(etiqueta_encontrada)
            self.cbo_cargo.configure(values=valores)

        if etiqueta_encontrada:
            self.cbo_cargo.set(etiqueta_encontrada)

        self.txt_especialidad.delete(0, "end")
        self.txt_especialidad.insert(0, especialidad_actual)

        self.txt_cantidad.insert(
            0,
            str(self.requerimiento.get("cantidad", "")),
        )
        nivel = self.requerimiento.get("nivel_minimo", "")
        self.cbo_nivel.set("LÍDER" if nivel == "LIDER" else (nivel or "SIN MÍNIMO"))

    def guardar(self):
        try:
            nivel = self.cbo_nivel.get()
            if nivel == "SIN MÍNIMO":
                nivel = ""
            elif nivel == "LÍDER":
                nivel = "LIDER"

            seleccion_cargo = self.cbo_cargo.get().strip()
            datos_catalogo = self.mapa_cargos.get(seleccion_cargo)
            cargo = (
                datos_catalogo.get("cargo", "")
                if datos_catalogo
                else seleccion_cargo
            )

            mantener_id = self.modo == "editar" and self.requerimiento
            datos = {
                "id": self.requerimiento.get("id") if mantener_id else None,
                "cargo": cargo,
                "especialidad": self.txt_especialidad.get(),
                "cantidad": self.txt_cantidad.get(),
                "nivel_minimo": nivel,
            }
            datos = self.controlador.validar_requerimiento(datos)
            if callable(self.al_guardar):
                self.al_guardar(datos)
            self.destroy()
        except Exception as error:
            messagebox.showwarning("Validación", str(error), parent=self)


class ActividadPlanForm(ctk.CTkToplevel):
    """Formulario de actividad con múltiples requerimientos por cargo."""

    def __init__(self, master, controlador, actividad=None, al_guardar=None):
        super().__init__(master)
        self.controlador = controlador
        self.actividad = actividad
        self.al_guardar = al_guardar
        self.requerimientos = [
            dict(r) for r in (actividad or {}).get("requerimientos", [])
        ]
        self.id_requerimiento = None

        self.title("Editar actividad" if actividad else "Nueva actividad")
        self.geometry("980x840")
        self.minsize(840, 680)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._crear_componentes()
        if actividad:
            self._cargar_datos()
        self._llenar_requerimientos()

    def _crear_componentes(self):
        contenedor = ctk.CTkScrollableFrame(
            self,
            fg_color=FONDO_GENERAL,
            corner_radius=0,
        )
        contenedor.grid(row=0, column=0, sticky="nsew")
        contenedor.grid_columnconfigure(0, weight=1)

        panel = ctk.CTkFrame(
            contenedor,
            fg_color=FONDO_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.grid(row=0, column=0, sticky="ew", padx=18, pady=18)
        panel.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            panel,
            text=self.title(),
            font=FUENTE_TITULO_VISTA,
        ).grid(row=0, column=0, columnspan=2, pady=(20, 18))

        self.txt_codigo = self._campo_grid(panel, 1, 0, "Código")
        self.txt_nombre = self._campo_grid(panel, 1, 1, "Actividad")

        ctk.CTkLabel(panel, text="Descripción técnica", font=FUENTE_TEXTO).grid(
            row=3, column=0, columnspan=2, sticky="w", padx=22
        )
        self.txt_descripcion = ctk.CTkTextbox(panel, height=75)
        self.txt_descripcion.grid(
            row=4, column=0, columnspan=2, sticky="ew", padx=22, pady=(5, 14)
        )

        self.txt_inicio = self._campo_grid(
            panel, 5, 0, "Fecha inicio (AAAA-MM-DD)"
        )
        self.txt_fin = self._campo_grid(panel, 5, 1, "Fecha fin (AAAA-MM-DD)")

        ctk.CTkLabel(panel, text="Turno", font=FUENTE_TEXTO).grid(
            row=7, column=0, sticky="w", padx=22
        )
        self.cbo_turno = ctk.CTkComboBox(
            panel, values=["DÍA", "NOCHE", "AMBOS"], state="readonly"
        )
        self.cbo_turno.set("DÍA")
        self.cbo_turno.grid(row=8, column=0, sticky="ew", padx=22, pady=(5, 14))

        ctk.CTkLabel(panel, text="Criticidad", font=FUENTE_TEXTO).grid(
            row=7, column=1, sticky="w", padx=22
        )
        self.cbo_criticidad = ctk.CTkComboBox(
            panel, values=["ALTA", "MEDIA", "BAJA"], state="readonly"
        )
        self.cbo_criticidad.set("MEDIA")
        self.cbo_criticidad.grid(
            row=8, column=1, sticky="ew", padx=22, pady=(5, 14)
        )

        self.txt_cliente = self._campo_grid(panel, 9, 0, "Cliente")
        self.txt_unidad = self._campo_grid(panel, 9, 1, "Unidad minera")
        self.txt_area = self._campo_grid(panel, 11, 0, "Área / proceso")

        ctk.CTkLabel(panel, text="Observaciones", font=FUENTE_TEXTO).grid(
            row=13, column=0, columnspan=2, sticky="w", padx=22
        )
        self.txt_observaciones = ctk.CTkTextbox(panel, height=65)
        self.txt_observaciones.grid(
            row=14, column=0, columnspan=2, sticky="ew", padx=22, pady=(5, 20)
        )

        panel_req = ctk.CTkFrame(
            contenedor,
            fg_color=FONDO_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel_req.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 18))
        panel_req.grid_columnconfigure(0, weight=1)
        panel_req.grid_rowconfigure(3, weight=1)

        cabecera = ctk.CTkFrame(panel_req, fg_color="transparent")
        cabecera.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 4))
        cabecera.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            cabecera,
            text="Requerimientos de personal por cargo",
            font=FUENTE_SUBTITULO,
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            cabecera,
            text="Agregar cargo",
            width=115,
            command=self.nuevo_requerimiento,
        ).grid(row=0, column=1, padx=4)
        ctk.CTkButton(
            cabecera,
            text="Editar",
            width=85,
            fg_color=AZUL_SECUNDARIO,
            command=self.editar_requerimiento,
        ).grid(row=0, column=2, padx=4)
        ctk.CTkButton(
            cabecera,
            text="Duplicar",
            width=90,
            fg_color=AZUL_SECUNDARIO,
            command=self.duplicar_requerimiento,
        ).grid(row=0, column=3, padx=4)
        ctk.CTkButton(
            cabecera,
            text="Quitar",
            width=85,
            fg_color="#C62828",
            command=self.quitar_requerimiento,
        ).grid(row=0, column=4, padx=4)

        ctk.CTkLabel(
            panel_req,
            text=(
                "Agregue una fila por cada cargo requerido. Ejemplo: "
                "1 supervisor, 8 mecánicos, 3 soldadores y 2 ayudantes."
            ),
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 8))

        self.lbl_total_requerido = ctk.CTkLabel(
            panel_req,
            text="Total requerido: 0 personas",
            font=FUENTE_TEXTO,
            anchor="w",
        )
        self.lbl_total_requerido.grid(
            row=2, column=0, sticky="ew", padx=18, pady=(0, 8)
        )

        columnas = ("cargo", "especialidad", "cantidad", "nivel")
        self.tabla_req = ttk.Treeview(
            panel_req, columns=columnas, show="headings", height=8
        )
        for col, titulo, ancho in (
            ("cargo", "Cargo", 270),
            ("especialidad", "Especialidad", 230),
            ("cantidad", "Cantidad", 90),
            ("nivel", "Nivel mínimo", 110),
        ):
            self.tabla_req.heading(col, text=titulo)
            self.tabla_req.column(col, width=ancho, anchor="center")
        self.tabla_req.grid(row=3, column=0, sticky="nsew", padx=18, pady=(0, 18))
        self.tabla_req.bind("<<TreeviewSelect>>", self._seleccionar_req)
        self.tabla_req.bind("<Double-1>", lambda _event: self.editar_requerimiento())

        pie = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=0,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        pie.grid(row=1, column=0, sticky="ew")
        pie.grid_columnconfigure(0, weight=1)

        botones = ctk.CTkFrame(pie, fg_color="transparent")
        botones.grid(row=0, column=0, pady=16)
        ctk.CTkButton(
            botones,
            text="Cancelar",
            width=145,
            fg_color=AZUL_SECUNDARIO,
            command=self.destroy,
        ).pack(side="left", padx=8)
        ctk.CTkButton(
            botones,
            text="Guardar cambios" if self.actividad else "Guardar actividad",
            width=180,
            fg_color=AZUL_PRINCIPAL,
            command=self.guardar,
        ).pack(side="left", padx=8)

    def _campo_grid(self, panel, fila, columna, etiqueta):
        ctk.CTkLabel(panel, text=etiqueta, font=FUENTE_TEXTO).grid(
            row=fila, column=columna, sticky="w", padx=22
        )
        entrada = ctk.CTkEntry(panel)
        entrada.grid(
            row=fila + 1,
            column=columna,
            sticky="ew",
            padx=22,
            pady=(5, 14),
        )
        return entrada

    def _cargar_datos(self):
        a = self.actividad
        self.txt_codigo.insert(0, a.get("codigo", ""))
        self.txt_nombre.insert(0, a.get("nombre", ""))
        self.txt_descripcion.insert("1.0", a.get("descripcion", ""))
        self.txt_inicio.insert(0, a.get("fecha_inicio", ""))
        self.txt_fin.insert(0, a.get("fecha_fin", ""))
        turno = a.get("turno", "DIA")
        self.cbo_turno.set("DÍA" if turno == "DIA" else turno)
        self.cbo_criticidad.set(a.get("criticidad", "MEDIA"))
        self.txt_cliente.insert(0, a.get("cliente", ""))
        self.txt_unidad.insert(0, a.get("unidad", ""))
        self.txt_area.insert(0, a.get("area", ""))
        self.txt_observaciones.insert("1.0", a.get("observaciones", ""))

    def _seleccionar_req(self, _event=None):
        seleccion = self.tabla_req.selection()
        if not seleccion:
            self.id_requerimiento = None
            return
        self.id_requerimiento = seleccion[0]

    @staticmethod
    def _clave_requerimiento(requerimiento):
        return (
            str(requerimiento.get("cargo", "")).strip().casefold(),
            str(requerimiento.get("especialidad", "")).strip().casefold(),
            str(requerimiento.get("nivel_minimo", "")).strip().upper(),
        )

    def _llenar_requerimientos(self):
        for item in self.tabla_req.get_children():
            self.tabla_req.delete(item)

        total = 0
        for req in self.requerimientos:
            nivel = "LÍDER" if req.get("nivel_minimo") == "LIDER" else (
                req.get("nivel_minimo") or "SIN MÍNIMO"
            )
            cantidad = int(req.get("cantidad") or 0)
            total += cantidad
            self.tabla_req.insert(
                "",
                "end",
                iid=req["id"],
                values=(
                    req.get("cargo"),
                    req.get("especialidad"),
                    cantidad,
                    nivel,
                ),
            )

        texto_persona = "persona" if total == 1 else "personas"
        self.lbl_total_requerido.configure(
            text=f"Total requerido: {total} {texto_persona}"
        )
        self.id_requerimiento = None

    def nuevo_requerimiento(self):
        RequerimientoForm(
            self,
            self.controlador,
            al_guardar=self._agregar_requerimiento,
            modo="nuevo",
        )

    def _agregar_requerimiento(self, requerimiento):
        clave = self._clave_requerimiento(requerimiento)
        existente = next(
            (
                req
                for req in self.requerimientos
                if self._clave_requerimiento(req) == clave
            ),
            None,
        )

        if existente is not None:
            sumar = messagebox.askyesno(
                "Requerimiento existente",
                (
                    "Ya existe el mismo cargo, especialidad y nivel mínimo.\n\n"
                    "¿Desea sumar la nueva cantidad al requerimiento existente?"
                ),
                parent=self,
            )
            if not sumar:
                return
            existente["cantidad"] = int(existente.get("cantidad") or 0) + int(
                requerimiento.get("cantidad") or 0
            )
        else:
            self.requerimientos.append(requerimiento)

        self._llenar_requerimientos()

    def editar_requerimiento(self):
        if not self.id_requerimiento:
            messagebox.showwarning(
                "Requerimientos", "Seleccione un requerimiento.", parent=self
            )
            return
        req = next(
            (r for r in self.requerimientos if r["id"] == self.id_requerimiento),
            None,
        )
        if req:
            RequerimientoForm(
                self,
                self.controlador,
                requerimiento=req,
                al_guardar=self._actualizar_requerimiento,
                modo="editar",
            )

    def _actualizar_requerimiento(self, actualizado):
        clave = self._clave_requerimiento(actualizado)
        duplicado = next(
            (
                req
                for req in self.requerimientos
                if req["id"] != actualizado["id"]
                and self._clave_requerimiento(req) == clave
            ),
            None,
        )

        if duplicado is not None:
            sumar = messagebox.askyesno(
                "Requerimiento existente",
                (
                    "El cambio coincide con otro requerimiento ya registrado.\n\n"
                    "¿Desea combinar ambas cantidades en una sola fila?"
                ),
                parent=self,
            )
            if not sumar:
                return
            duplicado["cantidad"] = int(duplicado.get("cantidad") or 0) + int(
                actualizado.get("cantidad") or 0
            )
            self.requerimientos = [
                req
                for req in self.requerimientos
                if req["id"] != actualizado["id"]
            ]
        else:
            for indice, req in enumerate(self.requerimientos):
                if req["id"] == actualizado["id"]:
                    self.requerimientos[indice] = actualizado
                    break

        self._llenar_requerimientos()

    def duplicar_requerimiento(self):
        if not self.id_requerimiento:
            messagebox.showwarning(
                "Requerimientos", "Seleccione un requerimiento.", parent=self
            )
            return
        req = next(
            (r for r in self.requerimientos if r["id"] == self.id_requerimiento),
            None,
        )
        if req:
            copia = dict(req)
            copia["id"] = None
            RequerimientoForm(
                self,
                self.controlador,
                requerimiento=copia,
                al_guardar=self._agregar_requerimiento,
                modo="duplicar",
            )

    def quitar_requerimiento(self):
        if not self.id_requerimiento:
            messagebox.showwarning(
                "Requerimientos", "Seleccione un requerimiento.", parent=self
            )
            return

        req = next(
            (r for r in self.requerimientos if r["id"] == self.id_requerimiento),
            None,
        )
        if req is None:
            return

        confirmar = messagebox.askyesno(
            "Quitar requerimiento",
            (
                f"¿Desea quitar el requerimiento de {req.get('cargo', 'personal')} "
                "de esta actividad?"
            ),
            parent=self,
        )
        if not confirmar:
            return

        self.requerimientos = [
            r for r in self.requerimientos if r["id"] != self.id_requerimiento
        ]
        self._llenar_requerimientos()

    def guardar(self):
        try:
            turno = self.cbo_turno.get().replace("Í", "I")
            datos = {
                "id": self.actividad.get("id") if self.actividad else None,
                "codigo": self.txt_codigo.get(),
                "nombre": self.txt_nombre.get(),
                "descripcion": self.txt_descripcion.get("1.0", "end").strip(),
                "fecha_inicio": self.txt_inicio.get(),
                "fecha_fin": self.txt_fin.get(),
                "turno": turno,
                "cliente": self.txt_cliente.get(),
                "unidad": self.txt_unidad.get(),
                "area": self.txt_area.get(),
                "criticidad": self.cbo_criticidad.get(),
                "observaciones": self.txt_observaciones.get("1.0", "end").strip(),
                "requerimientos": self.requerimientos,
            }
            datos = self.controlador.validar_actividad(datos)
            if callable(self.al_guardar):
                self.al_guardar(datos)
            self.destroy()
        except Exception as error:
            messagebox.showwarning("Validación", str(error), parent=self)
class AsignacionManualForm(ctk.CTkToplevel):

    def __init__(
        self,
        master,
        actividad,
        cargo,
        candidatos,
        candidato_actual=None,
        al_guardar=None,
    ):
        super().__init__(master)
        self.actividad = actividad
        self.cargo = cargo
        self.candidatos = candidatos
        self.candidato_actual = candidato_actual
        self.al_guardar = al_guardar
        self.mapa = {}

        self.title("Asignación manual")
        self.geometry("720x390")
        self.resizable(False, False)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master)
        self.grab_set()
        self._crear_componentes()

    def _crear_componentes(self):
        panel = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        panel.pack(fill="both", expand=True, padx=18, pady=18)

        ctk.CTkLabel(
            panel,
            text="Asignación manual",
            font=FUENTE_TITULO_VISTA,
        ).pack(pady=(22, 8))
        ctk.CTkLabel(
            panel,
            text=f"Actividad: {self.actividad}\nCargo: {self.cargo}",
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
        ).pack(pady=(0, 18))

        valores = []
        for candidato in self.candidatos:
            texto = (
                f"{candidato['dni']} - {candidato['nombre']} | "
                f"{candidato['categoria']} | {candidato['participaciones']} part."
            )
            self.mapa[texto] = candidato
            valores.append(texto)

        self.cbo_candidato = ctk.CTkComboBox(
            panel,
            values=valores or ["SIN CANDIDATOS DISPONIBLES"],
            state="readonly",
            width=620,
        )
        if valores:
            seleccionado = valores[0]
            if self.candidato_actual:
                for texto, candidato in self.mapa.items():
                    if candidato["dni"] == self.candidato_actual:
                        seleccionado = texto
                        break
            self.cbo_candidato.set(seleccionado)
        else:
            self.cbo_candidato.set("SIN CANDIDATOS DISPONIBLES")
        self.cbo_candidato.pack(padx=25, pady=(0, 16))

        ctk.CTkLabel(
            panel,
            text=(
                "La asignación manual quedará bloqueada para que no cambie "
                "al recalcular."
            ),
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
        ).pack(pady=(0, 18))

        botones = ctk.CTkFrame(panel, fg_color="transparent")
        botones.pack(pady=(5, 20))
        ctk.CTkButton(
            botones,
            text="Cancelar",
            width=130,
            fg_color=AZUL_SECUNDARIO,
            command=self.destroy,
        ).pack(side="left", padx=8)
        ctk.CTkButton(
            botones,
            text="Asignar y bloquear",
            width=180,
            command=self.guardar,
        ).pack(side="left", padx=8)

    def guardar(self):
        candidato = self.mapa.get(self.cbo_candidato.get())
        if candidato is None:
            messagebox.showwarning(
                "Asignación", "No hay candidatos disponibles.", parent=self
            )
            return
        if callable(self.al_guardar):
            self.al_guardar(candidato)
        self.destroy()
