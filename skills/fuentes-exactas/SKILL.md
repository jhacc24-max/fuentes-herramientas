---
name: fuentes-exactas
description: Úsala cuando haya que poner en una página o app la misma letra que se ve en otra página, código, diseño o imagen (captura, foto, logo). Lee el nombre real de la fuente cuando hay código; si solo hay imagen, la identifica comparando píxeles con fuentes gratis, sin gastar tokens en pruebas a ojo.
---

# Fuentes exactas

Objetivo: dar con la fuente correcta (o su equivalente gratis más cercano) gastando pocos tokens.
Regla de oro: **nunca adivinar la fuente mirando una captura** si existe código o página de donde leerla.

## Herramientas
Los scripts están en el repositorio privado de F: https://github.com/jhacc24-max/fuentes-herramientas
```
git clone --depth 1 https://github.com/jhacc24-max/fuentes-herramientas
pip install -r fuentes-herramientas/requirements.txt
```
Correr los scripts desde `fuentes-herramientas/herramientas/`. Si no se puede clonar (sin acceso a GitHub o al repositorio),
decírselo a F y pedir que dé acceso a esa sesión; no reescribir los scripts de memoria.

## 1. Hay página, URL o código → leer el nombre real
1. Código local: `grep -rnE "font-family|@font-face|fonts.googleapis|fontsource|\.woff2?" src/ styles/ *.css`
2. Página publicada (sin navegador): `curl -sL URL | grep -oE "font-family:[^;]+|fonts.googleapis.com/css2?[^\"']+|[^\"' (]+\.woff2?" | sort -u`
   y lo mismo sobre cada CSS enlazado.
3. Con navegador (Playwright o el navegador de la sesión), lo que de verdad se dibuja:
   `getComputedStyle(el).fontFamily` y `[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight+' '+f.style)`.
   El primer nombre de la pila que esté cargado es la fuente real; anota también peso (400/600…), ancho y `letter-spacing`.
4. Sigue al paso 3 de esta skill.

## 2. Solo hay imagen → identificar por píxeles (sin IA, casi sin tokens)
Herramientas: ver la sección Herramientas (repositorio en GitHub).
1. **Recortar y enderezar** cada línea de texto por separado:
   `python3 recortar_enderezar.py foto.jpg x0,y0,x1,y1 linea1.png --limpio` (añade `--oscuro` si el texto es oscuro).
   Coordenadas en píxeles de la imagen original (si la vista estaba reducida, multiplicar por el factor).
   `--limpio` usa el canal mínimo RGB (`--umbral 170`): separa el texto blanco de fondos con tramas o puntos de color
   (tarjetas, empaques). Endereza buscando el ángulo entre ±35° (fotos de tarjeta inclinadas).
   Revisar el recorte limpio: si queda un trozo de ícono o borde, recortarlo antes de comparar.
1b. **Imagen chica o borrosa (menos de ~60 px de alto por letra)**: lo que más mejora el resultado es conseguir la imagen
   en alta (logo oficial, web de la marca, PDF). Agrandarla no la reemplaza: en la prueba de la tarjeta Interbank,
   Lanczos x4, FSRCNN y EDSR dieron igual (0,80 contra la versión en alta) y Real-ESRGAN dio peor (0,73), porque
   inventa textura y deforma letras. Agrandar con Lanczos ya lo hace `logo_a_fuente.py --escala`. Para probar
   modelos nuevos de superresolución: `probar_superresolucion.py chica.png alta_mascara.png`.
   Con la imagen en alta, el mismo método dio: VISA 0,98 por letra (antes 0,86) e Interbank 0,89 trazado.
   Logo de color sobre blanco: recortar con `--oscuro`.
2. **Elegir candidatas por categoría** (o todas las de una categoría: bajar primero solo los `METADATA.pb` con
   `git sparse-checkout set --no-cone "/ofl/*/METADATA.pb"` y filtrar por `category: "SANS_SERIF"`, ~780 familias, 1,5 GB) (sans humanista, geométrica, redondeada, condensada, serif, script, mono…) y bajarlas
   de Google Fonts sin bajar todo el repo:
   ```
   git clone -q --depth 1 --filter=blob:none --sparse https://github.com/google/fonts.git gf
   cd gf && git sparse-checkout set --no-cone "/ofl/magra/*.ttf" "/ofl/robotocondensed/*.ttf" ...   # 80–150 familias
   ```
3. **Puntuar** (solo para hacer la lista corta): `python3 comparar_fuentes.py linea1.png "Texto exacto" gf/ --top 15 [--cursivas]`
   (`--cursivas` incluye itálicas, útil en logos inclinados como VISA).
   Dibuja el texto con cada candidata (y pesos 300–800 si es variable), lo ajusta al recorte y da IoU y proporción.
   Orientación: ≥0,65 muy parecida · 0,50–0,65 misma familia de estilo · <0,50 probablemente logotipo o fuente rara.
4. **Mirar UNA sola hoja** con las 5–7 mejores: `python3 hoja_comparacion.py linea1.png "Texto" hoja.png f1.ttf f2.ttf:600 ...`
   (`:600` = peso para fuentes variables; `--fondo` y `--tinta` en hex para imitar los colores). Elegir viendo esa hoja,
   fijándose en letras delatoras: a, g, R, G, Q, y, t, terminaciones y ancho.
4b. **Diagnóstico letra por letra** con la ganadora: `python3 comparar_letras.py linea1.png "Texto" fuente.ttf[:peso] [--hoja]`.
   Compara cada letra a resolución nativa y dice qué corregir: "más alta/baja", "más ancha/angosta", "trazo más grueso/delgado".
   Usar ESTE puntaje para decidir y verificar ediciones: `comparar_fuentes` estira el texto a 60 px y castiga
   las fuentes ya ajustadas letra por letra (en Interbank bajó de 0,67 a 0,59 mientras por letra subía de 0,67 a 0,70).
   Detalles que casi siempre delatan la diferencia: curvas de C, O, B, A, E (cuadradas o redondas), esquinas (F con curva),
   altura de x, altura de la t, ancho de t, r y b, espacio entre letras y grosor del trazo.
5. Si el puntaje es bajo, hay pocas letras, o las letras tienen formas que ninguna fuente tiene (una R abierta, letras unidas):
   **es un logotipo dibujado**, no una fuente. Decirlo claro y pasar a la skill `fuentes-a-medida` (trazado SVG).

### Opciones con modelo de IA (opcionales, comparar antes de usar)
| Opción | Qué es | Pros | Contras |
|---|---|---|---|
| Comparación por píxeles (esta skill) | Scripts propios con Pillow + numpy | Gratis, abierto, rápido, cualquier fuente que bajes | Hay que elegir candidatas por categoría |
| Lens (github.com/mixfont/lens), script `lens_local.py` | ResNet18, 1.000+ familias / 5.000+ variantes, pesos en el repo (47 MB) | Da candidatas sin elegirlas a mano | Licencia **solo no comercial** (uso comercial pide permiso); necesita PyTorch y Tesseract; ejecutar código de terceros requiere el OK del usuario |
| font-classify (Storia, ~3.000 Google Fonts) | Clasificador, pesos en Hugging Face | Muchas familias | Sin cambios desde marzo 2024; Hugging Face puede estar bloqueado en la nube |
| Webs gratis (Font Squirrel Matcherator, WhatFontIs, buscador de Mixfont) | Uso manual por el usuario | Cero instalación | No abiertas; el usuario sube la imagen |
En la prueba CMR (foto pequeña y borrosa) Lens falló: propuso Madimi One para el texto y Chelsea Market para CMR; la comparación por píxeles sobre todas las sans de Google encontró Gemunu Libre (0,71). Lens rinde mejor con texto nítido y grande.
Mejor combinación: el modelo (si está permitido) propone 10–20 nombres → `comparar_fuentes.py` decide con números.

Resultados de prueba (foto de tarjeta, solo uso interno): "Banco Falabella" → Gemunu Libre editada, 0,78 por letra;
"Interbank" → Anek Latin 500 editada, 0,70 por letra con la foto chica; con la imagen en alta, Blinker SemiBold editada (t sin travesaño a la izquierda y alta como la b, I alta) 0,82; "CMR" y "VISA" → logotipos, ninguna fuente pasa de 0,49.

## 3. ¿Es gratis? → usarla bien
- Comprobar en Google Fonts o Fontsource (`https://api.fontsource.org/v1/fonts?family=Nombre`).
- Preferir auto-alojar (más rápido y sin rastreo): `npm i @fontsource-variable/<id>` (o `@fontsource/<id>` si no es variable),
  e importar solo los pesos usados. Sin npm: descargar el woff2 y servirlo con `@font-face` + `font-display: swap`.
- Copiar también peso, ancho, `letter-spacing` y `line-height` del original; muchas "fuentes que no se parecen" son solo peso o tracking distinto.

## 4. ¿Es de pago? → equivalente gratis (punto de partida; confirmar con `comparar_fuentes.py`)
| De pago | Gratis más cercana | Nota |
|---|---|---|
| Helvetica / Helvetica Neue | Inter, Arimo | Arimo mide igual que Arial |
| Arial | Arimo | mismas métricas |
| SF Pro (Apple) | Inter | |
| Segoe UI | Open Sans, Noto Sans | |
| Futura | Jost | inspirada en Futura |
| Gotham | Montserrat | |
| Proxima Nova | Figtree, Montserrat | |
| Avenir / Avenir Next | Nunito Sans, Figtree | |
| Circular | DM Sans, Plus Jakarta Sans | |
| Myriad Pro | PT Sans, Source Sans 3 | |
| Frutiger | Hind, Assistant | |
| DIN | Barlow, Barlow Semi Condensed | |
| Gill Sans | Cabin | |
| Times New Roman | Tinos | mismas métricas |
| Georgia | Gelasio | mismas métricas |
| Garamond | EB Garamond | |
| Baskerville | Libre Baskerville | |
| Didot / Bodoni | Playfair Display, Bodoni Moda | |
| Calibri / Cambria | Carlito / Caladea | mismas métricas |
| Courier New | Cousine | mismas métricas |
Si ninguna llega a ~0,60 en el puntaje, usar la skill `fuentes-a-medida`.

## Ahorro de tokens
- No leer ni pegar archivos de fuentes; trabajar con los números del script.
- Abrir una sola hoja de comparación, no una imagen por fuente.
- Guardar la tabla de puntajes en el proyecto (`docs-base/` o notas) para no repetir la búsqueda.

## Respeto de marcas
Replicar la letra de una marca registrada es solo para pruebas internas; no publicar logos ni textos que se hagan pasar por otra marca.
