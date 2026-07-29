@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

title Instalación de MAININ Workforce Planner Desktop 4.1.3
echo.
echo MAININ WORKFORCE PLANNER - DESKTOP 4.1.3
echo Instalación local para Windows
echo.
echo La configuración y los datos existentes se conservarán.
echo.

set "MAININ_API_URL="
set /p "MAININ_API_URL=URL HTTPS del servidor central [Enter para conservar/configurar luego]: "

if defined MAININ_API_URL (
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar_windows.ps1" -SourceDir "%~dp0Aplicacion" -ApiUrl "%MAININ_API_URL%"
) else (
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar_windows.ps1" -SourceDir "%~dp0Aplicacion"
)

if errorlevel 1 (
  echo.
  echo LA INSTALACIÓN NO PUDO COMPLETARSE
  echo Tome una captura desde el primer mensaje de error.
  pause
  exit /b 1
)

echo.
echo INSTALACIÓN COMPLETADA
echo Abra MAININ Workforce Planner desde el acceso directo.
pause
exit /b 0
