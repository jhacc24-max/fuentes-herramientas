# Plantilla de video: celular 3D con las pantallas de tu app

Hace videos promocionales de una app en 9:16 (WhatsApp, Reels, TikTok) o 16:9 (YouTube, web):
un celular en 3D que gira, cambia de pantalla con transiciones, recibe toques, avisos y confeti,
y textos que salen desde su costado. Termina con tu marca y tu contacto.

Sirve para cualquier rubro: solo cambias las capturas y un archivo JSON.
Todo es libre: Python + Pillow + numpy + FFmpeg, fuentes con licencia OFL y música hecha por código.
No necesita navegador, GPU ni claves.

## Probar en 3 pasos

```bash
git clone --depth 1 <url-de-este-repo> video && cd video
pip install -r requirements.txt          # y FFmpeg: winget install Gyan.FFmpeg (Windows) · apt install ffmpeg (Linux)
python ejemplo/generar_pantallas.py      # pantallas de una tienda ficticia
python plantilla/video.py ejemplo/config.json ejemplo.mp4
```

Revisa un momento sin hacer todo el video:

```bash
python plantilla/video.py ejemplo/config.json vista.png --cuadro 12.5
python plantilla/video.py ejemplo/config.json tramo.mp4 --desde 8 --hasta 16
```

## Tu propio video

1. Saca capturas verticales de tu app (cualquier celular; se ajustan a 780 × 1688).
2. Copia `ejemplo/config.json` como `mi-video.local.json` (ese nombre no se sube a GitHub).
3. Cambia marca, colores, escenas, textos y cierre. Tu nombre y teléfono van solo ahí.
4. Revisa 3 o 4 cuadros con `--cuadro`, luego genera el video.

Las posiciones (toques, focos, conteos) se dan en píxeles de una pantalla de 780 × 1688,
o en fracciones (`0.5` = mitad). Para ubicarlas, abre tu captura ajustada a ese tamaño.

## El config

| Campo | Qué hace |
|---|---|
| `formato` | `vertical` (1080 × 1920) o `horizontal` (1920 × 1080) |
| `tema` | `oscuro` o `claro`; `colores` cambia cualquier color del tema |
| `fuentes` | `titulo`, `marca`, `sub`, `ui`, `ui_medio` como `Archivo.ttf@peso` |
| `marca` | `nombre`, `resaltar` (letras en color de acento), `eslogan`, `logo` (PNG; sin logo sale la inicial) |
| `intro.duracion` | segundos del logo inicial |
| `escenas[]` | una por pantalla (ver abajo) |
| `cierre` | `duracion`, `llamado`, `nombre`, `telefono`, `web` (lo vacío no se muestra) |
| `musica` | `activar`, `bpm`, `volumen`, o `archivo` propio (con derechos de uso) |
| `velocidad_texto` | 1.5 por defecto; más alto = palabras más lentas |

Cada escena:

| Campo | Qué hace |
|---|---|
| `pantalla`, `duracion` | captura y segundos |
| `lado` | dónde va el texto: `izquierda`, `derecha`, `arriba`, `abajo`, `centro` (el celular se aparta al otro lado) |
| `titulo`, `sub` | líneas de texto; `*palabra*` sale en color de acento |
| `entrada` | `capas` (se arma por franjas), `plano` (guías rosadas de espacio y el contenido entra escalonado; `margen_guias`, `color_guias`), `circulo` (desde el último toque), `hoja` (sube), `fundido` |
| `giro` | `true`: el celular da una vuelta completa al entrar |
| `toques` | `[{x, y, t}]` pulso en la pantalla y el celular cede |
| `focos`, `destellos` | resaltar o pasar luz sobre un recuadro |
| `conteos` | números que cuentan desde 0 (`borrar` quita el número de la captura) |
| `chips` | pastillas con texto (`¡Leído!`, `Sin señal`…) |
| `aviso` | notificación que baja (pago, pedido) con monto que cuenta |
| `escaneo` | láser sobre un recuadro y marco verde al leer |
| `caja` | caja de producto 3D al costado con etiqueta y QR opcional |
| `tarjeta` | hoja 3D (Excel, ticket) que sale del celular con barras; se ve mejor con `lado` `arriba` o `abajo` |
| `burbuja` | mensaje que sale de un punto y vuela a una esquina (WhatsApp, correo) |
| `festejo` | `confeti` o `chispas` en un momento |

Los sonidos (whoosh, pop, ding, tada) se ponen solos en cada transición, toque, aviso y festejo.

## Licencias

- Código: MIT (`LICENSE`).
- Fuentes: Bricolage Grotesque e Inter, SIL Open Font License 1.1 (`fuentes/OFL-*.txt`).
- Música y sonidos: generados por `plantilla/musica.py`, sin material de terceros.
