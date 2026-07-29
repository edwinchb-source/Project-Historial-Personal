from datetime import datetime
import customtkinter as ctk
from tkinter import messagebox

from controllers.proyectos import ControllerProyectos
from controllers.contratos import ControllerContratos
from controllers.unidad_minera import ControllerUnidadMinera
from assets.colores import FONDO_GENERAL, BLANCO, AZUL_PRINCIPAL, AZUL_SECUNDARIO
from assets.estilos import FUENTE_TITULO_VISTA, FUENTE_TEXTO


class ProyectoForm(ctk.CTkToplevel):
    """Formulario modal para registrar y editar proyectos."""

    ESTADOS = ["PLANIFICADO", "EN_EJECUCION", "FINALIZADO", "CANCELADO"]
    FORMATO_FECHA = "%Y-%m-%d"

    def __init__(self, master, controlador=None, proyecto=None, al_guardar=None):
        super().__init__(master)

        self.controlador = controlador or ControllerProyectos()
        self.controlador_contratos = ControllerContratos()
        self.controlador_unidades = ControllerUnidadMinera()
        self.proyecto = proyecto
        self.al_guardar = al_guardar
        self.contratos = []
        self.unidades = []

        self.title("Editar Proyecto" if proyecto else "Registrar Proyecto")
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.cancelar)

        self._configurar_ventana(720, 780)
        self._crear_componentes()
        self._cargar_contratos()
        self._cargar_unidades()

        if self.proyecto is not None:
            self._cargar_datos()

        self.after(100, self.cbo_contrato.focus_set)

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
            self.frame_principal, text=self.title(), font=FUENTE_TITULO_VISTA
        ).grid(row=0, column=0, pady=(20, 12))

        self.frame_campos = ctk.CTkScrollableFrame(
            self.frame_principal, fg_color="transparent", corner_radius=0
        )
        self.frame_campos.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 8))
        self.frame_campos.grid_columnconfigure(0, weight=1)

        fila = 0
        ctk.CTkLabel(self.frame_campos, text="Contrato", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.cbo_contrato = ctk.CTkComboBox(
            self.frame_campos, values=[], state="readonly", height=38
        )
        self.cbo_contrato.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 10))

        fila += 1
        ctk.CTkLabel(self.frame_campos, text="Unidad Minera", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.cbo_unidad = ctk.CTkComboBox(
            self.frame_campos, values=[], state="readonly", height=38
        )
        self.cbo_unidad.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 10))

        for etiqueta, atributo in [
            ("Código", "txt_codigo"),
            ("Nombre del proyecto", "txt_nombre"),
            ("Fecha Inicio (AAAA-MM-DD)", "txt_fecha_inicio"),
            ("Fecha Fin (AAAA-MM-DD) — opcional", "txt_fecha_fin"),
        ]:
            fila += 1
            ctk.CTkLabel(self.frame_campos, text=etiqueta, font=FUENTE_TEXTO).grid(
                row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
            )
            fila += 1
            entry = ctk.CTkEntry(self.frame_campos, height=38)
            entry.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 10))
            setattr(self, atributo, entry)

        fila += 1
        ctk.CTkLabel(self.frame_campos, text="Estado", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.cbo_estado = ctk.CTkComboBox(
            self.frame_campos, values=self.ESTADOS, state="readonly", height=38
        )
        self.cbo_estado.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 12))
        self.cbo_estado.set(self.ESTADOS[0])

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
            text="Guardar cambios" if self.proyecto else "Registrar",
            width=170,
            fg_color=AZUL_PRINCIPAL,
            command=self.guardar,
        )
        self.btn_guardar.grid(row=0, column=1, padx=(8, 0), sticky="w")

    def _cargar_contratos(self):
        try:
            self.contratos = self.controlador_contratos.listar()
            valores = [f"{c[2]} - {c[3]}" for c in self.contratos]
            self.cbo_contrato.configure(values=valores)
            if valores:
                self.cbo_contrato.set(valores[0])
        except Exception as error:
            self.contratos = []
            messagebox.showerror("Contratos", str(error), parent=self)

    def _cargar_unidades(self):
        try:
            self.unidades = self.controlador_unidades.listar()
            valores = [f"{u[2]} - {u[3]}" for u in self.unidades]
            self.cbo_unidad.configure(values=valores)
            if valores:
                self.cbo_unidad.set(valores[0])
        except Exception as error:
            self.unidades = []
            messagebox.showerror("Unidades mineras", str(error), parent=self)

    def _obtener_id_contrato(self):
        seleccion = self.cbo_contrato.get()
        for contrato in self.contratos:
            if f"{contrato[2]} - {contrato[3]}" == seleccion:
                return contrato[0]
        return None

    def _obtener_id_unidad(self):
        seleccion = self.cbo_unidad.get()
        for unidad in self.unidades:
            if f"{unidad[2]} - {unidad[3]}" == seleccion:
                return unidad[0]
        return None

    def _cargar_datos(self):
        id_contrato = self.proyecto[1]
        id_unidad = self.proyecto[2]
        for contrato in self.contratos:
            if contrato[0] == id_contrato:
                self.cbo_contrato.set(f"{contrato[2]} - {contrato[3]}")
                break
        for unidad in self.unidades:
            if unidad[0] == id_unidad:
                self.cbo_unidad.set(f"{unidad[2]} - {unidad[3]}")
                break
        self.txt_codigo.insert(0, self.proyecto[3] or "")
        self.txt_nombre.insert(0, self.proyecto[4] or "")
        self.txt_fecha_inicio.insert(0, self.proyecto[5] or "")
        self.txt_fecha_fin.insert(0, self.proyecto[6] or "")
        estado = self.proyecto[7]
        self.cbo_estado.set(estado if estado in self.ESTADOS else self.ESTADOS[0])

    def _fecha(self, valor, nombre):
        try:
            return datetime.strptime(valor, self.FORMATO_FECHA)
        except ValueError as exc:
            raise ValueError(f"{nombre} debe tener el formato AAAA-MM-DD.") from exc

    def _validar(self):
        id_contrato = self._obtener_id_contrato()
        id_unidad = self._obtener_id_unidad()
        codigo = self.txt_codigo.get().strip().upper()
        nombre = self.txt_nombre.get().strip()
        fecha_inicio = self.txt_fecha_inicio.get().strip()
        fecha_fin = self.txt_fecha_fin.get().strip()
        estado = self.cbo_estado.get().strip()

        if id_contrato is None:
            raise ValueError("Debe seleccionar un contrato.")
        if id_unidad is None:
            raise ValueError("Debe seleccionar una unidad minera.")
        if not codigo:
            self.txt_codigo.focus_set()
            raise ValueError("Debe ingresar el código del proyecto.")
        if not nombre:
            self.txt_nombre.focus_set()
            raise ValueError("Debe ingresar el nombre del proyecto.")
        if not fecha_inicio:
            self.txt_fecha_inicio.focus_set()
            raise ValueError("Debe ingresar la fecha de inicio.")

        inicio = self._fecha(fecha_inicio, "La fecha de inicio")
        if fecha_fin:
            fin = self._fecha(fecha_fin, "La fecha de fin")
            if fin < inicio:
                self.txt_fecha_fin.focus_set()
                raise ValueError("La fecha de fin no puede ser menor que la fecha de inicio.")

        return id_contrato, id_unidad, codigo, nombre, fecha_inicio, fecha_fin or None, estado

    def guardar(self):
        try:
            datos = self._validar()
            self.btn_guardar.configure(state="disabled", text="Guardando...")
            self.update_idletasks()

            if self.proyecto is None:
                self.controlador.registrar(*datos)
                mensaje = "Proyecto registrado correctamente."
            else:
                self.controlador.actualizar(self.proyecto[0], *datos)
                mensaje = "Proyecto actualizado correctamente."

            if callable(self.al_guardar):
                self.al_guardar()

            messagebox.showinfo("Proyectos", mensaje, parent=self)
            self.destroy()

        except ValueError as error:
            self.btn_guardar.configure(
                state="normal", text="Guardar cambios" if self.proyecto else "Registrar"
            )
            messagebox.showwarning("Validación", str(error), parent=self)
        except Exception as error:
            self.btn_guardar.configure(
                state="normal", text="Guardar cambios" if self.proyecto else "Registrar"
            )
            messagebox.showerror("Error", str(error), parent=self)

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
