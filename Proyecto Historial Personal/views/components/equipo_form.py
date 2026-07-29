import sqlite3
import customtkinter as ctk
from tkinter import messagebox

from assets.colores import BLANCO, FONDO_GENERAL, AZUL_PRINCIPAL
from assets.estilos import FUENTE_TITULO_VISTA, FUENTE_TEXTO


class EquipoForm(ctk.CTkToplevel):
    def __init__(self, master, controlador, equipo=None, al_guardar=None):
        super().__init__(master)
        self.controlador = controlador
        self.equipo = equipo
        self.al_guardar = al_guardar
        self._guardando = False

        self.title("Editar equipo" if equipo else "Registrar equipo")
        self.geometry("720x700")
        self.minsize(650, 620)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.cancelar)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._crear_interfaz()
        if equipo:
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
            text="Editar equipo" if self.equipo else "Registrar equipo",
            font=FUENTE_TITULO_VISTA,
        ).grid(row=0, column=0, sticky="ew", padx=25, pady=(18, 22))

        self.txt_codigo = self._campo(contenido, 1, "Código", "Ejemplo: MOL-SAG-01")
        self.txt_nombre = self._campo(contenido, 2, "Nombre del equipo", "Ejemplo: Molino SAG 01")
        self.txt_tipo = self._campo(contenido, 3, "Tipo de equipo", "Ejemplo: Molino SAG")
        self.txt_fabricante = self._campo(contenido, 4, "Fabricante", "Ejemplo: Metso")
        self.txt_modelo = self._campo(contenido, 5, "Modelo", "Ejemplo: 36 x 17")

        ctk.CTkLabel(contenido, text="Descripción", font=FUENTE_TEXTO).grid(
            row=6, column=0, sticky="w", padx=25, pady=(8, 4)
        )
        self.txt_descripcion = ctk.CTkTextbox(contenido, height=110)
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
            text="Guardar cambios" if self.equipo else "Registrar equipo",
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
        # id, código, nombre, tipo, fabricante, modelo, descripción, estado, fecha
        self._poner(self.txt_codigo, self.equipo[1])
        self._poner(self.txt_nombre, self.equipo[2])
        self._poner(self.txt_tipo, self.equipo[3])
        self._poner(self.txt_fabricante, self.equipo[4])
        self._poner(self.txt_modelo, self.equipo[5])
        self.txt_descripcion.insert("1.0", self.equipo[6] or "")
        self.cbo_estado.set(self.equipo[7] or "ACTIVO")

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
            tipo_equipo=self.txt_tipo.get(),
            fabricante=self.txt_fabricante.get(),
            modelo=self.txt_modelo.get(),
            descripcion=self.txt_descripcion.get("1.0", "end").strip(),
            estado=self.cbo_estado.get(),
        )
        try:
            if self.equipo:
                self.controlador.actualizar_equipo(self.equipo[0], **datos)
                mensaje = "Equipo actualizado correctamente."
            else:
                self.controlador.registrar_equipo(**datos)
                mensaje = "Equipo registrado correctamente."
            messagebox.showinfo("Catálogo técnico", mensaje, parent=self)
            if callable(self.al_guardar):
                self.al_guardar()
            self.destroy()
        except sqlite3.IntegrityError as error:
            texto = str(error).lower()
            if "codigo" in texto:
                mensaje = "Ya existe un equipo con ese código."
            elif "nombre" in texto:
                mensaje = "Ya existe un equipo con ese nombre."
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
