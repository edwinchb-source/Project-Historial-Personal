# MAININ Workforce Planner — Arquitectura Central 3.0, Etapa 3

Esta etapa amplía la API central con el núcleo operativo del sistema.

## Componentes incorporados

- Proyectos centrales vinculados con contrato y unidad minera.
- Colaboradores centrales con DNI único.
- Experiencias/participaciones centrales.
- Tipos de certificación centrales.
- Certificaciones por colaborador.
- Validación de relaciones y fechas.
- Control de duplicados y superposiciones de experiencias.
- Migración idempotente desde SQLite.
- Omisión controlada de relaciones huérfanas con advertencias.
- Métodos de cliente remoto para los nuevos recursos.
- Auditoría de altas y actualizaciones realizadas mediante API.

## Estado de operación

La aplicación mantiene `LOCAL` como modo activo. Las vistas de escritorio aún trabajan con SQLite local. El parche no inicia el servidor, no instala PostgreSQL, no migra la base real y no publica servicios en internet.

## Tablas centrales nuevas

- `central_project`
- `central_collaborator`
- `central_participation`
- `central_certification_type`
- `central_collaborator_certification`

## Endpoints preparados

- `/api/v1/projects`
- `/api/v1/collaborators`
- `/api/v1/participations`
- `/api/v1/certification-types`
- `/api/v1/certifications`

La escritura permanece restringida al rol administrador durante la etapa alfa.
