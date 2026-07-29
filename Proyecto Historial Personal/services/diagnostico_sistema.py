from __future__ import annotations

import importlib.metadata
import json
import os
import platform
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from config.version import APP_NAME, BUILD_DATE, DISPLAY_VERSION, VERSION
from models.conexion import Conexion
from services.auditoria_operativa import AuditoriaOperativa
from services.app_logger import ruta_logs
from services.registro_errores import RegistroErrores
from services.runtime_paths import (
    backups_dir, data_root, descripcion_entorno, exports_dir, resource_root,
)
from services.connection_config import ConnectionConfigService
from services.api_client import ApiConnectionError, MaininApiClient
from services.central_session import CentralSession
from services.local_server_manager import LocalServerManager
from services.postgresql_local_manager import PostgreSQLLocalManager


class DiagnosticoSistema:
    DEPENDENCIAS = ("customtkinter", "openpyxl", "reportlab")

    def __init__(self, db_path: Optional[str | Path] = None):
        self.raiz = data_root()
        self.recursos = resource_root()
        self.db_path = Path(db_path) if db_path else Conexion().bd
        self.backups_dir = backups_dir()
        self.exports_dir = exports_dir()
        self.logs_dir = ruta_logs()
        AuditoriaOperativa(self.db_path).asegurar_estructura()
        self.ultimo_resultado: Optional[Dict[str, Any]] = None

    def _item(self, componente, estado, resultado, detalle="", accion=""):
        return {
            "componente": str(componente),
            "estado": str(estado),
            "resultado": str(resultado),
            "detalle": str(detalle or ""),
            "accion": str(accion or ""),
        }

    def analizar(self) -> Dict[str, Any]:
        items: List[Dict[str, str]] = []
        fk_issues: List[Dict[str, Any]] = []
        entorno: Dict[str, Any] = {
            "aplicacion": APP_NAME,
            "version": VERSION,
            "version_visible": DISPLAY_VERSION,
            "fecha_build": BUILD_DATE,
            "fecha_diagnostico": datetime.now().isoformat(timespec="seconds"),
            "python": sys.version.split()[0],
            "sistema": platform.platform(),
            "arquitectura": platform.machine(),
            "equipo": platform.node(),
            "raiz_datos": str(self.raiz),
            "raiz_recursos": str(self.recursos),
            "entorno_portable": descripcion_entorno(),
            "base_datos": str(self.db_path),
        }

        # Base y permisos de escritura.
        if not self.db_path.exists():
            items.append(self._item(
                "Base de datos", "CRITICO", "No encontrada", self.db_path,
                "Restaurar una copia válida o revisar la ruta de instalación.",
            ))
        else:
            tamano = self.db_path.stat().st_size
            items.append(self._item(
                "Base de datos", "OK", "Conectada", f"{tamano / 1024:.1f} KB",
                "Ninguna.",
            ))
            if os.access(self.db_path, os.R_OK | os.W_OK):
                items.append(self._item(
                    "Permisos SQLite", "OK", "Lectura y escritura disponibles",
                    self.db_path.parent, "Ninguna.",
                ))
            else:
                items.append(self._item(
                    "Permisos SQLite", "CRITICO", "Sin permisos suficientes",
                    self.db_path.parent, "Conceder permisos de lectura y escritura.",
                ))

            try:
                con = sqlite3.connect(self.db_path)
                con.row_factory = sqlite3.Row
                con.execute("PRAGMA foreign_keys=ON")
                integrity = str(con.execute("PRAGMA integrity_check").fetchone()[0])
                if integrity.lower() == "ok":
                    items.append(self._item(
                        "Integridad SQLite", "OK", "Correcta", "PRAGMA integrity_check = ok",
                        "Ninguna.",
                    ))
                else:
                    items.append(self._item(
                        "Integridad SQLite", "CRITICO", "Inconsistente", integrity,
                        "Restaurar una copia verificada antes de continuar.",
                    ))

                fk_rows = con.execute("PRAGMA foreign_key_check").fetchall()
                fk_issues = [dict(r) for r in fk_rows]
                if fk_rows:
                    items.append(self._item(
                        "Relaciones de datos", "ADVERTENCIA",
                        f"{len(fk_rows)} relación(es) inválida(s)",
                        "Existen registros que referencian catálogos inexistentes.",
                        "Corregir desde Calidad de Datos; no eliminar automáticamente.",
                    ))
                else:
                    items.append(self._item(
                        "Relaciones de datos", "OK", "Sin relaciones inválidas",
                        "PRAGMA foreign_key_check sin resultados.", "Ninguna.",
                    ))

                tablas = int(con.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                ).fetchone()[0])
                entorno["tablas_sqlite"] = tablas
                con.close()
            except sqlite3.Error as error:
                items.append(self._item(
                    "Conexión SQLite", "CRITICO", "Error de acceso", error,
                    "Cerrar otras instancias y revisar el archivo de la base.",
                ))

        # Auditoría.
        auditoria = AuditoriaOperativa(self.db_path)
        triggers = auditoria.cantidad_triggers()
        esperado = sum(1 for tabla in auditoria.TABLAS_AUDITADAS if self._tabla_existe(tabla)) * 3
        if triggers >= esperado and esperado > 0:
            items.append(self._item(
                "Auditoría operativa", "OK", f"{triggers} triggers activos",
                "Altas, modificaciones y eliminaciones se registran automáticamente.",
                "Ninguna.",
            ))
        else:
            items.append(self._item(
                "Auditoría operativa", "ADVERTENCIA", f"{triggers}/{esperado} triggers activos",
                "La migración puede estar incompleta.",
                "Reinstalar el parche 2.6 o ejecutar nuevamente el diagnóstico.",
            ))

        # Errores registrados.
        try:
            pendientes = RegistroErrores(self.db_path).contar_pendientes()
            estado = "OK" if pendientes == 0 else "ADVERTENCIA"
            items.append(self._item(
                "Errores de aplicación", estado, f"{pendientes} pendiente(s) de revisión",
                "Los errores no controlados se guardan en SQLite y en logs/errores.log.",
                "Revisar desde Diagnóstico cuando existan pendientes.",
            ))
        except Exception as error:
            items.append(self._item(
                "Registro de errores", "ADVERTENCIA", "No verificable", error,
                "Revisar permisos de la base y de la carpeta logs.",
            ))

        # Backups.
        self.backups_dir.mkdir(parents=True, exist_ok=True)
        backups = sorted(self.backups_dir.glob("backup_*.db"), reverse=True)
        if backups:
            ultimo = backups[0]
            items.append(self._item(
                "Copias de seguridad", "OK", f"{len(backups)} copia(s)",
                f"Última: {datetime.fromtimestamp(ultimo.stat().st_mtime).strftime('%d-%m-%Y %H:%M:%S')}",
                "Mantener al menos una copia fuera del equipo.",
            ))
            entorno["ultimo_backup"] = str(ultimo)
        else:
            items.append(self._item(
                "Copias de seguridad", "ADVERTENCIA", "No existen copias",
                self.backups_dir, "Crear una copia antes de cargas o cambios masivos.",
            ))

        # Carpetas y almacenamiento.
        for nombre, carpeta in (
            ("Carpeta de logs", self.logs_dir),
            ("Carpeta de exportaciones", self.exports_dir),
        ):
            try:
                carpeta.mkdir(parents=True, exist_ok=True)
                prueba = carpeta / ".prueba_escritura_2_6"
                prueba.write_text("ok", encoding="utf-8")
                prueba.unlink(missing_ok=True)
                items.append(self._item(nombre, "OK", "Disponible", carpeta, "Ninguna."))
            except OSError as error:
                items.append(self._item(
                    nombre, "CRITICO", "No escribible", error,
                    "Conceder permisos de escritura a la carpeta de la aplicación.",
                ))

        total, usado, libre = shutil.disk_usage(self.raiz)
        entorno["espacio_libre_gb"] = round(libre / (1024 ** 3), 2)
        if libre < 500 * 1024 * 1024:
            items.append(self._item(
                "Espacio disponible", "ADVERTENCIA", f"{libre/(1024**3):.2f} GB",
                "Espacio bajo para respaldos y exportaciones.", "Liberar espacio en disco.",
            ))
        else:
            items.append(self._item(
                "Espacio disponible", "OK", f"{libre/(1024**3):.2f} GB",
                "Suficiente para la operación local.", "Ninguna.",
            ))

        # Arquitectura central 3.0: la aplicación continúa en modo local hasta
        # completar la migración de módulos operativos hacia la API.
        try:
            conexion_central = ConnectionConfigService.load()
            entorno["modo_conexion"] = conexion_central.mode
            entorno["api_central"] = conexion_central.api_url
            entorno["codigo_dispositivo"] = conexion_central.device_code
            if conexion_central.is_central:
                try:
                    salud = MaininApiClient(conexion_central).health()
                    estado_api = "OK" if salud.get("status") == "ok" else "ADVERTENCIA"
                    sesion = CentralSession.status()
                    detalle_sesion = (
                        "sesión central activa" if sesion.get("active") else "sin sesión central activa"
                    )
                    items.append(self._item(
                        "Conexión central 3.0",
                        estado_api,
                        f"API accesible · {conexion_central.display_mode}",
                        f"{conexion_central.api_url} · API {salud.get('api_version', '')} · {detalle_sesion}",
                        "Revisar el servidor cuando el estado no sea OK.",
                    ))
                    entorno["salud_api_central"] = salud
                    entorno["sesion_central"] = sesion
                    if conexion_central.is_test:
                        items.append(self._item(
                            "Protección de escritura central", "OK", "Solo lectura",
                            "PRUEBA CENTRAL consulta catálogos, núcleo operativo, analítica, planificación, reportes y respaldos centrales sin escribir datos operativos.",
                            "Cambiar a REMOTE solo después de validar servidor, migración y permisos.",
                        ))
                    else:
                        items.append(self._item(
                            "Protección de fuente de datos", "OK", "API exclusiva",
                            "Los módulos centralizados utilizan exclusivamente la API. La base SQLite local no participa mientras el modo central está activo.",
                            "No habilitar módulos pendientes hasta completar su adaptación.",
                        ))
                except ApiConnectionError as error:
                    items.append(self._item(
                        "Conexión central 3.0", "CRITICO", "API no disponible",
                        str(error),
                        "Comprobar internet, URL, túnel y servicio central.",
                    ))
            else:
                items.append(self._item(
                    "Arquitectura central 3.0", "OK", "Modo LOCAL protegido",
                    "Todos los módulos utilizan SQLite local. La API central no interviene en lecturas ni escrituras.",
                    "Usar PRUEBA CENTRAL para validar la API sin modificar datos.",
                ))
        except Exception as error:
            items.append(self._item(
                "Arquitectura central 3.0", "ADVERTENCIA", "Configuración no verificable",
                str(error), "Revisar config/conexion_central.json.",
            ))

        # PostgreSQL local validado para la Etapa 8.
        try:
            pg = PostgreSQLLocalManager.status()
            entorno["postgresql_local"] = pg.as_dict()
            if pg.connection_ok:
                items.append(self._item(
                    "PostgreSQL local", "OK", "Conectado",
                    f"{pg.host}:{pg.port}/{pg.database} · {pg.version}",
                    "Mantener PostgreSQL restringido a la Mac; no abrir el puerto 5432.",
                ))
            elif pg.installed and pg.configured:
                items.append(self._item(
                    "PostgreSQL local", "ADVERTENCIA", "Configurado sin conexión",
                    pg.error or f"{pg.host}:{pg.port}/{pg.database}",
                    "Ejecutar bash scripts/verificar_postgresql_local_macos.sh.",
                ))
            elif pg.installed:
                items.append(self._item(
                    "PostgreSQL local", "ADVERTENCIA", "Instalado sin configurar",
                    pg.version,
                    "Ejecutar bash scripts/instalar_postgresql_local_macos.sh.",
                ))
            else:
                items.append(self._item(
                    "PostgreSQL local", "ADVERTENCIA", "Pendiente",
                    "PostgreSQL 16 todavía no está disponible para MAININ.",
                    "Ejecutar bash scripts/instalar_postgresql_local_macos.sh.",
                ))
        except Exception as error:
            items.append(self._item(
                "PostgreSQL local", "ADVERTENCIA", "No verificable",
                str(error), "Revisar Homebrew, PostgreSQL y postgresql.env.",
            ))

        # Servidor local de validación de la Etapa 8.
        try:
            estado_local = LocalServerManager.status()
            entorno["servidor_local_prueba"] = estado_local.as_dict()
            if estado_local.health:
                items.append(self._item(
                    "Servidor local de validación", "OK", "API activa",
                    f"{estado_local.api_url} · API {estado_local.health.get('api_version', '')}",
                    "Mantenerlo solo en 127.0.0.1 durante la validación local.",
                ))
            elif estado_local.installed:
                items.append(self._item(
                    "Servidor local de validación", "ADVERTENCIA", "Detenido",
                    estado_local.database,
                    "Iniciar desde Conexión central o scripts/iniciar_servidor_local_macos.sh.",
                ))
            else:
                items.append(self._item(
                    "Servidor local de validación", "ADVERTENCIA", "Dependencias pendientes",
                    estado_local.server_python,
                    "Ejecutar bash scripts/instalar_servidor_local_macos.sh.",
                ))
        except Exception as error:
            items.append(self._item(
                "Servidor local de validación", "ADVERTENCIA", "No verificable",
                str(error), "Revisar logs y la carpeta server de Application Support.",
            ))

        archivos_servidor = (
            self.recursos / "server" / "app.py",
            self.recursos / "requirements-server.txt",
            self.recursos / "scripts" / "iniciar_servidor_macos.sh",
            self.recursos / "scripts" / "iniciar_servidor_windows.ps1",
            self.recursos / "server" / "migration.py",
            self.recursos / "server" / "catalog_service.py",
            self.recursos / "server" / "workforce_service.py",
            self.recursos / "scripts" / "migrar_sqlite_a_central.py",
            self.recursos / "services" / "central_session.py",
            self.recursos / "services" / "catalogo_central_gateway.py",
            self.recursos / "views" / "configuracion_conexion.py",
            self.recursos / "views" / "conexion_central.py",
            self.recursos / "services" / "postgresql_local_manager.py",
            self.recursos / "scripts" / "instalar_postgresql_local_macos.sh",
            self.recursos / "scripts" / "migrar_a_postgresql_local_macos.sh",
            self.recursos / "scripts" / "crear_respaldo_postgresql_macos.sh",
            self.recursos / "server" / "snapshot_service.py",
            self.recursos / "server" / "backup_service.py",
            self.recursos / "services" / "central_mirror.py",
            self.recursos / "scripts" / "actualizar_etapa8_postgresql_macos.sh",
        )
        faltantes_servidor = [str(ruta.name) for ruta in archivos_servidor if not ruta.exists()]
        if faltantes_servidor:
            items.append(self._item(
                "Servidor portable 3.0", "ADVERTENCIA", "Estructura incompleta",
                ", ".join(faltantes_servidor), "Reinstalar la Etapa 8 de Arquitectura Central 3.0.",
            ))
        else:
            items.append(self._item(
                "Servidor portable 3.0", "OK", "Estructura disponible",
                "Servidor portable, PostgreSQL, fotografía central, espejo analítico, respaldos y bloqueo de doble escritura disponibles.",
                "Mantener PRUEBA CENTRAL hasta validar la migración y el equipo servidor.",
            ))

        # Dependencias.
        deps = {}
        for paquete in self.DEPENDENCIAS:
            try:
                version = importlib.metadata.version(paquete)
                deps[paquete] = version
                items.append(self._item(
                    f"Dependencia {paquete}", "OK", version, "Instalada.", "Ninguna.",
                ))
            except importlib.metadata.PackageNotFoundError:
                deps[paquete] = "NO INSTALADA"
                items.append(self._item(
                    f"Dependencia {paquete}", "CRITICO", "No instalada", "",
                    f"Instalar {paquete} desde requirements.txt.",
                ))
        entorno["dependencias"] = deps

        criticos = sum(1 for i in items if i["estado"] == "CRITICO")
        advertencias = sum(1 for i in items if i["estado"] == "ADVERTENCIA")
        estado_general = "CRITICO" if criticos else ("ADVERTENCIA" if advertencias else "OK")
        resultado = {
            "estado_general": estado_general,
            "criticos": criticos,
            "advertencias": advertencias,
            "correctos": sum(1 for i in items if i["estado"] == "OK"),
            "items": items,
            "foreign_keys": fk_issues,
            "entorno": entorno,
        }
        self.ultimo_resultado = resultado
        return resultado

    def _tabla_existe(self, tabla: str) -> bool:
        if not self.db_path.exists():
            return False
        try:
            with sqlite3.connect(self.db_path) as con:
                return con.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                    (tabla,),
                ).fetchone() is not None
        except sqlite3.Error:
            return False

    def exportar_reporte(self, ruta: Optional[str | Path] = None) -> str:
        resultado = self.ultimo_resultado or self.analizar()
        self.exports_dir.mkdir(parents=True, exist_ok=True)
        if ruta is None:
            ruta = self.exports_dir / (
                "Diagnostico_Workforce_Planner_"
                + datetime.now().strftime("%Y%m%d_%H%M%S")
                + ".xlsx"
            )
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)

        wb = Workbook()
        ws = wb.active
        ws.title = "Resumen"
        ws.append(["MAININ Workforce Planner", DISPLAY_VERSION])
        ws.append(["Estado general", resultado["estado_general"]])
        ws.append(["Correctos", resultado["correctos"]])
        ws.append(["Advertencias", resultado["advertencias"]])
        ws.append(["Críticos", resultado["criticos"]])
        ws.append(["Fecha", resultado["entorno"]["fecha_diagnostico"]])
        self._estilo_resumen(ws)

        detalle = wb.create_sheet("Verificaciones")
        detalle.append(["Estado", "Componente", "Resultado", "Detalle", "Acción recomendada"])
        for item in resultado["items"]:
            detalle.append([
                item["estado"], item["componente"], item["resultado"],
                item["detalle"], item["accion"],
            ])
        self._estilo_tabla(detalle, [16, 28, 30, 55, 55])

        fk = wb.create_sheet("Relaciones inválidas")
        fk.append(["Tabla", "Fila", "Tabla referenciada", "Índice FK"])
        for item in resultado["foreign_keys"]:
            fk.append([
                item.get("table", ""), item.get("rowid", ""),
                item.get("parent", ""), item.get("fkid", ""),
            ])
        self._estilo_tabla(fk, [28, 16, 28, 16])

        errores = wb.create_sheet("Errores recientes")
        errores.append(["Fecha", "Usuario", "Módulo", "Tipo", "Mensaje", "Revisado"])
        try:
            for error in RegistroErrores(self.db_path).listar(200):
                errores.append([
                    error.get("fechaHora", ""), error.get("usuario", ""),
                    error.get("modulo", ""), error.get("tipoError", ""),
                    error.get("mensaje", ""), "SI" if error.get("revisado") else "NO",
                ])
        except Exception:
            pass
        self._estilo_tabla(errores, [22, 20, 22, 24, 70, 14])

        ent = wb.create_sheet("Entorno")
        ent.append(["Parámetro", "Valor"])
        for clave, valor in resultado["entorno"].items():
            ent.append([clave, json.dumps(valor, ensure_ascii=False) if isinstance(valor, (dict, list)) else str(valor)])
        self._estilo_tabla(ent, [30, 95])

        wb.save(ruta)
        AuditoriaOperativa(self.db_path).registrar_evento(
            modulo="DIAGNOSTICO",
            accion="EXPORTAR_REPORTE",
            entidad="DiagnosticoSistema",
            registro_id=ruta.name,
            detalle={"estado": resultado["estado_general"], "ruta": str(ruta)},
        )
        return str(ruta)

    @staticmethod
    def _estilo_resumen(ws):
        azul = "0B3A63"
        ws.column_dimensions["A"].width = 30
        ws.column_dimensions["B"].width = 45
        ws["A1"].font = Font(bold=True, color="FFFFFF", size=14)
        ws["B1"].font = Font(bold=True, color="FFFFFF", size=14)
        ws["A1"].fill = PatternFill("solid", fgColor=azul)
        ws["B1"].fill = PatternFill("solid", fgColor=azul)
        for row in ws.iter_rows():
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)

    @staticmethod
    def _estilo_tabla(ws, anchos):
        azul = "0B3A63"
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor=azul)
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for i, ancho in enumerate(anchos, start=1):
            ws.column_dimensions[chr(64 + i)].width = ancho
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
