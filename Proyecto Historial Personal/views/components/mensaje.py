from tkinter import messagebox


class Mensaje:

    @staticmethod
    def informacion(
        mensaje,
        titulo="Información",
        parent=None,
    ):

        return messagebox.showinfo(
            title=titulo,
            message=mensaje,
            parent=parent,
        )

    @staticmethod
    def exito(
        mensaje="Operación realizada correctamente.",
        titulo="Operación exitosa",
        parent=None,
    ):

        return messagebox.showinfo(
            title=titulo,
            message=mensaje,
            parent=parent,
        )

    @staticmethod
    def advertencia(
        mensaje,
        titulo="Advertencia",
        parent=None,
    ):

        return messagebox.showwarning(
            title=titulo,
            message=mensaje,
            parent=parent,
        )

    @staticmethod
    def error(
        mensaje,
        titulo="Error",
        parent=None,
    ):

        return messagebox.showerror(
            title=titulo,
            message=mensaje,
            parent=parent,
        )

    @staticmethod
    def confirmar(
        mensaje,
        titulo="Confirmar",
        parent=None,
    ):

        return messagebox.askyesno(
            title=titulo,
            message=mensaje,
            parent=parent,
        )

    @staticmethod
    def confirmar_cancelar(
        mensaje,
        titulo="Confirmar",
        parent=None,
    ):

        return messagebox.askokcancel(
            title=titulo,
            message=mensaje,
            parent=parent,
        )

    @staticmethod
    def reintentar(
        mensaje,
        titulo="Confirmación",
        parent=None,
    ):

        return messagebox.askretrycancel(
            title=titulo,
            message=mensaje,
            parent=parent,
        )

    @staticmethod
    def si_no_cancelar(
        mensaje,
        titulo="Confirmación",
        parent=None,
    ):

        return messagebox.askyesnocancel(
            title=titulo,
            message=mensaje,
            parent=parent,
        )

    @staticmethod
    def seleccion_requerida(
        elemento="registro",
        parent=None,
    ):

        return messagebox.showwarning(
            title="Selección requerida",
            message=(
                f"Seleccione un {elemento} "
                "para continuar."
            ),
            parent=parent,
        )

    @staticmethod
    def registro_no_encontrado(
        elemento="registro",
        parent=None,
    ):

        return messagebox.showwarning(
            title="No encontrado",
            message=(
                f"No se encontró el "
                f"{elemento} solicitado."
            ),
            parent=parent,
        )

    @staticmethod
    def eliminar(
        elemento="registro",
        parent=None,
    ):

        return messagebox.askyesno(
            title="Confirmar eliminación",
            message=(
                f"¿Desea eliminar el "
                f"{elemento} seleccionado?"
            ),
            icon="warning",
            parent=parent,
        )

    @staticmethod
    def desactivar(
        elemento="registro",
        parent=None,
    ):

        return messagebox.askyesno(
            title="Confirmar desactivación",
            message=(
                f"¿Desea desactivar el "
                f"{elemento} seleccionado?"
            ),
            icon="warning",
            parent=parent,
        )

    @staticmethod
    def guardar_cambios(
        parent=None,
    ):

        return messagebox.askyesno(
            title="Guardar cambios",
            message="¿Desea guardar los cambios realizados?",
            parent=parent,
        )

    @staticmethod
    def error_bd(
        error,
        parent=None,
    ):

        return messagebox.showerror(
            title="Error de Base de Datos",
            message=(
                "Se produjo un error durante la operación.\n\n"
                f"{error}"
            ),
            parent=parent,
        )

    @staticmethod
    def error_validacion(
        mensaje,
        parent=None,
    ):

        return messagebox.showwarning(
            title="Validación",
            message=mensaje,
            parent=parent,
        )

    @staticmethod
    def operacion_cancelada(
        parent=None,
    ):

        return messagebox.showinfo(
            title="Operación cancelada",
            message="La operación fue cancelada por el usuario.",
            parent=parent,
        )