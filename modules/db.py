import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'escala_solar.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M')

def today():
    return datetime.now().strftime('%Y-%m-%d')

def init_db():
    conn = get_db()
    c = conn.cursor()

    # === ACCESOS ===
    c.execute('''CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT UNIQUE NOT NULL,
        contrasena TEXT NOT NULL,
        rol TEXT NOT NULL,
        accesos TEXT NOT NULL,
        activo INTEGER DEFAULT 1,
        fecha_registro TEXT
    )''')

    # === PROYECTOS ===
    c.execute('''CREATE TABLE IF NOT EXISTS proyectos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proyecto_id TEXT UNIQUE NOT NULL,
        nombre TEXT NOT NULL,
        cliente TEXT,
        ubicacion TEXT,
        tipo_sistema TEXT,
        potencia_pico REAL,
        potencia_nominal REAL,
        cant_paneles INTEGER,
        cant_inversores INTEGER,
        tipo_estructura TEXT,
        tipo_techo TEXT,
        condiciones_especiales TEXT,
        fecha_paso_obra TEXT,
        fecha_entrega_compromiso TEXT,
        estado_general TEXT DEFAULT 'En Cola',
        estado_medidor TEXT DEFAULT 'Pendiente',
        estado_materiales TEXT DEFAULT 'Pendiente',
        responsable_ot TEXT,
        responsable_ing TEXT,
        encargado_campo TEXT,
        ultima_actualizacion TEXT,
        actualizado_por TEXT,
        creado_por TEXT,
        fecha_creacion TEXT
    )''')

    # === OFICINA TÉCNICA ===
    c.execute('''CREATE TABLE IF NOT EXISTS oficina_tecnica (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proyecto_id TEXT UNIQUE NOT NULL,
        fecha_lev_programada TEXT,
        fecha_lev_real TEXT,
        archivos_en_carpeta INTEGER DEFAULT 0,
        docs_para_diseno INTEGER DEFAULT 0,
        aprob_coordinador INTEGER DEFAULT 0,
        aprob_coord_fecha TEXT,
        aprob_gerente INTEGER DEFAULT 0,
        aprob_gerente_fecha TEXT,
        revision_ingeniero INTEGER DEFAULT 0,
        revision_ing_fecha TEXT,
        liberado_ingenieria INTEGER DEFAULT 0,
        liberado_fecha TEXT,
        observaciones TEXT,
        ultima_actualizacion TEXT,
        actualizado_por TEXT,
        FOREIGN KEY (proyecto_id) REFERENCES proyectos(proyecto_id)
    )''')

    # === PLANOS ===
    c.execute('''CREATE TABLE IF NOT EXISTS planos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proyecto_id TEXT NOT NULL,
        tipo_plano TEXT NOT NULL,
        nombre_custom TEXT,
        estado TEXT DEFAULT 'Pendiente',
        fecha_inicio TEXT,
        fecha_completado TEXT,
        version_actual TEXT,
        responsable TEXT,
        FOREIGN KEY (proyecto_id) REFERENCES proyectos(proyecto_id)
    )''')

    # === PLANOS CAMBIOS ===
    c.execute('''CREATE TABLE IF NOT EXISTS planos_cambios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plano_id INTEGER NOT NULL,
        proyecto_id TEXT NOT NULL,
        version_anterior TEXT,
        version_nueva TEXT,
        descripcion TEXT,
        solicitado_por TEXT,
        fecha TEXT,
        FOREIGN KEY (plano_id) REFERENCES planos(id)
    )''')

    # === INGENIERÍA ===
    c.execute('''CREATE TABLE IF NOT EXISTS ingenieria (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proyecto_id TEXT UNIQUE NOT NULL,
        ingeniero TEXT,
        planos_recibidos INTEGER DEFAULT 0,
        planos_recibidos_fecha TEXT,
        planos_actualizados TEXT DEFAULT 'N/A',
        hubo_cambios INTEGER DEFAULT 0,
        descripcion_cambios TEXT,
        puesta_en_marcha INTEGER DEFAULT 0,
        puesta_en_marcha_fecha TEXT,
        procedimiento_correcto INTEGER DEFAULT 0,
        documentos_en_mano INTEGER DEFAULT 0,
        acta_entrega INTEGER DEFAULT 0,
        acta_fecha TEXT,
        asbuilt_entregado INTEGER DEFAULT 0,
        asbuilt_fecha TEXT,
        paso_mantenimiento INTEGER DEFAULT 0,
        paso_mant_fecha TEXT,
        observaciones TEXT,
        ultima_actualizacion TEXT,
        actualizado_por TEXT,
        FOREIGN KEY (proyecto_id) REFERENCES proyectos(proyecto_id)
    )''')

    # === ETAPAS ===
    c.execute('''CREATE TABLE IF NOT EXISTS etapas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proyecto_id TEXT NOT NULL,
        numero_etapa INTEGER,
        nombre_etapa TEXT NOT NULL,
        personas_total INTEGER DEFAULT 0,
        personas_fijas INTEGER DEFAULT 0,
        personas_moviles INTEGER DEFAULT 0,
        dias_estimados INTEGER DEFAULT 0,
        dias_reales INTEGER,
        fecha_inicio TEXT,
        fecha_fin TEXT,
        estado TEXT DEFAULT 'Pendiente',
        observaciones TEXT,
        actualizado_por TEXT,
        ultima_actualizacion TEXT,
        FOREIGN KEY (proyecto_id) REFERENCES proyectos(proyecto_id)
    )''')

    # === PERSONAL PROYECTO ===
    c.execute('''CREATE TABLE IF NOT EXISTS personal_proyecto (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proyecto_id TEXT NOT NULL,
        nombre TEXT NOT NULL,
        rol_en_proyecto TEXT,
        fecha_desde TEXT,
        fecha_hasta TEXT,
        motivo_cambio TEXT,
        registrado_por TEXT,
        FOREIGN KEY (proyecto_id) REFERENCES proyectos(proyecto_id)
    )''')

    # === TÉCNICO BITÁCORA ===
    c.execute('''CREATE TABLE IF NOT EXISTS tecnico_bitacora (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proyecto_id TEXT NOT NULL,
        fecha TEXT,
        tecnico TEXT,
        actividad TEXT,
        horas REAL,
        materiales TEXT,
        cantidades TEXT,
        equipo_herramienta TEXT,
        problemas TEXT,
        observaciones TEXT,
        fecha_registro TEXT,
        FOREIGN KEY (proyecto_id) REFERENCES proyectos(proyecto_id)
    )''')

    # === TÉCNICO CHECKLIST ===
    c.execute('''CREATE TABLE IF NOT EXISTS tecnico_checklist (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proyecto_id TEXT NOT NULL,
        tecnico TEXT,
        fecha_confirmacion TEXT,
        items TEXT,
        todos_confirmados INTEGER DEFAULT 0,
        observaciones TEXT,
        FOREIGN KEY (proyecto_id) REFERENCES proyectos(proyecto_id)
    )''')

    # === SOLICITUDES ===
    c.execute('''CREATE TABLE IF NOT EXISTS solicitudes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proyecto_id TEXT NOT NULL,
        solicitante TEXT,
        rol_solicitante TEXT,
        fecha_solicitud TEXT,
        motivo TEXT,
        estado_general TEXT DEFAULT 'Pendiente',
        aprob_ingeniero TEXT DEFAULT 'Pendiente',
        aprob_ing_fecha TEXT,
        aprob_ing_por TEXT,
        aprob_gerencia TEXT DEFAULT 'Pendiente',
        aprob_ger_fecha TEXT,
        aprob_ger_por TEXT,
        resp_almacen TEXT DEFAULT 'Pendiente',
        resp_alm_fecha TEXT,
        resp_alm_por TEXT,
        nota_almacen TEXT,
        despacho TEXT DEFAULT 'Pendiente',
        despacho_fecha TEXT,
        FOREIGN KEY (proyecto_id) REFERENCES proyectos(proyecto_id)
    )''')

    # === SOLICITUDES ITEMS ===
    c.execute('''CREATE TABLE IF NOT EXISTS solicitudes_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        solicitud_id INTEGER NOT NULL,
        descripcion TEXT,
        cantidad REAL,
        unidad TEXT,
        disponible_almacen INTEGER,
        cantidad_disponible REAL,
        FOREIGN KEY (solicitud_id) REFERENCES solicitudes(id)
    )''')

    # === OBSERVACIONES ===
    c.execute('''CREATE TABLE IF NOT EXISTS observaciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proyecto_id TEXT NOT NULL,
        autor TEXT,
        fecha TEXT,
        texto TEXT,
        visible_para TEXT DEFAULT 'todos',
        FOREIGN KEY (proyecto_id) REFERENCES proyectos(proyecto_id)
    )''')

    # === HISTORIAL ===
    c.execute('''CREATE TABLE IF NOT EXISTS historial (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT,
        usuario TEXT,
        proyecto_id TEXT,
        modulo TEXT,
        campo TEXT,
        valor_anterior TEXT,
        valor_nuevo TEXT,
        descripcion TEXT
    )''')

    # === COMUNICADOS ===
    c.execute('''CREATE TABLE IF NOT EXISTS comunicados (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        autor TEXT,
        fecha TEXT,
        texto TEXT,
        activo INTEGER DEFAULT 1
    )''')

    # === CONFIG ===
    c.execute('''CREATE TABLE IF NOT EXISTS config (
        clave TEXT PRIMARY KEY,
        valor TEXT,
        descripcion TEXT
    )''')

    conn.commit()
    _insert_sample_data(conn)
    conn.close()

def log_historial(usuario, proyecto_id, modulo, campo, valor_anterior, valor_nuevo, descripcion):
    conn = get_db()
    conn.execute('''INSERT INTO historial (fecha, usuario, proyecto_id, modulo, campo, valor_anterior, valor_nuevo, descripcion)
        VALUES (?,?,?,?,?,?,?,?)''', (now(), usuario, proyecto_id, modulo, campo, valor_anterior, valor_nuevo, descripcion))
    conn.commit()
    conn.close()

def _insert_sample_data(conn):
    c = conn.cursor()
    # Check if already seeded
    c.execute("SELECT COUNT(*) FROM usuarios")
    if c.fetchone()[0] > 0:
        return

    # Usuarios
    users = [
        ('Miguel Coordinador', 'mc2026', 'gerencia', 'proyectos;ot;ing;tec;almacen;dashboard;comunicados;accesos'),
        ('Gerente Proyecto', 'gp2026', 'gerencia', 'proyectos;ot;ing;tec;almacen;dashboard;comunicados'),
        ('Ana López', 'al2026', 'ot', 'ot'),
        ('Carlos Reyes', 'cr2026', 'ingeniero', 'ing;tec;almacen'),
        ('Pedro Martínez', 'pm2026', 'tecnico', 'tec;almacen'),
        ('Erika Ramos', 'er2026', 'almacen', 'almacen'),
        ('Luis García', 'lg2026', 'tecnico', 'tec;almacen'),
    ]
    for u in users:
        c.execute("INSERT INTO usuarios (nombre,contrasena,rol,accesos,activo,fecha_registro) VALUES (?,?,?,?,1,?)", (*u, today()))

    # Config
    configs = [
        ('tipos_sistema', 'Residencial;Comercial;Industrial;Gobierno;Otro'),
        ('estados_proyecto', 'En Cola;En Diseño;En Ejecución;Comisionamiento;Completado;Pausado;Cancelado'),
        ('estados_medidor', 'Pendiente;Solicitado;En Proceso;Instalado'),
        ('estados_materiales', 'Pendiente;En Revisión Stock;En Compra;En Tránsito;Recibido'),
        ('tipos_plano', 'Situacional;Layout General;Seguridad;Áreas de Acopio;Estructurales;Detalles;Eléctricos DC;Eléctricos AC;Diagrama Unifilar;Memoria de Cálculo'),
        ('estados_plano', 'Pendiente;En Proceso;Completado;N/A'),
        ('estados_etapa', 'Pendiente;En Proceso;Completado'),
    ]
    for clave, valor in configs:
        c.execute("INSERT INTO config (clave,valor) VALUES (?,?)", (clave, valor))

    # Proyectos de ejemplo
    proyectos = [
        ('PRY-001', 'Residencial García', 'Juan García', 'Sto. Dgo. Este', 'Residencial', 8.5, 8.0, 20, 1, 'Riel aluminio', 'Concreto', '', '2026-01-15', '2026-04-15', 'En Ejecución', 'Instalado', 'Recibido', 'Ana López', 'Carlos Reyes', 'Pedro Martínez'),
        ('PRY-002', 'Comercial Plaza Sol', 'Plaza Sol SRL', 'Santiago', 'Comercial', 45.0, 42.0, 90, 3, 'Riel aluminio', 'Metal', 'Techo curvo — estructura especial', '2026-02-01', '2026-06-30', 'En Diseño', 'Pendiente', 'En Compra', 'Ana López', '', ''),
        ('PRY-003', 'Industrial Caribe', 'Caribe Foods', 'San Cristóbal', 'Industrial', 120.0, 110.0, 240, 6, 'Estructura metálica', 'Metal', 'Zona costera — materiales anticorrosión', '2026-03-10', '2026-09-10', 'En Cola', 'Pendiente', 'Pendiente', '', '', ''),
        ('PRY-004', 'Residencial Méndez', 'Laura Méndez', 'Punta Cana', 'Residencial', 12.0, 11.0, 28, 1, 'Riel aluminio', 'Concreto', '', '2025-11-01', '2026-02-28', 'Completado', 'Instalado', 'Recibido', 'Ana López', 'Carlos Reyes', 'José Familia'),
    ]
    for p in proyectos:
        c.execute('''INSERT INTO proyectos (proyecto_id,nombre,cliente,ubicacion,tipo_sistema,potencia_pico,potencia_nominal,
            cant_paneles,cant_inversores,tipo_estructura,tipo_techo,condiciones_especiales,fecha_paso_obra,fecha_entrega_compromiso,
            estado_general,estado_medidor,estado_materiales,responsable_ot,responsable_ing,encargado_campo,
            ultima_actualizacion,actualizado_por,creado_por,fecha_creacion)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (*p, now(), 'Sistema', 'Sistema', today()))

    # OT
    for pid in ['PRY-001','PRY-002','PRY-003','PRY-004']:
        c.execute("INSERT INTO oficina_tecnica (proyecto_id, ultima_actualizacion, actualizado_por) VALUES (?,?,?)", (pid, now(), 'Sistema'))
    # Update OT for PRY-001
    c.execute('''UPDATE oficina_tecnica SET fecha_lev_programada='2026-01-20', fecha_lev_real='2026-01-22',
        archivos_en_carpeta=1, docs_para_diseno=1, aprob_coordinador=1, aprob_coord_fecha='2026-02-08',
        aprob_gerente=1, aprob_gerente_fecha='2026-02-09', revision_ingeniero=1, revision_ing_fecha='2026-02-12',
        liberado_ingenieria=1, liberado_fecha='2026-02-14' WHERE proyecto_id='PRY-001' ''')

    # Planos for PRY-001
    tipos = ['Situacional','Layout General','Seguridad','Áreas de Acopio','Estructurales','Detalles','Eléctricos DC','Eléctricos AC','Diagrama Unifilar','Memoria de Cálculo']
    for t in tipos:
        c.execute("INSERT INTO planos (proyecto_id,tipo_plano,estado,version_actual,responsable) VALUES (?,?,?,?,?)",
            ('PRY-001', t, 'Completado', 'v1.0', 'Ana López'))
    for t in tipos:
        est = 'Completado' if t in ['Situacional','Layout General'] else ('En Proceso' if t in ['Seguridad','Estructurales'] else 'Pendiente')
        c.execute("INSERT INTO planos (proyecto_id,tipo_plano,estado,responsable) VALUES (?,?,?,?)",
            ('PRY-002', t, est, 'Ana López'))

    # Ingeniería
    c.execute('''INSERT INTO ingenieria (proyecto_id,ingeniero,planos_recibidos,planos_recibidos_fecha,ultima_actualizacion,actualizado_por)
        VALUES ('PRY-001','Carlos Reyes',1,'2026-02-14',?,?)''', (now(),'Carlos Reyes'))

    # Etapas PRY-001
    etapas = [
        ('PRY-001', 1, 'Estructura metálica', 6, 2, 4, 8, 10, '2026-02-15', '2026-02-28', 'Completado', 'Tomó 2 días más por lluvia'),
        ('PRY-001', 2, 'Montaje de paneles', 6, 2, 4, 6, 4, '2026-03-01', None, 'En Proceso', 'Buen ritmo'),
        ('PRY-001', 3, 'Cableado DC/AC', 4, 2, 2, 5, None, None, None, 'Pendiente', ''),
        ('PRY-001', 4, 'Inversores y conexión', 4, 2, 2, 3, None, None, None, 'Pendiente', ''),
    ]
    for e in etapas:
        c.execute('''INSERT INTO etapas (proyecto_id,numero_etapa,nombre_etapa,personas_total,personas_fijas,personas_moviles,
            dias_estimados,dias_reales,fecha_inicio,fecha_fin,estado,observaciones,actualizado_por,ultima_actualizacion)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', (*e, 'Carlos Reyes', now()))

    # Personal PRY-001
    c.execute("INSERT INTO personal_proyecto (proyecto_id,nombre,rol_en_proyecto,fecha_desde,fecha_hasta,motivo_cambio,registrado_por) VALUES (?,?,?,?,?,?,?)",
        ('PRY-001','José Familia','Encargado','2026-02-15','2026-03-01','Reasignado a PRY-004','Carlos Reyes'))
    c.execute("INSERT INTO personal_proyecto (proyecto_id,nombre,rol_en_proyecto,fecha_desde,registrado_por) VALUES (?,?,?,?,?)",
        ('PRY-001','Pedro Martínez','Encargado','2026-03-01','Carlos Reyes'))

    # Bitácora
    bitacoras = [
        ('PRY-001','2026-06-12','Pedro Martínez','Montaje de paneles — completados 12/20',8,'Paneles 370W x4, tornillos x48','4 pcs, 48 pcs','Taladro, llaves Allen, arnés','Ninguno','Buen ritmo'),
        ('PRY-001','2026-06-13','Pedro Martínez','Montaje de paneles — completados 16/20',8,'Paneles 370W x4, tornillos x48','4 pcs, 48 pcs','Taladro, llaves Allen, arnés','Ninguno',''),
        ('PRY-001','2026-06-14','Pedro Martínez','Montaje de paneles — 20/20 completados',9,'Paneles 370W x4, sellador','4 pcs, 1','Taladro, arnés, pistola sellado','Ninguno','Paneles terminados'),
    ]
    for b in bitacoras:
        c.execute('''INSERT INTO tecnico_bitacora (proyecto_id,fecha,tecnico,actividad,horas,materiales,cantidades,equipo_herramienta,problemas,observaciones,fecha_registro)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)''', (*b, now()))

    # Solicitudes
    c.execute('''INSERT INTO solicitudes (proyecto_id,solicitante,rol_solicitante,fecha_solicitud,motivo,estado_general,
        aprob_ingeniero,aprob_ing_fecha,aprob_ing_por,aprob_gerencia,aprob_ger_fecha,aprob_ger_por,resp_almacen,resp_alm_fecha,resp_alm_por,despacho,despacho_fecha)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        ('PRY-001','Pedro Martínez','tecnico','2026-06-11','Reemplazo riel defectuoso','Despachado',
         'Aprobado','2026-06-11','Carlos Reyes','Aprobado','2026-06-11','Miguel Coord.','Disponible','2026-06-11','Erika Ramos','Despachado','2026-06-12'))
    c.execute("INSERT INTO solicitudes_items (solicitud_id,descripcion,cantidad,unidad,disponible_almacen,cantidad_disponible) VALUES (1,'Riel aluminio 4.2m',2,'pcs',1,2)")

    c.execute('''INSERT INTO solicitudes (proyecto_id,solicitante,rol_solicitante,fecha_solicitud,motivo,estado_general,
        aprob_ingeniero,aprob_gerencia,aprob_ger_fecha,aprob_ger_por,resp_almacen)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
        ('PRY-001','Carlos Reyes','ingeniero','2026-06-13','Preparación etapa cableado','En Almacén','N/A','Aprobado','2026-06-13','Miguel Coord.','Pendiente'))
    c.execute("INSERT INTO solicitudes_items (solicitud_id,descripcion,cantidad,unidad) VALUES (2,'Conectores MC4',20,'pcs')")
    c.execute("INSERT INTO solicitudes_items (solicitud_id,descripcion,cantidad,unidad) VALUES (2,'Cable solar 6mm²',50,'m')")

    # Observaciones
    c.execute("INSERT INTO observaciones (proyecto_id,autor,fecha,texto,visible_para) VALUES (?,?,?,?,?)",
        ('PRY-001','Miguel Coord.','2026-06-10','Confirmar con cliente acceso al techo para grúa el viernes.','todos'))
    c.execute("INSERT INTO observaciones (proyecto_id,autor,fecha,texto,visible_para) VALUES (?,?,?,?,?)",
        ('PRY-001','Gerente Proyecto','2026-06-05','Priorizar — cliente tiene evento el 20/06.','todos'))

    # Comunicados
    c.execute("INSERT INTO comunicados (autor,fecha,texto,activo) VALUES (?,?,?,1)",
        ('Gerente Proyecto','2026-06-14','Reunión general el lunes 16/06 a las 7:00 AM. Asistencia obligatoria.'))
    c.execute("INSERT INTO comunicados (autor,fecha,texto,activo) VALUES (?,?,?,1)",
        ('Miguel Coord.','2026-06-10','Nuevo protocolo: todo técnico debe confirmar checklist antes de iniciar trabajos.'))

    # Historial
    historial = [
        ('2026-02-14','Ana López','PRY-001','Oficina Técnica','liberado','No','Sí','Planos liberados a ingeniería'),
        ('2026-03-01','Carlos Reyes','PRY-001','Personal','encargado','José Familia','Pedro Martínez','Cambio de encargado'),
        ('2026-06-12','Pedro Martínez','PRY-001','Técnico','bitacora','','BIT-3','Montaje paneles 12/20'),
    ]
    for h in historial:
        c.execute("INSERT INTO historial (fecha,usuario,proyecto_id,modulo,campo,valor_anterior,valor_nuevo,descripcion) VALUES (?,?,?,?,?,?,?,?)", h)

    conn.commit()
