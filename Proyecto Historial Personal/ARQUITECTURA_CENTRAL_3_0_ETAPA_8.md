# Arquitectura Central 3.0 — Etapa 8

Versión Desktop: **3.5.0**  
API: **3.0-alpha8**

## Objetivo

Habilitar en PRUEBA CENTRAL los módulos derivados sin abrir la base SQLite
operativa. La API entrega una fotografía consistente de PostgreSQL y el cliente
construye un espejo temporal de solo lectura, separado en `central_cache`.

## Módulos incorporados

- Consultas y evidencias.
- Ranking técnico.
- Calidad de Datos.
- Asignación de Cuadrilla.
- Planificador de Cuadrillas.
- Reportes y ficha técnica del colaborador.
- Análisis de Importación Excel sin ejecutar la carga.
- Creación y consulta de respaldos PostgreSQL.

## Protecciones

- PRUEBA CENTRAL continúa sin escrituras operativas.
- Importar, restaurar y editar permanecen bloqueados.
- El espejo nunca copia ni abre `database/dbhistorial.db`.
- Las exportaciones siguen guardándose en la carpeta normal de exportaciones.
- PostgreSQL no se publica en internet.

## Pendiente

La Etapa 9 habilitará escrituras transaccionales por API, control de concurrencia,
reversión e importaciones por lote antes de publicar el servicio remoto.
