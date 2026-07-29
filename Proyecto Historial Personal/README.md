# Workforce Planner

Sistema de gestión del historial de personal técnico: colaboradores, contratos,
proyectos, cargos, especialidades, certificaciones y participaciones en obra,
con planificación de cuadrillas, ranking técnico, recomendador de perfiles e
indicadores de gestión.

Versión actual: **Desktop 4.1.6** · arquitectura central **3.0-alpha11**.

## Cómo está organizado

El sistema tiene dos piezas que se despliegan por separado.

**Aplicación de escritorio** (`customtkinter`), en arquitectura por capas:

| Carpeta        | Responsabilidad                                                    |
| -------------- | ------------------------------------------------------------------ |
| `models/`      | Acceso a datos y consultas SQL sobre la base local                  |
| `controllers/` | Reglas de negocio y coordinación entre vistas y modelos             |
| `views/`       | Interfaz gráfica                                                    |
| `services/`    | Motores de cálculo, cliente de la API, sesión, logging, diagnóstico |
| `reports/`     | Generación de reportes en Excel y PDF                               |
| `utils/`       | Validadores y respaldos                                             |

**Servidor central** (`FastAPI` + PostgreSQL), en `server/`, con autenticación
por JWT y registro de dispositivos autorizados.

La aplicación de escritorio funciona en dos modos: contra la base SQLite local,
o contra la API central. Los *gateways* de `services/` (`central_mirror.py`,
`workforce_central_gateway.py`, `technical_central_gateway.py`) aíslan al resto
del código de esa diferencia: devuelven la misma forma de datos en ambos modos.

## Puesta en marcha

Un solo entorno sirve para la aplicación, el servidor y las pruebas:

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```

Aplicación de escritorio:

```bash
.venv/bin/python app_desktop.py
```

Servidor central en local:

```bash
.venv/bin/python -m uvicorn server.app:app --host 127.0.0.1 --port 8765
```

El servidor se configura por variables de entorno. Las principales:
`MAININ_DATABASE_URL`, `MAININ_SERVER_HOST`, `MAININ_SERVER_PORT`,
`MAININ_JWT_SECRET` (si no se define, se genera y se guarda en el directorio de
datos del usuario), `MAININ_REQUIRE_APPROVED_DEVICES` y `MAININ_REMOTE_ACCESS`.
La lista completa está en [`server/settings.py`](server/settings.py).

Para instalación asistida, empaquetado y despliegue remoto, ver `scripts/` y
`packaging/`.

## Pruebas

```bash
.venv/bin/python -m pytest
```

**Estado actual: 150 pruebas pasan y 34 fallan.** Los 34 fallos *no* indican
defectos del producto: son aserciones que fijan una versión ya superada —del
tipo `assertEqual(VERSION, "4.0.0")`— dentro de archivos escritos como registro
de cada entrega (`test_desktop_4_1_2_*`, `test_arquitectura_central_*_etapa_N`).
Se revisaron uno por uno y ninguno corresponde a una regresión.

Conviene tenerlo presente al escribir pruebas nuevas: si una prueba fija el
número de versión del momento, deja de verificar comportamiento en cuanto sube
la versión, y a partir de ahí solo genera ruido. La suite útil es la que
describe *qué hace* el sistema, no *en qué entrega* se hizo.

## Datos y privacidad

La base de datos contiene información real de personal. **No se versiona**: el
`.gitignore` excluye `*.db`, la caché del espejo central, los respaldos y la
configuración por máquina (`config/conexion_central.json`, que incluye el código
de dispositivo). Antes de compartir o publicar el repositorio, confirmar con
`git ls-files | grep -i '\.db$'` que no hay bases incluidas.

## Documentación adicional

Los archivos `ARQUITECTURA_CENTRAL_3_0_ETAPA_*.md` y `DESKTOP_*.md` son la
bitácora de desarrollo etapa por etapa: explican por qué se tomó cada decisión.
Para el acceso remoto con ngrok, ver
[`ACCESO_REMOTO_NGROK_DESKTOP_3_8_2.md`](ACCESO_REMOTO_NGROK_DESKTOP_3_8_2.md).
