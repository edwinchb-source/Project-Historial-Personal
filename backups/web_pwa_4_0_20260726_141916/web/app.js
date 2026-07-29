const $ = s => document.querySelector(s);
const state = {access:"",refresh:"",user:null,section:"dashboard",installPrompt:null};
const sections = {
  clientes:{title:"Clientes",endpoint:"/api/v1/catalogs/clientes",id:"id_client",columns:[["code","Código"],["name","Cliente"],["legal_name","Razón social"],["tax_id","RUC"],["status","Estado"]]},
  unidades:{title:"Unidades mineras",endpoint:"/api/v1/catalogs/unidades",id:"id_unit",columns:[["code","Código"],["name","Unidad minera"],["department","Departamento"],["province","Provincia"],["district","Distrito"],["status","Estado"]]},
  contratos:{title:"Contratos",endpoint:"/api/v1/catalogs/contratos",id:"id_contract",columns:[["code","Código"],["name","Contrato"],["contract_type","Tipo"],["start_date","Inicio"],["end_date","Fin"],["status","Estado"]]},
  proyectos:{title:"Proyectos",endpoint:"/api/v1/projects",id:"id_project",columns:[["code","Código"],["name","Proyecto"],["unit_name","Unidad"],["contract_name","Contrato"],["start_date","Inicio"],["status","Estado"]]},
  colaboradores:{title:"Colaboradores",endpoint:"/api/v1/collaborators",id:"id_collaborator",columns:[["dni","DNI"],["full_name","Colaborador"],["email","Correo"],["phone","Teléfono"],["status","Estado"]]},
  especialidades:{title:"Especialidades",endpoint:"/api/v1/catalogs/especialidades",id:"id_specialty",columns:[["code","Código"],["name","Especialidad"],["description","Descripción"],["status","Estado"]]},
  cargos:{title:"Cargos",endpoint:"/api/v1/catalogs/cargos",id:"id_position",columns:[["code","Código"],["name","Cargo"],["specialty_name","Especialidad"],["category","Categoría"],["status","Estado"]]},
  experiencias:{title:"Experiencias",endpoint:"/api/v1/participations",columns:[["dni","DNI"],["collaborator","Colaborador"],["project","Proyecto"],["position","Cargo"],["start_date","Inicio"],["end_date","Fin"],["days_worked","Días"],["performance","Desempeño"],["status","Estado"]]},
  "tipos-certificacion":{title:"Tipos de certificación",endpoint:"/api/v1/certification-types",id:"id_certification_type",columns:[["code","Código"],["name","Certificación"],["category","Categoría"],["requires_expiration","Vence"],["status","Estado"]]},
  certificaciones:{title:"Certificaciones",endpoint:"/api/v1/certifications",id:"id_collaborator_certification",columns:[["dni","DNI"],["collaborator","Colaborador"],["type_name","Certificación"],["level","Nivel"],["certificate_code","Código"],["issuer","Entidad"],["expiration_date","Vencimiento"],["record_status","Estado"]]},
  equipos:{title:"Equipos técnicos",endpoint:"/api/v1/technical/equipment",id:"id_equipment",columns:[["code","Código"],["name","Equipo"],["equipment_type","Tipo"],["manufacturer","Fabricante"],["model","Modelo"],["status","Estado"]]},
  actividades:{title:"Actividades técnicas",endpoint:"/api/v1/technical/activities",id:"id_activity",columns:[["code","Código"],["name","Actividad"],["activity_type","Tipo"],["criticality","Criticidad"],["status","Estado"]]}
};
const editableSections=new Set(["clientes","unidades","contratos","proyectos","colaboradores","especialidades","cargos","tipos-certificacion","certificaciones","equipos","actividades"]);
const isAdmin = () => String(state.user?.rol||"").toUpperCase().includes("ADMIN");
function deviceCode(){
  let code=localStorage.getItem("mainin_web_device");
  if(!code){code="MAININ-WEB-"+crypto.randomUUID().replaceAll("-","").toUpperCase();localStorage.setItem("mainin_web_device",code)}
  return code;
}
async function request(url,options={}){
  const headers={"Content-Type":"application/json",...(options.headers||{})};
  if(state.access)headers.Authorization=`Bearer ${state.access}`;
  const response=await fetch(url,{...options,headers});
  if(response.status===401&&state.refresh&&!options._retry){
    const renewed=await fetch("/api/v1/auth/refresh",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({refresh_token:state.refresh})});
    if(renewed.ok){state.access=(await renewed.json()).access_token;return request(url,{...options,_retry:true})}
    logout(false);
  }
  const body=await response.json().catch(()=>({}));
  if(!response.ok)throw new Error(typeof body.detail==="string"?body.detail:"No fue posible completar la operación.");
  return body;
}
function toast(message,error=false){const t=$("#toast");t.textContent=message;t.className=`toast show${error?" error":""}`;clearTimeout(t._timer);t._timer=setTimeout(()=>t.className="toast",3500)}
async function health(){
  const box=$(".connection");
  try{const h=await fetch("/api/v1/health").then(r=>r.json());box.className="connection online";$("#connectionText").textContent=`Servidor central conectado · ${h.database_engine||"PostgreSQL"}`}
  catch{box.className="connection offline";$("#connectionText").textContent="Servidor central no disponible"}
}
$("#loginForm").addEventListener("submit",async e=>{
  e.preventDefault();const button=$("#loginButton");button.disabled=true;button.textContent="Ingresando…";
  try{
    const data=await request("/api/v1/auth/login",{method:"POST",body:JSON.stringify({
      username:$("#username").value.trim(),password:$("#password").value,
      device:{code:deviceCode(),name:navigator.userAgentData?.platform||"Navegador web",operating_system:navigator.userAgent,app_version:"Web/PWA 4.3"}
    })});
    state.access=data.access_token;state.refresh=data.refresh_token;state.user=data.user;
    sessionStorage.setItem("mainin_session",JSON.stringify({access:state.access,refresh:state.refresh,user:state.user}));enterApp();
  }catch(err){toast(err.message,true)}
  finally{button.disabled=false;button.textContent="Ingresar"}
});
function enterApp(){
  $("#loginView").classList.add("hidden");$("#appView").classList.remove("hidden");
  $("#userName").textContent=[state.user?.nombres,state.user?.apellidos].filter(Boolean).join(" ")||state.user?.usuario||"Usuario";
  $("#userRole").textContent=state.user?.rol||"";
  document.querySelectorAll("[data-admin-only]").forEach(el=>el.classList.toggle("hidden",!isAdmin()));renderDashboard();
}
async function logout(remote=true){
  if(remote&&state.refresh){try{await request("/api/v1/auth/logout",{method:"POST",body:JSON.stringify({refresh_token:state.refresh})})}catch{}}
  state.access="";state.refresh="";state.user=null;sessionStorage.removeItem("mainin_session");
  $("#appView").classList.add("hidden");$("#loginView").classList.remove("hidden");$("#password").value="";
}
$("#logoutButton").addEventListener("click",()=>logout());
$("#menuButton").addEventListener("click",()=>$("#sidebar").classList.toggle("open"));
$("#nav").addEventListener("click",e=>{
  const b=e.target.closest("[data-section]");if(!b)return;
  document.querySelectorAll("#nav button").forEach(x=>x.classList.remove("active"));b.classList.add("active");
  $("#sidebar").classList.remove("open");state.section=b.dataset.section;
  if(state.section==="dashboard")renderDashboard();else if(state.section==="dispositivos")renderDevices();else renderList(state.section);
});
async function renderDashboard(){
  $("#pageTitle").textContent="Panel general";$("#content").innerHTML='<div class="loading">Consultando la operación central…</div>';
  try{
    const h=await request("/api/v1/health");
    $("#content").innerHTML=`<div class="hero"><h3>Base histórica de personal</h3><p>Información centralizada para consultas, asignación de cuadrillas y seguimiento de experiencia.</p></div><div class="cards">${metric("Clientes",h.central_clients)}${metric("Proyectos",h.central_projects)}${metric("Colaboradores",h.central_collaborators)}${metric("Experiencias",h.central_participations)}${metric("Certificaciones",h.central_certifications)}${metric("Equipos técnicos",h.central_equipment)}${metric("Actividades técnicas",h.central_technical_activities)}${metric("Estado",h.status==="ok"?"Conectado":"Revisar")}</div>`;
  }catch(err){$("#content").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}
const metric=(label,value)=>`<article class="card"><small>${label}</small><div class="metric">${value??0}</div></article>`;
async function renderList(key,q=""){
  const s=sections[key];$("#pageTitle").textContent=s.title;
  const canEdit=isAdmin()&&(key==="experiencias"||editableSections.has(key));
  const add=canEdit?`<button id="newButton" class="primary">${key==="experiencias"?"Nueva experiencia":"Nuevo registro"}</button>`:"";
  $("#content").innerHTML=`<div class="toolbar"><input id="search" placeholder="Buscar por código, nombre o DNI" value="${escapeHtml(q)}"><button id="searchButton" class="secondary">Buscar</button><button id="refreshButton" class="secondary">Actualizar</button>${add}</div><div id="tableHost" class="table-card"><div class="loading">Cargando registros…</div></div>`;
  $("#searchButton").onclick=()=>renderList(key,$("#search").value.trim());$("#refreshButton").onclick=()=>renderList(key,$("#search").value.trim());
  $("#search").onkeydown=e=>{if(e.key==="Enter")renderList(key,e.target.value.trim())};
  if($("#newButton"))$("#newButton").onclick=()=>key==="experiencias"?openExperience():openRecord(key);
  try{
    const rows=await request(`${s.endpoint}?q=${encodeURIComponent(q)}`);
    if(key==="cargos"){
      const specialties=await request("/api/v1/catalogs/especialidades");
      const specialtyNames=new Map(specialties.map(item=>[item.id_specialty,item.name]));
      rows.forEach(row=>row.specialty_name=specialtyNames.get(row.id_specialty)||"");
    }
    const actions=!canEdit?null:key==="experiencias"
      ?r=>`<button class="secondary" data-edit-experience="${r.id_participation}">Editar</button>`
      :r=>`<button class="secondary" data-edit-record="${escapeHtml(key)}" data-record-id="${r[s.id]}">Editar</button>`;
    $("#tableHost").innerHTML=table(rows,s.columns,actions);
    document.querySelectorAll("[data-edit-experience]").forEach(b=>b.onclick=()=>openExperience(Number(b.dataset.editExperience)));
    document.querySelectorAll("[data-edit-record]").forEach(b=>b.onclick=()=>openRecord(b.dataset.editRecord,Number(b.dataset.recordId)));
  }catch(err){$("#tableHost").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}
function table(rows,columns,actions=null){
  if(!rows.length)return '<div class="empty">No se encontraron registros.</div>';
  return `<table><thead><tr>${columns.map(c=>`<th>${c[1]}</th>`).join("")}${actions?"<th>Acciones</th>":""}</tr></thead><tbody>${rows.map(r=>`<tr>${columns.map(c=>`<td>${cell(r,c[0])}</td>`).join("")}${actions?`<td class="actions">${actions(r)}</td>`:""}</tr>`).join("")}</tbody></table>`;
}
function cell(row,key){
  let value=row[key];if(key==="full_name"&&!value)value=[row.first_names,row.paternal_last_name,row.maternal_last_name].filter(Boolean).join(" ");
  if(key==="status"){const v=String(value||""),css=v==="PENDIENTE"?" pending":v==="BLOQUEADO"?" blocked":"";return `<span class="badge${css}">${escapeHtml(v)}</span>`}
  if(key==="created_at"||key==="last_seen_at")return value?new Date(value).toLocaleString("es-PE"):"";
  if(key==="requires_expiration")return value?"SÍ":"NO";
  if(key==="record_status"){const v=String(value||"");return `<span class="badge">${escapeHtml(v)}</span>`}
  return escapeHtml(value??"");
}
async function optionList(endpoint,idKey,label){
  const rows=await request(endpoint);return rows.map(r=>`<option value="${r[idKey]}">${escapeHtml(label(r))}</option>`).join("");
}
async function openRecord(key,id=null){
  const s=sections[key];
  try{
    const current=id?await request(`${s.endpoint}/${id}`):{};
    let fields="";
    if(key==="clientes")fields=[
      inputField("code","Código","text",current.code,true),inputField("name","Cliente","text",current.name,true),
      inputField("legal_name","Razón social","text",current.legal_name),inputField("tax_id","RUC","text",current.tax_id),
      statusField(current.status)
    ].join("");
    if(key==="unidades"){
      const clients=await optionList("/api/v1/catalogs/clientes","id_client",r=>`${r.code} · ${r.name}`);
      fields=[selectField("id_client","Cliente",clients,current.id_client,true),inputField("code","Código","text",current.code,true),
        inputField("name","Unidad minera","text",current.name,true),inputField("department","Departamento","text",current.department),
        inputField("province","Provincia","text",current.province),inputField("district","Distrito","text",current.district),statusField(current.status)].join("");
    }
    if(key==="contratos"){
      const clients=await optionList("/api/v1/catalogs/clientes","id_client",r=>`${r.code} · ${r.name}`);
      fields=[selectField("id_client","Cliente",clients,current.id_client,true),inputField("code","Código","text",current.code,true),
        inputField("name","Contrato","text",current.name,true),inputField("contract_type","Tipo de contrato","text",current.contract_type),
        inputField("start_date","Fecha de inicio","date",current.start_date),inputField("end_date","Fecha de fin","date",current.end_date),statusField(current.status)].join("");
    }
    if(key==="proyectos"){
      const [contracts,units]=await Promise.all([
        optionList("/api/v1/catalogs/contratos","id_contract",r=>`${r.code} · ${r.name}`),
        optionList("/api/v1/catalogs/unidades","id_unit",r=>`${r.code} · ${r.name}`)
      ]);
      fields=[selectField("id_contract","Contrato",contracts,current.id_contract,true),selectField("id_unit","Unidad minera",units,current.id_unit,true),
        inputField("code","Código","text",current.code),inputField("name","Proyecto","text",current.name,true),
        inputField("start_date","Fecha de inicio","date",current.start_date),inputField("end_date","Fecha de fin","date",current.end_date),
        selectField("status","Estado",'<option>PLANIFICADO</option><option>EN EJECUCION</option><option>FINALIZADO</option><option>SUSPENDIDO</option><option>INACTIVO</option>',current.status||"PLANIFICADO",true)].join("");
    }
    if(key==="colaboradores")fields=[
      inputField("dni","DNI","text",current.dni,true),inputField("first_names","Nombres","text",current.first_names,true),
      inputField("paternal_last_name","Apellido paterno","text",current.paternal_last_name,true),
      inputField("maternal_last_name","Apellido materno","text",current.maternal_last_name),
      inputField("birth_date","Fecha de nacimiento","date",current.birth_date),inputField("email","Correo","email",current.email),
      inputField("phone","Teléfono","text",current.phone),inputField("mainin_join_date","Fecha de ingreso a MAININ","date",current.mainin_join_date),
      statusField(current.status)
    ].join("");
    if(key==="especialidades")fields=[
      inputField("code","Código","text",current.code,true),inputField("name","Especialidad","text",current.name,true),
      textareaField("description","Descripción",current.description),statusField(current.status)
    ].join("");
    if(key==="cargos"){
      const specialties=await optionList("/api/v1/catalogs/especialidades","id_specialty",r=>`${r.code} · ${r.name}`);
      fields=[selectField("id_specialty","Especialidad",specialties,current.id_specialty,true),inputField("code","Código","text",current.code,true),
        inputField("name","Cargo","text",current.name,true),inputField("category","Categoría","text",current.category),
        textareaField("description","Descripción",current.description),statusField(current.status)].join("");
    }
    if(key==="tipos-certificacion")fields=[
      inputField("code","Código","text",current.code,true),inputField("name","Tipo de certificación","text",current.name,true),
      inputField("category","Categoría","text",current.category),
      selectField("requires_expiration","Requiere vencimiento",'<option value="true">SÍ</option><option value="false">NO</option>',String(current.requires_expiration??true),true),
      textareaField("description","Descripción",current.description),statusField(current.status)
    ].join("");
    if(key==="certificaciones"){
      const [collaborators,types]=await Promise.all([
        optionList("/api/v1/collaborators","id_collaborator",r=>`${r.dni} · ${r.full_name||[r.paternal_last_name,r.maternal_last_name,r.first_names].filter(Boolean).join(" ")}`),
        optionList("/api/v1/certification-types","id_certification_type",r=>`${r.code} · ${r.name}`)
      ]);
      fields=[selectField("id_collaborator","Colaborador",collaborators,current.id_collaborator,true),
        selectField("id_certification_type","Tipo de certificación",types,current.id_certification_type,true),
        inputField("level","Nivel","text",current.level),inputField("certificate_code","Código del certificado","text",current.certificate_code),
        inputField("issuer","Entidad emisora","text",current.issuer),inputField("issue_date","Fecha de emisión","date",current.issue_date),
        inputField("expiration_date","Fecha de vencimiento","date",current.expiration_date),
        selectField("record_status","Estado",'<option value="ACTIVO">ACTIVO</option><option value="INACTIVO">INACTIVO</option>',current.record_status||"ACTIVO",true),
        textareaField("observations","Observaciones",current.observations)].join("");
    }
    if(key==="equipos")fields=[
      inputField("code","Código","text",current.code,true),inputField("name","Equipo","text",current.name,true),
      inputField("equipment_type","Tipo de equipo","text",current.equipment_type),inputField("manufacturer","Fabricante","text",current.manufacturer),
      inputField("model","Modelo","text",current.model),textareaField("description","Descripción",current.description),statusField(current.status)
    ].join("");
    if(key==="actividades")fields=[
      inputField("code","Código","text",current.code,true),inputField("name","Actividad técnica","text",current.name,true),
      inputField("activity_type","Tipo de actividad","text",current.activity_type),
      selectField("criticality","Criticidad",'<option value="ALTA">ALTA</option><option value="MEDIA">MEDIA</option><option value="BAJA">BAJA</option><option value="NO APLICA">NO APLICA</option>',current.criticality||"NO APLICA",true),
      textareaField("description","Descripción",current.description),statusField(current.status)
    ].join("");
    openModal(`${id?"Editar":"Nuevo"} · ${s.title}`,`<div class="form-grid">${fields}</div>
      <div class="form-actions"><button type="button" class="secondary" data-close-modal>Cancelar</button><button class="primary" type="submit">Guardar</button></div>`,
      async form=>{
        const payload=Object.fromEntries(new FormData(form).entries());
        ["id_client","id_contract","id_unit","id_specialty","id_collaborator","id_certification_type"].forEach(k=>{if(k in payload)payload[k]=Number(payload[k])});
        if("requires_expiration" in payload)payload.requires_expiration=payload.requires_expiration==="true";
        await request(id?`${s.endpoint}/${id}`:s.endpoint,{method:id?"PATCH":"POST",body:JSON.stringify(payload)});
        closeModal();toast(id?"Registro actualizado.":"Registro creado.");renderList(key);
      });
    document.querySelectorAll("#modalForm select[data-value]").forEach(el=>el.value=String(el.dataset.value||""));
  }catch(err){toast(err.message,true)}
}
async function openExperience(id=null){
  try{
    const [collaborators,projects,positions,current]=await Promise.all([
      optionList("/api/v1/collaborators","id_collaborator",r=>`${r.dni} · ${r.full_name||[r.paternal_last_name,r.maternal_last_name,r.first_names].filter(Boolean).join(" ")}`),
      optionList("/api/v1/projects","id_project",r=>r.name),
      optionList("/api/v1/catalogs/cargos","id_position",r=>r.name),
      id?request(`/api/v1/participations/${id}`):Promise.resolve({})
    ]);
    openModal(id?"Editar experiencia":"Nueva experiencia",`<div class="form-grid">
      ${selectField("id_collaborator","Colaborador",collaborators,current.id_collaborator,true)}
      ${selectField("id_project","Proyecto",projects,current.id_project,true)}
      ${selectField("id_position","Cargo",positions,current.id_position,true)}
      ${inputField("start_date","Fecha de inicio","date",current.start_date,true)}
      ${inputField("end_date","Fecha de fin","date",current.end_date)}
      ${inputField("days_worked","Días trabajados","number",current.days_worked)}
      ${inputField("shift","Turno","text",current.shift)}
      ${inputField("supervisor","Supervisor","text",current.supervisor)}
      ${selectField("performance","Desempeño",'<option value="BUENO">BUENO</option><option value="REGULAR">REGULAR</option><option value="DEFICIENTE">DEFICIENTE</option>',current.performance)}
      ${selectField("status","Estado",'<option value="ACTIVO">ACTIVO</option><option value="INACTIVO">INACTIVO</option>',current.status||"ACTIVO",true)}
      ${inputField("planner","Planificador","text",current.planner)}
      ${inputField("resident","Residente","text",current.resident)}
      ${inputField("technical_rating","Calificación técnica (0–100)","number",current.technical_rating)}
      ${inputField("safety_rating","Calificación seguridad (0–100)","number",current.safety_rating)}
      ${inputField("discipline_rating","Calificación disciplina (0–100)","number",current.discipline_rating)}
      ${selectField("recommended","Recomendado",'<option value="SI">SÍ</option><option value="NO">NO</option>',current.recommended)}
      ${textareaField("imported_activity","Actividad realizada",current.imported_activity)}
      ${textareaField("observations","Observaciones",current.observations)}
      ${textareaField("exit_reason","Motivo de salida",current.exit_reason)}
      <label class="wide"><span><input id="allow_overlap" type="checkbox" style="width:auto"> Autorizar superposición de fechas</span><small class="help">Úsalo solo cuando ambas experiencias ocurrieron realmente en el mismo periodo.</small></label>
      </div><div class="form-actions"><button type="button" class="secondary" data-close-modal>Cancelar</button><button class="primary" type="submit">Guardar experiencia</button></div>`,
      async form=>{
        const payload=Object.fromEntries(new FormData(form).entries());
        ["days_worked","technical_rating","safety_rating","discipline_rating"].forEach(k=>payload[k]=payload[k]===""?null:Number(payload[k]));
        ["id_collaborator","id_project","id_position"].forEach(k=>payload[k]=Number(payload[k]));
        payload.allow_overlap=$("#allow_overlap").checked;
        await request(id?`/api/v1/participations/${id}`:"/api/v1/participations",{method:id?"PATCH":"POST",body:JSON.stringify(payload)});
        closeModal();toast(id?"Experiencia actualizada.":"Experiencia registrada.");renderList("experiencias");
      });
    document.querySelectorAll("#modalForm select[data-value]").forEach(s=>s.value=String(s.dataset.value||""));
  }catch(err){toast(err.message,true)}
}
async function renderDevices(){
  $("#pageTitle").textContent="Administración · Dispositivos";
  $("#content").innerHTML='<div class="toolbar"><button id="refreshDevices" class="secondary">Actualizar</button></div><div id="tableHost" class="table-card"><div class="loading">Consultando dispositivos…</div></div>';
  $("#refreshDevices").onclick=renderDevices;
  try{
    const rows=await request("/api/v1/devices");
    const columns=[["name","Dispositivo"],["app_version","Versión"],["operating_system","Sistema / navegador"],["status","Estado"],["created_at","Registrado"],["last_seen_at","Último acceso"]];
    $("#tableHost").innerHTML=table(rows,columns,r=>`${r.status!=="AUTORIZADO"?`<button class="secondary" data-device="${escapeHtml(r.device_code)}" data-status="AUTORIZADO">Autorizar</button>`:""}${r.status!=="PENDIENTE"?`<button class="secondary" data-device="${escapeHtml(r.device_code)}" data-status="PENDIENTE">Pendiente</button>`:""}${r.status!=="BLOQUEADO"?`<button class="danger" data-device="${escapeHtml(r.device_code)}" data-status="BLOQUEADO">Bloquear</button>`:""}`);
    document.querySelectorAll("[data-device]").forEach(b=>b.onclick=()=>changeDevice(b.dataset.device,b.dataset.status));
  }catch(err){$("#tableHost").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}
async function changeDevice(code,status){
  const action=status==="AUTORIZADO"?"autorizar":status==="BLOQUEADO"?"bloquear":"marcar como pendiente";
  if(!confirm(`¿Deseas ${action} este dispositivo?`))return;
  try{await request(`/api/v1/devices/${encodeURIComponent(code)}`,{method:"PATCH",body:JSON.stringify({status})});toast("Estado del dispositivo actualizado.");renderDevices()}
  catch(err){toast(err.message,true)}
}
const inputField=(name,label,type="text",value="",required=false)=>`<label>${label}<input name="${name}" type="${type}" value="${escapeHtml(value??"")}" ${required?"required":""}></label>`;
const selectField=(name,label,content,value="",required=false)=>`<label>${label}<select name="${name}" data-value="${escapeHtml(value??"")}" ${required?"required":""}><option value="">Seleccione</option>${content}</select></label>`;
const textareaField=(name,label,value="")=>`<label class="wide">${label}<textarea name="${name}">${escapeHtml(value??"")}</textarea></label>`;
const statusField=value=>selectField("status","Estado",'<option value="ACTIVO">ACTIVO</option><option value="INACTIVO">INACTIVO</option>',value||"ACTIVO",true);
function openModal(title,html,onSubmit){
  $("#modalTitle").textContent=title;$("#modalForm").innerHTML=html;$("#modal").classList.remove("hidden");
  document.querySelectorAll("[data-close-modal]").forEach(b=>b.onclick=closeModal);
  $("#modalForm").onsubmit=async e=>{e.preventDefault();const button=e.submitter;button.disabled=true;const old=button.textContent;button.textContent="Guardando…";try{await onSubmit(e.currentTarget)}catch(err){toast(err.message,true);button.disabled=false;button.textContent=old}};
}
function closeModal(){$("#modal").classList.add("hidden");$("#modalForm").innerHTML=""}
$("#modalClose").onclick=closeModal;$("#modal").addEventListener("click",e=>{if(e.target===$("#modal"))closeModal()});
function escapeHtml(value){return String(value).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"}[c]))}
window.addEventListener("beforeinstallprompt",e=>{e.preventDefault();state.installPrompt=e;$("#installButton").classList.remove("hidden")});
$("#installButton").addEventListener("click",async()=>{if(!state.installPrompt)return;state.installPrompt.prompt();await state.installPrompt.userChoice;state.installPrompt=null;$("#installButton").classList.add("hidden")});
if("serviceWorker"in navigator)window.addEventListener("load",()=>navigator.serviceWorker.register("/sw.js"));
try{const saved=JSON.parse(sessionStorage.getItem("mainin_session"));if(saved?.access){Object.assign(state,saved);enterApp()}}catch{}
health();
