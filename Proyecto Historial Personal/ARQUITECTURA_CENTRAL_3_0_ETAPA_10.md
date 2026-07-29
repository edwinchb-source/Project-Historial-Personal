# MAININ Workforce Planner — Arquitectura Central 3.0 Etapa 10

Versión: Desktop 3.7 · Base central 3.0  
API: 3.0-alpha10

## Alcance

La Etapa 10 completa el control administrativo central antes de publicar la API en internet:

- alta y edición de usuarios centrales;
- restablecimiento de contraseñas con revocación de sesiones;
- protección del último administrador activo;
- gestión de permisos por rol;
- registro, autorización y bloqueo de dispositivos;
- listado y revocación de sesiones;
- invalidación inmediata de tokens vinculados a sesiones revocadas;
- bloqueo temporal de cuentas después de cinco intentos fallidos;
- auditoría central de todas las acciones de seguridad.

## Protección

- PRUEBA CENTRAL continúa en solo lectura.
- Las modificaciones administrativas requieren modo REMOTE.
- La base SQLite local no se modifica.
- La API permanece limitada a la Mac y no está publicada en internet.
- El dispositivo administrador actual no puede bloquearse a sí mismo.
- El último administrador activo no puede desactivarse ni cambiarse a otro rol.
