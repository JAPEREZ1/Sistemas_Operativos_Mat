/* ESCAPE OS — lógica de la página de juego */
(function () {
  'use strict';

  const { el, api, pad2, formatClock, localClock } = window.EscapeOS;

  const dom = {
    nick: document.getElementById('hud-nick'),
    timer: document.getElementById('hud-timer'),
    timerChip: document.getElementById('hud-timer-chip'),
    score: document.getElementById('hud-score'),
    hints: document.getElementById('hud-hints'),
    errors: document.getElementById('hud-errors'),
    hintChip: document.getElementById('hud-hint-chip'),
    errorChip: document.getElementById('hud-error-chip'),
    progressTrack: document.getElementById('progress-track'),
    progressText: document.getElementById('progress-text'),
    panel: document.getElementById('room-panel'),
    map: document.getElementById('room-map'),
    log: document.getElementById('game-log'),
    loading: document.getElementById('loading-screen'),
    modalRoot: document.getElementById('modal-root'),
  };

  let state = null;
  let remaining = 0;
  let lastTickAt = 0;
  let timerId = null;
  let resyncId = null;
  let busy = false;
  let logEntries = [];

  /* ==================================================================
     Temporizador
     ================================================================== */
  function renderTimer() {
    dom.timer.textContent = formatClock(remaining);
    dom.timerChip.classList.toggle('warn', remaining <= 300 && remaining > 60);
    dom.timerChip.classList.toggle('danger', remaining <= 60);
  }

  function startTimer(seconds) {
    clearInterval(timerId);
    remaining = Math.max(0, Number(seconds) || 0);
    lastTickAt = Date.now();
    renderTimer();
    timerId = setInterval(tick, 500);
  }

  function tick() {
    const now = Date.now();
    const elapsed = (now - lastTickAt) / 1000;
    lastTickAt = now;
    remaining = Math.max(0, remaining - elapsed);
    renderTimer();
    if (remaining <= 0) {
      clearInterval(timerId);
      timerId = null;
      handleTimeout();
    }
  }

  async function handleTimeout() {
    if (!dom.modalRoot.hidden) return;
    clearInterval(timerId);
    timerId = null;
    if (busy) return;
    busy = true;
    let fresh = null;
    try {
      fresh = await api('/api/game/state');
    } catch (error) {
      fresh = null;
    }
    busy = false;
    if (fresh) {
      state = fresh;
      if (state.game.status === 'active') {
        // El servidor aún concede tiempo: se resincroniza el reloj.
        startTimer(state.remaining_seconds);
        return;
      }
    }
    remaining = 0;
    renderTimer();
    renderHud();
    renderProgress();
    renderMap();
    addLog('Tiempo agotado. El sistema se ha bloqueado.', 'bad');
    showTimeoutModal();
  }

  async function resync() {
    if (busy || !state || !dom.modalRoot.hidden) return;
    let fresh;
    try {
      fresh = await api('/api/game/state');
    } catch (error) {
      if (error.status === 401 || error.status === 404) window.location.replace('/');
      return;
    }
    if (fresh.game.status !== state.game.status || fresh.game.current_room !== state.game.current_room) {
      state = fresh;
      if (fresh.game.status === 'expired') {
        handleTimeout();
        return;
      }
      if (fresh.game.status === 'completed') {
        window.location.replace('/victoria');
        return;
      }
    }
    if (state.game.status === 'active') {
      const drift = Math.abs(fresh.remaining_seconds - remaining);
      if (drift > 3) {
        remaining = fresh.remaining_seconds;
        lastTickAt = Date.now();
        renderTimer();
      }
    }
  }

  /* ==================================================================
     Modales
     ================================================================== */
  function openModal(node) {
    dom.modalRoot.replaceChildren(node);
    dom.modalRoot.hidden = false;
    document.body.classList.add('modal-open');
  }

  function closeModal() {
    dom.modalRoot.hidden = true;
    dom.modalRoot.replaceChildren();
    document.body.classList.remove('modal-open');
  }

  function showRoomClear(res) {
    const solvedId = res.solved_room_id;
    const roomInfo = state.rooms.find((r) => r.id === solvedId);
    const base = roomInfo ? roomInfo.points : res.points_awarded + res.hint_penalty_applied;
    const completed = state.game.status === 'completed';

    const modal = el('div', {
      class: 'modal clear-modal',
      role: 'dialog',
      'aria-modal': 'true',
      'aria-labelledby': 'clear-title',
    },
      el('span', { class: 'clear-badge' }, completed ? 'SISTEMA LIBERADO' : 'SALA DESBLOQUEADA'),
      el('h2', { id: 'clear-title' }, completed ? '¡Última sala superada!' : `¡Sala ${pad2(solvedId)} superada!`),
      el('p', { class: 'clear-room' }, roomInfo ? roomInfo.title : ''),
      el('div', { class: 'clear-points' },
        el('strong', {}, `+${res.points_awarded}`),
        el('span', {}, 'puntos')),
      el('p', { class: 'clear-note' }, res.hint_penalty_applied > 0
        ? `Base ${base} pts − ${res.hint_penalty_applied} pts por usar pista = ${res.points_awarded} pts.`
        : 'Sin pistas: puntuación completa de la sala.'),
      el('p', { class: 'clear-total' },
        'Puntuación acumulada: ',
        el('strong', {}, String(state.game.score)),
        ` / ${state.game.max_score}`));

    const nextBtn = el('button', { type: 'button', class: 'btn btn-primary', id: 'clear-next' },
      completed ? 'Ver resultados finales' : 'Siguiente sala →');
    modal.append(nextBtn);

    openModal(modal);
    nextBtn.focus();

    nextBtn.addEventListener('click', () => {
      closeModal();
      if (completed) {
        window.location.href = '/victoria';
        return;
      }
      renderAll();
      window.scrollTo({ top: 0, behavior: 'smooth' });
      const nextInput = document.getElementById('answer-input');
      if (nextInput) nextInput.focus({ preventScroll: true });
    });
    modal.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') {
        event.preventDefault();
        nextBtn.click();
      }
    });
  }

  function showTimeoutModal() {
    const game = state.game;
    const modal = el('div', {
      class: 'modal modal-timeout',
      role: 'dialog',
      'aria-modal': 'true',
      'aria-labelledby': 'timeout-title',
    },
      el('div', { class: 'timeout-icon', 'aria-hidden': 'true' }, el('span', { class: 'timeout-zero' }, '00:00')),
      el('h2', { id: 'timeout-title' }, 'Tiempo agotado'),
      el('p', { class: 'clear-room' }, 'El núcleo se ha bloqueado y la compuerta selló la salida. El sistema registró tu intento.'),
      el('div', { class: 'timeout-summary' },
        el('div', { class: 'ts-cell' }, el('strong', {}, String(game.score)), el('span', {}, 'puntos')),
        el('div', { class: 'ts-cell' }, el('strong', {}, `${game.rooms_solved}/${game.total_rooms}`), el('span', {}, 'salas')),
        el('div', { class: 'ts-cell' }, el('strong', {}, String(game.errors)), el('span', {}, 'errores'))));

    const retryBtn = el('button', { type: 'button', class: 'btn btn-primary' }, 'Reintentar misión');
    const homeLink = el('a', { class: 'btn btn-ghost', href: '/' }, 'Volver al inicio');
    const errorNote = el('p', { class: 'form-error modal-error', role: 'alert', hidden: true });
    modal.append(el('div', { class: 'modal-actions' }, retryBtn, homeLink), errorNote);

    openModal(modal);
    retryBtn.focus();

    retryBtn.addEventListener('click', async () => {
      if (busy) return;
      busy = true;
      retryBtn.disabled = true;
      retryBtn.textContent = 'Reiniciando...';
      errorNote.hidden = true;
      try {
        const fresh = await api('/api/game/restart', { method: 'POST' });
        state = fresh;
        logEntries = [];
        closeModal();
        renderAll();
        startTimer(state.remaining_seconds);
        addLog(`Nueva misión iniciada. Tienes ${formatClock(state.remaining_seconds)}.`, 'ok');
        window.scrollTo({ top: 0 });
        const nextInput = document.getElementById('answer-input');
        if (nextInput) nextInput.focus();
      } catch (error) {
        if (error.status === 401) {
          window.location.replace('/');
          return;
        }
        errorNote.textContent = error.message;
        errorNote.hidden = false;
        retryBtn.disabled = false;
        retryBtn.textContent = 'Reintentar misión';
      } finally {
        busy = false;
      }
    });
  }

  /* ==================================================================
     HUD, progreso, mapa y registro
     ================================================================== */
  function renderHud() {
    const game = state.game;
    dom.nick.textContent = state.player.nickname;
    dom.score.textContent = String(game.score);
    dom.hints.textContent = String(game.hints_used);
    dom.errors.textContent = String(game.errors);
    dom.hintChip.classList.toggle('active', game.hints_used > 0);
    dom.errorChip.classList.toggle('active', game.errors > 0);
  }

  function renderProgress() {
    dom.progressTrack.replaceChildren();
    for (const room of state.rooms) {
      const cls = room.status === 'solved' ? 'done' : room.status;
      const node = el('li', { class: `prog-node ${cls}`, dataset: { room: String(room.id) } },
        el('span', { class: 'dot', 'aria-hidden': 'true' }, room.status === 'solved' ? '✓' : String(room.id)),
        el('span', { class: 'name' }, room.title));
      if (room.status === 'current') node.setAttribute('aria-current', 'step');
      node.setAttribute('aria-label', `Sala ${room.id}: ${room.title} (${room.status === 'solved' ? 'resuelta' : room.status === 'current' ? 'actual' : 'bloqueada'})`);
      dom.progressTrack.append(node);
    }
    dom.progressText.textContent =
      `${state.game.rooms_solved} / ${state.game.total_rooms} salas · ${state.game.progress_percent}%`;
  }

  function renderMap() {
    dom.map.replaceChildren();
    for (const room of state.rooms) {
      let icon = String(room.id);
      let pts = `${room.points} pts`;
      if (room.status === 'solved') {
        icon = '✓';
        pts = `+${room.points_awarded}`;
      } else if (room.status === 'current') {
        icon = '▶';
      } else {
        icon = '·';
      }
      dom.map.append(el('li', { class: `map-item ${room.status}` },
        el('span', { class: 'map-icon', 'aria-hidden': 'true' }, icon),
        el('span', { class: 'map-title' }, `${room.id}. ${room.title}`),
        el('span', { class: 'map-pts' }, pts)));
    }
  }

  function renderLog() {
    dom.log.replaceChildren();
    for (const entry of logEntries) {
      dom.log.append(el('li', { class: `log-item ${entry.type}` },
        el('span', { class: 'log-time' }, localClock(entry.time)),
        el('span', { class: 'log-text' }, entry.text)));
    }
    dom.log.scrollTop = dom.log.scrollHeight;
  }

  function addLog(text, type = '') {
    logEntries.push({ text, type, time: new Date().toISOString() });
    if (logEntries.length > 40) logEntries.shift();
    renderLog();
  }

  function renderAll() {
    renderHud();
    renderProgress();
    renderMap();
    renderRoom();
  }

  /* ==================================================================
     Render de la sala actual
     ================================================================== */
  function renderRoom() {
    dom.panel.replaceChildren();
    if (!state.current || state.game.status !== 'active') {
      dom.panel.append(el('article', { class: 'card room-card-main' },
        el('span', { class: 'eyebrow' }, 'Sistema'),
        el('h2', { class: 'room-title' }, 'Sin sala activa')));
      return;
    }

    const room = state.current;
    const total = pad2(state.game.total_rooms);
    const card = el('article', { class: 'card room-card-main', dataset: { room: String(room.id) } });

    const badges = el('div', { class: 'room-badges' },
      el('span', { class: 'badge badge-points' }, `+${room.points} pts`),
      el('span', { class: 'badge' }, `Pista −${room.hint_penalty} pts`),
      room.hint_used ? el('span', { class: 'badge badge-hint' }, 'Pista utilizada') : null);

    card.append(el('div', { class: 'room-head' },
      el('div', {},
        el('span', { class: 'eyebrow' }, `Sala ${pad2(room.id)} / ${total} · ${room.theme}`),
        el('h2', { class: 'room-title' }, room.title)),
      badges));

    card.append(el('div', { class: 'room-story' }, room.story.map((paragraph) => el('p', {}, paragraph))));

    if (room.clue) card.append(renderClue(room.clue));

    /* Formulario de respuesta */
    const input = el('input', {
      id: 'answer-input',
      name: 'answer',
      class: 'input answer-input mono',
      type: 'text',
      placeholder: room.input.placeholder,
      maxlength: '200',
      autocomplete: 'off',
      autocapitalize: 'off',
      spellcheck: 'false',
      'aria-label': room.input.aria_label || 'Tu respuesta',
    });
    if (room.input.type === 'numeric') input.setAttribute('inputmode', 'numeric');

    const submitBtn = el('button', { type: 'submit', class: 'btn btn-primary' }, 'Comprobar');
    const form = el('form', { class: 'answer-form', id: 'answer-form', novalidate: true },
      el('label', { class: 'answer-label', for: 'answer-input' }, 'Tu respuesta'),
      el('div', { class: 'answer-row' }, input, submitBtn));

    if (room.widget) {
      const widgetNode = renderWidget(room.widget, input);
      if (widgetNode) card.append(widgetNode);
    }

    card.append(el('div', { class: 'mission' },
      el('span', { class: 'mission-tag' }, 'Objetivo'),
      el('p', {}, room.mission)));

    const hintZone = el('div', { class: 'hint-zone', id: 'hint-zone' });
    fillHintZone(hintZone, room);
    card.append(hintZone);

    const feedback = el('div', { class: 'feedback', id: 'feedback', role: 'status', hidden: true });
    card.append(form, feedback);

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (busy) return;
      const answer = input.value.trim();
      if (!answer) {
        showFeedback(feedback, false, 'Escribe una respuesta antes de comprobar.');
        input.focus();
        return;
      }
      busy = true;
      submitBtn.disabled = true;
      submitBtn.textContent = 'Comprobando...';
      feedback.hidden = true;
      try {
        const res = await api('/api/game/answer', {
          method: 'POST',
          body: { room_id: room.id, answer },
        });
        state = res.state;
        renderHud();
        renderProgress();
        renderMap();
        if (res.correct) {
          addLog(`Sala ${pad2(room.id)} superada: +${res.points_awarded} pts.`, 'ok');
          card.classList.add('solved-flash');
          showRoomClear(res);
        } else {
          addLog(`Respuesta incorrecta en la sala ${pad2(room.id)}.`, 'bad');
          showFeedback(feedback, false, res.message);
          form.classList.remove('shake');
          void form.offsetWidth;
          form.classList.add('shake');
          submitBtn.disabled = false;
          submitBtn.textContent = 'Comprobar';
          input.focus();
          input.select();
        }
      } catch (error) {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Comprobar';
        if (error.status === 401) {
          window.location.replace('/');
          return;
        }
        if (error.status === 409 && error.code === 'expired') {
          handleTimeout();
          return;
        }
        if (error.status === 409 && error.code === 'completed') {
          window.location.replace('/victoria');
          return;
        }
        if (error.status === 403 || error.status === 409) {
          // La sala cambió en el servidor (por ejemplo, en otra pestaña): resincronizar.
          await resync();
        }
        showFeedback(feedback, false, error.message);
      } finally {
        busy = false;
      }
    });

    dom.panel.append(card);
  }

  function showFeedback(feedbackEl, ok, message) {
    if (!feedbackEl) return;
    feedbackEl.hidden = false;
    feedbackEl.className = `feedback ${ok ? 'ok' : 'bad'}`;
    feedbackEl.textContent = message;
  }

  /* ==================================================================
     Pistas
     ================================================================== */
  function fillHintZone(container, room) {
    container.replaceChildren();
    if (room.hint_used && room.hint) {
      container.append(el('div', { class: 'hint-revealed' }, el('span', {}, room.hint)));
      return;
    }
    const btn = el('button', { type: 'button', class: 'btn btn-ghost btn-hint', id: 'hint-btn' },
      `Pedir pista (−${room.hint_penalty} pts)`);
    btn.addEventListener('click', async () => {
      if (busy) return;
      busy = true;
      btn.disabled = true;
      btn.textContent = 'Consultando archivo...';
      try {
        const res = await api('/api/game/hint', { method: 'POST', body: { room_id: room.id } });
        state = res.state;
        addLog(
          res.new
            ? `Pista revelada en la sala ${pad2(room.id)} (−${room.hint_penalty} pts al resolverla).`
            : `La pista de la sala ${pad2(room.id)} ya estaba revelada.`,
          'warn');
        fillHintZone(container, state.current);
        renderHud();
        renderProgress();
        renderMap();
        const badges = dom.panel.querySelector('.room-badges');
        if (badges && state.current.hint_used && !badges.querySelector('.badge-hint')) {
          badges.append(el('span', { class: 'badge badge-hint' }, 'Pista utilizada'));
        }
      } catch (error) {
        btn.disabled = false;
        btn.textContent = `Pedir pista (−${room.hint_penalty} pts)`;
        if (error.status === 401) {
          window.location.replace('/');
          return;
        }
        if (error.status === 409 && error.code === 'expired') {
          handleTimeout();
          return;
        }
        showFeedback(document.getElementById('feedback'), false, error.message);
      } finally {
        busy = false;
      }
    });
    container.append(btn);
  }

  /* ==================================================================
     Pistas visuales (clue)
     ================================================================== */
  function terminalBlock(title, lines) {
    const body = el('pre', { class: 'terminal-body' });
    for (const line of lines) {
      const lineEl = el('span', { class: 't-line' });
      for (const segment of line) lineEl.append(el('span', { class: `t-${segment[1]}` }, segment[0]));
      body.append(lineEl);
    }
    return el('div', { class: 'terminal' },
      el('div', { class: 'terminal-head' },
        el('div', { class: 'terminal-dots', 'aria-hidden': 'true' }, el('i'), el('i'), el('i')),
        el('span', { class: 'terminal-title' }, title)),
      body);
  }

  function renderClue(clue) {
    if (clue.type === 'terminal') {
      return el('div', { class: 'clue' }, terminalBlock(clue.title, clue.lines));
    }
    if (clue.type === 'paging') return renderPagingClue(clue);
    if (clue.type === 'banker') return renderBankerClue(clue);
    if (clue.type === 'permissions') return renderPermissionsClue(clue);
    return el('div');
  }

  function renderPagingClue(clue) {
    const wrap = el('div', { class: 'clue' });
    wrap.append(el('div', { class: 'clue-caption' }, clue.title));

    wrap.append(el('div', { class: 'paging-grid' },
      el('div', { class: 'mem-card' },
        el('span', { class: 'mem-label' }, 'Dirección lógica'),
        el('strong', { class: 'mem-value mono' }, String(clue.logical_address)),
        el('span', { class: 'mem-sub' }, 'bytes')),
      el('div', { class: 'mem-op', 'aria-hidden': 'true' }, '÷'),
      el('div', { class: 'mem-card' },
        el('span', { class: 'mem-label' }, 'Tamaño de página'),
        el('strong', { class: 'mem-value mono' }, String(clue.page_size)),
        el('span', { class: 'mem-sub' }, 'bytes')),
      el('div', { class: 'mem-op', 'aria-hidden': 'true' }, '→'),
      el('div', { class: 'mem-card mem-target' },
        el('span', { class: 'mem-label' }, 'Dirección física'),
        el('strong', { class: 'mem-value mono' }, '?'),
        el('span', { class: 'mem-sub' }, 'bytes'))));

    const cells = clue.page_table.map((row) => {
      const hl = row.page === clue.highlight_page ? ' hl' : '';
      return el('div', { class: `pt-cell${hl}` },
        el('span', {}, `Página ${row.page}`),
        el('strong', {}, `Marco ${row.frame}`));
    });
    const tableBox = el('div', {},
      el('div', { class: 'clue-caption' }, 'Tabla de páginas'),
      el('div', { class: 'page-table' }, cells));

    const steps = el('ol', { class: 'formula-list' }, clue.steps.map((step) => el('li', {}, step)));
    wrap.append(el('div', { class: 'paging-body' }, tableBox, steps));
    return wrap;
  }

  function renderBankerClue(clue) {
    const vec = (values) => el('span', { class: 'vec' }, values.map((v) => el('b', {}, String(v))));
    const wrap = el('div', { class: 'clue' });
    wrap.append(el('div', { class: 'clue-caption' }, clue.title));

    wrap.append(el('div', { class: 'banker-available' },
      el('span', { class: 'avail-label' }, 'Disponible (Available)'),
      el('span', { class: 'vec-chip' }, clue.available.map((n) => el('span', {}, String(n))))));

    const rows = clue.processes.map((p) => el('tr', {},
      el('td', { class: 'mt-pid' }, p.pid),
      el('td', {}, vec(p.allocation)),
      el('td', {}, vec(p.max)),
      el('td', { class: 'mt-need' }, vec(p.need))));

    const table = el('table', { class: 'matrix-table' },
      el('thead', {}, el('tr', {},
        el('th', { scope: 'col' }, 'Proceso'),
        el('th', { scope: 'col' }, 'Allocation (A B C)'),
        el('th', { scope: 'col' }, 'Max (A B C)'),
        el('th', { scope: 'col' }, 'Need (A B C)'))),
      el('tbody', {}, rows));

    wrap.append(el('div', { class: 'table-scroll' }, table), el('p', { class: 'mt-note' }, clue.note));
    return wrap;
  }

  function renderPermissionsClue(clue) {
    const wrap = el('div', { class: 'clue' });
    wrap.append(terminalBlock(clue.title, [
      [['escape@os:~$ ', 'prompt'], ['ls -l /srv/escape/backup.sh', 'cmd']],
      [[clue.line, 'out']],
    ]));

    const sym = clue.symbolic;
    const parts = [el('span', { class: 'p-dash' }, '-')];
    const groups = [['owner', sym.slice(0, 3)], ['group', sym.slice(3, 6)], ['other', sym.slice(6, 9)]];
    for (const [name, chunk] of groups) {
      parts.push(el('span', { class: chunk === '---' ? 'p-none' : `p-${name}` }, chunk));
    }

    wrap.append(el('div', { class: 'perm-target' },
      el('span', { class: 'perm-file mono' }, clue.file),
      el('div', { class: 'perm-symbol mono', 'aria-label': `Permisos simbólicos ${sym}` }, parts)));
    return wrap;
  }

  /* ==================================================================
     Widgets interactivos
     ================================================================== */
  function widgetHead(widget) {
    return el('div', { class: 'widget-head' },
      el('span', { class: 'widget-title' }, widget.title),
      el('span', { class: 'widget-help' }, widget.help));
  }

  function renderWidget(widget, input) {
    if (widget.type === 'chips') return renderChipsWidget(widget, input);
    if (widget.type === 'sequence') return renderSequenceWidget(widget, input);
    if (widget.type === 'permissions') return renderPermissionsWidget(widget, input);
    return null;
  }

  function appendToken(input, token) {
    const current = input.value.replace(/\s+$/, '');
    if (!current) {
      input.value = token;
    } else if (token === '&&') {
      input.value = `${current} &&`;
    } else {
      input.value = `${current} ${token}`;
    }
  }

  function renderChipsWidget(widget, input) {
    const wrap = el('div', { class: 'widget' });
    wrap.append(widgetHead(widget));
    const row = el('div', { class: 'chip-row' });
    for (const token of widget.tokens) {
      const btn = el('button', { type: 'button', class: 'token-chip', dataset: { token } }, token);
      btn.addEventListener('click', () => {
        appendToken(input, token);
        input.focus();
      });
      row.append(btn);
    }
    wrap.append(row);
    return wrap;
  }

  function renderSequenceWidget(widget, input) {
    const seq = [];
    const wrap = el('div', { class: 'widget' });
    wrap.append(widgetHead(widget));

    const buttons = new Map();
    function paintButtons() {
      for (const [token, btn] of buttons) {
        const on = seq.includes(token);
        btn.classList.toggle('active', on);
        btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      }
    }
    function syncFromSeq() {
      input.value = seq.join(', ');
      paintButtons();
    }

    const row = el('div', { class: 'chip-row' });
    for (const token of widget.tokens) {
      const btn = el('button', { type: 'button', class: 'token-chip mono', 'aria-pressed': 'false' }, token);
      btn.addEventListener('click', () => {
        const index = seq.indexOf(token);
        if (index >= 0) seq.splice(index, 1);
        else seq.push(token);
        syncFromSeq();
        input.focus();
      });
      buttons.set(token, btn);
      row.append(btn);
    }

    input.addEventListener('input', () => {
      seq.length = 0;
      const matches = input.value.toUpperCase().match(/P[0-4]/g) || [];
      for (const match of matches) {
        if (!seq.includes(match)) seq.push(match);
      }
      paintButtons();
    });

    const undoBtn = el('button', { type: 'button', class: 'btn btn-ghost btn-small' }, 'Borrar último');
    undoBtn.addEventListener('click', () => {
      seq.pop();
      syncFromSeq();
      input.focus();
    });
    const clearBtn = el('button', { type: 'button', class: 'btn btn-ghost btn-small' }, 'Limpiar secuencia');
    clearBtn.addEventListener('click', () => {
      seq.length = 0;
      syncFromSeq();
      input.focus();
    });

    wrap.append(row, el('div', { class: 'widget-actions' }, undoBtn, clearBtn));
    return wrap;
  }

  function renderPermissionsWidget(widget, _input) {
    const wrap = el('div', { class: 'widget' });
    wrap.append(widgetHead(widget));

    const grid = el('div', { class: 'perm-grid' });
    grid.append(el('span', { 'aria-hidden': 'true' }));
    for (const group of widget.groups) grid.append(el('span', { class: 'perm-grid-head' }, group));

    const active = {};
    const previewChars = el('span', { class: 'perm-preview-chars' }, '---------');
    const previewStatus = el('span', { class: 'perm-preview-status' }, `Objetivo: -${widget.target}`);

    function updatePreview() {
      let out = '-';
      widget.groups.forEach((_, groupIndex) => {
        for (const bitInfo of widget.bits) {
          const bit = bitInfo[1];
          out += active[`${groupIndex}-${bit}`] ? bit : '-';
        }
      });
      previewChars.textContent = out;
      const match = out === `-${widget.target}`;
      previewStatus.textContent = match
        ? 'Permisos correctos. Ahora calcula su valor octal.'
        : `Objetivo: -${widget.target}`;
      previewStatus.classList.toggle('match', match);
    }

    for (const bitInfo of widget.bits) {
      const label = bitInfo[0];
      const bit = bitInfo[1];
      grid.append(el('span', { class: 'perm-row-label' }, label, el('b', {}, bit)));
      widget.groups.forEach((group, groupIndex) => {
        const key = `${groupIndex}-${bit}`;
        active[key] = false;
        const toggle = el('button', {
          type: 'button',
          class: 'perm-toggle',
          role: 'switch',
          'aria-checked': 'false',
          'aria-label': `${label} para ${group}`,
          dataset: { bit },
        }, bit);
        toggle.addEventListener('click', () => {
          active[key] = !active[key];
          toggle.setAttribute('aria-checked', active[key] ? 'true' : 'false');
          updatePreview();
        });
        grid.append(toggle);
      });
    }

    updatePreview();
    wrap.append(grid, el('div', { class: 'perm-preview' },
      el('span', { class: 'perm-preview-label' }, 'Vista previa'),
      previewChars,
      previewStatus));
    return wrap;
  }

  /* ==================================================================
     Inicio
     ================================================================== */
  async function init() {
    try {
      state = await api('/api/game/state');
    } catch (error) {
      if (error.status === 401 || error.status === 404) {
        window.location.replace('/');
        return;
      }
      dom.loading.replaceChildren(
        el('p', {}, error.message),
        el('a', { class: 'btn btn-ghost btn-small', href: '/' }, 'Volver al inicio'));
      return;
    }

    if (state.game.status === 'completed') {
      window.location.replace('/victoria');
      return;
    }

    dom.loading.hidden = true;
    logEntries = [];
    renderAll();
    addLog(`Misión iniciada. Agente ${state.player.nickname}.`, 'ok');
    startTimer(state.remaining_seconds);

    if (state.game.status === 'expired') {
      handleTimeout();
      return;
    }

    resyncId = setInterval(resync, 20000);
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) resync();
    });
    window.addEventListener('beforeunload', () => {
      clearInterval(resyncId);
    });
  }

  init();
})();
