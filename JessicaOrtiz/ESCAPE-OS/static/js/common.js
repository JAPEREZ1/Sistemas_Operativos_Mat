/* ESCAPE OS — utilidades compartidas por todas las páginas */
(function () {
  'use strict';

  /**
   * Crea un elemento DOM de forma segura (usa textContent, nunca innerHTML con datos).
   */
  function el(tag, attrs, ...children) {
    if (attrs == null || attrs instanceof Node || Array.isArray(attrs) || typeof attrs !== 'object') {
      children.unshift(attrs);
      attrs = {};
    }
    const node = document.createElement(tag);
    for (const key of Object.keys(attrs)) {
      const value = attrs[key];
      if (value == null || value === false) continue;
      if (key === 'class') {
        node.className = value;
      } else if (key === 'dataset') {
        Object.assign(node.dataset, value);
      } else if (key === 'text') {
        node.textContent = value;
      } else if (key.startsWith('on') && typeof value === 'function') {
        node.addEventListener(key.slice(2).toLowerCase(), value);
      } else if (value === true) {
        node.setAttribute(key, '');
      } else {
        node.setAttribute(key, String(value));
      }
    }
    appendChildren(node, children);
    return node;
  }

  function appendChildren(node, children) {
    for (const child of children) {
      if (child == null || child === false) continue;
      if (Array.isArray(child)) {
        appendChildren(node, child);
      } else if (child instanceof Node) {
        node.appendChild(child);
      } else {
        node.appendChild(document.createTextNode(String(child)));
      }
    }
  }

  /**
   * Cliente HTTP para la API JSON. Lanza un Error con .status y .code.
   */
  async function api(path, options = {}) {
    const opts = Object.assign({ credentials: 'same-origin', method: 'GET' }, options);
    const headers = Object.assign({ Accept: 'application/json' }, options.headers || {});
    if (opts.body != null && typeof opts.body !== 'string') {
      headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(opts.body);
    }
    opts.headers = headers;

    let res;
    try {
      res = await fetch(path, opts);
    } catch (networkError) {
      const error = new Error('No se pudo conectar con el servidor. Comprueba tu conexión e inténtalo de nuevo.');
      error.status = 0;
      throw error;
    }

    let data = null;
    const contentType = res.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      try {
        data = await res.json();
      } catch (parseError) {
        data = null;
      }
    }
    if (!res.ok) {
      const error = new Error((data && data.error) || `Error ${res.status} del servidor.`);
      error.status = res.status;
      error.code = data && data.code;
      throw error;
    }
    return data;
  }

  function pad2(n) {
    return String(n).padStart(2, '0');
  }

  /** Reloj: MM:SS o H:MM:SS si dura una hora o más. */
  function formatClock(totalSeconds) {
    const total = Math.max(0, Math.floor(Number(totalSeconds) || 0));
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    return h > 0 ? `${h}:${pad2(m)}:${pad2(s)}` : `${pad2(m)}:${pad2(s)}`;
  }

  /** Duración legible: "12m 34s" o "1h 05m". */
  function formatDuration(seconds) {
    if (seconds == null) return '—';
    const total = Math.max(0, Math.floor(Number(seconds) || 0));
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    if (h > 0) return `${h}h ${pad2(m)}m`;
    return `${m}m ${pad2(s)}s`;
  }

  /** Fecha y hora local legible a partir de un ISO UTC. */
  function localDateTime(iso) {
    if (!iso) return '—';
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return '—';
    return date.toLocaleString('es-ES', {
      day: '2-digit', month: '2-digit', year: '2-digit', hour: '2-digit', minute: '2-digit',
    });
  }

  function localClock(iso) {
    const date = iso ? new Date(iso) : new Date();
    if (Number.isNaN(date.getTime())) return '--:--:--';
    return date.toLocaleTimeString('es-ES', { hour12: false });
  }

  function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  window.EscapeOS = { el, api, pad2, formatClock, formatDuration, localDateTime, localClock, sleep };
})();
