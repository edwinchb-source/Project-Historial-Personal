from __future__ import annotations

import json
import sys

from services.api_client import ApiConnectionError, MaininApiClient
from services.connection_config import ConnectionConfigService


def main() -> int:
    config = ConnectionConfigService.load()
    print(f"Modo configurado: {config.mode}")
    print(f"API: {config.api_url}")
    try:
        data = MaininApiClient(config).health()
    except ApiConnectionError as error:
        print(f"CONEXIÓN CENTRAL: ERROR\n{error}")
        return 1
    print("CONEXIÓN CENTRAL: OK")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
