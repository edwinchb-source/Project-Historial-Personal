import customtkinter as ctk

from assets.colores import FONDO_GENERAL


class PanelContenido(ctk.CTkFrame):

    def __init__(self, master):
        super().__init__(
            master,
            corner_radius=0,
            fg_color=FONDO_GENERAL,
        )

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def limpiar(self):

        for widget in self.winfo_children():

            widget.grid_remove()

    def mostrar(self, vista):
        self.limpiar()
        vista.grid(
            row=0,
            column=0,
            sticky="nsew",
        )
