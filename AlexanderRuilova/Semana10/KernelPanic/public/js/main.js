// Kernel Panic - controlador del juego: Quiz-pelea de comandos de Linux
import { Escena } from './escena.js';
import { Audio } from './audio.js';

const $ = (id) => document.getElementById(id);
const esp = (ms) => new Promise((r) => setTimeout(r, ms));
const NOMBRES_JEFE = ['Zombi', 'Hidra Round Robin', 'Fuga de Memoria', 'Gemelos Deadlock', 'Kernel Panic'];
const esc_ = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

let esc, S = null, token = localStorage.getItem('kp_token') || '';
let ciclo = 0, ivActual = null, relojTotal = {};

// ---------- API ----------
async function api(ruta, metodo = 'GET', cuerpo) {
  const r = await fetch('/api/' + ruta, { method: metodo, headers: { 'Content-Type': 'application/json', 'X-Token': token }, body: cuerpo ? JSON.stringify(cuerpo) : undefined });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(d.error || 'Error de red'); e.status = r.status; throw e; }
  return d;
}

// ---------- Ventanas y efectos ----------
const ver = (id, v = true) => $(id).classList.toggle('oculta', !v);
function msg(titulo, html, boton = 'Aceptar', fondo = true) {
  return new Promise((res) => {
    $('msg-titulo').textContent = titulo; $('msg-cuerpo').innerHTML = html; $('msg-ok').textContent = boton;
    $('ventana-msg').classList.toggle('fondo', fondo); ver('ventana-msg');
    const cerrar = () => { ver('ventana-msg', false); $('msg-ok').onclick = null; $('msg-x').onclick = null; Audio.click(); res(); };
    $('msg-ok').onclick = cerrar; $('msg-x').onclick = cerrar; $('msg-ok').focus();
  });
}
function banner(html, ms = 1400) {
  const b = $('banner'); b.innerHTML = html; b.classList.remove('oculta'); b.style.animation = 'none'; void b.offsetWidth; b.style.animation = '';
  if (ms) setTimeout(() => { if (b.innerHTML === html) b.classList.add('oculta'); }, ms);
}
function numero(txt, quien, clase) {
  const p = esc.proyectar(quien); const d = document.createElement('div');
  d.className = 'num ' + clase; d.textContent = txt; d.style.left = p.x + (Math.random() * 40 - 20) + 'px'; d.style.top = p.y + 'px';
  $('numeros').appendChild(d); setTimeout(() => d.remove(), 1200);
}
function flash() { const v = $('velo'); v.classList.remove('flash'); void v.offsetWidth; v.classList.add('flash'); }

const AYUDA = `<div class="desglose">
<p><b>Eres el usuario azul. Tienes que vencer a 5 jefes respondiendo preguntas sobre comandos de Linux.</b></p>
<p>✅ Si <b>aciertas</b>, golpeas al jefe. Cuanto más rápido respondes, más daño haces, y las rachas suman extra.</p>
<p>❌ Si <b>fallas</b> o se acaba el tiempo, el jefe te golpea.</p>
<p>📈 Cada jefe es más difícil que el anterior.</p>
<p>💡 La <b>pista</b> descarta una opción incorrecta y cuesta 15 puntos.</p>
<p>🔑 Cada jefe suelta una letra; con las 5 formas la contraseña final.</p></div>`;
const REGLAS = () => `<div class="desglose"><p><b>Objetivo:</b> responde las preguntas de comandos de Linux.</p>
<p>Acierto = golpeas al jefe · Fallo = te golpea.</p><p>Usa las teclas <b>1, 2, 3</b> para responder rápido.</p></div>`;

// ---------- Arranque ----------
async function arrancar() {
  esc = new Escena($('lienzo')); window.__esc = esc;
  try { await esc.cargar((p, n) => { $('carga-barra').style.width = Math.round(p * 100) + '%'; $('carga-txt').textContent = 'Cargando ' + n + '...'; }); }
  catch (e) { $('carga-txt').textContent = 'Error cargando modelos: ' + e.message; return; }
  ver('pantalla-carga', false); conectarUI(); relojBandeja();
  if (token) {
    try { S = await api('estado'); await retomar(S); return; }
    catch (e) { if (e.status === 401) { token = ''; localStorage.removeItem('kp_token'); } }
  }
  irTitulo();
}
function irTitulo() { esc.ponerModo('titulo'); ver('hud', false); ver('pantalla-titulo'); $('t-ventana').textContent = 'Kernel Panic'; $('apodo').focus(); }

async function retomar(v) {
  S = v;
  if (v.jugador.estado === 'final') { await prepararEscena(v); return pedirClave(); }
  if (v.jugador.estado !== 'jugando') return fin_(v);
  await entrarSala(v);
}
async function iniciarJuego() {
  Audio.activar(); Audio.click();
  const apodo = $('apodo').value.trim(); $('titulo-error').textContent = '';
  if (apodo.length < 2) { $('titulo-error').textContent = 'Escribe un apodo de al menos 2 caracteres.'; return; }
  try {
    const r = await api('entrar', 'POST', { apodo }); token = r.token; localStorage.setItem('kp_token', token); S = r;
    ver('pantalla-titulo', false);
    if (!r.reanudado) await msg('Cómo jugar', AYUDA, '¡Entendido!');
    await entrarSala(r);
  } catch (e) { $('titulo-error').textContent = e.message; }
}

async function prepararEscena(v) {
  Audio.activar(); Audio.musica('pelea'); ver('pantalla-titulo', false); ver('hud'); esc.ponerModo('combate');
  actualizarHud(v, true); $('t-ventana').textContent = 'Kernel Panic — ' + v.jefe.nombre;
  if (v.jugador.estado === 'final') { esc.ponerJefe(4, false); esc.jefeG.visible = false; return; }
  await esc.ponerJefe(v.jefe.idx, v.esperando);
}
async function entrarSala(v) {
  await prepararEscena(v);
  if (v.esperando) {
    ocultarPaneles(); $('tell-texto').textContent = '> ' + v.jefe.sub;
    Audio.sudo(); esc.sacudir(0.5);
    await msg(`${v.jefe.nombre} — ${v.jefe.sub}`, `<p><i>“${esc_(v.jefe.intro)}”</i></p>${REGLAS()}`, '¡Comenzar!');
    try { S = await api('comenzar', 'POST'); } catch (e) { return msg('Error', esc_(e.message)); }
    v = S;
  }
  iniciarModo(v);
}
function iniciarModo(v) {
  S = v; const m = v.jefe.modo; ocultarPaneles();
  $('terminal').classList.add('oculta'); turnoQuiz();
}

// ---------- HUD ----------
function actualizarHud(v, instante = false) {
  const j = v.jugador, b = v.jefe;
  $('hud-apodo').textContent = j.apodo; $('hud-puntaje').textContent = j.puntaje + ' pts';
  $('vida-j').style.width = (100 * j.hp / j.hpMax) + '%'; $('vida-j-n').textContent = j.hp;
  $('vida-b').style.width = (100 * b.hp / b.hpMax) + '%'; $('vida-b-n').textContent = b.hp;
  $('hud-jefe').textContent = `${b.idx + 1}/${v.totalJefes} · ${b.nombre}`;
  $('hud-ronda').textContent = 'Ronda ' + v.ronda;
  $('hud-sub').textContent = b.modoNombre + ' — ' + b.sub; $('hud-combo').textContent = 'Racha: ' + j.combo;
  pintarLetras($('letras'), j.letras);
  if (instante) { $('vida-j').style.transition = $('vida-b').style.transition = 'none'; requestAnimationFrame(() => { $('vida-j').style.transition = $('vida-b').style.transition = ''; }); }
}
const hudDerrotado = (r, antes) => (r.jefeDerrotado ? { ...r, jefe: { ...antes.jefe, hp: 0 }, ronda: antes.ronda } : r);
function pintarLetras(el, letras) {
  el.innerHTML = ''; for (let i = 0; i < 5; i++) { const s = document.createElement('span'); s.textContent = letras[i] || '?'; if (!letras[i]) s.className = 'vacia'; el.appendChild(s); }
}
function ocultarPaneles() { ['panel-quiz'].forEach((p) => ver(p, false)); ver('caja-barra', false); $('reloj-ronda').textContent = ''; }
function mostrar(panel) { ocultarPaneles(); ver('panel-' + panel); ver('caja-barra'); }
function limpiarTimer() { if (ivActual) { clearInterval(ivActual); ivActual = null; } }
function setReloj(restMs, totalMs) {
  const rest = Math.max(0, restMs); $('reloj-ronda').textContent = Math.ceil(rest / 1000); $('reloj-ronda').classList.toggle('urgente', rest < 3000);
  $('barra-ronda').style.width = (100 * rest / totalMs) + '%';
}
function setPista(on) { $('btn-pista').disabled = !on; }

// ---------- Cierre común tras una acción ----------
async function cierre(r, antes, ci, siguiente) {
  if (ci !== ciclo) return;
  if (r.estado === 'perdido') { Audio.derrota(); await esc.derrotarJugador(); return fin_(r); }
  if (r.estado === 'tiempo') return fin_(r);
  if (r.jefeDerrotado) return victoriaJefe(r, antes);
  siguiente();
}
async function victoriaJefe(r, antes) {
  ciclo++; limpiarTimer(); ocultarPaneles(); $('banner').classList.add('oculta');
  Audio.victoria(); await esc.derrotarJefe(); pintarLetras($('letras'), r.jugador.letras);
  const d = r.desglose;
  await msg(`¡${esc_(antes.jefe.nombre)} derrotado!`, `<div class="grande-letra">${r.letra}</div>
    <div class="desglose"><p style="text-align:center">Letra obtenida: <b>${r.letra}</b></p>
    Base: <b>+${d.base}</b> · Vida restante: <b>+${d.hp}</b> · Rapidez: <b>+${d.rapidez}</b><br>Racha máxima: <b>+${d.combo}</b> · Pistas: <b>${d.pistas}</b><br><b style="font-size:16px">Total de la sala: +${r.ganado} pts</b></div>`, 'Continuar');
  S = r;
  if (r.estado === 'final') return pedirClave();
  actualizarHud(r, true); $('t-ventana').textContent = 'Kernel Panic — ' + r.jefe.nombre;
  await esc.ponerJefe(r.jefe.idx, true);
  await entrarSalaNueva(r);
}
async function entrarSalaNueva(v) {
  ocultarPaneles(); $('tell-texto').textContent = '> ' + v.jefe.sub; Audio.sudo(); esc.sacudir(0.5);
  await msg(`${v.jefe.nombre} — ${v.jefe.sub}`, `<p><i>“${esc_(v.jefe.intro)}”</i></p>${REGLAS()}`, '¡Comenzar!');
  S = await api('comenzar', 'POST'); iniciarModo(S);
}

// =====================================================================
// QUIZ-PELEA
// =====================================================================
function pintarPregunta(q, ci, alResponder, titulo) {
  mostrar('quiz'); $('q-titulo').textContent = titulo; $('q-tema').textContent = q.tema; $('q-texto').textContent = q.texto; $('q-res').innerHTML = '';
  const cont = $('q-opciones'); cont.innerHTML = ''; let respondida = false;
  q.opciones.forEach((t, i) => {
    const b = document.createElement('button'); b.className = 'btn'; b.textContent = `${String.fromCharCode(65 + i)}) ${t}`; b.dataset.i = i;
    b.onclick = () => { if (!respondida) { respondida = true; limpiarTimer(); alResponder(i); } }; cont.appendChild(b);
  });
  if (q.descartada !== null && q.descartada !== undefined) { const b = cont.children[q.descartada]; b.classList.add('tachada'); b.disabled = true; }
  setPista(!q.pistaUsada);
  const t0 = performance.now(), total = q.msTotal, rest0 = q.msLimite;
  setReloj(rest0, total); limpiarTimer();
  ivActual = setInterval(() => {
    if (ci !== ciclo) { limpiarTimer(); return; }
    const rest = rest0 - (performance.now() - t0); setReloj(rest, total);
    if (rest <= 0 && !respondida) { respondida = true; limpiarTimer(); alResponder(-1); }
  }, 100);
  window.__tachar = (idx) => { const b = cont.children[idx]; if (b) { b.classList.add('tachada'); b.disabled = true; } };
  window.__bloquearPreg = () => { respondida = true; [...cont.children].forEach((b) => (b.disabled = true)); };
}
function mostrarFeedback(r) {
  const cont = $('q-opciones');
  [...cont.children].forEach((b, i) => { b.disabled = true; if (i === r.indiceCorrecto) b.classList.add('bien'); });
  const mal = [...cont.children].find((b) => !b.classList.contains('bien') && b.dataset.sel === '1'); if (mal) mal.classList.add('mal');
  $('q-res').innerHTML = (r.correcta ? '<span class="ok">✔ ¡Correcto!</span>' : '<span class="no">✘ Incorrecto.</span>') + ' ' + esc_(r.explicacion);
  setPista(false);
}

// ---------- Quiz-pelea ----------
async function turnoQuiz() {
  limpiarTimer(); const ci = ++ciclo; let q;
  try { q = await api('pregunta', 'POST'); } catch (e) { return msg('Error', esc_(e.message)); }
  const antes = S;
  pintarPregunta(q, ci, async (idx) => {
    window.__bloquearPreg(); if (idx >= 0) $('q-opciones').children[idx].dataset.sel = '1';
    let r; try { r = await api('responder', 'POST', { idx }); } catch (e) { return msg('Error', esc_(e.message)); }
    mostrarFeedback(r); S = r;
    if (r.correcta) { Audio.bien(); } else Audio.mal();
    const anim = (async () => {
      if (r.correcta) { await esc.atacar('jugador', 'G', 4.0); Audio.golpe(); await Promise.all([esc.golpeRecibido('jefe', r.danioBoss >= 20), (numero('-' + r.danioBoss, 'jefe', 'bueno'), Promise.resolve())]); await esc.volver('jugador'); }
      else { await esc.atacar('jefe', 'G', 4.0); Audio.recibe(); await Promise.all([esc.golpeRecibido('jugador'), (numero('-' + r.danioJugador, 'jugador', 'malo'), Promise.resolve())]); await esc.volver('jefe'); }
    })();
    actualizarHud(hudDerrotado(r, antes));
    await Promise.all([anim, esp(r.correcta ? 1700 : 3300)]);
    cierre(r, antes, ci, () => turnoQuiz());
  }, 'Quiz-pelea');
}

// ---------- Pista ----------
async function usarPista() {
  if ($('btn-pista').disabled || !S) return; Audio.click(); setPista(false);
  try {
    const r = await api('pista', 'POST'); S = { ...S, jugador: r.jugador, pistaUsada: true }; numero('-15 pts', 'jugador', 'malo');
    window.__tachar && window.__tachar(r.descartar);
  } catch (e) { numero(e.message, 'jugador', 'malo'); }
}

// ---------- Final y fin de partida ----------
async function pedirClave() {
  ciclo++; limpiarTimer(); ocultarPaneles(); ver('hud', false); ver('ventana-final'); pintarLetras($('final-letras'), S.jugador.letras);
  $('final-clave').value = ''; $('final-clave').focus();
}
async function enviarClave() {
  Audio.click();
  try { const r = await api('final', 'POST', { clave: $('final-clave').value }); S = r; ver('ventana-final', false); Audio.victoria(); ver('hud'); await esc.celebrar(); await fin_(r); }
  catch (e) { $('final-error').textContent = e.message; Audio.mal(); }
}
async function ranking(resaltar) {
  const d = await fetch('/api/ranking').then((r) => r.json());
  if (!d.ranking.length) return '<p>Todavía no hay partidas. ¡Sé el primero!</p>';
  const medalla = ['🥇', '🥈', '🥉'];
  return `<table class="rank"><tr><th>#</th><th>Jugador</th><th class="n">Puntos</th><th>Sala</th><th class="n">Tiempo</th><th></th></tr>` +
    d.ranking.map((f, i) => `<tr class="${f.apodo === resaltar ? 'yo' : ''}"><td><span class="medalla">${medalla[i] || f.pos}</span></td><td>${esc_(f.apodo)}</td><td class="n">${f.puntaje}</td><td>${f.jefe}/5</td><td class="n">${fmt(f.segundos)}</td><td>${f.estado === 'ganado' ? '✔' : f.estado === 'jugando' || f.estado === 'final' ? '▶' : ''}</td></tr>`).join('') + '</table>';
}
async function fin_(v) {
  S = v; ciclo++; limpiarTimer(); ocultarPaneles(); ver('hud', false); ver('ventana-final', false);
  const j = v.jugador, gan = j.estado === 'ganado';
  Audio.parar(); Audio.musica('calma');
  const titulo = gan ? '🎉 ¡Sistema restaurado!' : j.estado === 'tiempo' ? '⏱ Se acabó el tiempo' : '💥 Kernel Panic';
  const detalle = gan ? 'Entraste como root. Eres el mejor administrador del escritorio.' : j.estado === 'tiempo' ? 'El tiempo límite de la partida terminó.' : `Te derrotó: ${esc_(NOMBRES_JEFE[Math.min(v.jefe.idx, 4)])}.`;
  const tabla = await ranking(j.apodo);
  await msg(titulo, `<p><b>${esc_(j.apodo)}</b>: ${detalle}</p><p style="font-size:18px">Puntaje: <b>${j.puntaje}</b> · Tiempo: <b>${fmt(v.tiempoUsado / 1000)}</b> · Pistas: <b>${j.pistas}</b></p>${tabla}`, 'Jugar de nuevo');
  token = ''; localStorage.removeItem('kp_token'); location.reload();
}

// ---------- Conexión de la interfaz ----------
function conectarUI() {
  $('btn-iniciar').onclick = iniciarJuego; $('apodo').addEventListener('keydown', (e) => { if (e.key === 'Enter') iniciarJuego(); });
  $('btn-comojugar').onclick = () => { Audio.activar(); Audio.click(); msg('Cómo jugar', AYUDA, 'Cerrar'); };
  $('t-inicio').onclick = () => { Audio.activar(); msg('Cómo jugar', AYUDA, 'Cerrar'); };
  $('btn-ranking').onclick = async () => { Audio.activar(); Audio.click(); $('rank-cuerpo').innerHTML = await ranking(); ver('ventana-ranking'); };
  $('rank-x').onclick = $('rank-ok').onclick = () => ver('ventana-ranking', false);
  $('btn-pista').onclick = usarPista;
  $('final-ok').onclick = enviarClave; $('final-clave').addEventListener('keydown', (e) => { if (e.key === 'Enter') enviarClave(); });
  $('t-mute').onclick = () => { Audio.activar(); $('t-mute').textContent = Audio.alternarSilencio() ? '🔇' : '🔊'; };
  $('t-estilo').onclick = () => { esc.setRetro(!esc.retro); $('t-estilo').textContent = esc.retro ? 'Retro' : 'Nítido'; };
  window.addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT') return; const k = e.key.toLowerCase();
    if (k === 'h') return usarPista();
    if (!$('panel-quiz').classList.contains('oculta') && ['1', '2', '3'].includes(k)) { const b = $('q-opciones').children[Number(k) - 1]; if (b && !b.disabled) b.click(); }
  });
  window.addEventListener('pointerdown', () => { Audio.activar(); if (!S) Audio.musica('calma'); }, { once: true });
  Audio.activar();
}
function relojBandeja() {
  setInterval(() => {
    if (S && S.jugador && (S.jugador.estado === 'jugando' || S.jugador.estado === 'final') && S.msRestantesTotal !== undefined) {
      if (!relojTotal.base || relojTotal.ref !== S.msRestantesTotal) relojTotal = { ref: S.msRestantesTotal, base: performance.now() };
      $('t-reloj').textContent = '⏱ ' + fmt(Math.max(0, S.msRestantesTotal - (performance.now() - relojTotal.base)) / 1000);
    } else $('t-reloj').textContent = new Date().toLocaleTimeString('es', { hour: '2-digit', minute: '2-digit' });
  }, 500);
}

arrancar();
