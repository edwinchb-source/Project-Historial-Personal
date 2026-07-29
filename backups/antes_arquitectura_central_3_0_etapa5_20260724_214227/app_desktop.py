import sys
from tkinter import messagebox

import customtkinter as ctk

from config.version import APP_NAME, DISPLAY_VERSION
from services.app_logger import configurar_logging, instalar_excepthook, registrar_excepcion
from services.auditoria_operativa import AuditoriaOperativa
from services.sesion_actual import SesionActual
from services.runtime_paths import preparar_entorno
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


def main():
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


if __name__ == "__main__":
    try:
        main()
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
