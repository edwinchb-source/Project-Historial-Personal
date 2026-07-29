function plannerSnapshot47(){
  return {
    activities:planner.activities,
    assignments:planner.assignments.map(a=>({...a,activity:a.activity})),
    candidate_pool:[...planner.candidatePool.values()]
  };
}

function plannerReset47(){
  Object.assign(planner,{idPlan:null,code:"",name:"",observations:"",status:"BORRADOR",currentVersion:0,activities:[],assignments:[],candidatePool:new Map(),lastCandidates:[]});
}

async function plannerSave47(){
  if(!isAdmin()){toast("Solo el administrador puede guardar planificaciones.",true);return}
  planner.name=($("#pplanname")?.value||planner.name).trim();
  if(!planner.name){toast("Ingresa el nombre del plan.",true);return}
  if(!planner.activities.length){toast("Agrega al menos una actividad.",true);return}
  if(!planner.code)planner.code=`PLAN-${new Date().toISOString().replace(/\D/g,"").slice(0,14)}`;
  const changeNote=prompt("Describe brevemente el cambio realizado:","Actualización de distribución");
  if(changeNote===null)return;
  const payload={code:planner.code,name:planner.name,observations:planner.observations||"",change_note:changeNote,snapshot:plannerSnapshot47()};
  try{
    const saved=await request(planner.idPlan?`/api/v1/plans/${planner.idPlan}`:"/api/v1/plans",{
      method:planner.idPlan?"PUT":"POST",body:JSON.stringify(payload)
    });
    planner.idPlan=saved.id_plan;planner.code=saved.code;planner.status=saved.status;planner.currentVersion=saved.current_version;
    toast(`Plan guardado · versión ${saved.current_version}.`);plannerConsolidated46(window._plannerSnapshot47||{});
  }catch(err){toast(err.message,true)}
}

async function renderSavedPlans47(){
  $("#pageTitle").textContent="Planes guardados";
  $("#content").innerHTML='<div class="loading">Consultando planificaciones…</div>';
  try{
    const rows=await request("/api/v1/plans");
    $("#content").innerHTML=`<div class="hero"><h3>Gestión permanente de planes</h3><p>Reabre una distribución, consulta su versión y controla su tránsito hasta ejecución.</p></div>
      <div class="toolbar"><button id="newSavedPlan47" class="primary">Nueva planificación</button></div>
      <div class="table-card">${table(rows,[["code","Código"],["name","Plan"],["status","Estado"],["current_version","Versión"],["updated_by","Actualizado por"],["updated_at","Última modificación"]],r=>`<button class="primary compact" data-openplan47="${r.id_plan}">Abrir</button><button class="secondary compact" data-version47="${r.id_plan}">Historial</button>${isAdmin()?`<button class="secondary compact" data-duplicate47="${r.id_plan}">Duplicar</button>`:""}`)}</div>`;
    $("#newSavedPlan47").onclick=()=>{plannerReset47();state.section="planificador";renderPlanner46()};
    document.querySelectorAll("[data-openplan47]").forEach(b=>b.onclick=()=>plannerOpen47(Number(b.dataset.openplan47)));
    document.querySelectorAll("[data-version47]").forEach(b=>b.onclick=()=>plannerVersions47(Number(b.dataset.version47)));
    document.querySelectorAll("[data-duplicate47]").forEach(b=>b.onclick=()=>plannerOpen47(Number(b.dataset.duplicate47),true));
  }catch(err){$("#content").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}

async function plannerOpen47(id,duplicate=false){
  try{
    const saved=await request(`/api/v1/plans/${id}`),data=saved.snapshot||{};
    plannerReset47();
    planner.idPlan=duplicate?null:saved.id_plan;
    planner.code=duplicate?`${saved.code}-COPIA`:saved.code;
    planner.name=duplicate?`${saved.name} (copia)`:saved.name;
    planner.observations=saved.observations||"";
    planner.status=duplicate?"BORRADOR":saved.status;
    planner.currentVersion=duplicate?0:saved.current_version;
    planner.activities=data.activities||[];
    planner.assignments=data.assignments||[];
    planner.candidatePool=new Map((data.candidate_pool||[]).map(p=>[p.id_collaborator,p]));
    state.section="planificador";renderPlanner46();
    toast(duplicate?"Copia preparada. Guarda para crear el nuevo plan.":`Plan ${saved.code} abierto.`);
  }catch(err){toast(err.message,true)}
}

async function plannerVersions47(id){
  try{
    const rows=await request(`/api/v1/plans/${id}/versions`);
    openModal("Historial de versiones",`<div class="table-card">${table(rows,[["version_number","Versión"],["change_note","Cambio"],["created_by","Responsable"],["created_at","Fecha"]])}</div><div class="form-actions"><button type="button" class="secondary" data-close-modal>Volver</button></div>`,async()=>{});
  }catch(err){toast(err.message,true)}
}

async function plannerStatus47(next){
  if(!planner.idPlan){toast("Primero guarda la planificación.",true);return}
  try{
    const saved=await request(`/api/v1/plans/${planner.idPlan}/status`,{method:"POST",body:JSON.stringify({status:next,change_note:"Cambio de estado"})});
    planner.status=saved.status;toast(`Estado actualizado a ${saved.status}.`);plannerConsolidated46(window._plannerSnapshot47||{});
  }catch(err){toast(err.message,true)}
}

const originalRenderPlanner47=renderPlanner46;
renderPlanner46=async function(){
  await originalRenderPlanner47();
  window._plannerSnapshot47=await loadSnapshot().catch(()=>({}));
  const head=document.querySelector(".plan-head .form-grid");
  if(head)head.insertAdjacentHTML("beforeend",`<label>Código<input id="pplancode" value="${escapeHtml(planner.code)}" placeholder="Automático al guardar"></label><label>Estado<input value="${escapeHtml(planner.status)}" disabled></label><label class="wide">Observaciones generales<textarea id="pobservations">${escapeHtml(planner.observations)}</textarea></label>`);
  if($("#pplancode"))$("#pplancode").oninput=e=>planner.code=e.target.value.toUpperCase();
  if($("#pobservations"))$("#pobservations").oninput=e=>planner.observations=e.target.value;
  plannerConsolidated46(window._plannerSnapshot47);
};

const originalConsolidated47=plannerConsolidated46;
plannerConsolidated46=function(snapshot){
  originalConsolidated47(snapshot);
  const row=document.querySelector(".consolidated .planner-title-row .actions");
  if(!row)return;
  const locked=["APROBADO","EJECUTADO","CANCELADO"].includes(planner.status);
  row.insertAdjacentHTML("afterbegin",`${planner.idPlan?`<span class="badge">${escapeHtml(planner.code)} · v${planner.currentVersion} · ${escapeHtml(planner.status)}</span>`:""}<button class="primary" id="saveplan47" ${locked?"disabled":""}>Guardar plan</button>${planner.status==="BORRADOR"&&planner.idPlan?'<button class="secondary" id="review47">Enviar a revisión</button>':""}${planner.status==="EN REVISION"&&isAdmin()?'<button class="primary" id="approve47">Aprobar</button><button class="secondary" id="return47">Devolver</button>':""}${planner.status==="APROBADO"&&isAdmin()?'<button class="primary" id="execute47">Marcar ejecutado</button>':""}`);
  if($("#saveplan47"))$("#saveplan47").onclick=plannerSave47;
  if($("#review47"))$("#review47").onclick=()=>plannerStatus47("EN REVISION");
  if($("#approve47"))$("#approve47").onclick=()=>plannerStatus47("APROBADO");
  if($("#return47"))$("#return47").onclick=()=>plannerStatus47("BORRADOR");
  if($("#execute47"))$("#execute47").onclick=()=>plannerStatus47("EJECUTADO");
};
