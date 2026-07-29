from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import Any, Dict


class DesktopPlanAdapter:
    """Convierte planes Desktop al formato canónico compartido con la PWA."""

    SCHEMA_VERSION = "desktop-4.0"

    @staticmethod
    def _person_by_dni(state: Dict[str, Any]) -> dict[str, dict]:
        return {
            str(row.get("dni") or ""): row
            for row in state.get("candidatos", [])
            if row.get("dni")
        }

    @classmethod
    def to_snapshot(cls, state: Dict[str, Any]) -> Dict[str, Any]:
        people = cls._person_by_dni(state)
        activities = []
        activity_index = {}

        for activity in state.get("actividades", []):
            requirements = activity.get("requerimientos") or []
            for requirement in requirements:
                canonical_id = f"{activity.get('id')}::{requirement.get('id')}"
                canonical = {
                    "id": canonical_id,
                    "source_activity_id": activity.get("id"),
                    "source_requirement_id": requirement.get("id"),
                    "code": activity.get("codigo") or "",
                    "crew": activity.get("area") or activity.get("turno") or "Sin cuadrilla",
                    "name": activity.get("nombre") or "",
                    "clientId": activity.get("id_cliente"),
                    "unitId": activity.get("id_unidad"),
                    "projectId": activity.get("id_proyecto"),
                    "positionId": requirement.get("id_cargo"),
                    "specialtyId": requirement.get("id_especialidad"),
                    "certId": None,
                    "quantity": int(requirement.get("cantidad") or 0),
                    "start": activity.get("fecha_inicio") or "",
                    "end": activity.get("fecha_fin") or "",
                    "shift": activity.get("turno") or "",
                    "criticality": activity.get("criticidad") or "",
                    "position_name": requirement.get("cargo") or "",
                    "specialty_name": requirement.get("especialidad") or "",
                }
                activities.append(canonical)
                activity_index[
                    (str(activity.get("id")), str(requirement.get("id")))
                ] = canonical

        assignments = []
        for assignment in state.get("asignaciones", []):
            person = people.get(str(assignment.get("dni") or ""), {})
            canonical_activity = activity_index.get(
                (
                    str(assignment.get("actividad_id")),
                    str(assignment.get("requerimiento_id")),
                )
            )
            if canonical_activity is None:
                continue
            collaborator_id = (
                assignment.get("id_colaborador")
                or person.get("id_colaborador")
                or person.get("id_collaborator")
            )
            assignments.append(
                {
                    "id_collaborator": collaborator_id,
                    "dni": assignment.get("dni") or person.get("dni") or "",
                    "full_name": (
                        assignment.get("colaborador")
                        or person.get("nombre")
                        or person.get("full_name")
                        or ""
                    ),
                    "score": assignment.get("compatibilidad") or assignment.get("puntaje") or "",
                    "activity": deepcopy(canonical_activity),
                    "source_assignment_id": assignment.get("id"),
                }
            )

        candidate_pool = []
        for person in state.get("candidatos", []):
            collaborator_id = person.get("id_colaborador") or person.get("id_collaborator")
            if not collaborator_id:
                continue
            candidate_pool.append(
                {
                    "id_collaborator": collaborator_id,
                    "dni": person.get("dni") or "",
                    "full_name": person.get("nombre") or person.get("full_name") or "",
                    "email": person.get("correo") or person.get("email") or "",
                    "phone": person.get("telefono") or person.get("phone") or "",
                }
            )

        return {
            "schema_version": cls.SCHEMA_VERSION,
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "activities": activities,
            "assignments": assignments,
            "candidate_pool": candidate_pool,
            "desktop_state": deepcopy(state),
        }

    @classmethod
    def from_snapshot(cls, snapshot: Dict[str, Any]) -> Dict[str, Any]:
        desktop_state = snapshot.get("desktop_state")
        if isinstance(desktop_state, dict):
            return deepcopy(desktop_state)

        activities = []
        for item in snapshot.get("activities", []):
            activity_id = str(item.get("id") or "")
            requirement_id = f"REQ-{activity_id}"
            activities.append(
                {
                    "id": f"ACT-{activity_id}",
                    "codigo": item.get("code") or "",
                    "nombre": item.get("name") or "",
                    "descripcion": "",
                    "fecha_inicio": item.get("start") or item.get("start_date") or "",
                    "fecha_fin": item.get("end") or item.get("end_date") or "",
                    "turno": item.get("shift") or "AMBOS",
                    "cliente": "",
                    "unidad": "",
                    "area": item.get("crew") or "",
                    "criticidad": item.get("criticality") or "MEDIA",
                    "observaciones": "",
                    "requerimientos": [
                        {
                            "id": requirement_id,
                            "cargo": item.get("position_name") or "Cargo no especificado",
                            "especialidad": item.get("specialty_name") or "",
                            "cantidad": int(item.get("quantity") or 0),
                            "nivel_minimo": "",
                        }
                    ],
                }
            )

        people = []
        for row in snapshot.get("candidate_pool", []):
            people.append(
                {
                    "id": f"CAN-{row.get('id_collaborator')}",
                    "id_colaborador": row.get("id_collaborator"),
                    "dni": row.get("dni") or "",
                    "nombre": row.get("full_name") or "",
                    "encontrado": True,
                    "estado_bd": "ACTIVO",
                    "categoria": "T4",
                    "categoria_auto": "T4",
                    "fuente_categoria": "CENTRAL",
                    "participaciones": 0,
                    "dias": 0,
                    "desempeno": 0,
                    "cargos": {},
                    "especialidades": {},
                    "clientes": {},
                    "unidades": {},
                    "texto_historial": "",
                    "asignaciones": [],
                    "score_operativo": 0,
                    "confianza_datos": 0,
                    "completitud_datos": 0,
                }
            )

        people_by_id = {
            int(row["id_colaborador"]): row
            for row in people
            if row.get("id_colaborador")
        }
        activity_by_source = {
            str(source.get("id")): converted
            for source, converted in zip(snapshot.get("activities", []), activities)
        }
        assignments = []
        for row in snapshot.get("assignments", []):
            source_activity = row.get("activity") or {}
            activity = activity_by_source.get(str(source_activity.get("id")))
            if activity is None:
                continue
            requirement = activity["requerimientos"][0]
            person = people_by_id.get(int(row.get("id_collaborator") or 0), {})
            assignments.append(
                {
                    "id": row.get("source_assignment_id") or f"ASI-{len(assignments) + 1}",
                    "slot_id": "",
                    "actividad_id": activity["id"],
                    "actividad_codigo": activity["codigo"],
                    "actividad_nombre": activity["nombre"],
                    "fecha_inicio": activity["fecha_inicio"],
                    "fecha_fin": activity["fecha_fin"],
                    "turno": activity["turno"],
                    "requerimiento_id": requirement["id"],
                    "cargo_requerido": requirement["cargo"],
                    "especialidad_requerida": requirement["especialidad"],
                    "nivel_minimo": "",
                    "dni": row.get("dni") or person.get("dni") or "",
                    "colaborador": row.get("full_name") or person.get("nombre") or "",
                    "categoria": "T4",
                    "participaciones": 0,
                    "dias": 0,
                    "desempeno": 0,
                    "puntaje": row.get("score") or 0,
                    "compatibilidad": row.get("score") or 0,
                    "confianza": 0,
                    "riesgo": "",
                    "score_operativo": 0,
                    "completitud_datos": 0,
                    "factores": {},
                    "alertas": [],
                    "observacion": "Plan recuperado desde la plataforma central.",
                    "bloqueado": False,
                    "manual": False,
                }
            )

        return {
            "nombre_plan": "",
            "descripcion_plan": "",
            "archivo_candidatos": "",
            "actividades": activities,
            "candidatos": people,
            "candidatos_observados": [],
            "asignaciones": assignments,
            "vacantes": [],
            "resumen": {},
        }
