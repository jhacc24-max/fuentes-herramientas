/*! dibujo.js · letras-fisica · medir letras, tomar cuadros y dibujarlos en canvas · MIT */
import { afin, centro } from './motor.js';

const SEG = typeof Intl !== 'undefined' && Intl.Segmenter ? new Intl.Segmenter(undefined, { granularity: 'grapheme' }) : null;
export const grafemas = s => (SEG ? Array.from(SEG.segment(s), x => x.segment) : Array.from(s));

export const FORMATOS = {
  '16:9': [1920, 1080], '9:16': [1080, 1920], '1:1': [1080, 1080], '4:5': [1080, 1350],
};

export function fuenteCSS(op, tam) {
  return `${op.peso || 800} ${tam}px ${op.fuente || 'system-ui, sans-serif'}`;
}

/* Mide cada letra con su tinta real (actualBoundingBox) y arma la composición centrada.
   Devuelve letras con su casa (centro de la caja de choque), tamaño y desplazamiento del glifo. */
export function componer(ctx, op, W, H) {
  const lineas = String(op.texto || 'LETRAS').split(/\n|\s\/\s|\\n/).map(s => s.trim()).filter(Boolean);
  const trk = op.tracking ?? 0.04, gap = op.interlineado ?? 0.22;
  // tamaño que entra: 84% del ancho y 46% del alto
  const prueba = 100;
  ctx.font = fuenteCSS(op, prueba);
  const capP = ctx.measureText('H').actualBoundingBoxAscent || prueba * 0.72;
  let anchoMax = 0;
  for (const ln of lineas) {
    let a = 0; const gs = grafemas(ln);
    for (const g of gs) a += ctx.measureText(g).width;
    a += trk * prueba * (gs.length - 1);
    anchoMax = Math.max(anchoMax, a);
  }
  const altoP = capP * (1 + (1 + gap) * (lineas.length - 1));
  let tam = Math.min((W * (op.margenAncho ?? 0.84)) / (anchoMax / prueba), (H * (op.margenAlto ?? 0.42)) / (altoP / prueba));
  tam = Math.floor(tam * (op.tamano ?? 1));
  ctx.font = fuenteCSS(op, tam);
  const cap = ctx.measureText('H').actualBoundingBoxAscent || tam * 0.72;
  const salto = cap * (1 + gap);
  const bloque = cap + salto * (lineas.length - 1);
  const base0 = H * (op.baseY ?? 0.5) + bloque / 2 - salto * (lineas.length - 1);
  const letras = [];
  let idx = 0;
  lineas.forEach((ln, li) => {
    const gs = grafemas(ln);
    let ancho = 0;
    for (const g of gs) ancho += ctx.measureText(g).width;
    ancho += trk * tam * (gs.length - 1);
    let x = (W - ancho) / 2;
    const base = base0 + salto * li;
    for (const g of gs) {
      const m = ctx.measureText(g);
      if (g.trim()) {
        const izq = x - m.actualBoundingBoxLeft, der = x + m.actualBoundingBoxRight;
        const arriba = base - m.actualBoundingBoxAscent;
        const abajo = Math.min(base, base + m.actualBoundingBoxDescent); // lo que baja de la línea no choca
        const w = Math.max(2, der - izq), h = Math.max(2, abajo - arriba);
        const cx = (izq + der) / 2, cy = (arriba + abajo) / 2;
        letras.push({ i: idx++, ch: g, linea: li, hx: cx, hy: cy, w, h, ox: x - cx, oy: base - cy, base });
      }
      x += m.width + trk * tam;
    }
  });
  return { letras, tam, cap, lineas: lineas.length, salto };
}

/* Cuadro: foto del mundo lista para dibujar (también son las "curvas" que se exportan). */
export function tomarCuadro(m, E) {
  const L = [];
  const car = E.caricatura || 0;
  for (const c of m.cuerpos) {
    if (!c.glifo && !c.dibujo) continue;
    const r = c.render || {};
    if (!c.vivo && !r.siempre) { L.push(null); continue; }
    let A = afin(c);
    let a = A.a, b = A.b, cc = A.c, d = A.d, x = A.x, y = A.y;
    if (c.anguloGlifo) {
      const co = Math.cos(c.anguloGlifo), si = Math.sin(c.anguloGlifo);
      [a, b, cc, d] = [a * co + b * si, -a * si + b * co, cc * co + d * si, -cc * si + d * co];
    }
    if (r.sy !== undefined && r.sy !== 1) {
      // plegado: escala vertical sobre el borde de abajo
      const hb = c.glifo ? c.glifo.h / 2 : 0, ty = hb * (1 - r.sy);
      x += b * ty; y += d * ty; b *= r.sy; d *= r.sy;
      if (r.sx) { a *= r.sx; cc *= r.sx; }
    }
    if (car > 0 && c.liberado && c.pts[0].w) {
      // estirar y aplastar según la velocidad (regla de dibujo animado)
      let vx = 0, vy = 0;
      for (const p of c.pts) { vx += p.vx; vy += p.vy; }
      vx /= c.pts.length; vy /= c.pts.length;
      const v = Math.hypot(vx, vy), vmax = m.pxm * 6;
      if (v > m.pxm * 0.4) {
        const s = 1 + car * 0.32 * Math.min(1, v / vmax), ux = vx / v, uy = vy / v;
        const s11 = s * ux * ux + (1 / s) * uy * uy, s12 = (s - 1 / s) * ux * uy, s22 = s * uy * uy + (1 / s) * ux * ux;
        [a, b, cc, d] = [s11 * a + s12 * cc, s11 * b + s12 * d, s12 * a + s22 * cc, s12 * b + s22 * d];
      }
    }
    L.push([a, b, cc, d, x, y, r.alpha ?? 1, r.oscuro || 0]);
  }
  const cu = [];
  for (const s of m.cuerdas) if (s.visible) cu.push([s.a.x, s.a.y, s.b.x, s.b.y, s.grosor, s.dibujo]);
  const ca = [];
  for (const ch of m.cadenas) if (ch.visible) ca.push({ g: ch.grosor, d: ch.dibujo, p: ch.pts.flatMap(p => [p.x, p.y]) });
  const tb = [];
  for (const t of m.tablas) if (t.visible) tb.push([t.ax, t.ay, t.bx, t.by, t.dibujo || t.tipo]);
  const fi = [];
  for (const c of m.cuerpos) if (c.ficha && c.vivo) fi.push(c.pts.flatMap(p => [p.x, p.y]));
  const tr = m.trozos.filter(t => t.vida > 0).map(t => [t.x, t.y, t.ang, t.s, Math.min(1, t.vida * 3)]);
  const an = m.anillos.map(a => { const k = (m.t - a.t0) / a.dur; return k >= 0 && k < 1 ? [a.x, a.y, a.r * (0.3 + k), 1 - k] : null; }).filter(Boolean);
  // sombras de contacto sobre los pisos visibles por línea
  const sm = [];
  if (E.pisos) {
    for (const c of m.cuerpos) {
      if (!c.vivo || !c.glifo) continue;
      const piso = E.pisos[c.linea];
      if (piso === undefined) continue;
      const k = centro(c);
      let abajo = -1e9; for (const p of c.pts) abajo = Math.max(abajo, p.y);
      const dist = piso - abajo;
      if (dist < -4 || dist > E.u * 1.4) continue;
      const f = Math.max(0, 1 - Math.max(0, dist) / (E.u * 1.4));
      sm.push([k.x, piso, c.glifo.w * (0.45 + 0.25 * f), f]);
    }
  }
  return { L, cu, ca, tb, tr, an, sm, fi };
}

/* Dibuja un cuadro. est: {fondo, tinta, fuente(css), sombra, objetos} */
export function dibujar(ctx, cuadro, glifos, est, W, H) {
  ctx.save();
  ctx.fillStyle = est.fondo; ctx.fillRect(0, 0, W, H);
  if (est.sombra !== false) {
    for (const [x, y, w, f] of cuadro.sm) {
      const g = ctx.createRadialGradient(x, y, 0, x, y, w);
      g.addColorStop(0, `rgba(0,0,0,${0.28 * f})`); g.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g;
      ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.16); ctx.translate(-x, -y);
      ctx.beginPath(); ctx.arc(x, y, w, 0, 7); ctx.fill(); ctx.restore();
    }
  }
  const tinta = est.tinta;
  if (est.objetos !== false) {
    ctx.strokeStyle = tinta; ctx.lineCap = 'round';
    for (const [ax, ay, bx, by, g, d] of cuadro.cu) {
      ctx.globalAlpha = d === 'liga' ? 0.9 : 0.55;
      ctx.lineWidth = d === 'liga' ? g * Math.max(0.4, Math.min(1.4, 160 / Math.hypot(bx - ax, by - ay))) : g;
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
    }
    for (const c of cuadro.ca) {
      ctx.globalAlpha = 0.7; ctx.lineWidth = c.g; ctx.lineJoin = 'round';
      ctx.beginPath(); ctx.moveTo(c.p[0], c.p[1]);
      for (let i = 2; i < c.p.length; i += 2) ctx.lineTo(c.p[i], c.p[i + 1]);
      ctx.stroke();
    }
    for (const [ax, ay, bx, by, d] of cuadro.tb) {
      if (d === 'dedo') {
        // dedo que baja desde arriba: cápsula con la punta redonda sobre la placa
        const x0 = Math.min(ax, bx), x1 = Math.max(ax, bx), w = x1 - x0, r = Math.min(w / 2, w * 0.35);
        ctx.globalAlpha = 0.22; ctx.fillStyle = tinta;
        ctx.beginPath(); ctx.moveTo(x0, -10); ctx.lineTo(x0, ay - r);
        ctx.quadraticCurveTo(x0, ay, x0 + r, ay); ctx.lineTo(x1 - r, ay); ctx.quadraticCurveTo(x1, ay, x1, ay - r);
        ctx.lineTo(x1, -10); ctx.closePath(); ctx.fill();
      } else {
        ctx.globalAlpha = 0.6; ctx.lineWidth = Math.max(3, W / 300);
        ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
      }
    }
    for (const f of cuadro.fi || []) {
      ctx.globalAlpha = 0.14; ctx.fillStyle = tinta;
      ctx.beginPath(); ctx.moveTo(f[0], f[1]);
      for (let i = 2; i < f.length; i += 2) ctx.lineTo(f[i], f[i + 1]);
      ctx.closePath(); ctx.fill();
    }
    ctx.globalAlpha = 1;
  }
  ctx.fillStyle = tinta; ctx.textBaseline = 'alphabetic'; ctx.font = est.fuenteCSS;
  cuadro.L.forEach((t, i) => {
    if (!t) return;
    const gl = glifos[i];
    ctx.save();
    ctx.globalAlpha = t[6];
    ctx.transform(t[0], t[2], t[1], t[3], t[4], t[5]);
    ctx.fillText(gl.ch, gl.ox, gl.oy);
    if (t[7] > 0.01) {
      ctx.globalAlpha = t[6] * t[7] * 0.5; ctx.fillStyle = '#000';
      ctx.fillText(gl.ch, gl.ox, gl.oy); ctx.fillStyle = tinta;
    }
    ctx.restore();
  });
  ctx.fillStyle = tinta;
  for (const [x, y, ang, s, a] of cuadro.tr) {
    ctx.save(); ctx.globalAlpha = a; ctx.translate(x, y); ctx.rotate(ang);
    ctx.beginPath(); ctx.moveTo(-s, -s * 0.4); ctx.lineTo(s * 0.8, -s * 0.6); ctx.lineTo(s * 0.3, s * 0.7); ctx.closePath(); ctx.fill();
    ctx.restore();
  }
  ctx.strokeStyle = tinta;
  for (const [x, y, r, a] of cuadro.an) {
    ctx.globalAlpha = a * 0.6; ctx.lineWidth = Math.max(2, r * 0.06);
    ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.stroke();
  }
  ctx.restore();
}
