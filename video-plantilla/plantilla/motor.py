"""Motor de animación por capas (Pillow + numpy). Genérico para cualquier app.

Curvas de movimiento, utilidades de imagen, fondo animado, efectos sobre la pantalla
(foco, destello, toque, círculo que revela), textos que acompañan al celular y partículas.
Las coordenadas de pantalla son de 780 × 1688 px (la captura del celular).
"""
import math
import os
import random
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from estado import S, RAIZ

SW, SH = 780, 1688   # tamaño de la pantalla del celular

# ---------- fuentes ----------
_fonts = {}
_BUSCAR = ['fuentes', os.path.join(RAIZ, 'fuentes'), '/usr/share/fonts/truetype', '/usr/share/fonts/opentype/inter',
           'C:/Windows/Fonts', '/Library/Fonts', '/System/Library/Fonts']


def _archivo(nombre):
    for d in [S.base] + _BUSCAR:
        d = d if os.path.isabs(d) else os.path.join(S.base, d)
        p = os.path.join(d, nombre)
        if os.path.exists(p):
            return p
    return None


def fuente(clave, tam):
    """clave: 'titulo', 'sub', 'ui'... o 'Archivo.ttf@700' (peso para fuentes variables)."""
    spec = S.fuentes.get(clave, clave)
    k = (spec, int(tam))
    if k in _fonts:
        return _fonts[k]
    nombre, _, peso = spec.partition('@')
    p = _archivo(nombre) or _archivo('DejaVuSans-Bold.ttf') or _archivo('dejavu/DejaVuSans-Bold.ttf')
    f = ImageFont.truetype(p, int(tam)) if p else ImageFont.load_default()
    if peso and p:
        try:
            ejes = f.get_variation_axes()
            vals = []
            for e in ejes:
                n = e['name'] if isinstance(e['name'], str) else e['name'].decode()
                if n.lower().startswith('weight'):
                    vals.append(max(e['minimum'], min(e['maximum'], float(peso))))
                elif n.lower().startswith('optical'):
                    vals.append(max(e['minimum'], min(e['maximum'], float(tam))))
                else:
                    vals.append(e['default'])
            f.set_variation_by_axes(vals)
        except (OSError, ValueError):
            pass  # no es variable: se usa tal cual
    _fonts[k] = f
    return f


# ---------- curvas ----------
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, d): return cl((t - t0) / d) if d > 0 else (1.0 if t >= t0 else 0.0)
def out_cubic(x): return 1 - (1 - x) ** 3
def in_cubic(x): return x ** 3
def in_out(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def out_back(x, s=1.70158):
    c3 = s + 1
    return 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2
def out_expo(x): return 1 if x >= 1 else 1 - 2 ** (-10 * x)
def lerp(a, b, x): return a + (b - a) * x


def xy_pant(p):
    """Punto en la pantalla: acepta píxeles (780 × 1688) o fracciones 0..1."""
    x, y = p
    return (x * SW if 0 <= x <= 1 and isinstance(x, float) else x, y * SH if 0 <= y <= 1 and isinstance(y, float) else y)


def rect_pant(r):
    a = xy_pant((r[0], r[1])); b = xy_pant((r[2], r[3]))
    return (int(a[0]), int(a[1]), int(b[0]), int(b[1]))


# ---------- imagen ----------
_cache = {}
def pantalla(ruta):
    """Carga una captura y la ajusta (cubrir) a 780 × 1688."""
    if ruta not in _cache:
        im = Image.open(S.ruta(ruta)).convert('RGBA')
        k = max(SW / im.width, SH / im.height)
        im = im.resize((max(SW, round(im.width * k)), max(SH, round(im.height * k))), Image.LANCZOS)
        x0, y0 = (im.width - SW) // 2, (im.height - SH) // 2
        _cache[ruta] = im.crop((x0, y0, x0 + SW, y0 + SH))
    return _cache[ruta]


def con_alfa(im, a):
    if a >= 1: return im
    im = im.copy()
    im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    return im


def pegar(fondo, capa, xy, alfa=1.0):
    """Pega una capa RGBA en (x, y) con opacidad, recortando a los bordes."""
    if alfa <= 0.003: return
    capa = con_alfa(capa, alfa)
    x, y = int(round(xy[0])), int(round(xy[1]))
    if x >= fondo.width or y >= fondo.height or x + capa.width <= 0 or y + capa.height <= 0: return
    fondo.alpha_composite(capa, dest=(max(0, x), max(0, y)), source=(max(0, -x), max(0, -y)))


def rellenar_interp(im, rect):
    """Borra un recuadro interpolando fila por fila entre sus bordes (sirve sobre degradados)."""
    a = np.array(im).astype(float)
    x0, y0, x1, y1 = rect
    t = np.linspace(0, 1, x1 - x0 + 1)[None, :, None]
    a[y0:y1, x0:x1 + 1] = a[y0:y1, x0:x0 + 1] * (1 - t) + a[y0:y1, x1:x1 + 1] * t
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), im.mode)


def mascara_redonda(w, h, r):
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    return m


def brillo_radial(r, color, alfa_max):
    d = 2 * r
    yy, xx = np.mgrid[0:d, 0:d]
    q = np.hypot(xx - r, yy - r) / r
    im = np.zeros((d, d, 4), np.uint8)
    im[..., :3] = color
    im[..., 3] = ((np.clip(1 - q, 0, 1) ** 2) * alfa_max).astype(np.uint8)
    return Image.fromarray(im, 'RGBA')


# ---------- fondo animado ----------
class Fondo:
    def __init__(self):
        W, H, c = S.W, S.H, S.col
        yy, xx = np.mgrid[0:H, 0:W]
        q = (xx / W * .35 + yy / H * .65)
        a, b = np.array(c['fondo1'], float), np.array(c['fondo2'], float)
        base = a[None, None] * (1 - q[..., None]) + b[None, None] * q[..., None]
        self.base = Image.fromarray(base.astype(np.uint8)).convert('RGBA')
        m = c['manchas'] + [c['acento2']] * 3
        esc = min(W, H) / 1080
        self.blobs = [
            (brillo_radial(int(520 * esc), m[0], 150), .11, 0.0, W * .28, H * .26),
            (brillo_radial(int(460 * esc), m[1], 55), .08, 2.0, W * .76, H * .68),
            (brillo_radial(int(380 * esc), m[2], 70), .13, 4.0, W * .5, H * .86),
        ]
        rnd = random.Random(7)
        self.part = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(2, 5), rnd.uniform(14, 40), rnd.uniform(0, 6.28))
                     for _ in range(46)]

    def dibujar(self, t):
        im = self.base.copy()
        for b, vel, fase, cx, cy in self.blobs:
            pegar(im, b, (cx + 160 * math.sin(t * vel * 6.28 + fase) - b.width // 2,
                          cy + 120 * math.cos(t * vel * 5.1 + fase) - b.height // 2))
        capa = Image.new('RGBA', (S.W, S.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        pc = S.col['particulas']
        for x, y, r, v, f in self.part:
            yy = (y - t * v) % S.H
            xx = x + 10 * math.sin(t + f)
            d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=pc + (int(60 + 50 * math.sin(t * 2 + f)),))
        im.alpha_composite(capa)
        return im


# ---------- efectos sobre la pantalla (coordenadas de 780 px) ----------
def foco(scr, rect, x, radio=34):
    """Oscurece todo menos `rect` y le pone un borde que brilla. x = intensidad 0..1"""
    if x <= 0: return scr
    x0, y0, x1, y1 = rect
    ov = Image.new('RGBA', scr.size, (20, 12, 8, int(150 * x)))
    hueco = Image.new('L', scr.size, 0)
    ImageDraw.Draw(hueco).rounded_rectangle(rect, radio, fill=255)
    ov.putalpha(Image.fromarray(np.minimum(np.array(ov.getchannel('A')), 255 - np.array(hueco))))
    out = scr.copy(); out.alpha_composite(ov)
    br = Image.new('RGBA', scr.size, (0, 0, 0, 0))
    ImageDraw.Draw(br).rounded_rectangle((x0 - 4, y0 - 4, x1 + 4, y1 + 4), radio + 4, outline=S.col['acento'] + (int(255 * x),), width=7)
    out.alpha_composite(br.filter(ImageFilter.GaussianBlur(6))); out.alpha_composite(br)
    return out


def destello(scr, rect, x, ancho=120):
    """Barrido de luz diagonal sobre `rect`; x = avance 0..1"""
    if x <= 0 or x >= 1: return scr
    x0, y0, x1, y1 = [int(v) for v in rect]
    w, h = x1 - x0, y1 - y0
    banda = Image.new('L', (w, h), 0)
    pos = lerp(-ancho - h, w + ancho, x)
    ImageDraw.Draw(banda).polygon([(pos, h), (pos + ancho, h), (pos + ancho + h * .6, 0), (pos + h * .6, 0)], fill=110)
    banda = banda.filter(ImageFilter.GaussianBlur(18))
    luz = Image.new('RGBA', (w, h), (255, 255, 255, 0))
    luz.putalpha(Image.fromarray(np.minimum(np.array(banda), np.array(mascara_redonda(w, h, 34)))))
    out = scr.copy(); out.alpha_composite(luz, dest=(x0, y0))
    return out


def toque(scr, xy, x):
    """Onda de un toque; x = 0..1"""
    if x <= 0 or x >= 1: return scr
    out = scr.copy()
    ov = Image.new('RGBA', scr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    cx, cy = xy
    r = lerp(18, 120, out_cubic(x))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, int(220 * (1 - x))), width=8)
    r2 = 34 * (1 - x * .5)
    d.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), fill=(255, 255, 255, int(170 * (1 - x))))
    out.alpha_composite(ov)
    return out


def pulso(scr, xy, t, t0):
    """Toque sin mano: la yema aprieta (punto suave) y suelta una onda."""
    s = scr
    kp = prog(t, t0 - .2, .16) * (1 - prog(t, t0 + .02, .18))
    if kp > 0:
        s = s.copy(); ov = Image.new('RGBA', s.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        cx, cy = xy; r = 26 + 22 * kp
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, int(150 * kp)), outline=(255, 255, 255, int(230 * kp)), width=4)
        s.alpha_composite(ov.filter(ImageFilter.GaussianBlur(2)))
    return toque(s, xy, prog(t, t0, .5))


def revelar_circulo(a, b, xy, x):
    """Muestra la pantalla b dentro de un círculo que crece desde xy sobre a."""
    if x <= 0: return a
    if x >= 1: return b
    r = lerp(0, 1900, in_out(x))
    m = Image.new('L', a.size, 0)
    ImageDraw.Draw(m).ellipse((xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r), fill=255)
    out = a.copy(); out.paste(b, (0, 0), m)
    an = Image.new('RGBA', a.size, (0, 0, 0, 0))
    ImageDraw.Draw(an).ellipse((xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r), outline=S.col['acento'] + (230,), width=10)
    out.alpha_composite(an.filter(ImageFilter.GaussianBlur(4)))
    return out


def chip(texto, color=None, tam=34, color_texto=(255, 255, 255)):
    """Pastilla redondeada con texto (¡Leído!, Sin señal, Preparando el Excel…)."""
    f = fuente('ui', tam)
    w = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(texto, font=f)) + tam * 2
    h = int(tam * 2.2)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=tuple(color or S.col['acento2']) + (245,))
    d.text((w / 2, h / 2 + 1), texto, font=f, fill=tuple(color_texto) + (255,), anchor='mm')
    return im


def contar_texto(texto, k):
    """'S/ 269.70' con k=0.5 → 'S/ 134.85' (anima el primer número del texto)."""
    m = re.search(r'\d[\d,]*(?:\.\d+)?', texto)
    if not m: return texto
    bruto = m.group(0).replace(',', '')
    dec = len(bruto.split('.')[1]) if '.' in bruto else 0
    v = float(bruto) * k
    num = f'{v:,.{dec}f}' if ',' in m.group(0) else f'{v:.{dec}f}'
    return texto[:m.start()] + num + texto[m.end():]


# ---------- textos que acompañan al celular ----------
def texto_junto(lienzo, t, t0, lineas, ancla, alin='left', tam=84, sub=None, tam_sub=50, salida=None, desde=(-1, 0), vel=1.5):
    """Las palabras salen desde el lado del celular (desde) y siguen el ancla. *palabra* = color de acento."""
    lt = (t - t0) / vel
    if lt < 0: return
    a_sal = 1.0
    if salida is not None and t > salida:
        a_sal = 1 - out_cubic(prog(t, salida, .4 * vel))
        if a_sal <= 0: return
    capa = Image.new('RGBA', (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    ax, ay = ancla
    i = 0
    def poner(linea, y, f, col_base, paso):
        nonlocal i
        sp = d.textlength(' ', font=f)
        pals = linea.split()
        anchos = [d.textlength(p.strip('*'), font=f) for p in pals]
        tot = sum(anchos) + sp * (len(pals) - 1)
        x = ax if alin == 'left' else (ax - tot if alin == 'right' else ax - tot / 2)
        for p, wdt in zip(pals, anchos):
            k = prog(lt, i * paso, .6); e = out_back(k, 1.4)
            dx, dy = (1 - e) * 120 * desde[0], (1 - e) * 120 * desde[1]
            a = int(255 * out_cubic(k) * a_sal)
            if a > 0:
                col = S.col['acento'] if p.startswith('*') or p.endswith('*') else col_base
                d.text((x + dx, y + dy), p.strip('*'), font=f, fill=col + (a,), anchor='ls')
            x += wdt + sp; i += 1
    # *dos palabras* resaltadas: se marca cada palabra entre asteriscos
    def marcar(l):
        out, dentro = [], False
        for p in l.split():
            ini, fin = p.startswith('*'), p.endswith('*') and len(p) > 1
            if ini: dentro = True
            out.append('*' + p.strip('*') + '*' if dentro else p)
            if fin: dentro = False
        return ' '.join(out)
    f = fuente('titulo', tam)
    y = ay
    for l in lineas:
        poner(marcar(l), y, f, S.col['texto'], .08); y += tam * 1.08
    if sub:
        fs = fuente('sub', tam_sub)
        y += tam_sub * .5
        for l in sub:
            poner(marcar(l), y, fs, S.col['texto_sub'], .05); y += tam_sub * 1.25
    sa = np.array(capa.filter(ImageFilter.GaussianBlur(10))); sa[..., :3] = 0
    sa[..., 3] = (sa[..., 3] * S.col.get('sombra_texto', .75)).astype(np.uint8)
    lienzo.alpha_composite(Image.fromarray(sa)); lienzo.alpha_composite(capa)


# ---------- partículas en el lienzo ----------
def chispas(lienzo, xy, t, t0, n=26, color=None, alcance=260, semilla=1):
    lt = t - t0
    if lt < 0 or lt > 1.1: return
    color = color or S.col['acento']
    rnd = random.Random(semilla)
    capa = Image.new('RGBA', (S.W, S.H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
    for _ in range(n):
        ang = rnd.uniform(0, 6.28); v = rnd.uniform(.4, 1)
        r = alcance * v * out_expo(cl(lt / .9))
        x, y = xy[0] + math.cos(ang) * r, xy[1] + math.sin(ang) * r
        s = rnd.uniform(4, 9) * (1 - cl(lt / 1.1))
        d.ellipse((x - s, y - s, x + s, y + s), fill=color + (int(255 * (1 - cl(lt / 1.1))),))
    lienzo.alpha_composite(capa.filter(ImageFilter.GaussianBlur(1))); lienzo.alpha_composite(capa)


def confeti(lienzo, t, t0, n=110, semilla=3):
    lt = t - t0
    if lt < 0 or lt > 3: return
    rnd = random.Random(semilla)
    cols = [S.col['acento'], (255, 214, 120), (255, 150, 160), (150, 200, 255), (255, 255, 255), (230, 170, 120)]
    capa = Image.new('RGBA', (S.W, S.H), (0, 0, 0, 0))
    for _ in range(n):
        x0 = rnd.uniform(.2, .8) * S.W; vx = rnd.uniform(-420, 420); vy = rnd.uniform(-1500, -700)
        x = x0 + vx * lt; y = S.H * .57 + vy * lt + 1500 * lt * lt / 2
        w, h = rnd.uniform(14, 24), rnd.uniform(8, 13)
        ang = rnd.uniform(0, 360) + lt * rnd.uniform(200, 600)
        a = int(255 * (1 - cl((lt - 2.2) / .8)))
        p = Image.new('RGBA', (int(w) + 2, int(h) + 2), rnd.choice(cols) + (a,)).rotate(ang, expand=True)
        capa.alpha_composite(p, dest=(int(max(0, min(S.W - 40, x))), int(max(0, min(S.H - 40, y)))))
    lienzo.alpha_composite(capa)
