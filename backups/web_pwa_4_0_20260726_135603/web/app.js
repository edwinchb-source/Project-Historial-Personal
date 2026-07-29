const $ = (s) => document.querySelector(s);
const state = {access:"",refresh:"",user:null,section:"dashboard",installPrompt:null};
const sections = {
  clientes:{title:"Clientes",endpoint:"/api/v1/catalogs/clientes",columns:[["code","Código"],["name","Cliente"],["legal_name","Razón social"],["tax_id","RUC"],["status","Estado"]]},
  unidades:{title:"Unidades mineras",endpoint:"/api/v1/catalogs/unidades",columns:[["code","Código"],["name","Unidad minera"],["department","Departamento"],["province","Provincia"],["district","Distrito"],["status","Estado"]]},
  contratos:{title:"Contratos",endpoint:"/api/v1/catalogs/contratos",columns:[["code","Código"],["name","Contrato"],["contract_type","Tipo"],["start_date","Inicio"],["end_date","Fin"],["status","Estado"]]},
  proyectos:{title:"Proyectos",endpoint:"/api/v1/projects",columns:[["code","Código"],["name","Proyecto"],["unit_name","Unidad"],["contract_name","Contrato"],["start_date","Inicio"],["status","Estado"]]},
  colaboradores:{title:"Colaboradores",endpoint:"/api/v1/collaborators",columns:[["dni","DNI"],["full_name","Colaborador"],["email","Correo"],["phone","Teléfono"],["status","Estado"]]}
};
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
  if(!response.ok)throw new Error(body.detail||"No fue posible completar la operación.");
  return body;
}
function toast(message,error=false){const t=$("#toast");t.textContent=message;t.className=`toast show${error?" error":""}`;clearTimeout(t._timer);t._timer=setTimeout(()=>t.className="toast",3500)}
async function health(){
  const box=$(".connection");
  try{const h=await fetch("/api/v1/health").then(r=>r.json());box.className="connection online";$("#connectionText").textContent=`Servidor central conectado · ${h.database_engine||"PostgreSQL"}`}
  catch{box.className="connection offline";$("#connectionText").textContent="Servidor central no disponible"}
}
$("#loginForm").addEventListener("submit",async(e)=>{
  e.preventDefault();const button=$("#loginButton");button.disabled=true;button.textContent="Ingresando…";
  try{
    const data=await request("/api/v1/auth/login",{method:"POST",body:JSON.stringify({
      username:$("#username").value.trim(),password:$("#password").value,
      device:{code:deviceCode(),name:navigator.userAgentData?.platform||"Navegador web",operating_system:navigator.userAgent,app_version:"Web/PWA 4.0"}
    })});
    state.access=data.access_token;state.refresh=data.refresh_token;state.user=data.user;
    sessionStorage.setItem("mainin_session",JSON.stringify({access:state.access,refresh:state.refresh,user:state.user}));
    enterApp();
  }catch(err){toast(err.message,true)}
  finally{button.disabled=false;button.textContent="Ingresar"}
});
function enterApp(){
  $("#loginView").classList.add("hidden");$("#appView").classList.remove("hidden");
  $("#userName").textContent=[state.user?.nombres,state.user?.apellidos].filter(Boolean).join(" ")||state.user?.usuario||"Usuario";
  $("#userRole").textContent=state.user?.rol||"";renderDashboard();
}
async function logout(remote=true){
  if(remote&&state.refresh){try{await request("/api/v1/auth/logout",{method:"POST",body:JSON.stringify({refresh_token:state.refresh})})}catch{}}
  state.access="";state.refresh="";state.user=null;sessionStorage.removeItem("mainin_session");
  $("#appView").classList.add("hidden");$("#loginView").classList.remove("hidden");$("#password").value="";
}
$("#logoutButton").addEventListener("click",()=>logout());
$("#menuButton").addEventListener("click",()=>$("#sidebar").classList.toggle("open"));
$("#nav").addEventListener("click",(e)=>{
  const b=e.target.closest("[data-section]");if(!b)return;
  document.querySelectorAll("#nav button").forEach(x=>x.classList.remove("active"));b.classList.add("active");
  $("#sidebar").classList.remove("open");state.section=b.dataset.section;
  b.dataset.section==="dashboard"?renderDashboard():renderList(b.dataset.section);
});
async function renderDashboard(){
  $("#pageTitle").textContent="Panel general";$("#content").innerHTML='<div class="loading">Consultando la operación central…</div>';
  try{
    const h=await request("/api/v1/health");
    $("#content").innerHTML=`<div class="hero"><h3>Base histórica de personal</h3><p>Información centralizada para consultas, asignación de cuadrillas y seguimiento de experiencia.</p></div>
      <div class="cards">
        ${metric("Clientes",h.central_clients)}${metric("Proyectos",h.central_projects)}
        ${metric("Colaboradores",h.central_collaborators)}${metric("Experiencias",h.central_participations)}
        ${metric("Certificaciones",h.central_certifications)}${metric("Equipos técnicos",h.central_equipment)}
        ${metric("Actividades técnicas",h.central_technical_activities)}${metric("Estado",h.status==="ok"?"Conectado":"Revisar")}
      </div>`;
  }catch(err){$("#content").innerHTML=`<div class="empty">${err.message}</div>`}
}
function metric(label,value){return `<article class="card"><small>${label}</small><div class="metric">${value??0}</div></article>`}
async function renderList(key,q=""){
  const s=sections[key];$("#pageTitle").textContent=s.title;
  $("#content").innerHTML=`<div class="toolbar"><input id="search" placeholder="Buscar por código o nombre" value="${escapeHtml(q)}"><button id="searchButton" class="secondary">Buscar</button><button id="refreshButton" class="secondary">Actualizar</button></div><div id="tableHost" class="table-card"><div class="loading">Cargando registros…</div></div>`;
  $("#searchButton").onclick=()=>renderList(key,$("#search").value.trim());$("#refreshButton").onclick=()=>renderList(key,$("#search").value.trim());
  $("#search").onkeydown=(e)=>{if(e.key==="Enter")renderList(key,e.target.value.trim())};
  try{
    const rows=await request(`${s.endpoint}?q=${encodeURIComponent(q)}`);
    $("#tableHost").innerHTML=table(rows,s.columns);
  }catch(err){$("#tableHost").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}
function table(rows,columns){
  if(!rows.length)return '<div class="empty">No se encontraron registros.</div>';
  return `<table><thead><tr>${columns.map(c=>`<th>${c[1]}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${columns.map(c=>`<td>${cell(r,c[0])}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}
function cell(row,key){
  let value=row[key];if(key==="full_name"&&!value)value=[row.first_names,row.paternal_last_name,row.maternal_last_name].filter(Boolean).join(" ");
  if(key==="status")return `<span class="badge">${escapeHtml(value||"")}</span>`;
  return escapeHtml(value??"");
}
function escapeHtml(value){return String(value).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"}[c]))}
window.addEventListener("beforeinstallprompt",(e)=>{e.preventDefault();state.installPrompt=e;$("#installButton").classList.remove("hidden")});
$("#installButton").addEventListener("click",async()=>{if(!state.installPrompt)return;state.installPrompt.prompt();await state.installPrompt.userChoice;state.installPrompt=null;$("#installButton").classList.add("hidden")});
if("serviceWorker"in navigator)window.addEventListener("load",()=>navigator.serviceWorker.register("/sw.js"));
try{const saved=JSON.parse(sessionStorage.getItem("mainin_session"));if(saved?.access){Object.assign(state,saved);enterApp()}}catch{}
health();
