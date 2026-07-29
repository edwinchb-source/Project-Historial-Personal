from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.local_server_manager import LocalServerManager


def main() -> int:
    parser = argparse.ArgumentParser(description="Gestiona el servidor local de prueba MAININ.")
    parser.add_argument("action", choices=["status", "prepare", "start", "stop", "test-mode", "local-mode"])
    args = parser.parse_args()

    if args.action == "status":
        result = LocalServerManager.status().as_dict()
    elif args.action == "prepare":
        result = LocalServerManager.prepare_test_database(reset=True)
    elif args.action == "start":
        result = LocalServerManager.start().as_dict()
    elif args.action == "stop":
        result = LocalServerManager.stop(force=True).as_dict()
    elif args.action == "test-mode":
        LocalServerManager.activate_test_mode()
        result = {"status": "ok", "mode": "PRUEBA_CENTRAL"}
    else:
        LocalServerManager.activate_local_mode()
        result = {"status": "ok", "mode": "LOCAL"}

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
