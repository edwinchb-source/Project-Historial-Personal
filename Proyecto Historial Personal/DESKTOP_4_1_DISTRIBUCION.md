# Workforce Planner Desktop 4.1.6

## Revisión funcional R2

La revisión R2 restaura en la ventana principal los módulos Planes guardados,
Habilitaciones, Disponibilidad e Indicadores gerenciales. Las cuatro pantallas
trabajan mediante `CentralSession` y la API central; no consultan SQLite cuando
el escritorio se encuentra en modo remoto.

## Propósito

Desktop 4.1.6 unifica la identidad visible de la aplicación en macOS, Windows y
Web/PWA. Mantiene
la misma API central y PostgreSQL usados por Web/PWA 5.0, pero separa el programa
instalado de los datos del usuario para permitir actualizaciones sin perder
configuración, identidad del equipo, exportaciones, logs o respaldos.

## Salidas

- macOS: aplicación `.app` dentro de un instalador `.dmg`.
- Windows: aplicación `.exe` en paquete instalable por usuario.
- Windows con Inno Setup: instalador `Setup.exe` opcional.
- Manifiesto JSON y suma SHA-256 por artefacto.

## Rutas persistentes

| Plataforma | Programa | Datos y configuración |
|---|---|---|
| macOS | `/Applications/Workforce Planner.app` | `~/Library/Application Support/MAININ Workforce Planner` |
| Windows | `%LOCALAPPDATA%\Programs\Workforce Planner` | `%APPDATA%\MAININ Workforce Planner` |

La carpeta de datos conserva deliberadamente el nombre histórico para mantener
la configuración central y el código autorizado del equipo. La identidad no se
incluye dentro del instalador; cada equipo genera y conserva su propio código.

## Construcción en macOS

```bash
bash scripts/build_macos.sh
```

El constructor genera el DMG para la arquitectura de la Mac utilizada. La firma
es ad hoc para el piloto interno; una distribución pública requiere certificado
Apple Developer ID y notarización.

## Construcción en Windows

Desde PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build_windows.ps1
```

PyInstaller debe ejecutarse en Windows para obtener un `.exe` válido. Si Inno
Setup 6 está instalado, el mismo proceso genera también un instalador
`Setup.exe`; si no, entrega un ZIP con instalador asistido sin privilegios de
administrador.

## Criterio de aceptación

Una compilación se considera válida cuando:

1. aprueban compilación y pruebas de distribución;
2. existe el ejecutable de la plataforma;
3. el diagnóstico empaquetado puede escribir en la carpeta del usuario;
4. las plantillas requeridas están dentro del paquete;
5. se conserva la identidad del equipo;
6. se genera manifiesto y SHA-256;
7. una instalación nueva puede configurarse contra la API central.
8. los cuatro módulos restaurados están permitidos y construidos en modo remoto;
9. las pruebas confirman que esas pantallas no importan SQLite ni modelos locales.
