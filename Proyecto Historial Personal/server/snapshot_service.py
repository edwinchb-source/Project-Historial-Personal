from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.orm import Session

from server.catalog_service import CentralCatalogService
from server.technical_catalog_service import CentralTechnicalCatalogService
from server.workforce_service import CentralWorkforceService


class CentralSnapshotService:
    """Construye una fotografía consistente para módulos derivados.

    Todas las listas se obtienen dentro de la misma sesión de base central. El
    cliente Desktop puede usar esta fotografía para consultas, ranking,
    calidad, reportes y planificación sin abrir la base SQLite operativa.
    """

    @classmethod
    def build(cls, db: Session) -> Dict[str, Any]:
        return {
            "clients": CentralCatalogService.list(db, "clientes", "", True),
            "units": CentralCatalogService.list(db, "unidades", "", True),
            "contracts": CentralCatalogService.list(db, "contratos", "", True),
            "specialties": CentralCatalogService.list(db, "especialidades", "", True),
            "positions": CentralCatalogService.list(db, "cargos", "", True),
            "equipment": CentralTechnicalCatalogService.list_equipment(db, "", True),
            "activities": CentralTechnicalCatalogService.list_activities(db, "", True),
            "projects": CentralWorkforceService.list_projects(db, "", True),
            "collaborators": CentralWorkforceService.list_collaborators(db, "", True),
            "participations": CentralWorkforceService.list_participations(
                db,
                query="",
                collaborator_id=None,
                project_id=None,
                include_inactive=True,
            ),
            "certification_types": CentralWorkforceService.list_certification_types(
                db, "", True
            ),
            "certifications": CentralWorkforceService.list_certifications(
                db,
                query="",
                collaborator_id=None,
                include_inactive=True,
            ),
        }
