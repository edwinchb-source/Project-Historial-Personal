from __future__ import annotations

import json
import threading
from tkinter import ttk

import customtkinter as ctk

from assets.colores import (
    AZUL_PRINCIPAL,
    AZUL_SECUNDARIO,
    FONDO_GENERAL,
    FONDO_PANEL,
    GRIS_BORDE,
    GRIS_OSCURO,
    GRIS_TEXTO,
)
from services.api_client import MaininApiClient
from services.api_version import api_version_admite_escritura
from services.central_session import CentralSession
from services.connection_config import ConnectionConfigService
from services.local_server_manager import LocalServerManager
from services.postgresql_local_manager import PostgreSQLLocalManager
from services.ngrok_access_manager import NgrokAccessManager
from views.components.mensaje import Mensaje
from views.configuracion_conexion import ConfiguracionConexionDialog


class ConexionCentralView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL, corner_radius=0)
        self.dispositivo_seleccionado = ""
        self._operacion_local_en_curso = False
        self._operacion_remota_en_curso = False
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._crear_interfaz()
        self._actualizar()

    def _crear_interfaz(self):
        ctk.CTkLabel(
            self,
            text="Conexión Central",
            font=("Arial", 26, "bold"),
            text_color=GRIS_OSCURO,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 4))
        ctk.CTkLabel(
            self,
            text=(
                "Controla LOCAL, PRUEBA CENTRAL y REMOTO. Desktop 4.0 conserva la conexión HTTPS "
                "segura y consume la misma API de Web/PWA 5.0 sin exponer PostgreSQL."
            ),
            font=("Arial", 14),
            text_color=GRIS_TEXTO,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 12))

        self.tabs = ctk.CTkTabview(
            self,
            fg_color=FONDO_PANEL,
            border_width=1,
            border_color=GRIS_BORDE,
        )
        self.tabs.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.tabs.add("Estado")
        self.tabs.add("Servidor local")
        self.tabs.add("Acceso remoto")
        self.tabs.add("Dispositivos")
        self._crear_estado(self.tabs.tab("Estado"))
        self._crear_servidor_local(self.tabs.tab("Servidor local"))
        self._crear_acceso_remoto(self.tabs.tab("Acceso remoto"))
        self._crear_dispositivos(self.tabs.tab("Dispositivos"))

    def _crear_estado(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)
        acciones = ctk.CTkFrame(tab, fg_color="transparent")
        acciones.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkButton(
            acciones,
            text="Probar API",
            command=self._probar,
            fg_color=AZUL_SECUNDARIO,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Configurar",
            command=self._configurar,
            fg_color=AZUL_PRINCIPAL,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Actualizar",
            command=self._actualizar,
            fg_color="#607D8B",
        ).pack(side="left", padx=4)
        self.detalle = ctk.CTkTextbox(tab, font=("Consolas", 13), wrap="word")
        self.detalle.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

    def _crear_servidor_local(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            tab,
            text=(
                "Servidor central local sobre PostgreSQL. "
                "La API continúa limitada a 127.0.0.1 y no está publicada en internet."
            ),
            text_color=GRIS_TEXTO,
            wraplength=950,
            justify="left",
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))

        acciones = ctk.CTkFrame(tab, fg_color="transparent")
        acciones.grid(row=1, column=0, sticky="ew", padx=8, pady=6)
        botones = [
                        ("Iniciar servidor", self._iniciar_servidor_local, "#2E7D32"),
            ("Detener servidor", self._detener_servidor_local, "#C62828"),
            ("Activar PRUEBA CENTRAL", self._activar_prueba_local, AZUL_SECUNDARIO),
            ("Activar ESCRITURA CENTRAL", self._activar_escritura_local, "#8E24AA"),
            ("Volver a LOCAL", self._volver_local, "#607D8B"),
            ("Actualizar estado", self._actualizar_servidor_local, AZUL_PRINCIPAL),
        ]
        self.botones_servidor = []
        for texto, comando, color in botones:
            boton = ctk.CTkButton(
                acciones,
                text=texto,
                command=comando,
                fg_color=color,
                height=36,
            )
            boton.pack(side="left", padx=3, pady=3)
            self.botones_servidor.append(boton)

        self.detalle_servidor = ctk.CTkTextbox(tab, font=("Consolas", 13), wrap="word")
        self.detalle_servidor.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 8))

    def _crear_acceso_remoto(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            tab,
            text=(
                "Prueba externa mediante ngrok gratuito. La URL pertenece a la cuenta ngrok configurada "
                "en esta Mac. PostgreSQL permanece en 127.0.0.1 y no se publica."
            ),
            text_color=GRIS_TEXTO,
            wraplength=980,
            justify="left",
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))

        acciones = ctk.CTkFrame(tab, fg_color="transparent")
        acciones.grid(row=1, column=0, sticky="ew", padx=8, pady=6)
        botones = [
            ("Instalar ngrok", self._instalar_ngrok, "#6A1B9A"),
            ("Iniciar ngrok de prueba", self._iniciar_tunel_prueba, "#2E7D32"),
            ("Detener túnel", self._detener_tunel_prueba, "#C62828"),
            ("Usar URL pública", self._usar_url_publica, AZUL_SECUNDARIO),
            ("Usar API local", self._usar_api_local, "#607D8B"),
            ("Actualizar estado", self._actualizar_acceso_remoto, AZUL_PRINCIPAL),
        ]
        self.botones_remotos = []
        for texto, comando, color in botones:
            boton = ctk.CTkButton(
                acciones,
                text=texto,
                command=comando,
                fg_color=color,
                height=36,
            )
            boton.pack(side="left", padx=3, pady=3)
            self.botones_remotos.append(boton)

        self.detalle_remoto = ctk.CTkTextbox(tab, font=("Consolas", 13), wrap="word")
        self.detalle_remoto.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 8))

    def _crear_dispositivos(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)
        acciones = ctk.CTkFrame(tab, fg_color="transparent")
        acciones.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkButton(
            acciones,
            text="Actualizar lista",
            command=self._cargar_dispositivos,
            fg_color="#607D8B",
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Autorizar",
            command=lambda: self._cambiar_estado_dispositivo("AUTORIZADO"),
            fg_color="#2E7D32",
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Bloquear",
            command=lambda: self._cambiar_estado_dispositivo("BLOQUEADO"),
            fg_color="#C62828",
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Dejar pendiente",
            command=lambda: self._cambiar_estado_dispositivo("PENDIENTE"),
            fg_color="#EF6C00",
        ).pack(side="left", padx=4)

        columnas = ("codigo", "nombre", "estado", "sistema", "version", "ultimo")
        self.tabla_dispositivos = ttk.Treeview(tab, columns=columnas, show="headings")
        titulos = {
            "codigo": "Código",
            "nombre": "Equipo",
            "estado": "Estado",
            "sistema": "Sistema operativo",
            "version": "Versión",
            "ultimo": "Última conexión",
        }
        anchos = {
            "codigo": 260,
            "nombre": 160,
            "estado": 110,
            "sistema": 260,
            "version": 180,
            "ultimo": 170,
        }
        for col in columnas:
            self.tabla_dispositivos.heading(col, text=titulos[col])
            self.tabla_dispositivos.column(col, width=anchos[col], anchor="w")
        self.tabla_dispositivos.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.tabla_dispositivos.bind("<<TreeviewSelect>>", self._seleccionar_dispositivo)

    def _texto_estado(self, health=None, error=""):
        config = ConnectionConfigService.load()
        session = CentralSession.status()
        lineas = [
            f"Modo configurado: {config.display_mode}",
            f"API: {config.api_url}",
            f"Tiempo de espera: {config.timeout_seconds} segundos",
            f"Código de dispositivo: {config.device_code}",
            f"Nombre de equipo: {config.device_name}",
            f"Sesión central activa: {'SÍ' if session['active'] else 'NO'}",
            f"Estado del dispositivo: {session.get('device_status') or 'SIN SESIÓN'}",
        ]
        data = health or session.get("health") or {}
        if data:
            lineas.extend(
                [
                    "",
                    f"Estado API: {data.get('status', '')}",
                    f"Versión API: {data.get('api_version', '')}",
                    f"Base central: {data.get('database', '')}",
                    f"Motor central: {data.get('database_engine', '')}",
                    f"Autenticación: {data.get('authentication', '')}",
                    f"Usuarios centrales: {data.get('central_users', 0)}",
                    f"Clientes centrales: {data.get('central_clients', 0)}",
                    f"Proyectos centrales: {data.get('central_projects', 0)}",
                    f"Colaboradores centrales: {data.get('central_collaborators', 0)}",
                ]
            )
        if error:
            lineas.extend(["", "ERROR:", error])
        if config.is_test:
            lineas.extend(
                [
                    "",
                    "PRUEBA CENTRAL: cinco catálogos adaptados en solo lectura.",
                    "No existe escritura simultánea en SQLite y API.",
                ]
            )
        elif config.is_remote:
            lineas.extend(
                [
                    "",
                    "REMOTO: los módulos centrales habilitados leen y escriben solo en PostgreSQL mediante la API.",
                    "Los módulos aún no centralizados están bloqueados.",
                ]
            )
        else:
            lineas.extend(
                [
                    "",
                    "LOCAL: todos los módulos utilizan SQLite de este equipo.",
                ]
            )
        return "\n".join(lineas)

    def _texto_servidor_local(self):
        status = LocalServerManager.status()
        health = status.health or {}
        config = ConnectionConfigService.load()
        pg = PostgreSQLLocalManager.status()
        lineas = [
            "SERVIDOR CENTRAL LOCAL",
            "",
            f"Dependencias API instaladas: {'SÍ' if status.installed else 'NO'}",
            f"Servidor ejecutándose: {'SÍ' if status.running else 'NO'}",
            f"PID: {status.pid or '-'}",
            f"API local: {status.api_url}",
            f"Modo del escritorio: {config.display_mode}",
            f"Motor central activo: {status.database_backend.upper()}",
            f"Base central: {status.database}",
            f"Base central disponible: {'SÍ' if status.database_ready else 'NO'}",
            f"Log del servidor: {status.log_file}",
            "",
            "POSTGRESQL LOCAL",
            f"Homebrew disponible: {'SÍ' if pg.brew_available else 'NO'}",
            f"PostgreSQL 16 instalado: {'SÍ' if pg.installed else 'NO'}",
            f"Configuración MAININ creada: {'SÍ' if pg.configured else 'NO'}",
            f"Servicio PostgreSQL activo: {'SÍ' if pg.running else 'NO'}",
            f"Conexión de aplicación: {'OK' if pg.connection_ok else 'PENDIENTE'}",
            f"Servidor PostgreSQL: {pg.host}:{pg.port}",
            f"Base PostgreSQL: {pg.database}",
            f"Usuario PostgreSQL: {pg.user}",
            f"Archivo protegido: {pg.env_file}",
        ]
        if pg.error:
            lineas.extend(["Detalle PostgreSQL:", pg.error])
        if health:
            lineas.extend(
                [
                    "",
                    "RESPUESTA DE LA API",
                    f"Estado: {health.get('status', '')}",
                    f"Versión: {health.get('api_version', '')}",
                    f"Base: {health.get('database', '')}",
                    f"Motor: {health.get('database_engine', '')}",
                    f"Usuarios: {health.get('central_users', 0)}",
                    f"Clientes: {health.get('central_clients', 0)}",
                    f"Proyectos: {health.get('central_projects', 0)}",
                    f"Colaboradores: {health.get('central_collaborators', 0)}",
                    f"Experiencias: {health.get('central_participations', 0)}",
                    f"Certificaciones: {health.get('central_certifications', 0)}",
                ]
            )
        elif status.error:
            lineas.extend(["", "API sin respuesta:", status.error])
        lineas.extend(
            [
                "",
                "Esta API escucha únicamente en 127.0.0.1.",
                "PostgreSQL también permanece restringido al servidor local.",
                "No es accesible desde otras laptops ni desde internet.",
            ]
        )
        return "\n".join(lineas)

    def _texto_acceso_remoto(self):
        status = NgrokAccessManager.status()
        config = ConnectionConfigService.load()
        health = status.health or {}
        lineas = [
            "ACCESO REMOTO HTTPS — PRUEBA CONTROLADA",
            "",
            f"ngrok instalado: {'SÍ' if status.installed else 'NO'}",
            f"Authtoken configurado: {'SÍ' if status.authenticated else 'NO'}",
            f"Túnel ejecutándose: {'SÍ' if status.running else 'NO'}",
            f"PID: {status.pid or '-'}",
            f"Modo de túnel: {status.mode}",
            f"Proveedor: {status.provider}",
            f"URL pública de prueba: {status.public_url or '-'}",
            f"API local de origen: {status.local_api_url}",
            f"Aprobación de dispositivos obligatoria: {'SÍ' if status.device_approval_required else 'NO'}",
            f"Cliente configurado en: {config.api_url}",
            f"Modo del escritorio: {config.display_mode}",
            f"Último inicio del túnel: {status.last_started_at or '-'}",
            f"Configuración ngrok: {status.config_file or '-'}",
            f"Log de ngrok: {status.log_file}",
        ]
        if health:
            lineas.extend(
                [
                    "",
                    "RESPUESTA POR INTERNET",
                    f"Estado: {health.get('status', '')}",
                    f"Versión API: {health.get('api_version', '')}",
                    f"Motor: {health.get('database_engine', '')}",
                    f"Transporte: {health.get('transport', '')}",
                    f"Proveedor remoto: {health.get('remote_provider', '')}",
                    f"Dispositivos aprobados requeridos: {health.get('approved_devices_required', '')}",
                ]
            )
        if status.error:
            lineas.extend(["", "ERROR:", status.error])
        lineas.extend(
            [
                "",
                "USO DE ESTA ETAPA",
                "1. Inicie la API local PostgreSQL.",
                "2. Inicie el túnel de prueba y copie la URL HTTPS.",
                "3. Pruebe la URL desde otra red o una laptop piloto.",
                "4. Autorice el dispositivo desde Administración.",
                "",
                "ADVERTENCIA: esta modalidad gratuita se utiliza solo para la prueba piloto. "
                "No debe tratarse como infraestructura productiva permanente.",
            ]
        )
        return "\n".join(lineas)

    @staticmethod
    def _set_text(widget, text):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.configure(state="disabled")

    def _mostrar(self, texto):
        self._set_text(self.detalle, texto)

    def _mostrar_servidor(self, texto):
        self._set_text(self.detalle_servidor, texto)

    def _mostrar_remoto(self, texto):
        self._set_text(self.detalle_remoto, texto)

    def _actualizar(self):
        self._mostrar(self._texto_estado())
        self._actualizar_servidor_local()
        self._actualizar_acceso_remoto()
        if CentralSession.active():
            self._cargar_dispositivos(silencioso=True)

    def _probar(self):
        config = ConnectionConfigService.load()
        if config.is_local:
            return Mensaje.informacion(
                "El modo LOCAL no requiere API. Use la pestaña Servidor local para "
                "preparar una prueba central de solo lectura.",
                parent=self,
            )
        try:
            health = MaininApiClient(config).health()
            self._mostrar(self._texto_estado(health=health))
            Mensaje.exito("La API central respondió correctamente.", parent=self)
        except Exception as error:
            self._mostrar(self._texto_estado(error=str(error)))
            Mensaje.error(str(error), titulo="API no disponible", parent=self)

    def _configurar(self):
        dialogo = ConfiguracionConexionDialog(self)
        self.wait_window(dialogo)
        self._actualizar()
        if dialogo.changed:
            Mensaje.informacion(
                "La configuración fue guardada. Cierre la sesión y vuelva a abrir la "
                "aplicación para aplicar el nuevo modo sin mezclar fuentes de datos.",
                titulo="Reinicio requerido",
                parent=self,
            )

    def _set_botones_servidor(self, enabled):
        state = "normal" if enabled else "disabled"
        for boton in self.botones_servidor:
            try:
                boton.configure(state=state)
            except Exception:
                pass

    def _run_local_operation(self, label, operation, on_success=None):
        if self._operacion_local_en_curso:
            return
        self._operacion_local_en_curso = True
        self._set_botones_servidor(False)
        self._mostrar_servidor(f"{label}...\n\nEspere hasta que finalice la operación.")

        def worker():
            try:
                result = operation()
                error = None
            except Exception as exc:
                result = None
                error = exc

            def finish():
                self._operacion_local_en_curso = False
                self._set_botones_servidor(True)
                if error is not None:
                    self._actualizar_servidor_local()
                    Mensaje.error(str(error), titulo=label, parent=self)
                    return
                self._actualizar()
                if on_success is not None:
                    on_success(result)

            try:
                if self.winfo_exists():
                    self.after(0, finish)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def _preparar_base_prueba(self):
        def success(result):
            warnings = len((result or {}).get("migration", {}).get("warnings", []))
            Mensaje.exito(
                "La copia central de prueba fue preparada sin modificar la base operativa. "
                f"Advertencias de migración: {warnings}.",
                parent=self,
            )

        self._run_local_operation(
            "Preparando copia central de prueba",
            lambda: LocalServerManager.prepare_test_database(reset=True),
            success,
        )

    def _iniciar_servidor_local(self):
        self._run_local_operation(
            "Iniciando servidor local",
            LocalServerManager.start,
            lambda _result: Mensaje.exito(
                "Servidor local activo en http://127.0.0.1:8765.", parent=self
            ),
        )

    def _detener_servidor_local(self):
        self._run_local_operation(
            "Deteniendo servidor local",
            lambda: LocalServerManager.stop(force=True),
            lambda _result: Mensaje.exito("Servidor local detenido.", parent=self),
        )

    def _activar_prueba_local(self):
        status = LocalServerManager.status()
        if not status.health:
            return Mensaje.error(
                "El servidor local no está disponible. Prepare la base e inicie el servidor.",
                parent=self,
            )
        LocalServerManager.activate_test_mode()
        self._actualizar()
        Mensaje.informacion(
            "PRUEBA CENTRAL fue configurado. Cierre sesión y vuelva a ingresar con el "
            "mismo usuario y contraseña. Los catálogos centralizados serán de solo lectura.",
            titulo="Reinicio requerido",
            parent=self,
        )

    def _activar_escritura_local(self):
        status = LocalServerManager.status()
        health = status.health or {}
        if not status.running or not health:
            return Mensaje.error(
                "La API local no está disponible. Inicie el servidor antes de habilitar escrituras.",
                parent=self,
            )
        if str(status.database_backend).lower() != "postgresql":
            return Mensaje.error(
                "La escritura central solo puede activarse sobre PostgreSQL.",
                parent=self,
            )
        api_version = str(health.get("api_version") or "").strip()
        if not api_version_admite_escritura(api_version):
            return Mensaje.error(
                "La API debe estar actualizada a 3.0-alpha9 o una versión posterior "
                f"compatible antes de habilitar escrituras. Versión detectada: "
                f"{api_version or 'desconocida'}.",
                parent=self,
            )
        confirmar = Mensaje.confirmar(
            "Se activará ESCRITURA CENTRAL LOCAL.\n\n"
            "Desde el próximo inicio de sesión, las altas y modificaciones se registrarán "
            "únicamente en PostgreSQL. SQLite local no será modificado.\n\n"
            "Debe existir un respaldo PostgreSQL reciente. ¿Continuar?",
            titulo="Activar escritura central",
            parent=self,
        )
        if not confirmar:
            return
        try:
            LocalServerManager.activate_remote_mode()
        except Exception as error:
            return Mensaje.error(str(error), titulo="No se pudo activar", parent=self)
        self._actualizar()
        Mensaje.informacion(
            "ESCRITURA CENTRAL LOCAL fue configurada. Cierre sesión y vuelva a ingresar. "
            "El servidor validará que exista al menos un respaldo antes de aceptar cambios.",
            titulo="Reinicio requerido",
            parent=self,
        )

    def _volver_local(self):
        LocalServerManager.activate_local_mode()
        self._actualizar()
        Mensaje.informacion(
            "El modo LOCAL fue restaurado. Cierre sesión y vuelva a ingresar para aplicar el cambio.",
            titulo="Reinicio requerido",
            parent=self,
        )

    def _actualizar_servidor_local(self):
        try:
            self._mostrar_servidor(self._texto_servidor_local())
        except Exception as error:
            self._mostrar_servidor(f"No fue posible consultar el servidor local.\n\n{error}")

    def _set_botones_remotos(self, enabled):
        state = "normal" if enabled else "disabled"
        for boton in self.botones_remotos:
            try:
                boton.configure(state=state)
            except Exception:
                pass

    def _run_remote_operation(self, label, operation, on_success=None):
        if self._operacion_remota_en_curso:
            return
        self._operacion_remota_en_curso = True
        self._set_botones_remotos(False)
        self._mostrar_remoto(f"{label}...\n\nEspere hasta que finalice la operación.")

        def worker():
            try:
                result = operation()
                error = None
            except Exception as exc:
                result = None
                error = exc

            def finish():
                self._operacion_remota_en_curso = False
                self._set_botones_remotos(True)
                self._actualizar_acceso_remoto()
                self._actualizar_servidor_local()
                if error is not None:
                    Mensaje.error(str(error), titulo=label, parent=self)
                    return
                if on_success is not None:
                    on_success(result)

            try:
                if self.winfo_exists():
                    self.after(0, finish)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def _instalar_ngrok(self):
        self._run_remote_operation(
            "Instalando ngrok",
            NgrokAccessManager.install_ngrok,
            lambda path: Mensaje.exito(
                f"ngrok quedó disponible en:\n{path}", parent=self
            ),
        )

    def _iniciar_tunel_prueba(self):
        confirmar = Mensaje.confirmar(
            "Se publicará temporalmente la API mediante el dominio gratuito asignado por ngrok.\n\n"
            "PostgreSQL continuará restringido a localhost y se exigirá autorización "
            "de dispositivos. La URL no debe usarse como dirección productiva. ¿Continuar?",
            titulo="Iniciar túnel de prueba",
            parent=self,
        )
        if not confirmar:
            return

        def success(status):
            Mensaje.exito(
                "Túnel ngrok activo.\n\n"
                f"URL: {status.public_url}\n\n"
                "Pruebe primero desde otra red. Después puede usar el botón "
                "'Usar URL pública' para configurar este escritorio.", 
                parent=self,
            )

        self._run_remote_operation(
            "Iniciando túnel HTTPS temporal",
            NgrokAccessManager.start_tunnel,
            success,
        )

    def _detener_tunel_prueba(self):
        self._run_remote_operation(
            "Deteniendo túnel remoto",
            NgrokAccessManager.stop_tunnel,
            lambda _status: Mensaje.exito(
                "Túnel detenido. La API volvió a su protección local.", parent=self
            ),
        )

    def _usar_url_publica(self):
        try:
            url = NgrokAccessManager.configure_desktop_with_public_url()
        except Exception as error:
            return Mensaje.error(str(error), titulo="URL pública no disponible", parent=self)
        self._actualizar()
        Mensaje.informacion(
            f"El escritorio quedó configurado para {url}.\n\n"
            "Cierre la sesión y vuelva a abrir la aplicación para aplicar el cambio.",
            titulo="Reinicio requerido",
            parent=self,
        )

    def _usar_api_local(self):
        url = NgrokAccessManager.configure_desktop_with_local_api()
        self._actualizar()
        Mensaje.informacion(
            f"El escritorio volvió a {url}.\n\n"
            "Cierre la sesión y vuelva a abrir la aplicación para aplicar el cambio.",
            titulo="Reinicio requerido",
            parent=self,
        )

    def _actualizar_acceso_remoto(self):
        try:
            self._mostrar_remoto(self._texto_acceso_remoto())
        except Exception as error:
            self._mostrar_remoto(f"No fue posible consultar el acceso remoto.\n\n{error}")

    def _seleccionar_dispositivo(self, _event=None):
        seleccion = self.tabla_dispositivos.selection()
        self.dispositivo_seleccionado = seleccion[0] if seleccion else ""

    def _cargar_dispositivos(self, silencioso=False):
        for item in self.tabla_dispositivos.get_children():
            self.tabla_dispositivos.delete(item)
        self.dispositivo_seleccionado = ""
        try:
            if not CentralSession.active():
                raise ValueError("Debe iniciar sesión mediante la API central.")
            for row in CentralSession.client().list_devices():
                code = str(row.get("device_code") or "")
                self.tabla_dispositivos.insert(
                    "",
                    "end",
                    iid=code,
                    values=(
                        code,
                        row.get("name") or "",
                        row.get("status") or "",
                        row.get("operating_system") or "",
                        row.get("app_version") or "",
                        str(row.get("last_seen_at") or "").replace("T", " "),
                    ),
                )
        except Exception as error:
            if not silencioso:
                Mensaje.error(
                    "No fue posible consultar dispositivos. La operación requiere una "
                    f"sesión central con permisos administrativos.\n\n{error}",
                    parent=self,
                )

    def _cambiar_estado_dispositivo(self, estado):
        if not self.dispositivo_seleccionado:
            return Mensaje.seleccion_requerida("dispositivo", parent=self)
        try:
            CentralSession.client().update_device_status(
                self.dispositivo_seleccionado,
                estado,
            )
            self._cargar_dispositivos()
            Mensaje.exito(
                f"Dispositivo actualizado a {estado}.",
                parent=self,
            )
        except Exception as error:
            Mensaje.error(str(error), titulo="Dispositivo no actualizado", parent=self)
