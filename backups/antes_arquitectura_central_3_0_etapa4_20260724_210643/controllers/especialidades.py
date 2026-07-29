from models.especialidad import Especialidad


class ControllerEspecialidades:

    def __init__(self):

        self.modelo = Especialidad()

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
        id_especialidad,
    ):

        if not id_especialidad:

            raise ValueError(
                "Debe indicar una especialidad."
            )

        return self.modelo.obtener_por_id(
            id_especialidad,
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
        codigo,
        nombre,
        descripcion,
    ):

        codigo = codigo.strip()

        nombre = nombre.strip()

        descripcion = descripcion.strip()

        if not codigo:

            raise ValueError(
                "Debe ingresar el código."
            )

        if not nombre:

            raise ValueError(
                "Debe ingresar el nombre."
            )

        existente = self.modelo.obtener_por_codigo(
            codigo
        )

        if existente:

            raise ValueError(
                "El código ya existe."
            )

        return self.modelo.registrar(
            codigo,
            nombre,
            descripcion,
        )

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_especialidad,
        codigo,
        nombre,
        descripcion,
        estado,
    ):

        codigo = codigo.strip()

        nombre = nombre.strip()

        descripcion = descripcion.strip()

        if not codigo:

            raise ValueError(
                "Debe ingresar el código."
            )

        if not nombre:

            raise ValueError(
                "Debe ingresar el nombre."
            )

        existente = self.modelo.obtener_por_codigo(
            codigo
        )

        if (
            existente
            and existente[0] != id_especialidad
        ):

            raise ValueError(
                "El código ya existe."
            )

        return self.modelo.actualizar(
            id_especialidad,
            codigo,
            nombre,
            descripcion,
            estado,
        )
    
    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar(
        self,
        id_especialidad,
    ):

        if not id_especialidad:

            raise ValueError(
                "Debe seleccionar una especialidad."
            )

        return self.modelo.eliminar(
            id_especialidad,
        )

    # =====================================================
    # REFRESCAR
    # =====================================================

    def refrescar(self):

        return self.modelo.listar()