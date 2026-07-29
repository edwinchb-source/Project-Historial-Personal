from __future__ import annotations

import json
import socket
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

from services.connection_config import ConnectionConfig, ConnectionConfigService


class ApiConnectionError(RuntimeError):
    pass


class MaininApiClient:
    def __init__(self, config: Optional[ConnectionConfig] = None):
        self.config = config or ConnectionConfigService.load()
        self.access_token = ""
        self.refresh_token = ""

    def _request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        authenticated: bool = False,
    ) -> Any:
        url = self.config.api_url.rstrip("/") + path
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": f"MAININ-Workforce/{self.config.app_version}",
        }
        if authenticated:
            if not self.access_token:
                raise ApiConnectionError("No existe una sesión central activa.")
            headers["Authorization"] = f"Bearer {self.access_token}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(url, data=data, method=method.upper(), headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                body = response.read().decode("utf-8")
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as error:
            try:
                body = json.loads(error.read().decode("utf-8"))
                detalle = body.get("detail") or str(body)
            except Exception:
                detalle = str(error)
            raise ApiConnectionError(f"Servidor respondió {error.code}: {detalle}") from error
        except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as error:
            raise ApiConnectionError(f"No se pudo conectar con {self.config.api_url}: {error}") from error
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ApiConnectionError("El servidor devolvió una respuesta inválida.") from error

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

    def me(self) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/auth/me", authenticated=True)

    def logout(self) -> Dict[str, Any]:
        if not self.access_token:
            return {"status": "ok"}
        result = self._request(
            "POST",
            "/api/v1/auth/logout",
            {"refresh_token": self.refresh_token},
            authenticated=True,
        )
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

    def list_central_users(self) -> list[Dict[str, Any]]:
        return self._request("GET", "/api/v1/security/users", authenticated=True)

    def list_central_roles(self) -> list[Dict[str, Any]]:
        return self._request("GET", "/api/v1/security/roles", authenticated=True)
