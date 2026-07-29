async function renderPlanner46(){
  $("#pageTitle").textContent="Planificador de cuadrillas";
  $("#content").innerHTML='<div class="loading">Preparando la base de candidatos…</div>';
  try{
    const snapshot=await loadSnapshot();
    const options=(rows,id,label)=>rows.map(x=>`<option value="${x[id]}">${escapeHtml(label(x))}</option>`).join("");
    $("#content").innerHTML=`<div class="hero"><h3>Planificación de múltiples cuadrillas</h3><p>Registra varios frentes o actividades, forma una base común de personas y consolida toda la distribución en un solo plan exportable.</p></div>
      <section class="planner-card plan-head"><div class="form-grid"><label class="wide">Nombre del plan<input id="pplanname" value="${escapeHtml(planner.name)}" placeholder="Ej.: PDP Toromocho - Agosto 2026"></label></div></section>
      <div class="planner-grid"><section class="planner-card"><h4>Agregar actividad o cuadrilla</h4><div class="form-grid">
        <label>Código<input id="pcode" placeholder="Ej.: ACT-01"></label><label>Cuadrilla / frente<input id="pcrew" placeholder="Ej.: Cuadrilla mecánica A"></label>
        <label class="wide">Actividad o alcance<input id="pactivity" placeholder="Ej.: mantenimiento de filtro prensa"></label>
        <label>Cliente<select id="pclient"><option value="">No restringir</option>${options(snapshot.clients,"id_client",x=>x.name)}</select></label>
        <label>Unidad minera<select id="punit"><option value="">No restringir</option>${options(snapshot.units,"id_unit",x=>x.name)}</select></label>
        <label>Proyecto de referencia<select id="pproject"><option value="">No restringir</option>${options(snapshot.projects,"id_project",x=>x.name)}</select></label>
        <label>Cargo requerido<select id="pposition"><option value="">Todos los cargos</option>${options(snapshot.positions,"id_position",x=>x.name)}</select></label>
        <label>Especialidad<select id="pspecialty"><option value="">Todas</option>${options(snapshot.specialties,"id_specialty",x=>x.name)}</select></label>
        <label>Certificación exigida<select id="pcertification"><option value="">No exigir</option>${options(snapshot.certification_types,"id_certification_type",x=>x.name)}</select></label>
        <label>Cantidad requerida<input id="pquantity" type="number" min="1" max="100" value="5"></label>
        <label>Fecha de inicio<input id="pstart" type="date"></label><label>Fecha de fin<input id="pend" type="date"></label>
        <label>Turno<select id="pshift"><option>DÍA</option><option>NOCHE</option><option>AMBOS</option></select></label>
      </div><div class="form-actions"><button id="pclear" class="secondary">Limpiar campos</button><button id="pcalculate" class="primary">Buscar candidatos</button></div></section>
      <aside class="planner-note"><strong>Flujo de trabajo</strong><p>1. Busca candidatos para una actividad.<br>2. Agrégalos a la base de personas.<br>3. Asigna titulares a esa actividad.<br>4. Repite con los demás frentes.<br>5. Revisa cruces y exporta la distribución completa.</p></aside></div>
      <div id="plannerResults"></div><div id="plannerConsolidated"></div>`;
    $("#pplanname").oninput=e=>planner.name=e.target.value;
    $("#pcalculate").onclick=()=>plannerSearch46(snapshot);
    $("#pclear").onclick=()=>{["pcode","pcrew","pactivity","pstart","pend"].forEach(id=>$(`#${id}`).value="");$("#pquantity").value=5;$("#plannerResults").innerHTML=""};
    plannerConsolidated46(snapshot);
  }catch(err){$("#content").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}

function plannerSearch46(snapshot){
  const raw=$("#pactivity").value.trim(),query=normalizeText(raw);
  const clientId=num($("#pclient").value),unitId=num($("#punit").value),projectId=num($("#pproject").value);
  const positionId=num($("#pposition").value),specialtyId=num($("#pspecialty").value),certId=num($("#pcertification").value);
  const quantity=Math.max(1,num($("#pquantity").value)||1),start=$("#pstart").value,end=$("#pend").value;
  if(!raw){toast("Ingresa la actividad o alcance.",true);return}
  if(!start||!end){toast("Ingresa las fechas de inicio y fin para controlar cruces.",true);return}
  if(start&&end&&start>end){toast("La fecha de inicio no puede ser posterior a la fecha de fin.",true);return}
  const activity={id:crypto.randomUUID(),code:$("#pcode").value.trim()||`ACT-${planner.activities.length+1}`,crew:$("#pcrew").value.trim()||"Sin cuadrilla",name:raw,clientId,unitId,projectId,positionId,specialtyId,certId,quantity,start,end,shift:$("#pshift").value};
  const selectedPosition=snapshot.positions.find(x=>x.id_position===positionId)||{};
  const candidates=snapshot.collaborators.filter(c=>String(c.status).toUpperCase()==="ACTIVO").map(c=>{
    const stats=collaboratorStats(snapshot,c.id_collaborator),validCerts=stats.certifications.filter(x=>certValidity(x)==="VIGENTE");
    const matching=stats.experiences.filter(exp=>{const ctx=projectContext(snapshot,exp),text=normalizeText([exp.imported_activity,exp.project,exp.position,exp.observations,exp.supervisor].join(" "));return(!query||text.includes(query))&&(!clientId||ctx.project.id_client===clientId)&&(!unitId||ctx.project.id_unit===unitId)&&(!projectId||exp.id_project===projectId)&&(!positionId||exp.id_position===positionId)});
    const positionMatch=!positionId||stats.experiences.some(x=>x.id_position===positionId);
    const specialtyMatch=!specialtyId||selectedPosition.id_specialty===specialtyId||stats.experiences.some(x=>(snapshot.positions.find(p=>p.id_position===x.id_position)||{}).id_specialty===specialtyId);
    if(!positionMatch||!specialtyMatch||(!certId||validCerts.some(x=>x.id_certification_type===certId))===false||!matching.length)return null;
    const days=matching.reduce((s,x)=>s+num(x.days_worked),0),rating=average(matching.flatMap(x=>[x.technical_rating,x.safety_rating,x.discipline_rating]));
    const score=Math.round(Math.min(100,Math.min(55,days/4)+Math.min(20,num(rating)*4)+Math.min(15,matching.length*3)+(certId?10:Math.min(10,validCerts.length*2))));
    return {...c,score,related_count:matching.length,related_days:days,average_rating:rating??"S/D",valid_certifications:validCerts.length,activity};
  }).filter(Boolean).sort((a,b)=>b.score-a.score||b.related_days-a.related_days).map((x,i)=>({...x,selection_order:i+1}));
  planner.lastCandidates=candidates;
  $("#plannerResults").innerHTML=`<section class="planner-card"><h4>Candidatos para ${escapeHtml(activity.code)} · ${escapeHtml(activity.name)}</h4>
    <div class="summary-strip"><div class="summary-item"><strong>${candidates.length}</strong><span>compatibles</span></div><div class="summary-item"><strong>${quantity}</strong><span>requeridos</span></div><div class="summary-item"><strong>${planner.candidatePool.size}</strong><span>personas en base</span></div><div class="summary-item"><strong>${planner.assignments.length}</strong><span>asignaciones</span></div></div>
    ${candidates.length<quantity?'<div class="planner-alert">La base no cubre toda la cantidad solicitada con estos criterios.</div>':""}
    <div class="table-card">${table(candidates,[["selection_order","Orden"],["dni","DNI"],["full_name","Colaborador"],["score","Compatibilidad"],["related_count","Experiencias"],["related_days","Días"],["average_rating","Calificación"],["valid_certifications","Certificaciones"]],r=>`<div class="actions"><button class="secondary compact" data-pool46="${r.id_collaborator}">Agregar a base</button><button class="primary compact" data-assign46="${r.id_collaborator}">Asignar</button><button class="link-button" data-profile46="${r.id_collaborator}">Ver ficha</button></div>`)}</div>
    <div class="form-actions"><button class="secondary" id="addactivity46">Agregar actividad sin asignar</button><button class="primary" id="autoassign46">Agregar y completar titulares</button></div></section>`;
  document.querySelectorAll("[data-pool46]").forEach(b=>b.onclick=()=>{const p=snapshot.collaborators.find(x=>x.id_collaborator===num(b.dataset.pool46));planner.candidatePool.set(p.id_collaborator,p);plannerConsolidated46(snapshot)});
  document.querySelectorAll("[data-assign46]").forEach(b=>b.onclick=()=>plannerAssign46(snapshot,activity,num(b.dataset.assign46)));
  document.querySelectorAll("[data-profile46]").forEach(b=>b.onclick=()=>openCollaboratorProfile(snapshot,num(b.dataset.profile46)));
  $("#addactivity46").onclick=()=>{plannerAddActivity46(activity);plannerConsolidated46(snapshot);toast("Actividad agregada al plan.")};
  $("#autoassign46").onclick=()=>{plannerAddActivity46(activity);candidates.forEach(c=>planner.candidatePool.set(c.id_collaborator,c));let assigned=planner.assignments.filter(a=>a.activity.id===activity.id).length;for(const c of candidates){if(assigned>=activity.quantity)break;if(plannerAssign46(snapshot,activity,c.id_collaborator,true))assigned++}plannerConsolidated46(snapshot);toast(assigned>=activity.quantity?"Actividad agregada y cubierta.":"Actividad agregada con vacantes pendientes.",assigned<activity.quantity)};
}

function plannerAddActivity46(activity){if(!planner.activities.some(x=>x.id===activity.id))planner.activities.push(activity)}
function plannerOverlap46(a,b){return(!a.start||!a.end||!b.start||!b.end)||a.start<=b.end&&b.start<=a.end}
function plannerAssign46(snapshot,activity,id,silent=false){
  const person=snapshot.collaborators.find(x=>x.id_collaborator===id);if(!person)return false;
  plannerAddActivity46(activity);planner.candidatePool.set(id,person);
  if(planner.assignments.some(a=>a.activity.id===activity.id&&a.id_collaborator===id)){if(!silent)toast("La persona ya está asignada a esta actividad.",true);return false}
  if(planner.assignments.filter(a=>a.activity.id===activity.id).length>=activity.quantity){if(!silent)toast("La actividad ya cubrió su cantidad requerida.",true);return false}
  if(planner.assignments.some(a=>a.id_collaborator===id&&plannerOverlap46(a.activity,activity))){if(!silent)toast("La persona tiene un cruce de fechas con otra actividad del plan.",true);return false}
  const score=(planner.lastCandidates.find(x=>x.id_collaborator===id&&x.activity.id===activity.id)||{}).score||"";
  planner.assignments.push({...person,score,activity});plannerConsolidated46(snapshot);if(!silent)toast("Persona asignada.");return true;
}

function plannerConsolidated46(snapshot){
  const target=$("#plannerConsolidated");if(!target)return;
  const activities=planner.activities.map(a=>{const assigned=planner.assignments.filter(x=>x.activity.id===a.id).length;return{...a,assigned,vacancies:Math.max(0,a.quantity-assigned)}});
  const assignments=planner.assignments.map(a=>({activity_id:a.activity.id,code:a.activity.code,crew:a.activity.crew,activity_name:a.activity.name,dni:a.dni,full_name:a.full_name,start:a.activity.start,end:a.activity.end,shift:a.activity.shift,score:a.score,id_collaborator:a.id_collaborator}));
  target.innerHTML=`<section class="planner-card consolidated"><div class="planner-title-row"><div><h4>Plan consolidado</h4><p>${planner.activities.length} actividad(es) · ${planner.candidatePool.size} persona(s) en base · ${planner.assignments.length} asignación(es)</p></div><div class="actions"><button class="secondary" id="newplan46">Nuevo plan</button><button class="primary" id="export46" ${planner.activities.length?"":"disabled"}>Exportar Excel</button></div></div>
    <h5>Actividades y cuadrillas</h5><div class="table-card">${table(activities,[["code","Código"],["crew","Cuadrilla / frente"],["name","Actividad"],["start","Inicio"],["end","Fin"],["shift","Turno"],["quantity","Requeridos"],["assigned","Asignados"],["vacancies","Vacantes"]],r=>`<button class="danger compact" data-removeactivity46="${r.id}">Retirar</button>`)}</div>
    <h5>Base de personas</h5><div class="people-chips">${planner.candidatePool.size?[...planner.candidatePool.values()].map(p=>`<span>${escapeHtml(p.dni)} · ${escapeHtml(p.full_name)} <button data-removepool46="${p.id_collaborator}">×</button></span>`).join(""):'<small>Aún no se agregaron personas.</small>'}</div>
    <h5>Distribución por actividad</h5><div class="table-card">${table(assignments,[["code","Código"],["crew","Cuadrilla"],["activity_name","Actividad"],["dni","DNI"],["full_name","Colaborador"],["start","Inicio"],["end","Fin"],["shift","Turno"],["score","Compatibilidad"]],r=>`<button class="danger compact" data-unassign46="${r.activity_id}|${r.id_collaborator}">Quitar</button>`)}</div>
    <p class="planner-disclaimer">La programación bloquea cruces de fechas dentro del plan. Antes de movilizar, confirma disponibilidad, régimen, EMO, inducción, SCTR, licencias y certificaciones aplicables.</p></section>`;
  document.querySelectorAll("[data-removeactivity46]").forEach(b=>b.onclick=()=>{planner.activities=planner.activities.filter(a=>a.id!==b.dataset.removeactivity46);planner.assignments=planner.assignments.filter(a=>a.activity.id!==b.dataset.removeactivity46);plannerConsolidated46(snapshot)});
  document.querySelectorAll("[data-unassign46]").forEach(b=>b.onclick=()=>{const [activityId,personId]=b.dataset.unassign46.split("|");planner.assignments=planner.assignments.filter(a=>!(a.activity.id===activityId&&String(a.id_collaborator)===personId));plannerConsolidated46(snapshot)});
  document.querySelectorAll("[data-removepool46]").forEach(b=>b.onclick=()=>{const id=num(b.dataset.removepool46);if(planner.assignments.some(a=>a.id_collaborator===id)){toast("Primero retira sus asignaciones.",true);return}planner.candidatePool.delete(id);plannerConsolidated46(snapshot)});
  $("#newplan46").onclick=()=>{if(!confirm("¿Deseas limpiar toda la planificación actual?"))return;plannerReset47();renderPlanner46()};
  $("#export46").onclick=plannerExport46;
}

function plannerExport46(){
  const xmlSafe=v=>String(v??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&apos;");
  const sheet=(name,headers,rows)=>`<Worksheet ss:Name="${xmlSafe(name)}"><Table><Row>${headers.map(h=>`<Cell><Data ss:Type="String">${xmlSafe(h)}</Data></Cell>`).join("")}</Row>${rows.map(r=>`<Row>${r.map(v=>`<Cell><Data ss:Type="String">${xmlSafe(v)}</Data></Cell>`).join("")}</Row>`).join("")}</Table></Worksheet>`;
  const activityRows=planner.activities.map(a=>{const assigned=planner.assignments.filter(x=>x.activity.id===a.id).length;return[a.code,a.crew,a.name,a.start,a.end,a.shift,a.quantity,assigned,Math.max(0,a.quantity-assigned)]});
  const enablementFor=a=>(planner.enablementResults||[]).find(r=>r.id_collaborator===a.id_collaborator&&r.activity===a.activity.name)||{};
  const assignmentRows=planner.assignments.map(a=>{const e=enablementFor(a);return[a.activity.code,a.activity.crew,a.activity.name,a.activity.start,a.activity.end,a.activity.shift,a.dni,a.full_name,a.score,e.classification||"NO VALIDADO",[...(e.blocking_reasons||[]),...(e.warnings||[])].join(" · ")]});
  const personRows=[...planner.candidatePool.values()].map(p=>[p.dni,p.full_name,p.email||"",p.phone||"",planner.assignments.filter(a=>a.id_collaborator===p.id_collaborator).length]);
  const vacancies=activityRows.reduce((sum,row)=>sum+Number(row[8]),0);
  const xml=`<?xml version="1.0"?><Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">${sheet("Resumen",["Plan","Actividades","Personas base","Asignaciones","Vacantes"],[[planner.name||"Plan sin nombre",planner.activities.length,planner.candidatePool.size,planner.assignments.length,vacancies]])}${sheet("Distribucion actividad",["Código","Cuadrilla","Actividad","Inicio","Fin","Turno","DNI","Colaborador","Compatibilidad","Habilitación","Observaciones"],assignmentRows)}${sheet("Distribucion persona",["DNI","Colaborador","Código","Cuadrilla","Actividad","Inicio","Fin","Turno"],planner.assignments.map(a=>[a.dni,a.full_name,a.activity.code,a.activity.crew,a.activity.name,a.activity.start,a.activity.end,a.activity.shift]))}${sheet("Actividades",["Código","Cuadrilla","Actividad","Inicio","Fin","Turno","Requeridos","Asignados","Vacantes"],activityRows)}${sheet("Base personas",["DNI","Colaborador","Correo","Teléfono","Asignaciones"],personRows)}</Workbook>`;
  const blob=new Blob([xml],{type:"application/vnd.ms-excel"}),link=document.createElement("a");
  link.href=URL.createObjectURL(blob);link.download=`${(planner.name||"Plan_Cuadrillas").replace(/[^A-Za-z0-9_-]+/g,"_")}.xls`;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);toast("Distribución completa exportada.");
}
