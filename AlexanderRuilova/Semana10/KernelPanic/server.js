'use strict';
// Kernel Panic - servidor del juego. Sin dependencias: solo Node 22.5+ (node:sqlite).
// Quiz-pelea de comandos de Linux en 5 salas de dificultad creciente. Todo se valida aquí.
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { DatabaseSync } = require('node:sqlite');
const { generarPregunta } = require('./retos');

// ---------- Configuración desde variables de entorno (nada de claves en el código) ----------
const PORT = parseInt(process.env.PORT || '8000', 10);
const HOST = process.env.HOST || '127.0.0.1';
const CLAVE_ADMIN = process.env.CLAVE_ADMIN;
const DURACION_MIN = parseFloat(process.env.DURACION_MIN || '10');
const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'data', 'juego.db');
if (!CLAVE_ADMIN) { console.error('Falta la variable CLAVE_ADMIN'); process.exit(1); }
if (!process.env.SECRET_KEY) { console.error('Falta la variable SECRET_KEY'); process.exit(1); }

fs.mkdirSync(path.dirname(DB_PATH), { recursive: true });
const db = new DatabaseSync(DB_PATH);
db.exec('PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA busy_timeout=3000;');
db.exec(`
CREATE TABLE IF NOT EXISTS jugadores (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  apodo TEXT NOT NULL UNIQUE COLLATE NOCASE,
  token TEXT NOT NULL,
  inicio INTEGER NOT NULL, fin INTEGER,
  estado TEXT NOT NULL DEFAULT 'jugando',
  puntaje INTEGER NOT NULL DEFAULT 0,
  errores INTEGER NOT NULL DEFAULT 0, aciertos INTEGER NOT NULL DEFAULT 0, pistas INTEGER NOT NULL DEFAULT 0,
  jefe INTEGER NOT NULL DEFAULT 0, hp INTEGER NOT NULL DEFAULT 100, hp_boss INTEGER NOT NULL DEFAULT 0,
  ronda INTEGER NOT NULL DEFAULT 1, combo INTEGER NOT NULL DEFAULT 0, combo_max INTEGER NOT NULL DEFAULT 0,
  ronda_ini INTEGER, jefe_ini INTEGER, pistas_jefe INTEGER NOT NULL DEFAULT 0,
  pregunta TEXT, pregunta_ini INTEGER, sala TEXT, letras TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS jugadas (
  id INTEGER PRIMARY KEY AUTOINCREMENT, jugador_id INTEGER NOT NULL, jefe INTEGER, modo TEXT, detalle TEXT,
  danio_boss INTEGER, danio_jugador INTEGER, t INTEGER
);
CREATE INDEX IF NOT EXISTS idx_jugadas_j ON jugadas(jugador_id);
`);

// ---------- Reglas ----------
const HP_JUGADOR = 100, CURA_ENTRE_JEFES = 35, START_MS = 1500, GRACIA_MS = 2500;
const QUIZ_MS = 15000;
const CLAVE_FINAL = 'CHMOD';
const MODOS = { quiz: 'Quiz-pelea' };

const JEFES = [
  { id: 0, nombre: 'Zombi', sub: 'Nivel 1 · Comandos básicos', tema: 'Comandos básicos', modo: 'quiz', hp: 50, letra: 'C', intro: 'Terminé... pero mi padre nunca llamó a wait(). ¿Sabes moverte por la terminal?' },
  { id: 1, nombre: 'Hidra Round Robin', sub: 'Nivel 2 · Archivos y texto', tema: 'Archivos y texto', modo: 'quiz', hp: 60, letra: 'H', intro: 'Cada cabeza tiene su quantum. Ninguna te deja respirar.' },
  { id: 2, nombre: 'Fuga de Memoria', sub: 'Nivel 3 · Permisos y procesos', tema: 'Permisos y procesos', modo: 'quiz', hp: 70, letra: 'M', intro: 'Cada turno que pasa, crezco más. No me liberes... no podrás.' },
  { id: 3, nombre: 'Gemelos Deadlock', sub: 'Nivel 4 · Búsqueda y servicios', tema: 'Búsqueda y servicios', modo: 'quiz', hp: 80, letra: 'O', intro: 'Uno espera al otro, y el otro espera al uno...' },
  { id: 4, nombre: 'Kernel Panic', sub: 'Nivel 5 · Administración', tema: 'Administración', modo: 'quiz', hp: 90, letra: 'D', intro: 'Soy tu propio reflejo. Veamos si sabes quién manda en este sistema.' },
];

// ---------- Estado de cada sala ----------
const COLS = ['estado', 'fin', 'puntaje', 'errores', 'aciertos', 'pistas', 'jefe', 'hp', 'hp_boss', 'ronda', 'combo', 'combo_max',
  'ronda_ini', 'jefe_ini', 'pistas_jefe', 'pregunta', 'pregunta_ini', 'sala', 'letras'];
function guardar(j) {
  db.prepare(`UPDATE jugadores SET ${COLS.map((c) => c + '=?').join(',')} WHERE id=?`).run(...COLS.map((c) => (j[c] === undefined ? null : j[c])), j.id);
}
const porToken = (t) => (t ? db.prepare('SELECT * FROM jugadores WHERE token=?').get(String(t)) : null);
const S_ = (j) => (j.sala ? JSON.parse(j.sala) : {});

function iniciarJefe(j) {
  const jefe = JEFES[j.jefe];
  j.hp_boss = jefe.hp; j.ronda = 1; j.combo = 0; j.combo_max = 0; j.pistas_jefe = 0; j.pregunta = null;
  j.sala = JSON.stringify({}); j.ronda_ini = 0; j.jefe_ini = Date.now();
}
function revisarTiempo(j) {
  if ((j.estado === 'jugando' || j.estado === 'final') && Date.now() - j.inicio > DURACION_MIN * 60000) { j.estado = 'tiempo'; j.fin = Date.now(); guardar(j); }
}

function vista(j) {
  const jefe = JEFES[Math.min(j.jefe, 4)], ahora = Date.now(), s = S_(j);
  const v = {
    jugador: { apodo: j.apodo, estado: j.estado, puntaje: j.puntaje, hp: j.hp, hpMax: HP_JUGADOR, combo: j.combo, letras: j.letras, errores: j.errores, pistas: j.pistas },
    jefe: { idx: j.jefe, nombre: jefe.nombre, sub: jefe.sub, tema: jefe.tema, hp: j.hp_boss, hpMax: jefe.hp, intro: jefe.intro, modo: jefe.modo, modoNombre: MODOS[jefe.modo] },
    ronda: j.ronda, esperando: j.estado === 'jugando' && !j.ronda_ini,
    msRestantesTotal: Math.max(0, DURACION_MIN * 60000 - ((j.fin || ahora) - j.inicio)), tiempoUsado: (j.fin || ahora) - j.inicio, totalJefes: JEFES.length,
    pistaUsada: !!s.pistaUsada,
  };
  return v;
}
const err = (status, msg) => { const e = new Error(msg); e.status = status; return e; };
const enCurso = (j) => { if (j.estado !== 'jugando') throw err(400, 'La partida no está en curso.'); };

// ---------- Fin de sala / derrota ----------
function ganarJefe(j, out) {
  const jefe = JEFES[j.jefe], ahora = Date.now();
  const t = (ahora - j.jefe_ini) / 1000;
  const rapidez = Math.max(0, Math.round(50 - t * 0.35));
  const ganado = Math.max(0, 100 + j.hp * 2 + rapidez + j.combo_max * 5 - j.pistas_jefe * 15);
  j.puntaje += ganado; j.letras += jefe.letra; j.hp_boss = 0;
  Object.assign(out, { jefeDerrotado: true, letra: jefe.letra, ganado, desglose: { base: 100, hp: j.hp * 2, rapidez, combo: j.combo_max * 5, pistas: -j.pistas_jefe * 15 } });
  if (j.jefe >= JEFES.length - 1) { j.jefe = JEFES.length; j.estado = 'final'; }
  else { j.jefe++; j.hp = Math.min(HP_JUGADOR, j.hp + CURA_ENTRE_JEFES); iniciarJefe(j); }
}
function perder(j, out) { j.estado = 'perdido'; j.fin = Date.now(); out.fin = 'perdido'; }
function log(j, modo, detalle, dB, dJ) {
  db.prepare('INSERT INTO jugadas (jugador_id,jefe,modo,detalle,danio_boss,danio_jugador,t) VALUES (?,?,?,?,?,?,?)').run(j.id, j.jefe, modo, detalle, dB, dJ, Date.now());
}

// ---------- Acciones ----------
function entrar(body, token) {
  const apodo = String(body.apodo || '').trim();
  if (!/^[\p{L}\p{N}_ .-]{2,14}$/u.test(apodo)) throw err(400, 'El apodo debe tener de 2 a 14 letras o números.');
  const ex = db.prepare('SELECT * FROM jugadores WHERE apodo=?').get(apodo);
  if (ex) {
    if (token && ex.token === token) return { token: ex.token, ...vista(ex), reanudado: true };
    throw err(409, 'Ese apodo ya está en uso. Elige otro.');
  }
  const tk = crypto.randomBytes(16).toString('hex');
  const r = db.prepare('INSERT INTO jugadores (apodo, token, inicio) VALUES (?,?,?)').run(apodo, tk, Date.now());
  const j = db.prepare('SELECT * FROM jugadores WHERE id=?').get(r.lastInsertRowid);
  j.hp = HP_JUGADOR; iniciarJefe(j); guardar(j);
  return { token: tk, ...vista(j) };
}

function comenzar(j) {
  enCurso(j);
  if (!j.ronda_ini) {
    j.ronda_ini = Date.now() + START_MS; j.jefe_ini = Date.now();
    guardar(j);
  }
  return vista(j);
}

// --- Preguntas (Quiz-pelea) ---
const nivel = (j) => j.jefe + 1;
function pregunta(j) {
  enCurso(j);
  if (!j.ronda_ini) throw err(400, 'La pelea aún no comienza.');
  const s = S_(j);
  if (!j.pregunta) {
    const q = generarPregunta(nivel(j), s.ultima);
    s.ultima = q.texto; s.pistaUsada = 0; s.descartada = null; j.sala = JSON.stringify(s);
    j.pregunta = JSON.stringify(q); j.pregunta_ini = Date.now(); guardar(j);
  }
  const q = JSON.parse(j.pregunta);
  return { tema: q.tema, texto: q.texto, opciones: q.opciones, msLimite: Math.max(0, QUIZ_MS - (Date.now() - j.pregunta_ini)), msTotal: QUIZ_MS, descartada: s.descartada ?? null, pistaUsada: !!s.pistaUsada };
}

function responder(j, body) {
  enCurso(j); if (!j.pregunta) throw err(400, 'No hay pregunta activa.');
  const q = JSON.parse(j.pregunta), s = S_(j);
  const idx = parseInt(body.idx, 10), t = Date.now() - j.pregunta_ini;
  const ok = t <= QUIZ_MS + GRACIA_MS && idx === q.correcta;
  const out = { correcta: ok, indiceCorrecto: q.correcta, explicacion: q.explicacion, danioBoss: 0, danioJugador: 0 };
  j.pregunta = null;
  if (ok) {
    j.aciertos++;
    const bonoVel = Math.round(8 * Math.max(0, 1 - t / QUIZ_MS)); j.combo++; j.combo_max = Math.max(j.combo_max, j.combo);
    out.danioBoss = 10 + bonoVel + Math.min(j.combo - 1, 5) * 2; j.hp_boss = Math.max(0, j.hp_boss - out.danioBoss);
  } else {
    j.errores++; j.combo = 0; out.danioJugador = 12; j.hp = Math.max(0, j.hp - 12);
  }
  j.ronda++; s.pistaUsada = 0; j.sala = JSON.stringify(s); log(j, 'quiz', ok ? 'ok' : 'mal', out.danioBoss, out.danioJugador);
  if (j.hp <= 0) perder(j, out); else if (j.hp_boss <= 0) ganarJefe(j, out);
  revisarTiempo(j); guardar(j);
  return { ...out, ...vista(j) };
}

function pista(j) {
  enCurso(j); const s = S_(j);
  if (s.pistaUsada) throw err(400, 'Ya usaste la pista en esta pregunta.');
  if (!j.pregunta) throw err(400, 'No hay pregunta activa.');
  const q = JSON.parse(j.pregunta); const malas = q.opciones.map((_, i) => i).filter((i) => i !== q.correcta);
  s.descartada = malas[Math.floor(Math.random() * malas.length)]; s.pistaUsada = 1; j.pistas++; j.pistas_jefe++;
  j.sala = JSON.stringify(s); guardar(j);
  return { descartar: s.descartada, ...vista(j) };
}

function final(j, body) {
  if (j.estado !== 'final') throw err(400, 'Aún no llegas a la contraseña final.');
  const c = String(body.clave || '').trim().toUpperCase();
  if (c !== CLAVE_FINAL) { j.errores++; guardar(j); throw err(400, 'Contraseña incorrecta. Junta las letras de los jefes.'); }
  j.estado = 'ganado'; j.fin = Date.now(); j.puntaje += 100; guardar(j);
  return { ok: true, ...vista(j) };
}

function ranking(limit = 10) {
  const filas = db.prepare(`SELECT apodo, puntaje, estado, jefe, errores, pistas, inicio, fin FROM jugadores
    WHERE estado != 'jugando' OR puntaje > 0 ORDER BY puntaje DESC, (COALESCE(fin, inicio) - inicio) ASC LIMIT ?`).all(limit);
  return filas.map((f, i) => ({ pos: i + 1, apodo: f.apodo, puntaje: f.puntaje, estado: f.estado,
    jefe: Math.min(f.jefe + (f.estado === 'jugando' ? 1 : 0), 5), segundos: Math.round(((f.fin || Date.now()) - f.inicio) / 1000), errores: f.errores, pistas: f.pistas }));
}

// ---------- Panel admin ----------
function esAdmin(req) {
  const dado = Buffer.from(String(req.headers['x-admin'] || '')), real = Buffer.from(CLAVE_ADMIN);
  return dado.length === real.length && crypto.timingSafeEqual(dado, real);
}
function csv() {
  const filas = db.prepare('SELECT * FROM jugadores ORDER BY puntaje DESC, (COALESCE(fin,inicio)-inicio) ASC').all();
  const esc = (v) => { const s = String(v ?? ''); return /[",\n;]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const lineas = [['posicion', 'apodo', 'estado', 'jefe_alcanzado', 'puntaje', 'tiempo_seg', 'errores', 'aciertos', 'pistas', 'letras', 'inicio'].join(',')];
  filas.forEach((f, i) => lineas.push([i + 1, f.apodo, f.estado, Math.min(f.jefe + 1, 5), f.puntaje, Math.round(((f.fin || Date.now()) - f.inicio) / 1000),
    f.errores, f.aciertos, f.pistas, f.letras, new Date(f.inicio).toISOString()].map(esc).join(',')));
  return '\ufeff' + lineas.join('\r\n') + '\r\n';
}

// ---------- HTTP ----------
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.glb': 'model/gltf-binary', '.png': 'image/png', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.json': 'application/json' };
const PUBLIC = path.join(__dirname, 'public');
function leerJSON(req) {
  return new Promise((resolve, reject) => {
    let n = 0; const partes = [];
    req.on('data', (c) => { n += c.length; if (n > 8192) { reject(err(413, 'Cuerpo muy grande')); req.destroy(); } else partes.push(c); });
    req.on('end', () => { try { resolve(partes.length ? JSON.parse(Buffer.concat(partes).toString()) : {}); } catch { reject(err(400, 'JSON inválido')); } });
    req.on('error', reject);
  });
}
function json(res, status, obj) { res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' }); res.end(JSON.stringify(obj)); }
function estatico(req, res, ruta) {
  if (ruta === '/') ruta = '/index.html'; if (ruta === '/admin') ruta = '/admin.html';
  const archivo = path.normalize(path.join(PUBLIC, decodeURIComponent(ruta)));
  if (!archivo.startsWith(PUBLIC + path.sep)) { res.writeHead(403); return res.end('Prohibido'); }
  fs.stat(archivo, (e, st) => {
    if (e || !st.isFile()) { res.writeHead(404); return res.end('No encontrado'); }
    const ext = path.extname(archivo).toLowerCase();
    res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream', 'Cache-Control': ext === '.glb' || archivo.includes('vendor') ? 'public, max-age=3600' : 'no-cache' });
    fs.createReadStream(archivo).pipe(res);
  });
}

const servidor = http.createServer(async (req, res) => {
  try {
    const ruta = new URL(req.url, 'http://x').pathname, m = req.method;
    if (!ruta.startsWith('/api/')) return estatico(req, res, ruta);
    const token = req.headers['x-token'];
    if (ruta === '/api/ranking' && m === 'GET') return json(res, 200, { ranking: ranking(10) });
    if (ruta.startsWith('/api/admin/')) {
      if (!esAdmin(req)) { await new Promise((r) => setTimeout(r, 400)); return json(res, 401, { error: 'Clave incorrecta' }); }
      if (ruta === '/api/admin/ranking' && m === 'GET') return json(res, 200, { ranking: ranking(500), total: db.prepare('SELECT COUNT(*) n FROM jugadores').get().n });
      if (ruta === '/api/admin/csv' && m === 'GET') { res.writeHead(200, { 'Content-Type': 'text/csv; charset=utf-8', 'Content-Disposition': 'attachment; filename="resultados.csv"' }); return res.end(csv()); }
      if (ruta === '/api/admin/borrar' && m === 'POST') {
        const b = await leerJSON(req);
        if (b.todos === true) { db.exec('DELETE FROM jugadas; DELETE FROM jugadores;'); return json(res, 200, { ok: true }); }
        const r = db.prepare('SELECT id FROM jugadores WHERE apodo=?').get(String(b.apodo || ''));
        if (!r) throw err(404, 'No existe ese jugador');
        db.prepare('DELETE FROM jugadas WHERE jugador_id=?').run(r.id); db.prepare('DELETE FROM jugadores WHERE id=?').run(r.id);
        return json(res, 200, { ok: true });
      }
      throw err(404, 'Ruta no encontrada');
    }
    if (ruta === '/api/entrar' && m === 'POST') return json(res, 200, entrar(await leerJSON(req), token));
    const j = porToken(token);
    if (!j) throw err(401, 'Sesión no encontrada. Entra con tu apodo.');
    revisarTiempo(j);
    if (ruta === '/api/estado' && m === 'GET') return json(res, 200, vista(j));
    if (m !== 'POST') throw err(404, 'Ruta no encontrada');
    const acciones = { '/api/comenzar': () => comenzar(j), '/api/pregunta': () => pregunta(j), '/api/responder': async () => responder(j, await leerJSON(req)), '/api/pista': () => pista(j), '/api/final': async () => final(j, await leerJSON(req)) };
    if (!acciones[ruta]) throw err(404, 'Ruta no encontrada');
    return json(res, 200, await acciones[ruta]());
  } catch (e) {
    if (!e.status) console.error(e);
    json(res, e.status || 500, { error: e.status ? e.message : 'Error interno' });
  }
});
servidor.listen(PORT, HOST, () => console.log(`Kernel Panic escuchando en http://${HOST}:${PORT}  (partida ${DURACION_MIN} min, BD ${DB_PATH})`));
process.on('SIGTERM', () => { servidor.close(() => { db.close(); process.exit(0); }); });
