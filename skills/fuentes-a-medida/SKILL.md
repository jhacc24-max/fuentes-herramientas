---
name: fuentes-a-medida
description: Úsala cuando ninguna fuente gratis se parece lo suficiente o el usuario quiere cambiar letras concretas (forma de la A, pierna de la R, espaciado), o cuando hay que replicar un logotipo dibujado. Parte de una fuente libre OFL, la edita con fontTools y Fontra, le pone otro nombre, o traza el logo a SVG.
---

# Fuentes a medida

Dos caminos. Elegir antes de empezar:
- **Texto que se va a escribir** (títulos, menús, párrafos) → fuente a medida (pasos A).
- **Logotipo** (pocas letras fijas, formas únicas, letras unidas) → trazado vectorial SVG (pasos B). Más exacto y más barato.

## Herramientas
Los scripts están en el repositorio privado de F: https://github.com/jhacc24-max/fuentes-herramientas
```
git clone --depth 1 https://github.com/jhacc24-max/fuentes-herramientas
pip install -r fuentes-herramientas/requirements.txt
```
Correr los scripts desde `fuentes-herramientas/herramientas/`. Si no se puede clonar (sin acceso a GitHub o al repositorio),
decírselo a F y pedir que dé acceso a esa sesión; no reescribir los scripts de memoria.

## A. Fuente a medida desde una OFL
1. **Base**: la mejor candidata de `fuentes-exactas` (`comparar_fuentes.py`). Debe ser libre: OFL (carpeta `ofl/` de google/fonts) o Apache/UFL.
   Revisar en su `OFL.txt` si declara *Reserved Font Name*: si lo hace, el nombre nuevo no puede contenerlo.
2. **Instancia estática** del peso elegido (más fácil de editar):
   ```python
   from fontTools.ttLib import TTFont; from fontTools.varLib import instancer
   instancer.instantiateVariableFont(TTFont("Nunito[wght].ttf"), {"wght": 700}).save("base700.ttf")
   ```
3. **Cambios con fontTools** (rápidos, repetibles, sin abrir editor). Ejemplo listo: `herramientas/ejemplo_modificar_R.py`
   (alarga la pierna de la R bajo la línea base, junta C‑M‑R y renombra). Patrones:
   - Mover puntos de un glifo: `g=f['glyf']['R']; g.coordinates[i]=(x+dx, y+dy); g.recalcBounds(f['glyf'])`.
   - Espaciado: `f['hmtx']['C']=(avance-70, lsb)`; kerning fino en la tabla GPOS o con `letter-spacing` en CSS.
   - Cambiar una letra entera por otra forma: dibujarla con `TTGlyphPen` o importar el SVG del contorno.
3b. **Ajuste fino automático** (orden recomendado; verificar cada paso con `comparar_letras.py`):
   - `afinar_letras.py recorte.png "Texto" base.ttf salida.ttf [--vueltas 2] [--sin-espacio]`: escala ancho y alto
     de cada letra y el espacio entre letras hasta parecerse al recorte (corrige altura de x, t y r angostas, b ancha).
   - `redondear_curvas.py entrada.ttf salida.ttf --letras oceBab --n 3.2 --fuerza 0.6`: vuelve más redondas las curvas
     cuadradas (superelipse → elipse). En letras con asta solo toca el lado de la curva; en B ambas panzas; en a solo la panza de abajo.
     No usar redondeo morfológico (engrosar y adelgazar): con radio mayor que medio trazo destroza las letras.
   - `curvar_F.py entrada.ttf salida.ttf [radio]`: esquina superior izquierda curva en la F (mismo método sirve para E, T).
   - `ajustar_alturas.py`: cambia altura de x o de ascendentes por tramos. Usar con cuidado: subir ascendentes a la
     altura de mayúsculas empeoró Falabella.
   - Letra con forma distinta (ej. t de Interbank: sin travesaño a la izquierda y tan alta como la b): mover sus puntos
     con fontTools (ver patrón del paso 3); subió la t de 0,58 a 0,77.
   - Ninguna fuente libre es idéntica: tras estas ediciones quedan diferencias de forma pequeñas (c, F, n en Falabella).
4. **Afinar a mano en Fontra** (editor abierto, en el navegador; desarrollo actual en github.com/fontra/fontra):
   `pip install fontra` → `fontra --launch filesystem ./carpeta` → abre `http://localhost:8000`.
   Lee TTF/OTF; guarda en UFO/designspace y exporta OTF. Para volver a TTF/WOFF2 usar fontmake o fontTools.
   (Alternativa de escritorio abierta: FontForge.)
5. **Nombre nuevo siempre** (tabla `name`: IDs 1, 3, 4, 6, 16, 21) y mantener la licencia OFL con el archivo; no vender la fuente sola.
6. **Verificar** con `comparar_fuentes.py` poniendo la base y la versión nueva en una carpeta: el puntaje debe subir.
   Mejor verificar con `comparar_letras.py` (por letra, resolución nativa). Mostrar al final
   `hoja_original_replica.py salida.png recorte_color.png "Texto" fuente.ttf [recorte2.png "Texto2" fuente2.ttf ...]`:
   original en color junto a la réplica sobre el mismo fondo (una hoja para todas las líneas).
   Con logos de color sobre fondo claro añadir `--oscuro` (la réplica sale en el color del texto).
7. **Para web**: `pip install brotli` y `pyftsubset nueva.ttf --flavor=woff2 --layout-features='*' --unicodes="U+0000-00FF,U+0100-017F"`
   (solo latín y acentos: archivo pequeño). Servir con `@font-face` y `font-display: swap`.

## B. Logotipo → fuente o SVG
**Logo a fuente (lo más exacto):** `python3 logo_a_fuente.py recorte.png "CMR" base.ttf salida.ttf "Nombre Nuevo"`
traza cada letra del logo y la mete como glifo en una fuente libre renombrada: al escribir "CMR" sale el logo
(prueba tarjeta CMR: parecido 0,94 contra 0,32 de la mejor fuente gratis). Cada letra debe ser una pieza separada en el recorte.
Opciones: `--canal-min` (fondos con trama de color), `--escala 10` (imagen chica), `--tolerancia 0.3–0.5`
(bordes rectos y limpios; 0,06 copia también el ruido), `--suavizar 1.0` (redondea el borde pixelado).
Los huecos de A, O, B, R, e se cortan solos (contornos interiores en sentido contrario); revisar que la A no salga rellena.
Prueba VISA: foto de 56 px con trama 0,86 por letra y bordes irregulares; con la imagen en alta 0,98 y bordes limpios.
Para trazar un logo de color sobre blanco, primero hacer el recorte en blanco sobre negro (ej. canal mínimo invertido).
Para cambiar una sola letra de forma concreta (ej. F con la esquina de arriba curva) ver `curvar_F.py`: redibuja el glifo con un pen de fontTools.

1. Si existe el logo oficial en vector (kit de prensa, SVG de la web, como los recursos de marca de Visa), usar ese: siempre es mejor que un trazado.
2. Si solo hay imagen: `python3 trazar_logo_svg.py recorte.png logo.svg [--oscuro] [--tolerancia 0.3 --escala 6]`
   (contornos con scikit-image; genera también `_vista.png`). Con imagen pequeña el trazo sale tosco: pedir una imagen más grande
   o redibujar sobre el trazo en Penpot/Inkscape. Para más calidad: Potrace o "Trazar mapa de bits" de Inkscape (abiertos).
3. Un logotipo ajeno es marca registrada: solo para pruebas internas, nunca publicarlo como propio.

## Cuándo parar
Si tras dos rondas el puntaje no sube de ~0,60 en texto corrido, decirlo y proponer: aceptar la candidata más cercana,
o redibujar las letras clave en Fontra a mano.
