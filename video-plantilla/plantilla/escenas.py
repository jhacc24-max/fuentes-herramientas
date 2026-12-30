"""Arma el video desde el config: intro con la marca, una escena por captura y cierre.

Cada escena: el celular 3D se mueve a una pose según `lado`, la pantalla cambia con una
transición, los textos salen del lado del celular y los efectos ocurren en su tiempo local.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from estado import S
from motor import (SW, SH, Fondo, brillo_radial, chip, chispas, cl, confeti, contar_texto, destello, foco, fuente,
                   in_cubic, in_out, lerp, mascara_redonda, out_back, out_cubic, pantalla, pegar, prog, pulso,
                   rect_pant, rellenar_interp, revelar_circulo, texto_junto, xy_pant)
from motor3d import Caja3D, Celular3D, proyectar, rot, textura_en

LEJOS = (0.0, 0.35, 9.0, 200, 14, -18)

POSES_V = {
    'izquierda': ((0.34, 0.06, 3.45, -18, 3, 2), (0.33, 0.02, 3.45, -14, 5, 1)),
    'derecha': ((-0.30, 0.05, 3.4, 17, 3, -2), (-0.32, 0.03, 3.4, 13, 4, 1)),
    'arriba': ((0.0, 0.17, 3.25, 0, 2, 0), (0.0, 0.15, 3.25, -3, 3, 1)),
    'abajo': ((0.0, -0.30, 3.6, 4, -3, 0), (0.0, -0.28, 3.6, -3, -2, 1)),
    'centro': ((0.0, 0.04, 2.95, 0, 0, 0), (0.0, 0.05, 2.95, -2, 2, 0)),
    'caja': ((0.40, 0.30, 3.25, -32, 15, 2), (0.41, 0.31, 3.25, -30, 16, 1)),
}
POSES_H = {
    'izquierda': ((0.88, 0.02, 3.3, -18, 3, 2), (0.85, 0.0, 3.3, -14, 5, 1)),
    'derecha': ((-0.88, 0.02, 3.3, 17, 3, -2), (-0.85, 0.0, 3.3, 13, 4, 1)),
    'centro': ((0.0, 0.02, 3.0, 0, 0, 0), (0.0, 0.03, 3.0, -2, 2, 0)),
    'caja': ((0.95, 0.12, 3.3, -32, 12, 2), (0.97, 0.13, 3.3, -30, 13, 1)),
}
CAJA_V = [(-2.3, -0.75, 5.2, -45, 16, 0), (-0.70, -0.56, 5.5, -32, 16, 0), (-0.68, -0.57, 5.5, -30, 16, 0), (-2.4, -0.80, 5.2, -20, 16, 0)]
CAJA_H = [(-3.6, -0.55, 5.2, -45, 16, 0), (-0.55, -0.42, 5.5, -32, 16, 0), (-0.53, -0.43, 5.5, -30, 16, 0), (-3.7, -0.60, 5.2, -20, 16, 0)]


def clave(t, keys):
    """keys: [(t, (valores…)), …] → valores interpolados con in_out."""
    if t <= keys[0][0]: return np.array(keys[0][1], float)
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            x = in_out((t - t0) / (t1 - t0)) if t1 > t0 else 1
            return np.array(a, float) * (1 - x) + np.array(b, float) * x
    return np.array(keys[-1][1], float)


def vida(t):
    """movimiento suave de una mano que sostiene el celular (nunca del todo quieto)"""
    return np.array([.006 * math.sin(t * 1.3), .008 * math.sin(t * 1.7 + 1), 0,
                     1.4 * math.sin(t * .9 + .5), 1.1 * math.sin(t * 1.15), .8 * math.sin(t * .7 + 2)])


def _lado(e):
    lado = e.get('lado', 'izquierda')
    if not S.vertical:
        lado = {'arriba': 'izquierda', 'abajo': 'derecha'}.get(lado, lado)
    return lado


class Video:
    def __init__(self):
        c = S.cfg
        self.marca = c.get('marca', {})
        self.fondo = Fondo()
        self.cel = Celular3D(self.marca.get('dorso', self.marca.get('nombre', '')))
        self.logo = Image.open(S.ruta(self.marca['logo'])).convert('RGBA') if self.marca.get('logo') else None
        self.T_I = float(c.get('intro', {}).get('duracion', 2.8))
        self.esc = []
        t = self.T_I
        poses = POSES_V if S.vertical else POSES_H
        keys = [(self.T_I, LEJOS)]
        giro = 0.0
        for i, e in enumerate(c.get('escenas', [])):
            d = float(e.get('duracion', 5))
            lado = _lado(e)
            if e.get('giro'): giro += 360
            A, B = poses['caja' if e.get('caja') else lado if lado in poses else 'centro']
            A = np.array(A) + [0, 0, 0, giro, 0, 0]; B = np.array(B) + [0, 0, 0, giro, 0, 0]
            keys += [(t + (1.1 if i == 0 else .9), A), (t + d - .5, B)]
            x = dict(e, t0=t, dur=d, lado=lado, i=i, pose=B)
            x['img'] = pantalla(e['pantalla'])
            x['toques'] = [dict(q, xy=xy_pant((q['x'], q['y']))) for q in e.get('toques', [])]
            # números que cuentan: se borran del original y se dibujan animados
            if e.get('conteos'):
                im = x['img']
                for q in e['conteos']:
                    if q.get('borrar'): im = rellenar_interp(im, rect_pant(q['borrar']))
                x['img'] = im
            if e.get('caja'):
                k = e['caja']
                x['caja_obj'] = Caja3D(k.get('titulo', 'Producto'), k.get('detalle', ''), k.get('tapa', ''), k.get('codigo', ''),
                                       k.get('qr'), k.get('color', (176, 128, 86)))
                cp = CAJA_V if S.vertical else CAJA_H
                x['caja_keys'] = [(t + 1.0, cp[0]), (t + 2.2, cp[1]), (t + d - 1.2, cp[2]), (t + d - .4, cp[3])]
            self.esc.append(x)
            t += d
        self.T_C = t
        self.FIN = t + float(c.get('cierre', {}).get('duracion', 5))
        keys.append((self.T_C + .8, (0.0, 0.10, 12.0, giro + 540, 25, 20)))
        self.keys = keys
        self._fin_cache = {}

    # ---------- celular ----------
    def estado(self, t):
        v = clave(t, self.keys) + vida(t)
        for e in self.esc:
            for q in e['toques']:   # en cada toque el celular cede un poco
                tt = e['t0'] + q['t']
                k = prog(t, tt - .05, .12) * (1 - prog(t, tt + .12, .3))
                v[2] += .035 * k; v[4] += 2.2 * k
            if e.get('aviso'):      # vibra cuando llega el aviso
                ta = e['t0'] + e['aviso'].get('t', 1.0)
                kb = prog(t, ta + .15, .05) * (1 - prog(t, ta + .7, .1))
                v[5] += 2.2 * kb * math.sin(t * 90); v[0] += .006 * kb * math.sin(t * 70)
        return v

    def escena_en(self, t):
        for e in self.esc:
            if e['t0'] <= t < e['t0'] + e['dur']:
                return e
        return self.esc[-1] if t >= self.T_C else self.esc[0]

    # ---------- pantalla ----------
    def pant(self, e, lt):
        """Pantalla de la escena e en su tiempo local lt (sin la transición de entrada)."""
        s = e['img'].copy()
        ent = e.get('entrada', 'capas' if e['i'] == 0 else 'circulo')
        if ent == 'capas':
            s = self._capas(e, lt)
        elif ent == 'plano':
            s = self._plano(e, lt)
        d = ImageDraw.Draw(s)
        for q in e.get('conteos', []):
            k = prog(lt, q.get('t', 1.2), q.get('dur', 1.3))
            if k <= 0: continue
            v = contar_texto(str(q['valor']), out_cubic(k))
            sc = 1 + .18 * math.sin(math.pi * prog(lt, q.get('t', 1.2) + q.get('dur', 1.3), .3))
            d.text(xy_pant(q['pos']), v, font=fuente(q.get('fuente', 'ui'), int(q.get('tam', 80) * sc)),
                   fill=tuple(q.get('color', (26, 18, 12))) + (255,), anchor=q.get('ancla', 'ls'))
        for q in e.get('destellos', []):
            s = destello(s, rect_pant(q['rect']), prog(lt, q.get('t', 1.5), .9))
        for q in e.get('focos', []):
            k = prog(lt, q.get('desde', 1.5), .35) * (1 - prog(lt, q.get('hasta', 99), .3))
            s = foco(s, rect_pant(q['rect']), k * .9)
        if e.get('escaneo'):
            s = self._escaneo(s, e['escaneo'], lt)
        for q in e.get('chips', []):
            k = out_back(prog(lt, q.get('t', 1), .5), 2) * (1 - prog(lt, q.get('hasta', 99), .3))
            if k > 0:
                c = chip(q['texto'], q.get('color'), q.get('tam', 34))
                c = c.resize((max(4, int(c.width * k)), max(2, int(c.height * k))))
                x, y = xy_pant(q.get('pos', (390, 300)))
                pegar(s, c, (x - c.width / 2, y - c.height / 2))
        if e.get('aviso'):
            s = self._aviso(s, e['aviso'], lt)
        for q in e['toques']:
            if q['t'] - .3 < lt < q['t'] + .6:
                s = pulso(s, q['xy'], lt, q['t'])
        return s

    def _capas(self, e, lt):
        """La pantalla se arma por franjas que entran alternadas."""
        im = e['img']
        cortes = e.get('franjas') or [0, 140, 560, 1010, 1310, 1450, SH]
        cortes = [int(xy_pant((0, c))[1]) for c in cortes]
        s = Image.new('RGBA', im.size, im.getpixel((4, SH // 2)))
        for j, (y0, y1) in enumerate(zip(cortes, cortes[1:])):
            k = prog(lt, .25 + j * .2, .7)
            if k <= 0: continue
            b = out_back(k, 1.4)
            dx = (1 - b) * (500 if j % 2 else -500) * (j not in (0, len(cortes) - 2))
            dy = (1 - b) * (-120 if j == 0 else 220)
            pegar(s, im.crop((0, y0, SW, y1)), (dx, y0 + dy), out_cubic(k))
        return s

    def _plano(self, e, lt):
        """Plano a pantalla: aparecen las guías de espacio en rosado, el contenido entra
        escalonado en su lugar y las guías se van. Los conteos se llenan después (su `t`)."""
        im = e['img']
        cortes = e.get('franjas') or [0, 140, 560, 1010, 1310, 1450, SH]
        cortes = [int(xy_pant((0, c))[1]) for c in cortes]
        margen = int(e.get('margen_guias', 48))
        rosa = tuple(e.get('color_guias', (255, 64, 129)))
        s = Image.new('RGBA', im.size, im.getpixel((4, SH // 2)))
        # 1) guías: márgenes laterales y separaciones entre franjas (0,35 a 0,85 s), se van de 1,9 a 2,3 s
        kg = out_cubic(prog(lt, .35, .5)) * (1 - prog(lt, 1.9, .4))
        if kg > 0:
            g = Image.new('RGBA', im.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(g)
            a_banda, a_linea = int(70 * kg), int(200 * kg)
            d.rectangle((0, 0, margen, SH), fill=rosa + (a_banda,))
            d.rectangle((SW - margen, 0, SW, SH), fill=rosa + (a_banda,))
            for j, y in enumerate(cortes[1:-1]):
                kj = out_cubic(prog(lt, .35 + .08 * j, .5))
                x1 = margen + (SW - 2 * margen) * kj
                d.rectangle((margen, y - 8, x1, y + 8), fill=rosa + (int(a_banda * .8),))
                d.line((margen, y, x1, y), fill=rosa + (a_linea,), width=2)
            s.alpha_composite(g)
        # 2) contenido: cada franja entra con 80 ms de diferencia, sube 36 px y aparece
        for j, (y0, y1) in enumerate(zip(cortes, cortes[1:])):
            k = prog(lt, .95 + j * .08, .55)
            if k <= 0:
                continue
            pegar(s, im.crop((0, y0, SW, y1)), (0, y0 + (1 - out_cubic(k)) * 36), out_cubic(k))
        return s

    def _escaneo(self, s, q, lt):
        x0, y0, x1, y1 = rect_pant(q.get('rect', (32, 252, 748, 968)))
        t0, leido = q.get('t', .5), q.get('leido', 2.5)
        if lt < t0: return s
        s = s.copy()
        if lt < leido:   # láser que barre ida y vuelta
            k = (lt - t0) / 1.0
            yl = lerp(y0 + 60, y1 - 60, in_out(cl(k % 1)) if int(k) % 2 == 0 else 1 - in_out(cl(k % 1)))
            las = Image.new('RGBA', s.size, (0, 0, 0, 0))
            ImageDraw.Draw(las).rectangle((x0 + 50, yl - 4, x1 - 50, yl + 4), fill=(80, 255, 160, 255))
            g = las.filter(ImageFilter.GaussianBlur(14))
            s.alpha_composite(g); s.alpha_composite(g); s.alpha_composite(las)
        else:            # marco verde y "¡Leído!"
            k = prog(lt, leido, .5)
            ov = Image.new('RGBA', s.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).rounded_rectangle((x0 + 40, y0 + 40, x1 - 40, y1 - 40), 24, outline=(80, 255, 160, int(255 * (1 - k * .4))), width=12)
            s.alpha_composite(ov.filter(ImageFilter.GaussianBlur(8))); s.alpha_composite(ov)
            kc = out_back(prog(lt, leido + .1, .5), 2)
            if kc > 0:
                c = chip(q.get('texto', '✓ ¡Leído!'), (0, 128, 88), 38)
                c = c.resize((max(4, int(c.width * kc)), max(2, int(c.height * kc))))
                pegar(s, c, ((x0 + x1) / 2 - c.width / 2, y0 + 60 - c.height / 2))
        return s

    def _aviso(self, s, q, lt):
        """Aviso que baja desde arriba (pago recibido, pedido nuevo…), con monto que cuenta."""
        ly = lt - q.get('t', 1.0)
        if ly <= 0: return s
        sal = prog(ly, q.get('dura', 99), .4)
        e = out_back(prog(ly, 0, .7), 1.6) * (1 - in_cubic(sal))
        fondo, col, icol = tuple(q.get('color', (214, 241, 253))), tuple(q.get('color_texto', (0, 52, 79))) + (255,), tuple(q.get('color_icono', (79, 195, 247)))
        b = Image.new('RGBA', (730, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
        d.rounded_rectangle((0, 0, 729, 189), 36, fill=fondo + (255,))
        ks = out_back(prog(ly, .3, .6), 2.2)
        r = 44 * max(.01, ks)
        d.ellipse((70 - r, 95 - r, 70 + r, 95 + r), fill=icol + (255,))
        if ks > .5 and q.get('icono'):
            d.text((70, 97), q['icono'], font=fuente('ui', 32), fill=(255, 255, 255, 255), anchor='mm')
        d.text((136, 50), q.get('titulo', 'Pago recibido'), font=fuente('ui', 26), fill=col, anchor='ls')
        if q.get('monto'):
            d.text((136, 112), contar_texto(q['monto'], out_cubic(prog(ly, .4, 1.0))), font=fuente('marca', 56), fill=col, anchor='ls')
        if q.get('detalle'):
            d.text((136, 158), q['detalle'], font=fuente('ui_medio', 24), fill=col, anchor='ls')
        w = 729 * (1 - prog(ly, .6, 3.0))
        d.rounded_rectangle((18, 181, 18 + max(2, w - 36), 187), 3, fill=icol + (255,))
        sh = Image.new('RGBA', (790, 250), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((30, 40, 760, 230), 36, fill=(0, 0, 0, 90))
        y = lerp(-240, 24, e)
        s = s.copy()
        pegar(s, sh.filter(ImageFilter.GaussianBlur(16)), (-5, y - 20)); pegar(s, b, (25, y))
        return s

    def _fin(self, e):
        if e['i'] not in self._fin_cache:
            self._fin_cache[e['i']] = self.pant(e, e['dur'])
        return self._fin_cache[e['i']]

    def pantalla_t(self, t):
        e = self.escena_en(t)
        lt = t - e['t0']
        s = self.pant(e, lt)
        ent = e.get('entrada', 'capas' if e['i'] == 0 else 'circulo')
        if e['i'] > 0 and lt < 1.0 and ent not in ('capas', 'plano'):
            prev = self.esc[e['i'] - 1]
            a = self._fin(prev)
            k = prog(lt, 0, .9)
            if ent == 'hoja':
                a = a.copy(); a.alpha_composite(Image.new('RGBA', a.size, (0, 0, 0, int(115 * k))))
                pegar(a, s, (0, lerp(SH, 0, out_back(k, 1.1))))
                s = a
            elif ent == 'fundido':
                s = Image.blend(a, s, in_out(k))
            else:
                org = prev['toques'][-1]['xy'] if prev['toques'] else (SW / 2, SH / 2)
                s = revelar_circulo(a, s, org, k)
        return s

    # ---------- piezas sobre el lienzo ----------
    def tarjeta(self, lienzo, e, t, T):
        """Hoja (reporte, Excel, ticket) que sale del celular en 3D y queda flotando."""
        q = e['tarjeta']
        t0 = e['t0'] + q.get('t', 1.5)
        k = prog(t, t0 + .2, 1.4)
        if k <= 0: return
        sal = prog(t, e['t0'] + e['dur'] - .5, .5)
        ee = out_back(k, 1.2)
        px, py = e['pose'][0], e['pose'][1]
        lado = -1 if px > 0 else 1
        dx = px + lado * (0.66 if S.vertical else 1.1)
        if S.vertical: dx = max(-0.30, min(0.28, dx))   # que no se salga del cuadro
        dst = np.array([dx, py + (0.28 if S.vertical else 0.05) + (.25 if abs(px) < .1 else 0), 3.4])
        pos = np.array(T) * (1 - ee) + dst * ee
        esc = .12 + .88 * out_cubic(k)
        R = rot(lerp(-70, 22 * -lado, out_cubic(k)) + 3 * math.sin(t * .9), -6 + 2 * math.sin(t * 1.2), lerp(-25, -3, out_cubic(k)))
        w, h = .62 * esc, .47 * esc
        Pw = (R @ np.array([[-w, -h, 0], [w, -h, 0], [w, h, 0], [-w, h, 0]]).T).T + pos
        tex = self._textura_tarjeta(q, t - t0 - 1.2)
        tex.putalpha(mascara_redonda(900, 680, 28))
        sp = proyectar(np.array([pos + [0, .55 * esc, .1]]))[0]
        sh = brillo_radial(300, (0, 0, 0), int(110 * (1 - sal))).resize((int(700 * esc) + 4, 90))
        pegar(lienzo, sh, (sp[0] - sh.width / 2, sp[1] - 45))
        textura_en(lienzo, tex, proyectar(Pw), 1 - sal)

    def _textura_tarjeta(self, q, kb):
        color = tuple(q.get('color', (33, 115, 70)))
        barra = tuple(q.get('color_barras', (66, 186, 138)))
        im = Image.new('RGBA', (900, 680), (255, 255, 255, 255)); d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 900, 70), fill=color + (255,))
        d.text((24, 46), q.get('titulo', 'reporte.xlsx'), font=fuente('ui', 30), fill=(255, 255, 255, 255), anchor='ls')
        d.text((24, 130), q.get('subtitulo', ''), font=fuente('ui', 28), fill=(30, 30, 30, 255), anchor='ls')
        filas = q.get('filas', [])[:7]
        mx = max([float(v) for _, v in filas] or [1])
        f = fuente('ui_medio', 24)
        for i, (m, v) in enumerate(filas):
            y = 190 + i * 62
            d.line([(16, y + 22), (884, y + 22)], fill=(225, 225, 225, 255), width=1)
            d.text((24, y + 8), str(m), font=f, fill=(40, 40, 40, 255), anchor='ls')
            kk = out_cubic(prog(kb, i * .12, .8))
            largo = 560 * float(v) / mx * kk
            d.rounded_rectangle((280, y - 18, 280 + max(6, largo), y + 14), 6, fill=barra + (255,))
            if kk > .95:
                d.text((292 + largo, y + 8), str(v), font=fuente('ui', 22), fill=color + (255,), anchor='ls')
        return im

    def burbuja(self, lienzo, e, t, T, ang):
        """Mensaje (WhatsApp, correo, pedido) que sale de un punto de la pantalla y vuela a una esquina."""
        q = e['burbuja']
        t0 = e['t0'] + q.get('t', 1.5)
        k = prog(t, t0 + .2, 1.0)
        if k <= 0: return
        sal = prog(t, e['t0'] + e['dur'] - .5, .5)
        ee = out_back(k, 1.3)
        p0 = self.cel.a_lienzo(*xy_pant(q.get('desde', (390, 1500))), T, *ang)
        dst = np.array([S.W - 330, 330]) if e['pose'][0] <= 0 else np.array([330, 330])
        if not S.vertical: dst = np.array([S.W * .5, 200])
        p = np.array(p0) * (1 - ee) + dst * ee
        color = tuple(q.get('color', (37, 211, 102)))
        b = Image.new('RGBA', (600, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
        d.rounded_rectangle((0, 0, 599, 229), 44, fill=color + (255,))
        x_txt = 36
        if q.get('imagen_rect'):
            z = e['img'].crop(rect_pant(q['imagen_rect'])).resize((150, 150))
            zb = Image.new('RGBA', (150, 150), (255, 255, 255, 255)); zb.alpha_composite(z); zb.putalpha(mascara_redonda(150, 150, 24))
            b.alpha_composite(zb, (36, 40)); x_txt = 210
        d.text((x_txt, 100), q.get('titulo', ''), font=fuente('ui', 34), fill=(255, 255, 255, 255), anchor='ls')
        d.text((x_txt, 146), q.get('detalle', ''), font=fuente('ui_medio', 28), fill=(235, 255, 240, 255), anchor='ls')
        d.text((x_txt, 190), q.get('estado', 'Enviado ✓✓'), font=fuente('ui', 26), fill=(220, 255, 230, 255), anchor='ls')
        esc = .2 + .8 * out_cubic(k)
        bb = b.resize((int(600 * esc), int(230 * esc)), Image.BILINEAR).rotate(lerp(25, 4, out_cubic(k)) + 2 * math.sin(t * 1.4), expand=True, resample=Image.BICUBIC)
        sh = brillo_radial(260, (0, 0, 0), 90).resize((bb.width, 80))
        pegar(lienzo, sh, (p[0] - bb.width / 2, p[1] + bb.height / 2 - 30), 1 - sal)
        pegar(lienzo, bb, (p[0] - bb.width / 2, p[1] - bb.height / 2), 1 - sal)

    # ---------- marca (intro y cierre) ----------
    def _logo(self, tam):
        if self.logo is not None:
            lg = self.logo.resize((tam, tam), Image.LANCZOS)
        else:   # sin logo: círculo con la inicial
            lg = Image.new('RGBA', (tam, tam), S.col['acento2'] + (255,))
            ImageDraw.Draw(lg).text((tam / 2, tam / 2), (self.marca.get('nombre') or '·')[0], font=fuente('marca', int(tam * .55)),
                                    fill=(255, 255, 255, 255), anchor='mm')
        m = mascara_redonda(tam, tam, int(tam * .22))
        lg.putalpha(Image.fromarray(np.minimum(np.array(lg.getchannel('A')), np.array(m))))
        return lg

    def _nombre(self, capa, lt, y, tam, alfa=1.0, t_ini=1.0):
        d = ImageDraw.Draw(capa)
        f = fuente('marca', tam)
        tx = self.marca.get('nombre', '')
        resaltar = set(self.marca.get('resaltar', ''))
        x = (S.W - d.textlength(tx, font=f)) / 2
        for i, ch in enumerate(tx):
            k = prog(lt, t_ini + i * .06, .5)
            a = int(255 * out_cubic(k) * alfa); dy = (1 - out_back(k, 2)) * -90
            col = S.col['acento'] if ch in resaltar else S.col['texto']
            if a > 0: d.text((x, y + dy), ch, font=f, fill=col + (a,), anchor='ls')
            x += d.textlength(ch, font=f)

    def intro(self, lienzo, t):
        if t > self.T_I + .6: return
        H, W = S.H, S.W
        z = 1 if S.vertical else .62
        e = out_back(prog(t, .15, .9), 2.0)
        sal = prog(t, self.T_I - .05, .6)
        alfa = 1 - sal
        tam = int(330 * z * (.5 + .5 * e + 2.5 * in_cubic(sal)))
        cy = H * .40
        if tam > 4:
            for i in range(3):
                k = prog(t, .5 + i * .35, 1.4)
                if 0 < k < 1:
                    r = (200 + 420 * out_cubic(k)) * z
                    an = Image.new('RGBA', (W, H), (0, 0, 0, 0))
                    ImageDraw.Draw(an).ellipse((W / 2 - r, cy - r, W / 2 + r, cy + r), outline=S.col['acento'] + (int(200 * (1 - k) * alfa),), width=6)
                    lienzo.alpha_composite(an)
            glow = brillo_radial(max(4, int(260 * z * (tam / (330 * z)))), (255, 210, 160), int(120 * alfa))
            pegar(lienzo, glow, (W / 2 - glow.width / 2, cy - glow.height / 2))
            lg = destello(self._logo(tam), (0, 0, tam, tam), prog(t, 1.0, .8), ancho=int(tam * .25))
            pegar(lienzo, lg, (W / 2 - tam / 2, cy - tam / 2), alfa)
        chispas(lienzo, (W / 2, cy), t, .7, n=34, alcance=420 * z)
        capa = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        self._nombre(capa, t, H * .615, int(130 * z), 1 - sal)
        k = prog(t, 1.7, .6)
        if self.marca.get('eslogan'):
            ImageDraw.Draw(capa).text((W / 2, H * .66 + (1 - out_cubic(k)) * 30), self.marca['eslogan'], font=fuente('sub', int(50 * z)),
                                      fill=S.col['texto_sub'] + (int(255 * out_cubic(k) * (1 - sal)),), anchor='ms')
        lienzo.alpha_composite(capa)

    def cierre(self, lienzo, t):
        lt = t - self.T_C
        if lt < 0: return
        c = S.cfg.get('cierre', {})
        H, W = S.H, S.W
        z = 1 if S.vertical else .62
        e = out_back(prog(lt, .4, 1.0), 1.8)
        tam = int(300 * z * (.4 + .6 * e))
        cy = H * .333
        for i in range(3):
            k = prog(lt, .8 + i * .45, 1.8)
            if 0 < k < 1:
                r = (180 + 460 * out_cubic(k)) * z
                an = Image.new('RGBA', (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(an).ellipse((W / 2 - r, cy - r, W / 2 + r, cy + r), outline=S.col['acento'] + (int(190 * (1 - k)),), width=6)
                lienzo.alpha_composite(an)
        if lt > .4:
            glow = brillo_radial(int(250 * z), (255, 210, 160), 110)
            pegar(lienzo, glow, (W / 2 - glow.width / 2, cy - glow.height / 2), out_cubic(prog(lt, .4, .6)))
            lg = destello(self._logo(max(4, tam)), (0, 0, tam, tam), prog(lt, 1.6, 1.0), ancho=int(tam * .25))
            pegar(lienzo, lg, (W / 2 - tam / 2, cy - tam / 2), out_cubic(prog(lt, .4, .5)))
        chispas(lienzo, (W / 2, cy), t, self.T_C + .9, n=34, alcance=430 * z, semilla=21)
        capa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(capa)
        self._nombre(capa, lt, H * .52, int(124 * z), t_ini=1.2)
        k = out_cubic(prog(lt, 2.0, .8))
        sub = S.col['texto_sub']
        if self.marca.get('eslogan'):
            d.text((W / 2, H * .568 + (1 - k) * 30), self.marca['eslogan'], font=fuente('sub', int(50 * z)), fill=sub + (int(255 * k),), anchor='ms')
        if c.get('llamado'):
            d.text((W / 2, H * .661 + (1 - k) * 30), c['llamado'], font=fuente('sub', int(46 * z)), fill=sub + (int(255 * k),), anchor='ms')
        if c.get('nombre'):
            nm = c['nombre']; n = int(cl((lt - 2.2) / .8) * len(nm))
            d.text((W / 2, H * .708), nm[:n], font=fuente('marca', int(70 * z)), fill=S.col['texto'] + (255,), anchor='ms')
        dato = c.get('telefono') or c.get('web')
        kp = out_back(prog(lt, 2.9, .7), 1.8)
        if dato and kp > 0:
            f = fuente('marca', int(72 * z))
            pw = int(d.textlength(dato, font=f) + 120 * z); ph = int(130 * z)
            pill = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); dp = ImageDraw.Draw(pill)
            dp.rounded_rectangle((0, 0, pw - 1, ph - 1), ph // 2, fill=S.col['acento2'] + (255,))
            dp.text((pw / 2, ph / 2 + 3), dato, font=f, fill=(255, 255, 255, 255), anchor='mm')
            pill = destello(pill, (0, 0, pw, ph), prog(lt, 3.6, .9), ancho=80)
            pp = pill.resize((max(4, int(pw * kp)), max(2, int(ph * kp))))
            capa.alpha_composite(pp, (int(W / 2 - pp.width / 2), int(H * .766 - pp.height / 2)))
        if c.get('telefono') and c.get('web'):
            d.text((W / 2, H * .84), c['web'], font=fuente('sub', int(40 * z)), fill=sub + (int(255 * out_cubic(prog(lt, 3.2, .6))),), anchor='ms')
        sh = np.array(capa.filter(ImageFilter.GaussianBlur(10))); sh[..., :3] = 0; sh[..., 3] = (sh[..., 3] * S.col.get('sombra_texto', .6)).astype(np.uint8)
        lienzo.alpha_composite(Image.fromarray(sh)); lienzo.alpha_composite(capa)

    # ---------- textos de cada escena ----------
    def textos(self, lienzo, e, t, T, ang):
        if not e.get('titulo'): return
        W, H = S.W, S.H
        cx, cy = self.cel.a_lienzo(SW / 2, SH / 2, T, *ang)
        _, ytop = self.cel.a_lienzo(SW / 2, 0, T, *ang)
        _, ybot = self.cel.a_lienzo(SW / 2, SH, T, *ang)
        tam = e.get('tam', 84 if S.vertical else 76)
        tam_sub = e.get('tam_sub', 50 if S.vertical else 44)
        lado = e['lado']
        if e.get('caja') and S.vertical:
            cb = clave(t, e['caja_keys'])
            pie = proyectar(np.array([[cb[0], cb[1] + .31, cb[2]]]))[0]
            ancla, alin, desde = (48, pie[1] + 170), 'left', (0, -1)
        elif e.get('caja'):
            ancla, alin, desde = (W * .2, H * .62), 'left', (0, -1)
        elif not S.vertical:
            ancla, alin, desde = {'izquierda': ((W * .2, H / 2 - 200), 'left', (1, 0)), 'derecha': ((W * .8, H / 2 - 200), 'right', (-1, 0))}.get(
                lado, ((W / 2, 150), 'center', (0, 1)))
        else:
            ancla, alin, desde = {
                'izquierda': ((48, cy - 250), 'left', (1, 0)),
                'derecha': ((W - 44, cy - 230), 'right', (-1, 0)),
                'arriba': ((W / 2, max(ytop - 330, 110)), 'center', (0, 1)),
                'abajo': ((W / 2, min(ybot + 120, H - 230)), 'center', (0, -1)),
            }.get(lado, ((W / 2, max(ytop - 200, 110)), 'center', (0, 1)))
        t_in = e['t0'] + (1.4 if e['i'] == 0 else 1.2)
        texto_junto(lienzo, t, t_in, e['titulo'], ancla, alin, tam, sub=e.get('sub'), tam_sub=tam_sub,
                    salida=e['t0'] + e['dur'] - .7, desde=desde, vel=float(S.cfg.get('velocidad_texto', 1.5)))

    # ---------- cuadro completo ----------
    def cuadro(self, t):
        lienzo = self.fondo.dibujar(t)
        self.intro(lienzo, t)
        if self.T_I <= t <= self.T_C + .8:
            x, y, z, yaw, pitch, roll = self.estado(t)
            T, ang = (x, y, z), (yaw, pitch, roll)
            e = self.escena_en(t)
            if e.get('caja'):
                k0, k1 = e['caja_keys'][0][0], e['caja_keys'][-1][0]
                if k0 <= t <= k1:
                    cb = clave(t, e['caja_keys']); cb[3] += 2 * math.sin(t * .8)
                    a = 1 - prog(t, k1 - .3, .3)
                    sp = proyectar(np.array([[cb[0], cb[1] + .34, cb[2]]]))[0]
                    pegar(lienzo, brillo_radial(260, (0, 0, 0), int(90 * a)).resize((500, 100)), (sp[0] - 250, sp[1] - 50))
                    e['caja_obj'].dibujar(lienzo, cb[:3], cb[3], cb[4], cb[5], a)
            frente = abs(e['pose'][0]) < .1          # celular al centro: la hoja va delante
            if e.get('tarjeta') and not frente: self.tarjeta(lienzo, e, t, T)
            self.cel.dibujar(lienzo, self.pantalla_t(t), T, *ang)
            if e.get('tarjeta') and frente: self.tarjeta(lienzo, e, t, T)
            f = e.get('festejo')
            if f:
                tf = e['t0'] + f.get('t', .8)
                if f.get('tipo', 'confeti') == 'confeti':
                    confeti(lienzo, t, tf)
                chispas(lienzo, self.cel.a_lienzo(*xy_pant(f.get('pos', (390, 566))), T, *ang), t, tf, n=30, alcance=320, semilla=4)
            if e.get('burbuja'): self.burbuja(lienzo, e, t, T, ang)
            self.textos(lienzo, e, t, T, ang)
        self.cierre(lienzo, t)
        return lienzo.convert('RGB')

    # ---------- sonidos que acompañan ----------
    def eventos_sonido(self):
        ev = ['whoosh@%.2f' % self.T_I]
        for e in self.esc:
            if e['i'] > 0: ev.append('whoosh@%.2f' % e['t0'])
            ev += ['pop@%.2f' % (e['t0'] + q['t']) for q in e['toques']]
            if e.get('aviso'): ev.append('ding@%.2f' % (e['t0'] + e['aviso'].get('t', 1.0) + .2))
            if e.get('festejo'): ev.append('tada@%.2f' % (e['t0'] + e['festejo'].get('t', .8)))
            if e.get('escaneo'): ev.append('ding@%.2f' % (e['t0'] + e['escaneo'].get('leido', 2.5)))
        ev.append('riser@%.2f' % (self.T_C + .4))
        ev.append('tada@%.2f' % (self.T_C + 1.2))
        return ev
