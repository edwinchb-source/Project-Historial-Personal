from __future__ import annotations

from datetime import datetime
import sqlite3

from models.conexion import Conexion


class Colaborador:
    """Gestiona el maestro de colaboradores y protege su historial."""

    FORMATO_FECHA = "%Y-%m-%d"
    ESTADOS_VALIDOS = {"ACTIVO", "INACTIVO"}

    def __init__(self):
        self.bd = Conexion()

    # =====================================================
    # VALIDACIONES Y NORMALIZACIÓN
    # =====================================================

    @staticmethod
    def _normalizar_texto(valor, obligatorio=False, nombre_campo="el dato"):
        texto = "" if valor is None else str(valor).strip()

        if obligatorio and not texto:
            raise ValueError(f"Debe ingresar {nombre_campo}.")

        return texto

    def _validar_dni(self, dni):
        dni = self._normalizar_texto(
            dni,
            obligatorio=True,
            nombre_campo="el DNI",
        )

        if len(dni) != 8 or not dni.isdigit():
            raise ValueError(
                "El DNI debe contener exactamente 8 dígitos numéricos."
            )

        return dni

    def _validar_fecha_opcional(self, fecha, nombre_campo):
        fecha = self._normalizar_texto(fecha)

        if not fecha:
            return None

        try:
            datetime.strptime(fecha, self.FORMATO_FECHA)
        except ValueError as error:
            raise ValueError(
                f"{nombre_campo} debe tener el formato AAAA-MM-DD."
            ) from error

        return fecha

    def _validar_estado(self, estado):
        estado = self._normalizar_texto(
            estado or "ACTIVO",
            obligatorio=True,
            nombre_campo="el estado",
        ).upper()

        if estado not in self.ESTADOS_VALIDOS:
            raise ValueError("El estado debe ser ACTIVO o INACTIVO.")

        return estado

    def _preparar_datos(
        self,
        dni,
        nombres,
        apellido_paterno,
        apellido_materno,
        fecha_nacimiento=None,
        correo=None,
        telefono=None,
        fecha_ingreso_mainin=None,
        estado="ACTIVO",
    ):
        dni = self._validar_dni(dni)
        nombres = self._normalizar_texto(
            nombres,
            obligatorio=True,
            nombre_campo="los nombres",
        )
        apellido_paterno = self._normalizar_texto(
            apellido_paterno,
            obligatorio=True,
            nombre_campo="el apellido paterno",
        )
        apellido_materno = self._normalizar_texto(
            apellido_materno,
            obligatorio=True,
            nombre_campo="el apellido materno",
        )
        fecha_nacimiento = self._validar_fecha_opcional(
            fecha_nacimiento,
            "La fecha de nacimiento",
        )
        correo = self._normalizar_texto(correo).lower() or None
        telefono = self._normalizar_texto(telefono) or None
        fecha_ingreso_mainin = self._validar_fecha_opcional(
            fecha_ingreso_mainin,
            "La fecha de ingreso a MAININ",
        )
        estado = self._validar_estado(estado)

        if len(nombres) > 120:
            raise ValueError("Los nombres no deben superar 120 caracteres.")
        if len(apellido_paterno) > 80:
            raise ValueError(
                "El apellido paterno no debe superar 80 caracteres."
            )
        if len(apellido_materno) > 80:
            raise ValueError(
                "El apellido materno no debe superar 80 caracteres."
            )
        if correo and len(correo) > 150:
            raise ValueError("El correo no debe superar 150 caracteres.")
        if telefono and len(telefono) > 30:
            raise ValueError("El teléfono no debe superar 30 caracteres.")

        return (
            dni,
            nombres,
            apellido_paterno,
            apellido_materno,
            fecha_nacimiento,
            correo,
            telefono,
            fecha_ingreso_mainin,
            estado,
        )

    # =====================================================
    # CONSULTAS BASE
    # =====================================================

    _SELECT_BASE = """
        SELECT
            idColaborador,
            dni,
            nombres,
            apellidoPaterno,
            apellidoMaterno,
            fechaNacimiento,
            correo,
            telefono,
            fechaIngresoMainin,
            estado,
            fechaCreacion,
            fechaActualizacion
        FROM Colaborador
    """

    def listar(self, estado=None):
        """Lista colaboradores. Si estado es None devuelve todos."""

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            sql = self._SELECT_BASE
            parametros = []

            if estado:
                estado = self._validar_estado(estado)
                sql += " WHERE estado = ?"
                parametros.append(estado)

            sql += """
                ORDER BY
                    apellidoPaterno,
                    apellidoMaterno,
                    nombres
            """

            cursor.execute(sql, tuple(parametros))
            return cursor.fetchall()

        finally:
            conexion.close()

    def listar_activos(self):
        return self.listar("ACTIVO")

    def buscar(self, texto, estado=None):
        texto = self._normalizar_texto(texto)

        if not texto:
            return self.listar(estado)

        patron = f"%{texto}%"
        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            sql = self._SELECT_BASE + """
                WHERE (
                    UPPER(dni) LIKE UPPER(?)
                    OR UPPER(nombres) LIKE UPPER(?)
                    OR UPPER(apellidoPaterno) LIKE UPPER(?)
                    OR UPPER(IFNULL(apellidoMaterno, '')) LIKE UPPER(?)
                    OR UPPER(IFNULL(correo, '')) LIKE UPPER(?)
                    OR UPPER(IFNULL(telefono, '')) LIKE UPPER(?)
                )
            """
            parametros = [patron] * 6

            if estado:
                estado = self._validar_estado(estado)
                sql += " AND estado = ?"
                parametros.append(estado)

            sql += """
                ORDER BY
                    apellidoPaterno,
                    apellidoMaterno,
                    nombres
            """

            cursor.execute(sql, tuple(parametros))
            return cursor.fetchall()

        finally:
            conexion.close()

    def obtener_por_id(self, id_colaborador):
        try:
            id_colaborador = int(id_colaborador)
        except (TypeError, ValueError) as error:
            raise ValueError("El ID del colaborador no es válido.") from error

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                self._SELECT_BASE + " WHERE idColaborador = ?",
                (id_colaborador,),
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    def obtener_por_dni(self, dni):
        dni = self._normalizar_texto(dni)

        if not dni:
            return None

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                self._SELECT_BASE + " WHERE dni = ?",
                (dni,),
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    def obtener_por_correo(self, correo):
        correo = self._normalizar_texto(correo).lower()

        if not correo:
            return None

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                self._SELECT_BASE + " WHERE LOWER(correo) = LOWER(?)",
                (correo,),
            )
            return cursor.fetchone()

        finally:
            conexion.close()

    # =====================================================
    # CRUD
    # =====================================================

    def registrar(
        self,
        dni,
        nombres,
        apellido_paterno,
        apellido_materno,
        fecha_nacimiento=None,
        correo=None,
        telefono=None,
        fecha_ingreso_mainin=None,
        estado="ACTIVO",
    ):
        datos = self._preparar_datos(
            dni,
            nombres,
            apellido_paterno,
            apellido_materno,
            fecha_nacimiento,
            correo,
            telefono,
            fecha_ingreso_mainin,
            estado,
        )

        if self.obtener_por_dni(datos[0]) is not None:
            raise ValueError("El DNI ya se encuentra registrado.")

        if datos[5] and self.obtener_por_correo(datos[5]) is not None:
            raise ValueError("El correo ya se encuentra registrado.")

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                INSERT INTO Colaborador
                (
                    dni,
                    nombres,
                    apellidoPaterno,
                    apellidoMaterno,
                    fechaNacimiento,
                    correo,
                    telefono,
                    fechaIngresoMainin,
                    estado
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                datos,
            )
            conexion.commit()
            return cursor.lastrowid

        except sqlite3.IntegrityError as error:
            conexion.rollback()
            raise ValueError(
                "No se pudo registrar: el DNI o correo ya existe."
            ) from error

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

    def actualizar(
        self,
        id_colaborador,
        dni,
        nombres,
        apellido_paterno,
        apellido_materno,
        fecha_nacimiento=None,
        correo=None,
        telefono=None,
        fecha_ingreso_mainin=None,
        estado="ACTIVO",
    ):
        try:
            id_colaborador = int(id_colaborador)
        except (TypeError, ValueError) as error:
            raise ValueError("El ID del colaborador no es válido.") from error

        if self.obtener_por_id(id_colaborador) is None:
            raise ValueError("El colaborador no existe.")

        datos = self._preparar_datos(
            dni,
            nombres,
            apellido_paterno,
            apellido_materno,
            fecha_nacimiento,
            correo,
            telefono,
            fecha_ingreso_mainin,
            estado,
        )

        existente_dni = self.obtener_por_dni(datos[0])
        if existente_dni and existente_dni[0] != id_colaborador:
            raise ValueError("El DNI ya se encuentra registrado.")

        if datos[5]:
            existente_correo = self.obtener_por_correo(datos[5])
            if existente_correo and existente_correo[0] != id_colaborador:
                raise ValueError("El correo ya se encuentra registrado.")

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                UPDATE Colaborador
                SET
                    dni = ?,
                    nombres = ?,
                    apellidoPaterno = ?,
                    apellidoMaterno = ?,
                    fechaNacimiento = ?,
                    correo = ?,
                    telefono = ?,
                    fechaIngresoMainin = ?,
                    estado = ?,
                    fechaActualizacion = CURRENT_TIMESTAMP
                WHERE idColaborador = ?
                """,
                datos + (id_colaborador,),
            )

            if cursor.rowcount == 0:
                raise ValueError("No se pudo actualizar el colaborador.")

            conexion.commit()
            return True

        except sqlite3.IntegrityError as error:
            conexion.rollback()
            raise ValueError(
                "No se pudo actualizar: el DNI o correo ya existe."
            ) from error

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

    # =====================================================
    # ESTADO E HISTORIAL
    # =====================================================

    def tiene_participaciones(self, id_colaborador):
        try:
            id_colaborador = int(id_colaborador)
        except (TypeError, ValueError) as error:
            raise ValueError("El ID del colaborador no es válido.") from error

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM ParticipacionProyecto
                WHERE idColaborador = ?
                """,
                (id_colaborador,),
            )
            return cursor.fetchone()[0] > 0

        finally:
            conexion.close()

    def cambiar_estado(self, id_colaborador, estado):
        estado = self._validar_estado(estado)

        if self.obtener_por_id(id_colaborador) is None:
            raise ValueError("El colaborador no existe.")

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                UPDATE Colaborador
                SET
                    estado = ?,
                    fechaActualizacion = CURRENT_TIMESTAMP
                WHERE idColaborador = ?
                """,
                (estado, id_colaborador),
            )

            if cursor.rowcount == 0:
                raise ValueError("No se pudo cambiar el estado.")

            conexion.commit()
            return True

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

    def desactivar(self, id_colaborador):
        return self.cambiar_estado(id_colaborador, "INACTIVO")

    def reactivar(self, id_colaborador):
        return self.cambiar_estado(id_colaborador, "ACTIVO")

    def eliminar(self, id_colaborador):
        """Eliminación física solo para registros sin historial.

        La interfaz operativa usa desactivar/reactivar. Este método se mantiene
        por compatibilidad, pero bloquea el borrado si existen experiencias.
        """

        if self.obtener_por_id(id_colaborador) is None:
            raise ValueError("El colaborador no existe.")

        if self.tiene_participaciones(id_colaborador):
            raise ValueError(
                "No se puede eliminar al colaborador porque tiene "
                "experiencias registradas. Debe desactivarlo."
            )

        conexion = self.bd.conectar()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                "DELETE FROM Colaborador WHERE idColaborador = ?",
                (id_colaborador,),
            )

            if cursor.rowcount == 0:
                raise ValueError("No se pudo eliminar el colaborador.")

            conexion.commit()
            return True

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()
