# fuentes-herramientas

Herramientas abiertas y gratis para estos trabajos:

- **fuentes-exactas**: dar con la fuente que se ve en una página, código o imagen, o con su equivalente gratis más cercano.
- **fuentes-a-medida**: editar una fuente libre (OFL) hasta que se parezca letra por letra, o convertir un logotipo en fuente o SVG.
- **letras-fisica**: 21 efectos donde las letras se mueven con física simulada (caer, rebotar, apretar, rodar, dominó, globo…), para web, apps y video MP4. Ver `letras-fisica/README.md`.
- **animacion-texto**: 36 efectos de texto en CSS y JS propios (títulos, precios que cuentan, estados), sin dependencias. Ver `animacion-texto/README.md`.
- **video-plantilla**: videos promocionales de una app con un celular 3D y sus capturas, en 9:16 o 16:9, desde un JSON. Ver `video-plantilla/README.md`.

Todo funciona comparando píxeles, sin IA y sin gastar tokens. Las instrucciones completas están en
`skills/fuentes-exactas/SKILL.md` y `skills/fuentes-a-medida/SKILL.md`.

## Instalar

```
git clone --depth 1 https://github.com/jhacc24-max/fuentes-herramientas
cd fuentes-herramientas
python3 -m pip install -r requirements.txt
# solo si vas a probar superresolución o Lens:
python3 -m pip install -r requirements-opcional.txt
```

Necesita Python 3.10 o más nuevo. Para tener fuentes contra las que comparar, bajar solo las familias que hagan falta de
google/fonts (sin bajar todo el repositorio):

```
git clone -q --depth 1 --filter=blob:none --sparse https://github.com/google/fonts.git gf
cd gf && git sparse-checkout set --no-cone "/ofl/*/METADATA.pb"     # luego filtrar por category y pedir los .ttf
```

## Qué hace cada script (carpeta `herramientas/`)

### Identificar la fuente
| Script | Para qué |
|---|---|
| `recortar_enderezar.py` | Recorta una línea de texto de una foto, la endereza (hasta ±35°) y con `--limpio` la deja en blanco sobre negro, aunque el fondo tenga tramas de color. `--oscuro` para texto oscuro. |
| `comparar_fuentes.py` | Escribe el texto con cada fuente de una carpeta (y varios pesos) y las ordena por parecido. Sirve para la lista corta. `--cursivas` incluye itálicas. |
| `comparar_letras.py` | Compara letra por letra a tamaño real y dice qué corregir (más alta, más ancha, trazo más grueso). Es el puntaje para decidir. `--hoja` guarda la superposición. |
| `hoja_comparacion.py` | Una sola imagen con el recorte y las mejores candidatas, para elegir a ojo. |
| `probar_superresolucion.py` | Prueba si agrandar una imagen chica (Lanczos, FSRCNN, EDSR, Real-ESRGAN) ayuda, comparando contra una versión en alta. En las pruebas no ayudó. |
| `lens_local.py` | Corre el modelo Lens (github.com/mixfont/lens) sobre un recorte. Ojo: la licencia de Lens es solo para uso no comercial. |

### Editar la fuente
| Script | Para qué |
|---|---|
| `afinar_letras.py` | Ajusta solo el ancho, el alto y el espacio de cada letra hasta parecerse al recorte. |
| `redondear_curvas.py` | Vuelve más redondas las curvas cuadradas (o, c, e, B, a, b). |
| `curvar_F.py` | Redibuja la F con la esquina de arriba curva. |
| `ajustar_alturas.py` | Cambia la altura de las minúsculas o de una letra (ej. t tan alta como las mayúsculas). |
| `ejemplo_modificar_R.py` | Ejemplo de cómo mover puntos de una letra con fontTools y renombrar la fuente. |
| `hoja_original_replica.py` | Hoja final: original en color junto a la réplica sobre el mismo fondo. `--oscuro` para logos de color sobre blanco. |

### Logotipos
| Script | Para qué |
|---|---|
| `logo_a_fuente.py` | Traza cada letra de un logo y la mete en una fuente libre renombrada: al escribir el texto sale el logo. Corta solos los huecos de A, O, B. |
| `trazar_logo_svg.py` | Traza un logo a SVG y guarda una vista previa. |

## Reglas

- Partir siempre de fuentes libres (OFL, Apache) y ponerle otro nombre a la fuente editada; revisar si la licencia
  reserva el nombre (*Reserved Font Name*).
- Un logotipo ajeno es marca registrada: replicarlo solo para pruebas internas, nunca publicarlo como propio.
  Si existe el logo oficial en vector, usar ese.
- Este repositorio no guarda imágenes de prueba, recortes ni fuentes generadas (ver `.gitignore`).
