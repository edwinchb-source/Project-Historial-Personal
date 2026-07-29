# MAININ Workforce Planner — Arquitectura Central 3.0, Etapa 2

## Estado de esta entrega

La aplicación de escritorio permanece en modo `LOCAL`. Esta etapa incorpora la base técnica para migrar y exponer de forma central los catálogos maestros y la seguridad, sin cambiar todavía las pantallas operativas.

## Componentes incorporados

- Modelos SQLAlchemy compatibles con SQLite de transición y PostgreSQL.
- Migración idempotente desde `dbhistorial.db`.
- Usuarios, roles, permisos y relaciones en la base central.
- Autenticación central con respaldo temporal en SQLite legado.
- API de clientes, unidades mineras, contratos, especialidades y cargos.
- Lectura protegida por permisos de módulo.
- Escritura central restringida al rol Administrador durante alpha2.
- Auditoría de altas y modificaciones realizadas por API.
- Métodos de cliente remoto preparados para los cinco catálogos.

## Tablas centrales nuevas

- `central_user`
- `central_role`
- `central_permission`
- `central_user_role`
- `central_role_permission`
- `central_client`
- `central_mining_unit`
- `central_contract`
- `central_specialty`
- `central_position`
- `central_migration_run`

## Migración

El script `scripts/migrar_sqlite_a_central.py` acepta dos modos:

```bash
python3 scripts/migrar_sqlite_a_central.py --dry-run
```

Valida y cuenta sin escribir.

```bash
python3 scripts/migrar_sqlite_a_central.py
```

Migra hacia la base central configurada en `MAININ_DATABASE_URL`.

No ejecutar la migración real hasta definir el equipo servidor y crear el respaldo operativo solicitado.

## Siguiente etapa

La Etapa 3 migrará proyectos, colaboradores, experiencias y certificaciones; después se cambiarán las vistas de escritorio para consumir la API.
