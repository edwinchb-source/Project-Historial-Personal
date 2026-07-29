from __future__ import annotations

from tkinter import simpledialog, ttk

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


class PlanesGuardadosView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL, corner_radius=0)
        self.rows = []
        self.selected_id = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._build()
        self.after(100, self.refresh)

    @property
    def is_admin(self) -> bool:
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
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header,
            text="Planes guardados",
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        self.subtitle = ctk.CTkLabel(
            header,
            text="Versiones permanentes de la distribución central.",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.subtitle.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        toolbar = ctk.CTkFrame(
            self,
            fg_color=FONDO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        toolbar.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=PADDING_GENERAL,
            pady=(0, 10),
        )
        actions = [
            ("Actualizar", self.refresh, AZUL_PRINCIPAL),
            ("Ver distribución", self.open_detail, AZUL_SECUNDARIO),
            ("Historial", self.open_versions, AZUL_SECUNDARIO),
            ("Enviar a revisión", lambda: self.change_status("EN REVISION"), "#EF6C00"),
        ]
        if self.is_admin:
            actions.extend(
                [
                    ("Duplicar", self.duplicate, "#546E7A"),
                    ("Aprobar", lambda: self.change_status("APROBADO"), "#2E7D32"),
                    ("Devolver", lambda: self.change_status("BORRADOR"), "#8E24AA"),
                    ("Ejecutado", lambda: self.change_status("EJECUTADO"), "#1565C0"),
                    ("Cancelar", lambda: self.change_status("CANCELADO"), "#C62828"),
                ]
            )
        for text, command, color in actions:
            ctk.CTkButton(
                toolbar,
                text=text,
                command=command,
                fg_color=color,
                height=34,
            ).pack(side="left", padx=4, pady=8)

        table_frame = ctk.CTkFrame(self, fg_color=BLANCO)
        table_frame.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=PADDING_GENERAL,
            pady=(0, PADDING_GENERAL),
        )
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)
        columns = (
            "code",
            "name",
            "status",
            "version",
            "updated_by",
            "updated_at",
            "approved_by",
        )
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings")
        definitions = (
            ("code", "Código", 145),
            ("name", "Plan", 300),
            ("status", "Estado", 120),
            ("version", "Versión", 75),
            ("updated_by", "Actualizado por", 135),
            ("updated_at", "Última modificación", 175),
            ("approved_by", "Aprobado por", 135),
        )
        for key, title, width in definitions:
            self.table.heading(key, text=title)
            self.table.column(key, width=width, anchor="w")
        yscroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        xscroll = ttk.Scrollbar(
            table_frame, orient="horizontal", command=self.table.xview
        )
        self.table.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        self.table.bind("<<TreeviewSelect>>", self._select)
        self.table.bind("<Double-1>", lambda _event: self.open_detail())

    def _select(self, _event=None):
        selection = self.table.selection()
        self.selected_id = int(selection[0]) if selection else None

    def _selected(self) -> dict | None:
        return next(
            (row for row in self.rows if int(row.get("id_plan") or 0) == self.selected_id),
            None,
        )

    def _require_selection(self) -> dict | None:
        row = self._selected()
        if row is None:
            Mensaje.seleccion_requerida("plan", parent=self)
        return row

    def refresh(self):
        try:
            self.rows = CentralSession.client().list_plans()
            for item in self.table.get_children():
                self.table.delete(item)
            for row in self.rows:
                self.table.insert(
                    "",
                    "end",
                    iid=str(row.get("id_plan")),
                    values=(
                        row.get("code", ""),
                        row.get("name", ""),
                        row.get("status", ""),
                        row.get("current_version", 0),
                        row.get("updated_by", ""),
                        str(row.get("updated_at", "")).replace("T", " ")[:19],
                        row.get("approved_by", ""),
                    ),
                )
            self.selected_id = None
            self.subtitle.configure(
                text=f"{len(self.rows)} planificación(es) disponibles en PostgreSQL."
            )
        except Exception as error:
            Mensaje.error(str(error), "Planes guardados", parent=self)

    def open_detail(self):
        row = self._require_selection()
        if row is None:
            return
        try:
            plan = CentralSession.client().get_plan(self.selected_id)
            snapshot = plan.get("snapshot") or {}
            activities = snapshot.get("activities") or []
            assignments = snapshot.get("assignments") or []
            lines = [
                f"{plan.get('code', '')} · {plan.get('name', '')}",
                f"Estado: {plan.get('status', '')} · Versión: {plan.get('current_version', 0)}",
                f"Creado por: {plan.get('created_by', '')}",
                f"Actualizado por: {plan.get('updated_by', '')}",
                f"Aprobado por: {plan.get('approved_by', '') or 'Pendiente'}",
                "",
                f"Actividades: {len(activities)} · Asignaciones: {len(assignments)}",
                "",
                "DISTRIBUCIÓN",
            ]
            for activity in activities:
                activity_id = str(activity.get("id"))
                people = [
                    assignment
                    for assignment in assignments
                    if str((assignment.get("activity") or {}).get("id")) == activity_id
                ]
                required = int(activity.get("quantity") or 0)
                lines.append(
                    f"\n{activity.get('code', '')} · {activity.get('name', '')} "
                    f"({activity.get('start', '')} a {activity.get('end', '')})"
                )
                lines.append(
                    f"Requeridos: {required} · Asignados: {len(people)} · "
                    f"Vacantes: {max(0, required - len(people))}"
                )
                for person in people:
                    lines.append(
                        f"  - {person.get('dni', '')} · {person.get('full_name', '')}"
                    )
            self._text_dialog("Detalle de planificación", "\n".join(lines))
        except Exception as error:
            Mensaje.error(str(error), "Detalle del plan", parent=self)

    def open_versions(self):
        if self._require_selection() is None:
            return
        try:
            rows = CentralSession.client().list_plan_versions(self.selected_id)
            lines = ["HISTORIAL DE VERSIONES", ""]
            for row in rows:
                lines.append(
                    f"v{row.get('version_number')} · {row.get('created_by', '')} · "
                    f"{str(row.get('created_at', '')).replace('T', ' ')[:19]}"
                )
                lines.append(f"  {row.get('change_note', '') or 'Sin nota'}")
            self._text_dialog("Historial del plan", "\n".join(lines))
        except Exception as error:
            Mensaje.error(str(error), "Historial del plan", parent=self)

    def duplicate(self):
        row = self._require_selection()
        if row is None:
            return
        code = simpledialog.askstring(
            "Duplicar planificación",
            "Código del nuevo plan:",
            initialvalue=f"{row.get('code', '')}-COPIA",
            parent=self,
        )
        if not code:
            return
        name = simpledialog.askstring(
            "Duplicar planificación",
            "Nombre del nuevo plan:",
            initialvalue=f"{row.get('name', '')} (copia)",
            parent=self,
        )
        if not name:
            return
        try:
            source = CentralSession.client().get_plan(self.selected_id)
            CentralSession.client().create_plan(
                {
                    "code": code.strip().upper(),
                    "name": name.strip(),
                    "observations": source.get("observations") or "",
                    "change_note": f"Duplicado desde {source.get('code', '')}",
                    "snapshot": source.get("snapshot") or {},
                }
            )
            Mensaje.exito("La copia quedó registrada como borrador.", parent=self)
            self.refresh()
        except Exception as error:
            Mensaje.error(str(error), "Duplicar planificación", parent=self)

    def change_status(self, status: str):
        row = self._require_selection()
        if row is None:
            return
        if not Mensaje.confirmar(
            f"¿Desea cambiar {row.get('code', '')} de {row.get('status', '')} "
            f"a {status}?",
            "Cambiar estado",
            parent=self,
        ):
            return
        try:
            CentralSession.client().change_plan_status(self.selected_id, status)
            self.refresh()
        except Exception as error:
            Mensaje.error(str(error), "Cambiar estado", parent=self)

    def _text_dialog(self, title: str, content: str):
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("920x650")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        dialog.grid_columnconfigure(0, weight=1)
        dialog.grid_rowconfigure(0, weight=1)
        text = ctk.CTkTextbox(dialog, font=("Consolas", 13), wrap="word")
        text.grid(row=0, column=0, sticky="nsew", padx=14, pady=14)
        text.insert("1.0", content)
        text.configure(state="disabled")
        ctk.CTkButton(dialog, text="Cerrar", command=dialog.destroy).grid(
            row=1, column=0, pady=(0, 14)
        )
