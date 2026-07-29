from models.cliente import Cliente


class ControllerClientes:

    def __init__(self):

        self.modelo = Cliente()

    # =====================================================
    # LISTAR
    # =====================================================

    def listar(self):

        return self.modelo.listar()

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar(self, texto):

        texto = texto.strip()

        if texto == "":

            return self.listar()

        return self.modelo.buscar(texto)

    # =====================================================
    # OBTENER POR ID
    # =====================================================

    def obtener_por_id(self, id_cliente):

        return self.modelo.obtener_por_id(
            id_cliente
        )

    # =====================================================
    # BUSCAR POR CÓDIGO
    # =====================================================

    def buscar_por_codigo(self, codigo):

        return self.modelo.buscar_por_codigo(
            codigo
        )

    # =====================================================
    # REGISTRAR
    # =====================================================

    def registrar(
        self,
        codigo,
        nombre,
        razon_social,
        ruc,
    ):

        codigo = codigo.strip().upper()
        nombre = nombre.strip()
        razon_social = razon_social.strip()
        ruc = ruc.strip()

        if codigo == "":

            raise ValueError(
                "Debe ingresar el código."
            )

        if nombre == "":

            raise ValueError(
                "Debe ingresar el nombre."
            )

        if razon_social == "":

            raise ValueError(
                "Debe ingresar la razón social."
            )

        if len(ruc) != 11:

            raise ValueError(
                "El RUC debe tener 11 dígitos."
            )

        if not ruc.isdigit():

            raise ValueError(
                "El RUC debe contener solo números."
            )

        if self.buscar_por_codigo(codigo):

            raise ValueError(
                "El código ya existe."
            )

        self.modelo.registrar(
            codigo,
            nombre,
            razon_social,
            ruc,
        )

        return True

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_cliente,
        codigo,
        nombre,
        razon_social,
        ruc,
        estado="ACTIVO",
    ):

        codigo = codigo.strip().upper()
        nombre = nombre.strip()
        razon_social = razon_social.strip()
        ruc = ruc.strip()

        if codigo == "":

            raise ValueError(
                "Debe ingresar el código."
            )

        if nombre == "":

            raise ValueError(
                "Debe ingresar el nombre."
            )

        if razon_social == "":

            raise ValueError(
                "Debe ingresar la razón social."
            )

        if len(ruc) != 11:

            raise ValueError(
                "El RUC debe tener 11 dígitos."
            )

        if not ruc.isdigit():

            raise ValueError(
                "El RUC debe contener solo números."
            )

        cliente = self.buscar_por_codigo(
            codigo
        )

        if (
            cliente is not None
            and cliente[0] != id_cliente
        ):

            raise ValueError(
                "El código ya pertenece a otro cliente."
            )

        self.modelo.actualizar(
            id_cliente,
            codigo,
            nombre,
            razon_social,
            ruc,
            estado,
        )

        return True

    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar(self, id_cliente):

        self.modelo.eliminar(
            id_cliente
        )

        return True