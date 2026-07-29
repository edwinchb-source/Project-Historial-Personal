# MAININ Workforce Planner — Arquitectura Central 3.0, Etapa 7

## Objetivo

Centralizar en modo de prueba de solo lectura el catálogo técnico, colaboradores, proyectos, experiencias, certificaciones y administración, manteniendo SQLite completamente aislado cuando la sesión usa PostgreSQL.

## Versión

- Escritorio: `Desktop 3.4 · Base central 3.0`.
- API: `3.0-alpha7`.
- Motor central: PostgreSQL 16.

## Módulos centrales disponibles

- Clientes, unidades mineras, contratos, especialidades y cargos.
- Catálogo técnico: equipos y actividades.
- Proyectos.
- Colaboradores.
- Experiencias.
- Certificaciones.
- Administración: usuarios, roles y auditoría en consulta.

## Protección operativa

- `LOCAL`: trabaja únicamente con SQLite.
- `PRUEBA_CENTRAL`: consulta únicamente PostgreSQL y bloquea toda escritura.
- `REMOTE`: continúa deshabilitado para uso productivo hasta completar validaciones de escritura, concurrencia y acceso HTTPS.

## Migración

La migración idempotente se vuelve a ejecutar para crear y cargar las tablas centrales de equipos y actividades técnicas. SQLite permanece sin modificaciones.
