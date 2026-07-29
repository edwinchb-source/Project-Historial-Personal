"""Identidad visible y compatibilidad técnica de Workforce Planner."""

# Nombre que ve el usuario en la ventana, el Dock y los instaladores nuevos.
APP_NAME = "Workforce Planner"

# Carpeta histórica de datos. Se mantiene para conservar la conexión central,
# el código del dispositivo, los respaldos y las preferencias ya existentes.
APP_DATA_FOLDER = "MAININ Workforce Planner"

VERSION = "4.1.6"
DISPLAY_VERSION = "Desktop 4.1.6 · Distribución macOS y Windows"
# Identificador técnico enviado a la API. El contrato del servidor limita
# device.app_version a 40 caracteres; no debe reutilizarse DISPLAY_VERSION.
API_APP_VERSION = f"Desktop {VERSION}"
BUILD_DATE = "2026-07-26"
DATABASE_ENGINE = "API central sobre PostgreSQL / compatibilidad local controlada"
CENTRAL_ARCHITECTURE_VERSION = "3.0-alpha11"
