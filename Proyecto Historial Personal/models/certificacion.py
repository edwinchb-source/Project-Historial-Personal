from __future__ import annotations

from datetime import date, datetime
from models.conexion import Conexion


class Certificacion:
    FORMATO_ISO = "%Y-%m-%d"
    CATEGORIAS = (
        "SOLDADURA",
        "ELECTRICA",
        "INSTRUMENTACION",
        "MECANICA",
        "OPERACION",
        "CONDUCCION",
        "SEGURIDAD",
        "OTRA",
    )

    def __init__(self):
        self.bd = Conexion()

    @staticmethod
    def _texto(valor, obligatorio=False, campo="el dato"):
        texto = "" if valor is None else str(valor).strip()
        if obligatorio and not texto:
            raise ValueError(f"Debe ingresar {campo}.")
        return texto

    @classmethod
    def normalizar_fecha(cls, valor, campo="La fecha"):
        texto = cls._texto(valor)
        if not texto:
            return None
        for formato in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(texto, formato).strftime(cls.FORMATO_ISO)
            except ValueError:
                pass
        raise ValueError(f"{campo} debe tener formato DD-MM-AAAA.")

    @staticmethod
    def fecha_visible(valor):
        if not valor:
            return ""
        try:
            return datetime.strptime(str(valor), "%Y-%m-%d").strftime("%d-%m-%Y")
        except ValueError:
            return str(valor)

    # ---------------- CATÁLOGO ----------------
    def listar_tipos(self, solo_activos=False):
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            sql = """
                SELECT idTipoCertificacion, codigo, nombre, categoria,
                       requiereVigencia, descripcion, estado
                FROM TipoCertificacion
            """
            if solo_activos:
                sql += " WHERE estado='ACTIVO'"
            sql += " ORDER BY estado DESC, categoria, nombre"
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            conexion.close()

    def obtener_tipo(self, id_tipo):
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute("""
                SELECT idTipoCertificacion, codigo, nombre, categoria,
                       requiereVigencia, descripcion, estado
                FROM TipoCertificacion
                WHERE idTipoCertificacion=?
            """, (id_tipo,))
            return cursor.fetchone()
        finally:
            conexion.close()

    def registrar_tipo(self, codigo, nombre, categoria, requiere_vigencia, descripcion, estado="ACTIVO"):
        codigo = self._texto(codigo, True, "el código").upper()
        nombre = self._texto(nombre, True, "el nombre")
        categoria = self._texto(categoria, True, "la categoría").upper()
        descripcion = self._texto(descripcion)
        estado = self._texto(estado or "ACTIVO").upper()
        if categoria not in self.CATEGORIAS:
            raise ValueError("La categoría seleccionada no es válida.")
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute("SELECT 1 FROM TipoCertificacion WHERE UPPER(codigo)=?", (codigo,))
            if cursor.fetchone():
                raise ValueError("El código de certificación ya existe.")
            cursor.execute("""
                INSERT INTO TipoCertificacion
                (codigo, nombre, categoria, requiereVigencia, descripcion, estado, fechaCreacion)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (codigo, nombre, categoria, 1 if requiere_vigencia else 0,
                  descripcion, estado, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conexion.commit()
            return cursor.lastrowid
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def actualizar_tipo(self, id_tipo, codigo, nombre, categoria, requiere_vigencia, descripcion, estado):
        codigo = self._texto(codigo, True, "el código").upper()
        nombre = self._texto(nombre, True, "el nombre")
        categoria = self._texto(categoria, True, "la categoría").upper()
        descripcion = self._texto(descripcion)
        estado = self._texto(estado or "ACTIVO").upper()
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute("""
                SELECT 1 FROM TipoCertificacion
                WHERE UPPER(codigo)=? AND idTipoCertificacion<>?
            """, (codigo, id_tipo))
            if cursor.fetchone():
                raise ValueError("El código de certificación ya existe.")
            cursor.execute("""
                UPDATE TipoCertificacion
                SET codigo=?, nombre=?, categoria=?, requiereVigencia=?,
                    descripcion=?, estado=?
                WHERE idTipoCertificacion=?
            """, (codigo, nombre, categoria, 1 if requiere_vigencia else 0,
                  descripcion, estado, id_tipo))
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    # ---------------- CERTIFICACIONES ----------------
    def listar_colaboradores_activos(self):
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute("""
                SELECT idColaborador, dni,
                       TRIM(apellidoPaterno || ' ' || IFNULL(apellidoMaterno,'') || ' ' || nombres) nombre
                FROM Colaborador
                WHERE estado='ACTIVO'
                ORDER BY apellidoPaterno, apellidoMaterno, nombres
            """)
            return cursor.fetchall()
        finally:
            conexion.close()

    def listar(self, texto="", estado="TODOS", categoria="TODAS"):
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            sql = """
                SELECT
                    cc.idCertificacionColaborador,
                    c.dni,
                    TRIM(c.apellidoPaterno || ' ' || IFNULL(c.apellidoMaterno,'') || ' ' || c.nombres) colaborador,
                    tc.codigo,
                    tc.nombre,
                    tc.categoria,
                    IFNULL(cc.nivel,''),
                    IFNULL(cc.codigoCertificado,''),
                    IFNULL(cc.entidadEmisora,''),
                    cc.fechaEmision,
                    cc.fechaVencimiento,
                    CASE
                        WHEN cc.estadoRegistro <> 'ACTIVO' THEN 'INACTIVA'
                        WHEN cc.fechaVencimiento IS NULL OR cc.fechaVencimiento='' THEN 'SIN VIGENCIA'
                        WHEN DATE(cc.fechaVencimiento) < DATE('now','localtime') THEN 'VENCIDA'
                        WHEN DATE(cc.fechaVencimiento) <= DATE('now','localtime','+30 day') THEN 'POR VENCER'
                        ELSE 'VIGENTE'
                    END estadoCalculado,
                    IFNULL(cc.observaciones,'')
                FROM CertificacionColaborador cc
                JOIN Colaborador c ON c.idColaborador=cc.idColaborador
                JOIN TipoCertificacion tc ON tc.idTipoCertificacion=cc.idTipoCertificacion
                WHERE 1=1
            """
            parametros = []
            texto = self._texto(texto)
            if texto:
                patron = f"%{texto}%"
                sql += """
                    AND (
                        c.dni LIKE ? OR UPPER(c.nombres) LIKE UPPER(?)
                        OR UPPER(c.apellidoPaterno) LIKE UPPER(?)
                        OR UPPER(IFNULL(c.apellidoMaterno,'')) LIKE UPPER(?)
                        OR UPPER(tc.nombre) LIKE UPPER(?)
                        OR UPPER(IFNULL(cc.codigoCertificado,'')) LIKE UPPER(?)
                    )
                """
                parametros.extend([patron] * 6)
            if categoria and categoria != "TODAS":
                sql += " AND tc.categoria=?"
                parametros.append(categoria)
            if estado and estado != "TODOS":
                if estado == "INACTIVA":
                    sql += " AND cc.estadoRegistro<>'ACTIVO'"
                elif estado == "SIN VIGENCIA":
                    sql += " AND cc.estadoRegistro='ACTIVO' AND (cc.fechaVencimiento IS NULL OR cc.fechaVencimiento='')"
                elif estado == "VENCIDA":
                    sql += " AND cc.estadoRegistro='ACTIVO' AND DATE(cc.fechaVencimiento)<DATE('now','localtime')"
                elif estado == "POR VENCER":
                    sql += """ AND cc.estadoRegistro='ACTIVO'
                        AND DATE(cc.fechaVencimiento)>=DATE('now','localtime')
                        AND DATE(cc.fechaVencimiento)<=DATE('now','localtime','+30 day')"""
                elif estado == "VIGENTE":
                    sql += " AND cc.estadoRegistro='ACTIVO' AND DATE(cc.fechaVencimiento)>DATE('now','localtime','+30 day')"
            sql += " ORDER BY colaborador, tc.nombre"
            cursor.execute(sql, tuple(parametros))
            filas = []
            for fila in cursor.fetchall():
                fila = list(fila)
                fila[9] = self.fecha_visible(fila[9])
                fila[10] = self.fecha_visible(fila[10])
                filas.append(tuple(fila))
            return filas
        finally:
            conexion.close()

    def obtener(self, id_certificacion):
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute("""
                SELECT idCertificacionColaborador, idColaborador, idTipoCertificacion,
                       nivel, codigoCertificado, entidadEmisora, fechaEmision,
                       fechaVencimiento, observaciones, estadoRegistro
                FROM CertificacionColaborador
                WHERE idCertificacionColaborador=?
            """, (id_certificacion,))
            return cursor.fetchone()
        finally:
            conexion.close()

    def registrar(self, id_colaborador, id_tipo, nivel, codigo_certificado,
                  entidad, fecha_emision, fecha_vencimiento, observaciones):
        if not id_colaborador or not id_tipo:
            raise ValueError("Debe seleccionar colaborador y certificación.")
        fecha_emision = self.normalizar_fecha(fecha_emision, "La fecha de emisión")
        fecha_vencimiento = self.normalizar_fecha(fecha_vencimiento, "La fecha de vencimiento")
        if fecha_emision and fecha_vencimiento and fecha_vencimiento < fecha_emision:
            raise ValueError("La fecha de vencimiento no puede ser anterior a la emisión.")
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute("""
                SELECT 1 FROM CertificacionColaborador
                WHERE idColaborador=? AND idTipoCertificacion=?
                  AND UPPER(IFNULL(codigoCertificado,''))=UPPER(?)
                  AND estadoRegistro='ACTIVO'
            """, (id_colaborador, id_tipo, self._texto(codigo_certificado)))
            if cursor.fetchone():
                raise ValueError("Ya existe una certificación activa con esos datos.")
            ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                INSERT INTO CertificacionColaborador
                (idColaborador,idTipoCertificacion,nivel,codigoCertificado,entidadEmisora,
                 fechaEmision,fechaVencimiento,observaciones,estadoRegistro,fechaCreacion,fechaActualizacion)
                VALUES (?,?,?,?,?,?,?,?, 'ACTIVO', ?, ?)
            """, (id_colaborador, id_tipo, self._texto(nivel), self._texto(codigo_certificado),
                  self._texto(entidad), fecha_emision, fecha_vencimiento,
                  self._texto(observaciones), ahora, ahora))
            conexion.commit()
            return cursor.lastrowid
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def actualizar(self, id_certificacion, id_colaborador, id_tipo, nivel,
                   codigo_certificado, entidad, fecha_emision, fecha_vencimiento,
                   observaciones, estado_registro="ACTIVO"):
        fecha_emision = self.normalizar_fecha(fecha_emision, "La fecha de emisión")
        fecha_vencimiento = self.normalizar_fecha(fecha_vencimiento, "La fecha de vencimiento")
        if fecha_emision and fecha_vencimiento and fecha_vencimiento < fecha_emision:
            raise ValueError("La fecha de vencimiento no puede ser anterior a la emisión.")
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute("""
                UPDATE CertificacionColaborador
                SET idColaborador=?, idTipoCertificacion=?, nivel=?, codigoCertificado=?,
                    entidadEmisora=?, fechaEmision=?, fechaVencimiento=?, observaciones=?,
                    estadoRegistro=?, fechaActualizacion=?
                WHERE idCertificacionColaborador=?
            """, (id_colaborador, id_tipo, self._texto(nivel), self._texto(codigo_certificado),
                  self._texto(entidad), fecha_emision, fecha_vencimiento,
                  self._texto(observaciones), estado_registro,
                  datetime.now().strftime("%Y-%m-%d %H:%M:%S"), id_certificacion))
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def desactivar(self, id_certificacion):
        conexion = self.bd.conectar()
        try:
            cursor = conexion.cursor()
            cursor.execute("""
                UPDATE CertificacionColaborador
                SET estadoRegistro='INACTIVO', fechaActualizacion=?
                WHERE idCertificacionColaborador=?
            """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), id_certificacion))
            conexion.commit()
        finally:
            conexion.close()

    def indicadores(self):
        filas = self.listar()
        conteo = {"TOTAL": len(filas), "VIGENTE": 0, "POR VENCER": 0, "VENCIDA": 0, "SIN VIGENCIA": 0}
        for fila in filas:
            estado = fila[11]
            if estado in conteo:
                conteo[estado] += 1
        return conteo
