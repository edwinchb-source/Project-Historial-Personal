from datetime import datetime
from pathlib import Path
import shutil


# ============================================================
# RUTAS
# ============================================================

def _ruta_bd():

    proyecto = Path(__file__).resolve().parent.parent

    return proyecto / "database" / "dbhistorial.db"


def _ruta_backup():

    proyecto = Path(__file__).resolve().parent.parent

    carpeta = proyecto / "backups"

    carpeta.mkdir(
        parents=True,
        exist_ok=True
    )

    return carpeta


# ============================================================
# BACKUP
# ============================================================

def realizar_backup():

    bd = _ruta_bd()

    if not bd.exists():

        raise FileNotFoundError(
            "No se encontró la base de datos."
        )

    carpeta = _ruta_backup()

    fecha = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    archivo_backup = (
        carpeta /
        f"backup_{fecha}.db"
    )

    shutil.copy2(
        bd,
        archivo_backup
    )

    return archivo_backup


# ============================================================
# LISTAR BACKUPS
# ============================================================

def listar_backups():

    carpeta = _ruta_backup()

    backups = sorted(

        carpeta.glob("backup_*.db"),

        reverse=True

    )

    return backups


# ============================================================
# RESTAURAR BACKUP
# ============================================================

def restaurar_backup(archivo_backup):

    archivo = Path(archivo_backup)

    if not archivo.exists():

        raise FileNotFoundError(
            "El archivo de respaldo no existe."
        )

    bd = _ruta_bd()

    shutil.copy2(
        archivo,
        bd
    )

    return bd