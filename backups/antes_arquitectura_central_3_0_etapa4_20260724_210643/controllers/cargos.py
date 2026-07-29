from models.cargo import Cargo


class ControllerCargos:

    def __init__(self):

        self.modelo = Cargo()

    # =====================================================
    # LISTAR
    # =====================================================

    def listar(self):

        return self.modelo.listar()

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar(
        self,
        texto,
    ):

        texto = texto.strip()

        if not texto:

            return self.modelo.listar()

        return self.modelo.buscar(
            texto,
        )

    # =====================================================
    # OBTENER POR ID
    # =====================================================

    def obtener_por_id(
        self,
        id_cargo,
    ):

        if not id_cargo:

            raise ValueError(
                "Debe indicar un cargo."
            )

        return self.modelo.obtener_por_id(
            id_cargo,
        )

    # =====================================================
    # OBTENER POR CÓDIGO
    # =====================================================

    def obtener_por_codigo(
        self,
        codigo,
    ):

        codigo = codigo.strip().upper()

        if not codigo:

            raise ValueError(
                "Debe indicar un código."
            )

        return self.modelo.obtener_por_codigo(
            codigo,
        )
    
    # =====================================================
    # REGISTRAR
    # =====================================================

    def registrar(
        self,
        id_especialidad,
        codigo,
        nombre,
        categoria,
        descripcion,
        estado="ACTIVO",
    ):

        if not id_especialidad:

            raise ValueError(
                "Debe seleccionar una especialidad."
            )

        codigo = codigo.strip()

        nombre = nombre.strip()

        categoria = categoria.strip()

        descripcion = descripcion.strip()

        if not codigo:

            raise ValueError(
                "Debe ingresar el código."
            )

        if not nombre:

            raise ValueError(
                "Debe ingresar el nombre."
            )

        if not categoria:

            raise ValueError(
                "Debe ingresar la categoría."
            )

        existente = self.modelo.obtener_por_codigo(
            codigo
        )

        if existente:

            raise ValueError(
                "El código ya existe."
            )

        return self.modelo.registrar(

            id_especialidad,

            codigo,

            nombre,

            categoria,

            descripcion,

            estado,

        )

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_cargo,
        id_especialidad,
        codigo,
        nombre,
        categoria,
        descripcion,
        estado="ACTIVO",
    ):

        if not id_especialidad:

            raise ValueError(
                "Debe seleccionar una especialidad."
            )

        codigo = codigo.strip()

        nombre = nombre.strip()

        categoria = categoria.strip()

        descripcion = descripcion.strip()

        if not codigo:

            raise ValueError(
                "Debe ingresar el código."
            )

        if not nombre:

            raise ValueError(
                "Debe ingresar el nombre."
            )

        if not categoria:

            raise ValueError(
                "Debe ingresar la categoría."
            )

        existente = self.modelo.obtener_por_codigo(
            codigo
        )

        if (
            existente
            and existente[0] != id_cargo
        ):

            raise ValueError(
                "El código ya existe."
            )

        return self.modelo.actualizar(

            id_cargo,

            id_especialidad,

            codigo,

            nombre,

            categoria,

            descripcion,

            estado,

        )

    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar(
        self,
        id_cargo,
    ):

        if not id_cargo:

            raise ValueError(
                "Debe seleccionar un cargo."
            )

        return self.modelo.eliminar(
            id_cargo,
        )

    # =====================================================
    # REFRESCAR
    # =====================================================

    def refrescar(self):

        return self.modelo.listar()