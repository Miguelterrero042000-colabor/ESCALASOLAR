// === STATE ===
var S = { user: null, module: null, project: null, notifs: [], _allProy: [] };

// === API HELPER ===
async function api(url, opts) {
  try {
    const r = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...opts });
    return await r.json();
  } catch (e) { console.error(e); return { error: e.message }; }
}
const GET = (url) => api(url);
const POST = (url, data) => api(url, { method: 'POST', body: JSON.stringify(data) });
const PUT = (url, data) => api(url, { method: 'PUT', body: JSON.stringify(data) });

// === DOM HELPERS ===
const $ = id => document.getElementById(id);
const show = el => el.style.display = '';
const hide = el => el.style.display = 'none';

function badgeColor(v) {
  const m = {'Completado':'#16a34a','En Proceso':'#2563eb','Pendiente':'#94a3b8','N/A':'#d1d5db','En Ejecución':'#2563eb','En Diseño':'#7c3aed','En Cola':'#94a3b8','Pausado':'#f59e0b','Cancelado':'#dc2626','Comisionamiento':'#0891b2','Aprobado':'#16a34a','Despachado':'#16a34a','Rechazado':'#dc2626','Instalado':'#16a34a','Solicitado':'#f59e0b','En Compra':'#f59e0b','En Tránsito':'#2563eb','Recibido':'#16a34a','Disponible':'#16a34a','Parcial':'#f59e0b','No Disponible':'#dc2626','En Almacén':'#0891b2','Aprobado Ing':'#7c3aed','Aprobado Ger':'#2563eb','En Revisión Stock':'#f59e0b'};
  return m[v] || '#94a3b8';
}
function badge(t, sm) {
  if (!t || t === '' || t === 'None') return '<span class="badge badge-sm" style="background:#f1f5f9;color:#94a3b8">—</span>';
  const c = badgeColor(t);
  return `<span class="badge${sm?' badge-sm':''}" style="background:${c}18;color:${c}">${t}</span>`;
}
function boolBadge(v) { return badge(v ? 'Sí' : 'No', true); }
function row(l, v, isBadge) {
  const val = isBadge ? badge(String(v), true) : `<span class="row-value">${v || '—'}</span>`;
  return `<div class="row"><span class="row-label">${l}</span>${val}</div>`;
}
function fmtDate(d) { return d && d !== 'None' ? String(d).substring(0, 16) : '—'; }

// === LOGIN ===
async function doLogin() {
  const name = $('loginName').value.trim(), pass = $('loginPass').value.trim();
  if (!name || !pass) { $('loginError').textContent = 'Ingresa nombre y contraseña'; show($('loginError')); return; }
  $('loginBtn').disabled = true; $('loginBtn').textContent = 'Entrando...';
  const r = await POST('/api/login', { nombre: name, contrasena: pass });
  $('loginBtn').disabled = false; $('loginBtn').textContent = 'Entrar';
  if (r.success) { S.user = r; initApp(); }
  else { $('loginError').textContent = r.error; show($('loginError')); }
}
async function doLogout() { await POST('/api/logout', {}); S.user = null; hide($('appScreen')); $('appScreen').classList.remove('active'); show($('loginScreen')); $('loginPass').value = ''; }

// === INIT ===
async function initApp() {
  hide($('loginScreen')); $('appScreen').classList.add('active'); show($('appScreen'));
  $('headerUser').textContent = `${S.user.nombre} · ${S.user.rol}`;
  buildNav();
  const notifs = await GET('/api/notificaciones');
  if (Array.isArray(notifs)) S.notifs = notifs;
  navigateTo(S.user.accesos[0]);
}

// === NAV ===
const NAV = {dashboard:{icon:'◉',label:'Dashboard'},proyectos:{icon:'▤',label:'Proyectos'},ot:{icon:'✎',label:'Of. Técnica'},ing:{icon:'⚙',label:'Ingeniero'},tec:{icon:'🔧',label:'Técnico'},almacen:{icon:'📦',label:'Almacén'},comunicados:{icon:'📢',label:'Avisos'},accesos:{icon:'🔑',label:'Accesos'}};
function buildNav() {
  $('navBar').innerHTML = S.user.accesos.map(m => {
    const c = NAV[m]; if (!c) return '';
    return `<div class="nav-item" data-mod="${m}" onclick="navigateTo('${m}')"><span class="nav-icon">${c.icon}</span><span class="nav-label">${c.label}</span></div>`;
  }).join('');
}
function navigateTo(mod) {
  S.module = mod; S.project = null;
  document.querySelectorAll('.nav-item').forEach(el => el.classList.toggle('active', el.dataset.mod === mod));
  document.querySelectorAll('.module').forEach(el => el.classList.remove('active'));
  const t = $('mod-' + mod); if (t) { t.classList.add('active'); loadModule(mod); }
}
function refreshModule() { if (S.module) loadModule(S.module); }
function loadModule(mod) {
  $('mod-' + mod).innerHTML = '<div class="loader">Cargando...</div>';
  ({dashboard: loadDashboard, proyectos: loadProyectos, ot: loadOT, ing: loadIng, tec: loadTec, almacen: loadAlmacen, comunicados: loadComunicados, accesos: loadAccesos})[mod]?.();
}

// === PROYECTOS ===
async function loadProyectos() {
  const data = await GET('/api/proyectos');
  if (data.error) { $('mod-proyectos').innerHTML = `<div class="error-msg">${data.error}</div>`; return; }
  S._allProy = data;
  let h = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px"><div class="page-title" style="margin-bottom:0">Proyectos</div>`;
  if (S.user.rol === 'gerencia') h += `<button class="btn btn-primary btn-sm" onclick="showNuevoProyecto()">+ Nuevo</button>`;
  h += `</div><input id="searchP" class="input" placeholder="🔍 Buscar..." oninput="filtrarProy()" style="margin-bottom:12px"><div id="proyList">${renderProyCards(data)}</div>`;
  $('mod-proyectos').innerHTML = h;
}
function renderProyCards(list) {
  if (!list.length) return '<div class="empty">Sin proyectos</div>';
  return list.map(p => `<div class="card card-clickable" onclick="openProy('${p.proyecto_id}')">
    <div style="display:flex;justify-content:space-between;align-items:flex-start">
    <div><div style="font-size:11px;color:var(--gray)">${p.proyecto_id}</div>
    <div style="font-size:15px;font-weight:600;color:var(--dg)">${p.nombre}</div>
    <div style="font-size:12px;color:var(--gray);margin-top:2px">${p.cliente} · ${p.ubicacion}</div></div>
    ${badge(p.estado_general)}</div>
    <div style="display:flex;gap:12px;margin-top:10px;font-size:12px;color:var(--gray)">
    <span>⚡ ${p.potencia_pico} kWp</span><span>📅 ${fmtDate(p.fecha_entrega_compromiso)}</span></div></div>`).join('');
}
function filtrarProy() {
  const q = $('searchP').value.toLowerCase();
  const f = S._allProy.filter(p => !q || [p.proyecto_id,p.nombre,p.cliente,p.ubicacion,p.estado_general].some(v => (v||'').toLowerCase().includes(q)));
  $('proyList').innerHTML = renderProyCards(f);
}
async function openProy(pid) {
  $('mod-proyectos').innerHTML = '<div class="loader">Cargando...</div>';
  const r = await GET(`/api/proyectos/${pid}`);
  const p = r.proyecto, obs = r.observaciones || [];
  let h = `<span class="back-link" onclick="loadProyectos()">← Volver</span>`;
  h += `<div style="font-size:18px;font-weight:700;color:var(--dg);margin-bottom:4px">${p.nombre}</div>`;
  h += `<div style="display:flex;gap:8px;margin-bottom:16px">${badge(p.estado_general)}${badge(p.tipo_sistema)}</div>`;
  h += `<div class="card"><div class="section-title">Datos generales</div>`;
  h += row('ID', p.proyecto_id) + row('Cliente', p.cliente) + row('Ubicación', p.ubicacion);
  h += row('Potencia pico', p.potencia_pico + ' kWp') + row('Potencia nominal', p.potencia_nominal + ' kW');
  h += row('Paneles', p.cant_paneles) + row('Inversores', p.cant_inversores);
  h += row('Estructura', p.tipo_estructura) + row('Techo', p.tipo_techo);
  if (p.condiciones_especiales) h += row('Condiciones', p.condiciones_especiales);
  h += `</div>`;
  h += `<div class="card"><div class="section-title">Fechas y estado</div>`;
  h += row('Paso a Obra', fmtDate(p.fecha_paso_obra)) + row('Entrega compromiso', fmtDate(p.fecha_entrega_compromiso));
  if (S.user.rol === 'gerencia') {
    h += `<div class="row row-editable" onclick="cambiarEstado('${p.proyecto_id}','estado_general')"><span class="row-label">Estado general</span>${badge(p.estado_general,true)}</div>`;
    h += `<div class="row row-editable" onclick="cambiarEstado('${p.proyecto_id}','estado_medidor')"><span class="row-label">Medidor</span>${badge(p.estado_medidor,true)}</div>`;
    h += `<div class="row row-editable" onclick="cambiarEstado('${p.proyecto_id}','estado_materiales')"><span class="row-label">Materiales</span>${badge(p.estado_materiales,true)}</div>`;
  } else {
    h += row('Estado', p.estado_general, true) + row('Medidor', p.estado_medidor, true) + row('Materiales', p.estado_materiales, true);
  }
  h += row('Responsable OT', p.responsable_ot) + row('Ingeniero', p.responsable_ing) + row('Encargado', p.encargado_campo);
  if (S.user.rol === 'gerencia') {
    h += `<div class="action-row" style="flex-wrap:wrap;margin-top:8px">
      <button class="btn btn-sm btn-secondary" onclick="asignarResp('${p.proyecto_id}','responsable_ot','ot')">Asignar OT</button>
      <button class="btn btn-sm btn-secondary" onclick="asignarResp('${p.proyecto_id}','responsable_ing','ingeniero')">Asignar Ing.</button>
      <button class="btn btn-sm btn-secondary" onclick="asignarResp('${p.proyecto_id}','encargado_campo','tecnico')">Asignar Enc.</button></div>`;
  }
  h += row('Últ. actualización', fmtDate(p.ultima_actualizacion)) + `</div>`;
  // Observaciones
  h += `<div class="section-title">Observaciones (${obs.length})</div>`;
  obs.forEach(o => { h += `<div class="card card-accent"><div style="font-size:11px;color:var(--gray)">${fmtDate(o.fecha)} — ${o.autor}</div><div style="font-size:13px;margin-top:4px">${o.texto}</div></div>`; });
  if (S.user.rol === 'gerencia') h += `<div style="display:flex;gap:8px"><input id="newObs" class="input" placeholder="Nueva observación..." style="margin-bottom:0;flex:1"><button class="btn btn-primary btn-sm" onclick="enviarObs('${p.proyecto_id}')">Enviar</button></div>`;
  $('mod-proyectos').innerHTML = h;
}
async function enviarObs(pid) { const t = $('newObs').value.trim(); if (!t) return; await POST('/api/observaciones', {proyecto_id:pid,texto:t}); openProy(pid); }
async function cambiarEstado(pid, campo) {
  const opts = {estado_general:['En Cola','En Diseño','En Ejecución','Comisionamiento','Completado','Pausado','Cancelado'], estado_medidor:['Pendiente','Solicitado','En Proceso','Instalado'], estado_materiales:['Pendiente','En Revisión Stock','En Compra','En Tránsito','Recibido']};
  const list = opts[campo]; if (!list) return;
  const sel = prompt(list.map((e,i)=>`${i+1} = ${e}`).join('\n')+'\n\nNúmero:');
  if (!sel || !list[parseInt(sel)-1]) return;
  await PUT(`/api/proyectos/${pid}`, {[campo]: list[parseInt(sel)-1]}); openProy(pid);
}
async function asignarResp(pid, campo, rol) {
  const r = await GET(`/api/usuarios/${rol}`);
  const list = r.map(u => u.nombre);
  const sel = prompt(list.map((n,i)=>`${i+1} = ${n}`).join('\n')+'\n\nNúmero:');
  if (!sel || !list[parseInt(sel)-1]) return;
  await POST(`/api/proyectos/${pid}/asignar`, {campo, nombre: list[parseInt(sel)-1]}); openProy(pid);
}
async function showNuevoProyecto() {
  const cfg = await GET('/api/config');
  const tipos = cfg.tipos_sistema || ['Residencial','Comercial','Industrial'];
  let h = `<span class="back-link" onclick="loadProyectos()">← Volver</span><div class="page-title">Nuevo proyecto</div><div class="card">`;
  h += `<label class="field-label">Nombre</label><input id="np_nombre" class="input" placeholder="Ej: Residencial García">`;
  h += `<label class="field-label">Cliente</label><input id="np_cliente" class="input">`;
  h += `<label class="field-label">Ubicación</label><input id="np_ubicacion" class="input">`;
  h += `<label class="field-label">Tipo</label><select id="np_tipo" class="select">${tipos.map(t=>`<option>${t}</option>`).join('')}</select>`;
  h += `<label class="field-label">Potencia pico (kWp)</label><input id="np_ppico" class="input" type="number" step="0.1">`;
  h += `<label class="field-label">Potencia nominal (kW)</label><input id="np_pnom" class="input" type="number" step="0.1">`;
  h += `<label class="field-label">Paneles</label><input id="np_paneles" class="input" type="number">`;
  h += `<label class="field-label">Inversores</label><input id="np_inversores" class="input" type="number">`;
  h += `<label class="field-label">Estructura</label><input id="np_estr" class="input">`;
  h += `<label class="field-label">Techo</label><input id="np_techo" class="input">`;
  h += `<label class="field-label">Condiciones especiales</label><textarea id="np_cond" class="input" rows="2"></textarea>`;
  h += `<label class="field-label">Fecha Paso a Obra</label><input id="np_fpo" class="input" type="date" value="${new Date().toISOString().split('T')[0]}">`;
  h += `<label class="field-label">Fecha entrega compromiso</label><input id="np_fec" class="input" type="date">`;
  h += `<button class="btn btn-primary btn-full" style="margin-top:14px" onclick="crearProy()">Crear proyecto</button></div>`;
  $('mod-proyectos').innerHTML = h;
}
async function crearProy() {
  const d = {nombre:$('np_nombre').value,cliente:$('np_cliente').value,ubicacion:$('np_ubicacion').value,tipo_sistema:$('np_tipo').value,potencia_pico:$('np_ppico').value,potencia_nominal:$('np_pnom').value,cant_paneles:$('np_paneles').value,cant_inversores:$('np_inversores').value,tipo_estructura:$('np_estr').value,tipo_techo:$('np_techo').value,condiciones_especiales:$('np_cond').value,fecha_paso_obra:$('np_fpo').value,fecha_entrega_compromiso:$('np_fec').value};
  if (!d.nombre||!d.cliente){alert('Nombre y cliente obligatorios');return;}
  const r = await POST('/api/proyectos', d);
  if (r.success) { alert('Proyecto creado: '+r.id); loadProyectos(); } else alert(r.error||'Error');
}

// === DASHBOARD ===
async function loadDashboard() {
  const d = await GET('/api/dashboard');
  if (d.error) { $('mod-dashboard').innerHTML = `<div class="error-msg">${d.error}</div>`; return; }
  let h = '<div class="page-title">Dashboard</div>';
  if (S.notifs.length) S.notifs.forEach(n => { h += `<div class="alert-banner${n.tipo==='danger'?' alert-danger':''}" onclick="navigateTo('${n.modulo||'dashboard'}')">${n.tipo==='danger'?'🚨':'⚠️'} ${n.texto}</div>`; });
  h += `<div class="kpi-grid">
    <div class="kpi-card"><div class="kpi-value" style="color:var(--dg)">${d.activos}</div><div class="kpi-label">Activos</div></div>
    <div class="kpi-card"><div class="kpi-value" style="color:#16a34a">${d.completados}</div><div class="kpi-label">Completados</div></div>
    <div class="kpi-card"><div class="kpi-value" style="color:var(--mg)">${d.total_fijos}F + ${d.total_moviles}M</div><div class="kpi-label">Personal campo</div></div>
    <div class="kpi-card"><div class="kpi-value" style="color:${d.sol_pendientes>0?'var(--amber)':'#16a34a'}">${d.sol_pendientes}</div><div class="kpi-label">Sol. pendientes</div></div></div>`;
  if (d.atrasados > 0) h += `<div class="alert-banner alert-danger">🚨 ${d.atrasados} proyecto(s) atrasado(s)</div>`;
  h += `<div class="card"><div class="section-title">Por estado</div>`;
  const mx = Math.max(...Object.values(d.por_estado), 1);
  Object.entries(d.por_estado).forEach(([e,c]) => { h += `<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px"><div style="width:90px;font-size:12px;color:var(--gray)">${e}</div><div style="flex:1;background:var(--light);border-radius:6px;height:22px">${c>0?`<div style="background:${badgeColor(e)};border-radius:6px;height:22px;width:${(c/mx)*100}%;display:flex;align-items:center;justify-content:center;min-width:24px"><span style="color:#fff;font-size:11px;font-weight:700">${c}</span></div>`:''}</div></div>`; });
  h += '</div>';
  h += `<div class="card"><div class="section-title">Proyectos activos</div>`;
  d.proyectos_activos.forEach(p => {
    const atr = p.dias_restantes!==null && p.dias_restantes<0;
    h += `<div style="padding:8px 0;border-bottom:1px solid var(--light)"><div style="display:flex;justify-content:space-between"><div><span style="font-size:12px;font-weight:600">${p.id}</span> <span style="font-size:12px">${p.nombre}</span></div>${badge(p.estado,true)}</div>`;
    h += `<div style="font-size:11px;color:var(--gray);margin-top:4px">📍 ${p.etapa_actual} · 👷 ${p.encargado}</div>`;
    if (p.dias_restantes!==null) h += `<div style="font-size:11px;color:${atr?'var(--red)':'var(--gray)'};font-weight:${atr?600:400};margin-top:2px">${atr?`⚠ ATRASADO ${Math.abs(p.dias_restantes)} días`:p.dias_restantes+' días para entrega'}</div>`;
    h += '</div>';
  });
  h += '</div>';
  h += `<div class="card"><div class="section-title">Historial reciente</div>`;
  (d.historial||[]).forEach(hi => { h += `<div style="padding:6px 0;border-bottom:1px solid var(--light)"><div style="display:flex;justify-content:space-between"><span style="font-size:11px;font-weight:600;color:var(--mg)">${hi.proyecto_id||''}</span><span style="font-size:10px;color:var(--gray)">${fmtDate(hi.fecha)}</span></div><div style="font-size:12px;margin-top:2px">${hi.descripcion}</div><div style="font-size:10px;color:var(--gray)">por ${hi.usuario}</div></div>`; });
  h += '</div>';
  $('mod-dashboard').innerHTML = h;
}

// === OFICINA TÉCNICA ===
async function loadOT() {
  const data = await GET('/api/ot');
  let h = '<div class="page-title">Oficina Técnica</div>';
  data.forEach(ot => {
    h += `<div class="card card-clickable" onclick="openOT('${ot.proyecto_id}')"><div style="display:flex;justify-content:space-between"><div><div style="font-size:11px;color:var(--gray)">${ot.proyecto_id}</div><div style="font-size:15px;font-weight:600;color:var(--dg)">${ot.nombre_proyecto}</div></div>${badge(ot.liberado_ingenieria?'Completado':'En Proceso',true)}</div></div>`;
  });
  $('mod-ot').innerHTML = h;
}
async function openOT(pid) {
  $('mod-ot').innerHTML = '<div class="loader">Cargando...</div>';
  const r = await GET(`/api/ot/${pid}`);
  const ot = r.ot, planos = r.planos||[], cambios = r.cambios||[];
  const comp = planos.filter(p=>p.estado==='Completado').length, total = planos.length||1, pct = Math.round((comp/total)*100);
  const canEdit = ['ot','gerencia'].includes(S.user.rol);
  let h = `<span class="back-link" onclick="loadOT()">← Volver</span>`;
  h += `<div style="font-size:18px;font-weight:700;color:var(--dg);margin-bottom:16px">${ot.nombre_proyecto}</div>`;
  h += `<div class="card"><div class="section-title">Levantamiento</div>`;
  if (canEdit) {
    h += `<div class="row row-editable" onclick="editOTFecha('${pid}','fecha_lev_programada','Fecha programada')"><span class="row-label">Fecha programada</span><span class="row-value">${fmtDate(ot.fecha_lev_programada)} ✎</span></div>`;
    h += `<div class="row row-editable" onclick="editOTFecha('${pid}','fecha_lev_real','Fecha real')"><span class="row-label">Fecha real</span><span class="row-value">${fmtDate(ot.fecha_lev_real)} ✎</span></div>`;
    h += `<div class="row row-editable" onclick="toggleOT('${pid}','archivos_en_carpeta',${ot.archivos_en_carpeta})"><span class="row-label">Archivos en carpeta</span>${boolBadge(ot.archivos_en_carpeta)}</div>`;
    h += `<div class="row row-editable" onclick="toggleOT('${pid}','docs_para_diseno',${ot.docs_para_diseno})"><span class="row-label">Docs para diseño</span>${boolBadge(ot.docs_para_diseno)}</div>`;
  } else {
    h += row('Fecha programada', fmtDate(ot.fecha_lev_programada)) + row('Fecha real', fmtDate(ot.fecha_lev_real));
    h += row('Archivos', ot.archivos_en_carpeta?'Sí':'No', true) + row('Docs diseño', ot.docs_para_diseno?'Sí':'No', true);
  }
  h += '</div>';
  h += `<div class="card"><div class="section-title">Planos (${comp}/${total})</div><div class="progress-bar" style="margin-bottom:12px"><div class="progress-fill" style="width:${pct}%"></div></div>`;
  planos.forEach(p => {
    if (canEdit) h += `<div class="row row-editable" onclick="editPlano(${p.id},'${pid}')"><span class="row-label">${p.tipo_plano}</span>${badge(p.estado,true)}</div>`;
    else h += row(p.tipo_plano, p.estado, true);
  });
  h += '</div>';
  h += `<div class="card"><div class="section-title">Aprobaciones</div>`;
  h += row('Aprob. coordinador', ot.aprob_coordinador?'Sí':'No', true);
  h += row('Aprob. gerente', ot.aprob_gerente?'Sí':'No', true);
  h += row('Revisión ingeniero', ot.revision_ingeniero?'Sí':'No', true);
  h += row('Liberado ingeniería', ot.liberado_ingenieria?'Sí':'No', true);
  if (S.user.rol === 'gerencia') {
    h += '<div class="action-row" style="flex-wrap:wrap">';
    if (!ot.aprob_coordinador) h += `<button class="btn btn-sm btn-primary" onclick="aprobarOT('${pid}','aprob_coordinador')">✓ Coord.</button>`;
    if (!ot.aprob_gerente) h += `<button class="btn btn-sm btn-primary" onclick="aprobarOT('${pid}','aprob_gerente')">✓ Gerente</button>`;
    if (!ot.revision_ingeniero) h += `<button class="btn btn-sm btn-secondary" onclick="aprobarOT('${pid}','revision_ingeniero')">✓ Ingeniero</button>`;
    if (!ot.liberado_ingenieria && ot.aprob_coordinador && ot.aprob_gerente) h += `<button class="btn btn-sm btn-primary" onclick="aprobarOT('${pid}','liberado_ingenieria')" style="background:var(--lg)">🚀 Liberar</button>`;
    h += '</div>';
  }
  h += '</div>';
  if (cambios.length) { h += `<div class="card"><div class="section-title">Cambios en planos</div>`; cambios.forEach(c => { h += `<div style="padding:8px 0;border-bottom:1px solid var(--light)"><div style="display:flex;justify-content:space-between"><span style="font-size:12px;font-weight:600">${c.version_anterior}→${c.version_nueva}</span><span style="font-size:11px;color:var(--gray)">${fmtDate(c.fecha)}</span></div><div style="font-size:13px;margin-top:2px">${c.descripcion}</div></div>`; }); h += '</div>'; }
  $('mod-ot').innerHTML = h;
}
async function editOTFecha(pid, campo, label) { const v = prompt(`${label} (YYYY-MM-DD):`); if (!v) return; await PUT(`/api/ot/${pid}`, {[campo]:v}); openOT(pid); }
async function toggleOT(pid, campo, current) { await PUT(`/api/ot/${pid}`, {[campo]: current?0:1}); openOT(pid); }
async function editPlano(id, pid) {
  const sel = prompt('Estado:\n1 = Pendiente\n2 = En Proceso\n3 = Completado\n4 = N/A\n\nNúmero:');
  const map = {'1':'Pendiente','2':'En Proceso','3':'Completado','4':'N/A'};
  if (!map[sel]) return;
  await PUT(`/api/planos/${id}`, {estado:map[sel],responsable:S.user.nombre}); openOT(pid);
}
async function aprobarOT(pid, campo) { await PUT(`/api/ot/${pid}`, {[campo]:1,[campo.replace('aprob_','aprob_')+'_fecha']:new Date().toISOString().split('T')[0]}); openOT(pid); }

// === INGENIERÍA ===
async function loadIng() {
  const data = await GET('/api/ingenieria');
  let h = '<div class="page-title">Ingeniero de Proyecto</div>';
  if (!data.length) h += '<div class="empty">Sin proyectos</div>';
  data.forEach(ing => {
    const et = (ing.etapas||[]).find(e=>e.estado==='En Proceso');
    h += `<div class="card card-clickable" onclick="openIng('${ing.proyecto_id}')"><div style="display:flex;justify-content:space-between"><div><div style="font-size:11px;color:var(--gray)">${ing.proyecto_id} · ${ing.ingeniero||''}</div><div style="font-size:15px;font-weight:600;color:var(--dg)">${ing.nombre_proyecto}</div></div>${badge(ing.estado_general)}</div>`;
    if (et) h += `<div style="margin-top:8px;padding:6px 10px;background:var(--bg);border-radius:8px;font-size:12px"><b>Etapa:</b> ${et.nombre_etapa} · 👥 ${et.personas_fijas||0}F+${et.personas_moviles||0}M</div>`;
    h += '</div>';
  });
  $('mod-ing').innerHTML = h;
}
async function openIng(pid) {
  $('mod-ing').innerHTML = '<div class="loader">Cargando...</div>';
  const r = await GET(`/api/ingenieria/${pid}`);
  const ing=r.ingenieria||{}, etapas=r.etapas||[], pers=r.personal||[], pry=r.proyecto||{};
  let tDE=0,tDR=0,tF=0,tM=0; const etAct = etapas.find(e=>e.estado==='En Proceso');
  etapas.forEach(e=>{tDE+=e.dias_estimados||0;tDR+=e.dias_reales||0;}); if(etAct){tF=etAct.personas_fijas||0;tM=etAct.personas_moviles||0;}
  let h = `<span class="back-link" onclick="loadIng()">← Volver</span>`;
  h += `<div style="font-size:18px;font-weight:700;color:var(--dg);margin-bottom:4px">${pry.nombre||pid}</div>`;
  h += `<div style="font-size:13px;color:var(--gray);margin-bottom:16px">Ing: ${ing.ingeniero||'Sin asignar'}</div>`;
  h += `<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin-bottom:16px"><div class="kpi-card" style="padding:10px"><div class="kpi-value" style="font-size:20px;color:var(--dg)">${tF}</div><div class="kpi-label">Fijos</div></div><div class="kpi-card" style="padding:10px"><div class="kpi-value" style="font-size:20px;color:var(--mg)">${tM}</div><div class="kpi-label">Móviles</div></div><div class="kpi-card" style="padding:10px"><div class="kpi-value" style="font-size:20px;color:${tDR>tDE?'var(--red)':'var(--dg)'}">${tDR}/${tDE}</div><div class="kpi-label">Días</div></div></div>`;
  h += `<div class="card">${row('Planos recibidos', ing.planos_recibidos?'Sí':'No', true)}${row('Encargado', pry.encargado_campo||'—')}${row('Entrega', fmtDate(pry.fecha_entrega_compromiso))}</div>`;
  // Etapas
  h += `<div class="card"><div style="display:flex;justify-content:space-between;align-items:center"><div class="section-title" style="margin-bottom:0">Etapas</div>`;
  if (['ingeniero','gerencia'].includes(S.user.rol)) h += `<button class="btn btn-sm btn-secondary" onclick="showNuevaEtapa('${pid}')">+ Etapa</button>`;
  h += '</div>';
  etapas.forEach(e => {
    const over = e.dias_reales && e.dias_estimados && e.dias_reales > e.dias_estimados;
    h += `<div style="padding:10px 0;border-bottom:1px solid var(--light)"><div style="display:flex;justify-content:space-between;align-items:center"><div><span style="font-size:12px;font-weight:700;color:var(--gray)">E${e.numero_etapa}</span> <span style="font-size:13px;font-weight:600">${e.nombre_etapa}</span></div>${badge(e.estado,true)}</div>`;
    h += `<div style="display:flex;gap:14px;margin-top:6px;font-size:11px;color:var(--gray)"><span>👥 ${e.personas_total} (${e.personas_fijas}F+${e.personas_moviles}M)</span><span>Est: ${e.dias_estimados}d</span>`;
    if (e.dias_reales) h += `<span style="color:${over?'var(--red)':'#16a34a'};font-weight:600">Real: ${e.dias_reales}d</span>`;
    h += '</div>';
    if (['ingeniero','gerencia'].includes(S.user.rol) && e.estado !== 'Completado') {
      h += '<div class="action-row" style="margin-top:6px">';
      if (e.estado==='Pendiente') h += `<button class="btn btn-sm btn-primary" onclick="cambiarEtapa(${e.id},'En Proceso','${pid}')">Iniciar</button>`;
      if (e.estado==='En Proceso') h += `<button class="btn btn-sm btn-primary" onclick="completarEtapa(${e.id},'${pid}')">Completar</button>`;
      h += `<button class="btn btn-sm btn-secondary" onclick="editDias(${e.id},'${pid}')">Editar días</button></div>`;
    }
    h += '</div>';
  });
  h += '</div>';
  // Personal
  h += `<div class="card"><div class="section-title">Historial personal</div>`;
  if (!pers.length) h += '<div class="empty" style="padding:10px">Sin registros</div>';
  pers.forEach(p => { const act = !p.fecha_hasta; h += `<div style="padding:8px 0;border-bottom:1px solid var(--light);border-left:3px solid ${act?'var(--lg)':'#e2e8f0'};padding-left:10px"><div style="display:flex;justify-content:space-between"><span style="font-size:13px;font-weight:600">${p.nombre}</span><span class="tag">${p.rol_en_proyecto}</span></div><div style="font-size:11px;color:var(--gray)">${fmtDate(p.fecha_desde)} → ${p.fecha_hasta?fmtDate(p.fecha_hasta):'Actual'}</div>${p.motivo_cambio?`<div style="font-size:11px;color:var(--amber);margin-top:2px">${p.motivo_cambio}</div>`:''}</div>`; });
  h += '</div>';
  // Cierre
  h += `<div class="card"><div style="display:flex;justify-content:space-between"><div class="section-title" style="margin-bottom:0">Cierre</div>`;
  if (['ingeniero','gerencia'].includes(S.user.rol)) h += `<button class="btn btn-sm btn-secondary" onclick="editCierre('${pid}')">Editar</button>`;
  h += '</div>';
  h += row('Puesta en marcha', ing.puesta_en_marcha?'Sí':'No', true) + row('Procedimiento', ing.procedimiento_correcto?'Sí':'No', true);
  h += row('Docs en mano', ing.documentos_en_mano?'Sí':'No', true) + row('Acta entrega', ing.acta_entrega?'Sí':'No', true);
  h += row('As-Built', ing.asbuilt_entregado?'Sí':'No', true) + row('Paso mantenimiento', ing.paso_mantenimiento?'Sí':'No', true);
  h += '</div>';
  $('mod-ing').innerHTML = h;
}
async function showNuevaEtapa(pid) {
  let h = `<span class="back-link" onclick="openIng('${pid}')">← Volver</span><div class="page-title">Nueva etapa</div><div class="card">`;
  h += `<label class="field-label"># Etapa</label><input id="et_num" class="input" type="number">`;
  h += `<label class="field-label">Nombre</label><input id="et_nom" class="input" placeholder="Ej: Paneles y parte eléctrica">`;
  h += `<label class="field-label">Personas total</label><input id="et_tot" class="input" type="number">`;
  h += `<label class="field-label">Fijas</label><input id="et_fij" class="input" type="number">`;
  h += `<label class="field-label">Móviles</label><input id="et_mov" class="input" type="number">`;
  h += `<label class="field-label">Días estimados</label><input id="et_dias" class="input" type="number">`;
  h += `<button class="btn btn-primary btn-full" style="margin-top:14px" onclick="crearEtapa('${pid}')">Guardar</button></div>`;
  $('mod-ing').innerHTML = h;
}
async function crearEtapa(pid) {
  const d = {proyecto_id:pid, numero_etapa:$('et_num').value, nombre_etapa:$('et_nom').value, personas_total:$('et_tot').value, personas_fijas:$('et_fij').value, personas_moviles:$('et_mov').value, dias_estimados:$('et_dias').value};
  if (!d.nombre_etapa) { alert('Nombre obligatorio'); return; }
  await POST('/api/etapas', d); openIng(pid);
}
async function cambiarEtapa(id, estado, pid) { await PUT(`/api/etapas/${id}`, {estado}); openIng(pid); }
async function completarEtapa(id, pid) { const d = prompt('Días reales:'); if (!d) return; await PUT(`/api/etapas/${id}`, {estado:'Completado', dias_reales:parseInt(d)}); openIng(pid); }
async function editDias(id, pid) { const d = prompt('Días reales:'); if (!d) return; await PUT(`/api/etapas/${id}`, {dias_reales:parseInt(d)}); openIng(pid); }
async function editCierre(pid) {
  const opts = ['puesta_en_marcha','procedimiento_correcto','documentos_en_mano','acta_entrega','asbuilt_entregado','paso_mantenimiento'];
  const labels = ['Puesta en marcha','Procedimiento correcto','Docs en mano','Acta entrega','As-Built','Paso mantenimiento'];
  const sel = prompt(labels.map((l,i)=>`${i+1} = ${l}`).join('\n')+'\n\nNúmero:');
  if (!sel||!opts[parseInt(sel)-1]) return;
  const campo = opts[parseInt(sel)-1];
  const v = prompt('¿Sí o No?'); if (v!=='Sí'&&v!=='No'&&v!=='Si') return;
  const val = (v==='Si'||v==='Sí') ? 1 : 0;
  await PUT(`/api/ingenieria/${pid}`, {[campo]:val}); openIng(pid);
}

// === TÉCNICO ===
async function loadTec() {
  const data = await GET('/api/bitacora');
  let h = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px"><div class="page-title" style="margin-bottom:0">Técnico</div><div style="display:flex;gap:6px"><button class="btn btn-secondary btn-sm" onclick="showChecklist()">✓ Check</button><button class="btn btn-primary btn-sm" onclick="showBitacora()">+ Bitácora</button></div></div>`;
  h += '<div class="section-title">Bitácora reciente</div>';
  data.forEach(b => { h += `<div class="card"><div style="display:flex;justify-content:space-between"><span style="font-size:11px;color:var(--gray)">${b.proyecto_id} · ${fmtDate(b.fecha)}</span><span style="font-size:11px;font-weight:600;color:var(--mg)">${b.horas}h</span></div><div style="font-size:13px;font-weight:600;margin-top:4px">${b.actividad}</div>${b.problemas&&b.problemas!=='Ninguno'?`<div style="font-size:12px;color:var(--red);margin-top:4px">⚠ ${b.problemas}</div>`:''}</div>`; });
  $('mod-tec').innerHTML = h;
}
async function showBitacora() {
  const proys = await GET('/api/proyectos-lista');
  let h = `<span class="back-link" onclick="loadTec()">← Volver</span><div class="page-title">Nueva bitácora</div><div class="card">`;
  h += `<label class="field-label">Proyecto</label><select id="bt_proy" class="select">${proys.map(p=>`<option value="${p.id}">${p.id} — ${p.nombre}</option>`).join('')}</select>`;
  h += `<label class="field-label">Fecha</label><input id="bt_fecha" class="input" type="date" value="${new Date().toISOString().split('T')[0]}">`;
  h += `<label class="field-label">Actividad</label><textarea id="bt_act" class="input" rows="3"></textarea>`;
  h += `<label class="field-label">Horas</label><input id="bt_hrs" class="input" type="number" value="8">`;
  h += `<label class="field-label">Materiales</label><textarea id="bt_mat" class="input" rows="2"></textarea>`;
  h += `<label class="field-label">Equipo</label><input id="bt_eq" class="input">`;
  h += `<label class="field-label">Problemas</label><textarea id="bt_prob" class="input" rows="2" placeholder="Ninguno"></textarea>`;
  h += `<button class="btn btn-primary btn-full" style="margin-top:14px" onclick="enviarBitacora()">Guardar</button></div>`;
  $('mod-tec').innerHTML = h;
}
async function enviarBitacora() {
  const d = {proyecto_id:$('bt_proy').value, fecha:$('bt_fecha').value, actividad:$('bt_act').value, horas:$('bt_hrs').value, materiales:$('bt_mat').value, equipo_herramienta:$('bt_eq').value, problemas:$('bt_prob').value||'Ninguno'};
  if (!d.actividad) { alert('Actividad obligatoria'); return; }
  await POST('/api/bitacora', d); alert('Guardado'); loadTec();
}
const CHECKS = ["Paneles sujetos en paleta y asegurados al camión","Cantidad máxima apilable verificada","Perímetro descarga acordonado","Área almacenamiento aprobada por cliente","Paneles en suelo: cercados, atados y cubiertos","Almacenamiento techo según ingeniero","Anclajes impermeabilizados","Tornillería acero inox A2-70","Torque de apriete confirmado","Manejo paneles por marco metálico","Paneles centrados (tolerancia 0-1cm)","Tuberías con sujetadores metálicos","Materiales según condición","Cable sin peladuras","MC4 apretados y protegidos","Separaciones inversores según especificación"];
var _ck = CHECKS.map(()=>false);
async function showChecklist() {
  _ck = CHECKS.map(()=>false);
  const proys = await GET('/api/proyectos-lista');
  let h = `<span class="back-link" onclick="loadTec()">← Volver</span><div class="page-title">Checklist</div>`;
  h += `<select id="ck_proy" class="select">${proys.map(p=>`<option value="${p.id}">${p.id} — ${p.nombre}</option>`).join('')}</select>`;
  CHECKS.forEach((item,i) => { h += `<div class="card" style="padding:12px;margin-bottom:6px;cursor:pointer" onclick="toggleCk(${i})"><div style="display:flex;gap:10px;align-items:flex-start"><div id="ck${i}" style="width:22px;height:22px;border-radius:6px;border:2px solid #cbd5e1;flex-shrink:0;display:flex;align-items:center;justify-content:center"></div><span style="font-size:13px;line-height:1.4">${item}</span></div></div>`; });
  h += `<button id="ckBtn" class="btn btn-primary btn-full" onclick="enviarCheck()" disabled style="margin-top:12px">Confirmar (0/16)</button>`;
  $('mod-tec').innerHTML = h;
}
function toggleCk(i) {
  _ck[i]=!_ck[i]; const el=$('ck'+i), card=el.parentElement.parentElement;
  if(_ck[i]){el.style.border='2px solid #16a34a';el.style.background='#16a34a';el.innerHTML='<span style="color:white;font-size:14px;font-weight:700">✓</span>';card.style.background='#f0fdf4';}
  else{el.style.border='2px solid #cbd5e1';el.style.background='transparent';el.innerHTML='';card.style.background='#fff';}
  const c=_ck.filter(x=>x).length; $('ckBtn').textContent=`Confirmar (${c}/16)`; $('ckBtn').disabled=c<16;
}
async function enviarCheck() { await POST('/api/checklist',{proyecto_id:$('ck_proy').value,items:_ck}); alert('Checklist guardado'); loadTec(); }

// === ALMACÉN ===
async function loadAlmacen() {
  const data = await GET('/api/solicitudes');
  const isAlm = S.user.rol==='almacen';
  let h = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px"><div class="page-title" style="margin-bottom:0">${isAlm?'Despachos':'Solicitudes'}</div>${!isAlm?`<button class="btn btn-primary btn-sm" onclick="showNuevaSol()">+ Solicitar</button>`:''}</div>`;
  data.forEach(s => {
    const pend = (S.user.rol==='ingeniero'&&s.aprob_ingeniero==='Pendiente')||(S.user.rol==='gerencia'&&s.aprob_ingeniero!=='Pendiente'&&s.aprob_gerencia==='Pendiente')||(isAlm&&s.aprob_gerencia==='Aprobado'&&s.resp_almacen==='Pendiente');
    const readyDesp = isAlm&&['Disponible','Parcial'].includes(s.resp_almacen)&&s.despacho==='Pendiente';
    h += `<div class="card${pend?' card-accent':''}"><div style="display:flex;justify-content:space-between"><span style="font-size:11px;color:var(--gray)">${s.proyecto_id} · ${fmtDate(s.fecha_solicitud)}</span>${pend?'<span style="font-size:11px;font-weight:700;color:var(--amber)">ACCIÓN</span>':''}</div>`;
    h += `<div style="font-size:13px;font-weight:600;margin-top:4px">${s.motivo}</div><div style="font-size:12px;color:var(--gray)">Por: ${s.solicitante}</div>`;
    if (s.items?.length) { h += '<div style="margin-top:6px;font-size:12px">'; s.items.forEach(it => h += `<div>· ${it.descripcion} — ${it.cantidad} ${it.unidad||''}</div>`); h += '</div>'; }
    h += `<div style="display:flex;gap:6px;margin-top:8px;flex-wrap:wrap">`;
    if (s.rol_solicitante==='tecnico') h += `<span style="font-size:11px;padding:3px 8px;border-radius:6px;background:${badgeColor(s.aprob_ingeniero)}18;color:${badgeColor(s.aprob_ingeniero)}">Ing: ${s.aprob_ingeniero}</span>`;
    h += `<span style="font-size:11px;padding:3px 8px;border-radius:6px;background:${badgeColor(s.aprob_gerencia)}18;color:${badgeColor(s.aprob_gerencia)}">Ger: ${s.aprob_gerencia}</span>`;
    h += `<span style="font-size:11px;padding:3px 8px;border-radius:6px;background:${badgeColor(s.resp_almacen)}18;color:${badgeColor(s.resp_almacen)}">Alm: ${s.resp_almacen}</span></div>`;
    if (pend) { h += `<div class="action-row"><button class="btn btn-sm btn-primary" onclick="aprobarSol(${s.id},'Aprobado')">Aprobar</button><button class="btn btn-sm btn-secondary" onclick="aprobarSol(${s.id},'Rechazado')">Rechazar</button>${isAlm?`<button class="btn btn-sm btn-secondary" onclick="aprobarSol(${s.id},'Parcial')">Parcial</button>`:''}</div>`; }
    if (readyDesp) h += `<div class="action-row"><button class="btn btn-sm btn-primary btn-full" onclick="despachar(${s.id})">📦 Despachar</button></div>`;
    h += '</div>';
  });
  $('mod-almacen').innerHTML = h;
}
async function aprobarSol(id, accion) {
  const nota = S.user.rol==='almacen' ? (prompt('Nota (opcional):')||'') : '';
  await POST(`/api/solicitudes/${id}/aprobar`, {accion, nota}); loadAlmacen();
}
async function despachar(id) { if (!confirm('¿Confirmar despacho?')) return; await POST(`/api/solicitudes/${id}/despachar`,{}); loadAlmacen(); }
async function showNuevaSol() {
  const proys = await GET('/api/proyectos-lista');
  let h = `<span class="back-link" onclick="loadAlmacen()">← Volver</span><div class="page-title">Nueva solicitud</div><div class="card">`;
  h += `<label class="field-label">Proyecto</label><select id="sl_proy" class="select">${proys.map(p=>`<option value="${p.id}">${p.id} — ${p.nombre}</option>`).join('')}</select>`;
  h += `<label class="field-label">Motivo</label><input id="sl_mot" class="input">`;
  h += `<div id="slItems"><div class="section-title" style="margin-top:8px">Materiales</div><div class="sl-item" style="display:flex;gap:6px;margin-bottom:8px"><input class="input sl-desc" style="flex:2;margin-bottom:0" placeholder="Material"><input class="input sl-cant" style="flex:.6;margin-bottom:0" placeholder="Cant." type="number"><input class="input sl-und" style="flex:.6;margin-bottom:0" placeholder="Unid."></div></div>`;
  h += `<button class="btn btn-secondary btn-sm" onclick="addSolItem()" style="margin-bottom:14px">+ Material</button>`;
  h += `<button class="btn btn-primary btn-full" onclick="enviarSol()">Enviar</button></div>`;
  $('mod-almacen').innerHTML = h;
}
function addSolItem() {
  const d = document.createElement('div'); d.className='sl-item'; d.style.cssText='display:flex;gap:6px;margin-bottom:8px';
  d.innerHTML='<input class="input sl-desc" style="flex:2;margin-bottom:0" placeholder="Material"><input class="input sl-cant" style="flex:.6;margin-bottom:0" placeholder="Cant." type="number"><input class="input sl-und" style="flex:.6;margin-bottom:0" placeholder="Unid.">';
  $('slItems').appendChild(d);
}
async function enviarSol() {
  const items=[]; document.querySelectorAll('.sl-item').forEach(el=>{const d=el.querySelector('.sl-desc').value.trim();if(d)items.push({descripcion:d,cantidad:el.querySelector('.sl-cant').value||1,unidad:el.querySelector('.sl-und').value||'pcs'});});
  if (!items.length){alert('Agrega materiales');return;}
  const r = await POST('/api/solicitudes',{proyecto_id:$('sl_proy').value,motivo:$('sl_mot').value,items});
  if (r.success){alert('Solicitud enviada');loadAlmacen();} else alert(r.error||'Error');
}

// === COMUNICADOS ===
async function loadComunicados() {
  const data = await GET('/api/comunicados');
  let h = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px"><div class="page-title" style="margin-bottom:0">Comunicados</div>${S.user.rol==='gerencia'?'<button class="btn btn-primary btn-sm" onclick="nuevoComunicado()">+ Nuevo</button>':''}</div>`;
  data.forEach(c => { h += `<div class="card card-accent"><div style="font-size:11px;color:var(--gray)">${fmtDate(c.fecha)} — ${c.autor}</div><div style="font-size:14px;margin-top:6px;line-height:1.5">${c.texto}</div>${!c.activo&&S.user.rol==='gerencia'?'<div style="font-size:11px;color:var(--amber);margin-top:4px">⚠ Inactivo</div>':''}</div>`; });
  $('mod-comunicados').innerHTML = h;
}
async function nuevoComunicado() { const t=prompt('Texto del comunicado:'); if(!t?.trim())return; await POST('/api/comunicados',{texto:t.trim()}); loadComunicados(); }

// === ACCESOS ===
async function loadAccesos() {
  const data = await GET('/api/accesos');
  let h = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px"><div class="page-title" style="margin-bottom:0">Accesos</div><button class="btn btn-primary btn-sm" onclick="showNuevoUser()">+ Usuario</button></div>`;
  data.forEach(u => {
    h += `<div class="card"><div style="display:flex;justify-content:space-between;align-items:center"><div><div style="font-size:14px;font-weight:600">${u.nombre}</div><div style="font-size:12px;color:var(--gray)">${u.rol}</div></div>${badge(u.activo?'Sí':'No',true)}</div>`;
    h += `<div style="margin-top:8px;display:flex;gap:4px;flex-wrap:wrap">${u.accesos.split(';').map(a=>`<span class="tag">${a}</span>`).join('')}</div>`;
    h += `<div class="action-row">${u.activo?`<button class="btn btn-sm btn-danger" onclick="toggleUser(${u.id},0)">Desactivar</button>`:`<button class="btn btn-sm btn-primary" onclick="toggleUser(${u.id},1)">Activar</button>`}<button class="btn btn-sm btn-secondary" onclick="editAccesos(${u.id},'${u.accesos}')">Accesos</button><button class="btn btn-sm btn-secondary" onclick="editPass(${u.id})">Clave</button></div></div>`;
  });
  $('mod-accesos').innerHTML = h;
}
async function toggleUser(id,v){await PUT(`/api/accesos/${id}`,{activo:v});loadAccesos();}
async function editAccesos(id,current){const v=prompt('Módulos (separados por ;):\nOpciones: proyectos,ot,ing,tec,almacen,dashboard,comunicados,accesos\n\nActual:',current);if(v===null)return;await PUT(`/api/accesos/${id}`,{accesos:v});loadAccesos();}
async function editPass(id){const v=prompt('Nueva contraseña:');if(!v)return;await PUT(`/api/accesos/${id}`,{contrasena:v});alert('Actualizada');loadAccesos();}
async function showNuevoUser() {
  let h = `<span class="back-link" onclick="loadAccesos()">← Volver</span><div class="page-title">Nuevo usuario</div><div class="card">`;
  h += `<label class="field-label">Nombre</label><input id="nu_nom" class="input">`;
  h += `<label class="field-label">Contraseña</label><input id="nu_pass" class="input">`;
  h += `<label class="field-label">Rol</label><select id="nu_rol" class="select"><option>gerencia</option><option>ingeniero</option><option>ot</option><option>tecnico</option><option>almacen</option></select>`;
  h += `<label class="field-label">Módulos (;)</label><input id="nu_acc" class="input" placeholder="tec;almacen">`;
  h += `<button class="btn btn-primary btn-full" style="margin-top:14px" onclick="crearUser()">Crear</button></div>`;
  $('mod-accesos').innerHTML = h;
}
async function crearUser(){
  const d={nombre:$('nu_nom').value,contrasena:$('nu_pass').value,rol:$('nu_rol').value,accesos:$('nu_acc').value};
  if(!d.nombre||!d.contrasena){alert('Nombre y clave obligatorios');return;}
  const r=await POST('/api/accesos',d); if(r.success){alert('Creado');loadAccesos();}else alert(r.error||'Error');
}

// === INIT ON LOAD ===
window.onload = async () => {
  const r = await GET('/api/session');
  if (r.success) { S.user = r; initApp(); }
  $('loginPass').addEventListener('keyup', e => { if (e.key === 'Enter') doLogin(); });
};
