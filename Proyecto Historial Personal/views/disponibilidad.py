from __future__ import annotations

from tkinter import ttk

import customtkinter as ctk

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    BLANCO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_OSCURO,
    GRIS_TEXTO,
)
from assets.estilos import FUENTE_SUBTITULO, FUENTE_TITULO_VISTA, PADDING_GENERAL
from services.central_session import CentralSession
from services.sesion_actual import SesionActual
from views.components.mensaje import Mensaje


class AvailabilityDialog(ctk.CTkToplevel):
    TYPES = ("DISPONIBLE", "DESCANSO", "NO DISPONIBLE", "BLOQUEO")

    def __init__(self, master, collaborators, row=None, on_save=None):
        super().__init__(master)
        self.row = dict(row or {})
        self.on_save = on_save
        self.title("Editar periodo" if row else "Nuevo periodo")
        self.geometry("680x620")
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.body = ctk.CTkScrollableFrame(self)
        self.body.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        self.body.pack_propagate(False)
        self.person_map = {
            f"{item.get('dni', '')} · {item.get('full_name', '')}": item.get(
                "id_collaborator"
            )
            for item in collaborators
        }
        current_person = next(
            (
                label
                for label, value in self.person_map.items()
                if value == self.row.get("id_collaborator")
            ),
            next(iter(self.person_map), "Sin colaboradores"),
        )
        self.person = self._combo(
            "Colaborador", list(self.person_map) or ["Sin colaboradores"], current_person
        )
        self.kind = self._combo(
            "Condición",
            list(self.TYPES),
            self.row.get("availability_type") or "DISPONIBLE",
        )
        self.start = self._entry(
            "Fecha de inicio (AAAA-MM-DD)", self.row.get("start_date") or ""
        )
        self.end = self._entry(
            "Fecha final (AAAA-MM-DD)", self.row.get("end_date") or ""
        )
        self.regime = self._entry(
            "Régimen de trabajo", self.row.get("work_regime") or "14x7"
        )
        self.status = self._combo(
            "Estado", ["ACTIVO", "INACTIVO"], self.row.get("status") or "ACTIVO"
        )
        ctk.CTkLabel(self.body, text="Motivo / sustento", anchor="w").pack(
            fill="x", pady=(10, 4)
        )
        self.reason = ctk.CTkTextbox(self.body, height=100)
        self.reason.pack(fill="x")
        self.reason.insert("1.0", self.row.get("reason") or "")
        footer = ctk.CTkFrame(self)
        footer.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 16))
        ctk.CTkButton(
            footer, text="Cancelar", command=self.destroy, fg_color="#607D8B"
        ).pack(side="right", padx=4)
        ctk.CTkButton(footer, text="Guardar", command=self.save).pack(
            side="right", padx=4
        )

    def _entry(self, label, value):
        ctk.CTkLabel(self.body, text=label, anchor="w").pack(
            fill="x", pady=(10, 4)
        )
        field = ctk.CTkEntry(self.body)
        field.pack(fill="x")
        field.insert(0, str(value))
        return field

    def _combo(self, label, values, selected):
        ctk.CTkLabel(self.body, text=label, anchor="w").pack(
            fill="x", pady=(10, 4)
        )
        field = ctk.CTkComboBox(self.body, values=values, state="readonly")
        field.pack(fill="x")
        field.set(selected if selected in values else values[0])
        return field

    def save(self):
        collaborator_id = self.person_map.get(self.person.get())
        if not collaborator_id:
            Mensaje.advertencia("Seleccione un colaborador.", parent=self)
            return
        payload = {
            "id_collaborator": int(collaborator_id),
            "availability_type": self.kind.get(),
            "start_date": self.start.get().strip(),
            "end_date": self.end.get().strip(),
            "work_regime": self.regime.get().strip(),
            "reason": self.reason.get("1.0", "end").strip(),
            "status": self.status.get(),
        }
        try:
            if self.on_save:
                self.on_save(payload)
            self.destroy()
        except Exception as error:
            Mensaje.error(str(error), "Guardar disponibilidad", parent=self)


class DisponibilidadView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL, corner_radius=0)
        self.rows = []
        self.snapshot = {}
        self.selected_id = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build()
        self.after(100, self.refresh)

    @property
    def is_admin(self):
        session = SesionActual.obtener()
        return bool(
            session
            and (
                session.rol.upper() == "ADMINISTRADOR"
                or "SISTEMA.ADMIN" in session.permisos
            )
        )

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(PADDING_GENERAL, 8),
        )
        ctk.CTkLabel(
            header,
            text="Disponibilidad",
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            header,
            text="Disponibilidad, descanso, indisponibilidad y bloqueos por periodo.",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        ).pack(fill="x", pady=(4, 0))
        toolbar = ctk.CTkFrame(
            self, fg_color=FONDO_PANEL, border_width=1, border_color=GRIS_BORDE
        )
        toolbar.grid(
            row=1, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10)
        )
        ctk.CTkButton(
            toolbar, text="Actualizar", command=self.refresh, fg_color=AZUL_SECUNDARIO
        ).pack(side="left", padx=6, pady=8)
        if self.is_admin:
            ctk.CTkButton(toolbar, text="Nuevo periodo", command=self.create).pack(
                side="left", padx=6, pady=8
            )
            ctk.CTkButton(
                toolbar, text="Editar", command=self.edit, fg_color=AZUL_PRINCIPAL
            ).pack(side="left", padx=6, pady=8)
        self._build_table()

    def _build_table(self):
        frame = ctk.CTkFrame(self, fg_color=BLANCO)
        frame.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=PADDING_GENERAL,
            pady=(0, PADDING_GENERAL),
        )
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)
        columns = (
            "dni",
            "collaborator",
            "condition",
            "start",
            "end",
            "regime",
            "reason",
            "status",
        )
        self.table = ttk.Treeview(frame, columns=columns, show="headings")
        definitions = (
            ("dni", "DNI", 95),
            ("collaborator", "Colaborador", 250),
            ("condition", "Condición", 125),
            ("start", "Inicio", 105),
            ("end", "Fin", 105),
            ("regime", "Régimen", 90),
            ("reason", "Motivo", 300),
            ("status", "Estado", 90),
        )
        for key, title, width in definitions:
            self.table.heading(key, text=title)
            self.table.column(key, width=width, anchor="w")
        yscroll = ttk.Scrollbar(frame, orient="vertical", command=self.table.yview)
        xscroll = ttk.Scrollbar(frame, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        self.table.bind("<<TreeviewSelect>>", self._select)
        self.table.bind("<Double-1>", lambda _event: self.edit())

    def _select(self, _event=None):
        selection = self.table.selection()
        self.selected_id = int(selection[0]) if selection else None

    def refresh(self):
        try:
            client = CentralSession.client()
            self.snapshot = client.derived_snapshot()
            self.rows = client.list_availability()
            for item in self.table.get_children():
                self.table.delete(item)
            for row in self.rows:
                self.table.insert(
                    "",
                    "end",
                    iid=str(row.get("id_availability")),
                    values=(
                        row.get("dni", ""),
                        row.get("collaborator", ""),
                        row.get("availability_type", ""),
                        row.get("start_date", ""),
                        row.get("end_date", ""),
                        row.get("work_regime", ""),
                        row.get("reason", ""),
                        row.get("status", ""),
                    ),
                )
            self.selected_id = None
        except Exception as error:
            Mensaje.error(str(error), "Disponibilidad", parent=self)

    def create(self):
        AvailabilityDialog(
            self,
            self.snapshot.get("collaborators", []),
            on_save=self._create,
        )

    def edit(self):
        if not self.is_admin:
            Mensaje.advertencia(
                "La edición de disponibilidad requiere rol Administrador.",
                parent=self,
            )
            return
        row = next(
            (
                item
                for item in self.rows
                if int(item.get("id_availability") or 0) == self.selected_id
            ),
            None,
        )
        if row is None:
            Mensaje.seleccion_requerida("periodo", parent=self)
            return
        AvailabilityDialog(
            self,
            self.snapshot.get("collaborators", []),
            row=row,
            on_save=lambda payload: self._update(self.selected_id, payload),
        )

    def _create(self, payload):
        CentralSession.client().create_availability(payload)
        self.refresh()

    def _update(self, record_id, payload):
        CentralSession.client().update_availability(record_id, payload)
        self.refresh()
