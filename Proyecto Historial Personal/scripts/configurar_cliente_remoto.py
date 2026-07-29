from __future__ import annotations

import argparse

from services.connection_config import ConnectionConfigService


def main() -> None:
    parser = argparse.ArgumentParser(description="Configura el modo de conexión de MAININ Workforce Planner.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--local", action="store_true", help="Mantener la base SQLite local.")
    group.add_argument("--api", help="URL HTTPS de la API central.")
    parser.add_argument("--timeout", type=int, default=8, help="Tiempo de espera en segundos.")
    args = parser.parse_args()

    if args.local:
        config = ConnectionConfigService.configure_local()
    else:
        config = ConnectionConfigService.configure_remote(args.api, args.timeout)

    print("Configuración guardada:")
    print(f"  modo: {config.mode}")
    print(f"  API: {config.api_url}")
    print(f"  dispositivo: {config.device_code}")
    print(f"  archivo: {ConnectionConfigService.config_path()}")


if __name__ == "__main__":
    main()
