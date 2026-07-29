import json
import platform
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

from models.conexion import Conexion
from services.password_service import PasswordService
from services.auditoria_operativa import AuditoriaOperativa


class Seguridad:
    ROLES_PREDETERMINADOS = (
        ("ADMINISTRADOR", "Administrador", "Acceso completo al sistema."),
        ("OPERACIONES", "Operaciones", "Gestión operativa, proyectos, experiencias y planeamiento."),
        ("RRHH", "Recursos Humanos", "Gestión de colaboradores, experiencias y certificaciones."),
        ("PLANIFICADOR", "Planificador", "Consulta, ranking y planificación de cuadrillas."),
        ("CONSULTA", "Solo consulta", "Acceso de lectura a consultas, ranking y reportes."),
    )

    MODULOS = (
        ("DASHBOARD.VER", "Dashboard", "dashboard"),
        ("CLIENTES.VER", "Clientes", "clientes"),
        ("UNIDADES.VER", "Unidades mineras", "unidad_minera"),
        ("CONTRATOS.VER", "Contratos", "contratos"),
        ("ESPECIALIDADES.VER", "Especialidades", "especialidades"),
        ("CARGOS.VER", "Cargos", "cargos"),
        ("CATALOGO_TECNICO.VER", "Catálogo técnico", "catalogo_tecnico"),
        ("COLABORADORES.VER", "Colaboradores", "colaboradores"),
        ("PROYECTOS.VER", "Proyectos", "proyectos"),
        ("EXPERIENCIAS.VER", "Experiencias", "participaciones"),
        ("IMPORTACION.VER", "Importación Excel", "importacion"),
        ("CUADRILLA.VER", "Asignación de cuadrilla", "cuadrilla"),
        ("CONSULTAS.VER", "Consultas", "consultas"),
        ("RANKING.VER", "Ranking", "ranking"),
        ("PLANIFICADOR.VER", "Planificador de cuadrillas", "recomendador"),
        ("CALIDAD.VER", "Calidad de datos", "calidad_datos"),
        ("CERTIFICACIONES.VER", "Certificaciones", "certificaciones"),
        ("REPORTES.VER", "Reportes", "reportes"),
        ("BACKUP.VER", "Copias de seguridad", "backup"),
        ("DIAGNOSTICO.VER", "Estabilidad y diagnóstico", "diagnostico"),
        ("ADMINISTRACION.VER", "Administración", "administracion"),
        ("SISTEMA.ADMIN", "Administración total", "sistema"),
    )

    PERMISOS_ROL = {
        "ADMINISTRADOR": {codigo for codigo, _, _ in MODULOS},
        "OPERACIONES": {
            "DASHBOARD.VER", "CLIENTES.VER", "UNIDADES.VER", "CONTRATOS.VER",
            "CATALOGO_TECNICO.VER", "COLABORADORES.VER", "PROYECTOS.VER",
            "EXPERIENCIAS.VER", "CUADRILLA.VER", "CONSULTAS.VER", "RANKING.VER",
            "PLANIFICADOR.VER", "CALIDAD.VER", "REPORTES.VER",
        },
        "RRHH": {
            "DASHBOARD.VER", "ESPECIALIDADES.VER", "CARGOS.VER", "COLABORADORES.VER",
            "EXPERIENCIAS.VER", "IMPORTACION.VER", "CONSULTAS.VER", "RANKING.VER",
            "CERTIFICACIONES.VER", "REPORTES.VER",
        },
        "PLANIFICADOR": {
            "DASHBOARD.VER", "CLIENTES.VER", "UNIDADES.VER", "CONTRATOS.VER",
            "COLABORADORES.VER", "PROYECTOS.VER", "EXPERIENCIAS.VER", "CONSULTAS.VER",
            "RANKING.VER", "PLANIFICADOR.VER", "REPORTES.VER",
        },
        "CONSULTA": {
            "DASHBOARD.VER", "CONSULTAS.VER", "RANKING.VER", "REPORTES.VER",
        },
    }

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = Path(db_path) if db_path else Conexion().bd
        self.asegurar_estructura()

    def conectar(self):
        conexion = sqlite3.connect(self.db_path)
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA foreign_keys = ON")
        return conexion

    def asegurar_estructura(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self.conectar() as con:
            con.executescript(
                """
                CREATE TABLE IF NOT EXISTS Rol (
                    idRol INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT NOT NULL UNIQUE,
                    nombre TEXT NOT NULL,
                    descripcion TEXT,
                    estado TEXT NOT NULL DEFAULT 'ACTIVO'
                );

                CREATE TABLE IF NOT EXISTS Permiso (
                    idPermiso INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT NOT NULL UNIQUE,
                    nombre TEXT NOT NULL,
                    modulo TEXT NOT NULL,
                    estado TEXT NOT NULL DEFAULT 'ACTIVO'
                );

                CREATE TABLE IF NOT EXISTS Usuario (
                    idUsuario INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    passwordHash TEXT NOT NULL,
                    nombres TEXT NOT NULL,
                    apellidos TEXT NOT NULL,
                    correo TEXT,
                    estado TEXT NOT NULL DEFAULT 'ACTIVO',
                    debeCambiarClave INTEGER NOT NULL DEFAULT 0,
                    intentosFallidos INTEGER NOT NULL DEFAULT 0,
                    bloqueadoHasta TEXT,
                    fechaCreacion TEXT NOT NULL,
                    ultimoAcceso TEXT
                );

                CREATE TABLE IF NOT EXISTS UsuarioRol (
                    idUsuario INTEGER NOT NULL,
                    idRol INTEGER NOT NULL,
                    PRIMARY KEY (idUsuario, idRol),
                    FOREIGN KEY (idUsuario) REFERENCES Usuario(idUsuario) ON DELETE CASCADE,
                    FOREIGN KEY (idRol) REFERENCES Rol(idRol) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS RolPermiso (
                    idRol INTEGER NOT NULL,
                    idPermiso INTEGER NOT NULL,
                    PRIMARY KEY (idRol, idPermiso),
                    FOREIGN KEY (idRol) REFERENCES Rol(idRol) ON DELETE CASCADE,
                    FOREIGN KEY (idPermiso) REFERENCES Permiso(idPermiso) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS Auditoria (
                    idAuditoria INTEGER PRIMARY KEY AUTOINCREMENT,
                    idUsuario INTEGER,
                    usuario TEXT NOT NULL,
                    fechaHora TEXT NOT NULL,
                    modulo TEXT NOT NULL,
                    accion TEXT NOT NULL,
                    entidad TEXT,
                    registroId TEXT,
                    detalle TEXT,
                    equipo TEXT,
                    FOREIGN KEY (idUsuario) REFERENCES Usuario(idUsuario) ON DELETE SET NULL
                );

                CREATE INDEX IF NOT EXISTS idx_auditoria_fecha ON Auditoria(fechaHora DESC);
                CREATE INDEX IF NOT EXISTS idx_auditoria_usuario ON Auditoria(usuario);
                """
            )
            for codigo, nombre, descripcion in self.ROLES_PREDETERMINADOS:
                con.execute(
                    """INSERT INTO Rol(codigo, nombre, descripcion, estado)
                       VALUES (?, ?, ?, 'ACTIVO')
                       ON CONFLICT(codigo) DO UPDATE SET
                           nombre=excluded.nombre,
                           descripcion=excluded.descripcion""",
                    (codigo, nombre, descripcion),
                )
            for codigo, nombre, modulo in self.MODULOS:
                con.execute(
                    """INSERT INTO Permiso(codigo, nombre, modulo, estado)
                       VALUES (?, ?, ?, 'ACTIVO')
                       ON CONFLICT(codigo) DO UPDATE SET
                           nombre=excluded.nombre,
                           modulo=excluded.modulo""",
                    (codigo, nombre, modulo),
                )
            self._sincronizar_permisos_roles(con)

        # La auditoría operativa se instala después de asegurar las tablas de
        # seguridad, porque sus triggers escriben en la tabla Auditoria.
        AuditoriaOperativa(self.db_path).asegurar_estructura()

    def _sincronizar_permisos_roles(self, con) -> None:
        roles = {r["codigo"]: r["idRol"] for r in con.execute("SELECT idRol, codigo FROM Rol")}
        permisos = {p["codigo"]: p["idPermiso"] for p in con.execute("SELECT idPermiso, codigo FROM Permiso")}
        for rol_codigo, lista in self.PERMISOS_ROL.items():
            id_rol = roles.get(rol_codigo)
            if not id_rol:
                continue
            for permiso_codigo in lista:
                id_permiso = permisos.get(permiso_codigo)
                if id_permiso:
                    con.execute(
                        "INSERT OR IGNORE INTO RolPermiso(idRol, idPermiso) VALUES (?, ?)",
                        (id_rol, id_permiso),
                    )

    def contar_usuarios(self) -> int:
        with self.conectar() as con:
            return int(con.execute("SELECT COUNT(*) FROM Usuario").fetchone()[0])

    def listar_roles(self):
        with self.conectar() as con:
            return [dict(r) for r in con.execute(
                "SELECT idRol, codigo, nombre, descripcion, estado FROM Rol ORDER BY nombre"
            )]

    def crear_usuario(
        self,
        usuario: str,
        password: str,
        nombres: str,
        apellidos: str,
        correo: str = "",
        rol_codigo: str = "CONSULTA",
        actor: str = "SISTEMA",
    ) -> int:
        usuario = usuario.strip()
        nombres = nombres.strip()
        apellidos = apellidos.strip()
        if len(usuario) < 4:
            raise ValueError("El usuario debe tener al menos 4 caracteres.")
        if not nombres or not apellidos:
            raise ValueError("Nombres y apellidos son obligatorios.")
        password_hash = PasswordService.generar_hash(password)
        ahora = datetime.now().isoformat(timespec="seconds")
        with self.conectar() as con:
            rol = con.execute(
                "SELECT idRol FROM Rol WHERE codigo=? AND estado='ACTIVO'",
                (rol_codigo,),
            ).fetchone()
            if not rol:
                raise ValueError("El rol seleccionado no existe o está inactivo.")
            cursor = con.execute(
                """INSERT INTO Usuario(
                       usuario, passwordHash, nombres, apellidos, correo, estado,
                       debeCambiarClave, intentosFallidos, fechaCreacion
                   ) VALUES (?, ?, ?, ?, ?, 'ACTIVO', 0, 0, ?)""",
                (usuario, password_hash, nombres, apellidos, correo.strip(), ahora),
            )
            id_usuario = cursor.lastrowid
            con.execute(
                "INSERT INTO UsuarioRol(idUsuario, idRol) VALUES (?, ?)",
                (id_usuario, rol["idRol"]),
            )
        self.registrar_auditoria(
            actor=actor,
            modulo="SEGURIDAD",
            accion="CREAR_USUARIO",
            entidad="Usuario",
            registro_id=str(id_usuario),
            detalle={"usuario": usuario, "rol": rol_codigo},
        )
        return int(id_usuario)

    def autenticar(self, usuario: str, password: str):
        usuario = usuario.strip()
        with self.conectar() as con:
            fila = con.execute(
                """SELECT u.*, r.codigo AS rol
                   FROM Usuario u
                   LEFT JOIN UsuarioRol ur ON ur.idUsuario=u.idUsuario
                   LEFT JOIN Rol r ON r.idRol=ur.idRol
                   WHERE u.usuario=? COLLATE NOCASE""",
                (usuario,),
            ).fetchone()
            if not fila or fila["estado"] != "ACTIVO":
                return None
            if not PasswordService.verificar(password, fila["passwordHash"]):
                con.execute(
                    "UPDATE Usuario SET intentosFallidos=intentosFallidos+1 WHERE idUsuario=?",
                    (fila["idUsuario"],),
                )
                return None
            con.execute(
                """UPDATE Usuario
                   SET intentosFallidos=0, ultimoAcceso=?
                   WHERE idUsuario=?""",
                (datetime.now().isoformat(timespec="seconds"), fila["idUsuario"]),
            )
            permisos = {
                r[0] for r in con.execute(
                    """SELECT p.codigo
                       FROM Permiso p
                       JOIN RolPermiso rp ON rp.idPermiso=p.idPermiso
                       JOIN UsuarioRol ur ON ur.idRol=rp.idRol
                       WHERE ur.idUsuario=? AND p.estado='ACTIVO'""",
                    (fila["idUsuario"],),
                )
            }
            datos = dict(fila)
            datos["permisos"] = sorted(permisos)
        self.registrar_auditoria(
            actor=datos["usuario"],
            id_usuario=datos["idUsuario"],
            modulo="SEGURIDAD",
            accion="INICIAR_SESION",
            entidad="Usuario",
            registro_id=str(datos["idUsuario"]),
            detalle="Inicio de sesión correcto",
        )
        return datos

    def listar_usuarios(self):
        with self.conectar() as con:
            filas = con.execute(
                """SELECT u.idUsuario, u.usuario, u.nombres, u.apellidos, u.correo,
                          u.estado, u.fechaCreacion, u.ultimoAcceso,
                          COALESCE(r.codigo, 'SIN ROL') AS rol
                   FROM Usuario u
                   LEFT JOIN UsuarioRol ur ON ur.idUsuario=u.idUsuario
                   LEFT JOIN Rol r ON r.idRol=ur.idRol
                   ORDER BY u.apellidos, u.nombres, u.usuario"""
            ).fetchall()
            return [dict(f) for f in filas]

    def actualizar_usuario(
        self,
        id_usuario: int,
        nombres: str,
        apellidos: str,
        correo: str,
        rol_codigo: str,
        estado: str,
        actor: str,
    ) -> None:
        with self.conectar() as con:
            rol = con.execute("SELECT idRol FROM Rol WHERE codigo=?", (rol_codigo,)).fetchone()
            if not rol:
                raise ValueError("Rol no encontrado.")
            con.execute(
                """UPDATE Usuario SET nombres=?, apellidos=?, correo=?, estado=?
                   WHERE idUsuario=?""",
                (nombres.strip(), apellidos.strip(), correo.strip(), estado, id_usuario),
            )
            con.execute("DELETE FROM UsuarioRol WHERE idUsuario=?", (id_usuario,))
            con.execute(
                "INSERT INTO UsuarioRol(idUsuario, idRol) VALUES (?, ?)",
                (id_usuario, rol["idRol"]),
            )
        self.registrar_auditoria(
            actor=actor, modulo="SEGURIDAD", accion="ACTUALIZAR_USUARIO",
            entidad="Usuario", registro_id=str(id_usuario),
            detalle={"rol": rol_codigo, "estado": estado},
        )

    def cambiar_password(self, id_usuario: int, password: str, actor: str) -> None:
        password_hash = PasswordService.generar_hash(password)
        with self.conectar() as con:
            con.execute(
                "UPDATE Usuario SET passwordHash=?, debeCambiarClave=0 WHERE idUsuario=?",
                (password_hash, id_usuario),
            )
        self.registrar_auditoria(
            actor=actor, modulo="SEGURIDAD", accion="CAMBIAR_CLAVE",
            entidad="Usuario", registro_id=str(id_usuario),
            detalle="Contraseña actualizada",
        )

    def obtener_usuario(self, id_usuario: int):
        with self.conectar() as con:
            fila = con.execute(
                """SELECT u.idUsuario, u.usuario, u.nombres, u.apellidos, u.correo,
                          u.estado, COALESCE(r.codigo, 'SIN ROL') AS rol
                   FROM Usuario u
                   LEFT JOIN UsuarioRol ur ON ur.idUsuario=u.idUsuario
                   LEFT JOIN Rol r ON r.idRol=ur.idRol
                   WHERE u.idUsuario=?""",
                (id_usuario,),
            ).fetchone()
            return dict(fila) if fila else None

    def registrar_auditoria(
        self,
        actor: str,
        modulo: str,
        accion: str,
        entidad: str = "",
        registro_id: str = "",
        detalle=None,
        id_usuario: Optional[int] = None,
    ) -> None:
        if isinstance(detalle, (dict, list, tuple)):
            detalle = json.dumps(detalle, ensure_ascii=False, default=str)
        with self.conectar() as con:
            con.execute(
                """INSERT INTO Auditoria(
                       idUsuario, usuario, fechaHora, modulo, accion,
                       entidad, registroId, detalle, equipo
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    id_usuario,
                    actor or "SISTEMA",
                    datetime.now().isoformat(timespec="seconds"),
                    modulo,
                    accion,
                    entidad or "",
                    registro_id or "",
                    str(detalle or ""),
                    platform.node() or "EQUIPO LOCAL",
                ),
            )

    def listar_auditoria(self, limite: int = 500, texto: str = ""):
        limite = max(1, min(int(limite), 5000))
        with self.conectar() as con:
            if texto.strip():
                patron = f"%{texto.strip()}%"
                filas = con.execute(
                    """SELECT * FROM Auditoria
                       WHERE usuario LIKE ? OR modulo LIKE ? OR accion LIKE ?
                          OR entidad LIKE ? OR detalle LIKE ?
                       ORDER BY idAuditoria DESC LIMIT ?""",
                    (patron, patron, patron, patron, patron, limite),
                ).fetchall()
            else:
                filas = con.execute(
                    "SELECT * FROM Auditoria ORDER BY idAuditoria DESC LIMIT ?",
                    (limite,),
                ).fetchall()
            return [dict(f) for f in filas]
