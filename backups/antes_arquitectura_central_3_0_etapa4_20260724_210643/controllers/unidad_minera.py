from models.cliente import Cliente
from models.unidad_minera import UnidadMinera
from utils.validadores import Validador


class ControllerUnidadMinera:

    def __init__(self):

        self.modelo = UnidadMinera()
        self.modelo_cliente = Cliente()

    # =====================================================
    # LISTAR
    # =====================================================

    def listar(self):

        return self.modelo.listar()

    # =====================================================
    # BUSCAR
    # =====================================================

    def buscar(self, texto):

        texto = Validador.limpiar(texto)

        if not texto:

            return self.listar()

        return self.modelo.buscar(texto)

    # =====================================================
    # OBTENER POR ID
    # =====================================================

    def obtener_por_id(self, id_unidad):

        id_unidad = Validador.entero(
            id_unidad,
            nombre="ID de unidad minera",
            minimo=1,
        )

        unidad = self.modelo.obtener_por_id(
            id_unidad
        )

        if unidad is None:

            raise ValueError(
                "La unidad minera seleccionada no existe."
            )

        return unidad

    # =====================================================
    # LISTAR CLIENTES
    # =====================================================

    def listar_clientes(self):

        clientes = self.modelo_cliente.listar()

        return [
            cliente
            for cliente in clientes
            if str(cliente[5]).upper() == "ACTIVO"
        ]

    # =====================================================
    # OBTENER CLIENTES PARA COMBO
    # =====================================================

    def obtener_clientes_combo(self):

        clientes = self.listar_clientes()

        resultado = []

        for cliente in clientes:

            resultado.append({
                "id": cliente[0],
                "codigo": cliente[1],
                "nombre": cliente[2],
                "texto": (
                    f"{cliente[1]} - {cliente[2]}"
                ),
            })

        return resultado

    # =====================================================
    # REGISTRAR
    # =====================================================

    def registrar(
        self,
        id_cliente,
        codigo,
        nombre,
        departamento,
        provincia,
        distrito,
        estado="ACTIVO",
    ):

        datos = self._validar_datos(
            id_cliente=id_cliente,
            codigo=codigo,
            nombre=nombre,
            departamento=departamento,
            provincia=provincia,
            distrito=distrito,
            estado=estado,
        )

        existente = self.modelo.buscar_por_codigo(
            datos["codigo"]
        )

        if existente is not None:

            raise ValueError(
                "Ya existe una unidad minera "
                "con el código ingresado."
            )

        self.modelo.registrar(
            id_cliente=datos["id_cliente"],
            codigo=datos["codigo"],
            nombre=datos["nombre"],
            departamento=datos["departamento"],
            provincia=datos["provincia"],
            distrito=datos["distrito"],
            estado=datos["estado"],
        )

        return True

    # =====================================================
    # ACTUALIZAR
    # =====================================================

    def actualizar(
        self,
        id_unidad,
        id_cliente,
        codigo,
        nombre,
        departamento,
        provincia,
        distrito,
        estado="ACTIVO",
    ):

        id_unidad = Validador.entero(
            id_unidad,
            nombre="ID de unidad minera",
            minimo=1,
        )

        unidad_actual = self.modelo.obtener_por_id(
            id_unidad
        )

        if unidad_actual is None:

            raise ValueError(
                "La unidad minera que desea actualizar "
                "no existe."
            )

        datos = self._validar_datos(
            id_cliente=id_cliente,
            codigo=codigo,
            nombre=nombre,
            departamento=departamento,
            provincia=provincia,
            distrito=distrito,
            estado=estado,
        )

        existente = self.modelo.buscar_por_codigo(
            datos["codigo"]
        )

        if (
            existente is not None
            and int(existente[0]) != id_unidad
        ):

            raise ValueError(
                "Ya existe otra unidad minera "
                "con el código ingresado."
            )

        self.modelo.actualizar(
            id_unidad=id_unidad,
            id_cliente=datos["id_cliente"],
            codigo=datos["codigo"],
            nombre=datos["nombre"],
            departamento=datos["departamento"],
            provincia=datos["provincia"],
            distrito=datos["distrito"],
            estado=datos["estado"],
        )

        return True

    # =====================================================
    # ELIMINAR / DESACTIVAR
    # =====================================================

    def eliminar(self, id_unidad):

        id_unidad = Validador.entero(
            id_unidad,
            nombre="ID de unidad minera",
            minimo=1,
        )

        unidad = self.modelo.obtener_por_id(
            id_unidad
        )

        if unidad is None:

            raise ValueError(
                "La unidad minera seleccionada no existe."
            )

        if str(unidad[7]).upper() == "INACTIVO":

            raise ValueError(
                "La unidad minera ya se encuentra inactiva."
            )

        self.modelo.eliminar(
            id_unidad
        )

        return True

    # =====================================================
    # INDICADORES
    # =====================================================

    def obtener_indicadores(self):

        unidades = self.listar()

        total = len(unidades)

        activas = sum(
            1
            for unidad in unidades
            if str(unidad[7]).upper() == "ACTIVO"
        )

        inactivas = sum(
            1
            for unidad in unidades
            if str(unidad[7]).upper() == "INACTIVO"
        )

        clientes = {
            unidad[1]
            for unidad in unidades
            if unidad[1] is not None
        }

        return {
            "total": total,
            "activas": activas,
            "inactivas": inactivas,
            "clientes": len(clientes),
        }

    # =====================================================
    # VALIDACIONES
    # =====================================================

    def _validar_datos(
        self,
        id_cliente,
        codigo,
        nombre,
        departamento,
        provincia,
        distrito,
        estado,
    ):

        id_cliente = Validador.entero(
            id_cliente,
            nombre="Cliente",
            minimo=1,
        )

        cliente = self.modelo_cliente.obtener_por_id(
            id_cliente
        )

        if cliente is None:

            raise ValueError(
                "El cliente seleccionado no existe."
            )

        if str(cliente[5]).upper() != "ACTIVO":

            raise ValueError(
                "El cliente seleccionado se encuentra "
                "inactivo."
            )

        codigo = Validador.codigo(
            codigo,
            nombre="Código",
            longitud_maxima=20,
        )

        nombre = Validador.nombre(
            nombre,
            campo="Nombre de la unidad minera",
            longitud_maxima=150,
        )

        departamento = Validador.nombre(
            departamento,
            campo="Departamento",
            longitud_maxima=100,
        )

        provincia = Validador.nombre(
            provincia,
            campo="Provincia",
            longitud_maxima=100,
        )

        distrito = Validador.nombre(
            distrito,
            campo="Distrito",
            longitud_maxima=100,
        )

        estado = Validador.estado(
            estado
        )

        return {
            "id_cliente": id_cliente,
            "codigo": codigo,
            "nombre": nombre,
            "departamento": departamento,
            "provincia": provincia,
            "distrito": distrito,
            "estado": estado,
        }
    
    # =====================================================
    # LISTAR POR CLIENTE
    # =====================================================

    def listar_por_cliente(
        self,
        id_cliente,
    ):

        return self.modelo.listar_por_cliente(
            id_cliente
        )