const options48=(rows,id,label,value="")=>rows.map(r=>`<option value="${r[id]}" ${String(r[id])===String(value)?"selected":""}>${escapeHtml(r[label]||r.full_name||"")}</option>`).join("");

async function renderEnablements48(){
  $("#pageTitle").textContent="Habilitaciones";
  $("#content").innerHTML='<div class="loading">Consultando documentación…</div>';
  try{
    const rows=await request("/api/v1/enablements");
    $("#content").innerHTML=`<div class="hero"><h3>Documentación habilitante</h3><p>Controla EMO, SCTR, inducciones, licencias y autorizaciones sin confundir vigencia documental con experiencia técnica.</p></div>
      <div class="toolbar">${isAdmin()?'<button id="newEnablement48" class="primary">Nuevo documento</button>':""}<button id="refreshEnablement48" class="secondary">Actualizar</button></div>
      <div class="table-card">${table(rows,[["dni","DNI"],["collaborator","Colaborador"],["enablement_type","Tipo"],["unit","Unidad"],["document_number","Documento"],["issue_date","Emisión"],["expiry_date","Vencimiento"],["status","Estado"]],isAdmin()?r=>`<button class="secondary compact" data-edit-enable48="${r.id_enablement}">Editar</button>`:null)}</div>`;
    if($("#newEnablement48"))$("#newEnablement48").onclick=()=>openEnablement48();
    $("#refreshEnablement48").onclick=renderEnablements48;
    document.querySelectorAll("[data-edit-enable48]").forEach(b=>b.onclick=()=>openEnablement48(Number(b.dataset.editEnable48),rows.find(r=>r.id_enablement===Number(b.dataset.editEnable48))));
  }catch(err){$("#content").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}

async function openEnablement48(id=null,row={}){
  try{
    const snap=await loadSnapshot(),units=snap.units||[];
    openModal(id?"Editar habilitación":"Nueva habilitación",`
      <div class="form-grid">
      <label>Colaborador<select name="id_collaborator" required><option value="">Seleccione</option>${options48(snap.collaborators||[],"id_collaborator","full_name",row.id_collaborator)}</select></label>
      <label>Tipo<select name="enablement_type" required>${["EMO","SCTR","INDUCCION","LICENCIA","AUTORIZACION"].map(v=>`<option ${v===row.enablement_type?"selected":""}>${v}</option>`).join("")}</select></label>
      <label>Unidad minera<select name="id_unit"><option value="">No aplica</option>${options48(units,"id_unit","name",row.id_unit)}</select></label>
      ${inputField("document_number","Número / código","text",row.document_number||"")}
      ${inputField("issue_date","Fecha de emisión","date",row.issue_date||"")}
      ${inputField("expiry_date","Fecha de vencimiento","date",row.expiry_date||"")}
      ${statusField(row.status||"ACTIVO")}
      ${textareaField("observations","Observaciones",row.observations||"")}
      </div><div class="form-actions"><button type="button" class="secondary" data-close-modal>Cancelar</button><button class="primary" type="submit">Guardar</button></div>`,
      async form=>{
        const data=Object.fromEntries(new FormData(form));data.id_collaborator=Number(data.id_collaborator);data.id_unit=data.id_unit?Number(data.id_unit):null;
        await request(id?`/api/v1/enablements/${id}`:"/api/v1/enablements",{method:id?"PUT":"POST",body:JSON.stringify(data)});
        closeModal();toast("Habilitación guardada.");renderEnablements48();
      });
  }catch(err){toast(err.message,true)}
}

async function renderAvailability48(){
  $("#pageTitle").textContent="Disponibilidad";
  $("#content").innerHTML='<div class="loading">Consultando periodos…</div>';
  try{
    const rows=await request("/api/v1/availability");
    $("#content").innerHTML=`<div class="hero"><h3>Disponibilidad operativa</h3><p>Registra disponibilidad, descanso, indisponibilidad y bloqueos con fecha cierta.</p></div>
      <div class="toolbar">${isAdmin()?'<button id="newAvailability48" class="primary">Nuevo periodo</button>':""}<button id="refreshAvailability48" class="secondary">Actualizar</button></div>
      <div class="table-card">${table(rows,[["dni","DNI"],["collaborator","Colaborador"],["availability_type","Condición"],["start_date","Inicio"],["end_date","Fin"],["work_regime","Régimen"],["reason","Motivo"],["status","Estado"]],isAdmin()?r=>`<button class="secondary compact" data-edit-avail48="${r.id_availability}">Editar</button>`:null)}</div>`;
    if($("#newAvailability48"))$("#newAvailability48").onclick=()=>openAvailability48();
    $("#refreshAvailability48").onclick=renderAvailability48;
    document.querySelectorAll("[data-edit-avail48]").forEach(b=>b.onclick=()=>openAvailability48(Number(b.dataset.editAvail48),rows.find(r=>r.id_availability===Number(b.dataset.editAvail48))));
  }catch(err){$("#content").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}

async function openAvailability48(id=null,row={}){
  try{
    const snap=await loadSnapshot();
    openModal(id?"Editar periodo":"Nuevo periodo",`<div class="form-grid">
      <label>Colaborador<select name="id_collaborator" required><option value="">Seleccione</option>${options48(snap.collaborators||[],"id_collaborator","full_name",row.id_collaborator)}</select></label>
      <label>Condición<select name="availability_type" required>${["DISPONIBLE","DESCANSO","NO DISPONIBLE","BLOQUEO"].map(v=>`<option ${v===row.availability_type?"selected":""}>${v}</option>`).join("")}</select></label>
      ${inputField("start_date","Fecha de inicio","date",row.start_date||"",true)}
      ${inputField("end_date","Fecha final","date",row.end_date||"",true)}
      ${inputField("work_regime","Régimen","text",row.work_regime||"14x7")}
      ${statusField(row.status||"ACTIVO")}
      ${textareaField("reason","Motivo / sustento",row.reason||"")}
      </div><div class="form-actions"><button type="button" class="secondary" data-close-modal>Cancelar</button><button class="primary" type="submit">Guardar</button></div>`,
      async form=>{
        const data=Object.fromEntries(new FormData(form));data.id_collaborator=Number(data.id_collaborator);
        await request(id?`/api/v1/availability/${id}`:"/api/v1/availability",{method:id?"PUT":"POST",body:JSON.stringify(data)});
        closeModal();toast("Periodo guardado.");renderAvailability48();
      });
  }catch(err){toast(err.message,true)}
}

async function validatePlanEnablement48(){
  if(!planner.assignments.length){toast("El plan todavía no tiene personas asignadas.",true);return}
  const unique=new Map();
  for(const a of planner.assignments){
    const key=`${a.id_collaborator}|${a.activity.start}|${a.activity.end}|${a.activity.unitId||""}`;
    if(!unique.has(key))unique.set(key,a);
  }
  const results=[];
  for(const a of unique.values()){
    const unit=a.activity.unitId?`&unit_id=${encodeURIComponent(a.activity.unitId)}`:"";
    try{
      const r=await request(`/api/v1/eligibility/${a.id_collaborator}?start_date=${encodeURIComponent(a.activity.start)}&end_date=${encodeURIComponent(a.activity.end)}${unit}`);
      results.push({...r,activity:a.activity.name});
    }catch(err){results.push({dni:a.dni,collaborator:a.full_name,activity:a.activity.name,classification:"ERROR",warnings:[err.message],blocking_reasons:[]})}
  }
  planner.enablementResults=results;
  const css=r=>r.classification.includes("HABILITADO")?"badge":r.classification.includes("OBSERVACIONES")?"warning-badge":"expired-badge";
  openModal("Validación de habilitación",`<div class="table-card">${table(results,[["dni","DNI"],["collaborator","Colaborador"],["activity","Actividad"],["classification","Resultado"]],r=>`<span class="${css(r)}">${escapeHtml([...r.blocking_reasons,...r.warnings].join(" · ")||"Sin observaciones")}</span>`)}</div><div class="form-actions"><button type="button" class="secondary" data-close-modal>Cerrar</button></div>`,async()=>{});
}

const consolidated48=plannerConsolidated46;
plannerConsolidated46=function(snapshot){
  consolidated48(snapshot);
  const row=document.querySelector(".consolidated .planner-title-row .actions");
  if(row){
    row.insertAdjacentHTML("afterbegin",'<button class="secondary" id="validateEnablement48">Validar habilitación</button>');
    $("#validateEnablement48").onclick=validatePlanEnablement48;
  }
};
