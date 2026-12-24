"""3D ligero hecho a mano: celular con grosor y caja de producto, proyectados con perspectiva.
Mundo: x a la derecha, y hacia abajo, z hacia adentro (la cámara mira +z desde el origen)."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from estado import S
from motor import mascara_redonda, pegar, fuente, SW as PW, SH as PH


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    y, p, r = map(math.radians, (yaw, pitch, roll))
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    Rz = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


def proyectar(P):
    P = np.atleast_2d(P)
    return np.stack([S.W / 2 + S.F * P[:, 0] / P[:, 2], S.H / 2 + S.F * P[:, 1] / P[:, 2]], -1)


def homografia(dst, src):
    """coeficientes para Image.transform(PERSPECTIVE): mapea dst (salida) → src (textura)."""
    A, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    return np.linalg.solve(np.array(A, float), np.array(b, float))


def textura_en(lienzo, tex, quad, alfa=1.0):
    """Pega `tex` (RGBA) deformada sobre el cuadrilátero `quad` (si, sd, id, ii en el lienzo)."""
    q = np.array(quad)
    x0, y0 = np.floor(q.min(0)).astype(int) - 1
    x1, y1 = np.ceil(q.max(0)).astype(int) + 1
    x0c, y0c = max(x0, -400), max(y0, -400)
    x1c, y1c = min(x1, S.W + 400), min(y1, S.H + 400)
    if x1c - x0c < 2 or y1c - y0c < 2: return
    w, h = tex.size
    try:
        c = homografia([(px - x0c, py - y0c) for px, py in q], [(0, 0), (w, 0), (w, h), (0, h)])
    except np.linalg.LinAlgError:
        return
    im = tex.transform((x1c - x0c, y1c - y0c), Image.PERSPECTIVE, tuple(c), Image.BILINEAR)
    pegar(lienzo, im, (x0c, y0c), alfa)


def contorno_redondo(w, h, r, n=7):
    pts = []
    for cx, cy, a0 in [(w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)]:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(pts)


LUZ = np.array([-.45, -.6, -.65]); LUZ /= np.linalg.norm(LUZ)


def tono(color, n):
    k = .45 + .75 * max(0.0, float(np.dot(n, LUZ)))
    return tuple(int(min(255, c * k)) for c in color)


class Celular3D:
    BW, BH, BD, BR = .90, 1.90, .085, .13
    SW, SH = .84, .84 * PH / PW

    def __init__(self, texto_dorso=''):
        self.out = contorno_redondo(self.BW, self.BH, self.BR)
        self.mask_scr = mascara_redonda(720, int(720 * PH / PW), 66)
        c = S.col['dorso_celular']
        dorso = Image.new('RGBA', (600, 1266))
        d = ImageDraw.Draw(dorso)
        for i in range(1266):
            k = i / 1266
            d.line([(0, i), (600, i)], fill=(int(c[0] * (1 - .35 * k)), int(c[1] * (1 - .35 * k)), int(c[2] * (1 - .35 * k)), 255))
        d.rounded_rectangle((40, 40, 250, 260), 50, fill=tuple(int(v * .35) for v in c) + (255,))
        for cx, cy in [(100, 100), (190, 100), (100, 195)]:
            d.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=(12, 10, 10, 255), outline=(90, 80, 75, 255), width=5)
        if texto_dorso:
            d.text((300, 700), texto_dorso, font=fuente('marca', 70), fill=tuple(min(255, int(v * 2.4)) for v in c) + (255,), anchor='mm')
        self.dorso = dorso

    def puntos(self, R, T, z_local):
        P = np.c_[self.out, np.full(len(self.out), z_local)]
        return (R @ P.T).T + T

    def dibujar(self, lienzo, scr, T, yaw=0, pitch=0, roll=0):
        """scr: textura 780 × 1688 RGBA. T: posición (x, y, z) del centro."""
        R = rot(yaw, pitch, roll); T = np.array(T, float)
        fr, bk = self.puntos(R, T, -self.BD / 2), self.puntos(R, T, self.BD / 2)
        ve_frente = np.dot(R @ np.array([0, 0, -1.0]), T) < 0
        pf, pb = proyectar(fr), proyectar(bk)
        allp = np.r_[pf, pb]
        x0, y0 = allp.min(0) - 60; x1, y1 = allp.max(0) + 60
        ss = 2
        lw, lh = int((x1 - x0) * ss), int((y1 - y0) * ss)
        if lw < 4 or lh < 4 or lw > 12000 or lh > 12000: return
        capa = Image.new('RGBA', (lw, lh), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        loc = lambda p: [((x - x0) * ss, (y - y0) * ss) for x, y in p]
        n = len(self.out)
        caras = []
        for i in range(n):
            j = (i + 1) % n
            mid = (self.out[i] + self.out[j]) / 2
            nl = np.array([mid[0], mid[1], 0.0]); nl /= np.linalg.norm(nl) + 1e-9
            nw = R @ nl
            c = (fr[i] + fr[j] + bk[i] + bk[j]) / 4
            if np.dot(nw, c) < 0:
                caras.append((np.linalg.norm(c), [pf[i], pf[j], pb[j], pb[i]], tono(S.col['cuerpo_celular'], nw)))
        for _, q, col in sorted(caras, key=lambda a: -a[0]):
            d.polygon(loc(q), fill=col + (255,))
        d.polygon(loc(pf if ve_frente else pb), fill=(16, 11, 8, 255) if ve_frente else S.col['dorso_celular'] + (255,))
        pegar(lienzo, capa.resize((lw // ss, lh // ss), Image.LANCZOS), (x0, y0))
        if ve_frente:
            esq = np.array([[-self.SW / 2, -self.SH / 2], [self.SW / 2, -self.SH / 2], [self.SW / 2, self.SH / 2], [-self.SW / 2, self.SH / 2]])
            P = (R @ np.c_[esq, np.full(4, -self.BD / 2 - .001)].T).T + T
            tex = scr.resize(self.mask_scr.size, Image.BILINEAR)
            a = np.minimum(np.array(tex.getchannel('A')), np.array(self.mask_scr))
            tex.putalpha(Image.fromarray(a))
            gl = yaw * .02 + pitch * .015 + .35   # reflejo del vidrio según el giro
            gl = ((gl + .3) % 3.6) - .3
            if -0.3 < gl < 1.3:
                ref = Image.new('L', tex.size, 0); dr = ImageDraw.Draw(ref)
                wv, hv = tex.size
                px = -wv + gl * 2.2 * wv
                dr.polygon([(px, hv), (px + 260, hv), (px + 260 + hv * .55, 0), (px + hv * .55, 0)], fill=55)
                ref = Image.fromarray(np.minimum(np.array(ref.filter(ImageFilter.GaussianBlur(30))), a))
                blanco = Image.new('RGBA', tex.size, (255, 255, 255, 0)); blanco.putalpha(ref)
                tex.alpha_composite(blanco)
            textura_en(lienzo, tex, proyectar(P))
        else:
            esq = np.array([[-self.BW / 2 + .03, -self.BH / 2 + .03], [self.BW / 2 - .03, -self.BH / 2 + .03],
                            [self.BW / 2 - .03, self.BH / 2 - .03], [-self.BW / 2 + .03, self.BH / 2 - .03]])[[1, 0, 3, 2]]
            P = (R @ np.c_[esq, np.full(4, self.BD / 2 + .001)].T).T + T
            textura_en(lienzo, self.dorso, proyectar(P))

    def a_lienzo(self, px, py, T, yaw=0, pitch=0, roll=0):
        """punto de la pantalla (780 × 1688 px) → punto del lienzo"""
        R = rot(yaw, pitch, roll)
        P = R @ np.array([(px / PW - .5) * self.SW, (py / PH - .5) * self.SH, -self.BD / 2]) + np.array(T, float)
        return proyectar(P)[0]


def _carton(w, h, base):
    rnd = np.random.default_rng(2)
    a = np.ones((h, w, 3)) * np.array(base, float)
    a += rnd.normal(0, 4, (h, w, 1))
    a += (np.sin(np.arange(w) / 3.0)[None, :, None] * 2)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert('RGBA')


class Caja3D:
    """Caja de producto con etiqueta (texto y QR opcional). Sirve para zapatos, flores, repuestos, pedidos…"""
    def __init__(self, titulo='Producto', detalle='', tapa='', codigo='', qr=None, color=(176, 128, 86)):
        self.W, self.H, self.D = 1.5, .62, .95
        color = tuple(color)
        frente = _carton(900, 372, color)
        d = ImageDraw.Draw(frente)
        osc = tuple(int(v * .4) for v in color) + (255,)
        if qr or codigo:
            d.rounded_rectangle((300, 40, 600, 330), 14, fill=(255, 255, 255, 255))
            if qr:
                frente.alpha_composite(Image.open(S.ruta(qr)).convert('RGBA').resize((210, 210)), (345, 52))
            if codigo:
                d.text((450, 300), codigo, font=fuente('ui', 26), fill=(26, 18, 12, 255), anchor='mm')
        d.text((60, 70), titulo, font=fuente('marca', 34), fill=osc)
        if detalle:
            d.text((60, 115), detalle, font=fuente('ui_medio', 28), fill=tuple(int(v * .5) for v in color) + (255,))
        tapa_im = _carton(900, 570, tuple(min(255, int(v * 1.12)) for v in color))
        if tapa:
            ImageDraw.Draw(tapa_im).text((450, 285), tapa, font=fuente('marca', 70), fill=tuple(int(v * .82) for v in color) + (255,), anchor='mm')
        self.tex = {'frente': frente, 'tapa': tapa_im, 'lado': _carton(570, 372, tuple(int(v * .85) for v in color))}

    def dibujar(self, lienzo, T, yaw=0, pitch=0, roll=0, alfa=1.0):
        R = rot(yaw, pitch, roll); T = np.array(T, float)
        w, h, dd = self.W / 2, self.H / 2, self.D / 2
        V = {
            'frente': ([(-w, -h, -dd), (w, -h, -dd), (w, h, -dd), (-w, h, -dd)], (0, 0, -1), 'frente'),
            'tapa': ([(-w, -h, dd), (w, -h, dd), (w, -h, -dd), (-w, -h, -dd)], (0, -1, 0), 'tapa'),
            'der': ([(w, -h, -dd), (w, -h, dd), (w, h, dd), (w, h, -dd)], (1, 0, 0), 'lado'),
            'izq': ([(-w, -h, dd), (-w, -h, -dd), (-w, h, -dd), (-w, h, dd)], (-1, 0, 0), 'lado'),
        }
        caras = []
        for pts, n, tx in V.values():
            Pw = (R @ np.array(pts, float).T).T + T
            nw = R @ np.array(n, float)
            if np.dot(nw, Pw.mean(0)) < 0:
                caras.append((np.linalg.norm(Pw.mean(0)), Pw, nw, tx))
        for _, Pw, nw, tx in sorted(caras, key=lambda a: -a[0]):
            t = self.tex[tx].copy()
            k = .55 + .6 * max(0.0, float(np.dot(nw, LUZ)))
            t.alpha_composite(Image.new('RGBA', t.size, (0, 0, 0, int(255 * max(0, 1 - k)))))
            textura_en(lienzo, t, proyectar(Pw), alfa)
