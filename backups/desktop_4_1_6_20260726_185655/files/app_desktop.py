import argparse
import json
import sys
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from config.version import APP_NAME, DISPLAY_VERSION
from services.app_logger import configurar_logging, instalar_excepthook, registrar_excepcion
from services.auditoria_operativa import AuditoriaOperativa
from services.sesion_actual import SesionActual
from services.runtime_paths import preparar_entorno
from services.connection_config import ConnectionConfigService
from services.release_diagnostics import ReleaseDiagnostics
from services.runtime_paths import logs_dir
from views.login import VentanaLogin
from views.principal import VentanaPrincipal


def _instalar_manejador_tk(ventana, contexto):
    def _callback_exception(exc_type, exc_value, exc_traceback):
        id_error = registrar_excepcion(
            exc_type,
            exc_value,
            exc_traceback,
            contexto=contexto,
        )
        referencia = f"\n\nReferencia de diagnóstico: #{id_error}" if id_error else ""
        try:
            messagebox.showerror(
                "Error de aplicación",
                "Se produjo un error no controlado. El detalle fue guardado "
                f"en el módulo Diagnóstico.{referencia}",
                parent=ventana,
            )
        except Exception:
            pass

    ventana.report_callback_exception = _callback_exception


def _procesar_modo_consola(argv=None):
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--diagnostico-instalacion", action="store_true")
    parser.add_argument("--comprobar-servidor", action="store_true")
    parser.add_argument("--salida-diagnostico")
    parser.add_argument("--configurar-api")
    parser.add_argument("--timeout", type=int, default=15)
    args, desconocidos = parser.parse_known_args(argv)

    if args.configurar_api:
        config = ConnectionConfigService.configure_remote(
            args.configurar_api,
            args.timeout,
        )
        print(
            json.dumps(
                {
                    "status": "ok",
                    "mode": config.mode,
                    "api_url": config.api_url,
                    "device_name": config.device_name,
                    "device_code": config.device_code,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.diagnostico_instalacion:
        reporte = ReleaseDiagnostics.run(
            check_server=bool(args.comprobar_servidor),
        )
        contenido = json.dumps(reporte, ensure_ascii=False, indent=2)
        salida = (
            Path(args.salida_diagnostico).expanduser().resolve()
            if args.salida_diagnostico
            else logs_dir() / "diagnostico_instalacion.json"
        )
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_text(contenido, encoding="utf-8")
        print(contenido)
        return 2 if reporte["status"] == "ERROR" else 0

    return None


def main(argv=None):
    resultado_consola = _procesar_modo_consola(argv)
    if resultado_consola is not None:
        return resultado_consola
    preparar_entorno()
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    configurar_logging()
    instalar_excepthook()
    AuditoriaOperativa().asegurar_estructura()

    login = VentanaLogin()
    _instalar_manejador_tk(login, "VENTANA_LOGIN")
    login.mainloop()
    usuario_autenticado = bool(login.usuario_autenticado)
    try:
        login.destroy()
    except Exception:
        pass

    if not usuario_autenticado:
        SesionActual.cerrar()
        return

    aplicacion = VentanaPrincipal()
    _instalar_manejador_tk(aplicacion, "VENTANA_PRINCIPAL")
    aplicacion.mainloop()
    SesionActual.cerrar()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        SesionActual.cerrar()
    except Exception:
        exc_type, exc_value, exc_traceback = sys.exc_info()
        registrar_excepcion(
            exc_type,
            exc_value,
            exc_traceback,
            contexto="ARRANQUE_APLICACION",
        )
        raise
