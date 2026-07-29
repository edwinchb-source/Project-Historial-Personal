from models.proyecto import Proyecto


class ControllerProyectos:

    def __init__(self):

        self.modelo = Proyecto()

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
        id_proyecto,
    ):

        if not id_proyecto:

            raise ValueError(
                "Debe seleccionar un proyecto."
            )

        return self.modelo.obtener_por_id(
            id_proyecto,
        )

    # =====================================================
    # OBTENER POR CÓDIGO
    # =====================================================

    def obtener_por_codigo(
        self,
        codigo,
    ):

        codigo = codigo.strip()

        if not codigo:

            raise ValueError(
                "Debe ingresar el código."
            )

        return self.modelo.obtener_por_codigo(
            codigo,
        )
    
    # =====================================================
    # REGISTRAR
    # =====================================================

    def registrar(
        self,
        id_contrato,
        id_unidad,
        codigo,
        nombre,
        fecha_inicio,
        fecha_fin,
        estado="ACTIVO",
    ):

        codigo = codigo.strip().upper()

        nombre = nombre.strip()

        existente = self.modelo.obtener_por_codigo(
            codigo
        )

        if existente:

            raise ValueError(
                "El código del proyecto ya existe."
            )

        return self.modelo.registrar(

            id_contrato,

            id_unidad,

            codigo,

            nombre,

            fecha_inicio,

            fecha_fin,

            estado,

        )

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_proyecto,
        id_contrato,
        id_unidad,
        codigo,
        nombre,
        fecha_inicio,
        fecha_fin,
        estado="ACTIVO",
    ):

        codigo = codigo.strip().upper()

        nombre = nombre.strip()

        existente = self.modelo.obtener_por_codigo(
            codigo
        )

        if (
            existente
            and existente[0] != id_proyecto
        ):

            raise ValueError(
                "El código del proyecto ya existe."
            )

        return self.modelo.actualizar(

            id_proyecto,

            id_contrato,

            id_unidad,

            codigo,

            nombre,

            fecha_inicio,

            fecha_fin,

            estado,

        )
    
    # =====================================================
    # ELIMINAR
    # =====================================================

    def eliminar(
        self,
        id_proyecto,
    ):

        if not id_proyecto:

            raise ValueError(
                "Debe seleccionar un proyecto."
            )

        return self.modelo.eliminar(
            id_proyecto,
        )

    # =====================================================
    # REFRESCAR
    # =====================================================

    def refrescar(self):

        return self.modelo.listar()