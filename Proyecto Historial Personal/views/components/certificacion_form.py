import customtkinter as ctk
from tkinter import messagebox

from assets.colores import FONDO_GENERAL, FONDO_PANEL, GRIS_BORDE, AZUL_PRINCIPAL
from assets.estilos import FUENTE_TITULO_VISTA, FUENTE_TEXTO, PADDING_GENERAL, RADIO_PANEL


class CertificacionForm(ctk.CTkToplevel):
    def __init__(self, master, controlador, al_guardar, registro=None):
        super().__init__(master)
        self.controlador = controlador
        self.al_guardar = al_guardar
        self.registro = registro
        self.colaboradores = controlador.colaboradores()
        self.tipos = controlador.tipos(True)
        self.colaborador_por_texto = {
            f"{fila[1]} - {fila[2]}": fila[0] for fila in self.colaboradores
        }
        self.tipo_por_texto = {
            f"{fila[1]} - {fila[2]}": fila[0] for fila in self.tipos
        }
        self.title("Editar certificación" if registro else "Nueva certificación")
        self.geometry("760x760")
        self.minsize(700, 650)
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._crear()
        if registro:
            self._cargar()

    def _crear(self):
        cab = ctk.CTkFrame(self, fg_color=AZUL_PRINCIPAL, corner_radius=0)
        cab.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(cab, text=self.title(), font=FUENTE_TITULO_VISTA, text_color="white").pack(padx=20, pady=16, anchor="w")

        self.panel = ctk.CTkScrollableFrame(self, fg_color=FONDO_PANEL, border_width=1,
                                             border_color=GRIS_BORDE, corner_radius=RADIO_PANEL)
        self.panel.grid(row=1, column=0, sticky="nsew", padx=PADDING_GENERAL, pady=PADDING_GENERAL)
        self.panel.grid_columnconfigure(0, weight=1)

        self.var_colaborador = ctk.StringVar(value=next(iter(self.colaborador_por_texto), "SIN COLABORADORES"))
        self.var_tipo = ctk.StringVar(value=next(iter(self.tipo_por_texto), "SIN CERTIFICACIONES"))
        self.var_nivel = ctk.StringVar()
        self.var_codigo = ctk.StringVar()
        self.var_entidad = ctk.StringVar()
        self.var_emision = ctk.StringVar()
        self.var_vencimiento = ctk.StringVar()
        self.var_estado = ctk.StringVar(value="ACTIVO")

        fila = 0
        fila = self._combo(fila, "Colaborador", self.var_colaborador, list(self.colaborador_por_texto) or ["SIN COLABORADORES"])
        fila = self._combo(fila, "Tipo de certificación", self.var_tipo, list(self.tipo_por_texto) or ["SIN CERTIFICACIONES"])
        fila = self._entry(fila, "Nivel / posición", self.var_nivel, "Ejemplo: 3G, 4G, 6G, MT")
        fila = self._entry(fila, "Código del certificado", self.var_codigo, "Número o código emitido")
        fila = self._entry(fila, "Entidad emisora", self.var_entidad, "Entidad certificadora")
        fila = self._entry(fila, "Fecha de emisión", self.var_emision, "DD-MM-AAAA")
        fila = self._entry(fila, "Fecha de vencimiento", self.var_vencimiento, "DD-MM-AAAA; vacío si no aplica")
        fila = self._combo(fila, "Estado del registro", self.var_estado, ["ACTIVO", "INACTIVO"])

        ctk.CTkLabel(self.panel, text="Observaciones", font=FUENTE_TEXTO, anchor="w").grid(row=fila, column=0, sticky="ew", padx=15, pady=(12,4))
        self.txt_observaciones = ctk.CTkTextbox(self.panel, height=100)
        self.txt_observaciones.grid(row=fila+1, column=0, sticky="ew", padx=15)

        pie = ctk.CTkFrame(self, fg_color=FONDO_PANEL, corner_radius=0)
        pie.grid(row=2, column=0, sticky="ew")
        pie.grid_columnconfigure((0,1), weight=1)
        ctk.CTkButton(pie, text="Cancelar", command=self.destroy, fg_color="#607D8B").grid(row=0,column=0,padx=(20,8),pady=14,sticky="e")
        ctk.CTkButton(pie, text="Guardar", command=self._guardar).grid(row=0,column=1,padx=(8,20),pady=14,sticky="w")

    def _entry(self, fila, texto, variable, placeholder):
        ctk.CTkLabel(self.panel, text=texto, font=FUENTE_TEXTO, anchor="w").grid(row=fila,column=0,sticky="ew",padx=15,pady=(12,4))
        ctk.CTkEntry(self.panel, textvariable=variable, placeholder_text=placeholder, height=38).grid(row=fila+1,column=0,sticky="ew",padx=15)
        return fila + 2

    def _combo(self, fila, texto, variable, valores):
        ctk.CTkLabel(self.panel, text=texto, font=FUENTE_TEXTO, anchor="w").grid(row=fila,column=0,sticky="ew",padx=15,pady=(12,4))
        ctk.CTkOptionMenu(self.panel, variable=variable, values=valores, height=38).grid(row=fila+1,column=0,sticky="ew",padx=15)
        return fila + 2

    def _cargar(self):
        _, id_colaborador, id_tipo, nivel, codigo, entidad, emision, vencimiento, observaciones, estado = self.registro
        for texto, identificador in self.colaborador_por_texto.items():
            if identificador == id_colaborador:
                self.var_colaborador.set(texto)
                break
        for texto, identificador in self.tipo_por_texto.items():
            if identificador == id_tipo:
                self.var_tipo.set(texto)
                break
        self.var_nivel.set(nivel or "")
        self.var_codigo.set(codigo or "")
        self.var_entidad.set(entidad or "")
        self.var_emision.set(self.controlador.modelo.fecha_visible(emision))
        self.var_vencimiento.set(self.controlador.modelo.fecha_visible(vencimiento))
        self.var_estado.set(estado or "ACTIVO")
        self.txt_observaciones.insert("1.0", observaciones or "")

    def _guardar(self):
        try:
            id_colaborador = self.colaborador_por_texto.get(self.var_colaborador.get())
            id_tipo = self.tipo_por_texto.get(self.var_tipo.get())
            datos = (
                id_colaborador, id_tipo, self.var_nivel.get(), self.var_codigo.get(),
                self.var_entidad.get(), self.var_emision.get(), self.var_vencimiento.get(),
                self.txt_observaciones.get("1.0", "end").strip(),
            )
            if self.registro:
                self.controlador.actualizar(self.registro[0], *datos, self.var_estado.get())
            else:
                self.controlador.registrar(*datos)
            self.al_guardar()
            self.destroy()
        except Exception as error:
            messagebox.showerror("No fue posible guardar", str(error), parent=self)


class TipoCertificacionForm(ctk.CTkToplevel):
    def __init__(self, master, controlador, al_guardar, registro=None):
        super().__init__(master)
        self.controlador = controlador
        self.al_guardar = al_guardar
        self.registro = registro
        self.title("Editar tipo" if registro else "Nuevo tipo de certificación")
        self.geometry("660x610")
        self.configure(fg_color=FONDO_GENERAL)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._crear()
        if registro:
            self._cargar()

    def _crear(self):
        cab = ctk.CTkFrame(self, fg_color=AZUL_PRINCIPAL, corner_radius=0)
        cab.grid(row=0,column=0,sticky="ew")
        ctk.CTkLabel(cab,text=self.title(),font=FUENTE_TITULO_VISTA,text_color="white").pack(padx=20,pady=16,anchor="w")
        panel = ctk.CTkScrollableFrame(self,fg_color=FONDO_PANEL,border_width=1,border_color=GRIS_BORDE)
        panel.grid(row=1,column=0,sticky="nsew",padx=18,pady=18)
        panel.grid_columnconfigure(0,weight=1)
        self.var_codigo=ctk.StringVar(); self.var_nombre=ctk.StringVar(); self.var_categoria=ctk.StringVar(value="SOLDADURA")
        self.var_vigencia=ctk.StringVar(value="SI"); self.var_estado=ctk.StringVar(value="ACTIVO")
        campos=[("Código",self.var_codigo),("Nombre",self.var_nombre)]
        fila=0
        for texto,var in campos:
            ctk.CTkLabel(panel,text=texto,anchor="w").grid(row=fila,column=0,sticky="ew",padx=15,pady=(12,4))
            ctk.CTkEntry(panel,textvariable=var,height=38).grid(row=fila+1,column=0,sticky="ew",padx=15)
            fila+=2
        for texto,var,valores in [
            ("Categoría",self.var_categoria,list(self.controlador.modelo.CATEGORIAS)),
            ("¿Requiere fecha de vencimiento?",self.var_vigencia,["SI","NO"]),
            ("Estado",self.var_estado,["ACTIVO","INACTIVO"]),
        ]:
            ctk.CTkLabel(panel,text=texto,anchor="w").grid(row=fila,column=0,sticky="ew",padx=15,pady=(12,4))
            ctk.CTkOptionMenu(panel,variable=var,values=valores,height=38).grid(row=fila+1,column=0,sticky="ew",padx=15)
            fila+=2
        ctk.CTkLabel(panel,text="Descripción",anchor="w").grid(row=fila,column=0,sticky="ew",padx=15,pady=(12,4))
        self.txt=ctk.CTkTextbox(panel,height=100); self.txt.grid(row=fila+1,column=0,sticky="ew",padx=15)
        pie=ctk.CTkFrame(self,fg_color=FONDO_PANEL,corner_radius=0); pie.grid(row=2,column=0,sticky="ew")
        pie.grid_columnconfigure((0,1),weight=1)
        ctk.CTkButton(pie,text="Cancelar",command=self.destroy,fg_color="#607D8B").grid(row=0,column=0,padx=(20,8),pady=14,sticky="e")
        ctk.CTkButton(pie,text="Guardar",command=self._guardar).grid(row=0,column=1,padx=(8,20),pady=14,sticky="w")

    def _cargar(self):
        _, codigo, nombre, categoria, vigencia, descripcion, estado = self.registro
        self.var_codigo.set(codigo); self.var_nombre.set(nombre); self.var_categoria.set(categoria)
        self.var_vigencia.set("SI" if vigencia else "NO"); self.var_estado.set(estado)
        self.txt.insert("1.0",descripcion or "")

    def _guardar(self):
        try:
            datos=(self.var_codigo.get(),self.var_nombre.get(),self.var_categoria.get(),
                   self.var_vigencia.get()=="SI",self.txt.get("1.0","end").strip(),self.var_estado.get())
            if self.registro:
                self.controlador.actualizar_tipo(self.registro[0],*datos)
            else:
                self.controlador.registrar_tipo(*datos)
            self.al_guardar(); self.destroy()
        except Exception as error:
            messagebox.showerror("No fue posible guardar",str(error),parent=self)
