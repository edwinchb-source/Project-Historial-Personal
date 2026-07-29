from models.certificacion import Certificacion


class ControllerCertificaciones:
    def __init__(self):
        self.modelo = Certificacion()

    def listar(self, texto="", estado="TODOS", categoria="TODAS"):
        return self.modelo.listar(texto, estado, categoria)

    def indicadores(self):
        return self.modelo.indicadores()

    def colaboradores(self):
        return self.modelo.listar_colaboradores_activos()

    def tipos(self, solo_activos=False):
        return self.modelo.listar_tipos(solo_activos)

    def obtener(self, id_certificacion):
        return self.modelo.obtener(id_certificacion)

    def registrar(self, *args, **kwargs):
        return self.modelo.registrar(*args, **kwargs)

    def actualizar(self, *args, **kwargs):
        return self.modelo.actualizar(*args, **kwargs)

    def desactivar(self, id_certificacion):
        return self.modelo.desactivar(id_certificacion)

    def registrar_tipo(self, *args, **kwargs):
        return self.modelo.registrar_tipo(*args, **kwargs)

    def actualizar_tipo(self, *args, **kwargs):
        return self.modelo.actualizar_tipo(*args, **kwargs)

    def obtener_tipo(self, id_tipo):
        return self.modelo.obtener_tipo(id_tipo)
