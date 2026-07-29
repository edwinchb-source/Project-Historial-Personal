from dataclasses import dataclass, field
from typing import Optional, Set


@dataclass
class DatosSesion:
    id_usuario: int
    usuario: str
    nombres: str
    apellidos: str
    rol: str
    permisos: Set[str] = field(default_factory=set)

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}".strip() or self.usuario


class SesionActual:
    _sesion: Optional[DatosSesion] = None

    @classmethod
    def iniciar(cls, datos: dict) -> None:
        cls._sesion = DatosSesion(
            id_usuario=int(datos["idUsuario"]),
            usuario=str(datos["usuario"]),
            nombres=str(datos.get("nombres") or ""),
            apellidos=str(datos.get("apellidos") or ""),
            rol=str(datos.get("rol") or "SIN ROL"),
            permisos=set(datos.get("permisos") or []),
        )
        try:
            from services.auditoria_operativa import AuditoriaOperativa

            AuditoriaOperativa().establecer_contexto(
                usuario=cls._sesion.usuario,
                id_usuario=cls._sesion.id_usuario,
            )
        except Exception:
            # La sesión no debe bloquearse por una falla secundaria de auditoría.
            pass

    @classmethod
    def cerrar(cls) -> None:
        try:
            from services.auditoria_operativa import AuditoriaOperativa

            AuditoriaOperativa().limpiar_contexto()
        except Exception:
            pass
        cls._sesion = None

    @classmethod
    def activa(cls) -> bool:
        return cls._sesion is not None

    @classmethod
    def obtener(cls) -> Optional[DatosSesion]:
        return cls._sesion

    @classmethod
    def puede(cls, permiso: str) -> bool:
        if cls._sesion is None:
            # Mantiene compatibilidad cuando una vista se ejecuta directamente en desarrollo.
            return True
        return permiso in cls._sesion.permisos or "SISTEMA.ADMIN" in cls._sesion.permisos
