/**
 * Prueba de interfaz real de ESCAPE OS con Chrome sin cabeza y CDP (sin dependencias npm).
 *
 * Requiere:
 *   - Node.js 22 o posterior (WebSocket y fetch integrados).
 *   - Google Chrome instalado.
 *   - Servidor ESCAPE OS en ejecución con la base de datos vacía (o al menos sin el apodo de prueba).
 *
 * Uso:
 *   ESCAPE_BASE_URL=http://127.0.0.1:8000 ADMIN_PASSWORD="AdminPass_2026" node tests/browser_test.mjs
 *   (En Windows: CHROME_PATH="C:/Program Files/Google/Chrome/Application/chrome.exe")
 */
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, existsSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const BASE = (process.env.ESCAPE_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || 'AdminPass_2026';
const CHROME = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const DEBUG_PORT = Number(process.env.CHROME_DEBUG_PORT || 9333);
const HEADLESS = process.env.CHROME_HEADLESS !== '0';
// Carpeta opcional para guardar capturas de pantalla durante la prueba.
const SHOT_DIR = process.env.SHOT_DIR || '';
if (SHOT_DIR) mkdirSync(SHOT_DIR, { recursive: true });

async function shot(page, filename) {
  if (!SHOT_DIR) return;
  try {
    const res = await page.cdp.send('Page.captureScreenshot', { format: 'png' });
    writeFileSync(join(SHOT_DIR, filename), Buffer.from(res.data, 'base64'));
  } catch (error) {
    console.log(`  (no se pudo guardar la captura ${filename}: ${error.message})`);
  }
}

const profileDir = mkdtempSync(join(tmpdir(), 'escapeos-chrome-'));
const downloadDir = mkdtempSync(join(tmpdir(), 'escapeos-downloads-'));

const results = [];
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function check(name, condition, detail = '') {
  const ok = Boolean(condition);
  results.push({ name, ok, detail });
  console.log(`  [${ok ? 'OK' : 'FAIL'}]   ${name}` + (!ok && detail ? ` -> ${detail}` : ''));
  return ok;
}

function section(title) {
  console.log(`\n== ${title} ==`);
}

class CDP {
  constructor(ws, label) {
    this.ws = ws;
    this.label = label;
    this.nextId = 0;
    this.pending = new Map();
    this.handlers = [];
  }

  static async connect(url, label) {
    const ws = new WebSocket(url);
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error('Tiempo de espera abriendo WebSocket ' + label)), 10000);
      ws.onopen = () => { clearTimeout(timer); resolve(); };
      ws.onerror = () => { clearTimeout(timer); reject(new Error('No se pudo abrir WebSocket ' + label)); };
    });
    const cdp = new CDP(ws, label);
    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.id && cdp.pending.has(msg.id)) {
        const { resolve, reject } = cdp.pending.get(msg.id);
        cdp.pending.delete(msg.id);
        if (msg.error) reject(new Error(`${msg.error.message} (${label})`));
        else resolve(msg.result);
      } else if (msg.method) {
        for (const handler of cdp.handlers) handler(msg);
      }
    };
    return cdp;
  }

  send(method, params = {}) {
    const id = ++this.nextId;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }

  on(handler) {
    this.handlers.push(handler);
  }

  close() {
    try { this.ws.close(); } catch (error) { /* ignorar */ }
  }
}

class Page {
  constructor(cdp) {
    this.cdp = cdp;
    this.errors = [];
    cdp.on((msg) => {
      if (msg.method === 'Runtime.exceptionThrown') {
        const d = msg.params.exceptionDetails;
        this.errors.push('EXCEPTION: ' + (d.exception?.description || d.text));
      }
      if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') {
        this.errors.push('CONSOLE ERROR: ' + msg.params.args.map((a) => a.value ?? a.description ?? '').join(' '));
      }
      if (msg.method === 'Log.entryAdded' && msg.params.entry.level === 'error') {
        this.errors.push(`LOG ERROR: ${msg.params.entry.text} ${msg.params.entry.url || ''}`.trim());
      }
    });
  }

  async init() {
    await this.cdp.send('Page.enable');
    await this.cdp.send('Runtime.enable');
    await this.cdp.send('Log.enable');
  }

  async evaluate(expression) {
    const res = await this.cdp.send('Runtime.evaluate', {
      expression,
      awaitPromise: true,
      returnByValue: true,
      userGesture: true,
    });
    if (res.exceptionDetails) {
      throw new Error('Error evaluando JS: ' + (res.exceptionDetails.exception?.description || res.exceptionDetails.text));
    }
    return res.result.value;
  }

  async waitFor(expression, timeout = 10000, label = expression) {
    const start = Date.now();
    let lastError = '';
    while (Date.now() - start < timeout) {
      try {
        if (await this.evaluate(expression)) return true;
      } catch (error) {
        lastError = error.message;
      }
      await sleep(120);
    }
    throw new Error(`Timeout esperando: ${label}${lastError ? ' | ' + lastError : ''} | errores JS: ${JSON.stringify(this.errors)}`);
  }

  async goto(path) {
    await this.cdp.send('Page.navigate', { url: BASE + path });
    await sleep(150);
    await this.waitFor("document.readyState === 'complete'", 20000, 'cargar ' + path);
  }

  async reload() {
    await this.cdp.send('Page.reload', {});
    await sleep(300);
    await this.waitFor("document.readyState === 'complete'", 20000, 'recargar');
  }

  text(selector) {
    return this.evaluate(`(() => { const e = document.querySelector(${JSON.stringify(selector)}); return e ? e.textContent.trim() : null; })()`);
  }

  count(selector) {
    return this.evaluate(`document.querySelectorAll(${JSON.stringify(selector)}).length`);
  }

  waitText(selector, expected, timeout = 10000) {
    return this.waitFor(
      `(() => { const e = document.querySelector(${JSON.stringify(selector)}); return !!e && e.textContent.trim().includes(${JSON.stringify(expected)}); })()`,
      timeout,
      `${selector} contiene "${expected}"`,
    );
  }

  async click(selector) {
    const ok = await this.evaluate(`(() => { const e = document.querySelector(${JSON.stringify(selector)}); if (!e) return false; e.click(); return true; })()`);
    if (!ok) throw new Error('No se encontró el elemento ' + selector);
  }

  async setValue(selector, value) {
    const ok = await this.evaluate(`(() => {
      const e = document.querySelector(${JSON.stringify(selector)});
      if (!e) return false;
      e.focus();
      e.value = ${JSON.stringify(value)};
      e.dispatchEvent(new Event('input', { bubbles: true }));
      e.dispatchEvent(new Event('change', { bubbles: true }));
      return true;
    })()`);
    if (!ok) throw new Error('No se encontró el campo ' + selector);
  }

  async clickToken(token) {
    const ok = await this.evaluate(`(() => {
      const b = [...document.querySelectorAll('.token-chip')].find((x) => x.textContent.trim() === ${JSON.stringify(token)});
      if (!b) return false;
      b.click();
      return true;
    })()`);
    if (!ok) throw new Error('No se encontró la ficha ' + token);
  }

  async submitAnswer(value) {
    await this.setValue('#answer-input', value);
    await this.click('#answer-form button[type="submit"]');
  }

  async nextRoom() {
    await this.click('#clear-next');
  }
}

// ----------------------------------------------------------------------------
// Flujo principal
// ----------------------------------------------------------------------------
async function main() {
  if (!existsSync(CHROME)) throw new Error('No se encontró Chrome en ' + CHROME);
  const args = [
    `--remote-debugging-port=${DEBUG_PORT}`,
    `--user-data-dir=${profileDir}`,
    '--no-first-run',
    '--no-default-browser-check',
    '--disable-gpu',
    '--disable-extensions',
    '--window-size=1400,1000',
    'about:blank',
  ];
  if (HEADLESS) args.unshift('--headless=new');
  const chrome = spawn(CHROME, args, { stdio: 'ignore' });
  const cleanup = () => {
    try { chrome.kill(); } catch (error) { /* ignorar */ }
    setTimeout(() => { try { rmSync(profileDir, { recursive: true, force: true }); } catch (error) { /* ignorar */ } }, 800);
  };

  try {
    // Esperar a que Chrome exponga el punto de depuración
    let version = null;
    for (let i = 0; i < 60; i++) {
      try {
        const res = await fetch(`http://127.0.0.1:${DEBUG_PORT}/json/version`);
        if (res.ok) { version = await res.json(); break; }
      } catch (error) { /* aún arrancando */ }
      await sleep(250);
    }
    if (!version) throw new Error('Chrome no expuso el puerto de depuración');
    console.log('Chrome:', version.Browser);

    const tabRes = await fetch(`http://127.0.0.1:${DEBUG_PORT}/json/new?about:blank`, { method: 'PUT' });
    const target = await tabRes.json();
    const cdp = await CDP.connect(target.webSocketDebuggerUrl, 'tab');
    const page = new Page(cdp);
    await page.init();

    // Descargas permitidas en una carpeta temporal (para comprobar el CSV)
    try {
      await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: downloadDir, eventsEnabled: true });
    } catch (error) {
      await cdp.send('Page.setDownloadBehavior', { behavior: 'allow', downloadPath: downloadDir });
    }

    const nickname = 'Web' + Math.random().toString(36).slice(2, 7).toUpperCase();

    // ------------------------------------------------------------------ inicio
    section('Inicio (/)');
    await page.goto('/');
    await page.waitFor("!!document.querySelector('#start-form')", 10000, 'formulario de apodo');
    check('Título de la página', (await page.evaluate('document.title')).includes('ESCAPE OS'));
    await page.waitFor("!document.querySelector('#ranking-empty').hidden || !document.querySelector('#ranking-table').hidden", 8000, 'ranking cargado');
    check('Sección de ranking termina de cargar (sin error de red)', !(await page.text('#ranking-empty')).includes('No se pudo'));
    check('Estadísticas del hero visibles', (await page.count('.hero-stats li')) === 3);
    check('Tarjetas de las 5 salas visibles', (await page.count('.room-card')) === 5);
    check('Sin errores de JavaScript en inicio', page.errors.length === 0, JSON.stringify(page.errors));
    await shot(page, '01-inicio.png');

    // ------------------------------------------------------------ iniciar sesión
    section('Inicio de partida e interfaz de juego (/jugar)');
    await page.setValue('#nickname', nickname);
    await page.click('#start-btn');
    await page.waitFor("location.pathname === '/jugar' && !!document.querySelector('#answer-form')", 10000, 'carga de la sala 1');
    check('Redirige a /jugar y muestra el formulario de respuesta', true);
    check('Apodo en el HUD', (await page.text('#hud-nick')) === nickname, await page.text('#hud-nick'));
    await page.waitText('.room-title', 'El proceso perdido');
    check('Título de sala 1', true);
    const timer = await page.text('#hud-timer');
    check('Temporizador visible en formato mm:ss', /^\d{2}:\d{2}$/.test(timer), timer);
    check('Barra de progreso con 5 nodos', (await page.count('.prog-node')) === 5);
    check('Progreso inicial: 1 actual y 4 bloqueadas',
      (await page.count('.prog-node.current')) === 1 && (await page.count('.prog-node.locked')) === 4);
    check('Mapa lateral con 5 salas', (await page.count('.map-item')) === 5);
    check('Consola de pistas con fichas de comando', (await page.count('.chips-widget, .widget .token-chip')) >= 10);
    check('Salida de consola con el proceso intruso', (await page.text('.clue')).includes('loop.sh'));
    await shot(page, '02-sala1.png');

    // ------------------------------------------------------------------- sala 1
    section('Sala 1 · pista, error, acierto y modal');
    await page.click('#hint-btn');
    await page.waitFor("!!document.querySelector('.hint-revealed')", 8000, 'pista revelada');
    check('Pista revelada en pantalla', (await page.text('.hint-revealed')).includes('kill -9 812'));
    check('Indicador de pistas = 1', (await page.text('#hud-hints')) === '1');
    check('Insignia "Pista utilizada" visible', (await page.count('.badge-hint')) === 1);

    await page.submitAnswer('kill 812');
    await page.waitFor("!document.querySelector('#feedback').hidden && document.querySelector('#feedback').classList.contains('bad')", 8000, 'mensaje de error');
    check('Respuesta incorrecta muestra aviso rojo', (await page.text('#feedback')).includes('incorrecta'));
    check('Indicador de errores = 1', (await page.text('#hud-errors')) === '1');

    await page.submitAnswer('kill -9 812');
    await page.waitFor("!!document.querySelector('.clear-modal')", 8000, 'modal de sala superada');
    check('Modal de sala superada con +75 puntos (100 - 25 de pista)', (await page.text('.clear-points strong')) === '+75', await page.text('.clear-points strong'));
    check('Nota de penalización por pista visible', (await page.text('.clear-note')).includes('25 pts por usar pista'));
    check('Puntuación acumulada 75 en el modal', (await page.text('.clear-total strong')) === '75');
    check('HUD de puntos = 75', (await page.text('#hud-score')) === '75');
    await shot(page, '03-sala-superada.png');

    await page.nextRoom();
    await page.waitText('.room-title', 'La memoria oculta');
    check('Avanza a la sala 2', true);
    check('Progreso: 1 resuelta y 1 actual',
      (await page.count('.prog-node.done')) === 1 && (await page.count('.prog-node.current')) === 1);

    // ------------------------------------------------- recarga (persistencia real)
    section('Persistencia al recargar la página (F5 en el navegador)');
    await page.reload();
    await page.waitFor("!!document.querySelector('#answer-form')", 10000, 'sala 2 tras recargar');
    await page.waitText('.room-title', 'La memoria oculta');
    check('Tras recargar sigue en la sala 2', true);
    check('Tras recargar conserva puntos (75), pistas (1) y errores (1)',
      (await page.text('#hud-score')) === '75' && (await page.text('#hud-hints')) === '1' && (await page.text('#hud-errors')) === '1',
      `${await page.text('#hud-score')}/${await page.text('#hud-hints')}/${await page.text('#hud-errors')}`);
    check('Tras recargar el progreso muestra 1/5 salas', (await page.text('#progress-text')).includes('1 / 5'));
    check('Tras recargar la pista de la sala 1 sigue registrada en el mapa', (await page.text('.map-item.solved')).includes('+75'));
    check('Tras recargar el apodo se mantiene', (await page.text('#hud-nick')) === nickname);

    // ------------------------------------------------------------------- sala 2
    section('Sala 2 · memoria y paginación');
    check('Clue de paginación: dirección lógica y tabla de páginas',
      (await page.text('.paging-grid')).includes('1300') && (await page.count('.pt-cell')) === 8 &&
      (await page.text('.pt-cell.hl')).includes('Marco 3'));
    await page.submitAnswer('788');
    await page.waitFor("!!document.querySelector('.clear-modal')", 8000, 'modal sala 2');
    check('Sala 2 superada con +120 puntos', (await page.text('.clear-points strong')) === '+120');
    await page.nextRoom();
    await page.waitText('.room-title', 'El bloqueo del sistema');
    check('Avanza a la sala 3', true);

    // ------------------------------------------------------------------- sala 3
    section('Sala 3 · interbloqueos (fichas de secuencia)');
    check('Tabla del banquero con 5 procesos', (await page.count('.matrix-table tbody tr')) === 5);
    await shot(page, '04-sala3.png');
    for (const token of ['P1', 'P3', 'P4', 'P2', 'P0']) await page.clickToken(token);
    check('Las fichas construyen la secuencia "P1, P3, P4, P2, P0"',
      (await page.evaluate("document.querySelector('#answer-input').value")) === 'P1, P3, P4, P2, P0',
      await page.evaluate("document.querySelector('#answer-input').value"));
    check('Fichas marcadas como activas', (await page.count('.token-chip.active')) === 5);
    await page.click('#answer-form button[type="submit"]');
    await page.waitFor("!!document.querySelector('.clear-modal')", 8000, 'modal sala 3');
    check('Sala 3 superada con +140 puntos', (await page.text('.clear-points strong')) === '+140');
    await page.nextRoom();
    await page.waitText('.room-title', 'Los permisos secretos');
    check('Avanza a la sala 4', true);

    // ------------------------------------------------------------------- sala 4
    section('Sala 4 · permisos (panel interactivo + octal)');
    check('Panel de permisos con 9 interruptores', (await page.count('.perm-toggle')) === 9);
    await shot(page, '05-sala4.png');
    for (const label of [
      'Lectura para Propietario', 'Escritura para Propietario', 'Ejecución para Propietario',
      'Lectura para Grupo', 'Ejecución para Grupo',
    ]) {
      await page.click(`.perm-toggle[aria-label="${label}"]`);
    }
    check('La vista previa simbólica coincide con -rwxr-x---',
      (await page.text('.perm-preview-chars')) === '-rwxr-x---', await page.text('.perm-preview-chars'));
    check('El panel confirma permisos correctos',
      (await page.evaluate("document.querySelector('.perm-preview-status').classList.contains('match')")) === true,
      await page.text('.perm-preview-status'));
    await page.submitAnswer('750');
    await page.waitFor("!!document.querySelector('.clear-modal')", 8000, 'modal sala 4');
    check('Sala 4 superada con +110 puntos', (await page.text('.clear-points strong')) === '+110');
    await page.nextRoom();
    await page.waitText('.room-title', 'El núcleo del sistema');
    check('Avanza a la sala 5', true);

    // ------------------------------------------------------------------- sala 5
    section('Sala 5 · systemctl (fichas de comando)');
    for (const token of ['systemctl', 'enable', '--now', 'escape-gate']) await page.clickToken(token);
    check('Las fichas construyen "systemctl enable --now escape-gate"',
      (await page.evaluate("document.querySelector('#answer-input').value")) === 'systemctl enable --now escape-gate',
      await page.evaluate("document.querySelector('#answer-input').value"));
    await page.click('#answer-form button[type="submit"]');
    await page.waitFor("!!document.querySelector('.clear-modal')", 8000, 'modal sala 5');
    check('Última sala superada con +130 puntos', (await page.text('.clear-points strong')) === '+130');
    check('Puntuación final acumulada 575', (await page.text('.clear-total strong')) === '575');
    await page.nextRoom();
    await page.waitFor("location.pathname === '/victoria' && !!document.querySelector('#victory-content') && !document.querySelector('#victory-content').hidden", 10000, 'pantalla de victoria');
    check('Redirige a la pantalla de victoria', true);

    // ---------------------------------------------------------------- victoria
    section('Pantalla de victoria (/victoria)');
    await page.waitFor("document.querySelector('#v-score').textContent === '575'", 5000, 'contador de puntos');
    check('Victoria muestra el apodo', (await page.text('#v-nick')) === nickname);
    check('Victoria muestra 575 puntos', (await page.text('#v-score')) === '575');
    check('Victoria muestra la posición del ranking', /^\d+$/.test(await page.text('#v-rank')), await page.text('#v-rank'));
    check('Victoria muestra tiempo empleado', /\d/.test(await page.text('#v-time')), await page.text('#v-time'));
    check('Victoria muestra 5/5 salas, 1 pista y 1 error',
      (await page.text('#v-rooms-count')) === '5/5' && (await page.text('#v-hints')) === '1' && (await page.text('#v-errors')) === '1');
    check('Desglose con 5 salas', (await page.count('.v-room')) === 5);
    check('Desglose incluye la sala 1 con +75 pts y la sala 3 con +140 pts',
      (await page.text('#v-rooms-list')).includes('+75 pts') && (await page.text('#v-rooms-list')).includes('+140 pts'));
    check('El desglose conserva los estilos (tarjetas en rejilla)',
      (await page.evaluate("getComputedStyle(document.querySelector('#v-rooms-list')).display")) === 'grid' &&
      (await page.evaluate("getComputedStyle(document.querySelector('.victory-breakdown')).borderRadius")) !== '0px');
    await sleep(600);
    await shot(page, '06-victoria.png');
    check('Sin errores de JavaScript en el juego ni en victoria', page.errors.length === 0, JSON.stringify(page.errors));

    // ------------------------------------------------------------------- admin
    section('Panel administrativo (/admin)');
    const adminTabRes = await fetch(`http://127.0.0.1:${DEBUG_PORT}/json/new?about:blank`, { method: 'PUT' });
    const adminTarget = await adminTabRes.json();
    const adminCdp = await CDP.connect(adminTarget.webSocketDebuggerUrl, 'admin');
    const admin = new Page(adminCdp);
    await admin.init();

    await admin.goto('/admin');
    await admin.waitFor("!document.querySelector('#admin-login').hidden", 10000, 'formulario de acceso admin');
    check('Muestra el login del panel', (await admin.count('#admin-password')) === 1);
    await shot(admin, '07-admin-login.png');
    check('El panel no es visible antes de autenticar', (await admin.evaluate("document.querySelector('#admin-app').hidden")) === true);

    await admin.setValue('#admin-password', 'contraseña-incorrecta');
    await admin.click('#login-btn');
    await admin.waitFor("!document.querySelector('#login-error').hidden", 8000, 'error de login');
    check('Contraseña incorrecta muestra error', (await admin.text('#login-error')).includes('Contraseña incorrecta'));
    check('Sigue sin acceso al panel', (await admin.evaluate("document.querySelector('#admin-app').hidden")) === true);
    admin.errors.length = 0; // el 401 de red es esperado en esta prueba

    await admin.setValue('#admin-password', ADMIN_PASSWORD);
    await admin.click('#login-btn');
    await admin.waitFor("!document.querySelector('#admin-app').hidden", 10000, 'panel admin visible');
    await admin.waitFor("document.querySelectorAll('#admin-tbody tr.game-row').length > 0", 8000, 'filas de partidas');
    check('Acceso correcto muestra el panel', true);
    check('Tarjetas de estadísticas', (await admin.count('.stat-card')) === 10);
    const rowText = await admin.evaluate(`(() => { const r = [...document.querySelectorAll('#admin-tbody tr.game-row')].find((x) => x.textContent.includes(${JSON.stringify(nickname)})); return r ? r.textContent.replace(/\\s+/g, ' ').trim() : null; })()`);
    check('La tabla lista la partida del jugador', Boolean(rowText) && rowText.includes(nickname), String(rowText));
    check('La fila muestra 575 / 600, Completada y 5/5',
      Boolean(rowText) && rowText.includes('575 / 600') && rowText.includes('Completada') && rowText.includes('5/5'), String(rowText));

    await admin.evaluate(`(() => { const r = [...document.querySelectorAll('#admin-tbody tr.game-row')].find((x) => x.textContent.includes(${JSON.stringify(nickname)})); [...r.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Detalle').click(); })()`);
    await admin.waitFor("!!document.querySelector('.detail-row')", 5000, 'detalle desplegado');
    await shot(admin, '08-admin-panel.png');
    check('Detalle con 5 salas', (await admin.count('.detail-room')) === 5);
    const detailText = await admin.text('.detail-box');
    check('Detalle: sala 1 con 75 / 100, 1 error y pista usada',
      detailText.includes('75 / 100') && detailText.includes('Sí (−25 pts)') && detailText.includes('Resuelta'), detailText.slice(0, 200));
    check('Detalle: duración registrada', /Tiempo\s+\d+m \d{2}s/.test(detailText.replace(/\s+/g, ' ')) || /Tiempo\s+\d+h/.test(detailText.replace(/\s+/g, ' ')));

    // Orden, filtro y búsqueda
    await admin.setValue('#sort-select', 'duration');
    check('Ordenar por tiempo mantiene la partida visible',
      (await admin.evaluate(`[...document.querySelectorAll('#admin-tbody tr.game-row')].some((x) => x.textContent.includes(${JSON.stringify(nickname)}))`)) === true);
    await admin.click('#order-btn');
    check('Botón de orden cambia a ascendente', (await admin.text('#order-btn')) === '↑ Asc', await admin.text('#order-btn'));
    await admin.click('#order-btn');
    await admin.setValue('#sort-select', 'score');
    await admin.setValue('#search-input', nickname);
    await admin.waitFor("document.querySelectorAll('#admin-tbody tr.game-row').length === 1", 5000, 'filtro por apodo');
    check('La búsqueda por apodo deja solo esa partida', (await admin.count('#admin-tbody tr.game-row')) === 1);
    await admin.setValue('#search-input', 'zzzz-sin-resultados');
    await admin.waitFor("!document.querySelector('#admin-empty').hidden", 5000, 'estado vacío del filtro');
    check('Filtro sin resultados muestra aviso', (await admin.text('#admin-empty')).includes('No hay partidas'));
    await admin.setValue('#search-input', nickname);

    // Descarga CSV
    section('Descarga CSV desde el panel');
    await admin.click('#export-btn');
    let csvFile = null;
    for (let i = 0; i < 40; i++) {
      const files = readdirSync(downloadDir).filter((f) => f.toLowerCase().endsWith('.csv'));
      if (files.length > 0) { csvFile = files[0]; break; }
      await sleep(200);
    }
    check('Se descarga un archivo .csv', Boolean(csvFile), csvFile || 'sin archivo');
    if (csvFile) {
      const csvContent = readFileSync(join(downloadDir, csvFile), 'utf8');
      check('Nombre del CSV con marca de tiempo', /^escape-os-resultados-\d{8}-\d{6}\.csv$/.test(csvFile), csvFile);
      check('CSV con BOM UTF-8', csvContent.charCodeAt(0) === 0xFEFF);
      const lines = csvContent.replace(/^\uFEFF/, '').trim().split(/\r?\n/);
      check('CSV separado por ";" con cabecera completa', lines[0].startsWith('id_partida;apodo;estado;puntuacion;') && lines[0].split(';').length === 33, lines[0].slice(0, 80));
      const dataLine = lines.find((l) => l.includes(';' + nickname + ';'));
      check('CSV contiene la partida del jugador con 575 puntos', Boolean(dataLine) && dataLine.split(';')[3] === '575', dataLine || 'sin fila');
    }
    await admin.waitFor("!document.querySelector('#toast').hidden", 5000, 'aviso de descarga');
    check('Aviso de descarga visible', (await admin.text('#toast')).includes('CSV descargado'), await admin.text('#toast'));

    // Eliminar partida
    section('Eliminar partida desde el panel');
    await admin.evaluate(`(() => { const r = [...document.querySelectorAll('#admin-tbody tr.game-row')].find((x) => x.textContent.includes(${JSON.stringify(nickname)})); [...r.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Eliminar').click(); })()`);
    await admin.waitFor("!!document.querySelector('.admin-modal')", 5000, 'modal de confirmación');
    check('Modal de confirmación menciona al jugador', (await admin.text('.admin-modal')).includes(nickname));
    await admin.evaluate(`(() => { const b = [...document.querySelectorAll('.admin-modal button')].find((x) => x.textContent.includes('Eliminar definitivamente')); b.click(); })()`);
    await admin.waitFor("document.querySelector('#admin-modal-root').hidden", 8000, 'modal cerrado tras eliminar');
    await admin.waitFor(`![...document.querySelectorAll('#admin-tbody tr.game-row')].some((x) => x.textContent.includes(${JSON.stringify(nickname)}))`, 8000, 'fila eliminada');
    check('La partida eliminada desaparece de la tabla', true);
    await admin.waitFor("!document.querySelector('#toast').hidden && document.querySelector('#toast').textContent.includes('eliminada')", 5000, 'aviso de borrado');
    check('Aviso de partida eliminada', (await admin.text('#toast')).includes('eliminada'));

    // Cerrar sesión
    await admin.click('#logout-btn');
    await admin.waitFor("!document.querySelector('#admin-login').hidden", 8000, 'vuelta al login');
    check('Cerrar sesión vuelve al login', (await admin.evaluate("document.querySelector('#admin-app').hidden")) === true);
    check('Sin errores de JavaScript en el panel administrativo', admin.errors.length === 0, JSON.stringify(admin.errors));

    adminCdp.close();
    cdp.close();
  } finally {
    cleanup();
  }
}

main()
  .catch((error) => {
    console.error('\nERROR EN LA PRUEBA DE NAVEGADOR:', error.message);
    results.push({ name: 'Ejecución completa de la prueba de navegador', ok: false, detail: error.message });
  })
  .finally(() => {
    const failed = results.filter((r) => !r.ok);
    console.log('\n' + '='.repeat(64));
    console.log(`RESULTADO NAVEGADOR: ${results.length - failed.length}/${results.length} comprobaciones superadas`);
    if (failed.length > 0) {
      console.log('FALLOS:');
      for (const f of failed) console.log(`  - ${f.name}: ${f.detail}`);
      process.exit(1);
    }
    console.log('Todas las comprobaciones de interfaz superadas.');
    process.exit(0);
  });
