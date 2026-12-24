# letras-fisica

Efectos de letras que se mueven con **física simulada de verdad**: cada letra tiene masa, rebote, roce y blandura,
y un motor de física resuelve el movimiento cuadro por cuadro. No hay curvas dibujadas a ojo: solo se elige de dónde
parten las letras y qué objeto las empuja, aprieta o sostiene (un piso, un dedo, un hilo, una lona, un imán).

- **21 efectos** listos, cada uno en modo **realista** y modo **caricatura**.
- **Web y apps (PWA, Android y Windows por el navegador)**: una línea de código y se arma solo.
- **Video**: MP4 en 16:9, 9:16 (Reels), 1:1 y 4:5 (carrusel) con un comando.
- **Curvas**: la transformación de cada letra en cada cuadro, en JSON, para usarlas en otro programa.
- **Catálogo** (`index.html`): ver todos en vivo, cambiar la palabra y ajustar el movimiento.
- Código propio, sin dependencias en el navegador, MIT. Sin claves, sin servidor y sin gastar tokens al usarlo.

## Usar en una página o app

```html
<h1 data-lf="rebotar">BOUNCE</h1>
<script type="module" src="letras-fisica/letras-fisica.js"></script>
```

Se arma solo cuando el título se ve en pantalla. Atributos opcionales: `data-lf-caricatura="0.5"`,
`data-lf-recorrido="1.2"`, `data-lf-bucle="1"`. Desde JavaScript:

```js
import { montar } from './letras-fisica/letras-fisica.js';
montar(document.querySelector('h1'), { efecto: 'apretar', caricatura: 0.3, letras: [2, 3] });
```

El texto queda accesible (`aria-label`) y con `prefers-reduced-motion` se muestra quieto. Toma la fuente y el color del
elemento, así que respeta el modo claro y el oscuro de la app.

## Sacar video o curvas

```
cd letras-fisica
npm i                       # instala @napi-rs/canvas (solo para video, PNG o pruebas)
node exportar.mjs --lista
node exportar.mjs --efecto rebotar --texto BOUNCE --salida rebote.mp4
node exportar.mjs --efecto apretar --texto "SQUEEZE" --formato 9:16 --fondo "#0f3d2a" --tinta "#f3ead2" --caricatura 0.4 --salida apretar.mp4
node exportar.mjs --efecto caer --texto "SLIDE\nCLUB" --curvas caer.json --png cuadros/
```

El MP4 necesita `ffmpeg` en el PATH. Opciones: `--formato 16:9|9:16|1:1|4:5`, `--caricatura 0..1`, `--recorrido 0.4..1.5`,
`--retraso` (segundos entre letras), `--pesado 0..1`, `--suavizado 0..1`, `--material`, `--letras 0,2,3`,
`--fuente archivo.woff2`, `--fondo`, `--tinta`, `--objetos no`, `--fps`, `--semilla`.
El catálogo tiene un botón que copia este comando con lo que elegiste.

## Los 21 efectos

| id | Nombre | Tipo | Material | Qué pasa |
|---|---|---|---|---|
| `caer` | Caer | entrada | madera | Las letras caen desde arriba, golpean el piso, rebotan un poco y se asientan. |
| `rebotar` | Rebotar | acento | tenis | La letra elegida cae como una pelota y rebota cada vez más bajo hasta quedarse quieta. |
| `apretar` | Apretar | acento | esponja | Un dedo aprieta las letras elegidas como una esponja: se aplastan, se ensanchan y vuelven. |
| `deslizar` | Deslizar | entrada | madera | Entran resbalando por el piso desde la izquierda; el roce las frena justo en su sitio y las altas se mecen al parar. |
| `rodar` | Rodar | entrada | goma | Cada letra entra rodando como una rueda desde la derecha y se detiene derecha en su lugar. |
| `lanzar` | Lanzar | entrada | madera | Las letras vuelan en arco desde abajo a la izquierda, giran en el aire y caen en su sitio. |
| `columpio` | Columpiarse | entrada | carton | Cada letra cuelga de dos hilos, se suelta inclinada y se columpia hasta quedar quieta. |
| `liga` | Estirar como liga | entrada | goma | Cuelgan de una liga elástica: bajan estiradas, rebotan hacia arriba y se calman en su sitio. |
| `derramar` | Derramar | salida | madera | La tabla donde están las letras se inclina; cuando vence el roce, resbalan y caen por el borde. |
| `globo` | Globo | entrada | globo | Letras de globo con helio: suben desde el nudo, tensan el hilo y se mecen con la brisa. |
| `reventar` | Inflar y reventar | salida | globo | Cada letra se infla como globo, tiembla por la presión y revienta en pedazos que caen. |
| `gelatina` | Gelatina | acento | gelatina | Un golpe en la mesa recorre la palabra: cada letra salta un poco y tiembla como gelatina. |
| `apilar` | Apilar y derrumbar | salida | madera | Caen una sobre otra formando una torre en el centro; un empujón arriba y la torre se derrumba. |
| `doblar` | Doblar papel | entrada | carton | Letras de cartón echadas hacia atrás que se levantan desde su bisagra, pasan un poco y se acomodan. |
| `iman` | Imán | entrada | madera | Vista desde arriba: las letras sueltas sobre la mesa son atraídas por imanes, se alinean y se pegan de golpe. |
| `sacudir` | Sacudir | acento | madera | Las letras están en una caja de imprenta con separadores; la caja se sacude y ellas saltan y traquetean. |
| `domino` | Dominó | salida | madera | Cada letra va sobre una ficha delgada de pie; un empujón a la primera y caen en cadena. |
| `newton` | Péndulo de Newton | bucle | metal | Letras colgadas que se tocan: suelta la primera, el golpe viaja por todas y sale la última. |
| `trampolin` | Trampolín | entrada | carton | Caen sobre una lona elástica que se hunde, las lanza de nuevo y termina sosteniéndolas. |
| `viento` | Viento | bucle | madera | Letras montadas sobre resortes en la base: una ráfaga las inclina en ola y vuelven solas. |
| `guirnalda` | Guirnalda | entrada | carton | Una cuerda tensa se suelta y cae en curva con las letras colgadas, que se mecen hasta parar. |

Tipos: **entrada** (terminan formando la palabra), **acento** (la palabra ya está y reacciona), **salida** (la palabra
se va o se desarma), **bucle** (movimiento que se puede repetir).

## Controles

| Opción | Qué cambia |
|---|---|
| `caricatura` 0–1 | 0 es física real. Hacia 1: más blando, aplasta y estira según la velocidad, más tiempo en el aire. |
| `recorrido` | Cuánto caen, viajan, se estiran o se aprietan. |
| `retraso` | Segundos entre una letra y la siguiente. |
| `peso_` 0–1 | Más pesado rebota menos y el aire lo frena menos. |
| `suavizado` 0–1 | Roce del aire y amortiguación de lo blando. |
| `material` | madera, cartón, metal, goma, pelota de tenis, esponja, gelatina, globo. |
| `letras` | Índices de las letras que se mueven (las demás quedan quietas pero chocan). |
| `escalaReal` | Alto real de la letra en metros (0,4 por defecto): fija la escala de la gravedad. |

## Cómo funciona la física

- **Dinámica por posiciones (PBD/XPBD) con subpasos**: 10 subpasos por cuadro a 60 fps. Es el método de los motores
  de juegos actuales para cuerdas y cuerpos blandos, estable y rápido.
- **Coincidencia de forma** (Müller 2005): cada letra es un polígono de puntos que quiere volver a su forma. Rígida
  para madera y metal; blanda para esponja, gelatina, goma, pelota y globo, con su **frecuencia propia** en Hz para que
  la blandura no dependa de los subpasos. La esponja pierde volumen al apretarla; la gelatina lo conserva.
- **Choques con impulsos**: rebote (coeficiente de restitución por material) y roce de Coulomb. Un contacto promedio
  por par de cuerpos para que caigan parejo, y roce que vuelca a las letras altas cuando debe.
- **Cuerdas, ligas, resortes y cadenas** (lona de trampolín, guirnalda) con XPBD.
- **Tiro calibrado**: en deslizar, rodar y lanzar se simula la escena completa, se mide dónde quedó cada letra y se
  corrige solo el impulso inicial (como repetir un tiro hasta acertar). La física del recorrido no se toca.
- Gravedad real: 9,81 m/s² escalada con el alto real de la letra.

### Por qué un motor propio
Se revisaron Matter.js, Rapier y planck.js (Box2D): son muy buenos pero solo hacen **cuerpos rígidos**; apretar,
gelatina, pelota o globo necesitan cuerpos blandos. GSAP, Motion, Remotion y Theatre.js animan con curvas, no simulan.
Un motor pequeño hecho para letras (unas 500 líneas) da las dos cosas y no agrega dependencias.

## Pruebas

```
npm run probar      # 21 efectos x realista y caricatura: sin NaN, y las entradas y acentos terminan en su sitio
npm run variantes   # otros textos y formatos (vertical, dos líneas, minúsculas)
node pruebas/probar.mjs revision/          # además guarda hojas de cuadros para mirarlas
node pruebas/tira.mjs tira.png caer rebotar:c   # una fila de cuadros por efecto
```

### Límites conocidos
- Letras muy angostas (l, i, I, 1) pueden quedar de costado en **deslizar**, **lanzar** y **sacudir**: es lo que
  haría una pieza real así de delgada. Baja `recorrido` o usa otro efecto.
- En formato **vertical** las letras son chicas y caen desde más alto en metros, así que **trampolín** y **lanzar**
  rebotan más fuerte; baja `recorrido` o la `escalaReal`.
- **Rodar** tarda 1 a 2 segundos en calcularse porque calibra el tiro de cada letra.
- **Guirnalda** termina con la palabra en curva (la cuerda cuelga) y **Newton** queda en movimiento: así son.

## Archivos

| Archivo | Qué es |
|---|---|
| `motor.js` | Motor de física (sin dependencias). |
| `efectos.js` | Los 21 efectos: cada uno arma su escena. |
| `dibujo.js` | Mide las letras, toma los cuadros y los dibuja en canvas. |
| `letras-fisica.js` | API: `simular`, `montar`, `reproducir`, `curvas`, y el arranque automático con `data-lf`. |
| `exportar.mjs` | Video MP4, cuadros PNG y curvas JSON desde la terminal. |
| `index.html` | Catálogo y panel para ver y ajustar los efectos. |
| `fuentes/` | Bricolage Grotesque ExtraBold y su versión estrecha (OFL), subconjunto latino. |
| `pruebas/` | Pruebas automáticas y hojas de cuadros. |

Licencia: MIT (código) y OFL 1.1 (fuente).
