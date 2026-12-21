// Sonido sintetizado con WebAudio (sin archivos). Música suave y soñadora + efectos.
let ctx = null, maestro = null, silencio = false, musicaOn = false, timer = null;
const PENTA = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25];

function iniciar() {
  if (ctx) return;
  ctx = new (window.AudioContext || window.webkitAudioContext)();
  maestro = ctx.createGain(); maestro.gain.value = silencio ? 0 : 0.5; maestro.connect(ctx.destination);
  // eco suave
  const delay = ctx.createDelay(1); delay.delayTime.value = 0.38; const fb = ctx.createGain(); fb.gain.value = 0.38;
  const wet = ctx.createGain(); wet.gain.value = 0.45; delay.connect(fb); fb.connect(delay); delay.connect(wet); wet.connect(maestro);
  maestro.eco = delay;
}
function nota(f, t0, dur, tipo = 'sine', vol = 0.15, eco = true, attack = 0.02) {
  const o = ctx.createOscillator(), g = ctx.createGain(); o.type = tipo; o.frequency.value = f;
  g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(vol, t0 + attack); g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  o.connect(g); g.connect(maestro); if (eco) g.connect(maestro.eco); o.start(t0); o.stop(t0 + dur + 0.05);
}
function ruido(t0, dur, vol = 0.2, freq = 1200) {
  const n = ctx.sampleRate * dur, buf = ctx.createBuffer(1, n, ctx.sampleRate), d = buf.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n);
  const s = ctx.createBufferSource(); s.buffer = buf; const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = freq;
  const g = ctx.createGain(); g.gain.value = vol; s.connect(f); f.connect(g); g.connect(maestro); s.start(t0);
}

export const Audio = {
  activar() { iniciar(); if (ctx.state === 'suspended') ctx.resume(); },
  alternarSilencio() { silencio = !silencio; if (maestro) maestro.gain.value = silencio ? 0 : 0.5; return silencio; },
  musica(modo = 'calma') {
    if (!ctx) return; if (timer) clearInterval(timer); musicaOn = true;
    let paso = 0;
    const acordes = [[0, 2, 4], [1, 3, 5], [2, 4, 6], [0, 3, 5]];
    const tick = () => {
      if (!musicaOn || silencio) return; const t = ctx.currentTime + 0.05;
      const ac = acordes[Math.floor(paso / 4) % acordes.length];
      if (paso % 4 === 0) ac.forEach((i) => nota(PENTA[i] / 2, t, 3.2, 'sine', 0.06, true, 0.4));
      const i = ac[Math.floor(Math.random() * 3)] + (Math.random() < 0.5 ? 0 : 2);
      if (Math.random() < 0.8) nota(PENTA[Math.min(7, i)] * 2, t, 1.6, 'triangle', modo === 'pelea' ? 0.06 : 0.045, true, 0.01);
      if (modo === 'pelea' && paso % 2 === 0) nota(PENTA[ac[0]] / 4, t, 0.25, 'square', 0.04, false);
      paso++;
    };
    tick(); timer = setInterval(tick, modo === 'pelea' ? 420 : 700);
  },
  parar() { musicaOn = false; if (timer) clearInterval(timer); },
  click() { if (!ctx) return; nota(880, ctx.currentTime, 0.08, 'square', 0.05, false); },
  elegir() { if (!ctx) return; const t = ctx.currentTime; nota(660, t, 0.1, 'triangle', 0.08, false); nota(990, t + 0.06, 0.12, 'triangle', 0.07, false); },
  golpe() { if (!ctx) return; const t = ctx.currentTime; ruido(t, 0.15, 0.35, 2500); nota(150, t, 0.15, 'square', 0.12, false); },
  ruptura() { if (!ctx) return; const t = ctx.currentTime; ruido(t, 0.4, 0.5, 900); nota(70, t, 0.4, 'sawtooth', 0.2, false); },
  escudo() { if (!ctx) return; const t = ctx.currentTime; [523, 784, 1046].forEach((f, i) => nota(f, t + i * 0.05, 0.4, 'sine', 0.09)); },
  sudo() { if (!ctx) return; const t = ctx.currentTime; for (let i = 0; i < 8; i++) nota(200 + i * 110, t + i * 0.04, 0.3, 'sawtooth', 0.07); ruido(t + 0.2, 0.5, 0.4, 3000); },
  recibe() { if (!ctx) return; const t = ctx.currentTime; nota(220, t, 0.25, 'sawtooth', 0.15, false); nota(165, t + 0.08, 0.3, 'sawtooth', 0.12, false); },
  bien() { if (!ctx) return; const t = ctx.currentTime; [523, 659, 784, 1046].forEach((f, i) => nota(f, t + i * 0.07, 0.35, 'triangle', 0.1)); },
  mal() { if (!ctx) return; const t = ctx.currentTime; nota(196, t, 0.3, 'square', 0.1, false); nota(147, t + 0.14, 0.4, 'square', 0.1, false); },
  victoria() { if (!ctx) return; const t = ctx.currentTime; [523, 659, 784, 1046, 784, 1046, 1318].forEach((f, i) => nota(f, t + i * 0.13, 0.6, 'triangle', 0.12)); },
  derrota() { if (!ctx) return; const t = ctx.currentTime; [392, 349, 311, 262].forEach((f, i) => nota(f, t + i * 0.25, 0.7, 'sawtooth', 0.09)); },
  tic() { if (!ctx) return; nota(1200, ctx.currentTime, 0.05, 'square', 0.04, false); },
};
