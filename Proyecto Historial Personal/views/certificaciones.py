import customtkinter as ctk
from tkinter import ttk, messagebox

from assets.colores import AZUL_PRINCIPAL, AZUL_SECUNDARIO, BLANCO, FONDO_GENERAL, FONDO_PANEL, GRIS_TEXTO, ROJO_ALERTA
from assets.estilos import FUENTE_TITULO_VISTA, FUENTE_SUBTITULO, FUENTE_TEXTO, PADDING_GENERAL, RADIO_PANEL
from controllers.certificaciones import ControllerCertificaciones
from reports.certificaciones_excel import exportar_certificaciones
from views.components.certificacion_form import CertificacionForm, TipoCertificacionForm


class CertificacionesView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=FONDO_GENERAL, corner_radius=0)
        self.controlador = ControllerCertificaciones()
        self.id_seleccionado = None
        self.tipo_seleccionado = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self._estilo()
        self._crear_encabezado()
        self._crear_kpis()
        self._crear_filtros()
        self._crear_tabs()
        self.refrescar()

    def _estilo(self):
        s=ttk.Style()
        try: s.theme_use("clam")
        except Exception: pass
        s.configure("Cert.Treeview",background=BLANCO,foreground="#263238",fieldbackground=BLANCO,rowheight=32,font=("Arial",10))
        s.configure("Cert.Treeview.Heading",background=AZUL_PRINCIPAL,foreground=BLANCO,font=("Arial",10,"bold"))
        s.map("Cert.Treeview",background=[("selected",AZUL_SECUNDARIO)],foreground=[("selected",BLANCO)])

    def _crear_encabezado(self):
        f=ctk.CTkFrame(self,fg_color="transparent"); f.grid(row=0,column=0,sticky="ew",padx=PADDING_GENERAL,pady=(18,8)); f.grid_columnconfigure(0,weight=1)
        ctk.CTkLabel(f,text="Certificaciones Técnicas y Vigencias",font=FUENTE_TITULO_VISTA,anchor="w").grid(row=0,column=0,sticky="ew")
        ctk.CTkLabel(f,text="Controla homologaciones, licencias y certificaciones del personal sin confundirlas con el cargo.",font=FUENTE_SUBTITULO,text_color=GRIS_TEXTO,anchor="w").grid(row=1,column=0,sticky="ew",pady=(4,0))
        ctk.CTkButton(f,text="Exportar Excel",command=self.exportar,width=140).grid(row=0,column=1,rowspan=2,padx=(12,0))

    def _crear_kpis(self):
        self.kpi_frame=ctk.CTkFrame(self,fg_color="transparent"); self.kpi_frame.grid(row=1,column=0,sticky="ew",padx=PADDING_GENERAL,pady=(0,10))
        for i in range(5): self.kpi_frame.grid_columnconfigure(i,weight=1)
        self.kpis={}
        for i,(clave,titulo) in enumerate([("TOTAL","Total"),("VIGENTE","Vigentes"),("POR VENCER","Por vencer"),("VENCIDA","Vencidas"),("SIN VIGENCIA","Sin vigencia")]):
            t=ctk.CTkFrame(self.kpi_frame,fg_color=FONDO_PANEL,corner_radius=RADIO_PANEL,border_width=1,border_color="#D9E1E7")
            t.grid(row=0,column=i,sticky="ew",padx=(0 if i==0 else 5,0 if i==4 else 5))
            ctk.CTkLabel(t,text=titulo,text_color=GRIS_TEXTO,font=FUENTE_TEXTO).pack(pady=(12,2))
            lbl=ctk.CTkLabel(t,text="0",font=("Arial",26,"bold")); lbl.pack(pady=(0,12)); self.kpis[clave]=lbl

    def _crear_filtros(self):
        f=ctk.CTkFrame(self,fg_color=FONDO_PANEL,corner_radius=RADIO_PANEL); f.grid(row=2,column=0,sticky="ew",padx=PADDING_GENERAL,pady=(0,10)); f.grid_columnconfigure(0,weight=1)
        self.var_buscar=ctk.StringVar(); self.var_estado=ctk.StringVar(value="TODOS"); self.var_categoria=ctk.StringVar(value="TODAS")
        ctk.CTkEntry(f,textvariable=self.var_buscar,placeholder_text="Buscar por DNI, colaborador, certificación o código...",height=38).grid(row=0,column=0,sticky="ew",padx=12,pady=12)
        ctk.CTkOptionMenu(f,variable=self.var_estado,values=["TODOS","VIGENTE","POR VENCER","VENCIDA","SIN VIGENCIA","INACTIVA"],width=150).grid(row=0,column=1,padx=(0,8),pady=12)
        ctk.CTkOptionMenu(f,variable=self.var_categoria,values=["TODAS"]+list(self.controlador.modelo.CATEGORIAS),width=170).grid(row=0,column=2,padx=(0,8),pady=12)
        ctk.CTkButton(f,text="Filtrar",command=self.refrescar,width=100).grid(row=0,column=3,padx=(0,12),pady=12)

    def _crear_tabs(self):
        self.tabs=ctk.CTkTabview(self); self.tabs.grid(row=3,column=0,sticky="nsew",padx=PADDING_GENERAL,pady=(0,PADDING_GENERAL))
        self.tab_personal=self.tabs.add("Certificaciones del personal"); self.tab_catalogo=self.tabs.add("Catálogo")
        for tab in (self.tab_personal,self.tab_catalogo): tab.grid_columnconfigure(0,weight=1); tab.grid_rowconfigure(1,weight=1)
        self._tab_personal(); self._tab_catalogo()

    def _tab_personal(self):
        b=ctk.CTkFrame(self.tab_personal,fg_color="transparent"); b.grid(row=0,column=0,sticky="ew",pady=(8,6)); b.grid_columnconfigure(0,weight=1)
        ctk.CTkButton(b,text="Nueva certificación",command=self.nueva,width=150).grid(row=0,column=1,padx=4)
        ctk.CTkButton(b,text="Editar",command=self.editar,width=90).grid(row=0,column=2,padx=4)
        ctk.CTkButton(b,text="Desactivar",command=self.desactivar,width=100,fg_color=ROJO_ALERTA).grid(row=0,column=3,padx=4)
        cols=("id","dni","colaborador","codigo","certificacion","categoria","nivel","certificado","entidad","emision","vencimiento","estado")
        self.tabla=ttk.Treeview(self.tab_personal,columns=cols,show="headings",style="Cert.Treeview",selectmode="browse")
        titulos={"id":"ID","dni":"DNI","colaborador":"Colaborador","codigo":"Código","certificacion":"Certificación","categoria":"Categoría","nivel":"Nivel","certificado":"N.° certificado","entidad":"Entidad","emision":"Emisión","vencimiento":"Vencimiento","estado":"Estado"}
        anchos={"id":55,"dni":90,"colaborador":240,"codigo":100,"certificacion":220,"categoria":120,"nivel":80,"certificado":140,"entidad":170,"emision":100,"vencimiento":110,"estado":100}
        for c in cols: self.tabla.heading(c,text=titulos[c]); self.tabla.column(c,width=anchos[c],anchor="w")
        self.tabla.column("id",stretch=False); self.tabla.bind("<<TreeviewSelect>>",self._seleccionar)
        sy=ttk.Scrollbar(self.tab_personal,orient="vertical",command=self.tabla.yview); sx=ttk.Scrollbar(self.tab_personal,orient="horizontal",command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=sy.set,xscrollcommand=sx.set); self.tabla.grid(row=1,column=0,sticky="nsew"); sy.grid(row=1,column=1,sticky="ns"); sx.grid(row=2,column=0,sticky="ew")

    def _tab_catalogo(self):
        b=ctk.CTkFrame(self.tab_catalogo,fg_color="transparent"); b.grid(row=0,column=0,sticky="ew",pady=(8,6)); b.grid_columnconfigure(0,weight=1)
        ctk.CTkButton(b,text="Nuevo tipo",command=self.nuevo_tipo,width=120).grid(row=0,column=1,padx=4)
        ctk.CTkButton(b,text="Editar tipo",command=self.editar_tipo,width=120).grid(row=0,column=2,padx=4)
        cols=("id","codigo","nombre","categoria","vigencia","descripcion","estado")
        self.tabla_tipos=ttk.Treeview(self.tab_catalogo,columns=cols,show="headings",style="Cert.Treeview",selectmode="browse")
        datos=[("id","ID",55),("codigo","Código",120),("nombre","Nombre",260),("categoria","Categoría",150),("vigencia","Requiere vigencia",130),("descripcion","Descripción",320),("estado","Estado",100)]
        for c,t,a in datos: self.tabla_tipos.heading(c,text=t); self.tabla_tipos.column(c,width=a,anchor="w")
        self.tabla_tipos.column("id",stretch=False); self.tabla_tipos.bind("<<TreeviewSelect>>",self._seleccionar_tipo)
        sy=ttk.Scrollbar(self.tab_catalogo,orient="vertical",command=self.tabla_tipos.yview); sx=ttk.Scrollbar(self.tab_catalogo,orient="horizontal",command=self.tabla_tipos.xview)
        self.tabla_tipos.configure(yscrollcommand=sy.set,xscrollcommand=sx.set); self.tabla_tipos.grid(row=1,column=0,sticky="nsew"); sy.grid(row=1,column=1,sticky="ns"); sx.grid(row=2,column=0,sticky="ew")

    def refrescar(self):
        try:
            filas=self.controlador.listar(self.var_buscar.get(),self.var_estado.get(),self.var_categoria.get())
            self.filas=filas
            for item in self.tabla.get_children(): self.tabla.delete(item)
            for f in filas: self.tabla.insert("", "end", values=f[:12])
            for item in self.tabla_tipos.get_children(): self.tabla_tipos.delete(item)
            for f in self.controlador.tipos(): self.tabla_tipos.insert("","end",values=(f[0],f[1],f[2],f[3],"SI" if f[4] else "NO",f[5],f[6]))
            for k,v in self.controlador.indicadores().items():
                if k in self.kpis: self.kpis[k].configure(text=str(v))
        except Exception as error: messagebox.showerror("Error",str(error),parent=self)

    def _seleccionar(self,event=None):
        s=self.tabla.selection(); self.id_seleccionado=int(self.tabla.item(s[0],"values")[0]) if s else None
    def _seleccionar_tipo(self,event=None):
        s=self.tabla_tipos.selection(); self.tipo_seleccionado=int(self.tabla_tipos.item(s[0],"values")[0]) if s else None
    def nueva(self): CertificacionForm(self,self.controlador,self.refrescar)
    def editar(self):
        if not self.id_seleccionado: return messagebox.showwarning("Selección","Seleccione una certificación.",parent=self)
        CertificacionForm(self,self.controlador,self.refrescar,self.controlador.obtener(self.id_seleccionado))
    def desactivar(self):
        if not self.id_seleccionado: return messagebox.showwarning("Selección","Seleccione una certificación.",parent=self)
        if messagebox.askyesno("Confirmar","¿Desactivar la certificación seleccionada?",parent=self): self.controlador.desactivar(self.id_seleccionado); self.refrescar()
    def nuevo_tipo(self): TipoCertificacionForm(self,self.controlador,self.refrescar)
    def editar_tipo(self):
        if not self.tipo_seleccionado: return messagebox.showwarning("Selección","Seleccione un tipo de certificación.",parent=self)
        TipoCertificacionForm(self,self.controlador,self.refrescar,self.controlador.obtener_tipo(self.tipo_seleccionado))
    def exportar(self):
        try:
            ruta=exportar_certificaciones(getattr(self,"filas",[])); messagebox.showinfo("Exportación",f"Archivo generado:\n{ruta}",parent=self)
        except Exception as error: messagebox.showerror("Error",str(error),parent=self)
