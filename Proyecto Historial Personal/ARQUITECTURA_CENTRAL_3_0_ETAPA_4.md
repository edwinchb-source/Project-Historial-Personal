# MAININ Workforce Planner — Arquitectura Central 3.0, Etapa 4

## Objetivo

Incorporar un modo híbrido controlado para validar la API central sin mezclar la información central con la base SQLite local.

## Modos disponibles

### LOCAL

- Autenticación contra SQLite local.
- Todos los módulos conservan su funcionamiento actual.
- No requiere servidor central.

### PRUEBA CENTRAL

- Autenticación contra la API central.
- Los catálogos adaptados se consultan desde la API.
- Las altas, modificaciones y bajas quedan bloqueadas.
- Nunca se utiliza SQLite como respaldo silencioso ante una falla de red.

### REMOTE

- Autenticación contra la API central.
- Los catálogos adaptados leen y escriben exclusivamente mediante la API.
- Si la API no responde, la operación se cancela sin modificar SQLite.

## Módulos habilitados en modo central

- Clientes.
- Unidades mineras.
- Contratos.
- Especialidades.
- Cargos.
- Diagnóstico.
- Conexión central.

Los demás módulos se bloquean temporalmente en modo central para evitar mezclar fuentes mientras culmina su adaptación.

## Controles incorporados

- Indicador visible del modo de conexión.
- Configuración de URL y tiempo de espera.
- Prueba de disponibilidad del servidor.
- Inicio y cierre de sesión central.
- Renovación automática del token una vez ante una sesión vencida.
- Registro persistente del dispositivo.
- Consulta y cambio de estado de dispositivos desde una sesión administrativa central.
- Retorno seguro a modo LOCAL.
- Bloqueo de escrituras en PRUEBA CENTRAL.
- Prohibición de retorno silencioso a SQLite cuando falla la API.

## Estado después de instalar

La instalación fuerza el modo LOCAL. No ejecuta migraciones, no instala PostgreSQL y no publica servicios en internet.
