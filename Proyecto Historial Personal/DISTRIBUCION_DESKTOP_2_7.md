# MAININ Workforce Planner Desktop 2.7

## Objetivo

Preparar una aplicación instalable que conserve sus datos fuera del ejecutable.

## Rutas de datos

- macOS: `~/Library/Application Support/MAININ Workforce Planner`
- Windows: `%APPDATA%\MAININ Workforce Planner`
- Desarrollo: carpeta actual del proyecto

La base, respaldos, exportaciones y logs quedan fuera de `.app` o `.exe`, por lo que una actualización de la aplicación no debe reemplazarlos.

## Construcción macOS

```bash
bash scripts/build_macos.sh
```

Salida:

- `dist/MAININ Workforce Planner.app`
- `release/MAININ_Workforce_Planner_2.7.0_macOS_<arquitectura>.dmg`

## Construcción Windows

Ejecutar en Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
```

Salida:

- `dist\MAININ Workforce Planner\MAININ Workforce Planner.exe`
- `release\MAININ_Workforce_Planner_2.7.0_Windows_x64.zip`

## Alcance

Esta versión sigue siendo local: cada ordenador mantiene su propia base. El trabajo simultáneo sobre una sola base requiere la siguiente etapa: API central + PostgreSQL.
