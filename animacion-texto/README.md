# Animación de texto · 37 efectos

Dos archivos propios, sin dependencias ni red (unos 10 KB con gzip, MIT): `texto-animado.css` y `texto-animado.js`.
Sirven en web, PWA, Android con WebView o Capacitor y Windows con PWA, Tauri o Electron.

## Usar

Copia los dos archivos al proyecto (por ejemplo `public/vendor/`), sin CDN:

```html
<link rel="stylesheet" href="/vendor/texto-animado.css">
<script src="/vendor/texto-animado.js" defer></script>

<h1 data-ta="rise">Tu pedido llegó</h1>
```

En React, Vue o Vite: `import './vendor/texto-animado.css'; import './vendor/texto-animado.js';`
y en lo que aparece después: `window.TA.init(contenedor)`.

- `data-ta-on="view|load|hover"` cuándo se anima (por defecto al verse en pantalla).
- `data-ta-loop="5000"` repetir cada 5 s · `data-ta-to="LISTO|ENVIADO"` palabras para gooey y retype.
- `data-ta="tachar" data-ta-to="S/ 36.00"` sobre el precio anterior: lo tacha y entra el nuevo; quedan los dos. Con un cupón: `TA.set(el, 'S/ 36.00', 'tachar')`. Colores: `--ta-of` (precio nuevo) y `--ta-raya`. Android y Windows nativos: `nativo-tachar.md` (sin compilar todavía).
- `data-ta-por="palabra"` en rise o blur: entra palabra por palabra.
- `TA.set(el, 'S/ 32.50')` cambia un número contando (odometer) · `TA.play(el, 'decode')` · `TA.stop(el)`.
- Color de acento: `--ta-acc` en `:root` o en el elemento.

Efectos: typewriter, decode, wave, glitch, shine, splitflap, blur, rise, stretch, outline, odometer, gooey,
drop, pop, flip, fold, tracking, marker, squiggle, block, shuffle, boil, neon, fallapart, swing, weight, skew,
extrude, retype, hop, split, echo, tachar y otros más del catálogo.

Respeta `prefers-reduced-motion`, deja el texto para lectores de pantalla y escapa el texto antes de insertarlo
(no le pases HTML).
