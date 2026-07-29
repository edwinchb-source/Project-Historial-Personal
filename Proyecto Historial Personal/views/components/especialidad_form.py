import customtkinter as ctk
from tkinter import messagebox

from controllers.especialidades import ControllerEspecialidades
from assets.colores import FONDO_GENERAL, BLANCO, AZUL_PRINCIPAL, AZUL_SECUNDARIO
from assets.estilos import FUENTE_TITULO_VISTA, FUENTE_TEXTO


class EspecialidadForm(ctk.CTkToplevel):
    """Formulario modal para registrar y editar especialidades."""

    def __init__(self, master, controlador=None, especialidad=None, al_guardar=None):
        super().__init__(master)

        self.controlador = controlador or ControllerEspecialidades()
        self.especialidad = especialidad
        self.al_guardar = al_guardar

        self.title("Editar Especialidad" if especialidad else "Registrar Especialidad")
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.cancelar)

        self._configurar_ventana(620, 660)
        self._crear_componentes()

        if self.especialidad is not None:
            self._cargar_datos()

        self.after(100, self.txt_codigo.focus_set)

    def _configurar_ventana(self, ancho, alto):
        pantalla_ancho = self.winfo_screenwidth()
        pantalla_alto = self.winfo_screenheight()
        ancho = min(ancho, max(520, pantalla_ancho - 80))
        alto = min(alto, max(560, pantalla_alto - 120))
        x = max((pantalla_ancho - ancho) // 2, 0)
        y = max((pantalla_alto - alto) // 2 - 10, 0)
        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.minsize(520, 560)
        self.resizable(True, True)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def _crear_componentes(self):
        self.frame_principal = ctk.CTkFrame(self, fg_color=BLANCO, corner_radius=12)
        self.frame_principal.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        self.frame_principal.grid_columnconfigure(0, weight=1)
        self.frame_principal.grid_rowconfigure(1, weight=1)

        self.lbl_titulo = ctk.CTkLabel(
            self.frame_principal,
            text=self.title(),
            font=FUENTE_TITULO_VISTA,
        )
        self.lbl_titulo.grid(row=0, column=0, pady=(20, 12))

        self.frame_campos = ctk.CTkScrollableFrame(
            self.frame_principal,
            fg_color="transparent",
            corner_radius=0,
        )
        self.frame_campos.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 8))
        self.frame_campos.grid_columnconfigure(0, weight=1)

        fila = 0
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
        ctk.CTkLabel(self.frame_campos, text="Descripción", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.txt_descripcion = ctk.CTkTextbox(self.frame_campos, height=110)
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
            text="Guardar cambios" if self.especialidad else "Registrar",
            width=170,
            fg_color=AZUL_PRINCIPAL,
            command=self.guardar,
        )
        self.btn_guardar.grid(row=0, column=1, padx=(8, 0), sticky="w")

    def _cargar_datos(self):
        self.txt_codigo.insert(0, self.especialidad[1] or "")
        self.txt_nombre.insert(0, self.especialidad[2] or "")
        self.txt_descripcion.insert("1.0", self.especialidad[3] or "")
        self.cbo_estado.set(self.especialidad[4] or "ACTIVO")

    def _validar(self):
        codigo = self.txt_codigo.get().strip().upper()
        nombre = self.txt_nombre.get().strip()
        descripcion = self.txt_descripcion.get("1.0", "end").strip()
        estado = self.cbo_estado.get().strip().upper()

        if not codigo:
            self.txt_codigo.focus_set()
            raise ValueError("Debe ingresar el código.")
        if not nombre:
            self.txt_nombre.focus_set()
            raise ValueError("Debe ingresar el nombre.")

        existente = self.controlador.obtener_por_codigo(codigo)
        if existente is not None and (
            self.especialidad is None or existente[0] != self.especialidad[0]
        ):
            self.txt_codigo.focus_set()
            raise ValueError("Ya existe una especialidad con ese código.")

        return codigo, nombre, descripcion, estado

    def guardar(self):
        try:
            codigo, nombre, descripcion, estado = self._validar()
            self.btn_guardar.configure(state="disabled", text="Guardando...")
            self.update_idletasks()

            if self.especialidad is None:
                self.controlador.registrar(codigo, nombre, descripcion)
                mensaje = "Especialidad registrada correctamente."
            else:
                self.controlador.actualizar(
                    self.especialidad[0], codigo, nombre, descripcion, estado
                )
                mensaje = "Especialidad actualizada correctamente."

            if callable(self.al_guardar):
                self.al_guardar()

            messagebox.showinfo("Especialidades", mensaje, parent=self)
            self.destroy()

        except ValueError as error:
            self.btn_guardar.configure(
                state="normal",
                text="Guardar cambios" if self.especialidad else "Registrar",
            )
            messagebox.showwarning("Validación", str(error), parent=self)
        except Exception as error:
            self.btn_guardar.configure(
                state="normal",
                text="Guardar cambios" if self.especialidad else "Registrar",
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
