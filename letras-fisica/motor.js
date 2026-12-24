/*! motor.js · letras-fisica · motor de física 2D propio, sin dependencias · MIT
   Dinámica basada en posiciones (PBD/XPBD) con subpasos + coincidencia de forma (Müller 2005)
   para cuerpos rígidos y blandos, choques con impulsos (rebote y rozamiento de Coulomb),
   cuerdas, resortes, cadenas (membranas, guirnaldas) y tablas que se mueven solas.
   Unidades: píxeles y segundos. La gravedad sale de metros reales: g = 9,81 m/s² × px por metro. */

export const MATERIALES = {
  //            rebote  roce   rigidez  blandura densidad(kg/dm³ aprox.)
  madera:   { e: 0.38, mu: 0.45, k: 1.0,  beta: 0.0,  dens: 0.7,  nombre: 'Madera' },
  carton:   { e: 0.22, mu: 0.55, k: 0.9,  beta: 0.05, dens: 0.3,  nombre: 'Cartón' },
  metal:    { e: 0.92, mu: 0.25, k: 1.0,  beta: 0.0,  dens: 7.8,  nombre: 'Metal' },
  goma:     { e: 0.78, mu: 0.9,  hz: 7,   beta: 0.25, dens: 1.1,  amort: 0.45, nombre: 'Goma' },
  tenis:    { e: 0.74, mu: 0.7,  hz: 9,   beta: 0.3,  dens: 0.4,  poisson: 0.6, amort: 0.5, nombre: 'Pelota de tenis' },
  esponja:  { e: 0.05, mu: 0.6,  hz: 6,   beta: 0.15, dens: 0.05, poisson: 0.1, amort: 0.6, nombre: 'Esponja' },
  gelatina: { e: 0.08, mu: 0.6,  hz: 5.5, beta: 0.2,  dens: 1.0,  amort: 0.2, nombre: 'Gelatina' },
  globo:    { e: 0.55, mu: 0.4,  hz: 5,   beta: 0.3,  dens: 0.02, amort: 0.35, nombre: 'Globo' },
};

const perpCross = (rx, ry, nx, ny) => rx * ny - ry * nx;

export function crearMundo(o = {}) {
  return {
    t: 0,
    pxm: o.pxm || 500,                  // píxeles por metro
    g: (o.g ?? 9.81) * (o.pxm || 500),  // px/s²
    gx: 0,
    sub: o.sub || 10,
    iter: o.iter || 3,
    iterVel: o.iterVel || 2,
    vReposo: 0,
    part: [], cuerpos: [], tablas: [], cuerdas: [], cadenas: [], resortes: [],
    fuerzas: [], ganchos: [], trozos: [], anillos: [],
    contactos: new Map(),
  };
}

let _pid = 0;
export function particula(m, x, y, w = 1) {
  const p = { id: _pid++, x, y, px: x, py: y, vx: 0, vy: 0, w, w0: w, fx: 0, fy: 0, c: null };
  m.part.push(p);
  return p;
}

/* Cuerpo: polígono convexo de partículas que guarda su forma.
   forma 'caja' (4 esquinas) o 'rueda' (n lados). mat: nombre o objeto. */
export function cuerpo(m, o) {
  const mat = { ...(typeof o.mat === 'string' ? MATERIALES[o.mat] : (o.mat || MATERIALES.madera)) };
  Object.assign(mat, o.ajustes || {});
  const q = [];
  if (o.forma === 'rueda') {
    const n = o.lados || 20, r = o.r;
    for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2; q.push({ x: Math.cos(a) * r, y: Math.sin(a) * r }); }
  } else {
    // caja con puntos a media arista: los golpes de cara contra cara se detectan bien
    const a = o.w / 2, b = o.h / 2;
    q.push({ x: -a, y: -b }, { x: 0, y: -b }, { x: a, y: -b }, { x: a, y: 0 }, { x: a, y: b }, { x: 0, y: b }, { x: -a, y: b }, { x: -a, y: 0 });
  }
  // orientación: área con signo positiva (y hacia abajo)
  let area = 0;
  for (let i = 0; i < q.length; i++) { const A = q[i], B = q[(i + 1) % q.length]; area += A.x * B.y - B.x * A.y; }
  if (area < 0) q.reverse();
  area = Math.abs(area) / 2;
  let sxx = 0, sxy = 0, syy = 0;
  for (const v of q) { sxx += v.x * v.x; sxy += v.x * v.y; syy += v.y * v.y; }
  const det = sxx * syy - sxy * sxy;
  const aqq = [syy / det, -sxy / det, -sxy / det, sxx / det];
  // masa: área (px²→m²) × densidad (kg/m³) × espesor 2 cm
  const masa = Math.max(1e-4, (area / (m.pxm * m.pxm)) * mat.dens * 1000 * 0.02 * (o.masaFactor || 1));
  const ang = o.ang || 0, ca = Math.cos(ang), sa = Math.sin(ang);
  const pts = q.map(v => {
    const p = particula(m, o.x + v.x * ca - v.y * sa, o.y + v.x * sa + v.y * ca, q.length / masa);
    return p;
  });
  const c = {
    id: m.cuerpos.length, pts, q, aqq, area, masa, mat,
    k: mat.hz ? 0.5 : mat.k, hz: mat.hz || 0, beta: mat.beta, e: mat.e, mu: mat.mu,
    escala: 1, gs: o.gs ?? 1, drag: o.drag ?? 0.15, amortBlando: (o.amortBlando ?? 6) * (mat.amort ?? 1),
    grupo: o.grupo ?? null, linea: o.linea ?? 0, vivo: true, fijo: false,
    espera: o.espera || 0, liberado: !(o.espera > 0),
    v0: { vx: o.vx || 0, vy: o.vy || 0, w: o.omega || 0 },
    glifo: o.glifo || null, anguloGlifo: 0, sinChoque: !!o.sinChoque,
    caja: { x0: 0, y0: 0, x1: 0, y1: 0 },
  };
  for (const p of pts) p.c = c;
  if (c.liberado) darVelocidad(c, c.v0.vx, c.v0.vy, c.v0.w); else for (const p of pts) p.w = 0;
  m.cuerpos.push(c);
  return c;
}

export function centro(c) {
  let x = 0, y = 0;
  for (const p of c.pts) { x += p.x; y += p.y; }
  return { x: x / c.pts.length, y: y / c.pts.length };
}

export function darVelocidad(c, vx, vy, w) {
  const k = centro(c);
  for (const p of c.pts) { p.vx = vx - w * (p.y - k.y); p.vy = vy + w * (p.x - k.x); }
}

/* Ajuste afín de la forma de reposo a la actual (para dibujar): x = c + A·q */
export function afin(c) {
  const k = centro(c);
  let a = 0, b = 0, cc = 0, d = 0;
  for (let i = 0; i < c.pts.length; i++) {
    const px = c.pts[i].x - k.x, py = c.pts[i].y - k.y, qx = c.q[i].x, qy = c.q[i].y;
    a += px * qx; b += px * qy; cc += py * qx; d += py * qy;
  }
  const [e, f, g, h] = c.aqq;
  return { a: a * e + b * g, b: a * f + b * h, c: cc * e + d * g, d: cc * f + d * h, x: k.x, y: k.y };
}

export function anguloDe(c) {
  const A = afin(c);
  return Math.atan2(A.c - A.b, A.a + A.d);
}

/* Tabla: segmento de un solo lado (piso, pared, dedo, bandeja). Normal = izquierda de a→b en pantalla. */
export function tabla(m, o) {
  const t = { ax: o.ax, ay: o.ay, bx: o.bx, by: o.by, grosor: o.grosor || 400, e: o.e ?? 1, mu: o.mu ?? 1,
    mover: o.mover || null, tipo: o.tipo || 'piso', linea: o.linea ?? null, visible: !!o.visible, soloDibujo: !!o.soloDibujo,
    vax: 0, vay: 0, vbx: 0, vby: 0, dibujo: o.dibujo || null };
  m.tablas.push(t);
  return t;
}

/* Cuerda (solo tira), barra (largo fijo) o resorte (XPBD con elasticidad alpha). */
export function cuerda(m, a, b, o = {}) {
  const L = o.largo ?? Math.hypot(b.x - a.x, b.y - a.y);
  const s = { a, b, L, tipo: o.tipo || 'cuerda', alpha: o.alpha || 0, visible: o.visible ?? true, grosor: o.grosor || 2, dibujo: o.dibujo || 'hilo' };
  m.cuerdas.push(s);
  return s;
}

/* Cadena de partículas (membrana de trampolín, cuerda de guirnalda). */
export function cadena(m, o) {
  const n = o.n, pts = [];
  for (let i = 0; i <= n; i++) {
    const f = i / n;
    pts.push(particula(m, o.x0 + (o.x1 - o.x0) * f, o.y0 + (o.y1 - o.y0) * f, (i === 0 || i === n) && o.fijarPuntas ? 0 : n / (o.masa || 0.05)));
  }
  const L = (Math.hypot(o.x1 - o.x0, o.y1 - o.y0) * (o.largo || 1)) / n;
  const segs = [];
  for (let i = 0; i < n; i++) segs.push({ a: pts[i], b: pts[i + 1], L, alpha: o.alpha || 0 });
  const ch = { pts, segs, choca: !!o.choca, linea: o.linea ?? null, visible: o.visible ?? true, grosor: o.grosor || 3, dibujo: o.dibujo || 'cuerda' };
  m.cadenas.push(ch);
  return ch;
}

/* Resorte de una partícula a un punto (o función del tiempo). */
export function resorte(m, p, tx, ty, alpha = 0) {
  const r = { p, tx, ty, alpha };
  m.resortes.push(r);
  return r;
}

/* ---------- pasos ---------- */

function moverTablas(m, h) {
  for (const t of m.tablas) {
    if (!t.mover) continue;
    const n = t.mover(m.t);
    t.vax = (n.ax - t.ax) / h; t.vay = (n.ay - t.ay) / h; t.vbx = (n.bx - t.bx) / h; t.vby = (n.by - t.by) / h;
    t.ax = n.ax; t.ay = n.ay; t.bx = n.bx; t.by = n.by;
  }
}

function formar(c, kIt) {
  const n = c.pts.length;
  let cx = 0, cy = 0;
  for (const p of c.pts) { cx += p.x; cy += p.y; }
  cx /= n; cy /= n;
  const s = c.escala, ex = s * (c.sx || 1), ey = s * (c.sy || 1);
  let a = 0, b = 0, cc = 0, d = 0;
  for (let i = 0; i < n; i++) {
    const px = c.pts[i].x - cx, py = c.pts[i].y - cy, qx = c.q[i].x * ex, qy = c.q[i].y * ey;
    a += px * qx; b += px * qy; cc += py * qx; d += py * qy;
  }
  const th = Math.atan2(cc - b, a + d), co = Math.cos(th), si = Math.sin(th);
  let M00 = co, M01 = -si, M10 = si, M11 = co;
  if (c.beta > 0 && ex === ey) {
    const [e, f, g, h] = c.aqq, s2 = s * s;
    const A00 = (a * e + b * g) / s2, A01 = (a * f + b * h) / s2, A10 = (cc * e + d * g) / s2, A11 = (cc * f + d * h) / s2;
    // descomposición polar A = R·S; se limitan los estiramientos y se conserva el área según el material
    const s00 = co * A00 + si * A10, s11 = -si * A01 + co * A11, s01 = (co * A01 + si * A11 + (-si * A00 + co * A10)) / 2;
    const tr = (s00 + s11) / 2, df = Math.sqrt(((s00 - s11) / 2) ** 2 + s01 * s01);
    let l1 = Math.min(2.2, Math.max(0.3, tr + df)), l2 = Math.min(2.2, Math.max(0.3, tr - df));
    const vol = Math.pow(l1 * l2, -(c.mat.poisson ?? 1) / 2);
    l1 *= vol; l2 *= vol;
    const ph = 0.5 * Math.atan2(2 * s01, s00 - s11), cp = Math.cos(ph), sp = Math.sin(ph);
    const S00 = l1 * cp * cp + l2 * sp * sp, S11 = l1 * sp * sp + l2 * cp * cp, S01 = (l1 - l2) * cp * sp;
    const B = c.beta;
    M00 = B * (co * S00 - si * S01) + (1 - B) * co; M01 = B * (co * S01 - si * S11) - (1 - B) * si;
    M10 = B * (si * S00 + co * S01) + (1 - B) * si; M11 = B * (si * S01 + co * S11) + (1 - B) * co;
  }
  for (let i = 0; i < n; i++) {
    const p = c.pts[i];
    if (p.w === 0) continue;
    const qx = c.q[i].x * ex, qy = c.q[i].y * ey;
    p.x += (cx + M00 * qx + M01 * qy - p.x) * kIt;
    p.y += (cy + M10 * qx + M11 * qy - p.y) * kIt;
  }
}

function anotar(m, p, o) {
  // o: {n x,y, B (cuerpo|null), tb (tabla|null), corr, vnPre}
  const key = p.id * 4096 + (o.B ? o.B.id + 1 : (o.tb ? 3000 + m.tablas.indexOf(o.tb) : 0));
  const prev = m.contactos.get(key);
  if (prev) { prev.corr = Math.max(prev.corr, o.corr); return; }
  o.p = p; m.contactos.set(key, o);
}

function velTabla(t, f) {
  return { x: t.vax + (t.vbx - t.vax) * f, y: t.vay + (t.vby - t.vay) * f };
}

function chocarTablas(m) {
  for (const t of m.tablas) {
    if (t.soloDibujo) continue;
    const dx = t.bx - t.ax, dy = t.by - t.ay, L2 = dx * dx + dy * dy, L = Math.sqrt(L2);
    const nx = dy / L, ny = -dx / L;
    for (const c of m.cuerpos) {
      if (!c.vivo || c.sinChoque || (t.linea !== null && t.linea !== c.linea)) continue;
      for (const p of c.pts) {
        if (p.w === 0) continue;
        const rx = p.x - t.ax, ry = p.y - t.ay;
        const d = rx * nx + ry * ny;
        if (d >= 0 || d < -t.grosor) continue;
        // solo choca si venía de afuera (no atrapa lo que cruza por detrás)
        const dAntes = (p.px - t.ax + t.vax * m._h) * nx + (p.py - t.ay + t.vay * m._h) * ny;
        if (dAntes < -(3 + Math.hypot(t.vax, t.vay) * m._h * 2) && (p.vx - t.vax) * nx + (p.vy - t.vay) * ny > 0) continue;
        const f = (rx * dx + ry * dy) / L2;
        if (f < 0 || f > 1) continue;
        p.x -= nx * d; p.y -= ny * d;
        const vt = velTabla(t, f);
        anotar(m, p, { nx, ny, B: null, tb: t, corr: -d, vnPre: (p.vx - vt.x) * nx + (p.vy - vt.y) * ny, f });
      }
    }
  }
}

function caja(c) {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const p of c.pts) { if (p.x < x0) x0 = p.x; if (p.x > x1) x1 = p.x; if (p.y < y0) y0 = p.y; if (p.y > y1) y1 = p.y; }
  c.caja.x0 = x0; c.caja.y0 = y0; c.caja.x1 = x1; c.caja.y1 = y1;
}

function puntoEnCuerpo(m, p, A, B) {
  // empuja la partícula p (de A) fuera del polígono B
  const P = B.pts, n = P.length;
  let mejor = Infinity, mi = -1;
  for (let i = 0; i < n; i++) {
    const a = P[i], b = P[(i + 1) % n];
    const ex = b.x - a.x, ey = b.y - a.y, L = Math.hypot(ex, ey);
    const cr = (ex * (p.y - a.y) - ey * (p.x - a.x)) / L;
    if (cr <= 0) return; // afuera
    if (cr < mejor) { mejor = cr; mi = i; }
  }
  const a = P[mi], b = P[(mi + 1) % n];
  const ex = b.x - a.x, ey = b.y - a.y, L = Math.hypot(ex, ey);
  const nx = ey / L, ny = -ex / L; // normal hacia afuera de B
  let f = ((p.x - a.x) * ex + (p.y - a.y) * ey) / (L * L);
  f = Math.min(1, Math.max(0, f));
  const wa = a.w * (1 - f) * (1 - f), wb = b.w * f * f, den = p.w + wa + wb;
  if (den <= 0) return;
  const lam = mejor / den;
  p.x += nx * p.w * lam; p.y += ny * p.w * lam;
  a.x -= nx * a.w * (1 - f) * lam; a.y -= ny * a.w * (1 - f) * lam;
  b.x -= nx * b.w * f * lam; b.y -= ny * b.w * f * lam;
  const vbx = a.vx * (1 - f) + b.vx * f, vby = a.vy * (1 - f) + b.vy * f;
  anotar(m, p, { nx, ny, B, tb: null, corr: mejor, vnPre: (p.vx - vbx) * nx + (p.vy - vby) * ny });
}

function chocarCuerpos(m) {
  const C = m.cuerpos;
  for (const c of C) if (c.vivo) caja(c);
  for (let i = 0; i < C.length; i++) {
    const A = C[i];
    if (!A.vivo || A.sinChoque) continue;
    for (let j = i + 1; j < C.length; j++) {
      const B = C[j];
      if (!B.vivo || B.sinChoque || A.linea !== B.linea || (A.grupo !== null && A.grupo === B.grupo)) continue;
      if (A.caja.x1 < B.caja.x0 || B.caja.x1 < A.caja.x0 || A.caja.y1 < B.caja.y0 || B.caja.y1 < A.caja.y0) continue;
      for (const p of A.pts) if (p.w > 0 || B.pts[0].w > 0) puntoEnCuerpo(m, p, A, B);
      for (const p of B.pts) if (p.w > 0 || A.pts[0].w > 0) puntoEnCuerpo(m, p, B, A);
    }
  }
}

function chocarCadenas(m) {
  for (const ch of m.cadenas) {
    if (!ch.choca) continue;
    for (const s of ch.segs) {
      const a = s.a, b = s.b, ex = b.x - a.x, ey = b.y - a.y, L2 = ex * ex + ey * ey, L = Math.sqrt(L2);
      if (L < 1e-6) continue;
      const nx = ey / L, ny = -ex / L;
      for (const c of m.cuerpos) {
        if (!c.vivo || c.sinChoque || (ch.linea != null && ch.linea !== c.linea)) continue;
        for (const p of c.pts) {
          if (p.w === 0) continue;
          const rx = p.x - a.x, ry = p.y - a.y, d = rx * nx + ry * ny;
          if (d >= 0 || d < -60) continue;
          if ((p.px - a.px) * nx + (p.py - a.py) * ny < -4) continue;
          const f = (rx * ex + ry * ey) / L2;
          if (f < 0 || f > 1) continue;
          const den = p.w + a.w * (1 - f) * (1 - f) + b.w * f * f;
          const lam = -d / den;
          p.x += nx * p.w * lam; p.y += ny * p.w * lam;
          a.x -= nx * a.w * (1 - f) * lam; a.y -= ny * a.w * (1 - f) * lam;
          b.x -= nx * b.w * f * lam; b.y -= ny * b.w * f * lam;
          // rozamiento en posición: la letra no resbala sobre la membrana
          const tx = -ny, ty = nx, vtx = (p.x - p.px) - ((a.x - a.px) * (1 - f) + (b.x - b.px) * f);
          const vt = vtx * tx + ((p.y - p.py) - ((a.y - a.py) * (1 - f) + (b.y - b.py) * f)) * ty;
          const corr = Math.min(Math.abs(vt), c.mu * -d) * Math.sign(vt);
          p.x -= tx * corr * 0.5; p.y -= ty * corr * 0.5;
        }
      }
    }
  }
}

function resolverCuerdas(m, h) {
  const h2 = h * h;
  for (const s of m.cuerdas) {
    const a = s.a, b = s.b, dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy);
    if (d < 1e-9) continue;
    const C = d - s.L;
    if ((s.tipo === 'cuerda' || s.tipo === 'liga') && C <= 0) continue;
    const at = s.alpha / h2, den = a.w + b.w + at;
    if (den <= 0) continue;
    // XPBD: el multiplicador se acumula en el subpaso, así la elasticidad no depende de las iteraciones
    const dl = (C - at * s.lam) / den;
    s.lam += dl;
    const nx = dx / d, ny = dy / d;
    a.x += nx * a.w * dl; a.y += ny * a.w * dl;
    b.x -= nx * b.w * dl; b.y -= ny * b.w * dl;
  }
  for (let rep = 0; rep < 5; rep++) for (const ch of m.cadenas) for (const s of ch.segs) {
    const a = s.a, b = s.b, dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy);
    if (d < 1e-9) continue;
    const den = a.w + b.w + s.alpha / h2;
    if (den <= 0) continue;
    const lam = (d - s.L) / den, nx = dx / d, ny = dy / d;
    a.x += nx * a.w * lam; a.y += ny * a.w * lam;
    b.x -= nx * b.w * lam; b.y -= ny * b.w * lam;
  }
  for (const r of m.resortes) {
    const p = r.p;
    if (p.w === 0) continue;
    const tx = typeof r.tx === 'function' ? r.tx(m.t) : r.tx, ty = typeof r.ty === 'function' ? r.ty(m.t) : r.ty;
    const dx = p.x - tx, dy = p.y - ty, d = Math.hypot(dx, dy);
    if (d < 1e-9) continue;
    const at = r.alpha / h2, dl = (d - at * r.lam) / (p.w + at);
    r.lam += dl;
    p.x -= (dx / d) * p.w * dl; p.y -= (dy / d) * p.w * dl;
  }
}

function rigido(c) {
  // velocidad de conjunto: lineal, angular, masa e inercia
  const k = centro(c);
  let vx = 0, vy = 0, L = 0, I = 0;
  const mp = c.masa / c.pts.length;
  for (const p of c.pts) {
    vx += p.vx; vy += p.vy;
    const rx = p.x - k.x, ry = p.y - k.y;
    L += mp * (rx * p.vy - ry * p.vx); I += mp * (rx * rx + ry * ry);
  }
  return { x: k.x, y: k.y, vx: vx / c.pts.length, vy: vy / c.pts.length, w: L / I, M: c.masa, I };
}

function aplicarImpulso(c, R, jx, jy, rx, ry) {
  const dvx = jx / R.M, dvy = jy / R.M, dw = perpCross(rx, ry, jx, jy) / R.I;
  R.vx += dvx; R.vy += dvy; R.w += dw;
  for (const p of c.pts) {
    p.vx += dvx - dw * (p.y - R.y);
    p.vy += dvy + dw * (p.x - R.x);
  }
}

function juntar(m) {
  // un solo contacto por par de cuerpos (punto y normal promedio): rebota parejo y no se tuerce solo
  const M = new Map();
  for (const k of m.contactos.values()) {
    const A = k.p.c;
    if (!A) continue;
    const clave = A.id * 10000 + (k.B ? k.B.id + 1 : 5000 + m.tablas.indexOf(k.tb));
    let g = M.get(clave);
    if (!g) { g = { A, B: k.B, tb: k.tb, x: 0, y: 0, nx: 0, ny: 0, vnPre: 0, corr: 0, f: 0, n: 0, pin: false }; M.set(clave, g); }
    g.x += k.p.x; g.y += k.p.y; g.nx += k.nx; g.ny += k.ny; g.vnPre = Math.min(g.vnPre, k.vnPre); g.corr += k.corr; g.f += k.f || 0; g.n++;
    if (k.p.w === 0) g.pin = true;
  }
  for (const g of M.values()) {
    g.x /= g.n; g.y /= g.n; g.f /= g.n;
    const L = Math.hypot(g.nx, g.ny) || 1; g.nx /= L; g.ny /= L;
  }
  return M;
}

function velocidadesDeChoque(m, h) {
  const R = new Map();
  const rig = c => { let r = R.get(c); if (!r) { r = rigido(c); R.set(c, r); } return r; };
  const vReposo = 2 * m.g * h;
  const grupos = [...juntar(m).values()];
  for (let it = 0; it < m.iterVel; it++) {
    for (const k of grupos) {
      const A = k.A;
      if (!A.vivo || A.fijo || k.pin) continue;
      const RA = rig(A), rax = k.x - RA.x, ray = k.y - RA.y;
      let vx = RA.vx - RA.w * ray, vy = RA.vy + RA.w * rax;
      let RB = null, rbx = 0, rby = 0, e, mu;
      if (k.B) {
        if (k.B.fijo) continue;
        if (k.B.liberado) {
          RB = rig(k.B); rbx = k.x - RB.x; rby = k.y - RB.y;
          vx -= RB.vx - RB.w * rby; vy -= RB.vy + RB.w * rbx;
        }
        e = Math.sqrt(A.e * k.B.e); mu = Math.sqrt(A.mu * k.B.mu);
      } else {
        const vt = velTabla(k.tb, k.f);
        vx -= vt.x; vy -= vt.y;
        e = A.e * k.tb.e; mu = A.mu * k.tb.mu;
      }
      const nx = k.nx, ny = k.ny, vn = vx * nx + vy * ny;
      const objetivo = k.vnPre < -vReposo ? -e * k.vnPre : 0;
      const kA = 1 / RA.M + perpCross(rax, ray, nx, ny) ** 2 / RA.I;
      const kB = RB ? 1 / RB.M + perpCross(rbx, rby, nx, ny) ** 2 / RB.I : 0;
      let jn = (objetivo - vn) / (kA + kB);
      // solo se quita la velocidad que metió la corrección de posición (no se frena a un cuerpo blando que se expande)
      jn = Math.max(jn, it > 0 || A.hz || (k.B && k.B.hz) ? 0 : -(k.corr / k.n / h) / (kA + kB));
      const tx = vx - vn * nx, ty = vy - vn * ny, vt = Math.hypot(tx, ty);
      let jtx = 0, jty = 0;
      if (vt > 1e-6) {
        const dx = tx / vt, dy = ty / vt;
        const kt = 1 / RA.M + perpCross(rax, ray, dx, dy) ** 2 / RA.I + (RB ? 1 / RB.M + perpCross(rbx, rby, dx, dy) ** 2 / RB.I : 0);
        const jNormal = Math.max(0, jn) + (k.corr / k.n / h) / (kA + kB);
        const jt = Math.min(vt / kt, mu * jNormal);
        jtx = -dx * jt; jty = -dy * jt;
      }
      const jx = nx * jn + jtx, jy = ny * jn + jty;
      aplicarImpulso(A, RA, jx, jy, rax, ray);
      if (RB) aplicarImpulso(k.B, RB, -jx, -jy, rbx, rby);
      k.corr = 0;
    }
  }
}

export function paso(m, dtCuadro) {
  const h = dtCuadro / m.sub;
  m._h = h;
  for (let s = 0; s < m.sub; s++) {
    m.t += h;
    moverTablas(m, h);
    for (const c of m.cuerpos) {
      if (!c.liberado && m.t >= c.espera) {
        c.liberado = true;
        for (const p of c.pts) p.w = p.w0;
        darVelocidad(c, c.v0.vx, c.v0.vy, c.v0.w);
      }
    }
    for (const gch of m.ganchos) gch(m, h);
    for (const f of m.fuerzas) f(m, h);
    for (const p of m.part) {
      if (p.w === 0) { p.px = p.x; p.py = p.y; continue; }
      const c = p.c, gs = c ? c.gs : 1, drag = c ? c.drag : 0.3;
      p.vx += (m.gx * gs + p.fx * p.w) * h;
      p.vy += (m.g * gs + p.fy * p.w) * h;
      const dmp = 1 / (1 + drag * h);
      p.vx *= dmp; p.vy *= dmp;
      p.px = p.x; p.py = p.y;
      p.x += p.vx * h; p.y += p.vy * h;
      p.fx = 0; p.fy = 0;
    }
    m.contactos.clear();
    for (const s2 of m.cuerdas) s2.lam = 0;
    for (const r of m.resortes) r.lam = 0;
    for (let it = 0; it < m.iter; it++) {
      resolverCuerdas(m, h);
      for (const c of m.cuerpos) {
        if (!c.vivo || !(c.k > 0)) continue;
        let k = c.k;
        if (c.hz) { const x = (2 * Math.PI * c.hz * h) ** 2; k = x / (1 + x); } // blandura por frecuencia propia: no depende de los subpasos
        formar(c, 1 - Math.pow(1 - k, 1 / m.iter));
      }
      chocarCadenas(m);
      chocarCuerpos(m);
      chocarTablas(m);
    }
    const vMax = 25 * m.pxm; // tope de seguridad: 25 m/s (nada en estas escenas va más rápido)
    for (const p of m.part) {
      if (p.w === 0) continue;
      p.vx = (p.x - p.px) / h; p.vy = (p.y - p.py) / h;
      const v = Math.hypot(p.vx, p.vy);
      if (v > vMax) { p.vx *= vMax / v; p.vy *= vMax / v; }
    }
    // amortiguación interna de los cuerpos blandos
    for (const c of m.cuerpos) {
      if (!c.vivo || c.k >= 1 || c.pts[0].w === 0) continue;
      const R = rigido(c), f = Math.min(1, c.amortBlando * h);
      for (const p of c.pts) {
        p.vx += (R.vx - R.w * (p.y - R.y) - p.vx) * f;
        p.vy += (R.vy + R.w * (p.x - R.x) - p.vy) * f;
      }
    }
    velocidadesDeChoque(m, h);
    for (const tr of m.trozos) {
      tr.vy += m.g * h; tr.vx *= 1 / (1 + 1.2 * h); tr.vy *= 1 / (1 + 1.2 * h);
      tr.x += tr.vx * h; tr.y += tr.vy * h; tr.ang += tr.va * h; tr.vida -= h;
    }
  }
}

/* Estado en reposo: energía cinética por unidad de masa (px²/s²) */
export function movimiento(m) {
  let s = 0, n = 0;
  for (const c of m.cuerpos) { if (!c.vivo) continue; for (const p of c.pts) { if (p.w) { s += p.vx * p.vx + p.vy * p.vy; n++; } } }
  return n ? Math.sqrt(s / n) : 0;
}
