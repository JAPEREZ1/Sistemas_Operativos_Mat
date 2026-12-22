/* ESCAPE OS — página de inicio */
(function () {
  'use strict';

  const { el, api, formatClock, formatDuration, sleep } = window.EscapeOS;

  /* ------------------------------------------------------------------
     Terminal animada del hero
     ------------------------------------------------------------------ */
  const HERO_LINES = [
    [['escape@os:~$ ', 't-prompt'], ['./escape_os --status', 't-cmd']],
    [['SISTEMA ...... ', 't-out'], ['COMPROMETIDO', 't-bad']],
    [['PUERTAS ...... ', 't-out'], ['5 BLOQUEADAS', 't-warn']],
    [['TEMPORIZADOR . ', 't-out'], ['40:00', 't-warn']],
    [['OBJETIVO ..... ', 't-out'], ['ESCAPAR DEL NÚCLEO', 't-cmd']],
    [['escape@os:~$ ', 't-prompt']],
  ];

  async function typeHero() {
    const body = document.getElementById('hero-terminal');
    if (!body) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (reduced) {
      for (const segments of HERO_LINES) {
        const line = el('span', { class: 't-line' });
        for (const [text, cls] of segments) line.append(el('span', { class: cls }, text));
        body.append(line);
      }
      body.lastElementChild.append(el('span', { class: 'caret' }));
      return;
    }

    for (const segments of HERO_LINES) {
      const line = el('span', { class: 't-line' });
      body.append(line);
      for (const [text, cls] of segments) {
        const span = el('span', { class: cls });
        line.append(span);
        for (const ch of text) {
          span.textContent += ch;
          await sleep(cls === 't-bad' || cls === 't-cmd' ? 34 : 17);
        }
      }
      await sleep(190);
    }
    body.lastElementChild.append(el('span', { class: 'caret' }));
  }

  /* ------------------------------------------------------------------
     Formulario de inicio de partida
     ------------------------------------------------------------------ */
  const form = document.getElementById('start-form');
  const nickInput = document.getElementById('nickname');
  const startBtn = document.getElementById('start-btn');
  const errorBox = document.getElementById('start-error');
  const START_LABEL = 'Iniciar misión →';

  function showStartError(message) {
    errorBox.textContent = message;
    errorBox.hidden = false;
    form.classList.remove('shake');
    void form.offsetWidth;
    form.classList.add('shake');
  }

  if (form) {
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      errorBox.hidden = true;
      const nickname = nickInput.value.trim().replace(/\s+/g, ' ');
      if (nickname.length < 3) {
        showStartError('El apodo debe tener al menos 3 caracteres.');
        nickInput.focus();
        return;
      }
      if (nickname.length > 16) {
        showStartError('El apodo no puede superar los 16 caracteres.');
        nickInput.focus();
        return;
      }

      startBtn.disabled = true;
      startBtn.textContent = 'Iniciando...';
      try {
        await api('/api/players/start', { method: 'POST', body: { nickname } });
        window.location.href = '/jugar';
      } catch (error) {
        showStartError(error.message);
        startBtn.disabled = false;
        startBtn.textContent = START_LABEL;
        nickInput.focus();
        nickInput.select();
      }
    });
  }

  /* ------------------------------------------------------------------
     Continuar partida (si hay sesión con una partida en curso o terminada)
     ------------------------------------------------------------------ */
  async function checkSession() {
    const continueBtn = document.getElementById('continue-btn');
    if (!continueBtn) return;
    try {
      const info = await api('/api/game/summary');
      if (!info.has_game) return;
      if (info.status === 'active') {
        const nextRoom = String(info.rooms_solved + 1).padStart(2, '0');
        continueBtn.textContent =
          `Continuar mi partida · Sala ${nextRoom} · ${formatClock(info.remaining_seconds)} restantes`;
        continueBtn.addEventListener('click', () => { window.location.href = '/jugar'; });
        continueBtn.hidden = false;
      } else if (info.status === 'completed') {
        continueBtn.textContent = 'Ver el resultado de mi última partida';
        continueBtn.addEventListener('click', () => { window.location.href = '/victoria'; });
        continueBtn.hidden = false;
      }
    } catch (error) {
      /* Si el resumen falla, la portada sigue funcionando sin el botón de continuar. */
    }
  }

  /* ------------------------------------------------------------------
     Ranking público
     ------------------------------------------------------------------ */
  async function loadRanking() {
    const table = document.getElementById('ranking-table');
    const tbody = document.getElementById('ranking-body');
    const empty = document.getElementById('ranking-empty');
    const note = document.getElementById('ranking-note');
    if (!table || !tbody) return;

    try {
      const data = await api('/api/ranking');
      const rows = data.ranking || [];
      tbody.replaceChildren();
      if (rows.length === 0) {
        empty.textContent = 'Aún no hay misiones completadas. ¿Serás el primero en escapar?';
        empty.hidden = false;
        table.hidden = true;
        note.hidden = true;
        return;
      }
      for (const row of rows) {
        const posClass = row.position <= 3 ? `rank-pos top-${row.position}` : 'rank-pos';
        tbody.append(
          el('tr', {},
            el('td', {}, el('span', { class: posClass }, row.position)),
            el('td', { class: 'rank-nick' }, row.nickname),
            el('td', { class: 'rank-muted col-optional' }, `${row.rooms_solved}/5`),
            el('td', { class: 'rank-muted' }, formatDuration(row.duration_seconds)),
            el('td', { class: 'rank-muted col-optional' }, String(row.hints_used)),
            el('td', { class: 'rank-muted col-optional' }, String(row.errors)),
            el('td', { class: 'rank-score' }, `${row.score} pts`),
          )
        );
      }
      empty.hidden = true;
      table.hidden = false;
      note.hidden = false;
    } catch (error) {
      empty.textContent = 'No se pudo cargar el ranking en este momento.';
      empty.hidden = false;
      table.hidden = true;
      note.hidden = true;
    }
  }

  typeHero();
  checkSession();
  loadRanking();
})();
