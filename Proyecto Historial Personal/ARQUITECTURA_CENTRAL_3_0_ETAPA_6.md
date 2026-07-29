# MAININ Workforce Planner — Arquitectura Central 3.0, Etapa 6

## Objetivo

Sustituir la base central SQLite de transición por PostgreSQL 16 en el equipo servidor, manteniendo la base operativa SQLite sin modificaciones y sin publicar todavía la API en internet.

## Estado posterior a la etapa

- Escritorio: `Desktop 3.3 · Base central 3.0`.
- Modo de operación del escritorio: `LOCAL` hasta que se autorice la prueba central.
- API: `http://127.0.0.1:8765`.
- Base central: PostgreSQL local.
- Base operativa SQLite: conservada.
- Puerto PostgreSQL 5432: no se publica en internet.
- Acceso remoto: todavía no habilitado.

## Scripts

- `scripts/instalar_postgresql_local_macos.sh`
- `scripts/verificar_postgresql_local_macos.sh`
- `scripts/migrar_a_postgresql_local_macos.sh`
- `scripts/crear_respaldo_postgresql_macos.sh`

## Datos confidenciales

Las credenciales se guardan en:

`~/Library/Application Support/MAININ Workforce Planner/server/postgresql.env`

El archivo se crea con permisos restringidos y no debe compartirse, enviarse por correo ni subirse al repositorio.
