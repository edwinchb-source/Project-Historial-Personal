from __future__ import annotations

from tkinter import filedialog, ttk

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
    ROJO_ALERTA,
    VERDE_ESTADO,
)
from assets.estilos import FUENTE_KPI, FUENTE_SUBTITULO, FUENTE_TITULO_VISTA, PADDING_GENERAL
from services.central_session import CentralSession
from services.management_report_service import ManagementReportService
from views.components.mensaje import Mensaje


class ReportesGerencialesView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL, corner_radius=0)
        self.snapshot = {}
        self.plans = []
        self.enablements = []
        self.report = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self._build()
        self.after(100, self.refresh)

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
            text="Reportes e indicadores gerenciales",
            font=FUENTE_TITULO_VISTA,
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        self.subtitle = ctk.CTkLabel(
            header,
            text="Cobertura, brechas, experiencia y vigencia documental.",
            font=FUENTE_SUBTITULO,
            text_color=GRIS_TEXTO,
            anchor="w",
        )
        self.subtitle.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        ctk.CTkButton(
            header, text="Actualizar", command=self.refresh, fg_color=AZUL_PRINCIPAL
        ).grid(row=0, column=1, rowspan=2, padx=4)
        ctk.CTkButton(
            header, text="Exportar CSV", command=self.export_csv, fg_color=AZUL_SECUNDARIO
        ).grid(row=0, column=2, rowspan=2, padx=4)

        filters = ctk.CTkFrame(
            self, fg_color=FONDO_PANEL, border_width=1, border_color=GRIS_BORDE
        )
        filters.grid(
            row=1, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10)
        )
        self.client = self._filter(filters, "Cliente", 0)
        self.unit = self._filter(filters, "Unidad minera", 1)
        self.project = self._filter(filters, "Proyecto", 2)
        self.horizon = self._filter(filters, "Vencimientos", 3)
        self.horizon.configure(values=["30 días", "60 días", "90 días"])
        self.horizon.set("30 días")
        ctk.CTkButton(
            filters, text="Aplicar filtros", command=self.calculate, fg_color=VERDE_ESTADO
        ).grid(row=0, column=4, padx=12, pady=12)

        kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        kpi_frame.grid(
            row=2, column=0, sticky="ew", padx=PADDING_GENERAL, pady=(0, 10)
        )
        for column in range(8):
            kpi_frame.grid_columnconfigure(column, weight=1)
        self.kpis = {}
        definitions = (
            ("collaborators", "Colaboradores", AZUL_PRINCIPAL),
            ("participations", "Experiencias", AZUL_SECUNDARIO),
            ("historical_days", "Días históricos", "#546E7A"),
            ("average_performance", "Desempeño", "#6A1B9A"),
            ("coverage", "Cobertura", VERDE_ESTADO),
            ("vacancies", "Vacantes", ROJO_ALERTA),
            ("expired", "Vencidos", ROJO_ALERTA),
            ("near", "Por vencer", "#EF6C00"),
        )
        for column, (key, title, color) in enumerate(definitions):
            card = ctk.CTkFrame(
                kpi_frame,
                fg_color=FONDO_PANEL,
                border_width=1,
                border_color=GRIS_BORDE,
            )
            card.grid(row=0, column=column, sticky="ew", padx=3)
            ctk.CTkLabel(card, text=title, text_color=GRIS_TEXTO).pack(
                pady=(9, 2)
            )
            label = ctk.CTkLabel(card, text="—", font=FUENTE_KPI, text_color=color)
            label.pack(pady=(0, 9))
            self.kpis[key] = label

        tabs = ctk.CTkTabview(self, fg_color=FONDO_GENERAL)
        tabs.grid(
            row=3,
            column=0,
            sticky="nsew",
            padx=PADDING_GENERAL,
            pady=(0, PADDING_GENERAL),
        )
        tabs.add("Cobertura por actividad")
        tabs.add("Vigencia documental")
        tabs.add("Experiencia")
        self.coverage_table = self._table(
            tabs.tab("Cobertura por actividad"),
            (
                ("plan", "Plan", 130),
                ("status", "Estado", 105),
                ("activity", "Actividad", 300),
                ("required", "Requeridos", 90),
                ("assigned", "Asignados", 90),
                ("vacancies", "Vacantes", 80),
                ("coverage", "Cobertura", 90),
            ),
        )
        self.documents_table = self._table(
            tabs.tab("Vigencia documental"),
            (
                ("dni", "DNI", 95),
                ("collaborator", "Colaborador", 260),
                ("type", "Documento", 110),
                ("unit", "Unidad", 180),
                ("expiry", "Vencimiento", 110),
                ("condition", "Condición", 110),
            ),
        )
        self.experience_table = self._table(
            tabs.tab("Experiencia"),
            (
                ("group", "Agrupación", 160),
                ("name", "Proyecto / cargo", 360),
                ("value", "Días / participaciones", 150),
            ),
        )

    def _filter(self, master, label, column):
        frame = ctk.CTkFrame(master, fg_color="transparent")
        frame.grid(row=0, column=column, sticky="ew", padx=8, pady=8)
        ctk.CTkLabel(frame, text=label, anchor="w").pack(fill="x")
        field = ctk.CTkComboBox(frame, values=["Todos"], state="readonly", width=210)
        field.pack(fill="x", pady=(4, 0))
        field.set("Todos")
        return field

    def _table(self, tab, definitions):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)
        frame = ctk.CTkFrame(tab, fg_color=BLANCO)
        frame.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)
        columns = tuple(item[0] for item in definitions)
        table = ttk.Treeview(frame, columns=columns, show="headings")
        for key, title, width in definitions:
            table.heading(key, text=title)
            table.column(key, width=width, anchor="w")
        yscroll = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        xscroll = ttk.Scrollbar(frame, orient="horizontal", command=table.xview)
        table.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        table.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        return table

    def refresh(self):
        try:
            client = CentralSession.client()
            self.snapshot = client.derived_snapshot()
            self.plans = client.list_plans()
            self.enablements = client.list_enablements()
            self.client_rows = self.snapshot.get("clients", [])
            self.unit_rows = self.snapshot.get("units", [])
            self.project_rows = self.snapshot.get("projects", [])
            self._set_filter(self.client, self.client_rows, "id_client", "name")
            self._set_filter(self.unit, self.unit_rows, "id_unit", "name")
            self._set_filter(self.project, self.project_rows, "id_project", "name")
            self.calculate()
        except Exception as error:
            Mensaje.error(str(error), "Indicadores gerenciales", parent=self)

    @staticmethod
    def _set_filter(field, rows, id_key, label_key):
        values = ["Todos"] + [
            f"{row.get(id_key)} · {row.get(label_key, '')}" for row in rows
        ]
        field.configure(values=values)
        field.set("Todos")

    @staticmethod
    def _selected_id(field):
        value = field.get()
        if value == "Todos":
            return None
        try:
            return int(value.split("·", 1)[0].strip())
        except ValueError:
            return None

    def calculate(self):
        try:
            client = CentralSession.client()
            details = []
            for plan in self.plans:
                if str(plan.get("status") or "").upper() in ManagementReportService.ACTIVE_PLAN_STATES:
                    try:
                        details.append(client.get_plan(int(plan["id_plan"])))
                    except Exception:
                        continue
            horizon = int(self.horizon.get().split()[0])
            self.report = ManagementReportService.build(
                self.snapshot,
                self.plans,
                details,
                self.enablements,
                client_id=self._selected_id(self.client),
                unit_id=self._selected_id(self.unit),
                project_id=self._selected_id(self.project),
                expiry_horizon_days=horizon,
            )
            self._render()
        except Exception as error:
            Mensaje.error(str(error), "Calcular indicadores", parent=self)

    def _render(self):
        report = self.report or {}
        values = {
            "collaborators": report.get("collaborators", 0),
            "participations": report.get("participations", 0),
            "historical_days": report.get("historical_days", 0),
            "average_performance": report.get("average_performance") or "S/D",
            "coverage": f"{report.get('coverage', 0)}%",
            "vacancies": report.get("vacancies", 0),
            "expired": len(report.get("expired_documents", [])),
            "near": len(report.get("near_expiry_documents", [])),
        }
        for key, value in values.items():
            self.kpis[key].configure(text=str(value))
        self.subtitle.configure(
            text=(
                f"Fecha de corte: {str(report.get('cutoff', '')).replace('T', ' ')} · "
                "Los borradores no generan demanda."
            )
        )
        self._clear(self.coverage_table)
        for row in report.get("coverage_rows", []):
            self.coverage_table.insert(
                "",
                "end",
                values=(
                    row.get("plan", ""),
                    row.get("status", ""),
                    row.get("activity", ""),
                    row.get("required", 0),
                    row.get("assigned", 0),
                    row.get("vacancies", 0),
                    f"{row.get('coverage', 0)}%",
                ),
            )
        self._clear(self.documents_table)
        for condition, rows in (
            ("VENCIDO", report.get("expired_documents", [])),
            ("POR VENCER", report.get("near_expiry_documents", [])),
        ):
            for row in rows:
                self.documents_table.insert(
                    "",
                    "end",
                    values=(
                        row.get("dni", ""),
                        row.get("collaborator", ""),
                        row.get("enablement_type", ""),
                        row.get("unit", ""),
                        row.get("expiry_date", ""),
                        condition,
                    ),
                )
        self._clear(self.experience_table)
        for name, value in report.get("days_by_project", []):
            self.experience_table.insert(
                "", "end", values=("Proyecto", name, value)
            )
        for name, value in report.get("participations_by_position", []):
            self.experience_table.insert("", "end", values=("Cargo", name, value))

    @staticmethod
    def _clear(table):
        for item in table.get_children():
            table.delete(item)

    def export_csv(self):
        if not self.report:
            Mensaje.advertencia("Primero actualice los indicadores.", parent=self)
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Exportar indicadores",
            defaultextension=".csv",
            initialfile="Workforce_Planner_Indicadores.csv",
            filetypes=[("CSV compatible con Excel", "*.csv")],
        )
        if not path:
            return
        try:
            output = ManagementReportService.export_csv(path, self.report)
            Mensaje.exito(f"Archivo generado:\n{output}", parent=self)
        except Exception as error:
            Mensaje.error(str(error), "Exportar indicadores", parent=self)
