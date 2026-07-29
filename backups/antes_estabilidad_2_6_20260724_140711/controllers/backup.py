from utils.backup import (
    realizar_backup,
    listar_backups,
    restaurar_backup,
)


class ControllerBackup:

    # =====================================================
    # CREAR
    # =====================================================

    def crear(self):

        return realizar_backup()

    # =====================================================
    # LISTAR
    # =====================================================

    def listar(self):

        return listar_backups()

    # =====================================================
    # RESTAURAR
    # =====================================================

    def restaurar(
        self,
        archivo,
    ):

        return restaurar_backup(
            archivo,
        )
