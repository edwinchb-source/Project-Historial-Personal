from views.components.formulario_base import FormularioBase
from views.components.mensaje import Mensaje
from utils.validadores import Validador


class ClienteForm(FormularioBase):

    def __init__(
        self,
        master,
        controlador,
        cliente=None,
        al_guardar=None,
    ):

        self.controlador = controlador
        self.cliente = cliente
        self.al_guardar = al_guardar

        self.id_cliente = (
            cliente[0]
            if cliente is not None
            else None
        )

        titulo = (
            "Editar cliente"
            if cliente is not None
            else "Registrar cliente"
        )

        super().__init__(
            master=master,
            titulo=titulo,
            ancho=680,
            alto=680,
        )

        self._crear_campos()

        if self.cliente is not None:
            self._cargar_datos()

        self.after(
            100,
            self._enfocar_primer_campo,
        )

    # =====================================================
    # CREACIÓN DE CAMPOS
    # =====================================================

    def _crear_campos(self):

        self.var_codigo = self.agregar_entry(
            nombre="Código",
        )

        self.var_nombre = self.agregar_entry(
            nombre="Nombre comercial",
        )

        self.var_razon_social = self.agregar_entry(
            nombre="Razón social",
        )

        self.var_ruc = self.agregar_entry(
            nombre="RUC",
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

        if self.cliente is None:
            return

        self.establecer(
            "Código",
            self.cliente[1],
        )

        self.establecer(
            "Nombre comercial",
            self.cliente[2],
        )

        self.establecer(
            "Razón social",
            self.cliente[3],
        )

        self.establecer(
            "RUC",
            self.cliente[4],
        )

        self.establecer(
            "Estado",
            self.cliente[5],
        )

    # =====================================================
    # VALIDAR CAMPOS
    # =====================================================

    def _validar_campos(self):

        codigo = Validador.codigo(
            self.obtener("Código"),
            nombre="Código",
            longitud_maxima=20,
        )

        nombre = Validador.nombre(
            self.obtener("Nombre comercial"),
            campo="Nombre comercial",
            longitud_maxima=150,
        )

        razon_social = Validador.nombre(
            self.obtener("Razón social"),
            campo="Razón social",
            longitud_maxima=200,
        )

        ruc = Validador.ruc(
            self.obtener("RUC")
        )

        estado = Validador.estado(
            self.obtener("Estado")
        )

        return {
            "codigo": codigo,
            "nombre": nombre,
            "razon_social": razon_social,
            "ruc": ruc,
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

            datos = self._validar_campos()

            if self.id_cliente is None:

                self.controlador.registrar(
                    codigo=datos["codigo"],
                    nombre=datos["nombre"],
                    razon_social=datos[
                        "razon_social"
                    ],
                    ruc=datos["ruc"],
                )

                mensaje = (
                    "Cliente registrado "
                    "correctamente."
                )

            else:

                self.controlador.actualizar(
                    id_cliente=self.id_cliente,
                    codigo=datos["codigo"],
                    nombre=datos["nombre"],
                    razon_social=datos[
                        "razon_social"
                    ],
                    ruc=datos["ruc"],
                    estado=datos["estado"],
                )

                mensaje = (
                    "Cliente actualizado "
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
                    f"el cliente.\n\n{error}"
                ),
                parent=self,
            )

            self.habilitar_guardar(
                True
            )

    # =====================================================
    # ENFOQUE INICIAL
    # =====================================================

    def _enfocar_primer_campo(self):

        campo = self.campos.get(
            "Código"
        )

        if campo is None:
            return

        widget = campo[1]

        try:

            widget.focus_set()

        except Exception:

            pass