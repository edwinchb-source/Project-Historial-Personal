from models.seguridad import Seguridad
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService
from services.sesion_actual import SesionActual
from services.workforce_central_gateway import (
    CentralWorkforceReadOnlyError,
    WorkforceCentralGateway,
)


class ControllerSeguridad:
    def __init__(self):
        self.modelo = None if self._central() else Seguridad()

    @staticmethod
    def _central():
        return ConnectionConfigService.load().is_central

    def requiere_configuracion_inicial(self):
        if self._central():
            return False
        return self.modelo.contar_usuarios() == 0

    def crear_administrador_inicial(self, usuario, password, nombres, apellidos, correo=""):
        if self._central():
            raise ValueError(
                "La creación del primer administrador solo está disponible en modo LOCAL."
            )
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
        config = ConnectionConfigService.load()
        if config.is_central:
            datos = CentralSession.login(usuario, password)
        else:
            datos = self.modelo.autenticar(usuario, password)
            if datos:
                datos = {
                    **datos,
                    "origenSesion": "LOCAL",
                    "modoDatos": "LOCAL",
                    "centralConectado": False,
                }
        if datos:
            SesionActual.iniciar(datos)
        return datos

    def listar_usuarios(self):
        if self._central():
            return WorkforceCentralGateway.users()
        return self.modelo.listar_usuarios()

    def listar_roles(self):
        if self._central():
            return WorkforceCentralGateway.roles()
        return self.modelo.listar_roles()

    def obtener_usuario(self, id_usuario):
        if self._central():
            return WorkforceCentralGateway.user(id_usuario)
        return self.modelo.obtener_usuario(id_usuario)

    @staticmethod
    def _central_write_pending():
        raise CentralWorkforceReadOnlyError(
            "La Administración central está habilitada en consulta durante la Etapa 7. "
            "La creación de usuarios, edición de roles y cambio de contraseña se "
            "habilitarán después de validar permisos y auditoría en PostgreSQL."
        )

    def crear_usuario(self, **datos):
        if self._central():
            return self._central_write_pending()
        sesion = SesionActual.obtener()
        return self.modelo.crear_usuario(
            actor=sesion.usuario if sesion else "SISTEMA",
            **datos,
        )

    def actualizar_usuario(self, **datos):
        if self._central():
            return self._central_write_pending()
        sesion = SesionActual.obtener()
        return self.modelo.actualizar_usuario(
            actor=sesion.usuario if sesion else "SISTEMA",
            **datos,
        )

    def cambiar_password(self, id_usuario, password):
        if self._central():
            return self._central_write_pending()
        sesion = SesionActual.obtener()
        return self.modelo.cambiar_password(
            id_usuario=id_usuario,
            password=password,
            actor=sesion.usuario if sesion else "SISTEMA",
        )

    def listar_auditoria(self, limite=500, texto=""):
        if self._central():
            return WorkforceCentralGateway.audit(limite, texto)
        return self.modelo.listar_auditoria(limite, texto)
