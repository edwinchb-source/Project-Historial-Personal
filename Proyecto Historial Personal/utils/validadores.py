import re
from datetime import datetime


class Validador:

    # =====================================================
    # TEXTO
    # =====================================================

    @staticmethod
    def obligatorio(
        valor,
        nombre="Campo",
    ):

        if valor is None:
            raise ValueError(
                f"{nombre} es obligatorio."
            )

        valor = str(valor).strip()

        if valor == "":
            raise ValueError(
                f"{nombre} es obligatorio."
            )

        return valor

    # =====================================================
    # CÓDIGO
    # =====================================================

    @staticmethod
    def codigo(
        codigo,
        nombre="Código",
        longitud_maxima=20,
    ):

        codigo = Validador.obligatorio(
            codigo,
            nombre,
        ).upper()

        if len(codigo) > longitud_maxima:

            raise ValueError(
                f"{nombre} no puede tener más de "
                f"{longitud_maxima} caracteres."
            )

        patron = r"^[A-Z0-9\-_]+$"

        if not re.match(
            patron,
            codigo,
        ):

            raise ValueError(
                f"{nombre} contiene caracteres inválidos."
            )

        return codigo

    # =====================================================
    # NOMBRE
    # =====================================================

    @staticmethod
    def nombre(
        nombre,
        campo="Nombre",
        longitud_maxima=150,
    ):

        nombre = Validador.obligatorio(
            nombre,
            campo,
        )

        if len(nombre) > longitud_maxima:

            raise ValueError(
                f"{campo} excede "
                f"{longitud_maxima} caracteres."
            )

        return nombre

    # =====================================================
    # DESCRIPCIÓN
    # =====================================================

    @staticmethod
    def descripcion(
        descripcion,
        longitud_maxima=500,
    ):

        descripcion = str(
            descripcion
        ).strip()

        if len(descripcion) > longitud_maxima:

            raise ValueError(
                "La descripción excede el tamaño permitido."
            )

        return descripcion

    # =====================================================
    # DNI
    # =====================================================

    @staticmethod
    def dni(dni):

        dni = Validador.obligatorio(
            dni,
            "DNI",
        )

        if not dni.isdigit():

            raise ValueError(
                "El DNI solo debe contener números."
            )

        if len(dni) != 8:

            raise ValueError(
                "El DNI debe tener 8 dígitos."
            )

        return dni

    # =====================================================
    # RUC
    # =====================================================

    @staticmethod
    def ruc(ruc):

        ruc = Validador.obligatorio(
            ruc,
            "RUC",
        )

        if not ruc.isdigit():

            raise ValueError(
                "El RUC solo debe contener números."
            )

        if len(ruc) != 11:

            raise ValueError(
                "El RUC debe tener 11 dígitos."
            )

        return ruc

    # =====================================================
    # EMAIL
    # =====================================================

    @staticmethod
    def email(email):

        email = Validador.obligatorio(
            email,
            "Correo",
        )

        patron = (
            r"^[A-Za-z0-9._%+-]+"
            r"@[A-Za-z0-9.-]+"
            r"\.[A-Za-z]{2,}$"
        )

        if not re.match(
            patron,
            email,
        ):

            raise ValueError(
                "Correo electrónico inválido."
            )

        return email

    # =====================================================
    # TELÉFONO
    # =====================================================

    @staticmethod
    def telefono(numero):

        numero = Validador.obligatorio(
            numero,
            "Teléfono",
        )

        numero = numero.replace(
            " ",
            "",
        )

        if not numero.isdigit():

            raise ValueError(
                "El teléfono solo debe contener números."
            )

        if len(numero) < 7:

            raise ValueError(
                "Número telefónico inválido."
            )

        return numero

    # =====================================================
    # FECHA
    # =====================================================

    @staticmethod
    def fecha(
        fecha,
        formato="%Y-%m-%d",
    ):

        fecha = Validador.obligatorio(
            fecha,
            "Fecha",
        )

        try:

            datetime.strptime(
                fecha,
                formato,
            )

        except Exception:

            raise ValueError(
                "Formato de fecha inválido."
            )

        return fecha

    # =====================================================
    # RANGO DE FECHAS
    # =====================================================

    @staticmethod
    def rango_fechas(
        fecha_inicio,
        fecha_fin,
        formato="%Y-%m-%d",
    ):

        inicio = datetime.strptime(
            fecha_inicio,
            formato,
        )

        fin = datetime.strptime(
            fecha_fin,
            formato,
        )

        if fin < inicio:

            raise ValueError(
                "La fecha fin no puede ser menor que la fecha inicio."
            )

        return True

    # =====================================================
    # ENTERO
    # =====================================================

    @staticmethod
    def entero(
        valor,
        nombre="Valor",
        minimo=None,
        maximo=None,
    ):

        try:

            valor = int(valor)

        except Exception:

            raise ValueError(
                f"{nombre} debe ser un número entero."
            )

        if minimo is not None:

            if valor < minimo:

                raise ValueError(
                    f"{nombre} debe ser mayor o igual a {minimo}."
                )

        if maximo is not None:

            if valor > maximo:

                raise ValueError(
                    f"{nombre} debe ser menor o igual a {maximo}."
                )

        return valor

    # =====================================================
    # DECIMAL
    # =====================================================

    @staticmethod
    def decimal(
        valor,
        nombre="Valor",
    ):

        try:

            return float(valor)

        except Exception:

            raise ValueError(
                f"{nombre} debe ser un número."
            )

    # =====================================================
    # PORCENTAJE
    # =====================================================

    @staticmethod
    def porcentaje(valor):

        valor = Validador.decimal(
            valor,
            "Porcentaje",
        )

        if valor < 0 or valor > 100:

            raise ValueError(
                "El porcentaje debe estar entre 0 y 100."
            )

        return valor

    # =====================================================
    # ESTADO
    # =====================================================

    @staticmethod
    def estado(
        estado,
        permitidos=None,
    ):

        if permitidos is None:

            permitidos = (
                "ACTIVO",
                "INACTIVO",
            )

        estado = Validador.obligatorio(
            estado,
            "Estado",
        ).upper()

        if estado not in permitidos:

            raise ValueError(
                "Estado no válido."
            )

        return estado

    # =====================================================
    # TEXTO OPCIONAL
    # =====================================================

    @staticmethod
    def opcional(
        texto,
        longitud_maxima=500,
    ):

        if texto is None:

            return ""

        texto = str(texto).strip()

        if len(texto) > longitud_maxima:

            raise ValueError(
                "El texto excede el tamaño permitido."
            )

        return texto

    # =====================================================
    # LIMPIAR TEXTO
    # =====================================================

    @staticmethod
    def limpiar(texto):

        if texto is None:

            return ""

        return " ".join(
            str(texto).strip().split()
        )