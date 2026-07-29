const report50={snapshot:null,plans:[],enablements:[],availability:[],last:null};
const r50n=v=>Number(v)||0;
const r50t=v=>String(v??"").trim();
const r50u=v=>r50t(v).toUpperCase();
const r50d=v=>{const d=new Date(`${r50t(v).slice(0,10)}T00:00:00`);return Number.isNaN(d.getTime())?null:d};
function r50Options(rows,id,label){return `<option value="">Todos</option>${rows.map(x=>`<option value="${x[id]}">${escapeHtml(label(x))}</option>`).join("")}`}
function r50Bar(label,value,max,kind=""){return `<div class="bar-row"><span>${escapeHtml(label)}</span><div class="bar-track"><div class="bar-fill ${kind}" style="width:${max?Math.max(2,Math.round(value*100/max)):0}%"></div></div><strong>${value}</strong></div>`}
function r50Download(rows){
  const q=v=>`"${r50t(v).replaceAll('"','""')}"`,csv="\uFEFF"+rows.map(row=>row.map(q).join(";")).join("\r\n");
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  a.download=`Workforce_Planner_Indicadores_${new Date().toISOString().slice(0,10)}.csv`;a.click();URL.revokeObjectURL(a.href);
}
async function renderReports50(){
  $("#pageTitle").textContent="Reportes e indicadores";$("#content").innerHTML='<div class="loading">Consolidando información central…</div>';
  try{
    const [snapshot,plans,enablements,availability]=await Promise.all([request("/api/v1/derived/snapshot"),request("/api/v1/plans"),request("/api/v1/enablements"),request("/api/v1/availability")]);
    Object.assign(report50,{snapshot,plans,enablements,availability});
    $("#content").innerHTML=`<div class="hero"><h3>Control gerencial de dotación</h3><p>Cobertura, brechas, experiencia, desempeño y vigencias con trazabilidad al registro central.</p></div>
      <div class="filters"><label>Cliente<select id="r50client">${r50Options(snapshot.clients,"id_client",x=>`${x.code} · ${x.name}`)}</select></label>
      <label>Unidad minera<select id="r50unit">${r50Options(snapshot.units,"id_unit",x=>`${x.code} · ${x.name}`)}</select></label>
      <label>Proyecto<select id="r50project">${r50Options(snapshot.projects,"id_project",x=>`${x.code||""} · ${x.name}`)}</select></label>
      <label>Vencimientos próximos<select id="r50days"><option value="30">30 días</option><option value="60">60 días</option><option value="90">90 días</option></select></label>
      <div class="filter-actions report-actions"><button id="r50apply" class="primary">Actualizar</button><button id="r50export" class="secondary">Exportar CSV</button><button id="r50print" class="secondary">Imprimir / PDF</button></div></div><div id="r50body"></div>`;
    $("#r50client").onchange=r50Cascade;$("#r50unit").onchange=r50Cascade;$("#r50apply").onclick=renderReportBody50;$("#r50export").onclick=exportReport50;$("#r50print").onclick=()=>window.print();
    r50Cascade();renderReportBody50();
  }catch(err){$("#content").innerHTML=`<div class="empty">${escapeHtml(err.message)}</div>`}
}
function r50Cascade(){
  const s=report50.snapshot,client=r50n($("#r50client").value),unit=r50n($("#r50unit").value),oldUnit=$("#r50unit").value,oldProject=$("#r50project").value;
  const units=s.units.filter(x=>!client||x.id_client===client),projects=s.projects.filter(x=>(!client||x.id_client===client)&&(!unit||x.id_unit===unit));
  $("#r50unit").innerHTML=r50Options(units,"id_unit",x=>`${x.code} · ${x.name}`);if(units.some(x=>String(x.id_unit)===oldUnit))$("#r50unit").value=oldUnit;
  $("#r50project").innerHTML=r50Options(projects,"id_project",x=>`${x.code||""} · ${x.name}`);if(projects.some(x=>String(x.id_project)===oldProject))$("#r50project").value=oldProject;
}
function r50Data(){
  const s=report50.snapshot,client=r50n($("#r50client").value),unit=r50n($("#r50unit").value),project=r50n($("#r50project").value);
  const ids=new Set(s.projects.filter(p=>(!client||p.id_client===client)&&(!unit||p.id_unit===unit)&&(!project||p.id_project===project)).map(p=>p.id_project));
  const exp=s.participations.filter(x=>ids.has(x.id_project)&&r50u(x.status)!=="INACTIVO"),personIds=new Set(exp.map(x=>x.id_collaborator));
  const people=s.collaborators.filter(x=>personIds.has(x.id_collaborator)||(!client&&!unit&&!project));
  const today=r50d(new Date().toISOString()),limit=new Date(today);limit.setDate(limit.getDate()+r50n($("#r50days").value));
  const docs=report50.enablements.filter(x=>r50u(x.status)==="ACTIVO");
  const expired=docs.filter(x=>{const d=r50d(x.expiry_date);return d&&d<today}),near=docs.filter(x=>{const d=r50d(x.expiry_date);return d&&d>=today&&d<=limit});
  return {exp,people,expired,near};
}
async function renderReportBody50(){
  const d=r50Data(),days=d.exp.reduce((a,x)=>a+r50n(x.days_worked),0),ratings=d.exp.map(x=>Number(x.performance)).filter(Number.isFinite),avg=ratings.length?(ratings.reduce((a,b)=>a+b,0)/ratings.length).toFixed(1):"S/D";
  $("#r50body").innerHTML=`<p class="cutoff">Fecha de corte: ${new Date().toLocaleString("es-PE")} · La experiencia corresponde a registros históricos; la cobertura utiliza planes guardados.</p><div class="loading">Calculando cobertura de planes…</div>`;
  const saved=await Promise.all(report50.plans.filter(p=>["EN REVISION","APROBADO","EJECUTADO"].includes(p.status)).map(p=>request(`/api/v1/plans/${p.id_plan}`).catch(()=>null)));
  const details=[],statusCount={};report50.plans.forEach(p=>statusCount[p.status]=(statusCount[p.status]||0)+1);
  saved.filter(Boolean).forEach(p=>{const activities=p.snapshot?.activities||[],assignments=p.snapshot?.assignments||[];activities.forEach(x=>details.push({plan:p.code,status:p.status,activity:x.name||x.code,required:r50n(x.quantity),assigned:assignments.filter(y=>y.activity?.id===x.id).length}))});
  const required=details.reduce((a,x)=>a+x.required,0),assigned=details.reduce((a,x)=>a+x.assigned,0),vacancies=Math.max(0,required-assigned),coverage=required?Math.round(assigned*100/required):0;
  const byProject=new Map(),byPosition=new Map();d.exp.forEach(x=>{byProject.set(x.project,(byProject.get(x.project)||0)+r50n(x.days_worked));byPosition.set(x.position,(byPosition.get(x.position)||0)+1)});
  const topP=[...byProject].sort((a,b)=>b[1]-a[1]).slice(0,8),topC=[...byPosition].sort((a,b)=>b[1]-a[1]).slice(0,8);
  const planRows=details.map(x=>({...x,vacancies:Math.max(0,x.required-x.assigned),coverage:x.required?`${Math.round(x.assigned*100/x.required)}%`:"0%"}));
  $("#r50body").innerHTML=`<p class="cutoff">Fecha de corte: ${new Date().toLocaleString("es-PE")} · La experiencia corresponde a registros históricos; la cobertura utiliza planes guardados.</p>
    <div class="cards">${metric("Colaboradores analizados",d.people.length)}${metric("Experiencias",d.exp.length)}${metric("Días históricos",days)}${metric("Desempeño promedio",avg)}${metric("Cobertura de planes",`${coverage}%`)}${metric("Vacantes",vacancies)}${metric("Documentos vencidos",d.expired.length)}${metric(`Vencen en ${$("#r50days").value} días`,d.near.length)}</div>
    <div class="report-grid"><section class="report-panel"><h4>Días de experiencia por proyecto</h4>${topP.length?topP.map(x=>r50Bar(x[0]||"Sin proyecto",x[1],Math.max(...topP.map(y=>y[1])))).join(""):'<div class="empty">Sin experiencias para el filtro.</div>'}</section>
    <section class="report-panel"><h4>Participaciones por cargo</h4>${topC.length?topC.map(x=>r50Bar(x[0]||"Sin cargo",x[1],Math.max(...topC.map(y=>y[1])))).join(""):'<div class="empty">Sin cargos para el filtro.</div>'}</section>
    <section class="report-panel"><h4>Estado de planificaciones</h4>${Object.entries(statusCount).map(x=>r50Bar(x[0],x[1],Math.max(...Object.values(statusCount)))).join("")||'<div class="empty">No existen planes guardados.</div>'}<p class="report-note">Los borradores no generan demanda de cobertura.</p></section>
    <section class="report-panel"><h4>Vigencia documental</h4>${r50Bar("Vencidos",d.expired.length,Math.max(1,d.expired.length+d.near.length),"danger")}${r50Bar("Próximos",d.near.length,Math.max(1,d.expired.length+d.near.length),"warn")}</section>
    <section class="report-panel wide"><h4>Cobertura por actividad</h4><div class="table-card">${table(planRows,[["plan","Plan"],["status","Estado"],["activity","Actividad"],["required","Requeridos"],["assigned","Asignados"],["vacancies","Vacantes"],["coverage","Cobertura"]])}</div></section>
    <section class="report-panel wide"><h4>Documentos vencidos o próximos</h4><div class="table-card">${table([...d.expired.map(x=>({...x,condition:"VENCIDO"})),...d.near.map(x=>({...x,condition:"POR VENCER"}))],[["dni","DNI"],["collaborator","Colaborador"],["enablement_type","Documento"],["unit","Unidad"],["expiry_date","Vencimiento"],["condition","Condición"]])}</div></section></div>`;
  report50.last={d,planRows,coverage,vacancies,days,avg};
}
function exportReport50(){
  const r=report50.last;if(!r){toast("Primero actualiza los indicadores.",true);return}
  r50Download([["REPORTE GERENCIAL WORKFORCE PLANNER"],["Fecha de corte",new Date().toLocaleString("es-PE")],["Colaboradores",r.d.people.length],["Experiencias",r.d.exp.length],["Días históricos",r.days],["Desempeño promedio",r.avg],["Cobertura",`${r.coverage}%`],["Vacantes",r.vacancies],["Documentos vencidos",r.d.expired.length],["Próximos a vencer",r.d.near.length],[],["Plan","Estado","Actividad","Requeridos","Asignados","Vacantes","Cobertura"],...r.planRows.map(x=>[x.plan,x.status,x.activity,x.required,x.assigned,x.vacancies,x.coverage]),[],["DNI","Colaborador","Documento","Unidad","Vencimiento","Condición"],...r.d.expired.map(x=>[x.dni,x.collaborator,x.enablement_type,x.unit,x.expiry_date,"VENCIDO"]),...r.d.near.map(x=>[x.dni,x.collaborator,x.enablement_type,x.unit,x.expiry_date,"POR VENCER"])]);toast("Reporte CSV generado.");
}
