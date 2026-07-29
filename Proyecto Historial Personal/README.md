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

**Estado actual: 152 pruebas pasan, ninguna falla.**

[`tests/test_puntos_de_entrada.py`](tests/test_puntos_de_entrada.py) importa
todos los módulos de `models`, `controllers`, `services`, `reports`, `utils` y
`config`, además de `app_desktop.py` y `server/app.py`. Es una red barata contra
el tipo de rotura que este proyecto ya sufrió: un módulo que deja de importar y
nadie se entera porque nada vivo lo referencia.

La suite estuvo mucho tiempo sin poder ejecutarse (pytest no estaba instalado en
ningún entorno), y en ese periodo acumuló comprobaciones que fijaban el número
de versión del momento: `assertEqual(VERSION, "4.0.0")` y equivalentes. Esas
dejan de verificar comportamiento en cuanto sube la versión y solo producen
ruido, así que se retiraron y se sustituyeron por
[`tests/test_version_coherente.py`](tests/test_version_coherente.py), que
comprueba algo que sigue siendo cierto en cualquier versión futura: que
`config/version.py`, `packaging/version_info.txt`, el `.spec` de PyInstaller y
el instalador de Windows declaren todos la misma versión, y que
`API_APP_VERSION` respete el límite de 40 caracteres del servidor.

Al escribir pruebas nuevas conviene tenerlo presente: describa *qué hace* el
sistema, no *en qué entrega* se hizo.

Un detalle de método que este proyecto ya pagó caro: una prueba que nadie
ejecuta no protege de nada. `test_despliegue_limpio_3_8_4.py` exigía desde la
versión 3.8.4 una protección de identidad de dispositivo que nunca llegó a
implementarse, y el fallo pasó inadvertido durante toda esa etapa porque la
suite no se corría.

## Identidad de dispositivo

El servidor autoriza equipo por equipo (`MAININ_REQUIRE_APPROVED_DEVICES`). El
código de dispositivo vive en `conexion_central.json`, dentro del directorio de
datos del usuario. Si ese archivo llega a otra computadora —al clonar una
instalación o restaurar un respaldo en otra máquina—, `ConnectionConfigService`
detecta que el nombre del equipo no coincide y **genera un código nuevo**, de
modo que dos máquinas no puedan operar bajo una sola identidad aprobada.

La comparación usa el nombre del equipo y no la cadena completa del sistema
operativo, porque `platform.platform()` cambia con cada actualización menor de
macOS o Windows y obligaría a volver a aprobar el dispositivo tras cada parche.

## Datos y privacidad

La base de datos contiene información real de personal. **No se versiona**: el
`.gitignore` excluye `*.db`, la caché del espejo central, los respaldos y la
configuración por máquina (`config/conexion_central.json`, que incluye el código
de dispositivo). Antes de compartir o publicar el repositorio, confirmar con
`git ls-files | grep -i '\.db$'` que no hay bases incluidas.

## Dónde vive el repositorio

**No lo coloque bajo `~/Desktop` ni `~/Documents`.** Ambas carpetas se
sincronizan con iCloud Drive, y la sincronización deposita archivos `Icon` de
cero bytes dentro de `.git/objects` y `.git/refs`. Eso rompe comandos de Git de
forma intermitente y confusa: `fatal: bad object refs/remotes/Icon?`, o una
auditoría del historial que falla a medias. Se llegaron a acumular más de 3.800
de esos archivos. Además iCloud sube el entorno virtual y los artefactos de
compilación, que son cientos de megabytes sin ningún valor en la nube.

Si reaparecen, `scripts/limpiar_iconos_finder.sh` los elimina de forma segura
(solo borra archivos `Icon*` de cero bytes; un objeto de Git nunca lo es).

## Historial anterior a Git

Las copias manuales que se guardaban en `backups/` están en la rama huérfana
`respaldos-historicos`, sin relación con `main`:

```bash
git show respaldos-historicos:backups/<carpeta>/<archivo>
```

Son instantáneas parciales —solo los archivos que iban a cambiar en cada
entrega—, así que sirven para consultar cómo estaba un archivo concreto, no para
reconstruir el proyecto en una fecha. Las bases de datos que contenían se
conservan fuera del repositorio, en `respaldos-datos-personal/`.

Ya no hace falta crear carpetas de respaldo manuales: el historial lo lleva Git.

## Documentación adicional

Los archivos `ARQUITECTURA_CENTRAL_3_0_ETAPA_*.md` y `DESKTOP_*.md` son la
bitácora de desarrollo etapa por etapa: explican por qué se tomó cada decisión.
Para el acceso remoto con ngrok, ver
[`ACCESO_REMOTO_NGROK_DESKTOP_3_8_2.md`](ACCESO_REMOTO_NGROK_DESKTOP_3_8_2.md).
