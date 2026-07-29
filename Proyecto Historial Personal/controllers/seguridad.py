from models.seguridad import Seguridad
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService
from services.sesion_actual import SesionActual
from services.workforce_central_gateway import WorkforceCentralGateway


class ControllerSeguridad:
    def __init__(self):
        self.modelo = None if self._central() else Seguridad()

    @staticmethod
    def _central():
        return ConnectionConfigService.load().is_central

    @staticmethod
    def _central_escritura():
        return ConnectionConfigService.load().allows_central_writes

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

    def crear_usuario(self, **datos):
        if self._central():
            return WorkforceCentralGateway.create_user({
                "username": str(datos.get("usuario") or "").strip(),
                "password": str(datos.get("password") or ""),
                "first_names": str(datos.get("nombres") or "").strip(),
                "last_names": str(datos.get("apellidos") or "").strip(),
                "email": str(datos.get("correo") or "").strip(),
                "role_code": str(datos.get("rol_codigo") or "CONSULTA").strip().upper(),
            })
        sesion = SesionActual.obtener()
        return self.modelo.crear_usuario(
            actor=sesion.usuario if sesion else "SISTEMA",
            **datos,
        )

    def actualizar_usuario(self, **datos):
        if self._central():
            id_usuario = int(datos.pop("id_usuario"))
            return WorkforceCentralGateway.update_user(id_usuario, {
                "first_names": str(datos.get("nombres") or "").strip(),
                "last_names": str(datos.get("apellidos") or "").strip(),
                "email": str(datos.get("correo") or "").strip(),
                "role_code": str(datos.get("rol_codigo") or "CONSULTA").strip().upper(),
                "status": str(datos.get("estado") or "ACTIVO").strip().upper(),
            })
        sesion = SesionActual.obtener()
        return self.modelo.actualizar_usuario(
            actor=sesion.usuario if sesion else "SISTEMA",
            **datos,
        )

    def cambiar_password(self, id_usuario, password):
        if self._central():
            return WorkforceCentralGateway.reset_user_password(
                int(id_usuario),
                str(password),
                revoke_sessions=True,
            )
        sesion = SesionActual.obtener()
        return self.modelo.cambiar_password(
            id_usuario=id_usuario,
            password=password,
            actor=sesion.usuario if sesion else "SISTEMA",
        )

    def listar_permisos(self):
        if not self._central():
            return []
        return WorkforceCentralGateway.permissions()

    def permisos_rol(self, id_rol):
        if not self._central():
            return []
        return WorkforceCentralGateway.role_permissions(int(id_rol))

    def actualizar_permisos_rol(self, id_rol, codigos):
        if not self._central():
            raise ValueError("Los permisos centrales solo están disponibles en modo central.")
        return WorkforceCentralGateway.update_role_permissions(int(id_rol), list(codigos))

    def listar_dispositivos(self):
        if not self._central():
            return []
        return WorkforceCentralGateway.devices()

    def cambiar_estado_dispositivo(self, codigo, estado):
        if not self._central():
            raise ValueError("La gestión de dispositivos solo está disponible en modo central.")
        return WorkforceCentralGateway.update_device_status(codigo, estado)

    def listar_sesiones(self):
        if not self._central():
            return []
        return WorkforceCentralGateway.sessions()

    def revocar_sesion(self, id_sesion, motivo="Revocación administrativa"):
        if not self._central():
            raise ValueError("La gestión de sesiones solo está disponible en modo central.")
        return WorkforceCentralGateway.revoke_session(int(id_sesion), motivo)

    def revocar_sesiones_usuario(self, id_usuario, motivo="Revocación administrativa"):
        if not self._central():
            raise ValueError("La gestión de sesiones solo está disponible en modo central.")
        return WorkforceCentralGateway.revoke_user_sessions(int(id_usuario), motivo)

    def listar_auditoria(self, limite=500, texto=""):
        if self._central():
            return WorkforceCentralGateway.audit(limite, texto)
        return self.modelo.listar_auditoria(limite, texto)
