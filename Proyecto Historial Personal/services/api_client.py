from __future__ import annotations

import json
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Dict, Optional

import truststore

from services.connection_config import ConnectionConfig, ConnectionConfigService


class ApiConnectionError(RuntimeError):
    """Error de comunicación o respuesta de la API central."""

    def __init__(self, message: str, *, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class MaininApiClient:
    def __init__(self, config: Optional[ConnectionConfig] = None):
        self.config = config or ConnectionConfigService.load()
        self.access_token = ""
        self.refresh_token = ""
        # Chrome y Edge validan HTTPS con el almacén de Windows. El cliente
        # usa la misma fuente de confianza sin desactivar la validación SSL.
        self.ssl_context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

    def _request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        authenticated: bool = False,
        *,
        allow_refresh: bool = True,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Any:
        try:
            return self._request_once(
                method, path, payload, authenticated, extra_headers=extra_headers
            )
        except ApiConnectionError as error:
            if (
                authenticated
                and allow_refresh
                and error.status_code == 401
                and self.refresh_token
            ):
                self.refresh_access_token()
                return self._request_once(
                    method, path, payload, authenticated, extra_headers=extra_headers
                )
            raise

    def _request_once(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]],
        authenticated: bool,
        *,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Any:
        url = self.config.api_url.rstrip("/") + path
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": f"MAININ-Workforce/{self.config.app_version}",
        }
        hostname = (urllib.parse.urlparse(self.config.api_url).hostname or "").lower()
        if hostname.endswith((
            ".ngrok-free.app",
            ".ngrok-free.dev",
            ".ngrok.app",
            ".ngrok.io",
        )):
            headers["ngrok-skip-browser-warning"] = "1"
        if authenticated:
            if not self.access_token:
                raise ApiConnectionError("No existe una sesión central activa.")
            headers["Authorization"] = f"Bearer {self.access_token}"

        if method.upper() in {"POST", "PUT", "PATCH", "DELETE"} and self.config.is_remote:
            headers["X-MAININ-Write-Mode"] = "REMOTE"
            headers["X-Operation-ID"] = uuid.uuid4().hex
        if extra_headers:
            headers.update({str(k): str(v) for k, v in extra_headers.items()})

        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            url,
            data=data,
            method=method.upper(),
            headers=headers,
        )
        try:
            with urllib.request.urlopen(
                request,
                timeout=self.config.timeout_seconds,
                context=self.ssl_context,
            ) as response:
                body = response.read().decode("utf-8")
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as error:
            try:
                body = json.loads(error.read().decode("utf-8"))
                detalle = body.get("detail") or str(body)
            except Exception:
                detalle = str(error)
            raise ApiConnectionError(
                f"Servidor respondió {error.code}: {detalle}",
                status_code=int(error.code),
            ) from error
        except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as error:
            raise ApiConnectionError(
                f"No se pudo conectar con {self.config.api_url}: {error}"
            ) from error
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ApiConnectionError(
                "El servidor devolvió una respuesta inválida."
            ) from error

    def health(self) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/health")

    def login(self, username: str, password: str) -> Dict[str, Any]:
        payload = {
            "username": username,
            "password": password,
            "device": {
                "code": self.config.device_code,
                "name": self.config.device_name,
                "operating_system": self.config.operating_system,
                "app_version": self.config.app_version,
            },
        }
        data = self._request("POST", "/api/v1/auth/login", payload)
        self.access_token = str(data.get("access_token") or "")
        self.refresh_token = str(data.get("refresh_token") or "")
        return data

    def refresh_access_token(self) -> str:
        if not self.refresh_token:
            raise ApiConnectionError("No existe un token de renovación disponible.")
        data = self._request(
            "POST",
            "/api/v1/auth/refresh",
            {"refresh_token": self.refresh_token},
            allow_refresh=False,
        )
        self.access_token = str(data.get("access_token") or "")
        if not self.access_token:
            raise ApiConnectionError("El servidor no devolvió un token de acceso.")
        return self.access_token

    def me(self) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/auth/me", authenticated=True)

    def logout(self) -> Dict[str, Any]:
        if not self.access_token:
            self.refresh_token = ""
            return {"status": "ok"}
        try:
            result = self._request(
                "POST",
                "/api/v1/auth/logout",
                {"refresh_token": self.refresh_token},
                authenticated=True,
                allow_refresh=False,
            )
        finally:
            self.access_token = ""
            self.refresh_token = ""
        return result

    def list_catalog(
        self,
        catalog: str,
        query: str = "",
        include_inactive: bool = False,
    ) -> list[Dict[str, Any]]:
        params = urllib.parse.urlencode(
            {
                "q": query,
                "include_inactive": "true" if include_inactive else "false",
            }
        )
        return self._request(
            "GET",
            f"/api/v1/catalogs/{catalog}?{params}",
            authenticated=True,
        )

    def get_catalog(self, catalog: str, record_id: int) -> Dict[str, Any]:
        return self._request(
            "GET",
            f"/api/v1/catalogs/{catalog}/{int(record_id)}",
            authenticated=True,
        )

    def create_catalog(self, catalog: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/catalogs/{catalog}",
            payload,
            authenticated=True,
        )

    def update_catalog(
        self,
        catalog: str,
        record_id: int,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._request(
            "PATCH",
            f"/api/v1/catalogs/{catalog}/{int(record_id)}",
            payload,
            authenticated=True,
        )

    def list_devices(self) -> list[Dict[str, Any]]:
        return self._request("GET", "/api/v1/devices", authenticated=True)

    def update_device_status(self, device_code: str, status: str) -> Dict[str, Any]:
        return self._request(
            "PATCH",
            f"/api/v1/devices/{urllib.parse.quote(device_code, safe='')}",
            {"status": status},
            authenticated=True,
        )

    def list_central_users(self) -> list[Dict[str, Any]]:
        return self._request("GET", "/api/v1/security/users", authenticated=True)

    def list_central_roles(self) -> list[Dict[str, Any]]:
        return self._request("GET", "/api/v1/security/roles", authenticated=True)

    def get_central_user(self, user_id: int) -> Dict[str, Any]:
        return self._request(
            "GET",
            f"/api/v1/security/users/{int(user_id)}",
            authenticated=True,
        )

    def create_central_user(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/security/users",
            payload,
            authenticated=True,
        )

    def update_central_user(self, user_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "PATCH",
            f"/api/v1/security/users/{int(user_id)}",
            payload,
            authenticated=True,
        )

    def reset_central_user_password(
        self,
        user_id: int,
        password: str,
        revoke_sessions: bool = True,
    ) -> Dict[str, Any]:
        return self._request(
            "PATCH",
            f"/api/v1/security/users/{int(user_id)}/password",
            {"password": password, "revoke_sessions": bool(revoke_sessions)},
            authenticated=True,
        )

    def list_central_permissions(self) -> list[Dict[str, Any]]:
        return self._request(
            "GET",
            "/api/v1/security/permissions",
            authenticated=True,
        )

    def get_central_role_permissions(self, role_id: int) -> Dict[str, Any]:
        return self._request(
            "GET",
            f"/api/v1/security/roles/{int(role_id)}/permissions",
            authenticated=True,
        )

    def update_central_role_permissions(
        self,
        role_id: int,
        permission_codes: list[str],
    ) -> Dict[str, Any]:
        return self._request(
            "PUT",
            f"/api/v1/security/roles/{int(role_id)}/permissions",
            {"permission_codes": list(permission_codes)},
            authenticated=True,
        )

    def list_central_sessions(self) -> list[Dict[str, Any]]:
        return self._request(
            "GET",
            "/api/v1/security/sessions",
            authenticated=True,
        )

    def revoke_central_session(self, session_id: int, reason: str = "Revocación administrativa") -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/security/sessions/{int(session_id)}/revoke",
            {"reason": reason},
            authenticated=True,
        )

    def revoke_central_user_sessions(
        self,
        user_id: int,
        reason: str = "Revocación administrativa",
    ) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/security/users/{int(user_id)}/revoke-sessions",
            {"reason": reason},
            authenticated=True,
        )

    def list_central_audit(self, limit: int = 500, query: str = "") -> list[Dict[str, Any]]:
        params = urllib.parse.urlencode({"limit": max(1, min(int(limit), 5000)), "q": query})
        return self._request(
            "GET",
            f"/api/v1/security/audit?{params}",
            authenticated=True,
        )

    def list_technical_equipment(self, query: str = "", include_inactive: bool = False):
        return self._list_resource(
            "/api/v1/technical/equipment",
            q=query,
            include_inactive="true" if include_inactive else "false",
        )

    def get_technical_equipment(self, record_id: int):
        return self._get_resource("/api/v1/technical/equipment", record_id)

    def create_technical_equipment(self, payload: Dict[str, Any]):
        return self._create_resource("/api/v1/technical/equipment", payload)

    def update_technical_equipment(self, record_id: int, payload: Dict[str, Any]):
        return self._update_resource("/api/v1/technical/equipment", record_id, payload)

    def list_technical_activities(self, query: str = "", include_inactive: bool = False):
        return self._list_resource(
            "/api/v1/technical/activities",
            q=query,
            include_inactive="true" if include_inactive else "false",
        )

    def get_technical_activity(self, record_id: int):
        return self._get_resource("/api/v1/technical/activities", record_id)

    def create_technical_activity(self, payload: Dict[str, Any]):
        return self._create_resource("/api/v1/technical/activities", payload)

    def update_technical_activity(self, record_id: int, payload: Dict[str, Any]):
        return self._update_resource("/api/v1/technical/activities", record_id, payload)

    def _list_resource(self, path: str, **params) -> list[Dict[str, Any]]:
        query = urllib.parse.urlencode(
            {key: value for key, value in params.items() if value not in (None, "")}
        )
        suffix = f"?{query}" if query else ""
        return self._request("GET", f"{path}{suffix}", authenticated=True)

    def _get_resource(self, path: str, record_id: int) -> Dict[str, Any]:
        return self._request("GET", f"{path}/{int(record_id)}", authenticated=True)

    def _create_resource(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", path, payload, authenticated=True)

    def _update_resource(
        self,
        path: str,
        record_id: int,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._request(
            "PATCH",
            f"{path}/{int(record_id)}",
            payload,
            authenticated=True,
        )

    def list_projects(self, query: str = "", include_inactive: bool = False):
        return self._list_resource(
            "/api/v1/projects",
            q=query,
            include_inactive="true" if include_inactive else "false",
        )

    def get_project(self, record_id: int):
        return self._get_resource("/api/v1/projects", record_id)

    def create_project(self, payload: Dict[str, Any]):
        return self._create_resource("/api/v1/projects", payload)

    def update_project(self, record_id: int, payload: Dict[str, Any]):
        return self._update_resource("/api/v1/projects", record_id, payload)

    def list_collaborators(self, query: str = "", include_inactive: bool = False):
        return self._list_resource(
            "/api/v1/collaborators",
            q=query,
            include_inactive="true" if include_inactive else "false",
        )

    def get_collaborator(self, record_id: int):
        return self._get_resource("/api/v1/collaborators", record_id)

    def create_collaborator(self, payload: Dict[str, Any]):
        return self._create_resource("/api/v1/collaborators", payload)

    def update_collaborator(self, record_id: int, payload: Dict[str, Any]):
        return self._update_resource("/api/v1/collaborators", record_id, payload)

    def list_participations(
        self,
        query: str = "",
        collaborator_id: int | None = None,
        project_id: int | None = None,
        include_inactive: bool = False,
    ):
        return self._list_resource(
            "/api/v1/participations",
            q=query,
            collaborator_id=collaborator_id,
            project_id=project_id,
            include_inactive="true" if include_inactive else "false",
        )

    def get_participation(self, record_id: int):
        return self._get_resource("/api/v1/participations", record_id)

    def create_participation(self, payload: Dict[str, Any]):
        return self._create_resource("/api/v1/participations", payload)

    def update_participation(self, record_id: int, payload: Dict[str, Any]):
        return self._update_resource("/api/v1/participations", record_id, payload)

    def list_certification_types(self, query: str = "", include_inactive: bool = False):
        return self._list_resource(
            "/api/v1/certification-types",
            q=query,
            include_inactive="true" if include_inactive else "false",
        )

    def get_certification_type(self, record_id: int):
        return self._get_resource("/api/v1/certification-types", record_id)

    def create_certification_type(self, payload: Dict[str, Any]):
        return self._create_resource("/api/v1/certification-types", payload)

    def update_certification_type(self, record_id: int, payload: Dict[str, Any]):
        return self._update_resource("/api/v1/certification-types", record_id, payload)

    def list_certifications(
        self,
        query: str = "",
        collaborator_id: int | None = None,
        include_inactive: bool = False,
    ):
        return self._list_resource(
            "/api/v1/certifications",
            q=query,
            collaborator_id=collaborator_id,
            include_inactive="true" if include_inactive else "false",
        )

    def get_certification(self, record_id: int):
        return self._get_resource("/api/v1/certifications", record_id)

    def create_certification(self, payload: Dict[str, Any]):
        return self._create_resource("/api/v1/certifications", payload)

    def update_certification(self, record_id: int, payload: Dict[str, Any]):
        return self._update_resource("/api/v1/certifications", record_id, payload)

    def derived_snapshot(self) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/api/v1/derived/snapshot",
            authenticated=True,
        )

    def list_central_backups(self) -> list[Dict[str, Any]]:
        return self._request(
            "GET",
            "/api/v1/backups",
            authenticated=True,
        )

    def create_central_backup(self) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/backups",
            {},
            authenticated=True,
        )

    def write_readiness(self) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/api/v1/write/readiness",
            authenticated=True,
        )

    def import_central_batch(
        self,
        analysis: Dict[str, Any],
        update_existing: bool = False,
    ) -> Dict[str, Any]:
        operation_id = uuid.uuid4().hex
        rows = []
        for row in analysis.get("filas", []):
            rows.append({
                "numero_fila": int(row.get("numero_fila") or 0),
                "accion": str(row.get("accion") or ""),
                "valido": bool(row.get("valido")),
                "datos": dict(row.get("datos") or {}),
            })
        payload = {
            "operation_id": operation_id,
            "import_type": str(analysis.get("tipo") or "").strip().upper(),
            "update_existing": bool(update_existing),
            "total_rows": int(analysis.get("total") or len(rows)),
            "rows": rows,
        }
        return self._request(
            "POST",
            "/api/v1/imports/batch",
            payload,
            authenticated=True,
            extra_headers={"X-Operation-ID": operation_id},
        )

    # =====================================================
    # DESKTOP 4.0 · PLANIFICACIÓN, HABILITACIÓN Y DISPONIBILIDAD
    # =====================================================

    def list_plans(self) -> list[Dict[str, Any]]:
        return self._request("GET", "/api/v1/plans", authenticated=True)

    def get_plan(self, plan_id: int) -> Dict[str, Any]:
        return self._request(
            "GET",
            f"/api/v1/plans/{int(plan_id)}",
            authenticated=True,
        )

    def list_plan_versions(self, plan_id: int) -> list[Dict[str, Any]]:
        return self._request(
            "GET",
            f"/api/v1/plans/{int(plan_id)}/versions",
            authenticated=True,
        )

    def create_plan(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/plans",
            payload,
            authenticated=True,
        )

    def update_plan(self, plan_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "PUT",
            f"/api/v1/plans/{int(plan_id)}",
            payload,
            authenticated=True,
        )

    def change_plan_status(
        self,
        plan_id: int,
        status: str,
        change_note: str = "Cambio de estado desde Desktop 4.0",
    ) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/api/v1/plans/{int(plan_id)}/status",
            {
                "status": str(status or "").strip().upper(),
                "change_note": str(change_note or "").strip(),
            },
            authenticated=True,
        )

    def list_enablements(
        self,
        collaborator_id: int | None = None,
    ) -> list[Dict[str, Any]]:
        params = urllib.parse.urlencode(
            {
                "collaborator_id": collaborator_id
                if collaborator_id is not None
                else ""
            }
        )
        suffix = f"?{params}" if collaborator_id is not None else ""
        return self._request(
            "GET",
            f"/api/v1/enablements{suffix}",
            authenticated=True,
        )

    def create_enablement(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/enablements",
            payload,
            authenticated=True,
        )

    def update_enablement(
        self,
        record_id: int,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._request(
            "PUT",
            f"/api/v1/enablements/{int(record_id)}",
            payload,
            authenticated=True,
        )

    def list_availability(
        self,
        collaborator_id: int | None = None,
    ) -> list[Dict[str, Any]]:
        params = urllib.parse.urlencode(
            {
                "collaborator_id": collaborator_id
                if collaborator_id is not None
                else ""
            }
        )
        suffix = f"?{params}" if collaborator_id is not None else ""
        return self._request(
            "GET",
            f"/api/v1/availability{suffix}",
            authenticated=True,
        )

    def create_availability(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/availability",
            payload,
            authenticated=True,
        )

    def update_availability(
        self,
        record_id: int,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._request(
            "PUT",
            f"/api/v1/availability/{int(record_id)}",
            payload,
            authenticated=True,
        )

    def evaluate_eligibility(
        self,
        collaborator_id: int,
        start_date: str,
        end_date: str,
        unit_id: int | None = None,
    ) -> Dict[str, Any]:
        params = {
            "start_date": str(start_date or ""),
            "end_date": str(end_date or ""),
        }
        if unit_id is not None:
            params["unit_id"] = int(unit_id)
        query = urllib.parse.urlencode(params)
        return self._request(
            "GET",
            f"/api/v1/eligibility/{int(collaborator_id)}?{query}",
            authenticated=True,
        )
