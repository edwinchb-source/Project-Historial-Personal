from datetime import datetime

from models.conexion import Conexion


class HistorialTecnico:
    """Detalle técnico asociado a una experiencia laboral."""

    def __init__(self):
        self.bd = Conexion()
        self.asegurar_estructura()

    def asegurar_estructura(self):
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS HistorialActividad(
                    idHistorial INTEGER PRIMARY KEY AUTOINCREMENT,
                    idParticipacion INTEGER NOT NULL,
                    idActividad INTEGER NOT NULL,
                    idEquipo INTEGER,
                    fechaActividad TEXT,
                    horasTrabajadas REAL,
                    rol TEXT,
                    resultado TEXT,
                    observaciones TEXT,
                    FOREIGN KEY(idParticipacion)
                        REFERENCES ParticipacionProyecto(idParticipacion),
                    FOREIGN KEY(idActividad)
                        REFERENCES Actividad(idActividad),
                    FOREIGN KEY(idEquipo)
                        REFERENCES Equipo(idEquipo)
                )
                """
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_historial_participacion ON HistorialActividad(idParticipacion)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_historial_actividad ON HistorialActividad(idActividad)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_historial_equipo ON HistorialActividad(idEquipo)"
            )
            conexion.commit()
        finally:
            conexion.close()

    def _validar_referencias(self, conexion, id_participacion, id_actividad, id_equipo):
        if not conexion.execute(
            "SELECT 1 FROM ParticipacionProyecto WHERE idParticipacion=?",
            (id_participacion,),
        ).fetchone():
            raise ValueError("La experiencia seleccionada no existe.")

        if not conexion.execute(
            "SELECT 1 FROM Actividad WHERE idActividad=?",
            (id_actividad,),
        ).fetchone():
            raise ValueError("La actividad técnica seleccionada no existe.")

        if id_equipo is not None and not conexion.execute(
            "SELECT 1 FROM Equipo WHERE idEquipo=?",
            (id_equipo,),
        ).fetchone():
            raise ValueError("El equipo seleccionado no existe.")

    @staticmethod
    def _normalizar(id_participacion, id_actividad, id_equipo, fecha_actividad, horas, rol, resultado, observaciones):
        if not id_participacion:
            raise ValueError("Debe indicar la experiencia.")
        if not id_actividad:
            raise ValueError("Debe seleccionar una actividad técnica.")

        fecha_actividad = (fecha_actividad or "").strip() or None
        if fecha_actividad:
            try:
                datetime.strptime(fecha_actividad, "%Y-%m-%d")
            except ValueError as error:
                raise ValueError("La fecha de actividad debe tener formato válido.") from error

        horas_texto = str(horas or "").strip()
        horas_valor = None
        if horas_texto:
            try:
                horas_valor = float(horas_texto)
            except ValueError as error:
                raise ValueError("Las horas trabajadas deben ser numéricas.") from error
            if horas_valor < 0:
                raise ValueError("Las horas trabajadas no pueden ser negativas.")

        rol = (rol or "").strip()
        resultado = (resultado or "").strip()
        observaciones = (observaciones or "").strip()

        return (
            int(id_participacion),
            int(id_actividad),
            int(id_equipo) if id_equipo not in (None, "") else None,
            fecha_actividad,
            horas_valor,
            rol,
            resultado,
            observaciones,
        )

    def listar_por_participacion(self, id_participacion):
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT
                    h.idHistorial,
                    h.idParticipacion,
                    h.idActividad,
                    a.codigo,
                    a.nombre,
                    h.idEquipo,
                    COALESCE(e.codigo, ''),
                    COALESCE(e.nombre, 'SIN EQUIPO'),
                    h.fechaActividad,
                    h.horasTrabajadas,
                    h.rol,
                    h.resultado,
                    h.observaciones
                FROM HistorialActividad h
                INNER JOIN Actividad a ON a.idActividad=h.idActividad
                LEFT JOIN Equipo e ON e.idEquipo=h.idEquipo
                WHERE h.idParticipacion=?
                ORDER BY COALESCE(h.fechaActividad, '9999-12-31'), h.idHistorial
                """,
                (id_participacion,),
            ).fetchall()
        finally:
            conexion.close()

    def obtener_por_id(self, id_historial):
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT idHistorial, idParticipacion, idActividad, idEquipo,
                       fechaActividad, horasTrabajadas, rol, resultado,
                       observaciones
                FROM HistorialActividad
                WHERE idHistorial=?
                """,
                (id_historial,),
            ).fetchone()
        finally:
            conexion.close()

    def registrar(self, id_participacion, id_actividad, id_equipo, fecha_actividad, horas, rol, resultado, observaciones):
        valores = self._normalizar(
            id_participacion,
            id_actividad,
            id_equipo,
            fecha_actividad,
            horas,
            rol,
            resultado,
            observaciones,
        )
        conexion = self.bd.conectar()
        try:
            self._validar_referencias(conexion, valores[0], valores[1], valores[2])
            cursor = conexion.cursor()
            cursor.execute(
                """
                INSERT INTO HistorialActividad(
                    idParticipacion, idActividad, idEquipo, fechaActividad,
                    horasTrabajadas, rol, resultado, observaciones
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                valores,
            )
            conexion.commit()
            return cursor.lastrowid
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def actualizar(self, id_historial, id_participacion, id_actividad, id_equipo, fecha_actividad, horas, rol, resultado, observaciones):
        valores = self._normalizar(
            id_participacion,
            id_actividad,
            id_equipo,
            fecha_actividad,
            horas,
            rol,
            resultado,
            observaciones,
        )
        conexion = self.bd.conectar()
        try:
            self._validar_referencias(conexion, valores[0], valores[1], valores[2])
            cursor = conexion.cursor()
            cursor.execute(
                """
                UPDATE HistorialActividad
                   SET idParticipacion=?, idActividad=?, idEquipo=?,
                       fechaActividad=?, horasTrabajadas=?, rol=?,
                       resultado=?, observaciones=?
                 WHERE idHistorial=?
                """,
                (*valores, id_historial),
            )
            if cursor.rowcount == 0:
                raise ValueError("No se encontró el detalle técnico.")
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def eliminar(self, id_historial):
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute(
                "DELETE FROM HistorialActividad WHERE idHistorial=?",
                (id_historial,),
            )
            if cursor.rowcount == 0:
                raise ValueError("No se encontró el detalle técnico.")
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def resumen_participacion(self, id_participacion):
        conexion = self.bd.conectar()
        try:
            return conexion.execute(
                """
                SELECT COUNT(*), COALESCE(SUM(horasTrabajadas), 0),
                       COUNT(DISTINCT idActividad), COUNT(DISTINCT idEquipo)
                FROM HistorialActividad
                WHERE idParticipacion=?
                """,
                (id_participacion,),
            ).fetchone()
        finally:
            conexion.close()
