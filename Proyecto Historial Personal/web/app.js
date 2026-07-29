const $ = s => document.querySelector(s);
const state = {access:"",refresh:"",user:null,section:"dashboard",installPrompt:null};
const planner = {idPlan:null,code:"",name:"",observations:"",status:"BORRADOR",currentVersion:0,activities:[],assignments:[],candidatePool:new Map(),lastCandidates:[]};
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
  if(options.method&&String(options.method).toUpperCase()!=="GET")headers["X-MAININ-WRITE-MODE"]="REMOTE";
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
      device:{code:deviceCode(),name:navigator.userAgentData?.platform||"Navegador web",operating_system:navigator.userAgent,app_version:"Web/PWA 5.0"}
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
  if(state.section==="dashboard")renderDashboard();
  else if(state.section==="dispositivos")renderDevices();
  else if(state.section==="consultas")renderConsultation();
  else if(state.section==="ranking")renderRanking();
  else if(state.section==="planificador")renderPlanner46();
  else if(state.section==="planes")renderSavedPlans47();
  else if(state.section==="habilitaciones")renderEnablements48();
  else if(state.section==="disponibilidad")renderAvailability48();
  else if(state.section==="importacion")renderImport49();
  else if(state.section==="reportes")renderReports50();
  else renderList(state.section);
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
const normalizeText=value=>String(value??"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const num=value=>Number(value)||0;
const average=values=>{const valid=values.filter(v=>v!==null&&v!==""&&v!==undefined).map(Number).filter(Number.isFinite);return valid.length?Math.round(valid.reduce((a,b)=>a+b,0)/valid.length):null};
const todayIso=()=>new Date().toISOString().slice(0,10);
const certValidity=cert=>String(cert.record_status).toUpperCase()!=="ACTIVO"?"INACTIVA":!cert.expiration_date||cert.expiration_date>=todayIso()?"VIGENTE":"VENCIDA";
async function loadSnapshot(){return request("/api/v1/derived/snapshot")}
function projectContext(snapshot,participation){
  const project=snapshot.projects.find(x=>x.id_project===participation.id_project)||{};
  const unit=snapshot.units.find(x=>x.id_unit===project.id_unit)||{};
  const client=snapshot.clients.find(x=>x.id_client===project.id_client)||{};
  return {project,unit,client};
}
function collaboratorStats(snapshot,id){
  const experiences=snapshot.participations.filter(x=>x.id_collaborator===id&&String(x.status).toUpperCase()!=="INACTIVO");
  const certifications=snapshot.certifications.filter(x=>x.id_collaborator===id);
  return {
    experiences,certifications,
    projects:new Set(experiences.map(x=>x.id_project)).size,
    units:new Set(experiences.map(x=>projectContext(snapshot,x).project.id_unit).filter(Boolean)).size,
    days:experiences.reduce((sum,x)=>sum+num(x.days_worked),0),
    rating:average(experiences.flatMap(x=>[x.technical_rating,x.safety_rating,x.discipline_rating])),
    good:experiences.filter(x=>normalizeText(x.performance)==="bueno").length
  };
}
async function renderConsultation(){
  $("#pageTitle").textContent="Consulta integral";
  $("#content").innerHTML='<div class="loading">Consolidando experiencia histórica…</div>';
  try{
    const snapshot=await loadSnapshot();
    const options=(rows,id,label)=>rows.map(x=>`<option value="${x[id]}">${escapeHtml(label(x))}</option>`).join("");
    $("#content").innerHTML=`<div class="hero"><h3>Consulta de personal</h3><p>Filtra por colaborador, cliente, unidad minera, proyecto, cargo o experiencia registrada.</p></div>
      <div class="filters">
        <label>Texto o DNI<input id="cq" placeholder="DNI, nombre, actividad o supervisor"></label>
        <label>Cliente<select id="cclient"><option value="">Todos</option>${options(snapshot.clients,"id_client",x=>x.name)}</select></label>
        <label>Unidad minera<select id="cunit"><option value="">Todas</option>${options(snapshot.units,"id_unit",x=>x.name)}</select></label>
        <label>Proyecto<select id="cproject"><option value="">Todos</option>${options(snapshot.projects,"id_project",x=>x.name)}</select></label>
        <label>Cargo<select id="cposition"><option value="">Todos</option>${options(snapshot.positions,"id_position",x=>x.name)}</select></label>
        <label>Desempeño<select id="cperformance"><option value="">Todos</option><option>BUENO</option><option>REGULAR</option><option>DEFICIENTE</option></select></label>
        <label>Certificación vigente<select id="ccert"><option value="">Todas</option>${options(snapshot.certification_types,"id_certification_type",x=>x.name)}</select></label>
        <div class="filter-actions"><button id="capply" class="primary">Consultar</button><button id="cclear" class="secondary">Limpiar</button></div>
      </div><div id="consultResults"></div>`;
    const apply=()=>renderConsultResults(snapshot);
    $("#capply").onclick=apply;$("#cclear").onclick=()=>{document.querySelectorAll(".filters input,.filters select").forEach(x=>x.value="");apply()};
    $("#cq").onkeydown=e=>{if(e.key==="Enter")apply()};apply();
  }catch(err){$("#content").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}
function renderConsultResults(snapshot){
  const query=normalizeText($("#cq").value),clientId=num($("#cclient").value),unitId=num($("#cunit").value),projectId=num($("#cproject").value),positionId=num($("#cposition").value),performance=normalizeText($("#cperformance").value),certId=num($("#ccert").value);
  const hasExperienceFilter=query||clientId||unitId||projectId||positionId||performance;
  let ids=new Set(snapshot.participations.filter(p=>{
    const ctx=projectContext(snapshot,p);
    const searchable=normalizeText([p.dni,p.collaborator,p.project,p.position,p.imported_activity,p.supervisor].join(" "));
    return (!query||searchable.includes(query))&&(!clientId||ctx.project.id_client===clientId)&&(!unitId||ctx.project.id_unit===unitId)&&(!projectId||p.id_project===projectId)&&(!positionId||p.id_position===positionId)&&(!performance||normalizeText(p.performance)===performance);
  }).map(p=>p.id_collaborator));
  if(!hasExperienceFilter)ids=new Set(snapshot.collaborators.map(c=>c.id_collaborator));
  if(certId){
    const certified=new Set(snapshot.certifications.filter(c=>c.id_certification_type===certId&&certValidity(c)==="VIGENTE").map(c=>c.id_collaborator));
    [...ids].forEach(id=>{if(!certified.has(id))ids.delete(id)});
  }
  const rows=snapshot.collaborators.filter(c=>ids.has(c.id_collaborator)&&String(c.status).toUpperCase()==="ACTIVO").map(c=>{
    const s=collaboratorStats(snapshot,c.id_collaborator);
    return {...c,experience_count:s.experiences.length,project_count:s.projects,total_days:s.days,average_rating:s.rating??"S/D"};
  }).sort((a,b)=>num(b.total_days)-num(a.total_days));
  $("#consultResults").innerHTML=`<div class="summary-strip"><div class="summary-item"><strong>${rows.length}</strong><span>colaboradores encontrados</span></div><div class="summary-item"><strong>${rows.reduce((a,b)=>a+num(b.experience_count),0)}</strong><span>experiencias relacionadas</span></div><div class="summary-item"><strong>${rows.reduce((a,b)=>a+num(b.project_count),0)}</strong><span>participaciones en proyectos</span></div><div class="summary-item"><strong>${rows.reduce((a,b)=>a+num(b.total_days),0)}</strong><span>días históricos registrados</span></div></div>
    <div class="table-card">${table(rows,[["dni","DNI"],["full_name","Colaborador"],["experience_count","Experiencias"],["project_count","Proyectos"],["total_days","Días"],["average_rating","Calificación"]],r=>`<button class="link-button" data-profile="${r.id_collaborator}">Ver ficha</button>`)}</div>`;
  document.querySelectorAll("[data-profile]").forEach(b=>b.onclick=()=>openCollaboratorProfile(snapshot,num(b.dataset.profile)));
}
async function renderRanking(){
  $("#pageTitle").textContent="Ranking de experiencia";$("#content").innerHTML='<div class="loading">Calculando ranking con la base central…</div>';
  try{
    const snapshot=await loadSnapshot();
    const rows=snapshot.collaborators.filter(c=>String(c.status).toUpperCase()==="ACTIVO").map(c=>{
      const s=collaboratorStats(snapshot,c.id_collaborator);
      return {...c,experience_count:s.experiences.length,project_count:s.projects,unit_count:s.units,total_days:s.days,good_count:s.good,average_rating:s.rating??"S/D"};
    }).filter(x=>x.experience_count).sort((a,b)=>num(b.total_days)-num(a.total_days)||num(b.average_rating)-num(a.average_rating)).map((x,i)=>({...x,rank:i+1}));
    $("#content").innerHTML=`<div class="hero"><h3>Ranking histórico</h3><p>Ordenado por días trabajados; la calificación promedio actúa como desempate. La disponibilidad y habilitación deben validarse antes de movilizar personal.</p></div>
      <div class="summary-strip"><div class="summary-item"><strong>${rows.length}</strong><span>personas con experiencia</span></div><div class="summary-item"><strong>${rows.reduce((a,b)=>a+b.experience_count,0)}</strong><span>experiencias evaluadas</span></div><div class="summary-item"><strong>${rows.reduce((a,b)=>a+b.project_count,0)}</strong><span>participaciones en proyectos</span></div><div class="summary-item"><strong>${rows.reduce((a,b)=>a+b.total_days,0)}</strong><span>días acumulados</span></div></div>
      <div class="table-card">${table(rows,[["rank","Posición"],["dni","DNI"],["full_name","Colaborador"],["total_days","Días"],["project_count","Proyectos"],["unit_count","Unidades"],["good_count","Desempeño bueno"],["average_rating","Calificación"]],r=>`<button class="link-button" data-profile="${r.id_collaborator}">Ver ficha</button>`)}</div>`;
    document.querySelectorAll("[data-profile]").forEach(b=>b.onclick=()=>openCollaboratorProfile(snapshot,num(b.dataset.profile)));
  }catch(err){$("#content").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}
async function renderPlanner(){
  $("#pageTitle").textContent="Planificador de cuadrillas";
  $("#content").innerHTML='<div class="loading">Preparando la base de candidatos…</div>';
  try{
    const snapshot=await loadSnapshot();
    const options=(rows,id,label)=>rows.map(x=>`<option value="${x[id]}">${escapeHtml(label(x))}</option>`).join("");
    $("#content").innerHTML=`<div class="hero"><h3>Preselección de cuadrilla</h3><p>Compara experiencia histórica, cargo, contexto operativo y certificaciones. El resultado es una propuesta para revisión, no una habilitación para movilización.</p></div>
      <div class="planner-grid">
        <section class="planner-card">
          <h4>Requerimiento operativo</h4>
          <div class="form-grid">
            <label class="wide">Actividad o alcance<input id="pactivity" placeholder="Ej.: mantenimiento de filtro prensa"></label>
            <label>Cliente<select id="pclient"><option value="">No restringir</option>${options(snapshot.clients,"id_client",x=>x.name)}</select></label>
            <label>Unidad minera<select id="punit"><option value="">No restringir</option>${options(snapshot.units,"id_unit",x=>x.name)}</select></label>
            <label>Proyecto de referencia<select id="pproject"><option value="">No restringir</option>${options(snapshot.projects,"id_project",x=>x.name)}</select></label>
            <label>Cargo requerido<select id="pposition"><option value="">Todos los cargos</option>${options(snapshot.positions,"id_position",x=>x.name)}</select></label>
            <label>Especialidad<select id="pspecialty"><option value="">Todas</option>${options(snapshot.specialties,"id_specialty",x=>x.name)}</select></label>
            <label>Certificación exigida<select id="pcertification"><option value="">No exigir</option>${options(snapshot.certification_types,"id_certification_type",x=>x.name)}</select></label>
            <label>Cantidad requerida<input id="pquantity" type="number" min="1" max="100" value="5"></label>
            <label>Fecha de inicio<input id="pstart" type="date"></label>
            <label>Fecha de fin<input id="pend" type="date"></label>
            <label>Turno<select id="pshift"><option>DÍA</option><option>NOCHE</option><option>AMBOS</option></select></label>
          </div>
          <div class="form-actions"><button id="pclear" class="secondary">Limpiar</button><button id="pcalculate" class="primary">Buscar candidatos</button></div>
        </section>
        <aside class="planner-note"><strong>Control previo a movilización</strong><p>Confirmar disponibilidad real, EMO, inducción de la unidad, SCTR, licencias y certificados aplicables. Una buena coincidencia histórica no reemplaza la habilitación documental.</p></aside>
      </div><div id="plannerResults"></div>`;
    $("#pcalculate").onclick=()=>renderPlannerResults(snapshot);
    $("#pclear").onclick=()=>renderPlanner();
  }catch(err){$("#content").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}
function renderPlannerResults(snapshot){
  const activity=normalizeText($("#pactivity").value);
  const clientId=num($("#pclient").value),unitId=num($("#punit").value),projectId=num($("#pproject").value);
  const positionId=num($("#pposition").value),specialtyId=num($("#pspecialty").value),certId=num($("#pcertification").value);
  const quantity=Math.max(1,num($("#pquantity").value)||1);
  const start=$("#pstart").value,end=$("#pend").value;
  if(start&&end&&start>end){toast("La fecha de inicio no puede ser posterior a la fecha de fin.",true);return}
  const selectedPosition=snapshot.positions.find(x=>x.id_position===positionId)||{};
  const candidates=snapshot.collaborators.filter(c=>String(c.status).toUpperCase()==="ACTIVO").map(c=>{
    const stats=collaboratorStats(snapshot,c.id_collaborator);
    const validCerts=stats.certifications.filter(x=>certValidity(x)==="VIGENTE");
    const matching=stats.experiences.filter(exp=>{
      const ctx=projectContext(snapshot,exp);
      const text=normalizeText([exp.imported_activity,exp.project,exp.position,exp.observations,exp.supervisor].join(" "));
      return (!activity||text.includes(activity))&&(!clientId||ctx.project.id_client===clientId)&&(!unitId||ctx.project.id_unit===unitId)&&(!projectId||exp.id_project===projectId)&&(!positionId||exp.id_position===positionId);
    });
    const positionMatch=!positionId||stats.experiences.some(x=>x.id_position===positionId);
    const specialtyMatch=!specialtyId||selectedPosition.id_specialty===specialtyId||stats.experiences.some(x=>(snapshot.positions.find(p=>p.id_position===x.id_position)||{}).id_specialty===specialtyId);
    const certificationMatch=!certId||validCerts.some(x=>x.id_certification_type===certId);
    if(!positionMatch||!specialtyMatch||!certificationMatch||!matching.length)return null;
    const relatedDays=matching.reduce((sum,x)=>sum+num(x.days_worked),0);
    const relatedRating=average(matching.flatMap(x=>[x.technical_rating,x.safety_rating,x.discipline_rating]));
    let score=Math.min(55,relatedDays/4)+Math.min(20,num(relatedRating)*4)+Math.min(15,matching.length*3)+(certId?10:Math.min(10,validCerts.length*2));
    score=Math.round(Math.min(100,score));
    return {...c,score,related_count:matching.length,related_days:relatedDays,average_rating:relatedRating??"S/D",valid_certifications:validCerts.length,selection_status:"PRESELECCIONADO"};
  }).filter(Boolean).sort((a,b)=>b.score-a.score||b.related_days-a.related_days).map((x,i)=>({...x,selection_order:i+1,selection_status:i<quantity?"PRESELECCIONADO":"RESERVA"}));
  const selected=candidates.slice(0,quantity);
  $("#plannerResults").innerHTML=`<div class="summary-strip"><div class="summary-item"><strong>${candidates.length}</strong><span>candidatos compatibles</span></div><div class="summary-item"><strong>${selected.length}/${quantity}</strong><span>posiciones preseleccionadas</span></div><div class="summary-item"><strong>${selected.reduce((a,b)=>a+b.related_days,0)}</strong><span>días de experiencia relacionada</span></div><div class="summary-item"><strong>${candidates.filter(x=>x.selection_status==="RESERVA").length}</strong><span>candidatos de reserva</span></div></div>
    ${selected.length<quantity?'<div class="planner-alert">La base no cubre toda la cantidad solicitada con los criterios actuales. Revisa el cargo, la certificación exigida o el alcance de búsqueda.</div>':""}
    <div class="table-card">${table(candidates,[["selection_order","Orden"],["selection_status","Condición"],["dni","DNI"],["full_name","Colaborador"],["score","Compatibilidad"],["related_count","Experiencias relacionadas"],["related_days","Días relacionados"],["average_rating","Calificación"],["valid_certifications","Certificaciones vigentes"]],r=>`<button class="link-button" data-planner-profile="${r.id_collaborator}">Ver ficha</button>`)}</div>
    <p class="planner-disclaimer">Resultado referencial calculado con la información registrada. Antes de confirmar la cuadrilla se debe validar disponibilidad, solapes de programación y habilitación documental.</p>`;
  document.querySelectorAll("[data-planner-profile]").forEach(b=>b.onclick=()=>openCollaboratorProfile(snapshot,num(b.dataset.plannerProfile)));
}
function openCollaboratorProfile(snapshot,id){
  const collaborator=snapshot.collaborators.find(x=>x.id_collaborator===id);if(!collaborator)return;
  const stats=collaboratorStats(snapshot,id);
  const expRows=stats.experiences.map(x=>{const ctx=projectContext(snapshot,x);return {...x,client_name:ctx.client.name||"",unit_name:ctx.unit.name||""}});
  const certRows=stats.certifications.map(x=>({...x,validity:certValidity(x)}));
  const displayCell=(row,key)=>key==="validity"?`<span class="${row.validity==="VENCIDA"?"expired-badge":row.validity==="INACTIVA"?"warning-badge":"badge"}">${row.validity}</span>`:cell(row,key);
  const compactTable=(rows,columns)=>rows.length?`<table><thead><tr>${columns.map(c=>`<th>${c[1]}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${columns.map(c=>`<td>${displayCell(r,c[0])}</td>`).join("")}</tr>`).join("")}</tbody></table>`:'<div class="empty">No existen registros.</div>';
  openModal("Ficha integral del colaborador",`<div class="profile-head"><div><h4>${escapeHtml(collaborator.full_name)}</h4><p>DNI: ${escapeHtml(collaborator.dni)} · Estado: ${escapeHtml(collaborator.status)}</p><p>${escapeHtml(collaborator.email||"Sin correo")} · ${escapeHtml(collaborator.phone||"Sin teléfono")}</p></div><div class="profile-kpis"><div class="profile-kpi"><strong>${stats.experiences.length}</strong><small>Experiencias</small></div><div class="profile-kpi"><strong>${stats.projects}</strong><small>Proyectos</small></div><div class="profile-kpi"><strong>${stats.days}</strong><small>Días</small></div><div class="profile-kpi"><strong>${stats.rating??"S/D"}</strong><small>Calificación</small></div></div></div>
    <h4 class="section-title">Experiencia histórica</h4><div class="table-card">${compactTable(expRows,[["client_name","Cliente"],["unit_name","Unidad"],["project","Proyecto"],["position","Cargo"],["start_date","Inicio"],["end_date","Fin"],["days_worked","Días"],["performance","Desempeño"]])}</div>
    <h4 class="section-title">Certificaciones</h4><div class="table-card">${compactTable(certRows,[["type_name","Certificación"],["level","Nivel"],["issuer","Entidad"],["expiration_date","Vencimiento"],["validity","Vigencia"]])}</div>
    <div class="form-actions"><button type="button" class="secondary" data-close-modal>Cerrar</button></div>`,async()=>{});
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
