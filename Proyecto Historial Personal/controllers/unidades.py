from models.unidad_minera import UnidadMinera
from models.cliente import Cliente


modelo = UnidadMinera()
cliente = Cliente()


def titulo(texto):

    print("\n" + "=" * 80)
    print(texto)
    print("=" * 80)


def pausar():

    input("\nPresione ENTER para continuar...")


def registrar_unidad():

    titulo("REGISTRAR UNIDAD MINERA")

    try:

        clientes = cliente.listar()

        if not clientes:

            print("\nNo existen clientes registrados.")
            pausar()
            return

        print("\nCLIENTES")

        print(f"{'ID':<5}{'CODIGO':<10}{'NOMBRE'}")
        print("-" * 80)

        for fila in clientes:

            print(
                f"{fila[0]:<5}"
                f"{fila[1]:<10}"
                f"{fila[2]}"
            )

        id_cliente = input("\nID Cliente: ").strip()

        codigo = input("Código Unidad: ").strip().upper()
        nombre = input("Nombre: ").strip()
        departamento = input("Departamento: ").strip()
        provincia = input("Provincia: ").strip()
        distrito = input("Distrito: ").strip()

        if modelo.buscar_por_codigo(codigo):

            print("\nLa unidad ya existe.")
            pausar()
            return

        modelo.registrar(
            id_cliente,
            codigo,
            nombre,
            departamento,
            provincia,
            distrito
        )

        print("\nUnidad Minera registrada correctamente.")

    except Exception as e:

        print(f"\nError: {e}")

    pausar()


def listar_unidades():

    titulo("LISTADO DE UNIDADES MINERAS")

    try:

        datos = modelo.listar()

        if not datos:

            print("\nNo existen unidades registradas.")

        else:

            print(
                f"{'ID':<5}"
                f"{'COD':<8}"
                f"{'NOMBRE':<30}"
                f"{'DEPARTAMENTO':<18}"
                f"{'ESTADO'}"
            )

            print("-" * 80)

            for fila in datos:

                print(
                    f"{fila[0]:<5}"
                    f"{fila[2]:<8}"
                    f"{fila[3]:<30}"
                    f"{fila[4]:<18}"
                    f"{fila[7]}"
                )

    except Exception as e:

        print(f"\nError: {e}")

    pausar()