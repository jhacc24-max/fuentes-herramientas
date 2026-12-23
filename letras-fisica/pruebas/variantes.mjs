// Prueba de robustez: textos y formatos distintos; avisa si algo explota, da NaN o no vuelve a su sitio.
import { createRequire } from 'node:module';
import { EFECTOS, simular } from '../letras-fisica.js';
const require = createRequire(import.meta.url);
let lz; try { lz = require('@napi-rs/canvas'); } catch { console.error('Falta @napi-rs/canvas: npm i'); process.exit(1); }
const med = lz.createCanvas(9, 9).getContext('2d');
const casos = [
  { texto: 'Hola mundo', formato: '9:16' }, { texto: 'SLIDE\nCLUB', formato: '1:1' },
  { texto: 'gelatina', formato: '4:5', recorrido: 1.5 }, { texto: 'OK', formato: '16:9', recorrido: 0.4, peso_: 1, suavizado: 0 },
  { texto: 'Ñandú 2026', formato: '16:9', caricatura: 0.5, peso_: 0 },
];
let mal = 0;
for (const ef of EFECTOS) for (const c of casos) {
  const r = simular({ ...c, efecto: ef.id, fuente: 'sans-serif' }, med);
  const nan = r.cuadros.some(q => q.L.some(t => t && t.some(v => !Number.isFinite(v))));
  const debe = ef.tipo !== 'salida' && !['newton', 'guirnalda'].includes(ef.id);
  const lejos = r.informe.filter(x => x.vivo && (Math.abs(x.dx) > r.u * 0.35 || Math.abs(x.dy) > r.u * 0.4 || Math.abs(Math.sin(x.ang)) > 0.45));
  if (nan || (debe && lejos.length)) { mal++; console.log('✗', ef.id, JSON.stringify(c), nan ? 'NaN' : lejos.map(x => `${x.ch}(${(x.dx / r.u).toFixed(1)},${(x.dy / r.u).toFixed(1)},${(x.ang * 57.3).toFixed(0)}°)`).join(' ')); }
}
console.log(mal ? `${mal} casos con problemas` : 'Variantes: todo bien');
