# MAININ Workforce Planner Desktop 4.1.5

## Propósito

Desktop 4.1.5 consolida una sola fuente funcional para macOS y Windows. Mantiene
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
| macOS | `/Applications/MAININ Workforce Planner.app` | `~/Library/Application Support/MAININ Workforce Planner` |
| Windows | `%LOCALAPPDATA%\Programs\MAININ Workforce Planner` | `%APPDATA%\MAININ Workforce Planner` |

La identidad no se incluye dentro del instalador. Cada equipo genera y conserva
su propio código de dispositivo.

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
