// Corre los 21 efectos (realista y caricatura), revisa la física y arma hojas de cuadros para mirarlas.
// Uso: node pruebas/probar.mjs [carpetaSalida] [efecto]
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import { EFECTOS, simular, dibujarCuadro } from '../letras-fisica.js';
const require = createRequire(import.meta.url);
let lienzo;
try { lienzo = require('@napi-rs/canvas'); } catch { console.error('Falta @napi-rs/canvas: npm i'); process.exit(1); }
const { createCanvas, GlobalFonts } = lienzo;
const aqui = path.dirname(fileURLToPath(import.meta.url));
GlobalFonts.registerFromPath(path.join(aqui, '../fuentes/Bricolage-ExtraBold.woff2'), 'Bricolage');
const salida = process.argv[2] || null, solo = process.argv[3] || null;
if (salida) fs.mkdirSync(salida, { recursive: true });
const medidor = createCanvas(10, 10).getContext('2d');
const TEXTOS = { rebotar: 'BOUNCE', apretar: 'SQUEEZE', deslizar: 'SLIDE', rodar: 'ROLL', newton: 'NEWTON' };
let fallos = 0;
for (const ef of EFECTOS) {
  if (solo && ef.id !== solo) continue;
  for (const car of [0, 1]) {
    const t0 = Date.now();
    const res = simular({ efecto: ef.id, texto: TEXTOS[ef.id] || 'LETRAS', caricatura: car, fuente: 'Bricolage', formato: '16:9' }, medidor);
    const ms = Date.now() - t0;
    const nan = res.cuadros.some(c => c.L.some(t => t && t.some(v => !Number.isFinite(v))));
    const u = res.u;
    const lejos = res.informe.filter(r => r.vivo && (Math.abs(r.dx) > u * 0.12 || Math.abs(r.dy) > u * 0.12));
    const chuecas = res.informe.filter(r => r.vivo && Math.abs(Math.sin(r.ang)) > 0.14);
    const debeVolver = ef.tipo !== 'salida' && !['guirnalda', 'trampolin', 'newton', 'apretar'].includes(ef.id);
    const mal = nan || (debeVolver && (lejos.length || chuecas.length));
    if (mal) fallos++;
    console.log(`${mal ? '✗' : '✓'} ${ef.id.padEnd(10)} ${car ? 'caricatura' : 'realista  '} ${String(ms).padStart(5)} ms  ${res.cuadros.length} cuadros` +
      (nan ? '  NaN' : '') + (lejos.length ? `  lejos:${lejos.map(r => `${r.ch}(${(r.dx / u).toFixed(2)},${(r.dy / u).toFixed(2)})`).join(' ')}` : '') +
      (chuecas.length ? `  chuecas:${chuecas.map(r => `${r.ch}${(r.ang * 57.3).toFixed(0)}°`).join(' ')}` : ''));
    if (salida && (car === 0 || ef.id !== 'x')) {
      const cols = 4, filas = 3, n = cols * filas, w = 480, h = 270;
      const hoja = createCanvas(w * cols, h * filas), hc = hoja.getContext('2d');
      const cv = createCanvas(res.ancho, res.alto), ctx = cv.getContext('2d');
      for (let k = 0; k < n; k++) {
        const i = Math.round((k / (n - 1)) * (res.cuadros.length - 1));
        dibujarCuadro(ctx, res, i, { fondo: '#ff2a1a', tinta: '#111' });
        hc.drawImage(cv, (k % cols) * w, Math.floor(k / cols) * h, w, h);
        hc.fillStyle = '#fff'; hc.font = '16px sans-serif'; hc.fillText((i / res.fps).toFixed(2) + ' s', (k % cols) * w + 8, Math.floor(k / cols) * h + 20);
      }
      fs.writeFileSync(path.join(salida, `${ef.id}-${car ? 'caricatura' : 'realista'}.png`), hoja.toBuffer('image/png'));
    }
  }
}
console.log(fallos ? `\n${fallos} con problemas` : '\nTodo bien');
process.exitCode = fallos ? 1 : 0;
