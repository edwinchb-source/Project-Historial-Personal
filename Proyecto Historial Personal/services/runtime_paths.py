from __future__ import annotations

import os
import platform
import shutil
import sqlite3
import sys
from pathlib import Path
from typing import Dict

from config.version import APP_DATA_FOLDER

_APP_FOLDER = APP_DATA_FOLDER


def esta_empaquetada() -> bool:
    """Indica si la aplicación se está ejecutando desde PyInstaller."""
    return bool(getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"))


def resource_root() -> Path:
    """Raíz de recursos de solo lectura incluidos con la aplicación."""
    if esta_empaquetada():
        return Path(getattr(sys, "_MEIPASS")).resolve()
    return Path(__file__).resolve().parent.parent


def data_root() -> Path:
    """Carpeta escribible que conserva la base, respaldos, logs y exportaciones."""
    override = os.environ.get("MAININ_WORKFORCE_DATA_DIR", "").strip()
    if override:
        return Path(override).expanduser().resolve()

    # En desarrollo se conserva el comportamiento histórico del proyecto.
    if not esta_empaquetada():
        return resource_root()

    sistema = platform.system().lower()
    home = Path.home()
    if sistema == "darwin":
        return home / "Library" / "Application Support" / _APP_FOLDER
    if sistema == "windows":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else home / "AppData" / "Roaming"
        return base / _APP_FOLDER

    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else home / ".local" / "share"
    return base / "mainin-workforce-planner"


def database_dir() -> Path:
    return data_root() / "database"


def database_path() -> Path:
    """Ruta de la base operativa activa.

    MAININ_WORKFORCE_DATABASE_PATH permite que los módulos analíticos de la
    Etapa 8 trabajen sobre un espejo central de solo lectura sin cambiar la
    carpeta general de exportaciones, respaldos o logs.
    """
    override = os.environ.get("MAININ_WORKFORCE_DATABASE_PATH", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return database_dir() / "dbhistorial.db"


def backups_dir() -> Path:
    return data_root() / "backups"


def exports_dir() -> Path:
    return data_root() / "exports"


def logs_dir() -> Path:
    return data_root() / "logs"


def templates_dir() -> Path:
    return resource_root() / "templates"


def assets_dir() -> Path:
    return resource_root() / "assets"


def preparar_entorno() -> Dict[str, Path]:
    """Crea carpetas de trabajo y prepara la base de usuario en el primer inicio."""
    rutas = {
        "recursos": resource_root(),
        "datos": data_root(),
        "database": database_dir(),
        "base": database_path(),
        "backups": backups_dir(),
        "exports": exports_dir(),
        "logs": logs_dir(),
        "templates": templates_dir(),
        "assets": assets_dir(),
    }
    for clave in ("datos", "database", "backups", "exports", "logs"):
        rutas[clave].mkdir(parents=True, exist_ok=True)

    destino = rutas["base"]
    if not destino.exists():
        semilla = resource_root() / "database" / "dbhistorial.db"
        if semilla.exists() and semilla.resolve() != destino.resolve():
            shutil.copy2(semilla, destino)
        else:
            with sqlite3.connect(destino):
                pass

    return rutas


def descripcion_entorno() -> Dict[str, str]:
    rutas = preparar_entorno()
    return {
        "empaquetada": "SI" if esta_empaquetada() else "NO",
        "recursos": str(rutas["recursos"]),
        "datos": str(rutas["datos"]),
        "base": str(rutas["base"]),
        "backups": str(rutas["backups"]),
        "exports": str(rutas["exports"]),
        "logs": str(rutas["logs"]),
    }
