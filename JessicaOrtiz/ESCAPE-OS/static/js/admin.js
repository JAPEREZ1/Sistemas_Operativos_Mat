/* ESCAPE OS — panel administrativo */
(function () {
  'use strict';

  const { el, api, pad2, formatClock, formatDuration, localDateTime } = window.EscapeOS;

  const dom = {
    loginView: document.getElementById('admin-login'),
    appView: document.getElementById('admin-app'),
    loginForm: document.getElementById('login-form'),
    password: document.getElementById('admin-password'),
    loginError: document.getElementById('login-error'),
    loginBtn: document.getElementById('login-btn'),
    stats: document.getElementById('admin-stats'),
    tbody: document.getElementById('admin-tbody'),
    empty: document.getElementById('admin-empty'),
    count: document.getElementById('admin-count'),
    search: document.getElementById('search-input'),
    statusFilter: document.getElementById('status-filter'),
    sortSelect: document.getElementById('sort-select'),
    orderBtn: document.getElementById('order-btn'),
    refreshBtn: document.getElementById('refresh-btn'),
    exportBtn: document.getElementById('export-btn'),
    logoutBtn: document.getElementById('logout-btn'),
    modalRoot: document.getElementById('admin-modal-root'),
    toast: document.getElementById('toast'),
  };

  const SORT_LABELS = {
    score: 'puntuación',
    duration: 'tiempo',
    date: 'fecha',
    rooms: 'salas completadas',
    errors: 'errores',
    hints: 'pistas',
    nickname: 'apodo',
  };

  let csrfToken = null;
  let overview = null;
  let sortKey = 'score';
  let sortDir = 'desc';
  const expanded = new Set();
  let fetching = false;
  let toastTimer = null;

  /* ==================================================================
     Avisos
     ================================================================== */
  function toast(message, isError = false) {
    dom.toast.textContent = message;
    dom.toast.className = `toast${isError ? ' error' : ''}`;
    dom.toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { dom.toast.hidden = true; }, 3400);
  }

  /* ==================================================================
     Vistas login / panel
     ================================================================== */
  function showLoginError(message) {
    dom.loginError.textContent = message;
    dom.loginError.hidden = false;
    dom.loginForm.classList.remove('shake');
    void dom.loginForm.offsetWidth;
    dom.loginForm.classList.add('shake');
  }

  function showLogin() {
    dom.appView.hidden = true;
    dom.loginView.hidden = false;
    document.title = 'Acceso administrador · ESCAPE OS';
    dom.password.focus();
  }

  function showApp() {
    dom.loginView.hidden = true;
    dom.appView.hidden = false;
    document.title = 'Panel de control · ESCAPE OS';
  }

  function handleUnauthorized() {
    csrfToken = null;
    overview = null;
    expanded.clear();
    closeAdminModal();
    showLogin();
    dom.loginError.textContent = 'Tu sesión de administrador caducó. Vuelve a introducir la contraseña.';
    dom.loginError.hidden = false;
  }

  /* ==================================================================
     Modal de confirmación
     ================================================================== */
  function openAdminModal(node) {
    dom.modalRoot.replaceChildren(node);
    dom.modalRoot.hidden = false;
    document.body.classList.add('modal-open');
  }

  function closeAdminModal() {
    dom.modalRoot.hidden = true;
    dom.modalRoot.replaceChildren();
    document.body.classList.remove('modal-open');
  }

  /* ==================================================================
     Carga de datos
     ================================================================== */
  async function loadOverview(showToast = false) {
    if (fetching) return;
    fetching = true;
    dom.refreshBtn.disabled = true;
    try {
      overview = await api('/api/admin/overview');
      renderStats();
      renderTable();
      if (showToast) toast('Datos actualizados.');
    } catch (error) {
      if (error.status === 401) {
        handleUnauthorized();
        return;
      }
      toast(error.message, true);
    } finally {
      fetching = false;
      dom.refreshBtn.disabled = false;
    }
  }

  /* ==================================================================
     Estadísticas
     ================================================================== */
  function renderStats() {
    const s = overview.stats;
    const cards = [
      { label: 'Jugadores', value: s.total_players, sub: 'apodos únicos', cls: 'accent' },
      { label: 'Partidas totales', value: s.total_games, sub: 'iniciadas' },
      { label: 'Completadas', value: s.completed, sub: 'misiones superadas', cls: 'ok' },
      { label: 'En curso', value: s.active, sub: 'jugando ahora', cls: 'accent' },
      { label: 'Expiradas', value: s.expired, sub: 'tiempo agotado', cls: 'bad' },
      { label: 'Puntuación media', value: s.avg_score, sub: `sobre ${s.max_score} pts`, cls: 'accent' },
      { label: 'Mejor puntuación', value: s.best_score, sub: 'récord actual', cls: 'violet' },
      { label: 'Tiempo medio', value: formatDuration(s.avg_duration_seconds), sub: 'solo completadas' },
      { label: 'Errores totales', value: s.total_errors, sub: 'respuestas incorrectas', cls: 'bad' },
      { label: 'Pistas totales', value: s.total_hints, sub: 'pistas reveladas', cls: 'warn' },
    ];
    dom.stats.replaceChildren();
    for (const card of cards) {
      dom.stats.append(el('div', { class: `stat-card card ${card.cls || ''}` },
        el('span', { class: 'stat-label' }, card.label),
        el('strong', { class: 'stat-value' }, String(card.value)),
        el('span', { class: 'stat-sub' }, card.sub)));
    }
  }

  /* ==================================================================
     Tabla de partidas
     ================================================================== */
  function filteredGames() {
    const query = dom.search.value.trim().toLowerCase();
    const status = dom.statusFilter.value;
    const list = overview.games.filter((g) => {
      if (status && g.status !== status) return false;
      if (query && !g.nickname.toLowerCase().includes(query) && !String(g.id).includes(query)) return false;
      return true;
    });

    const keyFns = {
      score: (g) => g.score,
      duration: (g) => (g.duration_seconds == null ? -1 : g.duration_seconds),
      date: (g) => Date.parse(g.started_at) || 0,
      rooms: (g) => g.rooms_solved,
      errors: (g) => g.errors,
      hints: (g) => g.hints_used,
      nickname: (g) => g.nickname.toLowerCase(),
    };
    const keyFn = keyFns[sortKey] || keyFns.score;
    const dir = sortDir === 'asc' ? 1 : -1;
    list.sort((a, b) => {
      const va = keyFn(a);
      const vb = keyFn(b);
      if (va < vb) return -1 * dir;
      if (va > vb) return 1 * dir;
      return (b.id - a.id);
    });
    return list;
  }

  function durationText(g) {
    if (g.duration_seconds != null) return formatDuration(g.duration_seconds);
    if (g.status === 'active') return `En curso (${formatClock(g.remaining_seconds)})`;
    return '—';
  }

  function buildGameRow(g) {
    const dots = el('span', { class: 'mini-dots', 'aria-hidden': 'true' },
      g.rooms.map((r) => el('span', { class: `mini-dot${r.solved ? ' on' : ''}` })));

    const detailBtn = el('button', { type: 'button', class: 'btn btn-ghost btn-icon', 'aria-expanded': expanded.has(g.id) ? 'true' : 'false' },
      expanded.has(g.id) ? 'Ocultar' : 'Detalle');
    detailBtn.addEventListener('click', () => {
      if (expanded.has(g.id)) expanded.delete(g.id);
      else expanded.add(g.id);
      renderTable();
    });

    const deleteBtn = el('button', { type: 'button', class: 'btn btn-danger btn-icon' }, 'Eliminar');
    deleteBtn.addEventListener('click', () => confirmDelete(g));

    return el('tr', { class: 'game-row', dataset: { id: String(g.id) } },
      el('td', { class: 'id-cell' }, `#${g.id}`),
      el('td', { class: 'nick-cell' }, g.nickname),
      el('td', {}, el('span', { class: `status-badge status-${g.status}` }, g.status_label)),
      el('td', {}, el('div', { class: 'rooms-cell' }, `${g.rooms_solved}/${g.total_rooms}`, dots)),
      el('td', { class: 'score-cell' }, `${g.score} / ${g.max_score}`),
      el('td', { class: `mono-cell${g.errors > 0 ? ' has-errors' : ''}` }, String(g.errors)),
      el('td', { class: `mono-cell${g.hints_used > 0 ? ' has-hints' : ''}` }, String(g.hints_used)),
      el('td', { class: 'mono-cell' }, durationText(g)),
      el('td', { class: 'mono-cell' }, localDateTime(g.started_at)),
      el('td', {}, el('div', { class: 'row-actions' }, detailBtn, deleteBtn)));
  }

  function buildDetailRow(g) {
    const roomCards = g.rooms.map((r) => el('div', { class: `detail-room ${r.solved ? 'solved' : 'pending'}` },
      el('div', { class: 'dr-head' },
        el('span', { class: 'dr-title' }, `${pad2(r.room_id)} · ${r.title}`),
        el('span', { class: 'dr-status' }, r.solved ? 'Resuelta' : 'Pendiente')),
      el('div', { class: 'dr-line' }, 'Puntos', el('b', {}, r.solved ? `${r.points_awarded} / ${r.points}` : '—')),
      el('div', { class: 'dr-line' }, 'Errores', el('b', {}, String(r.errors))),
      el('div', { class: 'dr-line' }, 'Pista', el('b', {}, r.hint_used ? `Sí (−${r.hint_penalty} pts)` : 'No')),
      el('div', { class: 'dr-line' }, 'Resuelta', el('b', {}, r.solved_at ? localDateTime(r.solved_at) : '—'))));

    const box = el('div', { class: 'detail-box' },
      el('div', { class: 'detail-meta' },
        el('span', {}, 'Partida ', el('strong', {}, `#${g.id}`)),
        el('span', {}, 'Jugador ', el('strong', {}, `#${g.player_id}`)),
        el('span', {}, 'Inicio ', el('strong', {}, localDateTime(g.started_at))),
        el('span', {}, 'Caduca ', el('strong', {}, localDateTime(g.expires_at))),
        el('span', {}, 'Fin ', el('strong', {}, g.finished_at ? localDateTime(g.finished_at) : '—')),
        el('span', {}, 'Tiempo ', el('strong', {}, durationText(g)))),
      el('div', { class: 'detail-rooms' }, roomCards));

    return el('tr', { class: 'detail-row', dataset: { detailFor: String(g.id) } },
      el('td', { colspan: '10' }, box));
  }

  function renderTable() {
    if (!overview) return;
    const games = filteredGames();
    dom.tbody.replaceChildren();
    if (games.length === 0) {
      dom.empty.hidden = false;
      dom.count.textContent = `0 de ${overview.games.length} partidas`;
      return;
    }
    dom.empty.hidden = true;
    for (const g of games) {
      dom.tbody.append(buildGameRow(g));
      if (expanded.has(g.id)) dom.tbody.append(buildDetailRow(g));
    }
    dom.count.textContent =
      `${games.length} de ${overview.games.length} partidas · ordenadas por ${SORT_LABELS[sortKey]} (${sortDir === 'asc' ? 'ascendente' : 'descendente'})`;
  }

  /* ==================================================================
     Eliminar partida
     ================================================================== */
  function confirmDelete(g) {
    const errorNote = el('p', { class: 'form-error', role: 'alert', hidden: true });
    const cancelBtn = el('button', { type: 'button', class: 'btn btn-ghost' }, 'Cancelar');
    const confirmBtn = el('button', { type: 'button', class: 'btn btn-danger' }, 'Eliminar definitivamente');

    const modal = el('div', { class: 'admin-modal', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'delete-title' },
      el('h2', { id: 'delete-title' }, 'Eliminar partida'),
      el('p', {}, '¿Seguro que quieres eliminar la partida ', el('strong', {}, `#${g.id}`),
        ' del agente ', el('strong', {}, g.nickname), '?'),
      el('p', { class: 'admin-modal-note' },
        'Se borrarán su avance, errores, pistas y puntuación. Si el jugador no tiene más partidas, su apodo quedará libre. Esta acción no se puede deshacer.'),
      el('div', { class: 'admin-modal-actions' }, cancelBtn, confirmBtn),
      errorNote);

    openAdminModal(modal);
    cancelBtn.focus();

    cancelBtn.addEventListener('click', closeAdminModal);

    confirmBtn.addEventListener('click', async () => {
      confirmBtn.disabled = true;
      cancelBtn.disabled = true;
      confirmBtn.textContent = 'Eliminando...';
      errorNote.hidden = true;
      try {
        await api(`/api/admin/games/${g.id}`, {
          method: 'DELETE',
          headers: { 'X-CSRF-Token': csrfToken || '' },
        });
        expanded.delete(g.id);
        closeAdminModal();
        toast(`Partida #${g.id} de ${g.nickname} eliminada.`);
        await loadOverview();
      } catch (error) {
        if (error.status === 401) {
          handleUnauthorized();
          return;
        }
        if (error.status === 403 && error.code === 'csrf') {
          try {
            const session = await api('/api/admin/session');
            csrfToken = session.csrf_token;
          } catch (sessionError) {
            handleUnauthorized();
            return;
          }
        }
        errorNote.textContent = error.message;
        errorNote.hidden = false;
        confirmBtn.disabled = false;
        cancelBtn.disabled = false;
        confirmBtn.textContent = 'Eliminar definitivamente';
      }
    });
  }

  /* ==================================================================
     Exportación CSV
     ================================================================== */
  async function exportCsv(event) {
    if (event) event.preventDefault();
    try {
      const res = await fetch('/api/admin/export.csv', {
        credentials: 'same-origin',
        headers: { Accept: 'text/csv' },
      });
      if (res.status === 401) {
        handleUnauthorized();
        return;
      }
      if (!res.ok) {
        let message = `Error ${res.status} al exportar.`;
        try {
          const data = await res.json();
          if (data && data.error) message = data.error;
        } catch (parseError) { /* respuesta no JSON */ }
        throw new Error(message);
      }
      const blob = await res.blob();
      const disposition = res.headers.get('content-disposition') || '';
      const match = /filename="([^"]+)"/.exec(disposition);
      const filename = match ? match[1] : 'escape-os-resultados.csv';
      const url = URL.createObjectURL(blob);
      const link = el('a', { href: url, download: filename });
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1500);
      const rows = res.headers.get('X-Export-Rows');
      toast(`CSV descargado${rows != null ? ` (${rows} partidas)` : ''}.`);
    } catch (error) {
      toast(error.message, true);
    }
  }

  /* ==================================================================
     Eventos
     ================================================================== */
  dom.loginForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    dom.loginError.hidden = true;
    const password = dom.password.value;
    if (!password) {
      showLoginError('Escribe la contraseña de administrador.');
      dom.password.focus();
      return;
    }
    dom.loginBtn.disabled = true;
    dom.loginBtn.textContent = 'Comprobando...';
    try {
      const res = await api('/api/admin/login', { method: 'POST', body: { password } });
      csrfToken = res.csrf_token;
      dom.password.value = '';
      expanded.clear();
      showApp();
      await loadOverview();
    } catch (error) {
      showLoginError(error.message);
      dom.password.focus();
      dom.password.select();
    } finally {
      dom.loginBtn.disabled = false;
      dom.loginBtn.textContent = 'Entrar al panel';
    }
  });

  dom.logoutBtn.addEventListener('click', async () => {
    dom.logoutBtn.disabled = true;
    try {
      await api('/api/admin/logout', { method: 'POST', headers: { 'X-CSRF-Token': csrfToken || '' } });
    } catch (error) {
      /* La sesión ya no era válida: se muestra el login igualmente. */
    }
    dom.logoutBtn.disabled = false;
    csrfToken = null;
    overview = null;
    expanded.clear();
    dom.search.value = '';
    dom.statusFilter.value = '';
    showLogin();
    dom.loginError.hidden = true;
    toast('Sesión cerrada.');
  });

  dom.refreshBtn.addEventListener('click', () => loadOverview(true));
  dom.exportBtn.addEventListener('click', exportCsv);
  dom.search.addEventListener('input', renderTable);
  dom.statusFilter.addEventListener('change', renderTable);
  dom.sortSelect.addEventListener('change', () => {
    sortKey = dom.sortSelect.value;
    renderTable();
  });
  dom.orderBtn.addEventListener('click', () => {
    sortDir = sortDir === 'desc' ? 'asc' : 'desc';
    dom.orderBtn.textContent = sortDir === 'desc' ? '↓ Desc' : '↑ Asc';
    renderTable();
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !dom.modalRoot.hidden) closeAdminModal();
  });

  /* ==================================================================
     Inicio
     ================================================================== */
  async function boot() {
    try {
      const session = await api('/api/admin/session');
      if (session.authenticated) {
        csrfToken = session.csrf_token;
        showApp();
        await loadOverview();
      } else {
        showLogin();
        if (!session.admin_configured) {
          dom.loginError.textContent =
            'La contraseña administrativa no está configurada en el servidor. Define ADMIN_PASSWORD_HASH o ADMIN_PASSWORD en el archivo de entorno.';
          dom.loginError.hidden = false;
        }
      }
    } catch (error) {
      showLogin();
      dom.loginError.textContent = error.message;
      dom.loginError.hidden = false;
    }
  }

  boot();
})();
