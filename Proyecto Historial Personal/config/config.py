# ==========================================
# CONFIGURACIÓN GENERAL DEL SISTEMA
# ==========================================

from config.version import APP_NAME, VERSION
from services.runtime_paths import database_path

EMPRESA = "MAININ S.R.L."
AUTOR = "Edwin"

# ==========================================
# BASE DE DATOS
# ==========================================

DATABASE = str(database_path())

# ==========================================
# INTERFAZ
# ==========================================

ANCHO_MENU = 70
