from models.seguridad import Seguridad
from services.sesion_actual import SesionActual


class ControllerSeguridad:
    def __init__(self):
        self.modelo = Seguridad()

    def requiere_configuracion_inicial(self):
        return self.modelo.contar_usuarios() == 0

    def crear_administrador_inicial(self, usuario, password, nombres, apellidos, correo=""):
        return self.modelo.crear_usuario(
            usuario=usuario,
            password=password,
            nombres=nombres,
            apellidos=apellidos,
            correo=correo,
            rol_codigo="ADMINISTRADOR",
            actor="CONFIGURACION_INICIAL",
        )

    def autenticar(self, usuario, password):
        datos = self.modelo.autenticar(usuario, password)
        if datos:
            SesionActual.iniciar(datos)
        return datos

    def listar_usuarios(self):
        return self.modelo.listar_usuarios()

    def listar_roles(self):
        return self.modelo.listar_roles()

    def obtener_usuario(self, id_usuario):
        return self.modelo.obtener_usuario(id_usuario)

    def crear_usuario(self, **datos):
        sesion = SesionActual.obtener()
        return self.modelo.crear_usuario(actor=sesion.usuario if sesion else "SISTEMA", **datos)

    def actualizar_usuario(self, **datos):
        sesion = SesionActual.obtener()
        return self.modelo.actualizar_usuario(actor=sesion.usuario if sesion else "SISTEMA", **datos)

    def cambiar_password(self, id_usuario, password):
        sesion = SesionActual.obtener()
        return self.modelo.cambiar_password(
            id_usuario=id_usuario,
            password=password,
            actor=sesion.usuario if sesion else "SISTEMA",
        )

    def listar_auditoria(self, limite=500, texto=""):
        return self.modelo.listar_auditoria(limite, texto)
