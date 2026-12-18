// Escena 3D de Kernel Panic: cielo tipo "Bliss", colina, modelos de Sculta y efectos.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const MODELOS = { jugador: 'jugador', 0: 'zombi', 1: 'hidra', 2: 'fuga', 3: 'gemelos', 4: 'kernel' };
const ALTURA = { jugador: 2.7, 0: 3.1, 1: 3.7, 2: 3.2, 3: 2.9, 4: 3.4 };
// Colores del cielo según el jefe (el escritorio se "corrompe")
const CIELO = { titulo: 0xffffff, 0: 0xcfe6c0, 1: 0xd9c4ee, 2: 0xf5d9b0, 3: 0xf2e6a8, 4: 0xe8a8a8 };
const X_J = -3.3, X_B = 3.3;
const ORIENT_J = Math.PI / 4, ORIENT_B = -Math.PI / 4;

const suave = (p) => p * p * (3 - 2 * p);
const salida = (p) => 1 - Math.pow(1 - p, 3);

function lienzoTex(w, h, dibujar, nearest = false) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  dibujar(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  if (nearest) { t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; }
  return t;
}

export class Escena {
  constructor(canvas) {
    this.canvas = canvas;
    this.retro = true;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(42, 16 / 9, 0.1, 300);
    this.tweens = []; this.rafagas = []; this.sacudida = 0; this.t = 0;
    this.modo = 'titulo'; this.bossIdx = null; this.crecimiento = 1;
    this.modelos = {}; this.jugadorG = new THREE.Group(); this.jefeG = new THREE.Group();
    this.camBase = new THREE.Vector3(0, 2.7, 10.5); this.camMira = new THREE.Vector3(0, 1.5, 0);
    this.cieloColor = new THREE.Color(1, 1, 1);
    this.construirMundo();
    window.addEventListener('resize', () => this.ajustar());
    this.ajustar();
    this.reloj = new THREE.Clock();
    this.renderer.setAnimationLoop(() => this.frame());
  }

  // ---------- Mundo ----------
  construirMundo() {
    const s = this.scene;
    s.fog = new THREE.Fog(0xbfdcff, 40, 130);
    // Cielo
    const cieloTex = lienzoTex(4, 256, (g, w, h) => {
      const gr = g.createLinearGradient(0, 0, 0, h);
      gr.addColorStop(0, '#2f6fe0'); gr.addColorStop(0.5, '#6fb0f5'); gr.addColorStop(0.85, '#cfe6ff'); gr.addColorStop(1, '#eaf4ff');
      g.fillStyle = gr; g.fillRect(0, 0, w, h);
    });
    this.cielo = new THREE.Mesh(new THREE.SphereGeometry(120, 24, 16), new THREE.MeshBasicMaterial({ map: cieloTex, side: THREE.BackSide, fog: false }));
    s.add(this.cielo);
    // Colinas (césped estilo Bliss)
    const pasto = lienzoTex(64, 64, (g, w, h) => {
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const n = Math.random(); const v = 120 + (y / h) * 40 + n * 30;
        g.fillStyle = `rgb(${Math.round(v * 0.45)},${Math.round(v * 1.05)},${Math.round(v * 0.3)})`; g.fillRect(x, y, 1, 1);
      }
    }, true);
    pasto.wrapS = pasto.wrapT = THREE.RepeatWrapping; pasto.repeat.set(10, 6);
    const mHill = new THREE.MeshLambertMaterial({ map: pasto });
    this.colina = new THREE.Mesh(new THREE.SphereGeometry(40, 28, 14), mHill);
    this.colina.scale.set(2.2, 0.34, 1.2); this.colina.position.set(0, -13.6, -4); s.add(this.colina);
    const colina2 = new THREE.Mesh(new THREE.SphereGeometry(40, 24, 12), new THREE.MeshLambertMaterial({ color: 0x7ac24a }));
    colina2.scale.set(1.6, 0.5, 1); colina2.position.set(-40, -14, -70); s.add(colina2);
    const colina3 = new THREE.Mesh(new THREE.SphereGeometry(40, 24, 12), new THREE.MeshLambertMaterial({ color: 0x5fae3c }));
    colina3.scale.set(1.4, 0.4, 1); colina3.position.set(48, -13, -60); s.add(colina3);
    // Luces
    s.add(new THREE.HemisphereLight(0xdcecff, 0x5c9a40, 1.5));
    const sol = new THREE.DirectionalLight(0xfff6dd, 2.0); sol.position.set(6, 12, 8); s.add(sol);
    // Nubes
    const nubeTex = lienzoTex(64, 64, (g, w, h) => {
      const r = g.createRadialGradient(32, 32, 2, 32, 32, 30);
      r.addColorStop(0, 'rgba(255,255,255,.95)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, w, h);
    });
    this.nubes = [];
    for (let i = 0; i < 14; i++) {
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: nubeTex, transparent: true, opacity: 0.9, fog: false, depthWrite: false }));
      sp.scale.set(14 + Math.random() * 14, 5 + Math.random() * 4, 1);
      sp.position.set(-80 + Math.random() * 160, 10 + Math.random() * 22, -50 - Math.random() * 40);
      s.add(sp); this.nubes.push(sp);
    }
    // Ventanas de error flotando (el escritorio roto)
    this.ventanas = [];
    const ventTex = [['Error', '¡Proceso no responde!'], ['Kernel', 'Fallo grave 0x0000007B'], ['Sistema', 'Memoria insuficiente'], ['Aviso', 'Acceso denegado']].map(([t, m]) => lienzoTex(128, 96, (g, w, h) => {
      g.fillStyle = '#ece9d8'; g.fillRect(0, 0, w, h);
      const gr = g.createLinearGradient(0, 0, 0, 16); gr.addColorStop(0, '#3d95ff'); gr.addColorStop(1, '#0a46c0'); g.fillStyle = gr; g.fillRect(0, 0, w, 16);
      g.fillStyle = '#fff'; g.font = 'bold 10px sans-serif'; g.fillText(t, 5, 12);
      g.fillStyle = '#d3441a'; g.fillRect(w - 16, 2, 12, 12);
      g.fillStyle = '#e02020'; g.beginPath(); g.arc(20, 44, 11, 0, 7); g.fill(); g.fillStyle = '#fff'; g.font = 'bold 14px sans-serif'; g.fillText('X', 15, 49);
      g.fillStyle = '#000'; g.font = '9px sans-serif'; g.fillText(m, 38, 42);
      g.fillStyle = '#d6d0c5'; g.fillRect(w / 2 - 22, 66, 44, 16); g.strokeStyle = '#003c74'; g.strokeRect(w / 2 - 22, 66, 44, 16);
      g.fillStyle = '#000'; g.fillText('Aceptar', w / 2 - 16, 78);
    }, true));
    for (let i = 0; i < 6; i++) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(4, 3), new THREE.MeshBasicMaterial({ map: ventTex[i % 4], side: THREE.DoubleSide, transparent: true, opacity: 0.92 }));
      m.position.set(-14 + i * 5.6 + Math.random() * 2, 5 + Math.random() * 6, -16 - Math.random() * 12);
      m.rotation.set(0, (Math.random() - 0.5) * 0.9, (Math.random() - 0.5) * 0.3);
      m.userData = { fase: Math.random() * 6, y0: m.position.y };
      s.add(m); this.ventanas.push(m);
    }
    // Polvo brillante
    const n = 140, pos = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { pos[i * 3] = (Math.random() - 0.5) * 24; pos[i * 3 + 1] = Math.random() * 7; pos[i * 3 + 2] = (Math.random() - 0.5) * 16; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    this.polvo = new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 3, sizeAttenuation: false, transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending }));
    s.add(this.polvo);
    // Sombras "de mancha" bajo los personajes
    const sombraTex = lienzoTex(64, 64, (g2, w, h) => { const r = g2.createRadialGradient(32, 32, 2, 32, 32, 30); r.addColorStop(0, 'rgba(0,30,0,.55)'); r.addColorStop(1, 'rgba(0,30,0,0)'); g2.fillStyle = r; g2.fillRect(0, 0, w, h); });
    const mkSombra = () => { const m = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 3.4), new THREE.MeshBasicMaterial({ map: sombraTex, transparent: true, depthWrite: false })); m.rotation.x = -Math.PI / 2; m.position.y = 0.03; return m; };
    this.jugadorG.add(mkSombra()); this.jefeG.add(mkSombra());
    this.jugadorG.position.set(X_J, 0, 0); this.jefeG.position.set(X_B, 0, 0);
    s.add(this.jugadorG, this.jefeG);
    this.jefeG.visible = false;
    // Escudo
    this.escudo = new THREE.Group();
    this.escudo.add(new THREE.Mesh(new THREE.SphereGeometry(1.9, 16, 12), new THREE.MeshPhongMaterial({ color: 0x66ccff, transparent: true, opacity: 0.28, emissive: 0x2288ff, emissiveIntensity: 0.6, shininess: 120 })));
    this.escudo.add(new THREE.Mesh(new THREE.IcosahedronGeometry(1.95, 1), new THREE.MeshBasicMaterial({ color: 0xbfeaff, wireframe: true, transparent: true, opacity: 0.6 })));
    this.escudo.visible = false; this.escudo.position.y = 1.5; this.jugadorG.add(this.escudo);
    this.escudoB = this.escudo.clone(); this.escudoB.position.y = 1.7; this.jefeG.add(this.escudoB);
    // Rayo de sudo
    this.rayo = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 1, 10), new THREE.MeshBasicMaterial({ color: 0xd9a8ff, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending }));
    this.rayo.visible = false; s.add(this.rayo);
  }

  // ---------- Carga de modelos ----------
  async cargar(onProgreso) {
    const loader = new GLTFLoader();
    const llaves = Object.keys(MODELOS); let hechos = 0;
    await Promise.all(llaves.map(async (k) => {
      const gltf = await loader.loadAsync(`/modelos/${MODELOS[k]}.glb`);
      this.modelos[k] = this.prepararModelo(gltf.scene, ALTURA[k]);
      onProgreso && onProgreso(++hechos / llaves.length, MODELOS[k]);
    }));
    this.jugadorG.add(this.modelos.jugador); this.modelos.jugador.rotation.y = ORIENT_J;
    this.ponerModo('titulo');
  }

  prepararModelo(raiz, altura) {
    const conv = (m) => new THREE.MeshPhongMaterial({
      color: m.color, emissive: m.emissive || 0x000000, emissiveIntensity: m.emissiveIntensity ?? 1,
      transparent: m.transparent, opacity: m.opacity, side: m.side,
      shininess: m.metalness > 0.5 ? 90 : (m.roughness < 0.2 ? 120 : 25), specular: new THREE.Color(m.metalness > 0.5 ? 0xffffff : 0x666666),
    });
    // Sculta reutiliza la misma geometría en piezas iguales: se clona antes de centrar
    raiz.traverse((o) => { if (o.isMesh) o.geometry = o.geometry.clone(); });
    raiz.traverse((o) => {
      if (!o.isMesh) return;
      o.material = Array.isArray(o.material) ? o.material.map(conv) : conv(o.material);
      // Centra cada pieza para poder girarla sobre su propio centro
      o.geometry.computeBoundingBox();
      const c = o.geometry.boundingBox.getCenter(new THREE.Vector3());
      o.geometry.translate(-c.x, -c.y, -c.z); o.position.add(c);
      o.userData.base = o.position.clone(); o.userData.baseRot = o.rotation.clone(); o.userData.baseScale = o.scale.clone();
    });
    raiz.updateMatrixWorld(true);
    const caja = new THREE.Box3().setFromObject(raiz); const tam = caja.getSize(new THREE.Vector3()); const cen = caja.getCenter(new THREE.Vector3());
    const e = altura / tam.y; raiz.scale.multiplyScalar(e);
    raiz.position.set(-cen.x * e, -caja.min.y * e, -cen.z * e);
    const g = new THREE.Group(); g.add(raiz); g.userData.raiz = raiz;
    return g;
  }

  parte(grupo, nombre) { return grupo && grupo.userData.raiz ? grupo.userData.raiz.getObjectByName(nombre) : null; }

  // ---------- Modos y jefes ----------
  ponerModo(m) {
    this.modo = m;
    if (m === 'titulo') {
      this.jefeG.visible = false;
      this.jugadorG.position.set(0, 0, 0); this.jugadorG.scale.setScalar(1.0); this.jugadorG.rotation.y = 0;
      this.modelos.jugador && (this.modelos.jugador.rotation.y = 0);
      this.colorCielo(CIELO.titulo);
    } else {
      this.jugadorG.scale.setScalar(1); this.jugadorG.position.set(X_J, 0, 0); this.jugadorG.rotation.y = 0;
      this.modelos.jugador.rotation.y = ORIENT_J;
      this.jefeG.visible = true;
    }
  }
  colorCielo(hex) { this.cieloDestino = new THREE.Color(hex); }

  ponerJefe(idx, conEntrada = true) {
    if (this.bossIdx !== null && this.modelos[this.bossIdx]) this.jefeG.remove(this.modelos[this.bossIdx]);
    this.bossIdx = idx;
    const m = this.modelos[idx]; m.rotation.y = ORIENT_B; this.jefeG.add(m);
    this.jefeG.visible = true; this.jefeG.scale.setScalar(1); this.jefeG.position.set(X_B, 0, 0); this.jefeG.rotation.set(0, 0, 0);
    this.crecimiento = 1; m.scale.setScalar(1);
    this.colorCielo(CIELO[idx]);
    if (conEntrada) { this.jefeG.position.y = 14; return this.tween(900, (p) => { const q = salida(p); this.jefeG.position.y = 14 * (1 - q) + (p > 0.85 ? Math.sin((p - 0.85) / 0.15 * Math.PI) * 0.4 : 0); }).then(() => this.sacudir(0.6)); }
    return Promise.resolve();
  }

  setCrecimiento(ronda) { if (this.bossIdx === 2) this.crecimiento = Math.min(1.5, 1 + (ronda - 1) * 0.04); }

  // ---------- Utilidades ----------
  ajustar() {
    const w = window.innerWidth, h = window.innerHeight;
    const objetivoAlto = this.retro ? 300 : Math.min(h * Math.min(window.devicePixelRatio, 1.5), 900);
    const rh = Math.round(objetivoAlto), rw = Math.round(rh * w / h);
    this.renderer.setPixelRatio(1); this.renderer.setSize(rw, rh, false);
    this.camera.aspect = w / h;
    // Distancia para que quepan ambos personajes en pantallas estrechas
    const mitad = 5.4, tanV = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    this.camDist = Math.max(10.5, mitad / (tanV * this.camera.aspect));
    this.camera.updateProjectionMatrix();
  }
  setRetro(v) { this.retro = v; this.canvas.classList.toggle('nitido', !v); this.ajustar(); }

  tween(ms, fn) {
    return new Promise((res) => this.tweens.push({ t0: performance.now(), ms, fn, res }));
  }
  espera(ms) { return new Promise((r) => setTimeout(r, ms)); }
  sacudir(f = 0.5) { this.sacudida = Math.max(this.sacudida, f); }

  proyectar(quien, dy = 3.4) {
    const g = quien === 'jugador' ? this.jugadorG : this.jefeG;
    const v = new THREE.Vector3(g.position.x, dy, 0).project(this.camera);
    return { x: (v.x * 0.5 + 0.5) * window.innerWidth, y: (-v.y * 0.5 + 0.5) * window.innerHeight };
  }

  chispas(quien, color = 0xffe14a, n = 26, fuerza = 5) {
    const g = quien === 'jugador' ? this.jugadorG : this.jefeG;
    const pos = new Float32Array(n * 3), vel = [];
    for (let i = 0; i < n; i++) { pos[i * 3] = g.position.x; pos[i * 3 + 1] = 1.6; pos[i * 3 + 2] = 0.3; const a = Math.random() * 6.28, b = Math.random() * 3.14; vel.push(new THREE.Vector3(Math.cos(a) * Math.sin(b), Math.cos(b) * 0.9 + 0.4, Math.sin(a) * Math.sin(b)).multiplyScalar(fuerza * (0.4 + Math.random()))); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const pts = new THREE.Points(geo, new THREE.PointsMaterial({ color, size: 6, sizeAttenuation: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    this.scene.add(pts); this.rafagas.push({ pts, vel, vida: 0 });
  }

  destello(grupo, ms = 260) {
    const mats = []; grupo.traverse((o) => { if (o.isMesh && o.material.emissive) mats.push([o.material, o.material.emissive.clone(), o.material.emissiveIntensity]); });
    mats.forEach(([m]) => { m.emissive.set(0xffffff); m.emissiveIntensity = 1.4; });
    setTimeout(() => mats.forEach(([m, e, i]) => { m.emissive.copy(e); m.emissiveIntensity = i; }), ms);
  }

  // ---------- Animaciones de combate ----------
  // quien: 'jugador' | 'jefe'. tipo: G, R, E, S
  async atacar(quien, tipo, dist = 4.6) {
    const g = quien === 'jugador' ? this.jugadorG : this.jefeG;
    const dir = quien === 'jugador' ? 1 : -1, x0 = g.position.x;
    if (tipo === 'E') { const e = quien === 'jugador' ? this.escudo : this.escudoB; e.visible = true; e.scale.setScalar(0.1);
      await this.tween(280, (p) => e.scale.setScalar(0.1 + 0.9 * salida(p))); return; }
    if (tipo === 'R') {  // preparación + salto + golpe fuerte
      await this.tween(260, (p) => { g.position.x = x0 - dir * 0.7 * suave(p); g.position.y = 0.5 * Math.sin(p * Math.PI * 0.5); });
      await this.tween(240, (p) => { const q = suave(p); g.position.x = x0 - dir * 0.7 + dir * (dist + 1.0) * q; g.position.y = 1.4 * Math.sin(p * Math.PI); });
      return;
    }
    if (tipo === 'S') { await this.tween(300, (p) => { g.position.y = 0.9 * Math.sin(p * Math.PI); g.scale.setScalar(1 + 0.25 * Math.sin(p * Math.PI)); }); g.scale.setScalar(1); return; }
    // Golpe rápido
    await this.tween(150, (p) => { g.position.x = x0 + dir * dist * suave(p); });
  }
  async volver(quien) {
    const g = quien === 'jugador' ? this.jugadorG : this.jefeG, x0 = quien === 'jugador' ? X_J : X_B, xs = g.position.x, ys = g.position.y;
    await this.tween(260, (p) => { const q = suave(p); g.position.x = xs + (x0 - xs) * q; g.position.y = ys * (1 - q); });
    this.escudo.visible = false; this.escudoB.visible = false;
  }
  async rayoSudo() {
    const a = this.jugadorG.position.x + 1, b = this.jefeG.position.x - 1;
    this.rayo.visible = true; this.rayo.rotation.z = Math.PI / 2; this.rayo.position.set((a + b) / 2, 1.7, 0.2); this.rayo.scale.set(1, b - a, 1);
    this.sacudir(1);
    await this.tween(380, (p) => { this.rayo.scale.x = this.rayo.scale.z = 1 + Math.sin(p * 20) * 0.3; this.rayo.material.opacity = 1 - p; });
    this.rayo.visible = false;
  }
  async golpeRecibido(quien, fuerte = false) {
    const g = quien === 'jugador' ? this.jugadorG : this.jefeG, dir = quien === 'jugador' ? -1 : 1;
    if (g._golpe) return; g._golpe = true;
    this.destello(g); this.chispas(quien, quien === 'jugador' ? 0x66ccff : 0xffb347, fuerte ? 44 : 26); this.sacudir(fuerte ? 0.9 : 0.45);
    const x0 = g.position.x;
    await this.tween(240, (p) => { g.position.x = x0 + dir * 0.9 * Math.sin(p * Math.PI); g.rotation.z = dir * -0.2 * Math.sin(p * Math.PI); });
    g.rotation.z = 0; g._golpe = false;
  }
  async rebote(quien) { // choque entre ambos
    this.chispas('jefe', 0xffffff, 30); this.sacudir(0.4);
    await Promise.all([this.golpeRecibido('jugador'), this.golpeRecibido('jefe')]);
  }
  async derrotarJefe() {
    this.chispas('jefe', 0xffe14a, 70, 8); this.sacudir(1.2);
    const g = this.jefeG;
    await this.tween(1100, (p) => { g.rotation.y = p * 12; g.scale.setScalar(1 - p * 0.95); g.position.y = Math.sin(p * Math.PI) * 2.5; });
    g.visible = false; g.rotation.set(0, 0, 0); g.scale.setScalar(1); g.position.y = 0;
  }
  async derrotarJugador() {
    this.chispas('jugador', 0x66ccff, 60, 7); this.sacudir(1);
    const g = this.jugadorG;
    await this.tween(900, (p) => { g.rotation.z = -1.5 * suave(p); g.position.y = -0.4 * p; });
  }
  async revivir() {
    const g = this.jefeG; this.chispas('jefe', 0x7dff7d, 50, 6);
    await this.tween(700, (p) => { g.position.y = 0.5 * Math.sin(p * Math.PI * 3) * (1 - p); g.scale.setScalar(1 + 0.2 * Math.sin(p * Math.PI)); });
    g.scale.setScalar(1);
  }
  celebrar() { return this.tween(900, (p) => { this.jugadorG.position.y = Math.abs(Math.sin(p * Math.PI * 3)) * 0.9; }); }

  // ---------- Bucle ----------
  frame() {
    const dt = Math.min(this.reloj.getDelta(), 0.05); this.t += dt; const t = this.t, ahora = performance.now();
    // tweens
    for (let i = this.tweens.length - 1; i >= 0; i--) {
      const tw = this.tweens[i]; const p = Math.min(1, (ahora - tw.t0) / tw.ms); tw.fn(p);
      if (p >= 1) { this.tweens.splice(i, 1); tw.res(); }
    }
    // cielo
    if (this.cieloDestino) { this.cieloColor.lerp(this.cieloDestino, 0.03); this.cielo.material.color.copy(this.cieloColor); this.scene.fog.color.copy(this.cieloColor).multiplyScalar(0.95).lerp(new THREE.Color(0xbfdcff), 0.5); }
    this.nubes.forEach((n, i) => { n.position.x += dt * (0.5 + (i % 3) * 0.3); if (n.position.x > 90) n.position.x = -90; });
    this.ventanas.forEach((v) => { v.position.y = v.userData.y0 + Math.sin(t * 0.7 + v.userData.fase) * 0.6; v.rotation.y += dt * 0.12; });
    const pp = this.polvo.geometry.attributes.position; for (let i = 0; i < pp.count; i++) { let y = pp.getY(i) + dt * 0.15; if (y > 7) y = 0; pp.setY(i, y); pp.setX(i, pp.getX(i) + Math.sin(t + i) * dt * 0.1); } pp.needsUpdate = true;
    // ráfagas de chispas
    for (let i = this.rafagas.length - 1; i >= 0; i--) {
      const r = this.rafagas[i]; r.vida += dt; const a = r.pts.geometry.attributes.position;
      for (let k = 0; k < r.vel.length; k++) { r.vel[k].y -= 9 * dt; a.setXYZ(k, a.getX(k) + r.vel[k].x * dt, Math.max(0.05, a.getY(k) + r.vel[k].y * dt), a.getZ(k) + r.vel[k].z * dt); }
      a.needsUpdate = true; r.pts.material.opacity = Math.max(0, 1 - r.vida / 1.1);
      if (r.vida > 1.1) { this.scene.remove(r.pts); r.pts.geometry.dispose(); r.pts.material.dispose(); this.rafagas.splice(i, 1); }
    }
    this.animarPersonajes(t);
    // cámara
    const sh = this.sacudida; this.sacudida = Math.max(0, this.sacudida - dt * 1.6);
    if (this.modo === 'titulo') {
      const a = t * 0.18; this.camera.position.set(Math.sin(a) * 9.5, 2.2 + Math.sin(t * 0.3) * 0.2, Math.cos(a) * 9.5); this.camera.lookAt(0, 1.25, 0);
    } else {
      this.camera.position.set(this.camBase.x + Math.sin(t * 0.25) * 0.35, this.camBase.y, this.camDist);
      this.camera.position.x += (Math.random() - 0.5) * sh * 0.7; this.camera.position.y += (Math.random() - 0.5) * sh * 0.7;
      this.camera.lookAt(this.camMira);
    }
    this.renderer.render(this.scene, this.camera);
  }

  animarPersonajes(t) {
    const J = this.modelos.jugador;
    if (J) {
      this.jugadorG.children.forEach((c) => { if (c === J) c.position.y = Math.sin(t * 2.2) * 0.07; });
      const cab = this.parte(J, 'cabeza'); if (cab) cab.position.y = cab.userData.base.y + Math.sin(t * 2.2 + 1) * 0.05;
      const bi = this.parte(J, 'brazo_i'), bd = this.parte(J, 'brazo_d');
      if (bi) bi.position.y = bi.userData.base.y + Math.sin(t * 2.4) * 0.04; if (bd) bd.position.y = bd.userData.base.y + Math.sin(t * 2.4 + 2) * 0.04;
    }
    const B = this.modelos[this.bossIdx]; if (!B || this.modo === 'titulo') return;
    const k = this.crecimiento; B.scale.setScalar(k);
    B.position.y = Math.sin(t * 1.6) * 0.1;
    const rot = (n, f) => { const p = this.parte(B, n); if (p) f(p); };
    switch (this.bossIdx) {
      case 0: rot('brazo_i', (p) => { p.rotation.x = Math.sin(t * 2) * 0.35; }); rot('brazo_d', (p) => { p.rotation.x = Math.sin(t * 2 + 3) * 0.35; }); rot('cabeza', (p) => { p.rotation.z = Math.sin(t * 1.3) * 0.25; }); break;
      case 1: ['cabeza1', 'cabeza2', 'cabeza3'].forEach((n, i) => rot(n, (p) => { p.position.y = p.userData.base.y + Math.sin(t * 2 + i * 2.1) * 0.18; })); break;
      case 2: rot('nucleo', (p) => p.scale.setScalar(1 + Math.sin(t * 4) * 0.12)); rot('burbuja', (p) => { p.scale.set(1 + Math.sin(t * 2.2) * 0.04, 1 + Math.cos(t * 2.2) * 0.04, 1); }); break;
      case 3: rot('gemelo_a', (p) => { p.rotation.z = t * 1.2; }); rot('gemelo_b', (p) => { p.rotation.z = -t * 1.2 + 0.26; }); break;
      case 4: rot('anillo', (p) => { p.rotation.z = t * 1.5; }); rot('nucleo', (p) => p.scale.setScalar(1 + Math.sin(t * 5) * 0.08)); break;
    }
  }
}
