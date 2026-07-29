from pathlib import Path

from services.auditoria_operativa import AuditoriaOperativa
from utils.backup import realizar_backup, listar_backups, restaurar_backup


class ControllerBackup:
    def __init__(self):
        self.auditoria = AuditoriaOperativa()

    def crear(self):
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
        return listar_backups()

    def restaurar(self, archivo):
        ruta = restaurar_backup(archivo)
        self.auditoria.registrar_evento(
            modulo="BACKUP",
            accion="RESTAURAR_RESPALDO",
            entidad="BaseDatos",
            registro_id=Path(archivo).name,
            detalle={"base_restaurada": str(ruta)},
        )
        return ruta
