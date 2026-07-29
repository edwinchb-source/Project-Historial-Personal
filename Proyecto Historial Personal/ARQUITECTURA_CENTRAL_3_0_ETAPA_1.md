# MAININ Workforce Planner — Arquitectura Central 3.0, Etapa 1

Esta etapa prepara un servidor portable para macOS o Windows sin cambiar todavía la operación local de Desktop 2.7.

## Alcance instalado

- API FastAPI con salud, autenticación, sesión y dispositivos.
- Autenticación transitoria contra la base vigente de Desktop 2.7.
- Base técnica central independiente para dispositivos, sesiones y auditoría API.
- Compatibilidad de configuración con SQLite de transición y PostgreSQL futuro.
- Cliente HTTP de escritorio preparado, todavía no activado para los módulos operativos.
- Diagnóstico de modo LOCAL/REMOTE y conectividad de la API.
- Scripts de instalación e inicio para Mac y Windows.

## Estado funcional

La aplicación de escritorio sigue operando en modo LOCAL. No debe distribuirse como solución multiusuario hasta completar los endpoints de negocio y la migración PostgreSQL.

## Prueba local del servidor

Mac:

```bash
bash scripts/instalar_servidor_macos.sh
bash scripts/iniciar_servidor_macos.sh
```

En otra Terminal:

```bash
python3 scripts/configurar_cliente_remoto.py --api http://127.0.0.1:8765
python3 scripts/probar_conexion_central.py
```

Para regresar al modo local:

```bash
python3 scripts/configurar_cliente_remoto.py --local
```

## Seguridad

- El servidor escucha por defecto solo en `127.0.0.1`.
- PostgreSQL no se expone a internet.
- La publicación remota mediante Cloudflare Tunnel se realizará en una etapa posterior.
- El secreto JWT se genera localmente fuera del código.
