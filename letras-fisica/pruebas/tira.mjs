// Tira de cuadros: una fila por efecto (para revisar varios de una vez).
// Uso: node pruebas/tira.mjs salida.png efecto[:caricatura] ...
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import { simular, dibujarCuadro } from '../letras-fisica.js';
const require = createRequire(import.meta.url);
let lienzo;
try { lienzo = require('@napi-rs/canvas'); } catch { console.error('Falta @napi-rs/canvas: npm i'); process.exit(1); }
const { createCanvas, GlobalFonts } = lienzo;
const aqui = path.dirname(fileURLToPath(import.meta.url));
GlobalFonts.registerFromPath(path.join(aqui, '../fuentes/Bricolage-ExtraBold.woff2'), 'Bricolage');
const [salida, ...lista] = process.argv.slice(2);
const cols = 8, w = 300, h = 169;
const hoja = createCanvas(w * cols, h * lista.length), hc = hoja.getContext('2d');
lista.forEach((it, fila) => {
  const [ef, mod] = it.split(':');
  const res = simular({ efecto: ef, texto: 'LETRAS', caricatura: mod ? 1 : 0, fuente: 'Bricolage' }, createCanvas(9, 9).getContext('2d'));
  const cv = createCanvas(res.ancho, res.alto), ctx = cv.getContext('2d');
  for (let k = 0; k < cols; k++) {
    const i = Math.round((k / (cols - 1)) * (res.cuadros.length - 1) * 0.75);
    dibujarCuadro(ctx, res, i, { fondo: fila % 2 ? '#1d3b2a' : '#f2efe6', tinta: fila % 2 ? '#f2efe6' : '#111' });
    hc.drawImage(cv, k * w, fila * h, w, h);
    hc.fillStyle = '#e33'; hc.font = '13px sans-serif'; hc.fillText(`${it} ${(i / res.fps).toFixed(2)}s`, k * w + 5, fila * h + 14);
  }
});
fs.writeFileSync(salida, hoja.toBuffer('image/png'));
