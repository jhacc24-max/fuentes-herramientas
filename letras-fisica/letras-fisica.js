/*! letras-fisica.js · efectos de letras con física simulada · código propio, sin dependencias · MIT
   Uso rápido (navegador):
     import { montar } from './letras-fisica.js';
     montar(document.querySelector('h1'), { efecto: 'rebotar' });
   o en HTML:  <h1 data-lf="caer">BOUNCE</h1>  y  import './letras-fisica.js' (se arma solo al verse).
   Video y curvas: node exportar.mjs --efecto rebotar --texto BOUNCE --salida rebote.mp4 */
import { crearMundo, cuerpo, tabla, paso, centro, anguloDe, MATERIALES } from './motor.js';
import { EFECTOS, POR_ID } from './efectos.js';
import { componer, tomarCuadro, dibujar, fuenteCSS, FORMATOS, grafemas } from './dibujo.js';

export { EFECTOS, MATERIALES, FORMATOS, dibujar };

export const PREDETERMINADO = {
  texto: 'BOUNCE', efecto: 'rebotar', formato: '16:9', fps: 60,
  fuente: 'system-ui, sans-serif', peso: 800,
  retraso: null,      // s entre letras (null = el del efecto)
  recorrido: 1,       // 0,3–1,6: cuánto viajan, caen o se estiran
  peso_: 0.5,         // 0–1: más pesado = rebota menos, el aire lo frena menos
  suavizado: 0.5,     // 0–1: amortiguación del aire y de la blandura
  caricatura: 0,      // 0 realista · 1 dibujo animado (aplasta y estira, más rebote, más tiempo en el aire)
  material: null,     // null = el del efecto (madera, tenis, esponja, gelatina, goma, metal, cartón, globo)
  letras: null,       // índices de letras que se mueven; null = las del efecto
  escalaReal: 0.4,    // alto real de la letra en metros (fija la escala de la gravedad)
  semilla: 7,
};

function azar(s) {
  return () => { s |= 0; s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

function elegir(ef, op, L) {
  if (Array.isArray(op.letras) && op.letras.length) return new Set(op.letras);
  const n = L.length;
  if (ef.sel === 'redondas') {
    const r = L.filter(l => /^[OoQ0Óóòôöø]$/.test(l.ch)).map(l => l.i);
    return new Set(r.length ? r : [L[Math.floor(n / 2)].i]);
  }
  if (ef.sel === 'centro') {
    const a = Math.floor(n / 3), b = Math.max(a + 1, Math.ceil((2 * n) / 3));
    return new Set(L.slice(a, b).map(l => l.i));
  }
  return new Set(L.map(l => l.i));
}

/* Arma el mundo de un efecto. medidor: contexto 2D de canvas (navegador o @napi-rs/canvas). */
export function construir(opciones, medidor, cal = {}) {
  const op = { ...PREDETERMINADO, ...opciones };
  const ef = POR_ID[op.efecto];
  if (!ef) throw new Error('Efecto desconocido: ' + op.efecto);
  const [W, H] = op.ancho && op.alto ? [op.ancho, op.alto] : FORMATOS[op.formato] || FORMATOS['16:9'];
  const comp = componer(medidor, { ...op, tracking: op.tracking ?? ef.tracking, tamano: (op.tamano ?? 1) * (ef.tamano ?? 1) }, W, H);
  const L = comp.letras.map(l => ({ ...l }));
  if (!L.length) throw new Error('Texto vacío');
  const u = Math.max(...L.map(l => l.h));
  const car = Math.max(0, Math.min(1, op.caricatura));
  const pxm = u / op.escalaReal;
  const m = crearMundo({ pxm, sub: op.subpasos || 10, iter: 3, iterVel: ef.iterVel || 2 });
  m.g *= (ef.rigido ? 1 : 1 - 0.25 * car) * (ef.gEscala ?? 1);
  const sel = elegir(ef, op, L);
  const orden = L.filter(l => sel.has(l.i)).sort((a, b) => (ef.orden === 'derecha' ? b.hx - a.hx : a.i - b.i));
  L.forEach(l => { l.sel = sel.has(l.i); l.k = orden.indexOf(l); });
  const E = {
    m, W, H, u, L, op, ef, car, cal, C: [], pisos: {},
    rec: op.recorrido, rnd: azar(op.semilla), nSel: orden.length,
    retraso: op.retraso ?? ef.retraso ?? 0.1,
  };
  if (ef.preparar) ef.preparar(E);
  const peso = op.peso_ ?? 0.5, suav = op.suavizado ?? 0.5;
  const matBase = op.material || ef.mat;
  for (const l of L) {
    const o = (ef.letra && ef.letra(l, E, l.k)) || {};
    const mat = { ...MATERIALES[(l.sel ? (op.material || o.mat) : o.mat) || matBase] || MATERIALES.madera };
    if (l.sel || !o.mat) Object.assign(mat, ef.ajustes || {});
    Object.assign(mat, o.ajustes || {});
    // caricatura: más blando y más rebote · peso: menos rebote
    if (!ef.rigido) {
      if (mat.hz) mat.hz *= 1 - 0.3 * car;
      else mat.k = Math.max(Math.min(mat.k, 0.12), mat.k * (1 - 0.45 * car));

    }
    mat.e = Math.min(0.97, mat.e * (1 + (ef.rigido ? 0 : 0.18) * car) * (1.12 - 0.24 * peso));
    const masaFactor = ef.mismaMasa ? (u * u * 0.6) / (l.w * l.h) : 1;
    const c = cuerpo(m, {
      x: o.x ?? l.hx, y: o.y ?? l.hy, w: o.w ?? l.w, h: o.h ?? l.h, ang: o.ang || 0,
      forma: o.forma, r: o.r, lados: o.lados, mat, masaFactor,
      vx: o.vx, vy: o.vy, omega: o.omega, espera: o.espera, gs: o.gs, grupo: o.grupo ?? null, linea: l.linea,
      drag: (o.drag ?? 0.15) * (0.5 + suav) * (1.4 - 0.8 * peso), amortBlando: 6 * (0.5 + suav), sinChoque: o.sinChoque,
      glifo: { ch: l.ch, w: l.w, h: l.h },
    });
    if (o.gdy) l.oy += o.gdy;
    if (o.w || o.h) c.ficha = true;
    E.C.push(c);
  }
  if (ef.pisos !== false) {
    const vistas = new Set();
    for (const l of L) {
      if (vistas.has(l.linea)) continue;
      vistas.add(l.linea);
      tabla(m, { ax: -4 * W, ay: l.base, bx: 4 * W, by: l.base, linea: l.linea, grosor: u * 2, tipo: 'piso' });
      E.pisos[l.linea] = l.base;
    }
  }
  if (ef.armar) ef.armar(E);
  E.glifos = L.map(l => ({ ch: l.ch, ox: l.ox, oy: l.oy, w: l.w, h: l.h }));
  E.css = fuenteCSS(op, comp.tam);
  E.duracion = op.duracion || ef.dur(E);
  E.caricatura = car;
  return E;
}

function finales(E) {
  return E.C.map(c => { const k = centro(c); return { x: k.x, y: k.y, ang: anguloDe(c) }; });
}

function correr(E, guardar) {
  const fps = E.op.fps || 60, n = Math.round(E.duracion * fps), cuadros = [];
  for (let i = 0; i < n; i++) {
    if (guardar) cuadros.push(tomarCuadro(E.m, E));
    paso(E.m, 1 / fps);
  }
  if (guardar) cuadros.push(tomarCuadro(E.m, E));
  return cuadros;
}

/* Simula el efecto completo y devuelve los cuadros (sirven para dibujar, exportar video o curvas). */
export function simular(opciones, medidor) {
  const ef = POR_ID[(opciones.efecto || PREDETERMINADO.efecto)];
  const cal = {};
  if (ef.calibrar) {
    // tiro de ajuste: se corre la escena, se mide dónde quedó cada letra y se corrige el impulso inicial
    for (let pasada = 0; pasada < 6; pasada++) {
      const E = construir(opciones, medidor, cal);
      correr(E, false);
      const f = finales(E);
      E.L.forEach((l, i) => { if (l.sel) ef.medir(E, l, f[i]); });
    }
  }
  const E = construir(opciones, medidor, cal);
  if (ef.glifoDerecho) {
    // el glifo se dibuja con el giro justo para terminar derecho (no cambia la física)
    const E2 = construir(opciones, medidor, cal);
    correr(E2, false);
    const f = finales(E2);
    E.C.forEach((c, i) => {
      let a = f[i].ang % (Math.PI * 2); if (a > Math.PI) a -= Math.PI * 2; if (a < -Math.PI) a += Math.PI * 2;
      if (Math.abs(a) < 0.6 || ef.glifoLibre) c.anguloGlifo = -a;
    });
  }
  const cuadros = correr(E, true);
  const fin = finales(E);
  return {
    cuadros, glifos: E.glifos, css: E.css, ancho: E.W, alto: E.H, fps: E.op.fps || 60,
    efecto: ef.id, tipo: ef.tipo, objetos: ef.objetos ?? false,
    informe: E.L.map((l, i) => ({ ch: l.ch, sel: l.sel, dx: fin[i].x - l.hx, dy: fin[i].y - l.hy, ang: fin[i].ang + E.C[i].anguloGlifo, vivo: E.C[i].vivo })),
    u: E.u,
  };
}

/* Curvas: transformación afín de cada letra por cuadro, para usar en otros programas. */
export function curvas(res) {
  return {
    version: 1, fps: res.fps, ancho: res.ancho, alto: res.alto, efecto: res.efecto, fuente: res.css,
    letras: res.glifos,
    nota: 'Cada cuadro: por letra [a, b, c, d, x, y, opacidad, oscuro]. Punto del glifo q → (x + a·qx + b·qy, y + c·qx + d·qy); el glifo se dibuja en (ox, oy). null = la letra ya no está.',
    cuadros: res.cuadros.map(c => c.L.map(t => (t ? t.map(v => Math.round(v * 1000) / 1000) : null))),
  };
}

/* ---------- navegador ---------- */

export function dibujarCuadro(ctx, res, i, est = {}) {
  const c = res.cuadros[Math.max(0, Math.min(res.cuadros.length - 1, i))];
  dibujar(ctx, c, res.glifos, { fondo: est.fondo || '#ff2a1a', tinta: est.tinta || '#111', fuenteCSS: res.css, objetos: est.objetos ?? res.objetos, sombra: est.sombra }, res.ancho, res.alto);
}

/* Reproduce en un canvas. Devuelve { parar, ir(segundos) }. */
export function reproducir(canvas, res, est = {}) {
  canvas.width = res.ancho; canvas.height = res.alto;
  const ctx = canvas.getContext('2d');
  let t0 = null, id = 0, vivo = true;
  const bucle = est.bucle ?? true, pausa = est.pausaFinal ?? 0.8;
  const dur = res.cuadros.length / res.fps;
  const f = ts => {
    if (!vivo) return;
    if (t0 === null) t0 = ts;
    let t = (ts - t0) / 1000;
    if (bucle && t > dur + pausa) { t0 = ts; t = 0; }
    dibujarCuadro(ctx, res, Math.floor(t * res.fps), est);
    if (bucle || t < dur) id = requestAnimationFrame(f);
  };
  id = requestAnimationFrame(f);
  return { parar() { vivo = false; cancelAnimationFrame(id); }, canvas };
}

/* Monta el efecto sobre un elemento con texto: guarda el texto accesible y dibuja encima en un canvas. */
export function montar(el, opciones = {}) {
  const texto = opciones.texto || el.textContent.trim();
  const cs = getComputedStyle(el);
  const r = el.getBoundingClientRect();
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const W = Math.round(r.width * dpr), H = Math.round(Math.max(r.height * 2.2, r.width * 0.45) * dpr);
  const cv = document.createElement('canvas');
  cv.setAttribute('aria-hidden', 'true');
  cv.style.cssText = 'display:block;width:100%;height:auto';
  const medidor = cv.getContext('2d');
  const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const res = simular({ ...opciones, texto, ancho: W, alto: H, fuente: opciones.fuente || cs.fontFamily, peso: opciones.peso || cs.fontWeight || 800, margenAncho: 0.92 }, medidor);
  el.setAttribute('aria-label', texto);
  el.textContent = '';
  el.appendChild(cv);
  const est = { fondo: opciones.fondo || 'transparent', tinta: opciones.tinta || cs.color, bucle: opciones.bucle ?? false, objetos: opciones.objetos };
  if (reducido) { cv.width = W; cv.height = H; dibujarCuadro(cv.getContext('2d'), res, res.cuadros.length - 1, est); return null; }
  return reproducir(cv, res, est);
}

if (typeof document !== 'undefined' && typeof window !== 'undefined') {
  const iniciar = raiz => {
    const els = (raiz || document).querySelectorAll('[data-lf]:not([data-lf-listo])');
    if (!els.length) return;
    const io = new IntersectionObserver(ents => {
      for (const e of ents) {
        if (!e.isIntersecting) continue;
        io.unobserve(e.target);
        const d = e.target.dataset;
        e.target.setAttribute('data-lf-listo', '');
        montar(e.target, { efecto: d.lf, caricatura: +(d.lfCaricatura || 0), recorrido: +(d.lfRecorrido || 1), bucle: d.lfBucle === '1' });
      }
    }, { threshold: 0.3 });
    els.forEach(el => io.observe(el));
  };
  const listo = () => (document.fonts ? document.fonts.ready.then(() => iniciar()) : iniciar());
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', listo); else listo();
  window.LF = { montar, simular, reproducir, iniciar, EFECTOS };
}
