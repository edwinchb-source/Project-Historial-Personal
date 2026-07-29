import customtkinter as ctk

from views.principal import VentanaPrincipal


def main():
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    aplicacion = VentanaPrincipal()
    aplicacion.mainloop()


if __name__ == "__main__":
    main()
