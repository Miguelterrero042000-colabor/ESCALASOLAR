from flask import Flask, render_template, request, jsonify, session
from modules.db import get_db, init_db, now, today, log_historial
import os, json

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'escala-solar-2026-key')

# === INIT ===
with app.app_context():
    init_db()

# === HELPERS ===
def current_user():
    return session.get('user')

def require_login(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user():
            return jsonify({'error': 'No autorizado'}), 401
        return f(*args, **kwargs)
    return decorated

def require_role(*roles):
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def decorated(*args, **kwargs):
            u = current_user()
            if not u or u['rol'] not in roles:
                return jsonify({'error': 'Sin permiso'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator

def dict_from_row(row):
    return dict(row) if row else None

# === PAGES ===
@app.route('/')
def index():
    return render_template('index.html')

# === AUTH ===
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    conn = get_db()
    user = conn.execute("SELECT * FROM usuarios WHERE nombre=? AND contrasena=? AND activo=1",
        (data.get('nombre'), data.get('contrasena'))).fetchone()
    conn.close()
    if user:
        session['user'] = {'id': user['id'], 'nombre': user['nombre'], 'rol': user['rol'], 'accesos': user['accesos'].split(';')}
        return jsonify({'success': True, **session['user']})
    return jsonify({'success': False, 'error': 'Usuario o contraseña incorrectos'})

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/session')
def api_session():
    u = current_user()
    if u:
        return jsonify({'success': True, **u})
    return jsonify({'success': False})

# === PROYECTOS ===
@app.route('/api/proyectos')
@require_login
def api_proyectos():
    u = current_user()
    conn = get_db()
    rows = conn.execute("SELECT * FROM proyectos ORDER BY id DESC").fetchall()
    conn.close()
    proyectos = [dict_from_row(r) for r in rows]
    if u['rol'] == 'tecnico':
        proyectos = [p for p in proyectos if p['encargado_campo'] == u['nombre']]
    elif u['rol'] == 'ingeniero':
        proyectos = [p for p in proyectos if p['responsable_ing'] == u['nombre']]
    elif u['rol'] == 'ot':
        proyectos = [p for p in proyectos if p['responsable_ot'] == u['nombre']]
    return jsonify(proyectos)

@app.route('/api/proyectos/<pid>')
@require_login
def api_proyecto_detalle(pid):
    conn = get_db()
    p = dict_from_row(conn.execute("SELECT * FROM proyectos WHERE proyecto_id=?", (pid,)).fetchone())
    obs = [dict_from_row(r) for r in conn.execute("SELECT * FROM observaciones WHERE proyecto_id=? ORDER BY fecha DESC", (pid,)).fetchall()]
    conn.close()
    return jsonify({'proyecto': p, 'observaciones': obs})

@app.route('/api/proyectos', methods=['POST'])
@require_role('gerencia')
def api_crear_proyecto():
    d = request.json
    u = current_user()
    conn = get_db()
    # Generate ID
    last = conn.execute("SELECT proyecto_id FROM proyectos ORDER BY id DESC LIMIT 1").fetchone()
    num = 1
    if last:
        try: num = int(last['proyecto_id'].replace('PRY-','')) + 1
        except: pass
    pid = f'PRY-{num:03d}'
    conn.execute('''INSERT INTO proyectos (proyecto_id,nombre,cliente,ubicacion,tipo_sistema,potencia_pico,potencia_nominal,
        cant_paneles,cant_inversores,tipo_estructura,tipo_techo,condiciones_especiales,fecha_paso_obra,fecha_entrega_compromiso,
        estado_general,estado_medidor,estado_materiales,ultima_actualizacion,actualizado_por,creado_por,fecha_creacion)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (pid, d.get('nombre'), d.get('cliente'), d.get('ubicacion'), d.get('tipo_sistema'),
         d.get('potencia_pico'), d.get('potencia_nominal'), d.get('cant_paneles'), d.get('cant_inversores'),
         d.get('tipo_estructura'), d.get('tipo_techo'), d.get('condiciones_especiales'),
         d.get('fecha_paso_obra'), d.get('fecha_entrega_compromiso'),
         'En Cola', 'Pendiente', 'Pendiente', now(), u['nombre'], u['nombre'], today()))
    # Create OT record
    conn.execute("INSERT INTO oficina_tecnica (proyecto_id,ultima_actualizacion,actualizado_por) VALUES (?,?,?)", (pid, now(), u['nombre']))
    # Create standard plans
    tipos = conn.execute("SELECT valor FROM config WHERE clave='tipos_plano'").fetchone()
    if tipos:
        for t in tipos['valor'].split(';'):
            conn.execute("INSERT INTO planos (proyecto_id,tipo_plano,estado) VALUES (?,?,'Pendiente')", (pid, t))
    conn.commit()
    log_historial(u['nombre'], pid, 'Proyectos', 'nuevo', '', pid, f'Proyecto creado: {d.get("nombre")}')
    conn.close()
    return jsonify({'success': True, 'id': pid})

@app.route('/api/proyectos/<pid>', methods=['PUT'])
@require_role('gerencia')
def api_actualizar_proyecto(pid):
    d = request.json
    u = current_user()
    conn = get_db()
    old = dict_from_row(conn.execute("SELECT * FROM proyectos WHERE proyecto_id=?", (pid,)).fetchone())
    sets = []
    vals = []
    for k, v in d.items():
        sets.append(f"{k}=?")
        vals.append(v)
        if old and str(old.get(k)) != str(v):
            log_historial(u['nombre'], pid, 'Proyectos', k, str(old.get(k,'')), str(v), f'{k}: {old.get(k,"")} → {v}')
    sets.append("ultima_actualizacion=?")
    vals.append(now())
    sets.append("actualizado_por=?")
    vals.append(u['nombre'])
    vals.append(pid)
    conn.execute(f"UPDATE proyectos SET {','.join(sets)} WHERE proyecto_id=?", vals)
    conn.commit()
    conn.close()
    return jsonify({'success': True})

# === OFICINA TÉCNICA ===
@app.route('/api/ot')
@require_login
def api_ot_list():
    conn = get_db()
    rows = conn.execute('''SELECT ot.*, p.nombre as nombre_proyecto, p.estado_general as estado_proyecto
        FROM oficina_tecnica ot JOIN proyectos p ON ot.proyecto_id=p.proyecto_id
        WHERE p.estado_general NOT IN ('Completado','Cancelado') ORDER BY p.id DESC''').fetchall()
    conn.close()
    return jsonify([dict_from_row(r) for r in rows])

@app.route('/api/ot/<pid>')
@require_login
def api_ot_detalle(pid):
    conn = get_db()
    ot = dict_from_row(conn.execute("SELECT ot.*, p.nombre as nombre_proyecto FROM oficina_tecnica ot JOIN proyectos p ON ot.proyecto_id=p.proyecto_id WHERE ot.proyecto_id=?", (pid,)).fetchone())
    planos = [dict_from_row(r) for r in conn.execute("SELECT * FROM planos WHERE proyecto_id=? ORDER BY id", (pid,)).fetchall()]
    cambios = [dict_from_row(r) for r in conn.execute("SELECT * FROM planos_cambios WHERE proyecto_id=? ORDER BY fecha DESC", (pid,)).fetchall()]
    conn.close()
    return jsonify({'ot': ot, 'planos': planos, 'cambios': cambios})

@app.route('/api/ot/<pid>', methods=['PUT'])
@require_login
def api_actualizar_ot(pid):
    d = request.json
    u = current_user()
    conn = get_db()
    sets = [f"{k}=?" for k in d.keys()]
    vals = list(d.values())
    sets.append("ultima_actualizacion=?"); vals.append(now())
    sets.append("actualizado_por=?"); vals.append(u['nombre'])
    vals.append(pid)
    conn.execute(f"UPDATE oficina_tecnica SET {','.join(sets)} WHERE proyecto_id=?", vals)
    conn.commit()
    for k, v in d.items():
        log_historial(u['nombre'], pid, 'Oficina Técnica', k, '', str(v), f'{k} actualizado')
    conn.close()
    return jsonify({'success': True})

@app.route('/api/planos/<int:plano_id>', methods=['PUT'])
@require_login
def api_actualizar_plano(plano_id):
    d = request.json
    u = current_user()
    conn = get_db()
    old = dict_from_row(conn.execute("SELECT * FROM planos WHERE id=?", (plano_id,)).fetchone())
    sets = [f"{k}=?" for k in d.keys()]
    vals = list(d.values())
    if d.get('estado') == 'En Proceso' and not old.get('fecha_inicio'):
        sets.append("fecha_inicio=?"); vals.append(now())
    if d.get('estado') == 'Completado':
        sets.append("fecha_completado=?"); vals.append(now())
        if not old.get('version_actual'):
            sets.append("version_actual=?"); vals.append('v1.0')
    vals.append(plano_id)
    conn.execute(f"UPDATE planos SET {','.join(sets)} WHERE id=?", vals)
    conn.commit()
    log_historial(u['nombre'], old['proyecto_id'], 'Oficina Técnica', f"plano_{old['tipo_plano']}", old.get('estado',''), d.get('estado',''), f"{old['tipo_plano']}: {old.get('estado','')} → {d.get('estado','')}")
    conn.close()
    return jsonify({'success': True})

# === INGENIERÍA ===
@app.route('/api/ingenieria')
@require_login
def api_ing_list():
    u = current_user()
    conn = get_db()
    rows = conn.execute('''SELECT i.*, p.nombre as nombre_proyecto, p.estado_general, p.fecha_entrega_compromiso
        FROM ingenieria i JOIN proyectos p ON i.proyecto_id=p.proyecto_id ORDER BY p.id DESC''').fetchall()
    result = []
    for r in rows:
        d = dict_from_row(r)
        d['etapas'] = [dict_from_row(e) for e in conn.execute("SELECT * FROM etapas WHERE proyecto_id=? ORDER BY numero_etapa", (d['proyecto_id'],)).fetchall()]
        result.append(d)
    conn.close()
    if u['rol'] == 'ingeniero':
        result = [r for r in result if r['ingeniero'] == u['nombre']]
    return jsonify(result)

@app.route('/api/ingenieria/<pid>')
@require_login
def api_ing_detalle(pid):
    conn = get_db()
    ing = dict_from_row(conn.execute("SELECT * FROM ingenieria WHERE proyecto_id=?", (pid,)).fetchone()) or {}
    etapas = [dict_from_row(r) for r in conn.execute("SELECT * FROM etapas WHERE proyecto_id=? ORDER BY numero_etapa", (pid,)).fetchall()]
    personal = [dict_from_row(r) for r in conn.execute("SELECT * FROM personal_proyecto WHERE proyecto_id=? ORDER BY fecha_desde DESC", (pid,)).fetchall()]
    pry = dict_from_row(conn.execute("SELECT * FROM proyectos WHERE proyecto_id=?", (pid,)).fetchone()) or {}
    conn.close()
    return jsonify({'ingenieria': ing, 'etapas': etapas, 'personal': personal, 'proyecto': pry})

@app.route('/api/ingenieria/<pid>', methods=['PUT'])
@require_login
def api_actualizar_ing(pid):
    d = request.json
    u = current_user()
    conn = get_db()
    sets = [f"{k}=?" for k in d.keys()]
    vals = list(d.values())
    sets.append("ultima_actualizacion=?"); vals.append(now())
    sets.append("actualizado_por=?"); vals.append(u['nombre'])
    vals.append(pid)
    conn.execute(f"UPDATE ingenieria SET {','.join(sets)} WHERE proyecto_id=?", vals)
    conn.commit()
    for k, v in d.items():
        log_historial(u['nombre'], pid, 'Ingeniería', k, '', str(v), f'{k} actualizado')
    conn.close()
    return jsonify({'success': True})

# === ETAPAS ===
@app.route('/api/etapas', methods=['POST'])
@require_login
def api_crear_etapa():
    d = request.json
    u = current_user()
    conn = get_db()
    conn.execute('''INSERT INTO etapas (proyecto_id,numero_etapa,nombre_etapa,personas_total,personas_fijas,personas_moviles,
        dias_estimados,estado,observaciones,actualizado_por,ultima_actualizacion)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
        (d['proyecto_id'], d.get('numero_etapa'), d['nombre_etapa'], d.get('personas_total',0),
         d.get('personas_fijas',0), d.get('personas_moviles',0), d.get('dias_estimados',0),
         'Pendiente', d.get('observaciones',''), u['nombre'], now()))
    conn.commit()
    log_historial(u['nombre'], d['proyecto_id'], 'Ingeniería', 'nueva_etapa', '', d['nombre_etapa'], f"Etapa creada: {d['nombre_etapa']}")
    conn.close()
    return jsonify({'success': True})

@app.route('/api/etapas/<int:eid>', methods=['PUT'])
@require_login
def api_actualizar_etapa(eid):
    d = request.json
    u = current_user()
    conn = get_db()
    old = dict_from_row(conn.execute("SELECT * FROM etapas WHERE id=?", (eid,)).fetchone())
    sets = [f"{k}=?" for k in d.keys()]
    vals = list(d.values())
    sets.append("actualizado_por=?"); vals.append(u['nombre'])
    sets.append("ultima_actualizacion=?"); vals.append(now())
    vals.append(eid)
    conn.execute(f"UPDATE etapas SET {','.join(sets)} WHERE id=?", vals)
    conn.commit()
    log_historial(u['nombre'], old['proyecto_id'], 'Ingeniería', 'etapa', old.get('estado',''), d.get('estado', old.get('estado','')), f"Etapa {old['nombre_etapa']} actualizada")
    conn.close()
    return jsonify({'success': True})

# === TÉCNICO ===
@app.route('/api/bitacora')
@require_login
def api_bitacora():
    u = current_user()
    conn = get_db()
    rows = conn.execute("SELECT * FROM tecnico_bitacora ORDER BY fecha DESC, id DESC").fetchall()
    conn.close()
    data = [dict_from_row(r) for r in rows]
    if u['rol'] == 'tecnico':
        data = [b for b in data if b['tecnico'] == u['nombre']]
    return jsonify(data)

@app.route('/api/bitacora', methods=['POST'])
@require_login
def api_crear_bitacora():
    d = request.json
    u = current_user()
    conn = get_db()
    conn.execute('''INSERT INTO tecnico_bitacora (proyecto_id,fecha,tecnico,actividad,horas,materiales,cantidades,
        equipo_herramienta,problemas,observaciones,fecha_registro) VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
        (d['proyecto_id'], d.get('fecha', today()), u['nombre'], d['actividad'], d.get('horas',0),
         d.get('materiales',''), d.get('cantidades',''), d.get('equipo_herramienta',''),
         d.get('problemas','Ninguno'), d.get('observaciones',''), now()))
    conn.commit()
    log_historial(u['nombre'], d['proyecto_id'], 'Técnico', 'bitacora', '', d['actividad'][:50], d['actividad'][:80])
    conn.close()
    return jsonify({'success': True})

@app.route('/api/checklist', methods=['POST'])
@require_login
def api_guardar_checklist():
    d = request.json
    u = current_user()
    conn = get_db()
    exists = conn.execute("SELECT id FROM tecnico_checklist WHERE proyecto_id=?", (d['proyecto_id'],)).fetchone()
    if exists:
        conn.close()
        return jsonify({'error': 'Ya existe checklist para este proyecto'})
    items_json = json.dumps(d.get('items', []))
    todos = 1 if all(d.get('items', [])) else 0
    conn.execute("INSERT INTO tecnico_checklist (proyecto_id,tecnico,fecha_confirmacion,items,todos_confirmados,observaciones) VALUES (?,?,?,?,?,?)",
        (d['proyecto_id'], u['nombre'], now(), items_json, todos, d.get('observaciones','')))
    conn.commit()
    log_historial(u['nombre'], d['proyecto_id'], 'Técnico', 'checklist', '', 'Confirmado', 'Checklist confirmado')
    conn.close()
    return jsonify({'success': True})

# === SOLICITUDES ===
@app.route('/api/solicitudes')
@require_login
def api_solicitudes():
    u = current_user()
    conn = get_db()
    rows = conn.execute("SELECT * FROM solicitudes ORDER BY fecha_solicitud DESC").fetchall()
    result = []
    for r in rows:
        d = dict_from_row(r)
        d['items'] = [dict_from_row(i) for i in conn.execute("SELECT * FROM solicitudes_items WHERE solicitud_id=?", (d['id'],)).fetchall()]
        result.append(d)
    conn.close()
    if u['rol'] == 'tecnico':
        result = [s for s in result if s['solicitante'] == u['nombre']]
    elif u['rol'] == 'almacen':
        result = [s for s in result if s['aprob_gerencia'] == 'Aprobado' or s['despacho'] == 'Despachado']
    return jsonify(result)

@app.route('/api/solicitudes', methods=['POST'])
@require_login
def api_crear_solicitud():
    d = request.json
    u = current_user()
    conn = get_db()
    aprob_ing = 'Pendiente' if u['rol'] == 'tecnico' else 'N/A'
    c = conn.execute('''INSERT INTO solicitudes (proyecto_id,solicitante,rol_solicitante,fecha_solicitud,motivo,
        estado_general,aprob_ingeniero,aprob_gerencia,resp_almacen,despacho)
        VALUES (?,?,?,?,?,'Pendiente',?,'Pendiente','Pendiente','Pendiente')''',
        (d['proyecto_id'], u['nombre'], u['rol'], now(), d.get('motivo',''), aprob_ing))
    sol_id = c.lastrowid
    for item in d.get('items', []):
        conn.execute("INSERT INTO solicitudes_items (solicitud_id,descripcion,cantidad,unidad) VALUES (?,?,?,?)",
            (sol_id, item.get('descripcion'), item.get('cantidad',1), item.get('unidad','pcs')))
    conn.commit()
    log_historial(u['nombre'], d['proyecto_id'], 'Solicitudes', 'nueva', '', f'SOL-{sol_id}', d.get('motivo',''))
    conn.close()
    return jsonify({'success': True, 'id': sol_id})

@app.route('/api/solicitudes/<int:sid>/aprobar', methods=['POST'])
@require_login
def api_aprobar_solicitud(sid):
    d = request.json
    u = current_user()
    accion = d.get('accion', 'Aprobado')
    nota = d.get('nota', '')
    conn = get_db()
    if u['rol'] == 'ingeniero':
        conn.execute("UPDATE solicitudes SET aprob_ingeniero=?, aprob_ing_fecha=?, aprob_ing_por=?, estado_general=? WHERE id=?",
            (accion, now(), u['nombre'], 'Aprobado Ing' if accion == 'Aprobado' else 'Rechazado', sid))
    elif u['rol'] == 'gerencia':
        estado = 'En Almacén' if accion == 'Aprobado' else 'Rechazado'
        conn.execute("UPDATE solicitudes SET aprob_gerencia=?, aprob_ger_fecha=?, aprob_ger_por=?, estado_general=? WHERE id=?",
            (accion, now(), u['nombre'], estado, sid))
    elif u['rol'] == 'almacen':
        conn.execute("UPDATE solicitudes SET resp_almacen=?, resp_alm_fecha=?, resp_alm_por=?, nota_almacen=? WHERE id=?",
            (accion, now(), u['nombre'], nota, sid))
    conn.commit()
    log_historial(u['nombre'], '', 'Solicitudes', f'aprob_{u["rol"]}', 'Pendiente', accion, f'SOL-{sid}: {accion}')
    conn.close()
    return jsonify({'success': True})

@app.route('/api/solicitudes/<int:sid>/despachar', methods=['POST'])
@require_login
def api_despachar(sid):
    u = current_user()
    conn = get_db()
    conn.execute("UPDATE solicitudes SET despacho='Despachado', despacho_fecha=?, estado_general='Despachado' WHERE id=?", (now(), sid))
    conn.commit()
    log_historial(u['nombre'], '', 'Almacén', 'despacho', 'Pendiente', 'Despachado', f'SOL-{sid} despachada')
    conn.close()
    return jsonify({'success': True})

# === OBSERVACIONES ===
@app.route('/api/observaciones', methods=['POST'])
@require_role('gerencia')
def api_crear_observacion():
    d = request.json
    u = current_user()
    conn = get_db()
    conn.execute("INSERT INTO observaciones (proyecto_id,autor,fecha,texto,visible_para) VALUES (?,?,?,?,?)",
        (d['proyecto_id'], u['nombre'], now(), d['texto'], 'todos'))
    conn.commit()
    log_historial(u['nombre'], d['proyecto_id'], 'Observaciones', 'nueva', '', d['texto'][:50], 'Nueva observación')
    conn.close()
    return jsonify({'success': True})

# === COMUNICADOS ===
@app.route('/api/comunicados')
@require_login
def api_comunicados():
    u = current_user()
    conn = get_db()
    if u['rol'] == 'gerencia':
        rows = conn.execute("SELECT * FROM comunicados ORDER BY fecha DESC").fetchall()
    else:
        rows = conn.execute("SELECT * FROM comunicados WHERE activo=1 ORDER BY fecha DESC").fetchall()
    conn.close()
    return jsonify([dict_from_row(r) for r in rows])

@app.route('/api/comunicados', methods=['POST'])
@require_role('gerencia')
def api_crear_comunicado():
    d = request.json
    u = current_user()
    conn = get_db()
    conn.execute("INSERT INTO comunicados (autor,fecha,texto,activo) VALUES (?,?,?,1)", (u['nombre'], now(), d['texto']))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

# === DASHBOARD ===
@app.route('/api/dashboard')
@require_role('gerencia')
def api_dashboard():
    conn = get_db()
    proyectos = [dict_from_row(r) for r in conn.execute("SELECT * FROM proyectos").fetchall()]
    etapas = [dict_from_row(r) for r in conn.execute("SELECT * FROM etapas").fetchall()]
    solicitudes = [dict_from_row(r) for r in conn.execute("SELECT * FROM solicitudes").fetchall()]
    historial = [dict_from_row(r) for r in conn.execute("SELECT * FROM historial ORDER BY fecha DESC LIMIT 20").fetchall()]
    conn.close()

    activos = [p for p in proyectos if p['estado_general'] not in ('Completado', 'Cancelado')]
    por_estado = {}
    for p in proyectos:
        por_estado[p['estado_general']] = por_estado.get(p['estado_general'], 0) + 1

    total_fijos = total_moviles = 0
    for e in etapas:
        if e['estado'] == 'En Proceso':
            total_fijos += e['personas_fijas'] or 0
            total_moviles += e['personas_moviles'] or 0

    sol_pendientes = len([s for s in solicitudes if s['despacho'] != 'Despachado' and s['estado_general'] != 'Rechazado'])

    from datetime import datetime as dt
    hoy = dt.now().date()
    atrasados = []
    for p in activos:
        if p['fecha_entrega_compromiso']:
            try:
                fe = dt.strptime(p['fecha_entrega_compromiso'], '%Y-%m-%d').date()
                if fe < hoy:
                    atrasados.append(p)
            except: pass

    proy_activos = []
    for p in activos:
        dias = None
        if p['fecha_entrega_compromiso']:
            try:
                fe = dt.strptime(p['fecha_entrega_compromiso'], '%Y-%m-%d').date()
                dias = (fe - hoy).days
            except: pass
        et_actual = next((e for e in etapas if e['proyecto_id'] == p['proyecto_id'] and e['estado'] == 'En Proceso'), None)
        proy_activos.append({
            'id': p['proyecto_id'], 'nombre': p['nombre'], 'estado': p['estado_general'],
            'dias_restantes': dias,
            'etapa_actual': et_actual['nombre_etapa'] if et_actual else 'N/A',
            'encargado': p['encargado_campo'] or 'Sin asignar',
        })

    return jsonify({
        'total': len(proyectos), 'activos': len(activos), 'completados': por_estado.get('Completado', 0),
        'por_estado': por_estado, 'total_fijos': total_fijos, 'total_moviles': total_moviles,
        'sol_pendientes': sol_pendientes, 'atrasados': len(atrasados),
        'proyectos_activos': proy_activos, 'historial': historial
    })

# === ACCESOS ===
@app.route('/api/accesos')
@require_role('gerencia')
def api_accesos():
    conn = get_db()
    rows = conn.execute("SELECT id,nombre,rol,accesos,activo,fecha_registro FROM usuarios ORDER BY id").fetchall()
    conn.close()
    return jsonify([dict_from_row(r) for r in rows])

@app.route('/api/accesos', methods=['POST'])
@require_role('gerencia')
def api_crear_usuario():
    d = request.json
    u = current_user()
    conn = get_db()
    try:
        conn.execute("INSERT INTO usuarios (nombre,contrasena,rol,accesos,activo,fecha_registro) VALUES (?,?,?,?,1,?)",
            (d['nombre'], d['contrasena'], d['rol'], d['accesos'], today()))
        conn.commit()
        log_historial(u['nombre'], '', 'Accesos', 'nuevo_usuario', '', d['nombre'], f"Usuario creado: {d['nombre']}")
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)})
    conn.close()
    return jsonify({'success': True})

@app.route('/api/accesos/<int:uid>', methods=['PUT'])
@require_role('gerencia')
def api_editar_usuario(uid):
    d = request.json
    u = current_user()
    conn = get_db()
    sets = [f"{k}=?" for k in d.keys()]
    vals = list(d.values())
    vals.append(uid)
    conn.execute(f"UPDATE usuarios SET {','.join(sets)} WHERE id=?", vals)
    conn.commit()
    log_historial(u['nombre'], '', 'Accesos', 'usuario_editado', '', str(uid), 'Usuario editado')
    conn.close()
    return jsonify({'success': True})

# === CONFIG ===
@app.route('/api/config')
@require_login
def api_config():
    conn = get_db()
    rows = conn.execute("SELECT * FROM config").fetchall()
    conn.close()
    return jsonify({r['clave']: r['valor'].split(';') for r in rows})

# === PROYECTOS LISTA (para dropdowns) ===
@app.route('/api/proyectos-lista')
@require_login
def api_proyectos_lista():
    conn = get_db()
    rows = conn.execute("SELECT proyecto_id, nombre FROM proyectos WHERE estado_general NOT IN ('Completado','Cancelado') ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([{'id': r['proyecto_id'], 'nombre': r['nombre']} for r in rows])

# === USUARIOS POR ROL ===
@app.route('/api/usuarios/<rol>')
@require_login
def api_usuarios_por_rol(rol):
    conn = get_db()
    rows = conn.execute("SELECT nombre,rol FROM usuarios WHERE activo=1 AND rol=?", (rol,)).fetchall()
    conn.close()
    return jsonify([dict_from_row(r) for r in rows])

# === ASIGNAR RESPONSABLE ===
@app.route('/api/proyectos/<pid>/asignar', methods=['POST'])
@require_login
def api_asignar_responsable(pid):
    d = request.json
    u = current_user()
    campo = d['campo']
    nuevo = d['nombre']
    conn = get_db()
    old = dict_from_row(conn.execute("SELECT * FROM proyectos WHERE proyecto_id=?", (pid,)).fetchone())
    old_nombre = old.get(campo, '')
    conn.execute(f"UPDATE proyectos SET {campo}=?, ultima_actualizacion=?, actualizado_por=? WHERE proyecto_id=?",
        (nuevo, now(), u['nombre'], pid))
    # If encargado, register in personal_proyecto
    if campo == 'encargado_campo' and old_nombre and old_nombre != nuevo:
        conn.execute("UPDATE personal_proyecto SET fecha_hasta=?, motivo_cambio=? WHERE proyecto_id=? AND nombre=? AND fecha_hasta IS NULL",
            (today(), f'Reemplazado por {nuevo}', pid, old_nombre))
        conn.execute("INSERT INTO personal_proyecto (proyecto_id,nombre,rol_en_proyecto,fecha_desde,registrado_por) VALUES (?,?,?,?,?)",
            (pid, nuevo, 'Encargado', today(), u['nombre']))
    conn.commit()
    log_historial(u['nombre'], pid, 'Proyectos', campo, old_nombre, nuevo, f'{campo}: {old_nombre or "vacío"} → {nuevo}')
    conn.close()
    return jsonify({'success': True})

# === NOTIFICACIONES ===
@app.route('/api/notificaciones')
@require_login
def api_notificaciones():
    u = current_user()
    conn = get_db()
    notifs = []
    sols = [dict_from_row(r) for r in conn.execute("SELECT * FROM solicitudes").fetchall()]

    if u['rol'] == 'gerencia':
        pend = [s for s in sols if s['aprob_ingeniero'] in ('Aprobado','N/A') and s['aprob_gerencia'] == 'Pendiente']
        if pend:
            notifs.append({'tipo': 'warning', 'texto': f'{len(pend)} solicitud(es) pendientes de aprobación', 'modulo': 'almacen'})
        from datetime import datetime as dt
        hoy = dt.now().date()
        proyectos = [dict_from_row(r) for r in conn.execute("SELECT * FROM proyectos WHERE estado_general NOT IN ('Completado','Cancelado')").fetchall()]
        atrasados = 0
        for p in proyectos:
            if p['fecha_entrega_compromiso']:
                try:
                    if dt.strptime(p['fecha_entrega_compromiso'], '%Y-%m-%d').date() < hoy:
                        atrasados += 1
                except: pass
        if atrasados:
            notifs.append({'tipo': 'danger', 'texto': f'{atrasados} proyecto(s) atrasado(s)', 'modulo': 'dashboard'})

    if u['rol'] == 'ingeniero':
        pend = [s for s in sols if s['aprob_ingeniero'] == 'Pendiente']
        if pend:
            notifs.append({'tipo': 'warning', 'texto': f'{len(pend)} solicitud(es) por aprobar', 'modulo': 'almacen'})

    if u['rol'] == 'almacen':
        pend = [s for s in sols if s['aprob_gerencia'] == 'Aprobado' and s['resp_almacen'] == 'Pendiente']
        if pend:
            notifs.append({'tipo': 'warning', 'texto': f'{len(pend)} solicitud(es) por responder', 'modulo': 'almacen'})
        desp = [s for s in sols if s['resp_almacen'] in ('Disponible','Parcial') and s['despacho'] == 'Pendiente']
        if desp:
            notifs.append({'tipo': 'info', 'texto': f'{len(desp)} despacho(s) pendientes', 'modulo': 'almacen'})

    conn.close()
    return jsonify(notifs)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
