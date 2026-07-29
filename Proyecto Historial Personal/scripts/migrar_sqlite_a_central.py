from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from server.database import CentralDatabase
from server.migration import LegacySQLiteMigrator
from server.settings import ServerSettings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Migra catálogos y seguridad desde SQLite hacia la base central 3.0."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help="Ruta a dbhistorial.db. Por defecto usa la base operativa detectada.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Valida y cuenta registros sin escribir en la base central.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    settings = ServerSettings.load()
    source = (args.source or settings.legacy_sqlite_path).expanduser().resolve()
    db = CentralDatabase(settings)
    summary = LegacySQLiteMigrator(db, source).migrate(dry_run=args.dry_run)
    print(json.dumps(summary.as_dict(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
