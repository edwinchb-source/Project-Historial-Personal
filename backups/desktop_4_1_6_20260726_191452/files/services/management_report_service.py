from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable


def _number(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _date(value: Any) -> date | None:
    text = str(value or "")[:10]
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


class ManagementReportService:
    ACTIVE_PLAN_STATES = {"EN REVISION", "APROBADO", "EJECUTADO"}

    @staticmethod
    def _activity_assignments(plan: dict) -> list[dict]:
        snapshot = plan.get("snapshot") or {}
        assignments = snapshot.get("assignments") or []
        rows = []
        for activity in snapshot.get("activities") or []:
            activity_id = str(activity.get("id"))
            assigned = sum(
                1
                for row in assignments
                if str((row.get("activity") or {}).get("id") or row.get("activity_id"))
                == activity_id
            )
            required = int(_number(activity.get("quantity")))
            rows.append(
                {
                    "plan": plan.get("code") or "",
                    "status": plan.get("status") or "",
                    "activity": activity.get("name") or activity.get("code") or "",
                    "required": required,
                    "assigned": assigned,
                    "vacancies": max(0, required - assigned),
                    "coverage": round(assigned * 100 / required) if required else 0,
                }
            )
        return rows

    @classmethod
    def build(
        cls,
        snapshot: Dict[str, Any],
        plans: Iterable[dict],
        plan_details: Iterable[dict],
        enablements: Iterable[dict],
        *,
        client_id: int | None = None,
        unit_id: int | None = None,
        project_id: int | None = None,
        expiry_horizon_days: int = 30,
        today: date | None = None,
    ) -> Dict[str, Any]:
        cut = today or date.today()
        limit = cut + timedelta(days=max(0, int(expiry_horizon_days)))

        projects = [
            row
            for row in snapshot.get("projects", [])
            if (not client_id or row.get("id_client") == client_id)
            and (not unit_id or row.get("id_unit") == unit_id)
            and (not project_id or row.get("id_project") == project_id)
        ]
        project_ids = {row.get("id_project") for row in projects}
        participations = [
            row
            for row in snapshot.get("participations", [])
            if row.get("id_project") in project_ids
            and str(row.get("status") or "").upper() != "INACTIVO"
        ]
        person_ids = {row.get("id_collaborator") for row in participations}
        collaborators = [
            row
            for row in snapshot.get("collaborators", [])
            if (not client_id and not unit_id and not project_id)
            or row.get("id_collaborator") in person_ids
        ]

        documents = [
            row
            for row in enablements
            if str(row.get("status") or "").upper() == "ACTIVO"
        ]
        expired = [
            row for row in documents if _date(row.get("expiry_date")) and _date(row.get("expiry_date")) < cut
        ]
        near = [
            row
            for row in documents
            if _date(row.get("expiry_date"))
            and cut <= _date(row.get("expiry_date")) <= limit
        ]

        details = []
        for plan in plan_details:
            if str(plan.get("status") or "").upper() in cls.ACTIVE_PLAN_STATES:
                details.extend(cls._activity_assignments(plan))

        required = sum(row["required"] for row in details)
        assigned = sum(row["assigned"] for row in details)
        vacancies = max(0, required - assigned)
        coverage = round(assigned * 100 / required) if required else 0

        ratings = []
        for row in participations:
            for key in ("performance", "technical_rating", "safety_rating", "discipline_rating"):
                value = row.get(key)
                if value not in (None, ""):
                    ratings.append(_number(value))
                    break

        days = int(sum(_number(row.get("days_worked")) for row in participations))
        average = round(sum(ratings) / len(ratings), 1) if ratings else None
        by_project = defaultdict(int)
        by_position = Counter()
        for row in participations:
            by_project[str(row.get("project") or "Sin proyecto")] += int(
                _number(row.get("days_worked"))
            )
            by_position[str(row.get("position") or "Sin cargo")] += 1

        plan_status = Counter(str(row.get("status") or "") for row in plans)
        return {
            "cutoff": datetime.now().isoformat(timespec="seconds"),
            "collaborators": len(collaborators),
            "participations": len(participations),
            "historical_days": days,
            "average_performance": average,
            "required": required,
            "assigned": assigned,
            "vacancies": vacancies,
            "coverage": coverage,
            "expired_documents": expired,
            "near_expiry_documents": near,
            "coverage_rows": details,
            "days_by_project": sorted(
                by_project.items(), key=lambda item: item[1], reverse=True
            ),
            "participations_by_position": by_position.most_common(),
            "plans_by_status": sorted(plan_status.items()),
            "expiry_horizon_days": expiry_horizon_days,
        }

    @staticmethod
    def export_csv(path: str | Path, report: Dict[str, Any]) -> Path:
        output = Path(path).expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle, delimiter=";")
            writer.writerow(["REPORTE GERENCIAL WORKFORCE PLANNER"])
            writer.writerow(["Fecha de corte", report.get("cutoff", "")])
            writer.writerow(["Colaboradores", report.get("collaborators", 0)])
            writer.writerow(["Experiencias", report.get("participations", 0)])
            writer.writerow(["Días históricos", report.get("historical_days", 0)])
            writer.writerow(
                ["Desempeño promedio", report.get("average_performance") or "S/D"]
            )
            writer.writerow(["Cobertura", f"{report.get('coverage', 0)}%"])
            writer.writerow(["Vacantes", report.get("vacancies", 0)])
            writer.writerow(
                ["Documentos vencidos", len(report.get("expired_documents", []))]
            )
            writer.writerow(
                ["Próximos a vencer", len(report.get("near_expiry_documents", []))]
            )
            writer.writerow([])
            writer.writerow(
                [
                    "Plan",
                    "Estado",
                    "Actividad",
                    "Requeridos",
                    "Asignados",
                    "Vacantes",
                    "Cobertura",
                ]
            )
            for row in report.get("coverage_rows", []):
                writer.writerow(
                    [
                        row.get("plan", ""),
                        row.get("status", ""),
                        row.get("activity", ""),
                        row.get("required", 0),
                        row.get("assigned", 0),
                        row.get("vacancies", 0),
                        f"{row.get('coverage', 0)}%",
                    ]
                )
            writer.writerow([])
            writer.writerow(
                ["DNI", "Colaborador", "Documento", "Unidad", "Vencimiento", "Condición"]
            )
            for condition, rows in (
                ("VENCIDO", report.get("expired_documents", [])),
                ("POR VENCER", report.get("near_expiry_documents", [])),
            ):
                for row in rows:
                    writer.writerow(
                        [
                            row.get("dni", ""),
                            row.get("collaborator", ""),
                            row.get("enablement_type", ""),
                            row.get("unit", ""),
                            row.get("expiry_date", ""),
                            condition,
                        ]
                    )
        return output
