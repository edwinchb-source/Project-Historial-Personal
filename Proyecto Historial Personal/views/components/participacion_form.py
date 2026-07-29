import customtkinter as ctk

from datetime import datetime
from tkinter import messagebox

from controllers.participaciones import ControllerParticipaciones
from controllers.colaboradores import ControllerColaboradores
from controllers.proyectos import ControllerProyectos
from controllers.cargos import ControllerCargos

from assets.colores import (
    FONDO_GENERAL,
    BLANCO,
    AZUL_PRINCIPAL,
)

from assets.estilos import (
    FUENTE_TITULO_VISTA,
    FUENTE_TEXTO,
)


class ParticipacionForm(ctk.CTkToplevel):
    """Formulario para registrar y editar experiencias laborales."""

    FORMATO_FECHA = "%d-%m-%Y"
    TEXTO_FORMATO_FECHA = "DD-MM-AAAA"

    def __init__(
        self,
        master,
        controlador=None,
        participacion=None,
        al_guardar=None,
        id_colaborador_preseleccionado=None,
    ):
        super().__init__(master)

        # =====================================================
        # CONTROLADORES
        # =====================================================

        self.controlador = (
            controlador
            if controlador is not None
            else ControllerParticipaciones()
        )
        self.controlador_colaboradores = ControllerColaboradores()
        self.controlador_proyectos = ControllerProyectos()
        self.controlador_cargos = ControllerCargos()

        # =====================================================
        # DATOS
        # =====================================================

        self.participacion = participacion
        self.al_guardar = al_guardar
        self.id_colaborador_preseleccionado = id_colaborador_preseleccionado

        self.colaboradores = []
        self.proyectos = []
        self.cargos = []

        self._guardando = False

        # =====================================================
        # CONFIGURACIÓN DE LA VENTANA
        # =====================================================

        titulo = (
            "Editar Experiencia"
            if self.participacion is not None
            else "Registrar Experiencia"
        )

        self.title(titulo)
        self.geometry("760x760")
        self.minsize(680, 650)
        self.resizable(True, True)
        self.configure(fg_color=FONDO_GENERAL)

        self.transient(master)
        self.grab_set()
        self.focus_force()
        self.protocol("WM_DELETE_WINDOW", self.cancelar)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # =====================================================
        # CONSTRUIR INTERFAZ
        # =====================================================

        self._crear_componentes()
        self._cargar_colaboradores()
        self._cargar_proyectos()
        self._cargar_cargos()

        if self.participacion is not None:
            self._cargar_datos()
        elif self.id_colaborador_preseleccionado is not None:
            self._seleccionar_colaborador_predefinido()

        self.after(100, self._enfocar_primer_campo)
        self.after(120, self._centrar_ventana)

    # =====================================================
    # CREAR COMPONENTES
    # =====================================================

    def _crear_componentes(self):
        # El contenido es desplazable. Los botones permanecen siempre
        # visibles en un pie fijo, incluso en pantallas pequeñas.
        self.frame_principal = ctk.CTkScrollableFrame(
            self,
            fg_color=BLANCO,
            corner_radius=10,
        )
        self.frame_principal.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=20,
            pady=(20, 8),
        )

        self.lbl_titulo = ctk.CTkLabel(
            self.frame_principal,
            text=self.title(),
            font=FUENTE_TITULO_VISTA,
        )
        self.lbl_titulo.pack(pady=(18, 20))

        self._crear_combo_colaborador()
        self._crear_combo_proyecto()
        self._crear_combo_cargo()
        self._crear_campos_fechas()
        self._crear_campos_dias_turno()
        self._crear_campo_supervisor()
        self._crear_campo_observaciones()
        self._crear_campo_desempeno()
        self._crear_pie_acciones()

    def _crear_combo_colaborador(self):
        ctk.CTkLabel(
            self.frame_principal,
            text="Colaborador",
            font=FUENTE_TEXTO,
        ).pack(anchor="w", padx=25)

        self.cbo_colaborador = ctk.CTkComboBox(
            self.frame_principal,
            values=[],
            state="readonly",
        )
        self.cbo_colaborador.pack(
            fill="x",
            padx=25,
            pady=(5, 12),
        )

    def _crear_combo_proyecto(self):
        ctk.CTkLabel(
            self.frame_principal,
            text="Proyecto",
            font=FUENTE_TEXTO,
        ).pack(anchor="w", padx=25)

        self.cbo_proyecto = ctk.CTkComboBox(
            self.frame_principal,
            values=[],
            state="readonly",
        )
        self.cbo_proyecto.pack(
            fill="x",
            padx=25,
            pady=(5, 12),
        )

    def _crear_combo_cargo(self):
        ctk.CTkLabel(
            self.frame_principal,
            text="Cargo",
            font=FUENTE_TEXTO,
        ).pack(anchor="w", padx=25)

        self.cbo_cargo = ctk.CTkComboBox(
            self.frame_principal,
            values=[],
            state="readonly",
        )
        self.cbo_cargo.pack(
            fill="x",
            padx=25,
            pady=(5, 12),
        )

    def _crear_campos_fechas(self):
        self.frame_fechas = ctk.CTkFrame(
            self.frame_principal,
            fg_color="transparent",
        )
        self.frame_fechas.pack(
            fill="x",
            padx=25,
            pady=(0, 12),
        )

        self.frame_fecha_inicio = ctk.CTkFrame(
            self.frame_fechas,
            fg_color="transparent",
        )
        self.frame_fecha_inicio.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 6),
        )

        ctk.CTkLabel(
            self.frame_fecha_inicio,
            text=f"Fecha Inicio ({self.TEXTO_FORMATO_FECHA})",
            font=FUENTE_TEXTO,
        ).pack(anchor="w")

        self.txt_fecha_inicio = ctk.CTkEntry(
            self.frame_fecha_inicio,
            placeholder_text=self.TEXTO_FORMATO_FECHA,
        )
        self.txt_fecha_inicio.pack(
            fill="x",
            pady=(5, 0),
        )

        self.frame_fecha_fin = ctk.CTkFrame(
            self.frame_fechas,
            fg_color="transparent",
        )
        self.frame_fecha_fin.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(6, 0),
        )

        ctk.CTkLabel(
            self.frame_fecha_fin,
            text=f"Fecha Fin ({self.TEXTO_FORMATO_FECHA})",
            font=FUENTE_TEXTO,
        ).pack(anchor="w")

        self.txt_fecha_fin = ctk.CTkEntry(
            self.frame_fecha_fin,
            placeholder_text=self.TEXTO_FORMATO_FECHA,
        )
        self.txt_fecha_fin.pack(
            fill="x",
            pady=(5, 0),
        )

    def _crear_campos_dias_turno(self):
        self.frame_dias_turno = ctk.CTkFrame(
            self.frame_principal,
            fg_color="transparent",
        )
        self.frame_dias_turno.pack(
            fill="x",
            padx=25,
            pady=(0, 12),
        )

        self.frame_dias = ctk.CTkFrame(
            self.frame_dias_turno,
            fg_color="transparent",
        )
        self.frame_dias.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 6),
        )

        ctk.CTkLabel(
            self.frame_dias,
            text="Días trabajados",
            font=FUENTE_TEXTO,
        ).pack(anchor="w")

        self.txt_dias_trabajados = ctk.CTkEntry(
            self.frame_dias,
            placeholder_text="Ejemplo: 14",
        )
        self.txt_dias_trabajados.pack(
            fill="x",
            pady=(5, 0),
        )

        self.frame_turno = ctk.CTkFrame(
            self.frame_dias_turno,
            fg_color="transparent",
        )
        self.frame_turno.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(6, 0),
        )

        ctk.CTkLabel(
            self.frame_turno,
            text="Turno",
            font=FUENTE_TEXTO,
        ).pack(anchor="w")

        self.txt_turno = ctk.CTkEntry(
            self.frame_turno,
            placeholder_text="Ejemplo: Día / Noche",
        )
        self.txt_turno.pack(
            fill="x",
            pady=(5, 0),
        )

    def _crear_campo_supervisor(self):
        ctk.CTkLabel(
            self.frame_principal,
            text="Supervisor",
            font=FUENTE_TEXTO,
        ).pack(anchor="w", padx=25)

        self.txt_supervisor = ctk.CTkEntry(
            self.frame_principal,
            placeholder_text="Nombre del supervisor",
        )
        self.txt_supervisor.pack(
            fill="x",
            padx=25,
            pady=(5, 12),
        )

    def _crear_campo_observaciones(self):
        ctk.CTkLabel(
            self.frame_principal,
            text="Observaciones (opcional)",
            font=FUENTE_TEXTO,
        ).pack(anchor="w", padx=25)

        self.txt_observaciones = ctk.CTkTextbox(
            self.frame_principal,
            height=90,
        )
        self.txt_observaciones.pack(
            fill="x",
            padx=25,
            pady=(5, 12),
        )

    def _crear_campo_desempeno(self):
        ctk.CTkLabel(
            self.frame_principal,
            text="Desempeño (0 a 20)",
            font=FUENTE_TEXTO,
        ).pack(anchor="w", padx=25)

        self.txt_desempeno = ctk.CTkEntry(
            self.frame_principal,
            placeholder_text="Ejemplo: 18",
        )
        self.txt_desempeno.pack(
            fill="x",
            padx=25,
            pady=(5, 24),
        )

    def _crear_pie_acciones(self):
        self.frame_botones = ctk.CTkFrame(
            self,
            fg_color=BLANCO,
            corner_radius=10,
        )
        self.frame_botones.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=20,
            pady=(0, 20),
        )

        self.frame_botones.grid_columnconfigure(0, weight=1)

        self.btn_cancelar = ctk.CTkButton(
            self.frame_botones,
            text="Cancelar",
            width=150,
            command=self.cancelar,
        )
        self.btn_cancelar.grid(
            row=0,
            column=1,
            padx=(10, 8),
            pady=14,
        )

        texto_guardar = (
            "Guardar cambios"
            if self.participacion is not None
            else "Registrar experiencia"
        )

        self.btn_guardar = ctk.CTkButton(
            self.frame_botones,
            text=texto_guardar,
            width=170,
            fg_color=AZUL_PRINCIPAL,
            command=self.guardar,
        )
        self.btn_guardar.grid(
            row=0,
            column=2,
            padx=(8, 14),
            pady=14,
        )

    # =====================================================
    # CARGAR CATÁLOGOS
    # =====================================================

    def _cargar_colaboradores(self):
        try:
            # En la versión que soporta estados se solicitan activos.
            # Se mantiene compatibilidad con controladores anteriores.
            try:
                self.colaboradores = (
                    self.controlador_colaboradores.listar("ACTIVO")
                )
            except TypeError:
                self.colaboradores = (
                    self.controlador_colaboradores.listar()
                )

            # Si se edita una experiencia histórica de un colaborador
            # actualmente inactivo, se incorpora solo ese registro.
            if self.participacion is not None:
                id_actual = self.participacion[1]

                if not any(
                    fila[0] == id_actual
                    for fila in self.colaboradores
                ):
                    colaborador_actual = (
                        self.controlador_colaboradores.obtener_por_id(
                            id_actual
                        )
                    )

                    if colaborador_actual is not None:
                        self.colaboradores.append(colaborador_actual)

        except Exception as error:
            self.colaboradores = []
            messagebox.showerror(
                "Colaboradores",
                str(error),
                parent=self,
            )

        valores = [
            self._texto_colaborador(colaborador)
            for colaborador in self.colaboradores
        ]

        self.cbo_colaborador.configure(values=valores)

        if valores:
            self.cbo_colaborador.set(valores[0])
        else:
            self.cbo_colaborador.set("Sin colaboradores disponibles")

    def _seleccionar_colaborador_predefinido(self):
        """Selecciona automáticamente el colaborador recibido desde su ficha."""

        try:
            id_preseleccionado = int(self.id_colaborador_preseleccionado)
        except (TypeError, ValueError):
            return

        for colaborador in self.colaboradores:
            if colaborador[0] == id_preseleccionado:
                self.cbo_colaborador.set(
                    self._texto_colaborador(colaborador)
                )
                return


    def _cargar_proyectos(self):
        try:
            self.proyectos = self.controlador_proyectos.listar()
        except Exception as error:
            self.proyectos = []
            messagebox.showerror(
                "Proyectos",
                str(error),
                parent=self,
            )

        valores = [
            self._texto_proyecto(proyecto)
            for proyecto in self.proyectos
        ]

        self.cbo_proyecto.configure(values=valores)

        if valores:
            self.cbo_proyecto.set(valores[0])
        else:
            self.cbo_proyecto.set("Sin proyectos disponibles")

    def _cargar_cargos(self):
        try:
            self.cargos = self.controlador_cargos.listar()
        except Exception as error:
            self.cargos = []
            messagebox.showerror(
                "Cargos",
                str(error),
                parent=self,
            )

        valores = [
            self._texto_cargo(cargo)
            for cargo in self.cargos
            if len(cargo) > 3 and cargo[2]
        ]

        self.cbo_cargo.configure(values=valores)

        if valores:
            self.cbo_cargo.set(valores[0])
        else:
            self.cbo_cargo.set("Sin cargos disponibles")

    # =====================================================
    # TEXTOS DE CATÁLOGO
    # =====================================================

    def _texto_colaborador(self, colaborador):
        nombre_completo = " ".join(
            str(parte).strip()
            for parte in (
                colaborador[2],
                colaborador[3],
                colaborador[4],
            )
            if parte
        )

        return f"{colaborador[1]} - {nombre_completo}"

    def _texto_proyecto(self, proyecto):
        codigo = (
            proyecto[4]
            if len(proyecto) > 4 and proyecto[4]
            else "SIN CÓDIGO"
        )
        nombre = (
            proyecto[5]
            if len(proyecto) > 5 and proyecto[5]
            else ""
        )

        return f"{codigo} - {nombre}"

    def _texto_cargo(self, cargo):
        codigo = (
            cargo[2]
            if len(cargo) > 2 and cargo[2]
            else "SIN CÓDIGO"
        )
        nombre = (
            cargo[3]
            if len(cargo) > 3 and cargo[3]
            else ""
        )

        return f"{codigo} - {nombre}"

    # =====================================================
    # OBTENER IDS SELECCIONADOS
    # =====================================================

    def _obtener_id_colaborador(self):
        seleccion = self.cbo_colaborador.get()

        for colaborador in self.colaboradores:
            if self._texto_colaborador(colaborador) == seleccion:
                return colaborador[0]

        return None

    def _obtener_id_proyecto(self):
        seleccion = self.cbo_proyecto.get()

        for proyecto in self.proyectos:
            if self._texto_proyecto(proyecto) == seleccion:
                return proyecto[0]

        return None

    def _obtener_id_cargo(self):
        seleccion = self.cbo_cargo.get()

        for cargo in self.cargos:
            if self._texto_cargo(cargo) == seleccion:
                return cargo[0]

        return None

    # =====================================================
    # CARGAR DATOS EN EDICIÓN
    # =====================================================

    def _cargar_datos(self):
        if self.participacion is None:
            return

        id_colaborador = self.participacion[1]

        for colaborador in self.colaboradores:
            if colaborador[0] == id_colaborador:
                self.cbo_colaborador.set(
                    self._texto_colaborador(colaborador)
                )
                break

        id_proyecto = self.participacion[2]

        for proyecto in self.proyectos:
            if proyecto[0] == id_proyecto:
                self.cbo_proyecto.set(
                    self._texto_proyecto(proyecto)
                )
                break

        id_cargo = self.participacion[3]

        for cargo in self.cargos:
            if cargo[0] == id_cargo:
                self.cbo_cargo.set(
                    self._texto_cargo(cargo)
                )
                break

        self._establecer_entry(
            self.txt_fecha_inicio,
            self.participacion[4],
        )
        self._establecer_entry(
            self.txt_fecha_fin,
            self.participacion[5],
        )
        self._establecer_entry(
            self.txt_dias_trabajados,
            self.participacion[6],
        )
        self._establecer_entry(
            self.txt_turno,
            self.participacion[7],
        )
        self._establecer_entry(
            self.txt_supervisor,
            self.participacion[8],
        )

        self.txt_observaciones.delete("1.0", "end")
        self.txt_observaciones.insert(
            "1.0",
            self.participacion[9] or "",
        )

        self._establecer_entry(
            self.txt_desempeno,
            self.participacion[10],
        )

    def _establecer_entry(self, control, valor):
        control.delete(0, "end")
        control.insert(
            0,
            "" if valor is None else str(valor),
        )

    # =====================================================
    # VALIDACIONES
    # =====================================================

    def _convertir_fecha(self, valor, nombre_campo):
        valor = str(valor or "").strip()

        if not valor:
            raise ValueError(f"{nombre_campo} es obligatoria.")

        try:
            return datetime.strptime(
                valor,
                self.FORMATO_FECHA,
            )
        except ValueError as error:
            raise ValueError(
                f"{nombre_campo} debe tener el formato "
                f"{self.TEXTO_FORMATO_FECHA}."
            ) from error

    def _validar(self):
        if self._obtener_id_colaborador() is None:
            raise ValueError("Seleccione un colaborador.")

        if self._obtener_id_proyecto() is None:
            raise ValueError("Seleccione un proyecto.")

        if self._obtener_id_cargo() is None:
            raise ValueError("Seleccione un cargo.")

        fecha_inicio = self._convertir_fecha(
            self.txt_fecha_inicio.get(),
            "La fecha de inicio",
        )
        fecha_fin = self._convertir_fecha(
            self.txt_fecha_fin.get(),
            "La fecha fin",
        )

        if fecha_inicio > fecha_fin:
            raise ValueError(
                "La fecha de inicio no puede ser posterior "
                "a la fecha fin."
            )

        dias_texto = self.txt_dias_trabajados.get().strip()

        try:
            dias_trabajados = int(dias_texto)
        except ValueError as error:
            raise ValueError(
                "Los días trabajados deben ser un número entero."
            ) from error

        if dias_trabajados <= 0:
            raise ValueError(
                "Los días trabajados deben ser mayores que cero."
            )

        turno = self.txt_turno.get().strip()

        if not turno:
            raise ValueError("Ingrese el turno.")

        supervisor = self.txt_supervisor.get().strip()

        if not supervisor:
            raise ValueError("Ingrese el supervisor.")

        desempeno_texto = self.txt_desempeno.get().strip()

        try:
            desempeno = float(desempeno_texto)
        except ValueError as error:
            raise ValueError(
                "El desempeño debe ser un número entre 0 y 20."
            ) from error

        if desempeno < 0 or desempeno > 20:
            raise ValueError(
                "El desempeño debe estar entre 0 y 20."
            )

        return {
            "fecha_inicio": fecha_inicio.strftime(
                self.FORMATO_FECHA
            ),
            "fecha_fin": fecha_fin.strftime(
                self.FORMATO_FECHA
            ),
            "dias_trabajados": dias_trabajados,
            "turno": turno,
            "supervisor": supervisor,
            "desempeno": desempeno,
        }

    # =====================================================
    # GUARDAR
    # =====================================================

    def guardar(self):
        if self._guardando:
            return

        try:
            datos_validados = self._validar()

            id_colaborador = self._obtener_id_colaborador()
            id_proyecto = self._obtener_id_proyecto()
            id_cargo = self._obtener_id_cargo()

            observaciones = (
                self.txt_observaciones
                .get("1.0", "end")
                .strip()
            )

            self._guardando = True
            self.btn_guardar.configure(
                state="disabled",
                text="Guardando...",
            )

            if self.participacion is None:
                self.controlador.registrar(
                    id_colaborador,
                    id_proyecto,
                    id_cargo,
                    datos_validados["fecha_inicio"],
                    datos_validados["fecha_fin"],
                    datos_validados["dias_trabajados"],
                    datos_validados["turno"],
                    datos_validados["supervisor"],
                    observaciones,
                    datos_validados["desempeno"],
                )
                mensaje = (
                    "Experiencia registrada correctamente."
                )
            else:
                self.controlador.actualizar(
                    self.participacion[0],
                    id_colaborador,
                    id_proyecto,
                    id_cargo,
                    datos_validados["fecha_inicio"],
                    datos_validados["fecha_fin"],
                    datos_validados["dias_trabajados"],
                    datos_validados["turno"],
                    datos_validados["supervisor"],
                    observaciones,
                    datos_validados["desempeno"],
                )
                mensaje = (
                    "Experiencia actualizada correctamente."
                )

            messagebox.showinfo(
                "Experiencias",
                mensaje,
                parent=self,
            )

            if callable(self.al_guardar):
                self.al_guardar()

            self.destroy()

        except ValueError as error:
            messagebox.showwarning(
                "Validación",
                str(error),
                parent=self,
            )
            self._restaurar_boton_guardar()

        except Exception as error:
            messagebox.showerror(
                "Error",
                str(error),
                parent=self,
            )
            self._restaurar_boton_guardar()

    def _restaurar_boton_guardar(self):
        self._guardando = False

        if not self.winfo_exists():
            return

        texto = (
            "Guardar cambios"
            if self.participacion is not None
            else "Registrar experiencia"
        )

        self.btn_guardar.configure(
            state="normal",
            text=texto,
        )

    # =====================================================
    # UTILIDADES DE VENTANA
    # =====================================================

    def _enfocar_primer_campo(self):
        try:
            self.cbo_colaborador.focus_set()
        except Exception:
            pass

    def _centrar_ventana(self):
        try:
            self.update_idletasks()

            ancho = self.winfo_width()
            alto = self.winfo_height()

            x = max(
                0,
                (self.winfo_screenwidth() - ancho) // 2,
            )
            y = max(
                0,
                (self.winfo_screenheight() - alto) // 2,
            )

            self.geometry(f"{ancho}x{alto}+{x}+{y}")

        except Exception:
            pass

    def cancelar(self):
        self.destroy()

    def cerrar(self):
        self.destroy()

    def destroy(self):
        try:
            self.grab_release()
        except Exception:
            pass

        super().destroy()
