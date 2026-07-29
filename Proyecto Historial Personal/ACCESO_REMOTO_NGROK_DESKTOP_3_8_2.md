# MAININ Workforce Planner — Acceso remoto de prueba con ngrok

## Versión

- Escritorio: Desktop 3.8.2
- Base central: 3.0
- API: 3.0-alpha11
- Proveedor remoto de prueba: ngrok

## Objetivo

Permitir una prueba piloto desde una laptop externa sin comprar un dominio y sin publicar PostgreSQL. ngrok expone únicamente la API local de MAININ Workforce Planner.

## Arquitectura

```text
Laptop piloto
    ↓ HTTPS
Dominio asignado por ngrok
    ↓
ngrok en la Mac servidor
    ↓
API local 127.0.0.1:8765
    ↓
PostgreSQL 127.0.0.1:5432
```

PostgreSQL no se publica directamente. La API continúa vinculada a `127.0.0.1` y el agente ngrok establece una conexión saliente.

## Controles incluidos

- HTTPS obligatorio para el tráfico reenviado.
- Aprobación obligatoria de dispositivos.
- Usuario, contraseña, roles y permisos centrales.
- Límite de intentos fallidos de acceso.
- Encabezado `ngrok-skip-browser-warning` incorporado en el cliente.
- Registro del proveedor remoto en el endpoint de salud.
- Restauración automática de la protección local al detener el túnel.
- Sin almacenamiento del authtoken dentro del proyecto.

## Comandos operativos

### Verificar ngrok

```bash
ngrok version
ngrok config check
```

### Iniciar la API local

```bash
bash scripts/iniciar_servidor_local_macos.sh
```

### Iniciar el túnel

```bash
bash scripts/iniciar_tunel_prueba_macos.sh
```

### Verificar el acceso

```bash
bash scripts/verificar_acceso_remoto_macos.sh
```

### Detener el túnel

```bash
bash scripts/detener_tunel_prueba_macos.sh
```

### Restaurar el cliente a la API local

```bash
bash scripts/restaurar_api_local_macos.sh
```

## Resultado esperado del endpoint de salud remoto

```json
{
  "status": "ok",
  "database_engine": "postgresql",
  "remote_access": true,
  "remote_provider": "ngrok",
  "approved_devices_required": true,
  "transport": "https_tunnel"
}
```

## Alcance

Esta configuración es solo para la prueba piloto. La disponibilidad depende de la Mac servidor, su conexión a internet y los límites del plan gratuito de ngrok.
