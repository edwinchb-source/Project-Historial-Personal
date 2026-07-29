from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from server.database import CentralDatabase
from server.migration import LegacySQLiteMigrator
from server.settings import ServerSettings


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Prepara una base central SQLite de prueba.")
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--reset", action="store_true")
    return p


def main() -> int:
    args = parser().parse_args()
    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"No existe la base operativa: {source}")

    settings = ServerSettings.load()
    central_url = settings.database_url
    prefix = "sqlite:///"
    if not central_url.startswith(prefix):
        raise RuntimeError("La preparación de prueba solo admite SQLite central de transición.")
    target = Path(central_url[len(prefix):]).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    backup = ""
    if target.exists() and args.reset:
        backups = target.parent / "backups"
        backups.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = backups / f"mainin_server_antes_prueba_{stamp}.db"
        shutil.copy2(target, backup_path)
        backup = str(backup_path)
        target.unlink()

    db = CentralDatabase(settings)
    db.initialize()
    migrator = LegacySQLiteMigrator(db, source)
    preview = migrator.migrate(dry_run=True).as_dict()
    result = migrator.migrate(dry_run=False).as_dict()
    payload = {
        "status": "ok",
        "source": str(source),
        "target": str(target),
        "backup": backup,
        "preview": preview,
        "migration": result,
        "source_unchanged": True,
        "profile": "LOCAL_TEST",
    }
    report = settings.data_dir / "ultima_migracion_prueba.json"
    report.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
