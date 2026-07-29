from __future__ import annotations

import re
from datetime import datetime

import customtkinter as ctk
from tkinter import messagebox

from controllers.colaboradores import ControllerColaboradores

from assets.colores import (
    FONDO_GENERAL,
    BLANCO,
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
)

from assets.estilos import (
    FUENTE_TITULO_VISTA,
    FUENTE_TEXTO,
)


class ColaboradorForm(ctk.CTkToplevel):
    """Formulario modal para registrar y editar colaboradores."""

    FORMATO_FECHA = "%Y-%m-%d"

    def __init__(
        self,
        master,
        controlador=None,
        colaborador=None,
        al_guardar=None,
    ):
        super().__init__(master)

        self.controlador = controlador or ControllerColaboradores()
        self.colaborador = colaborador
        self.al_guardar = al_guardar

        self.title(
            "Editar Colaborador"
            if self.colaborador is not None
            else "Registrar Colaborador"
        )
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.cancelar)

        self._configurar_ventana(760, 800)
        self._crear_componentes()

        if self.colaborador is not None:
            self._cargar_datos()

        self.after(100, self.txt_dni.focus_set)

    # =====================================================
    # VENTANA
    # =====================================================

    def _configurar_ventana(self, ancho, alto):
        pantalla_ancho = self.winfo_screenwidth()
        pantalla_alto = self.winfo_screenheight()

        ancho = min(ancho, max(580, pantalla_ancho - 80))
        alto = min(alto, max(640, pantalla_alto - 120))

        x = max((pantalla_ancho - ancho) // 2, 0)
        y = max((pantalla_alto - alto) // 2 - 10, 0)

        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.minsize(580, 640)
        self.resizable(True, True)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    # =====================================================
    # COMPONENTES
    # =====================================================

    def _crear_componentes(self):
        self.frame_principal = ctk.CTkFrame(
            self,
            fg_color=BLANCO,
            corner_radius=12,
        )
        self.frame_principal.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=20,
            pady=20,
        )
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
        self.frame_campos.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=18,
            pady=(0, 8),
        )
        self.frame_campos.grid_columnconfigure(0, weight=1)

        fila = 0
        self.txt_dni, fila = self._agregar_entry(
            fila,
            "DNI *",
            placeholder="8 dígitos",
        )
        self.txt_nombres, fila = self._agregar_entry(
            fila,
            "Nombres *",
        )
        self.txt_apellido_paterno, fila = self._agregar_entry(
            fila,
            "Apellido paterno *",
        )
        self.txt_apellido_materno, fila = self._agregar_entry(
            fila,
            "Apellido materno *",
        )
        self.txt_fecha_nacimiento, fila = self._agregar_entry(
            fila,
            "Fecha de nacimiento",
            placeholder="AAAA-MM-DD",
        )
        self.txt_correo, fila = self._agregar_entry(
            fila,
            "Correo",
            placeholder="nombre@empresa.com",
        )
        self.txt_telefono, fila = self._agregar_entry(
            fila,
            "Teléfono",
        )
        self.txt_fecha_ingreso, fila = self._agregar_entry(
            fila,
            "Fecha de ingreso a MAININ",
            placeholder="AAAA-MM-DD",
        )

        ctk.CTkLabel(
            self.frame_campos,
            text="Estado",
            font=FUENTE_TEXTO,
        ).grid(
            row=fila,
            column=0,
            sticky="w",
            padx=8,
            pady=(8, 4),
        )
        fila += 1

        self.cbo_estado = ctk.CTkComboBox(
            self.frame_campos,
            values=["ACTIVO", "INACTIVO"],
            state="readonly",
            height=38,
        )
        self.cbo_estado.grid(
            row=fila,
            column=0,
            sticky="ew",
            padx=8,
            pady=(0, 12),
        )
        self.cbo_estado.set("ACTIVO")

        self.frame_botones = ctk.CTkFrame(
            self.frame_principal,
            fg_color="transparent",
        )
        self.frame_botones.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=24,
            pady=(8, 20),
        )
        self.frame_botones.grid_columnconfigure((0, 1), weight=1)

        self.btn_cancelar = ctk.CTkButton(
            self.frame_botones,
            text="Cancelar",
            width=150,
            fg_color=AZUL_SECUNDARIO,
            command=self.cancelar,
        )
        self.btn_cancelar.grid(
            row=0,
            column=0,
            padx=(0, 8),
            sticky="e",
        )

        self.btn_guardar = ctk.CTkButton(
            self.frame_botones,
            text=(
                "Guardar cambios"
                if self.colaborador is not None
                else "Registrar"
            ),
            width=170,
            fg_color=AZUL_PRINCIPAL,
            command=self.guardar,
        )
        self.btn_guardar.grid(
            row=0,
            column=1,
            padx=(8, 0),
            sticky="w",
        )

    def _agregar_entry(self, fila, etiqueta, placeholder=""):
        ctk.CTkLabel(
            self.frame_campos,
            text=etiqueta,
            font=FUENTE_TEXTO,
        ).grid(
            row=fila,
            column=0,
            sticky="w",
            padx=8,
            pady=(8, 4),
        )
        fila += 1

        entry = ctk.CTkEntry(
            self.frame_campos,
            height=38,
            placeholder_text=placeholder,
        )
        entry.grid(
            row=fila,
            column=0,
            sticky="ew",
            padx=8,
            pady=(0, 10),
        )

        return entry, fila + 1

    # =====================================================
    # CARGA DE DATOS
    # =====================================================

    def _cargar_datos(self):
        if self.colaborador is None:
            return

        valores = {
            self.txt_dni: self.colaborador[1],
            self.txt_nombres: self.colaborador[2],
            self.txt_apellido_paterno: self.colaborador[3],
            self.txt_apellido_materno: self.colaborador[4],
            self.txt_fecha_nacimiento: self._valor(self.colaborador, 5),
            self.txt_correo: self._valor(self.colaborador, 6),
            self.txt_telefono: self._valor(self.colaborador, 7),
            self.txt_fecha_ingreso: self._valor(self.colaborador, 8),
        }

        for control, valor in valores.items():
            control.insert(0, valor or "")

        self.cbo_estado.set(
            (self._valor(self.colaborador, 9) or "ACTIVO").upper()
        )

    @staticmethod
    def _valor(registro, indice):
        return registro[indice] if len(registro) > indice else None

    # =====================================================
    # VALIDACIÓN
    # =====================================================

    def _validar_fecha_opcional(self, valor, nombre):
        valor = valor.strip()

        if not valor:
            return ""

        try:
            datetime.strptime(valor, self.FORMATO_FECHA)
        except ValueError as error:
            raise ValueError(
                f"{nombre} debe tener el formato AAAA-MM-DD."
            ) from error

        return valor

    def _validar(self):
        dni = self.txt_dni.get().strip()
        nombres = self.txt_nombres.get().strip()
        apellido_paterno = self.txt_apellido_paterno.get().strip()
        apellido_materno = self.txt_apellido_materno.get().strip()
        fecha_nacimiento = self._validar_fecha_opcional(
            self.txt_fecha_nacimiento.get(),
            "La fecha de nacimiento",
        )
        correo = self.txt_correo.get().strip().lower()
        telefono = self.txt_telefono.get().strip()
        fecha_ingreso_mainin = self._validar_fecha_opcional(
            self.txt_fecha_ingreso.get(),
            "La fecha de ingreso a MAININ",
        )
        estado = self.cbo_estado.get().strip().upper()

        if len(dni) != 8 or not dni.isdigit():
            self.txt_dni.focus_set()
            raise ValueError(
                "El DNI debe contener exactamente 8 dígitos numéricos."
            )
        if not nombres:
            self.txt_nombres.focus_set()
            raise ValueError("Debe ingresar los nombres.")
        if not apellido_paterno:
            self.txt_apellido_paterno.focus_set()
            raise ValueError("Debe ingresar el apellido paterno.")
        if not apellido_materno:
            self.txt_apellido_materno.focus_set()
            raise ValueError("Debe ingresar el apellido materno.")
        if correo and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
            self.txt_correo.focus_set()
            raise ValueError("El formato del correo no es válido.")
        if telefono and not re.fullmatch(r"[0-9+()\-\s]{6,30}", telefono):
            self.txt_telefono.focus_set()
            raise ValueError("El formato del teléfono no es válido.")
        if estado not in {"ACTIVO", "INACTIVO"}:
            raise ValueError("El estado seleccionado no es válido.")

        existente_dni = self.controlador.obtener_por_dni(dni)
        if existente_dni and (
            self.colaborador is None
            or existente_dni[0] != self.colaborador[0]
        ):
            self.txt_dni.focus_set()
            raise ValueError("El DNI ya se encuentra registrado.")

        if correo:
            existente_correo = self.controlador.obtener_por_correo(correo)
            if existente_correo and (
                self.colaborador is None
                or existente_correo[0] != self.colaborador[0]
            ):
                self.txt_correo.focus_set()
                raise ValueError("El correo ya se encuentra registrado.")

        return {
            "dni": dni,
            "nombres": nombres,
            "apellido_paterno": apellido_paterno,
            "apellido_materno": apellido_materno,
            "fecha_nacimiento": fecha_nacimiento,
            "correo": correo,
            "telefono": telefono,
            "fecha_ingreso_mainin": fecha_ingreso_mainin,
            "estado": estado,
        }

    # =====================================================
    # GUARDAR
    # =====================================================

    def guardar(self):
        texto_normal = (
            "Guardar cambios"
            if self.colaborador is not None
            else "Registrar"
        )

        try:
            datos = self._validar()
            self.btn_guardar.configure(
                state="disabled",
                text="Guardando...",
            )
            self.update_idletasks()

            if self.colaborador is None:
                self.controlador.registrar(**datos)
                mensaje = "Colaborador registrado correctamente."
            else:
                self.controlador.actualizar(
                    self.colaborador[0],
                    **datos,
                )
                mensaje = "Colaborador actualizado correctamente."

            if callable(self.al_guardar):
                self.al_guardar()

            messagebox.showinfo(
                "Colaboradores",
                mensaje,
                parent=self,
            )
            self.destroy()

        except ValueError as error:
            self.btn_guardar.configure(
                state="normal",
                text=texto_normal,
            )
            messagebox.showwarning(
                "Validación",
                str(error),
                parent=self,
            )

        except Exception as error:
            self.btn_guardar.configure(
                state="normal",
                text=texto_normal,
            )
            messagebox.showerror(
                "Error",
                str(error),
                parent=self,
            )

    def cancelar(self):
        self.destroy()

    def destroy(self):
        try:
            self.grab_release()
        except Exception:
            pass

        super().destroy()
