import sqlite3
import customtkinter as ctk
from tkinter import messagebox

from assets.colores import BLANCO, FONDO_GENERAL, AZUL_PRINCIPAL
from assets.estilos import FUENTE_TITULO_VISTA, FUENTE_TEXTO


class ActividadTecnicaForm(ctk.CTkToplevel):
    def __init__(self, master, controlador, actividad=None, al_guardar=None):
        super().__init__(master)
        self.controlador = controlador
        self.actividad = actividad
        self.al_guardar = al_guardar
        self._guardando = False

        self.title("Editar actividad técnica" if actividad else "Registrar actividad técnica")
        self.geometry("720x650")
        self.minsize(650, 580)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.cancelar)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._crear_interfaz()
        if actividad:
            self._cargar_datos()
        self.after(100, self._centrar)

    def _crear_interfaz(self):
        contenido = ctk.CTkScrollableFrame(
            self, fg_color=BLANCO, corner_radius=10
        )
        contenido.grid(row=0, column=0, sticky="nsew", padx=20, pady=(20, 8))
        contenido.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            contenido,
            text="Editar actividad técnica" if self.actividad else "Registrar actividad técnica",
            font=FUENTE_TITULO_VISTA,
        ).grid(row=0, column=0, sticky="ew", padx=25, pady=(18, 22))

        self.txt_codigo = self._campo(contenido, 1, "Código", "Ejemplo: CAM-LINERS")
        self.txt_nombre = self._campo(
            contenido, 2, "Actividad técnica", "Ejemplo: Cambio de revestimientos"
        )
        self.txt_tipo = self._campo(
            contenido, 3, "Tipo de actividad", "Ejemplo: Mantenimiento mecánico"
        )

        ctk.CTkLabel(contenido, text="Criticidad", font=FUENTE_TEXTO).grid(
            row=4, column=0, sticky="w", padx=25, pady=(8, 4)
        )
        self.cbo_criticidad = ctk.CTkComboBox(
            contenido,
            values=["ALTA", "MEDIA", "BAJA", "NO APLICA"],
            state="readonly",
        )
        self.cbo_criticidad.grid(row=5, column=0, sticky="ew", padx=25, pady=(0, 12))
        self.cbo_criticidad.set("NO APLICA")

        ctk.CTkLabel(contenido, text="Descripción", font=FUENTE_TEXTO).grid(
            row=6, column=0, sticky="w", padx=25, pady=(8, 4)
        )
        self.txt_descripcion = ctk.CTkTextbox(contenido, height=120)
        self.txt_descripcion.grid(row=7, column=0, sticky="ew", padx=25, pady=(0, 12))

        ctk.CTkLabel(contenido, text="Estado", font=FUENTE_TEXTO).grid(
            row=8, column=0, sticky="w", padx=25, pady=(8, 4)
        )
        self.cbo_estado = ctk.CTkComboBox(
            contenido, values=["ACTIVO", "INACTIVO"], state="readonly"
        )
        self.cbo_estado.grid(row=9, column=0, sticky="ew", padx=25, pady=(0, 24))
        self.cbo_estado.set("ACTIVO")

        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 18))
        pie.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            pie, text="Cancelar", fg_color="#607D8B", command=self.cancelar
        ).grid(row=0, column=0, padx=(0, 8), sticky="ew")
        ctk.CTkButton(
            pie,
            text="Guardar cambios" if self.actividad else "Registrar actividad",
            fg_color=AZUL_PRINCIPAL,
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

    def _cargar_datos(self):
        # id, código, nombre, tipo, criticidad, descripción, estado, fecha
        self._poner(self.txt_codigo, self.actividad[1])
        self._poner(self.txt_nombre, self.actividad[2])
        self._poner(self.txt_tipo, self.actividad[3])
        self.cbo_criticidad.set(self.actividad[4] or "NO APLICA")
        self.txt_descripcion.insert("1.0", self.actividad[5] or "")
        self.cbo_estado.set(self.actividad[6] or "ACTIVO")

    @staticmethod
    def _poner(entrada, valor):
        entrada.delete(0, "end")
        entrada.insert(0, valor or "")

    def guardar(self):
        if self._guardando:
            return
        self._guardando = True
        datos = dict(
            codigo=self.txt_codigo.get(),
            nombre=self.txt_nombre.get(),
            tipo_actividad=self.txt_tipo.get(),
            criticidad=self.cbo_criticidad.get(),
            descripcion=self.txt_descripcion.get("1.0", "end").strip(),
            estado=self.cbo_estado.get(),
        )
        try:
            if self.actividad:
                self.controlador.actualizar_actividad(self.actividad[0], **datos)
                mensaje = "Actividad técnica actualizada correctamente."
            else:
                self.controlador.registrar_actividad(**datos)
                mensaje = "Actividad técnica registrada correctamente."
            messagebox.showinfo("Catálogo técnico", mensaje, parent=self)
            if callable(self.al_guardar):
                self.al_guardar()
            self.destroy()
        except sqlite3.IntegrityError as error:
            texto = str(error).lower()
            if "codigo" in texto:
                mensaje = "Ya existe una actividad con ese código."
            elif "nombre" in texto:
                mensaje = "Ya existe una actividad con ese nombre."
            else:
                mensaje = f"No se pudo guardar por una restricción de datos.\n\n{error}"
            messagebox.showwarning("Validación", mensaje, parent=self)
        except ValueError as error:
            messagebox.showwarning("Validación", str(error), parent=self)
        except Exception as error:
            messagebox.showerror("Catálogo técnico", str(error), parent=self)
        finally:
            self._guardando = False

    def cancelar(self):
        if self.winfo_exists():
            self.destroy()

    def _centrar(self):
        try:
            self.update_idletasks()
            ancho, alto = self.winfo_width(), self.winfo_height()
            x = max((self.winfo_screenwidth() - ancho) // 2, 0)
            y = max((self.winfo_screenheight() - alto) // 2, 0)
            self.geometry(f"+{x}+{y}")
        except Exception:
            pass
