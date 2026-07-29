from views.components.formulario_base import FormularioBase
from views.components.mensaje import Mensaje
from utils.validadores import Validador


class UnidadForm(FormularioBase):

    def __init__(
        self,
        master,
        controlador,
        unidad=None,
        al_guardar=None,
    ):

        self.controlador = controlador
        self.unidad = unidad
        self.al_guardar = al_guardar

        self.id_unidad = (
            unidad[0]
            if unidad is not None
            else None
        )

        titulo = (
            "Editar Unidad Minera"
            if unidad is not None
            else "Registrar Unidad Minera"
        )

        super().__init__(
            master=master,
            titulo=titulo,
            ancho=760,
            alto=760,
        )

        self._clientes = (
            self.controlador
            .obtener_clientes_combo()
        )

        self._crear_campos()

        if self.unidad is not None:

            self._cargar_datos()

        self.after(
            100,
            self._enfocar_primer_campo,
        )

    # =====================================================
    # CAMPOS
    # =====================================================

    def _crear_campos(self):

        clientes = [
            cliente["texto"]
            for cliente in self._clientes
        ]

        self.var_cliente = self.agregar_combo(
            nombre="Cliente",
            valores=clientes
            if clientes
            else ["Sin clientes"],
        )

        self.var_codigo = self.agregar_entry(
            nombre="Código",
        )

        self.var_nombre = self.agregar_entry(
            nombre="Unidad Minera",
        )

        self.var_departamento = self.agregar_entry(
            nombre="Departamento",
        )

        self.var_provincia = self.agregar_entry(
            nombre="Provincia",
        )

        self.var_distrito = self.agregar_entry(
            nombre="Distrito",
        )

        self.var_estado = self.agregar_combo(
            nombre="Estado",
            valores=[
                "ACTIVO",
                "INACTIVO",
            ],
            seleccionado="ACTIVO",
        )

    # =====================================================
    # CARGAR DATOS
    # =====================================================

    def _cargar_datos(self):

        if self.unidad is None:

            return

        id_cliente = self.unidad[1]

        for cliente in self._clientes:

            if cliente["id"] == id_cliente:

                self.establecer(
                    "Cliente",
                    cliente["texto"],
                )

                break

        self.establecer(
            "Código",
            self.unidad[2],
        )

        self.establecer(
            "Unidad Minera",
            self.unidad[3],
        )

        self.establecer(
            "Departamento",
            self.unidad[4],
        )

        self.establecer(
            "Provincia",
            self.unidad[5],
        )

        self.establecer(
            "Distrito",
            self.unidad[6],
        )

        self.establecer(
            "Estado",
            self.unidad[7],
        )

    # =====================================================
    # CLIENTE
    # =====================================================

    def _obtener_id_cliente(self):

        texto = self.obtener(
            "Cliente"
        )

        for cliente in self._clientes:

            if cliente["texto"] == texto:

                return cliente["id"]

        raise ValueError(
            "Debe seleccionar un cliente válido."
        )

    # =====================================================
    # VALIDAR
    # =====================================================

    def _validar(self):

        id_cliente = (
            self._obtener_id_cliente()
        )

        codigo = Validador.codigo(
            self.obtener("Código"),
            nombre="Código",
            longitud_maxima=20,
        )

        nombre = Validador.nombre(
            self.obtener(
                "Unidad Minera"
            ),
            campo="Unidad Minera",
            longitud_maxima=150,
        )

        departamento = Validador.nombre(
            self.obtener(
                "Departamento"
            ),
            campo="Departamento",
            longitud_maxima=100,
        )

        provincia = Validador.nombre(
            self.obtener(
                "Provincia"
            ),
            campo="Provincia",
            longitud_maxima=100,
        )

        distrito = Validador.nombre(
            self.obtener(
                "Distrito"
            ),
            campo="Distrito",
            longitud_maxima=100,
        )

        estado = Validador.estado(
            self.obtener(
                "Estado"
            )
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
    # GUARDAR
    # =====================================================

    def guardar(self):

        try:

            self.habilitar_guardar(
                False
            )

            datos = self._validar()

            if self.id_unidad is None:

                self.controlador.registrar(

                    id_cliente=datos["id_cliente"],

                    codigo=datos["codigo"],

                    nombre=datos["nombre"],

                    departamento=datos["departamento"],

                    provincia=datos["provincia"],

                    distrito=datos["distrito"],

                    estado=datos["estado"],

                )

                mensaje = (
                    "Unidad Minera registrada "
                    "correctamente."
                )

            else:

                self.controlador.actualizar(

                    id_unidad=self.id_unidad,

                    id_cliente=datos["id_cliente"],

                    codigo=datos["codigo"],

                    nombre=datos["nombre"],

                    departamento=datos["departamento"],

                    provincia=datos["provincia"],

                    distrito=datos["distrito"],

                    estado=datos["estado"],

                )

                mensaje = (
                    "Unidad Minera actualizada "
                    "correctamente."
                )

            Mensaje.exito(

                mensaje=mensaje,

                parent=self,

            )

            if callable(

                self.al_guardar

            ):

                self.al_guardar()

            self.cerrar()

        except ValueError as error:

            Mensaje.error_validacion(

                mensaje=str(error),

                parent=self,

            )

            self.habilitar_guardar(
                True
            )

        except Exception as error:

            Mensaje.error(

                mensaje=(

                    "No fue posible guardar "
                    "la Unidad Minera.\n\n"

                    f"{error}"

                ),

                parent=self,

            )

            self.habilitar_guardar(
                True
            )

    # =====================================================
    # LIMPIAR
    # =====================================================

    def limpiar(self):

        self.establecer(
            "Cliente",
            "",
        )

        self.establecer(
            "Código",
            "",
        )

        self.establecer(
            "Unidad Minera",
            "",
        )

        self.establecer(
            "Departamento",
            "",
        )

        self.establecer(
            "Provincia",
            "",
        )

        self.establecer(
            "Distrito",
            "",
        )

        self.establecer(
            "Estado",
            "ACTIVO",
        )

    # =====================================================
    # ENFOQUE
    # =====================================================

    def _enfocar_primer_campo(self):

        campo = self.campos.get(
            "Cliente"
        )

        if campo is None:

            return

        widget = campo[1]

        try:

            widget.focus_set()

        except Exception:

            pass