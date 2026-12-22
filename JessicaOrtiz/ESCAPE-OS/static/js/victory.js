/* ESCAPE OS — pantalla de victoria */
(function () {
  'use strict';

  const { el, api, pad2, formatDuration, formatClock } = window.EscapeOS;

  const loading = document.getElementById('victory-loading');
  const content = document.getElementById('victory-content');

  function showError(message) {
    loading.replaceChildren(
      el('p', {}, message),
      el('a', { class: 'btn btn-ghost btn-small', href: '/' }, 'Volver al inicio'));
    loading.style.paddingTop = '4rem';
  }

  function countUp(node, target, durationMs) {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced || target <= 0) {
      node.textContent = String(target);
      return;
    }
    const start = performance.now();
    function step(now) {
      const progress = Math.min(1, (now - start) / durationMs);
      const eased = 1 - Math.pow(1 - progress, 3);
      node.textContent = String(Math.round(target * eased));
      if (progress < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  function renderRooms(rooms) {
    const list = document.getElementById('v-rooms-list');
    list.replaceChildren();
    for (const room of rooms) {
      const details = [];
      if (room.hint_used) details.push(`pista usada (−${room.hint_penalty} pts)`);
      if (room.errors > 0) details.push(`${room.errors} ${room.errors === 1 ? 'error' : 'errores'}`);
      if (details.length === 0) details.push('sin pistas ni errores');
      list.append(el('div', { class: 'v-room' },
        el('span', { class: 'v-room-num', 'aria-hidden': 'true' }, room.solved ? '✓' : String(room.id)),
        el('div', { class: 'v-room-info' },
          el('strong', {}, `${pad2(room.id)} · ${room.title}`),
          el('span', {}, `${room.points} pts base · ${details.join(' · ')}`)),
        el('span', { class: 'v-room-pts' }, `+${room.points_awarded} pts`)));
    }
  }

  /* ------------------------------------------------------------------
     Confeti (canvas, sin librerías externas)
     ------------------------------------------------------------------ */
  function launchConfetti() {
    const canvas = document.getElementById('confetti');
    if (!canvas) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const colors = ['#3fd0ff', '#6c7bff', '#b45cff', '#ff7ad9', '#2ee6a8', '#ffd76a'];
    let width = 0;
    let height = 0;
    const dpr = Math.min(2, window.devicePixelRatio || 1);

    function resize() {
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    resize();
    window.addEventListener('resize', resize);

    const particles = [];
    const total = 150;
    for (let i = 0; i < total; i++) {
      particles.push({
        x: Math.random() * width,
        y: -20 - Math.random() * height * 0.5,
        vx: (Math.random() - 0.5) * 2.2,
        vy: 1.8 + Math.random() * 3.2,
        size: 5 + Math.random() * 6,
        rotation: Math.random() * Math.PI,
        spin: (Math.random() - 0.5) * 0.22,
        color: colors[i % colors.length],
        sway: Math.random() * Math.PI * 2,
        swaySpeed: 0.02 + Math.random() * 0.03,
      });
    }

    const startedAt = performance.now();
    const lifetime = 9000;

    function frame(now) {
      const elapsed = now - startedAt;
      ctx.clearRect(0, 0, width, height);
      const fade = elapsed > lifetime - 1800 ? Math.max(0, (lifetime - elapsed) / 1800) : 1;
      ctx.globalAlpha = fade;

      for (const p of particles) {
        p.sway += p.swaySpeed;
        p.x += p.vx + Math.sin(p.sway) * 0.9;
        p.y += p.vy;
        p.rotation += p.spin;

        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rotation);
        ctx.fillStyle = p.color;
        ctx.fillRect(-p.size / 2, -p.size / 3, p.size, p.size * 0.66);
        ctx.restore();

        if (p.y > height + 30) {
          p.y = -20;
          p.x = Math.random() * width;
        }
      }

      if (elapsed < lifetime) {
        requestAnimationFrame(frame);
      } else {
        ctx.clearRect(0, 0, width, height);
      }
    }
    requestAnimationFrame(frame);
  }

  /* ------------------------------------------------------------------
     Inicio
     ------------------------------------------------------------------ */
  async function init() {
    let state;
    try {
      state = await api('/api/game/state');
    } catch (error) {
      if (error.status === 401 || error.status === 404) {
        window.location.replace('/');
        return;
      }
      showError(error.message);
      return;
    }

    if (state.game.status === 'active') {
      window.location.replace('/jugar');
      return;
    }
    if (state.game.status !== 'completed') {
      window.location.replace('/jugar');
      return;
    }

    const game = state.game;
    document.getElementById('v-nick').textContent = state.player.nickname;
    document.getElementById('v-max').textContent = `/ ${game.max_score}`;
    document.getElementById('v-rank').textContent = state.rank ? String(state.rank) : '—';
    document.getElementById('v-time').textContent = formatDuration(game.duration_seconds);
    document.getElementById('v-rooms-count').textContent = `${game.rooms_solved}/${game.total_rooms}`;
    document.getElementById('v-hints').textContent = String(game.hints_used);
    document.getElementById('v-errors').textContent = String(game.errors);
    renderRooms(state.rooms);

    loading.hidden = true;
    content.hidden = false;
    countUp(document.getElementById('v-score'), game.score, 1400);
    document.title = `¡Escapaste con ${game.score} pts! · ESCAPE OS`;
    launchConfetti();

    const againBtn = document.getElementById('v-again');
    againBtn.addEventListener('click', async () => {
      againBtn.disabled = true;
      againBtn.textContent = 'Preparando nueva misión...';
      try {
        await api('/api/game/restart', { method: 'POST' });
        window.location.href = '/jugar';
      } catch (error) {
        againBtn.disabled = false;
        againBtn.textContent = 'Jugar otra vez';
        if (error.status === 401) {
          window.location.replace('/');
          return;
        }
        window.alert(error.message);
      }
    });
  }

  init();
})();
