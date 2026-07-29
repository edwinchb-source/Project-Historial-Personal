import customtkinter as ctk
from tkinter import messagebox

from controllers.cargos import ControllerCargos
from controllers.especialidades import ControllerEspecialidades
from assets.colores import FONDO_GENERAL, BLANCO, AZUL_PRINCIPAL, AZUL_SECUNDARIO
from assets.estilos import FUENTE_TITULO_VISTA, FUENTE_TEXTO


class CargoForm(ctk.CTkToplevel):
    """Formulario modal para registrar y editar cargos."""

    def __init__(self, master, controlador=None, cargo=None, al_guardar=None):
        super().__init__(master)

        self.controlador = controlador or ControllerCargos()
        self.controlador_especialidades = ControllerEspecialidades()
        self.cargo = cargo
        self.al_guardar = al_guardar
        self.especialidades = []

        self.title("Editar Cargo" if cargo else "Registrar Cargo")
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.cancelar)

        self._configurar_ventana(760, 780)
        self._crear_componentes()
        self._cargar_especialidades()

        if self.cargo is not None:
            self._cargar_datos()

        self.after(100, self.cbo_especialidad.focus_set)

    def _configurar_ventana(self, ancho, alto):
        pantalla_ancho = self.winfo_screenwidth()
        pantalla_alto = self.winfo_screenheight()
        ancho = min(ancho, max(560, pantalla_ancho - 80))
        alto = min(alto, max(620, pantalla_alto - 120))
        x = max((pantalla_ancho - ancho) // 2, 0)
        y = max((pantalla_alto - alto) // 2 - 10, 0)
        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.minsize(560, 620)
        self.resizable(True, True)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def _crear_componentes(self):
        self.frame_principal = ctk.CTkFrame(self, fg_color=BLANCO, corner_radius=12)
        self.frame_principal.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        self.frame_principal.grid_columnconfigure(0, weight=1)
        self.frame_principal.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self.frame_principal,
            text=self.title(),
            font=FUENTE_TITULO_VISTA,
        ).grid(row=0, column=0, pady=(20, 12))

        self.frame_campos = ctk.CTkScrollableFrame(
            self.frame_principal,
            fg_color="transparent",
            corner_radius=0,
        )
        self.frame_campos.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 8))
        self.frame_campos.grid_columnconfigure(0, weight=1)

        fila = 0
        ctk.CTkLabel(self.frame_campos, text="Especialidad", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.cbo_especialidad = ctk.CTkComboBox(
            self.frame_campos, values=[], state="readonly", height=38
        )
        self.cbo_especialidad.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 10))

        fila += 1
        ctk.CTkLabel(self.frame_campos, text="Código", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.txt_codigo = ctk.CTkEntry(self.frame_campos, height=38)
        self.txt_codigo.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 10))

        fila += 1
        ctk.CTkLabel(self.frame_campos, text="Nombre", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.txt_nombre = ctk.CTkEntry(self.frame_campos, height=38)
        self.txt_nombre.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 10))

        fila += 1
        ctk.CTkLabel(self.frame_campos, text="Categoría", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.txt_categoria = ctk.CTkEntry(self.frame_campos, height=38)
        self.txt_categoria.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 10))

        fila += 1
        ctk.CTkLabel(self.frame_campos, text="Descripción", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.txt_descripcion = ctk.CTkTextbox(self.frame_campos, height=120)
        self.txt_descripcion.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 10))

        fila += 1
        ctk.CTkLabel(self.frame_campos, text="Estado", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.cbo_estado = ctk.CTkComboBox(
            self.frame_campos,
            values=["ACTIVO", "INACTIVO"],
            state="readonly",
            height=38,
        )
        self.cbo_estado.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 12))
        self.cbo_estado.set("ACTIVO")

        self.frame_botones = ctk.CTkFrame(self.frame_principal, fg_color="transparent")
        self.frame_botones.grid(row=2, column=0, sticky="ew", padx=24, pady=(8, 20))
        self.frame_botones.grid_columnconfigure((0, 1), weight=1)

        self.btn_cancelar = ctk.CTkButton(
            self.frame_botones,
            text="Cancelar",
            width=150,
            fg_color=AZUL_SECUNDARIO,
            command=self.cancelar,
        )
        self.btn_cancelar.grid(row=0, column=0, padx=(0, 8), sticky="e")

        self.btn_guardar = ctk.CTkButton(
            self.frame_botones,
            text="Guardar cambios" if self.cargo else "Registrar",
            width=170,
            fg_color=AZUL_PRINCIPAL,
            command=self.guardar,
        )
        self.btn_guardar.grid(row=0, column=1, padx=(8, 0), sticky="w")

    def _cargar_especialidades(self):
        try:
            self.especialidades = self.controlador_especialidades.listar()
            valores = [e[2] for e in self.especialidades]
            self.cbo_especialidad.configure(values=valores)
            if valores:
                self.cbo_especialidad.set(valores[0])
        except Exception as error:
            self.especialidades = []
            messagebox.showerror("Especialidades", str(error), parent=self)

    def _cargar_datos(self):
        id_especialidad = self.cargo[1]
        for especialidad in self.especialidades:
            if especialidad[0] == id_especialidad:
                self.cbo_especialidad.set(especialidad[2])
                break
        self.txt_codigo.insert(0, self.cargo[2] or "")
        self.txt_nombre.insert(0, self.cargo[3] or "")
        self.txt_categoria.insert(0, self.cargo[4] or "")
        self.txt_descripcion.insert("1.0", self.cargo[5] or "")
        self.cbo_estado.set(self.cargo[6] or "ACTIVO")

    def _obtener_id_especialidad(self):
        seleccion = self.cbo_especialidad.get()
        for especialidad in self.especialidades:
            if especialidad[2] == seleccion:
                return especialidad[0]
        return None

    def _validar(self):
        id_especialidad = self._obtener_id_especialidad()
        codigo = self.txt_codigo.get().strip().upper()
        nombre = self.txt_nombre.get().strip()
        categoria = self.txt_categoria.get().strip()
        descripcion = self.txt_descripcion.get("1.0", "end").strip()
        estado = self.cbo_estado.get().strip().upper()

        if id_especialidad is None:
            raise ValueError("Debe seleccionar una especialidad.")
        if not codigo:
            self.txt_codigo.focus_set()
            raise ValueError("Debe ingresar el código.")
        if not nombre:
            self.txt_nombre.focus_set()
            raise ValueError("Debe ingresar el nombre.")
        if not categoria:
            self.txt_categoria.focus_set()
            raise ValueError("Debe ingresar la categoría.")

        existente = self.controlador.obtener_por_codigo(codigo)
        if existente is not None and (
            self.cargo is None or existente[0] != self.cargo[0]
        ):
            self.txt_codigo.focus_set()
            raise ValueError("Ya existe un cargo con ese código.")

        return {
            "id_especialidad": id_especialidad,
            "codigo": codigo,
            "nombre": nombre,
            "categoria": categoria,
            "descripcion": descripcion,
            "estado": estado,
        }

    def guardar(self):
        try:
            datos = self._validar()
            self.btn_guardar.configure(state="disabled", text="Guardando...")
            self.update_idletasks()

            if self.cargo is None:
                self.controlador.registrar(**datos)
                mensaje = "Cargo registrado correctamente."
            else:
                self.controlador.actualizar(self.cargo[0], **datos)
                mensaje = "Cargo actualizado correctamente."

            if callable(self.al_guardar):
                self.al_guardar()

            messagebox.showinfo("Cargos", mensaje, parent=self)
            self.destroy()

        except ValueError as error:
            self.btn_guardar.configure(
                state="normal", text="Guardar cambios" if self.cargo else "Registrar"
            )
            messagebox.showwarning("Validación", str(error), parent=self)
        except Exception as error:
            self.btn_guardar.configure(
                state="normal", text="Guardar cambios" if self.cargo else "Registrar"
            )
            messagebox.showerror("Error", str(error), parent=self)

    def cancelar(self):
        self.destroy()

    def destroy(self):
        try:
            self.grab_release()
        except Exception:
            pass
        super().destroy()
