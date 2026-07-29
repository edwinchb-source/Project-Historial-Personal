from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import sqlite3


def _ruta_bd() -> Path:
    proyecto = Path(__file__).resolve().parent.parent
    return proyecto / "database" / "dbhistorial.db"


def _ruta_backup() -> Path:
    proyecto = Path(__file__).resolve().parent.parent
    carpeta = proyecto / "backups"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def verificar_integridad(ruta: str | Path) -> tuple[bool, str]:
    archivo = Path(ruta)
    if not archivo.exists():
        return False, "El archivo no existe."
    try:
        con = sqlite3.connect(archivo)
        try:
            resultado = str(con.execute("PRAGMA integrity_check").fetchone()[0])
        finally:
            con.close()
        return resultado.lower() == "ok", resultado
    except sqlite3.Error as error:
        return False, str(error)


def _nombre_disponible(prefijo: str = "backup") -> Path:
    carpeta = _ruta_backup()
    fecha = datetime.now()
    for _ in range(120):
        candidato = carpeta / f"{prefijo}_{fecha.strftime('%Y%m%d_%H%M%S')}.db"
        if not candidato.exists():
            return candidato
        fecha += timedelta(seconds=1)
    raise RuntimeError("No se pudo generar un nombre único para el respaldo.")


def realizar_backup(prefijo: str = "backup") -> Path:
    """Crea una copia consistente mediante la API de backup de SQLite."""

    bd = _ruta_bd()
    if not bd.exists():
        raise FileNotFoundError("No se encontró la base de datos.")

    ok, detalle = verificar_integridad(bd)
    if not ok:
        raise RuntimeError(
            "La base actual no supera la verificación de integridad. "
            f"No se generará una copia potencialmente dañada. Detalle: {detalle}"
        )

    archivo_backup = _nombre_disponible(prefijo)
    origen = sqlite3.connect(bd)
    destino = sqlite3.connect(archivo_backup)
    try:
        origen.execute("PRAGMA busy_timeout=5000")
        origen.backup(destino)
        destino.commit()
    except Exception:
        archivo_backup.unlink(missing_ok=True)
        raise
    finally:
        destino.close()
        origen.close()

    ok, detalle = verificar_integridad(archivo_backup)
    if not ok:
        archivo_backup.unlink(missing_ok=True)
        raise RuntimeError(f"La copia generada no superó la verificación: {detalle}")

    return archivo_backup


def listar_backups():
    carpeta = _ruta_backup()
    return sorted(carpeta.glob("backup_*.db"), reverse=True)


def restaurar_backup(archivo_backup):
    """Valida y restaura una copia, creando antes un respaldo de contingencia."""

    archivo = Path(archivo_backup)
    if not archivo.exists():
        raise FileNotFoundError("El archivo de respaldo no existe.")

    ok, detalle = verificar_integridad(archivo)
    if not ok:
        raise RuntimeError(f"La copia seleccionada no es válida: {detalle}")

    bd = _ruta_bd()
    contingencia = realizar_backup(prefijo="backup_pre_restauracion")

    origen = sqlite3.connect(archivo)
    destino = sqlite3.connect(bd)
    try:
        destino.execute("PRAGMA foreign_keys=OFF")
        origen.backup(destino)
        destino.commit()
    except Exception as error:
        destino.close()
        origen.close()
        # Intento de recuperación automática con la copia previa.
        fuente_retorno = sqlite3.connect(contingencia)
        destino_retorno = sqlite3.connect(bd)
        try:
            fuente_retorno.backup(destino_retorno)
            destino_retorno.commit()
        finally:
            destino_retorno.close()
            fuente_retorno.close()
        raise RuntimeError(
            "La restauración falló y la base anterior fue recuperada automáticamente. "
            f"Detalle: {error}"
        ) from error
    else:
        destino.close()
        origen.close()

    ok, detalle = verificar_integridad(bd)
    if not ok:
        # Recupera la base previa si la copia restaurada resulta inconsistente.
        fuente_retorno = sqlite3.connect(contingencia)
        destino_retorno = sqlite3.connect(bd)
        try:
            fuente_retorno.backup(destino_retorno)
            destino_retorno.commit()
        finally:
            destino_retorno.close()
            fuente_retorno.close()
        raise RuntimeError(
            "La base restaurada no superó la verificación y se recuperó la versión previa. "
            f"Detalle: {detalle}"
        )

    return bd
