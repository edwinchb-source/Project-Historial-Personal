from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
from typing import Any, Dict

from sqlalchemy.engine import make_url

from server.database import CentralDatabase
from server.settings import ServerSettings


class CentralBackupError(RuntimeError):
    pass


class CentralBackupService:
    """Respaldos de la base central sin exponer credenciales al cliente."""

    EXTENSIONS = {".dump", ".db", ".sqlite", ".sqlite3"}

    def __init__(self, settings: ServerSettings, central_db: CentralDatabase):
        self.settings = settings
        self.central_db = central_db
        self.directory = Path(settings.data_dir) / "backups"
        self.directory.mkdir(parents=True, exist_ok=True)

    def list(self) -> list[Dict[str, Any]]:
        items = []
        for path in sorted(
            (p for p in self.directory.iterdir() if p.is_file() and p.suffix.lower() in self.EXTENSIONS),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        ):
            stat = path.stat()
            items.append(
                {
                    "name": path.name,
                    "size_bytes": int(stat.st_size),
                    "created_at": datetime.fromtimestamp(
                        stat.st_mtime, tz=timezone.utc
                    ).isoformat(),
                    "engine": self.central_db.engine.dialect.name,
                }
            )
        return items

    def create(self) -> Dict[str, Any]:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        engine = self.central_db.engine.dialect.name
        if engine == "postgresql":
            path = self.directory / f"mainin_workforce_{stamp}.dump"
            self._backup_postgresql(path)
        elif engine == "sqlite":
            path = self.directory / f"mainin_workforce_{stamp}.db"
            self._backup_sqlite(path)
        else:
            raise CentralBackupError(f"Motor de base no soportado para respaldo: {engine}")

        if not path.exists() or path.stat().st_size <= 0:
            raise CentralBackupError("El archivo de respaldo no fue creado correctamente.")
        return next(item for item in self.list() if item["name"] == path.name)

    def _backup_sqlite(self, destination: Path) -> None:
        url = make_url(self.settings.database_url)
        database = url.database
        if not database:
            raise CentralBackupError("La ruta SQLite central no está configurada.")
        source = Path(database).expanduser().resolve()
        if not source.exists():
            raise CentralBackupError("No existe la base SQLite central.")
        with sqlite3.connect(source) as src, sqlite3.connect(destination) as dst:
            src.backup(dst)
            integrity = dst.execute("PRAGMA integrity_check").fetchone()[0]
            if str(integrity).lower() != "ok":
                raise CentralBackupError("El respaldo SQLite no superó la verificación de integridad.")

    def _backup_postgresql(self, destination: Path) -> None:
        url = make_url(self.settings.database_url)
        candidates = [
            shutil.which("pg_dump"),
            "/opt/homebrew/opt/postgresql@16/bin/pg_dump",
            "/usr/local/opt/postgresql@16/bin/pg_dump",
            "/usr/local/bin/pg_dump",
        ]
        executable = next((item for item in candidates if item and Path(item).exists()), None)
        if not executable:
            raise CentralBackupError("No se encontró pg_dump de PostgreSQL 16.")

        env = os.environ.copy()
        if url.password:
            env["PGPASSWORD"] = url.password
        command = [
            str(executable),
            "--format=custom",
            "--no-owner",
            "--no-privileges",
            "--host",
            str(url.host or "127.0.0.1"),
            "--port",
            str(url.port or 5432),
            "--username",
            str(url.username or ""),
            "--file",
            str(destination),
            str(url.database or ""),
        ]
        result = subprocess.run(
            command,
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode != 0:
            destination.unlink(missing_ok=True)
            detail = (result.stderr or result.stdout or "Error desconocido").strip()
            raise CentralBackupError(f"pg_dump no pudo crear el respaldo: {detail}")
