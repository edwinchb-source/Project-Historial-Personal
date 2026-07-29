@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

title Instalación de MAININ Workforce Planner
echo.
echo MAININ Workforce Planner - Desktop 4.1.3
echo Instalación de componentes para Windows
echo.

if not defined MAININ_API_URL (
    set /p "MAININ_API_URL=URL HTTPS del servidor central: "
)
if not defined MAININ_API_URL (
    echo ERROR: debe ingresar la URL del servidor central.
    echo La dirección no se incorpora al paquete para evitar distribuir un
    echo enlace temporal o una configuración de otro equipo.
    pause
    exit /b 1
)

set "PY_CMD="
where py >nul 2>&1
if not errorlevel 1 set "PY_CMD=py"
if defined PY_CMD goto python_ok

where python >nul 2>&1
if not errorlevel 1 set "PY_CMD=python"

:python_ok
if not defined PY_CMD (
    echo ERROR: Windows no encuentra Python.
    echo Instale Python y marque la opción Add Python to PATH.
    echo.
    pause
    exit /b 1
)

echo Python detectado:
%PY_CMD% --version
if errorlevel 1 goto error

if not exist ".venv\Scripts\python.exe" (
    echo.
    echo Creando el entorno de la aplicación...
    %PY_CMD% -m venv .venv
    if errorlevel 1 goto error
) else (
    echo.
    echo El entorno de la aplicación ya existe.
)

echo.
echo Actualizando el instalador de paquetes...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto error

echo.
echo Instalando los componentes de MAININ...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error

echo.
echo Configurando la conexión segura con el servidor central...
".venv\Scripts\python.exe" ".\scripts\configurar_cliente_remoto.py" --api "%MAININ_API_URL%" --timeout 15
if errorlevel 1 goto error

echo.
echo ==============================================
echo INSTALACIÓN COMPLETADA
echo ==============================================
echo Esta laptop ya tiene una identidad propia.
echo Ahora abra INICIAR_MAININ_WINDOWS.bat.
echo El primer ingreso quedará pendiente de autorización.
echo.
pause
exit /b 0

:error
echo.
echo ==============================================
echo LA INSTALACIÓN NO PUDO COMPLETARSE
echo ==============================================
echo Tome una captura desde el primer mensaje de error.
echo.
pause
exit /b 1
