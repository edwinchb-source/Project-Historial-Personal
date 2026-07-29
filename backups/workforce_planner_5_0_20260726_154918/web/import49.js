let import49Analysis=null;

function import49Template(type){
  const link=document.createElement("a");
  link.href=type==="COLABORADORES"?"/web/plantilla_colaboradores.xlsx":"/web/plantilla_experiencias.xlsx";
  link.download=type==="COLABORADORES"?"Plantilla_Colaboradores_Workforce_Planner.xlsx":"Plantilla_Experiencias_Workforce_Planner.xlsx";
  link.click();
}

function import49Base64(file){
  return new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onload=()=>resolve(String(reader.result).split(",")[1]||"");
    reader.onerror=()=>reject(new Error("No se pudo leer el archivo seleccionado."));
    reader.readAsDataURL(file);
  });
}

async function renderImport49(){
  $("#pageTitle").textContent="Importación masiva";
  import49Analysis=null;
  $("#content").innerHTML=`<div class="hero"><h3>Carga controlada desde Excel</h3><p>Analiza el archivo antes de registrar. La importación se confirma en una sola transacción: si una fila válida genera conflicto, el lote completo se cancela.</p></div>
    <section class="planner-card">
      <div class="form-grid">
        <label>Tipo de información<select id="i49type"><option value="COLABORADORES">Colaboradores</option><option value="EXPERIENCIAS">Experiencias</option></select></label>
        <label class="wide">Archivo Excel .xlsx<input id="i49file" type="file" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"></label>
        <label><span>Tratamiento de duplicados</span><select id="i49update"><option value="false">Omitir colaboradores existentes</option><option value="true">Actualizar colaboradores existentes</option></select></label>
      </div>
      <div class="form-actions"><button id="i49template" class="secondary" type="button">Descargar guía de columnas</button><button id="i49analyze" class="primary" type="button">Analizar Excel</button></div>
    </section><div id="i49results"></div>`;
  $("#i49template").onclick=()=>import49Template($("#i49type").value);
  $("#i49analyze").onclick=analyzeImport49;
}

async function analyzeImport49(){
  const file=$("#i49file").files[0];
  if(!file){toast("Selecciona un archivo .xlsx.",true);return}
  if(!file.name.toLowerCase().endsWith(".xlsx")){toast("El archivo debe tener extensión .xlsx.",true);return}
  const host=$("#i49results");host.innerHTML='<div class="loading">Analizando filas y referencias…</div>';
  try{
    const payload={import_type:$("#i49type").value,file_name:file.name,file_base64:await import49Base64(file),update_existing:$("#i49update").value==="true"};
    import49Analysis=await request("/api/v1/imports/preview",{method:"POST",body:JSON.stringify(payload)});
    const rows=import49Analysis.rows.slice(0,250).map(row=>({
      fila:row.numero_fila,accion:row.accion,estado:row.valido?"VÁLIDA":"OBSERVADA",
      referencia:row.datos.dni||"",detalle:row.errores.join("; ")||"Lista para importar"
    }));
    host.innerHTML=`<div class="summary-strip"><div class="summary-item"><strong>${import49Analysis.total_rows}</strong><span>filas analizadas</span></div><div class="summary-item"><strong>${import49Analysis.valid_rows}</strong><span>válidas</span></div><div class="summary-item"><strong>${import49Analysis.invalid_rows}</strong><span>observadas</span></div><div class="summary-item"><strong>${import49Analysis.omitted_rows}</strong><span>omitidas</span></div></div>
      ${import49Analysis.invalid_rows?'<div class="planner-alert">Corrige las filas observadas en el Excel y vuelve a analizar. Solo se enviarán las filas marcadas como válidas.</div>':""}
      <div class="table-card">${table(rows,[["fila","Fila"],["accion","Acción"],["estado","Estado"],["referencia","DNI"],["detalle","Detalle"]])}</div>
      ${import49Analysis.total_rows>250?'<p class="muted">La vista previa muestra las primeras 250 filas; el análisis considera el archivo completo.</p>':""}
      <div class="form-actions"><button id="i49commit" class="primary" ${import49Analysis.valid_rows?"":"disabled"}>Importar ${import49Analysis.valid_rows} filas válidas</button></div>`;
    if($("#i49commit"))$("#i49commit").onclick=commitImport49;
  }catch(err){host.innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}

async function commitImport49(){
  if(!import49Analysis||!import49Analysis.valid_rows)return;
  const button=$("#i49commit");button.disabled=true;button.textContent="Importando…";
  try{
    const operationId=`WEB49-${Date.now()}-${crypto.randomUUID().slice(0,12)}`;
    const result=await request("/api/v1/imports/batch",{method:"POST",body:JSON.stringify({
      operation_id:operationId,import_type:import49Analysis.import_type,
      update_existing:$("#i49update").value==="true",total_rows:import49Analysis.total_rows,
      rows:import49Analysis.rows.map(row=>({numero_fila:row.numero_fila,accion:row.accion,valido:row.valido,datos:row.datos}))
    })});
    $("#i49results").innerHTML=`<div class="hero"><h3>Importación completada</h3><p>Operación ${escapeHtml(result.operation_id)} confirmada en PostgreSQL.</p></div>
      <div class="summary-strip"><div class="summary-item"><strong>${result.inserted}</strong><span>insertados</span></div><div class="summary-item"><strong>${result.updated}</strong><span>actualizados</span></div><div class="summary-item"><strong>${result.omitted}</strong><span>omitidos</span></div><div class="summary-item"><strong>${result.transaction}</strong><span>transacción</span></div></div>`;
    toast("Importación masiva completada.");
  }catch(err){toast(err.message,true);button.disabled=false;button.textContent="Reintentar importación"}
}
