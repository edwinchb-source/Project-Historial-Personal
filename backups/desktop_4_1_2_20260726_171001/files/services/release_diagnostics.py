from __future__ import annotations

import os
import platform
import tempfile
from pathlib import Path
from typing import Any, Dict, List

from config.version import APP_NAME, DISPLAY_VERSION, VERSION
from services.connection_config import ConnectionConfigService
from services.runtime_paths import (
    assets_dir,
    backups_dir,
    data_root,
    esta_empaquetada,
    exports_dir,
    logs_dir,
    preparar_entorno,
    resource_root,
    templates_dir,
)


class ReleaseDiagnostics:
    """Diagnóstico no destructivo para una instalación Desktop distribuible."""

    REQUIRED_TEMPLATE_NAMES = (
        "plantilla_colaboradores.xlsx",
        "plantilla_experiencias.xlsx",
    )

    @classmethod
    def _check_directory(
        cls,
        name: str,
        directory: Path,
        *,
        writable: bool,
    ) -> Dict[str, Any]:
        item: Dict[str, Any] = {
            "name": name,
            "path": str(directory),
            "status": "OK",
            "detail": "Disponible",
        }
        if not directory.exists():
            item["status"] = "ERROR"
            item["detail"] = "No existe"
            return item
        if not directory.is_dir():
            item["status"] = "ERROR"
            item["detail"] = "La ruta no es una carpeta"
            return item
        if writable:
            try:
                with tempfile.NamedTemporaryFile(
                    prefix=".mainin_write_test_",
                    dir=directory,
                    delete=True,
                ):
                    pass
            except OSError as error:
                item["status"] = "ERROR"
                item["detail"] = f"Sin permiso de escritura: {error}"
        return item

    @classmethod
    def _check_resources(cls) -> List[Dict[str, Any]]:
        checks: List[Dict[str, Any]] = []
        checks.append(
            cls._check_directory(
                "Recursos",
                resource_root(),
                writable=False,
            )
        )
        checks.append(
            cls._check_directory(
                "Plantillas",
                templates_dir(),
                writable=False,
            )
        )
        checks.append(
            cls._check_directory(
                "Activos",
                assets_dir(),
                writable=False,
            )
        )
        for filename in cls.REQUIRED_TEMPLATE_NAMES:
            path = templates_dir() / filename
            checks.append(
                {
                    "name": filename,
                    "path": str(path),
                    "status": "OK" if path.is_file() else "ERROR",
                    "detail": "Disponible" if path.is_file() else "No existe",
                }
            )
        return checks

    @classmethod
    def _check_server(cls, config) -> Dict[str, Any]:
        if not config.is_central:
            return {
                "name": "Servidor central",
                "path": config.api_url,
                "status": "WARNING",
                "detail": "El cliente está configurado en modo local",
            }
        try:
            from services.api_client import MaininApiClient

            response = MaininApiClient(config).health()
            status = str(response.get("status") or "").strip().lower()
            if status not in {"ok", "healthy"}:
                return {
                    "name": "Servidor central",
                    "path": config.api_url,
                    "status": "WARNING",
                    "detail": f"Respuesta recibida sin estado saludable: {response}",
                }
            return {
                "name": "Servidor central",
                "path": config.api_url,
                "status": "OK",
                "detail": "API disponible",
            }
        except Exception as error:
            return {
                "name": "Servidor central",
                "path": config.api_url,
                "status": "ERROR",
                "detail": str(error),
            }

    @classmethod
    def run(cls, *, check_server: bool = False) -> Dict[str, Any]:
        preparar_entorno()
        config = ConnectionConfigService.load()
        checks = [
            cls._check_directory("Datos", data_root(), writable=True),
            cls._check_directory("Respaldos", backups_dir(), writable=True),
            cls._check_directory("Exportaciones", exports_dir(), writable=True),
            cls._check_directory("Logs", logs_dir(), writable=True),
        ]
        checks.extend(cls._check_resources())

        identity_status = (
            "OK"
            if config.device_code.startswith("MAININ-")
            and bool(config.device_name.strip())
            else "ERROR"
        )
        checks.append(
            {
                "name": "Identidad del equipo",
                "path": str(ConnectionConfigService.config_path()),
                "status": identity_status,
                "detail": (
                    f"{config.device_name} · {config.device_code}"
                    if identity_status == "OK"
                    else "Identidad incompleta"
                ),
            }
        )
        if check_server:
            checks.append(cls._check_server(config))

        errors = sum(item["status"] == "ERROR" for item in checks)
        warnings = sum(item["status"] == "WARNING" for item in checks)
        return {
            "application": APP_NAME,
            "version": VERSION,
            "display_version": DISPLAY_VERSION,
            "packaged": esta_empaquetada(),
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "pid": os.getpid(),
            "mode": config.mode,
            "api_url": config.api_url,
            "data_root": str(data_root()),
            "resource_root": str(resource_root()),
            "status": "ERROR" if errors else ("WARNING" if warnings else "OK"),
            "errors": errors,
            "warnings": warnings,
            "checks": checks,
        }
