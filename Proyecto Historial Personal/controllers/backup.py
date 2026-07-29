from pathlib import Path

from services.auditoria_operativa import AuditoriaOperativa
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService
from services.workforce_central_gateway import CentralWorkforceReadOnlyError
from utils.backup import realizar_backup, listar_backups, restaurar_backup


class ControllerBackup:
    def __init__(self):
        self.central = ConnectionConfigService.load().is_central
        self.auditoria = None if self.central else AuditoriaOperativa()
        self._central_items = {}

    def crear(self):
        if self.central:
            item = CentralSession.client().create_central_backup()
            path = Path(str(item.get("name") or "respaldo_central.dump"))
            self._central_items[path.name] = item
            return path
        ruta = realizar_backup()
        self.auditoria.registrar_evento(
            modulo="BACKUP",
            accion="CREAR_RESPALDO",
            entidad="BaseDatos",
            registro_id=Path(ruta).name,
            detalle={"ruta": str(ruta)},
        )
        return ruta

    def listar(self):
        if self.central:
            items = CentralSession.client().list_central_backups()
            self._central_items = {
                str(item.get("name") or ""): item for item in items
            }
            return [Path(name) for name in self._central_items if name]
        return listar_backups()


    def metadata(self, archivo):
        """Devuelve metadatos uniformes sin asumir que el archivo sea local."""
        nombre = Path(archivo).name
        if self.central:
            return dict(self._central_items.get(nombre) or {})
        ruta = Path(archivo)
        if not ruta.exists():
            return {"name": nombre}
        stat = ruta.stat()
        return {
            "name": nombre,
            "size_bytes": int(stat.st_size),
            "created_at": stat.st_mtime,
            "engine": "sqlite",
        }

    def restaurar(self, archivo):
        if self.central:
            raise CentralWorkforceReadOnlyError(
                "La restauración central permanece bloqueada durante PRUEBA CENTRAL. "
                "Los respaldos PostgreSQL pueden crearse y auditarse, pero la "
                "restauración requiere una ventana administrativa controlada."
            )
        ruta = restaurar_backup(archivo)
        self.auditoria.registrar_evento(
            modulo="BACKUP",
            accion="RESTAURAR_RESPALDO",
            entidad="BaseDatos",
            registro_id=Path(archivo).name,
            detalle={"base_restaurada": str(ruta)},
        )
        return ruta
