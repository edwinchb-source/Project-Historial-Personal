import customtkinter as ctk

from services.sesion_actual import SesionActual
from views.login import VentanaLogin
from views.principal import VentanaPrincipal


def main():
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    login = VentanaLogin()
    login.mainloop()
    if not login.usuario_autenticado:
        return

    aplicacion = VentanaPrincipal()
    aplicacion.mainloop()
    SesionActual.cerrar()


if __name__ == "__main__":
    main()
