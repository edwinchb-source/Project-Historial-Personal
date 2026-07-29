# MAININ Workforce Planner — Arquitectura Central 3.0, Etapa 5

## Objetivo

Validar el servidor central en la misma Mac antes de instalar PostgreSQL o publicar acceso por internet.

## Alcance

- Servidor FastAPI local en `http://127.0.0.1:8765`.
- Base central SQLite de transición separada de la base operativa.
- Migración de prueba con copia, advertencias y respaldo de la base central anterior.
- Modo `PRUEBA CENTRAL` de solo lectura para clientes, unidades mineras, contratos, especialidades y cargos.
- Inicio, detención y consulta de estado desde la vista Conexión Central.
- Diagnóstico del servidor local.

## Protecciones

- La base operativa `dbhistorial.db` no se modifica durante la migración de prueba.
- El servidor escucha únicamente en `127.0.0.1`; no es accesible desde otras laptops.
- La migración omite relaciones inválidas y las reporta, en lugar de detener todo el proceso.
- El instalador conserva el modo `LOCAL`.
- `REMOTE` no se activa en esta etapa.

## Secuencia de prueba

1. Instalar dependencias con `bash scripts/instalar_servidor_local_macos.sh`.
2. Preparar la copia central con `bash scripts/preparar_base_central_prueba_macos.sh`.
3. Iniciar el servidor con `bash scripts/iniciar_servidor_local_macos.sh`.
4. Abrir el escritorio en modo LOCAL.
5. En Conexión Central, revisar Servidor local y activar PRUEBA CENTRAL.
6. Cerrar sesión y volver a ingresar con las credenciales habituales.
7. Validar los cinco catálogos en solo lectura.
8. Volver a LOCAL y detener el servidor.

## Fuera de alcance

- PostgreSQL definitivo.
- Cloudflare Tunnel.
- Acceso desde internet.
- Instalador Windows definitivo.
- Escritura remota.
