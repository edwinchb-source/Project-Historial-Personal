from controllers.clientes import (
    registrar_cliente,
    listar_clientes,
)

from controllers.unidades import (
    registrar_unidad,
    listar_unidades,
)

from controllers.contratos import (
    registrar_contrato,
    listar_contratos,
)

from controllers.especialidades import (
    registrar_especialidad,
    listar_especialidades,
)

from controllers.cargos import (
    registrar_cargo,
    listar_cargos,
)

from controllers.proyectos import (
    registrar_proyecto,
    listar_proyectos,
)

from controllers.colaboradores import (
    registrar_colaborador,
    listar_colaboradores,
    buscar_colaborador,
    actualizar_colaborador,
    eliminar_colaborador,
)

from controllers.participaciones import (
    registrar_participacion,
    historial_colaborador,
    eliminar_participacion,
)

from controllers.consultas import menu_consultas

from controllers.dashboard import ControllerDashboard

from controllers.ranking import ControllerRanking

from controllers.recomendador import ControllerRecomendador

from controllers.indicadores import indicadores

from controllers.reportes import (
    exportar_excel,
    exportar_pdf,
)

from controllers.backup import (
    crear_backup,
    recuperar_backup,
)


ANCHO = 80


def limpiar():
    """Genera separación visual antes de mostrar el menú principal."""

    print("\n" * 3)


def titulo():
    """Muestra el encabezado principal del sistema."""

    print("=" * ANCHO)
    print("SISTEMA HISTÓRICO DE PERSONAL - MAININ".center(ANCHO))
    print("=" * ANCHO)


def mostrar_menu():
    """Muestra las opciones disponibles en el menú principal."""

    print(
        """
============================ DATOS MAESTROS ============================

1. Registrar cliente
2. Listar clientes

3. Registrar unidad minera
4. Listar unidades mineras

5. Registrar contrato
6. Listar contratos

7. Registrar especialidad
8. Listar especialidades

9. Registrar cargo
10. Listar cargos

=============================== OPERACIÓN ===============================

11. Registrar proyecto
12. Listar proyectos

13. Registrar colaborador
14. Listar colaboradores
15. Buscar colaborador
16. Actualizar colaborador
17. Eliminar colaborador

18. Registrar experiencia laboral
19. Hoja de vida técnica

=============================== GESTIÓN =================================

20. Eliminar experiencia laboral
21. Dashboard Ejecutivo
22. Indicadores
23. Ranking de Experiencia
24. Motor de Recomendación
25. Consultas Avanzadas

============================== REPORTES ================================

26. Exportar Excel
27. Exportar PDF
============================= MANTENIMIENTO =============================

28. Crear Backup
29. Restaurar Backup

0. Salir
"""
    )


def ejecutar():
    """Controla la navegación y ejecución del menú principal."""

    while True:
        limpiar()
        titulo()
        mostrar_menu()

        opcion = input("Seleccione una opción: ").strip()

        if opcion == "1":
            registrar_cliente()

        elif opcion == "2":
            listar_clientes()

        elif opcion == "3":
            registrar_unidad()

        elif opcion == "4":
            listar_unidades()

        elif opcion == "5":
            registrar_contrato()

        elif opcion == "6":
            listar_contratos()

        elif opcion == "7":
            registrar_especialidad()

        elif opcion == "8":
            listar_especialidades()

        elif opcion == "9":
            registrar_cargo()

        elif opcion == "10":
            listar_cargos()

        elif opcion == "11":
            registrar_proyecto()

        elif opcion == "12":
            listar_proyectos()

        elif opcion == "13":
            registrar_colaborador()

        elif opcion == "14":
            listar_colaboradores()

        elif opcion == "15":
            buscar_colaborador()

        elif opcion == "16":
            actualizar_colaborador()

        elif opcion == "17":
            eliminar_colaborador()

        elif opcion == "18":
            registrar_participacion()

        elif opcion == "19":
            historial_colaborador()

        elif opcion == "20":
            eliminar_participacion()

        elif opcion == "21":
            ControllerDashboard().menu()

        elif opcion == "22":
            indicadores()

        elif opcion == "23":
            ControllerRanking().menu()

        elif opcion == "24":
            ControllerRecomendador().menu()

        elif opcion == "25":
            menu_consultas()

        elif opcion == "26":
            exportar_excel()

        elif opcion == "27":
            exportar_pdf()

        elif opcion == "28":
            crear_backup()

        elif opcion == "29":
            recuperar_backup()

        elif opcion == "0":
            print("\nGracias por utilizar el sistema.")
            break

        else:
            input(
                "\nOpción inválida. "
                "Presione ENTER para continuar..."
            )


def menu():
    """Punto de entrada del controlador del menú."""

    ejecutar()
