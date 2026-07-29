from datetime import datetime

import customtkinter as ctk

from tkinter import ttk
from tkinter import messagebox

from controllers.backup import (
    ControllerBackup,
)

from assets.colores import (
    FONDO_GENERAL,
    FONDO_PANEL,
    BLANCO,
    GRIS_BORDE,
    GRIS_OSCURO,
    GRIS_TEXTO,
    AZUL_PRINCIPAL,
)

from assets.estilos import (
    FUENTE_TITULO_VISTA,
    FUENTE_SUBTITULO,
    FUENTE_TEXTO,
    PADDING_GENERAL,
    RADIO_PANEL,
)


class BackupView(ctk.CTkFrame):

    def __init__(
        self,
        master,
    ):

        super().__init__(
            master,
            fg_color=FONDO_GENERAL,
        )

        self.controlador = ControllerBackup()

        self.backups = []

        self.archivo_seleccionado = None

        self._crear_encabezado()

        self._crear_tarjeta_crear()

        self._crear_tarjeta_listado()

        self.cargar_backups()

    # =====================================================
    # ENCABEZADO
    # =====================================================

    def _crear_encabezado(self):

        self.lbl_titulo = ctk.CTkLabel(
            self,
            text="Copias de Seguridad",
            font=FUENTE_TITULO_VISTA,
            anchor="w",
        )

        self.lbl_titulo.pack(
            fill="x",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 15),
        )

    # =====================================================
    # TARJETA: CREAR BACKUP
    # =====================================================

    def _crear_tarjeta_crear(self):

        tarjeta = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )

        tarjeta.pack(
            fill="x",
            padx=PADDING_GENERAL,
            pady=(0, 15),
        )

        ctk.CTkLabel(
            tarjeta,
            text="Crear una copia de seguridad",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).pack(
            fill="x",
            padx=20,
            pady=(18, 4),
        )

        descripcion = (
            "Crea un respaldo de PostgreSQL en el servidor central."
            if self.controlador.central
            else "Guarda una copia completa de la base de datos actual en la carpeta 'backups'."
        )
        ctk.CTkLabel(
            tarjeta,
            text=descripcion,
            font=FUENTE_TEXTO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).pack(
            fill="x",
            padx=20,
            pady=(0, 15),
        )

        ctk.CTkButton(
            tarjeta,
            text="Crear copia de seguridad ahora",
            fg_color=AZUL_PRINCIPAL,
            command=self.crear_backup,
        ).pack(
            anchor="w",
            padx=20,
            pady=(0, 20),
        )

    # =====================================================
    # TARJETA: LISTADO Y RESTAURAR
    # =====================================================

    def _crear_tarjeta_listado(self):

        tarjeta = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            corner_radius=RADIO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )

        tarjeta.pack(
            fill="both",
            expand=True,
            padx=PADDING_GENERAL,
            pady=(0, 20),
        )

        frame_titulo = ctk.CTkFrame(
            tarjeta,
            fg_color="transparent",
        )

        frame_titulo.pack(
            fill="x",
            padx=15,
            pady=(15, 8),
        )

        ctk.CTkLabel(
            frame_titulo,
            text="Copias existentes",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_OSCURO,
        ).pack(
            side="left",
        )

        ctk.CTkButton(
            frame_titulo,
            text="Actualizar",
            width=90,
            command=self.cargar_backups,
        ).pack(
            side="right",
        )

        self.btn_restaurar = ctk.CTkButton(
            frame_titulo,
            text="Restaurar seleccionada",
            width=160,
            command=self.restaurar_backup,
        )
        self.btn_restaurar.pack(
            side="right",
            padx=(0, 8),
        )
        if self.controlador.central:
            self.btn_restaurar.configure(state="disabled")

        frame_tabla = ctk.CTkFrame(
            tarjeta,
            fg_color=BLANCO,
        )

        frame_tabla.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=(0, 15),
        )

        columnas = (
            "archivo",
            "fecha",
        )

        self.tabla = ttk.Treeview(
            frame_tabla,
            columns=columnas,
            show="headings",
            height=10,
        )

        self.tabla.heading(
            "archivo",
            text="Archivo",
        )

        self.tabla.heading(
            "fecha",
            text="Fecha y hora",
        )

        self.tabla.column(
            "archivo",
            width=300,
            anchor="w",
        )

        self.tabla.column(
            "fecha",
            width=200,
            anchor="center",
        )

        self.tabla.pack(
            fill="both",
            expand=True,
        )

        self.tabla.bind(
            "<<TreeviewSelect>>",
            self._seleccionar,
        )

    # =====================================================
    # CARGAR BACKUPS
    # =====================================================

    def cargar_backups(self):

        try:

            self.backups = self.controlador.listar()

        except Exception as error:

            self.backups = []

            messagebox.showerror(
                "Copias de Seguridad",
                str(error),
                parent=self,
            )

        for item in self.tabla.get_children():

            self.tabla.delete(item)

        for archivo in self.backups:

            self.tabla.insert(
                "",
                "end",
                values=(
                    archivo.name,
                    self._fecha_legible(archivo),
                ),
            )

        self.archivo_seleccionado = None

    def _fecha_legible(self, archivo):
        metadata = self.controlador.metadata(archivo)
        created_at = metadata.get("created_at")
        if created_at:
            try:
                if isinstance(created_at, (int, float)):
                    fecha = datetime.fromtimestamp(created_at)
                else:
                    fecha = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
                return fecha.astimezone().strftime("%d/%m/%Y %H:%M:%S")
            except (TypeError, ValueError, OSError):
                pass

        nombre = archivo.name if hasattr(archivo, "name") else str(archivo)
        texto = nombre
        for prefijo in ("backup_", "mainin_workforce_"):
            if texto.startswith(prefijo):
                texto = texto[len(prefijo):]
        for sufijo in (".db", ".dump", ".sqlite", ".sqlite3"):
            if texto.endswith(sufijo):
                texto = texto[:-len(sufijo)]
        try:
            fecha = datetime.strptime(texto, "%Y%m%d_%H%M%S")
            return fecha.strftime("%d/%m/%Y %H:%M:%S")
        except ValueError:
            return "-"

    # =====================================================
    # SELECCIONAR
    # =====================================================

    def _seleccionar(
        self,
        event=None,
    ):

        seleccion = self.tabla.selection()

        if not seleccion:

            self.archivo_seleccionado = None

            return

        indice = self.tabla.index(
            seleccion[0]
        )

        self.archivo_seleccionado = self.backups[indice]

    # =====================================================
    # CREAR BACKUP
    # =====================================================

    def crear_backup(self):

        try:

            ruta = self.controlador.crear()

            messagebox.showinfo(
                "Copias de Seguridad",
                f"Copia de seguridad creada correctamente:\n\n{ruta.name}",
                parent=self,
            )

            self.cargar_backups()

        except Exception as error:

            messagebox.showerror(
                "Error",
                str(error),
                parent=self,
            )

    # =====================================================
    # RESTAURAR BACKUP
    # =====================================================

    def restaurar_backup(self):

        if self.archivo_seleccionado is None:

            messagebox.showwarning(
                "Copias de Seguridad",
                "Seleccione una copia de la lista.",
                parent=self,
            )

            return

        confirmar = messagebox.askyesno(
            "Confirmar restauración",
            "Esto reemplazará TODA la información actual del "
            "sistema por la de esta copia de seguridad:\n\n"
            f"{self.archivo_seleccionado.name}\n\n"
            "Se recomienda crear una copia de la base actual antes "
            "de continuar. ¿Desea continuar de todas formas?",
            parent=self,
        )

        if not confirmar:

            return

        try:

            self.controlador.restaurar(
                self.archivo_seleccionado,
            )

            messagebox.showinfo(
                "Copias de Seguridad",
                "Base de datos restaurada correctamente.\n\n"
                "Cierre y vuelva a abrir el programa para ver "
                "los datos restaurados.",
                parent=self,
            )

        except Exception as error:

            messagebox.showerror(
                "Error",
                str(error),
                parent=self,
            )

    # =====================================================
    # DESTRUCTOR
    # =====================================================

    def destroy(self):

        try:

            self.tabla.unbind(
                "<<TreeviewSelect>>"
            )

        except Exception:

            pass

        super().destroy()
