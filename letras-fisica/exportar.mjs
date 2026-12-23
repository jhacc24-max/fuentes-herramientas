#!/usr/bin/env node
/*! exportar.mjs · letras-fisica · saca el efecto como video MP4, cuadros PNG o curvas JSON · MIT
   Necesita Node 18+, @napi-rs/canvas (npm i) y ffmpeg en el PATH (solo para MP4).
   Ejemplos:
     node exportar.mjs --efecto rebotar --texto BOUNCE --salida rebote.mp4
     node exportar.mjs --efecto apretar --texto "SQUEEZE" --formato 9:16 --fondo "#0f3d2a" --tinta "#f3ead2" --salida apretar.mp4
     node exportar.mjs --efecto caer --texto HOLA --curvas caer.json         (solo curvas, sin video)
     node exportar.mjs --lista                                              (ver los efectos) */
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import { EFECTOS, simular, dibujarCuadro, curvas } from './letras-fisica.js';

const require = createRequire(import.meta.url);
const aqui = path.dirname(fileURLToPath(import.meta.url));
const arg = {};
for (let i = 2; i < process.argv.length; i++) {
  const k = process.argv[i];
  if (!k.startsWith('--')) continue;
  const v = process.argv[i + 1] && !process.argv[i + 1].startsWith('--') ? process.argv[++i] : true;
  arg[k.slice(2)] = v;
}
if (arg.lista || arg.ayuda) {
  for (const e of EFECTOS) console.log(`${e.id.padEnd(10)} ${e.tipo.padEnd(8)} ${e.desc}`);
  process.exit(0);
}
let lienzo;
try { lienzo = require('@napi-rs/canvas'); } catch {
  console.error('Falta @napi-rs/canvas. Instálalo con:  npm i @napi-rs/canvas');
  process.exit(1);
}
const { createCanvas, GlobalFonts } = lienzo;
const fuente = arg.fuente || path.join(aqui, 'fuentes/Bricolage-ExtraBold.woff2');
GlobalFonts.registerFromPath(path.resolve(fuente), 'LetraExport');
const num = (v, d) => (v === undefined ? d : Number(v));
const op = {
  efecto: arg.efecto || 'rebotar', texto: String(arg.texto || 'BOUNCE').replace(/\\n/g, '\n'), formato: arg.formato || '16:9',
  fuente: 'LetraExport', peso: num(arg.peso, 800), fps: num(arg.fps, 60),
  caricatura: num(arg.caricatura, 0), recorrido: num(arg.recorrido, 1), suavizado: num(arg.suavizado, 0.5), peso_: num(arg.pesado, 0.5),
  retraso: arg.retraso !== undefined ? Number(arg.retraso) : null, material: arg.material || null,
  letras: arg.letras ? String(arg.letras).split(',').map(Number) : null, semilla: num(arg.semilla, 7),
};
const t0 = Date.now();
const res = simular(op, createCanvas(8, 8).getContext('2d'));
console.log(`Simulado ${res.efecto}: ${res.cuadros.length} cuadros en ${Date.now() - t0} ms`);
if (arg.curvas) {
  fs.writeFileSync(arg.curvas, JSON.stringify(curvas(res)));
  console.log('Curvas:', arg.curvas);
}
const est = { fondo: arg.fondo || '#ff2a1a', tinta: arg.tinta || '#111111', objetos: arg.objetos === undefined ? undefined : arg.objetos !== 'no' };
const cv = createCanvas(res.ancho, res.alto), ctx = cv.getContext('2d');
if (arg.png) {
  fs.mkdirSync(arg.png, { recursive: true });
  res.cuadros.forEach((_, i) => {
    dibujarCuadro(ctx, res, i, est);
    fs.writeFileSync(path.join(arg.png, `cuadro-${String(i).padStart(4, '0')}.png`), cv.toBuffer('image/png'));
  });
  console.log('Cuadros PNG en', arg.png);
}
if (arg.salida) {
  const espera = num(arg.pausa, 0.6), extra = Math.round(espera * res.fps);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${res.ancho}x${res.alto}`, '-r', String(res.fps), '-i', '-',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', String(arg.crf || 18), '-preset', 'medium', '-movflags', '+faststart', arg.salida], { stdio: ['pipe', 'inherit', 'inherit'] });
  ff.on('error', () => { console.error('No encontré ffmpeg en el PATH.'); process.exit(1); });
  const escribir = b => new Promise(r => (ff.stdin.write(b) ? r() : ff.stdin.once('drain', r)));
  for (let i = 0; i < res.cuadros.length + extra; i++) {
    dibujarCuadro(ctx, res, Math.min(i, res.cuadros.length - 1), est);
    await escribir(Buffer.from(ctx.getImageData(0, 0, res.ancho, res.alto).data.buffer));
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  console.log('Video:', arg.salida);
}
