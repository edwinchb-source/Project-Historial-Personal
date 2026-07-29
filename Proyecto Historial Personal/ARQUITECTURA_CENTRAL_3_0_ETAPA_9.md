# MAININ Workforce Planner — Arquitectura Central 3.0 Etapa 9

Versión: Desktop 3.6 · Base central 3.0  
API: 3.0-alpha9

## Alcance

- Escritura central controlada sobre PostgreSQL.
- PRUEBA CENTRAL permanece en solo lectura.
- El modo REMOTE es obligatorio para altas y modificaciones.
- El servidor exige al menos un respaldo PostgreSQL antes de aceptar escrituras.
- Altas y actualizaciones se ejecutan mediante transacciones.
- Las actualizaciones usan bloqueo de fila para serializar operaciones concurrentes.
- Importación masiva de colaboradores y experiencias en una sola transacción.
- Reintentos del mismo lote no duplican información gracias a `operation_id`.
- Ante un error en cualquier fila, el lote completo se revierte automáticamente.
- SQLite local nunca se abre desde la API central.

## Límites de la etapa

- La API continúa limitada a `127.0.0.1`.
- No se habilita acceso por internet.
- La prueba de escritura debe realizarse primero en la Mac servidor.
- La restauración PostgreSQL desde la interfaz continúa bloqueada.
