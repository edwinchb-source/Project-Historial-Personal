from models.cliente import Cliente
from models.unidad_minera import UnidadMinera
from services.catalogo_central_gateway import CatalogoCentralGateway
from utils.validadores import Validador


class ControllerUnidadMinera:
    def __init__(self):
        self.modelo = UnidadMinera()
        self.modelo_cliente = Cliente()

    @staticmethod
    def _central():
        return CatalogoCentralGateway.is_central()

    def listar(self):
        if self._central():
            return CatalogoCentralGateway.unidades()
        return self.modelo.listar()

    def buscar(self, texto):
        texto = Validador.limpiar(texto)
        if not texto:
            return self.listar()
        if self._central():
            return CatalogoCentralGateway.unidades(texto)
        return self.modelo.buscar(texto)

    def obtener_por_id(self, id_unidad):
        id_unidad = Validador.entero(id_unidad, nombre="ID de unidad minera", minimo=1)
        unidad = (
            CatalogoCentralGateway.unidad(id_unidad)
            if self._central()
            else self.modelo.obtener_por_id(id_unidad)
        )
        if unidad is None:
            raise ValueError("La unidad minera seleccionada no existe.")
        return unidad

    def listar_clientes(self):
        clientes = (
            CatalogoCentralGateway.clientes()
            if self._central()
            else self.modelo_cliente.listar()
        )
        return [c for c in clientes if str(c[5]).upper() == "ACTIVO"]

    def obtener_clientes_combo(self):
        return [
            {"id": c[0], "codigo": c[1], "nombre": c[2], "texto": f"{c[1]} - {c[2]}"}
            for c in self.listar_clientes()
        ]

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
            id_cliente, codigo, nombre, departamento, provincia, distrito, estado
        )
        existente = (
            CatalogoCentralGateway.unidad_por_codigo(datos["codigo"])
            if self._central()
            else self.modelo.buscar_por_codigo(datos["codigo"])
        )
        if existente is not None:
            raise ValueError("Ya existe una unidad minera con el código ingresado.")
        if self._central():
            CatalogoCentralGateway.create_raw(
                "unidades",
                {
                    "id_client": datos["id_cliente"],
                    "code": datos["codigo"],
                    "name": datos["nombre"],
                    "department": datos["departamento"],
                    "province": datos["provincia"],
                    "district": datos["distrito"],
                    "status": datos["estado"],
                },
            )
        else:
            self.modelo.registrar(**datos)
        return True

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
        id_unidad = Validador.entero(id_unidad, nombre="ID de unidad minera", minimo=1)
        self.obtener_por_id(id_unidad)
        datos = self._validar_datos(
            id_cliente, codigo, nombre, departamento, provincia, distrito, estado
        )
        existente = (
            CatalogoCentralGateway.unidad_por_codigo(datos["codigo"])
            if self._central()
            else self.modelo.buscar_por_codigo(datos["codigo"])
        )
        if existente is not None and int(existente[0]) != id_unidad:
            raise ValueError("Ya existe otra unidad minera con el código ingresado.")
        if self._central():
            CatalogoCentralGateway.update_raw(
                "unidades",
                id_unidad,
                {
                    "id_client": datos["id_cliente"],
                    "code": datos["codigo"],
                    "name": datos["nombre"],
                    "department": datos["departamento"],
                    "province": datos["provincia"],
                    "district": datos["distrito"],
                    "status": datos["estado"],
                },
            )
        else:
            self.modelo.actualizar(id_unidad=id_unidad, **datos)
        return True

    def eliminar(self, id_unidad):
        id_unidad = Validador.entero(id_unidad, nombre="ID de unidad minera", minimo=1)
        unidad = self.obtener_por_id(id_unidad)
        if str(unidad[7]).upper() == "INACTIVO":
            raise ValueError("La unidad minera ya se encuentra inactiva.")
        if self._central():
            CatalogoCentralGateway.update_raw(
                "unidades",
                id_unidad,
                {
                    "id_client": unidad[1],
                    "code": unidad[2],
                    "name": unidad[3],
                    "department": unidad[4],
                    "province": unidad[5],
                    "district": unidad[6],
                    "status": "INACTIVO",
                },
            )
        else:
            self.modelo.eliminar(id_unidad)
        return True

    def obtener_indicadores(self):
        unidades = self.listar()
        total = len(unidades)
        activas = sum(1 for u in unidades if str(u[7]).upper() == "ACTIVO")
        inactivas = sum(1 for u in unidades if str(u[7]).upper() == "INACTIVO")
        clientes = {u[1] for u in unidades if u[1] is not None}
        return {"total": total, "activas": activas, "inactivas": inactivas, "clientes": len(clientes)}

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
        id_cliente = Validador.entero(id_cliente, nombre="Cliente", minimo=1)
        cliente = None
        for item in self.listar_clientes():
            if int(item[0]) == id_cliente:
                cliente = item
                break
        if cliente is None:
            raise ValueError("El cliente seleccionado no existe o se encuentra inactivo.")
        codigo = Validador.codigo(codigo, nombre="Código", longitud_maxima=20)
        nombre = Validador.nombre(nombre, campo="Nombre de la unidad minera", longitud_maxima=150)
        departamento = Validador.nombre(departamento, campo="Departamento", longitud_maxima=100)
        provincia = Validador.nombre(provincia, campo="Provincia", longitud_maxima=100)
        distrito = Validador.nombre(distrito, campo="Distrito", longitud_maxima=100)
        estado = Validador.estado(estado)
        return {
            "id_cliente": id_cliente,
            "codigo": codigo,
            "nombre": nombre,
            "departamento": departamento,
            "provincia": provincia,
            "distrito": distrito,
            "estado": estado,
        }
