from __future__ import annotations

import logging
import sys
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from config.version import APP_NAME, DISPLAY_VERSION
from services.runtime_paths import logs_dir, preparar_entorno

_LOGGER_CONFIGURADO = False


def ruta_logs() -> Path:
    preparar_entorno()
    carpeta = logs_dir()
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def configurar_logging() -> logging.Logger:
    global _LOGGER_CONFIGURADO
    logger = logging.getLogger("mainin_workforce")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if _LOGGER_CONFIGURADO:
        return logger

    formato = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler = RotatingFileHandler(
        ruta_logs() / "workforce_planner.log",
        maxBytes=2_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    handler.setFormatter(formato)
    logger.addHandler(handler)

    errores = RotatingFileHandler(
        ruta_logs() / "errores.log",
        maxBytes=2_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    errores.setLevel(logging.ERROR)
    errores.setFormatter(formato)
    logger.addHandler(errores)

    logger.info("Inicio de logging | %s | %s", APP_NAME, DISPLAY_VERSION)
    _LOGGER_CONFIGURADO = True
    return logger


def registrar_excepcion(
    exc_type,
    exc_value,
    exc_traceback,
    contexto: str = "APLICACION",
) -> Optional[int]:
    logger = configurar_logging()
    texto = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    logger.error("Excepción no controlada en %s\n%s", contexto, texto)
    try:
        from services.registro_errores import RegistroErrores

        return RegistroErrores().registrar(
            tipo_error=getattr(exc_type, "__name__", str(exc_type)),
            mensaje=str(exc_value),
            traceback_texto=texto,
            modulo=contexto,
        )
    except Exception:
        logger.exception("No se pudo registrar el error en SQLite")
        return None


def instalar_excepthook() -> None:
    configurar_logging()

    def _hook(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        registrar_excepcion(exc_type, exc_value, exc_traceback, "PROCESO_PRINCIPAL")
        sys.__excepthook__(exc_type, exc_value, exc_traceback)

    sys.excepthook = _hook
