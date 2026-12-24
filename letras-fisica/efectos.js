/*! efectos.js · letras-fisica · 21 efectos con física simulada · MIT
   Cada efecto arma una escena física real (gravedad, masa, rebote, roce, resortes, cuerdas)
   y deja que el motor la resuelva. Nada se anima "a ojo": solo se eligen el punto de partida
   y los objetos que empujan, aprietan o sostienen las letras. */
import { particula, cuerda, cadena, tabla, resorte, centro, anguloDe, darVelocidad } from './motor.js';

const TAU = Math.PI * 2;
const suave = x => (x <= 0 ? 0 : x >= 1 ? 1 : (1 - Math.cos(Math.PI * x)) / 2);
const REDONDAS = /^[OoQ0Óóòôöø°@]$/;

/* ayudas */
function izq(E) { return Math.min(...E.L.map(l => l.hx - l.w / 2)); }
function der(E) { return Math.max(...E.L.map(l => l.hx + l.w / 2)); }
function arriba(E) { return Math.min(...E.L.map(l => l.hy - l.h / 2)); }
function extremos(c, arriba) {
  const ys = c.q.map(q => q.y), lim = arriba ? Math.min(...ys) : Math.max(...ys);
  const idx = c.q.map((q, i) => i).filter(i => Math.abs(c.q[i].y - lim) < 1e-6);
  if (idx.length < 2) return idx.map(i => c.pts[i]);
  idx.sort((a, b) => c.q[a].x - c.q[b].x);
  return [c.pts[idx[0]], c.pts[idx[idx.length - 1]]];
}
const esquinasArriba = c => extremos(c, true);
const esquinasAbajo = c => extremos(c, false);
// todos los puntos de la mitad de arriba / abajo (para empujar o fijar)
const mitadArriba = c => c.pts.filter((p, i) => c.q[i].y < 0);
const mitadAbajo = c => c.pts.filter((p, i) => c.q[i].y > 0);
function rotarAlrededor(px, py, ax, ay, a) {
  const co = Math.cos(a), si = Math.sin(a), dx = px - ax, dy = py - ay;
  return { x: ax + dx * co - dy * si, y: ay + dx * si + dy * co };
}

export const EFECTOS = [
  {
    id: 'caer', nombre: 'Caer', tipo: 'entrada', mat: 'madera', retraso: 0.09,
    desc: 'Las letras caen desde arriba, golpean el piso, rebotan un poco y se asientan.',
    dur: E => 0.3 + E.retraso * E.nSel + 2.2,
    letra(l, E, k) {
      if (k < 0) return {};
      return { y: l.hy - E.rec * (l.hy + l.h * 0.9), espera: 0.25 + k * E.retraso };
    },
  },
  {
    id: 'rebotar', nombre: 'Rebotar', tipo: 'acento', mat: 'tenis', sel: 'redondas', retraso: 0.18,
    desc: 'La letra elegida cae como una pelota y rebota cada vez más bajo hasta quedarse quieta.',
    dur: E => 0.3 + E.retraso * E.nSel + 3.6 + 1.6 * E.car,
    letra(l, E, k) {
      if (k < 0) return { mat: 'madera' };
      const r = REDONDAS.test(l.ch);
      return { forma: r ? 'rueda' : 'caja', r: (l.w + l.h) / 4, lados: 24, y: l.hy - E.rec * 2.4 * E.u, espera: 0.25 + k * E.retraso };
    },
  },
  {
    id: 'apretar', nombre: 'Apretar', tipo: 'acento', mat: 'esponja', sel: 'centro', objetos: true, retraso: 0, tracking: 0.07,
    desc: 'Un dedo aprieta las letras elegidas como una esponja: se aplastan, se ensanchan y vuelven.',
    dur: () => 2.8,
    letra(l, E, k) { return k < 0 ? { mat: 'esponja' } : {}; },
    armar(E) {
      // la mano impone la deformación (como al apretar una esponja); la masa y la elasticidad responden solas:
      // al soltar, la esponja vuelve, se pasa un poco y tiembla
      const S = E.L.filter(l => l.sel), Cs = S.map(l => E.C[l.i]);
      const x0 = Math.min(...S.map(l => l.hx - l.w / 2)), x1 = Math.max(...S.map(l => l.hx + l.w / 2));
      const top = Math.min(...S.map(l => l.hy - l.h / 2)), yAlto = top - E.u * 0.9;
      const t0 = 0.35, tb = 0.3, th = 0.45, ts = 0.06;
      const env = t => t < t0 ? 0 : t < t0 + tb ? suave((t - t0) / tb) : t < t0 + tb + th ? 1 : 1 - Math.min(1, (t - t0 - tb - th) / ts);
      const prof = Math.min(0.6, 0.38 * E.rec * (1 + 0.3 * E.car));
      const dedo = tabla(E.m, { ax: x1, ay: yAlto, bx: x0, by: yAlto, tipo: 'dedo', dibujo: 'dedo', visible: true, soloDibujo: true });
      E.m.ganchos.push((m) => {
        const k = env(m.t);
        for (const c of Cs) { c.sy = 1 - prof * k; c.sx = 1 + prof * 0.25 * k; }
        let y = 1e9;
        for (const c of Cs) for (const p of mitadArriba(c)) y = Math.min(y, p.y);
        const t = m.t, baja = t < t0 ? 0 : t < t0 + tb + th ? Math.min(1, (t - t0) / 0.12) : 1 - Math.min(1, (t - t0 - tb - th) / 0.15);
        dedo.ay = dedo.by = yAlto + (y - yAlto) * baja;
      });
    },
  },
  {
    id: 'deslizar', nombre: 'Deslizar', tipo: 'entrada', mat: 'madera', rigido: true, ajustes: { mu: 0.12 }, retraso: 0.22, calibrar: true,
    desc: 'Entran resbalando por el piso desde la izquierda; el roce las frena justo en su sitio y las altas se mecen al parar.',
    dur: E => 0.3 + E.retraso * E.nSel + 2.6,
    orden: 'derecha',
    letra(l, E, k) {
      if (k < 0) return {};
      // roce bajo (piso encerado) y más bajo aún para letras angostas, para que no se vuelquen al frenar
      const mu = Math.min(0.12, 0.55 * l.w / l.h);
      const x0 = -E.u * 0.7 - k * E.u * 1.3 - l.w / 2;
      const D = l.hx - x0;
      const v = Math.sqrt(2 * mu * E.m.g * D) * (E.cal[l.i] ?? 1);
      return { x: x0, vx: v, espera: 0.25 + k * E.retraso, ajustes: { mu } };
    },
    medir(E, l, f) {
      const x0 = -E.u * 0.7 - l.k * E.u * 1.3 - l.w / 2;
      const real = f.x - x0, meta = l.hx - x0;
      if (real > 1) E.cal[l.i] = Math.min(2, Math.max(0.5, (E.cal[l.i] ?? 1) * Math.sqrt(meta / real)));
    },
  },
  {
    id: 'rodar', nombre: 'Rodar', tipo: 'entrada', mat: 'goma', ajustes: { hz: 0, k: 1, beta: 0, mu: 1.2, e: 0.12 }, retraso: 0.3, calibrar: true, glifoDerecho: true, glifoLibre: true,
    desc: 'Cada letra entra rodando como una rueda desde la derecha y se detiene derecha en su lugar.',
    dur: E => 0.3 + E.retraso * E.nSel + 2.8,
    letra(l, E, k) {
      if (k < 0) return {};
      const r = l.h / 2, x0 = E.W + r * 1.3, D = x0 - l.hx, drag = 1.3;
      const v = -D * drag * (E.cal[l.i] ?? 1);
      return { forma: 'rueda', r, lados: 28, x: x0, vx: v, omega: v / r, drag, grupo: 'rueda', espera: 0.25 + k * E.retraso };
    },
    medir(E, l, f) {
      const r = l.h / 2, x0 = E.W + r * 1.3, real = x0 - f.x, meta = x0 - l.hx;
      if (real > 1) E.cal[l.i] = (E.cal[l.i] ?? 1) * Math.pow(meta / real, 0.75);
    },
  },
  {
    id: 'lanzar', nombre: 'Lanzar', tipo: 'entrada', mat: 'madera', rigido: true, ajustes: { e: 0.15, mu: 0.2 }, retraso: 0.14, calibrar: true, glifoDerecho: true,
    desc: 'Las letras vuelan en arco desde abajo a la izquierda, giran en el aire y caen en su sitio.',
    dur: E => 0.3 + E.retraso * E.nSel + 2.4,
    orden: 'derecha',
    letra(l, E, k) {
      if (k < 0) return {};
      // tiro parabólico exacto: sale de abajo, sube hasta un poco sobre la palabra y cae en su sitio
      const g = E.m.g, px = l.hx - Math.min(E.W * 0.05, E.u * 0.9), py = E.H + l.h;
      const apice = arriba(E) - E.H * 0.12 * E.rec;
      const vy = -Math.sqrt(2 * g * (py - apice)), T = -vy / g + Math.sqrt(2 * (l.hy - apice) / g);
      l._T = T;
      const c = E.cal[l.i] || { vx: 0, w: 0 };
      return { x: px, y: py, vx: (l.hx - px) / T + c.vx, vy, omega: c.w, ang: (E.rnd() - 0.5) * 0.1, drag: 0, grupo: 'vuelo', espera: 0.25 + k * E.retraso };
    },
    medir(E, l, f) {
      const c = E.cal[l.i] || { vx: 0, w: 0 };
      const lim = E.u * 1.5 / l._T;
      c.vx = Math.max(-lim, Math.min(lim, c.vx + ((l.hx - f.x) / l._T) * 0.7));
      let a = f.ang % TAU; if (a > Math.PI) a -= TAU; if (a < -Math.PI) a += TAU;
      c.w = Math.max(-4, Math.min(4, c.w - (a / l._T) * 0.7));
      E.cal[l.i] = c;
    },
  },
  {
    id: 'columpio', nombre: 'Columpiarse', tipo: 'entrada', mat: 'carton', pisos: false, objetos: true, retraso: 0.1,
    desc: 'Cada letra cuelga de dos hilos, se suelta inclinada y se columpia hasta quedar quieta.',
    dur: E => 0.3 + E.retraso * E.nSel + 5 + 1.5 * E.car,
    letra(l, E, k) {
      const L = E.u * 1.1, ax = l.hx, ay = l.hy - l.h / 2 - L;
      l._ancla = { x: ax, y: ay };
      if (k < 0) return {};
      const th = (0.34 + 0.08 * E.rnd()) * E.rec;
      const p = rotarAlrededor(l.hx, l.hy, ax, ay, th);
      return { x: p.x, y: p.y, ang: th, espera: 0.25 + k * E.retraso, drag: 0.7 * (1 - 0.2 * E.car), grupo: 'colgada' };
    },
    armar(E) {
      E.L.forEach((l, i) => {
        const c = E.C[i], A = particula(E.m, l._ancla.x, l._ancla.y, 0);
        const arr = esquinasArriba(c);
        // largos medidos en la pose de reposo (casa), no en la inclinada
        for (const p of arr) {
          const q = c.q[c.pts.indexOf(p)];
          cuerda(E.m, A, p, { largo: Math.hypot(l.hx + q.x - A.x, l.hy + q.y - A.y), grosor: E.u * 0.018 });
        }
      });
    },
  },
  {
    id: 'liga', nombre: 'Estirar como liga', tipo: 'entrada', mat: 'goma', pisos: false, objetos: true, retraso: 0.08,
    desc: 'Cuelgan de una liga elástica: bajan estiradas, rebotan hacia arriba y se calman en su sitio.',
    dur: E => 0.3 + E.retraso * E.nSel + 4.2 + 1.8 * E.car,
    letra(l, E, k) {
      if (k < 0) return { grupo: 'colgada' };
      return { y: l.hy + E.rec * 1.1 * E.u, ang: (E.rnd() - 0.5) * 0.2, espera: 0.25 + k * E.retraso, drag: 1.7 * (1 - 0.3 * E.car), grupo: 'colgada' };
    },
    armar(E) {
      const f = 1.25 * (1 - 0.3 * E.car);
      E.L.forEach((l, i) => {
        const c = E.C[i], Lb = E.u * 1.0, A = particula(E.m, l.hx, l.hy - l.h / 2 - Lb, 0);
        const ks = (c.masa * (TAU * f) ** 2) / 2;
        for (const p of esquinasArriba(c)) {
          const q = c.q[c.pts.indexOf(p)];
          const Lh = Math.hypot(l.hx + q.x - A.x, l.hy + q.y - A.y), cos = (l.hy + q.y - A.y) / Lh;
          const estira = (c.masa * E.m.g / 2) / (ks * cos);
          cuerda(E.m, A, p, { tipo: 'liga', largo: Lh - estira, alpha: 1 / ks, grosor: E.u * 0.05, dibujo: 'liga' });
        }
      });
    },
  },
  {
    id: 'derramar', nombre: 'Derramar', tipo: 'salida', mat: 'madera', ajustes: { mu: 0.36 }, pisos: false, objetos: true, retraso: 0,
    desc: 'La tabla donde están las letras se inclina; cuando vence el roce, resbalan y caen por el borde.',
    dur: () => 4.4,
    armar(E) {
      const xL = izq(E) - E.u * 0.3, xR = der(E) + E.u * 0.25, y = E.L[0].base;
      const Lb = xR - xL, max = 0.62 * E.rec, t0 = 0.5;
      tabla(E.m, { ax: xL, ay: y, bx: xR, by: y, grosor: E.u * 0.35, tipo: 'tabla', visible: true,
        mover: t => { const a = max * suave((t - t0) / 1.7); return { ax: xR - Lb * Math.cos(a), ay: y - Lb * Math.sin(a), bx: xR, by: y }; } });
    },
  },
  {
    id: 'globo', nombre: 'Globo', tipo: 'entrada', mat: 'globo', pisos: false, objetos: true, retraso: 0.12,
    desc: 'Letras de globo con helio: suben desde el nudo, tensan el hilo y se mecen con la brisa.',
    dur: E => 0.3 + E.retraso * E.nSel + 4.5,
    letra(l, E, k) {
      const Ls = E.u * 0.95 * E.rec;
      l._nudo = { x: l.hx, y: l.hy + l.h / 2 + Ls };
      if (k < 0) return { gs: -0.25, drag: 1.6 };
      return { y: l._nudo.y - l.h * 0.52, gs: -0.25, drag: 1.6, espera: 0.25 + k * E.retraso };
    },
    armar(E) {
      E.L.forEach((l, i) => {
        const c = E.C[i], N = particula(E.m, l._nudo.x, l._nudo.y, 0);
        for (const p of esquinasAbajo(c)) {
          const q = c.q[c.pts.indexOf(p)];
          cuerda(E.m, N, p, { largo: Math.hypot(l.hx + q.x - N.x, l.hy + q.y - N.y), grosor: E.u * 0.012 });
        }
      });
      E.m.fuerzas.push((m) => {
        for (const c of E.C) {
          const k = centro(c), b = 0.06 * m.g * (1 - suave((m.t - E.duracion + 2.4) / 1.2)) * (Math.sin(m.t * 1.3 + k.x * 0.004) + 0.5 * Math.sin(m.t * 2.9 + 1.7));
          for (const p of c.pts) p.fx += b * c.masa / c.pts.length;
        }
      });
    },
  },
  {
    id: 'reventar', nombre: 'Inflar y reventar', tipo: 'salida', mat: 'globo', ajustes: { hz: 6, beta: 0.55 }, retraso: 0.16,
    desc: 'Cada letra se infla como globo, tiembla por la presión y revienta en pedazos que caen.',
    dur: E => 0.3 + E.retraso * E.nSel + 2.9,
    armar(E) {
      const m = E.m;
      E.L.forEach((l, i) => {
        if (!l.sel) return;
        const c = E.C[i], t0 = 0.3 + l.k * E.retraso, tp = t0 + 1.05 + E.rnd() * 0.12;
        const semilla = E.rnd() * 1000;
        m.ganchos.push((mm) => {
          if (!c.vivo || mm.t < t0) return;
          const p = Math.min(1, (mm.t - t0) / (tp - t0));
          c.escala = 1 + 0.3 * E.rec * suave(p) + 0.012 * p * Math.sin(mm.t * 70);
          if (mm.t >= tp) {
            c.vivo = false;
            const k = centro(c), v = mm.pxm * (3 + 2 * E.car);
            let rr = semilla;
            const r = () => ((rr = (rr * 9301 + 49297) % 233280) / 233280);
            for (let j = 0; j < 22; j++) {
              const a = r() * TAU, d = r();
              mm.trozos.push({ x: k.x + Math.cos(a) * l.w * 0.5 * d, y: k.y + Math.sin(a) * l.h * 0.5 * d,
                vx: Math.cos(a) * v * (0.5 + r()), vy: Math.sin(a) * v * (0.5 + r()) - v * 0.3,
                ang: r() * TAU, va: (r() - 0.5) * 30, s: E.u * (0.04 + 0.06 * r()), vida: 0.8 + r() * 0.6 });
            }
            mm.anillos.push({ x: k.x, y: k.y, r: Math.max(l.w, l.h) * 0.75, t0: mm.t, dur: 0.22 });
          }
        });
      });
    },
  },
  {
    id: 'gelatina', nombre: 'Gelatina', tipo: 'acento', mat: 'gelatina', retraso: 0.07,
    desc: 'Un golpe en la mesa recorre la palabra: cada letra salta un poco y tiembla como gelatina.',
    dur: E => 0.4 + E.retraso * E.nSel + 2.4,
    armar(E) {
      E.L.forEach((l, i) => {
        if (!l.sel) return;
        const c = E.C[i], t = 0.35 + l.k * E.retraso;
        let hecho = false;
        E.m.ganchos.push((m) => {
          if (hecho || m.t < t) return;
          hecho = true;
          const v = m.pxm * 0.9 * E.rec;
          for (const p of mitadAbajo(c)) p.vy -= v * 0.7;
          for (const p of mitadArriba(c)) { p.vy -= v * 0.45; p.vx += v * 0.22; }
        });
      });
    },
  },
  {
    id: 'apilar', nombre: 'Apilar y derrumbar', tipo: 'salida', mat: 'madera', ajustes: { mu: 0.6, e: 0.12 }, retraso: 0.42, tamano: 0.62,
    desc: 'Caen una sobre otra formando una torre en el centro; un empujón arriba y la torre se derrumba.',
    dur: E => 0.3 + E.retraso * E.nSel + 3.4,
    letra(l, E, k) {
      if (k < 0) return {};
      const ancho = Math.max(...E.L.map(x => x.w));
      const x = E.W / 2 + (k % 2 ? 0.52 : -0.52) * ancho + (E.rnd() - 0.5) * ancho * 0.12;
      return { x, y: -l.h * 0.7 - k * E.u * 1.15, espera: 0.25 + k * E.retraso };
    },
    armar(E) {
      const t = 0.3 + E.retraso * E.nSel + 0.7;
      let hecho = false;
      E.m.ganchos.push((m) => {
        if (hecho || m.t < t) return;
        hecho = true;
        let alto = null, y = 1e9;
        for (const c of E.C) { const k = centro(c); if (k.y < y) { y = k.y; alto = c; } }
        if (alto) for (const p of alto.pts) p.vx += m.pxm * 1.6 * E.rec;
      });
    },
  },
  {
    id: 'doblar', nombre: 'Doblar papel', tipo: 'entrada', mat: 'carton', pisos: true, retraso: 0.08,
    desc: 'Letras de cartón echadas hacia atrás que se levantan desde su bisagra, pasan un poco y se acomodan.',
    dur: E => 0.3 + E.retraso * E.nSel + 2.2,
    letra(l, E, k) { return { espera: 1e9, sinChoque: true }; },
    armar(E) {
      const fn = 1.7 * (1 - 0.35 * E.car), z = 0.2 * (1 - 0.5 * E.car);
      E.L.forEach((l, i) => {
        const c = E.C[i];
        const H = l.h / E.m.pxm, I = H * H / 3, w0 = TAU * fn;
        const g = E.m.g / E.m.pxm, kh = I * w0 * w0 + g * H / 2, ch = 2 * z * I * w0;
        let th = l.sel ? 1.53 : 0, om = 0;
        const t0 = 0.25 + Math.max(0, l.k) * E.retraso;
        c.render = { sy: Math.cos(th), oscuro: l.sel ? 0.6 : 0, siempre: true };
        E.m.ganchos.push((m, h) => {
          if (l.sel && m.t >= t0) {
            const a = (-kh * th - ch * om + g * (H / 2) * Math.sin(th)) / I;
            om += a * h; th += om * h;
            if (th > 1.55) { th = 1.55; om = Math.min(0, om); }
          }
          c.render.sy = Math.max(0.015, Math.cos(th));
          c.render.sx = th < 0 ? 1 + 0.12 * Math.sin(-th) : 1;
          c.render.oscuro = Math.max(0, Math.sin(th)) * 0.6;
        });
      });
    },
  },
  {
    id: 'iman', nombre: 'Imán', tipo: 'entrada', mat: 'madera', ajustes: { e: 0.3 }, pisos: false, gEscala: 0, retraso: 0.03,
    desc: 'Vista desde arriba: las letras sueltas sobre la mesa son atraídas por imanes, se alinean y se pegan de golpe.',
    dur: E => 0.3 + E.retraso * E.nSel + 3.2,
    letra(l, E, k) {
      if (k < 0) return {};
      // posición de partida al azar, sin encimarse
      let x, y, ok = false;
      const banda = E.u * 1.05;
      for (let t = 0; t < 80 && !ok; t++) {
        x = E.W * (0.06 + 0.88 * E.rnd());
        y = E.rnd() < 0.5 ? E.H * 0.06 + E.rnd() * Math.max(1, l.hy - banda - E.H * 0.06) : l.hy + banda + E.rnd() * Math.max(1, E.H * 0.94 - l.hy - banda);
        ok = !(E._ocupado || []).some(o => Math.abs(o.x - x) < E.u * 0.95 && Math.abs(o.y - y) < E.u * 1.1);
      }
      (E._ocupado = E._ocupado || []).push({ x, y });
      const x2 = l.hx + (x - l.hx) * E.rec, y2 = l.hy + (y - l.hy) * E.rec;
      return { x: x2, y: y2, ang: (E.rnd() - 0.5) * 2.2 * E.rec, drag: 2.4, espera: 0.25 + k * E.retraso, grupo: 'iman' };
    },
    armar(E) {
      const g0 = 9.81 * E.m.pxm, R0 = 0.35 * E.W;
      E.L.forEach((l, i) => {
        if (!l.sel) return;
        const c = E.C[i];
        let pegado = false;
        E.m.fuerzas.push((m) => {
          if (!c.liberado || pegado) return;
          const k = centro(c), dx = l.hx - k.x, dy = l.hy - k.y, r = Math.hypot(dx, dy) || 1e-6;
          if (r < E.u * 0.06) {
            // se pega: el imán la sujeta en su sitio
            pegado = true;
            c.pts.forEach((p, j) => resorte(m, p, l.hx + c.q[j].x, l.hy + c.q[j].y, 1e-6));
            return;
          }
          // atracción que crece al acercarse (1/r²), con tope
          const a = Math.min(1.2 * g0 * (R0 / Math.max(r, E.u * 0.25)) ** 2, 9 * g0);
          // el campo también la gira hacia su posición (par proporcional al ángulo)
          const th = anguloDe(c), al = -60 * Math.sin(th) * Math.min(3, (E.u / Math.max(r, E.u)) ** 1);
          const mp = c.masa / c.pts.length;
          for (const p of c.pts) {
            const rx = p.x - k.x, ry = p.y - k.y;
            p.fx += mp * (a * dx / r - al * ry);
            p.fy += mp * (a * dy / r + al * rx);
          }
        });
      });
    },
  },
  {
    id: 'sacudir', nombre: 'Sacudir', tipo: 'acento', mat: 'madera', rigido: true, tracking: 0.12, ajustes: { e: 0.45 }, pisos: false, objetos: true, retraso: 0,
    desc: 'Las letras están en una caja de imprenta con separadores; la caja se sacude y ellas saltan y traquetean.',
    dur: () => 2.8,
    armar(E) {
      const A = 0.055 * E.u * E.rec, Ay = 0.05 * E.u * E.rec, t0 = 0.35;
      const env = t => t < t0 ? 0 : t < t0 + 0.25 ? suave((t - t0) / 0.25) : t < t0 + 1.25 ? 1 : 1 - suave((t - t0 - 1.25) / 0.5);
      const ox = t => A * Math.sin(TAU * 7.5 * t) * env(t), oy = t => Ay * Math.sin(TAU * 9.2 * t + 1) * env(t);
      const linea = new Map();
      for (const l of E.L) { if (!linea.has(l.linea)) linea.set(l.linea, []); linea.get(l.linea).push(l); }
      for (const [li, ls] of linea) {
        const y = ls[0].base, x0 = Math.min(...ls.map(l => l.hx - l.w / 2)) - E.u * 0.06, x1 = Math.max(...ls.map(l => l.hx + l.w / 2)) + E.u * 0.06;
        E.pisos[li] = y;
        const mk = (ax, ay, bx, by, vis) => tabla(E.m, { ax, ay, bx, by, grosor: E.u * 0.3, linea: li, visible: vis, tipo: 'bandeja',
          mover: t => ({ ax: ax + ox(t), ay: ay + oy(t), bx: bx + ox(t), by: by + oy(t) }) });
        mk(x0, y, x1, y, true);
        const alto = E.u * 0.5;
        mk(x0, y - alto * 1.4, x0, y, true); // pared izquierda (mira a la derecha)
        mk(x1, y, x1, y - alto * 1.4, true);
        mk(x0, y - E.u * 3, x0, y - alto * 1.3, false); // tapa alta invisible para que no salten fuera
        mk(x1, y - alto * 1.3, x1, y - E.u * 3, false);
        ls.sort((a, b) => a.hx - b.hx);
        for (let j = 0; j < ls.length - 1; j++) {
          const xm = (ls[j].hx + ls[j].w / 2 + ls[j + 1].hx - ls[j + 1].w / 2) / 2;
          mk(xm, y, xm, y - alto, true);       // cara izquierda
          mk(xm, y - alto, xm, y, false);      // cara derecha
        }
      }
    },
  },
  {
    id: 'domino', nombre: 'Dominó', tipo: 'salida', mat: 'madera', ajustes: { mu: 0.35, e: 0.3 }, tracking: 0.1, retraso: 0, objetos: true,
    desc: 'Cada letra va sobre una ficha delgada de pie; un empujón a la primera y caen en cadena.',
    letra(l) { return { w: Math.min(l.w, l.h * 0.22), h: l.h * 1.7, y: l.hy - l.h * 0.35, gdy: l.h * 0.35 }; },
    dur: E => 1 + E.L.length * 0.32 + 1.2,
    armar(E) {
      const prim = E.C[0], l0 = E.L[0];
      let hecho = false;
      E.m.ganchos.push((m) => {
        if (hecho || m.t < 0.4) return;
        hecho = true;
        // empujón justo para pasar el punto de vuelco, girando sobre la esquina de abajo a la derecha
        const cw = Math.min(l0.w, l0.h * 0.22), ch = l0.h * 1.7, g = m.g, r = Math.hypot(cw, ch) / 2, dh = r - ch / 2;
        const w = 1.6 * E.rec * Math.sqrt((2 * g * dh) / ((cw * cw + ch * ch) / 3));
        const piv = esquinasAbajo(prim)[1];
        const px = piv.x, py = piv.y;
        for (const p of prim.pts) { p.vx = -w * (p.y - py); p.vy = w * (p.x - px); }
      });
    },
  },
  {
    id: 'newton', nombre: 'Péndulo de Newton', tipo: 'bucle', mat: 'metal', ajustes: { e: 0.97, mu: 0.05 }, pisos: false, objetos: true, tracking: 0, retraso: 0,
    iterVel: 8, mismaMasa: true,
    desc: 'Letras colgadas que se tocan: suelta la primera, el golpe viaja por todas y sale la última.',
    dur: () => 6,
    preparar(E) {
      // juntar las letras de cada línea hasta que se toquen
      const ls = E.L.filter(l => l.linea === 0);
      const total = ls.reduce((s, l) => s + l.w, 0) + (ls.length - 1) * 0.6;
      let x = (E.W - total) / 2;
      for (const l of ls) { l.hx = x + l.w / 2; x += l.w + 0.6; }
    },
    letra(l, E) {
      const L = E.u * 1.4;
      l._ancla = { x: l.hx, y: l.hy - l.h / 2 - L };
      if (l.i !== 0) return { drag: 0.02 };
      const th = 0.55 * E.rec, p = rotarAlrededor(l.hx, l.hy, l._ancla.x, l._ancla.y, th);
      return { x: p.x, y: p.y, ang: th, espera: 0.4, drag: 0.02 };
    },
    armar(E) {
      E.L.forEach((l, i) => {
        const c = E.C[i], A = particula(E.m, l._ancla.x, l._ancla.y, 0);
        for (const p of esquinasArriba(c)) {
          const q = c.q[c.pts.indexOf(p)];
          cuerda(E.m, A, p, { largo: Math.hypot(l.hx + q.x - A.x, l.hy + q.y - A.y), grosor: E.u * 0.015 });
        }
      });
    },
  },
  {
    id: 'trampolin', nombre: 'Trampolín', tipo: 'entrada', mat: 'carton', ajustes: { e: 0.1 }, pisos: false, objetos: true, retraso: 0.03, rigido: true, tamano: 0.78, tracking: 0.12,
    desc: 'Caen sobre una lona elástica que se hunde, las lanza de nuevo y termina sosteniéndolas.',
    dur: E => 0.3 + E.retraso * E.nSel + 3.4,
    letra(l, E, k) {
      if (k < 0) return {};
      return { y: l.hy - E.rec * (l.hy + l.h), espera: 0.25 + k * E.retraso, drag: 0.6 };
    },
    armar(E) {
      const lineas = [...new Set(E.L.map(l => l.linea))];
      for (const li of lineas) {
        const ls = E.L.filter(l => l.linea === li);
        const y = ls[0].base + 1, x0 = Math.max(-E.W * 0.02, Math.min(...ls.map(l => l.hx - l.w / 2)) - E.u * 1.6), x1 = Math.min(E.W * 1.02, Math.max(...ls.map(l => l.hx + l.w / 2)) + E.u * 1.6);
        const lona = cadena(E.m, { x0, y0: y, x1, y1: y, n: 44, fijarPuntas: true, masa: 2.5, largo: 0.985, alpha: 1.2e-9 * (1 + 2 * E.car), choca: true, linea: li, grosor: E.u * 0.025 });
        E.m.ganchos.push((m, h) => { for (const p of lona.pts) if (p.w) { p.vx *= 1 / (1 + 7 * h); p.vy *= 1 / (1 + 7 * h); } });
      }
    },
  },
  {
    id: 'viento', nombre: 'Viento', tipo: 'bucle', mat: 'madera', ajustes: { mu: 0.9 }, retraso: 0,
    desc: 'Letras montadas sobre resortes en la base: una ráfaga las inclina en ola y vuelven solas.',
    dur: () => 5,
    letra() { return { drag: 0.6 }; },
    armar(E) {
      for (const c of E.C) {
        const ks = c.masa * (TAU * 2.6) ** 2;
        c.pts.forEach((p, j) => { if (c.q[j].y > 0) resorte(E.m, p, p.x, p.y, 1 / ks); });
      }
      const G = 1.9 * 9.81 * E.m.pxm * E.rec * (1 + 0.4 * E.car), t0 = 0.3;
      E.m.fuerzas.push((m) => {
        const t = m.t, env = suave((t - t0) / 0.8) * (1 - suave((t - 3.2) / 1.2));
        if (env <= 0) return;
        for (const c of E.C) {
          const k = centro(c), fase = TAU * (0.55 * t - k.x / (E.W * 0.9));
          const a = G * env * (0.55 + 0.45 * Math.sin(fase) + 0.22 * Math.sin(TAU * 1.9 * t + k.x * 0.013));
          for (const p of mitadArriba(c)) p.fx += a * c.masa / c.pts.length;
        }
      });
    },
  },
  {
    id: 'guirnalda', nombre: 'Guirnalda', tipo: 'entrada', mat: 'carton', pisos: false, objetos: true, retraso: 0,
    desc: 'Una cuerda tensa se suelta y cae en curva con las letras colgadas, que se mecen hasta parar.',
    dur: () => 4.6,
    letra(l, E) { return { drag: 0.45 }; },
    armar(E) {
      const top = arriba(E), y = top - E.u * 0.5, x0 = izq(E) - E.u * 0.5, x1 = der(E) + E.u * 0.5, n = 48;
      const ch = cadena(E.m, { x0, y0: y, x1, y1: y, n, fijarPuntas: true, masa: 2, largo: 1 + 0.025 * E.rec, grosor: E.u * 0.022 });
      E.m.ganchos.push((m, h) => { for (const p of ch.pts) if (p.w) { p.vx *= 1 / (1 + 0.8 * h); p.vy *= 1 / (1 + 0.8 * h); } });
      E.L.forEach((l, i) => {
        const c = E.C[i];
        let mejor = ch.pts[0], d = 1e9;
        for (const p of ch.pts) { const dd = Math.abs(p.x - l.hx); if (dd < d) { d = dd; mejor = p; } }
        for (const p of esquinasArriba(c)) cuerda(E.m, mejor, p, { grosor: E.u * 0.012 });
      });
    },
  },
];

export const POR_ID = Object.fromEntries(EFECTOS.map(e => [e.id, e]));
