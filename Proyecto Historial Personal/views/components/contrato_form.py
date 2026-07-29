from datetime import datetime
import customtkinter as ctk
from tkinter import messagebox

from controllers.contratos import ControllerContratos
from assets.colores import FONDO_GENERAL, BLANCO, AZUL_PRINCIPAL, AZUL_SECUNDARIO
from assets.estilos import FUENTE_TITULO_VISTA, FUENTE_TEXTO


class ContratoForm(ctk.CTkToplevel):
    """Formulario modal para registrar y editar contratos."""

    FORMATO_FECHA = "%Y-%m-%d"

    def __init__(self, master, controlador=None, contrato=None, al_guardar=None):
        super().__init__(master)

        self.controlador = controlador or ControllerContratos()
        self.contrato = contrato
        self.al_guardar = al_guardar
        self.lista_clientes = []

        self.title("Editar Contrato" if contrato else "Registrar Contrato")
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.cancelar)

        self._configurar_ventana(720, 760)
        self._crear_componentes()
        self._cargar_clientes()

        if self.contrato is not None:
            self._cargar_datos()

        self.after(100, self.cbo_cliente.focus_set)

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
        ctk.CTkLabel(self.frame_campos, text="Cliente", font=FUENTE_TEXTO).grid(
            row=fila, column=0, sticky="w", padx=8, pady=(8, 4)
        )
        fila += 1
        self.cbo_cliente = ctk.CTkComboBox(
            self.frame_campos, values=[], state="readonly", height=38
        )
        self.cbo_cliente.grid(row=fila, column=0, sticky="ew", padx=8, pady=(0, 10))

        for etiqueta, atributo in [
            ("Código", "txt_codigo"),
            ("Nombre del contrato", "txt_nombre"),
            ("Tipo de contrato", "txt_tipo"),
            ("Fecha Inicio (AAAA-MM-DD)", "txt_fecha_inicio"),
            ("Fecha Fin (AAAA-MM-DD)", "txt_fecha_fin"),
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
            text="Guardar cambios" if self.contrato else "Registrar",
            width=170,
            fg_color=AZUL_PRINCIPAL,
            command=self.guardar,
        )
        self.btn_guardar.grid(row=0, column=1, padx=(8, 0), sticky="w")

    def _cargar_clientes(self):
        try:
            self.lista_clientes = self.controlador.clientes_combo()
            valores = [f"{c[1]} - {c[2]}" for c in self.lista_clientes]
            self.cbo_cliente.configure(values=valores)
            if valores:
                self.cbo_cliente.set(valores[0])
        except Exception as error:
            self.lista_clientes = []
            messagebox.showerror("Clientes", str(error), parent=self)

    def _obtener_id_cliente(self):
        seleccion = self.cbo_cliente.get()
        for cliente in self.lista_clientes:
            if f"{cliente[1]} - {cliente[2]}" == seleccion:
                return cliente[0]
        return None

    def _cargar_datos(self):
        self.txt_codigo.insert(0, self.contrato[2] or "")
        self.txt_nombre.insert(0, self.contrato[3] or "")
        self.txt_tipo.insert(0, self.contrato[4] or "")
        self.txt_fecha_inicio.insert(0, self.contrato[5] or "")
        self.txt_fecha_fin.insert(0, self.contrato[6] or "")
        self.cbo_estado.set(self.contrato[7] or "ACTIVO")
        for cliente in self.lista_clientes:
            if cliente[0] == self.contrato[1]:
                self.cbo_cliente.set(f"{cliente[1]} - {cliente[2]}")
                break

    def _fecha(self, valor, nombre):
        try:
            return datetime.strptime(valor, self.FORMATO_FECHA)
        except ValueError as exc:
            raise ValueError(f"{nombre} debe tener el formato AAAA-MM-DD.") from exc

    def _validar(self):
        id_cliente = self._obtener_id_cliente()
        codigo = self.txt_codigo.get().strip().upper()
        nombre = self.txt_nombre.get().strip()
        tipo = self.txt_tipo.get().strip()
        fecha_inicio = self.txt_fecha_inicio.get().strip()
        fecha_fin = self.txt_fecha_fin.get().strip()
        estado = self.cbo_estado.get().strip().upper()

        if id_cliente is None:
            raise ValueError("Debe seleccionar un cliente.")
        if not codigo:
            self.txt_codigo.focus_set()
            raise ValueError("Debe ingresar el código del contrato.")
        if not nombre:
            self.txt_nombre.focus_set()
            raise ValueError("Debe ingresar el nombre del contrato.")
        if not tipo:
            self.txt_tipo.focus_set()
            raise ValueError("Debe ingresar el tipo de contrato.")
        if not fecha_inicio:
            self.txt_fecha_inicio.focus_set()
            raise ValueError("Debe ingresar la fecha de inicio.")
        if not fecha_fin:
            self.txt_fecha_fin.focus_set()
            raise ValueError("Debe ingresar la fecha de fin.")

        inicio = self._fecha(fecha_inicio, "La fecha de inicio")
        fin = self._fecha(fecha_fin, "La fecha de fin")
        if fin < inicio:
            self.txt_fecha_fin.focus_set()
            raise ValueError("La fecha de fin no puede ser menor que la fecha de inicio.")

        existente = self.controlador.buscar_por_codigo(codigo)
        if existente is not None and (
            self.contrato is None or existente[0] != self.contrato[0]
        ):
            self.txt_codigo.focus_set()
            raise ValueError("Ya existe un contrato con ese código.")

        return id_cliente, codigo, nombre, tipo, fecha_inicio, fecha_fin, estado

    def guardar(self):
        try:
            datos = self._validar()
            self.btn_guardar.configure(state="disabled", text="Guardando...")
            self.update_idletasks()

            if self.contrato is None:
                self.controlador.registrar(*datos)
                mensaje = "Contrato registrado correctamente."
            else:
                self.controlador.actualizar(self.contrato[0], *datos)
                mensaje = "Contrato actualizado correctamente."

            if callable(self.al_guardar):
                self.al_guardar()

            messagebox.showinfo("Contratos", mensaje, parent=self)
            self.destroy()

        except ValueError as error:
            self.btn_guardar.configure(
                state="normal", text="Guardar cambios" if self.contrato else "Registrar"
            )
            messagebox.showwarning("Validación", str(error), parent=self)
        except Exception as error:
            self.btn_guardar.configure(
                state="normal", text="Guardar cambios" if self.contrato else "Registrar"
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
