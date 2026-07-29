# MAININ Workforce Planner — Arquitectura Central 3.0, Etapa 11

## Objetivo

Validar el acceso HTTPS a la API central desde una red distinta, manteniendo PostgreSQL restringido a `127.0.0.1`.

## Componentes

- Desktop 3.8.
- API 3.0-alpha11.
- Cloudflare Quick Tunnel para pruebas temporales.
- Autorización obligatoria de dispositivos durante la publicación.
- Límite de intentos de acceso por dirección remota.
- Validación de HTTPS en solicitudes recibidas desde Cloudflare.
- Límite de tamaño de solicitudes y encabezados de seguridad.
- Inicio automático opcional de la API al iniciar sesión en macOS.

## Límites de esta etapa

La URL `trycloudflare.com` es aleatoria y cambia cuando el túnel se reinicia. Se usa únicamente para validar conectividad desde una laptop piloto o una red móvil. No debe distribuirse a las ocho laptops como dirección definitiva.

## Arquitectura de prueba

```text
Laptop o red externa
        ↓ HTTPS
Cloudflare Quick Tunnel
        ↓
API 127.0.0.1:8765 en la Mac
        ↓
PostgreSQL 127.0.0.1:5432
```

PostgreSQL no se publica y no se abre ningún puerto del router.

## Paso posterior

Crear un túnel administrado con hostname estable y protección Cloudflare Access, una vez que MAININ defina el dominio o subdominio que administrará para el servicio.
