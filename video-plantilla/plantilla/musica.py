"""Música original y alegre hecha por código (sin derechos de terceros) + efectos de sonido.
Uso suelto: python musica.py salida.wav duracion_s [eventos] [bpm]
eventos: lista 'tipo@segundo' separada por comas (whoosh, ding, pop, tada, riser, buzz)."""
import sys
import wave

import numpy as np

SR = 44100


def nota(n):  # número MIDI
    return 440.0 * 2 ** ((n - 69) / 12)


def env(n, a, d, s, r, largo):
    e = np.ones(n) * s
    ia, idd = int(a * SR), int(d * SR)
    if ia: e[:ia] = np.linspace(0, 1, ia)[:n]
    if idd: e[ia:ia + idd] = np.linspace(1, s, idd)[: max(0, min(idd, n - ia))]
    ir, fin = int(r * SR), int(largo * SR)
    if fin < n:
        e[fin:] = 0
        k = min(ir, n - fin)
        e[fin:fin + k] = s * np.linspace(1, 0, k)
    return e


def saw(f, n, fase=0.0):
    return 2 * ((np.arange(n) / SR * f + fase) % 1) - 1


def mezclar(buf, x, t0, gan=1.0, pan=0.0):
    i = int(max(0, t0) * SR)
    if i >= len(buf): return
    x = x[: len(buf) - i]
    l, r = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
    buf[i:i + len(x), 0] += x * gan * l * 1.41
    buf[i:i + len(x), 1] += x * gan * r * 1.41


def bombo():
    n = int(.35 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(50 + 110 * np.exp(-t * 28)) / SR) * np.exp(-t * 7.5)


def palmada(rng):
    n = int(.25 * SR); t = np.arange(n) / SR
    e = np.exp(-t * 22) + .6 * np.exp(-((t - .012) * 300) ** 2)
    return np.convolve(rng.standard_normal(n) * e, np.ones(6) / 6, 'same') * .7


def platillo(rng, largo=.06):
    n = int(largo * 2 * SR); t = np.arange(n) / SR
    r = rng.standard_normal(n); r = r - np.convolve(r, np.ones(4) / 4, 'same')
    return r * np.exp(-t / largo * 4) * .35


def pluck(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * k * t) / k * np.exp(-t * (6 + 3 * k)) for k in range(1, 6)) * .5


def supersaw(f, dur):
    n = int(dur * SR)
    x = sum(saw(f * (1 + d), n, ph) for d, ph in [(-.012, .1), (-.005, .7), (0, .3), (.006, .5), (.013, .9)]) / 5
    return x * env(n, .02, .1, .8, .08, dur - .08)


def bajo(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .15 * saw(f, n)
    return x * env(n, .005, .08, .7, .05, dur - .05) * .8


def whoosh(rng, dur=.55):
    n = int(dur * SR); t = np.arange(n) / SR
    r = rng.standard_normal(n)
    a = np.exp(-2 * np.pi * (250 + 2200 * np.sin(np.pi * t / dur) ** 2) / SR)
    y = np.zeros(n); acc = 0.0
    for i in range(n):
        acc = acc * a[i] + r[i] * (1 - a[i]); y[i] = acc
    return y * np.sin(np.pi * t / dur) ** 1.5 * 2.2


def ding():
    n = int(1.2 * SR); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * k) * g for f, k, g in
               [(nota(88), 4, .5), (nota(95), 5, .35), (nota(100), 7, .2), (nota(88) * 2.76, 9, .1)])


def pop():
    n = int(.15 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(900 - 500 * t / .15) / SR) * np.exp(-t * 30) * .6


def tada():
    out = np.zeros(int(1.6 * SR))
    for i, m in enumerate([72, 76, 79, 84]):
        x = pluck(nota(m), 1.4) * .8
        s = int(i * .07 * SR); out[s:s + len(x)] += x[: len(out) - s]
    return out


def riser(dur=1.6):
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(200 * (8 ** (t / dur))) / SR) * (t / dur) ** 2 * .25


def crear(dur, eventos, bpm=122, inicio_ritmo=2.9):
    beat = 60 / bpm
    rng = np.random.default_rng(4)
    buf = np.zeros((int((dur + 1.5) * SR), 2))
    acordes = [(60, 64, 67), (55, 59, 62), (57, 60, 64), (53, 57, 60)]   # I–V–vi–IV en Do mayor
    raices = [48, 43, 45, 41]
    compas = 4 * beat
    t = 0.0; c = 0
    while t < dur:
        ac, rz = acordes[c % 4], raices[c % 4]
        lleno = t >= inicio_ritmo - .01
        for m in ac:
            mezclar(buf, supersaw(nota(m), compas), t, .07 if lleno else .05, pan=(m - 62) / 12)
        patron = [0, 1, 2, 1, 0, 2, 1, 2]
        for k in range(16):
            m = ac[patron[k % 8]] + 12 + (12 if k % 8 == 6 else 0)
            mezclar(buf, pluck(nota(m), .4), t + k * beat / 4, .16 if lleno else .12, pan=.35 if k % 2 else -.35)
        if lleno:
            for b in range(4):
                tb = t + b * beat
                mezclar(buf, bombo(), tb, .9)
                mezclar(buf, platillo(rng), tb + beat / 2, .5, .2)
                mezclar(buf, platillo(rng, .03), tb + beat / 4, .2, -.2)
                mezclar(buf, platillo(rng, .03), tb + 3 * beat / 4, .2, -.2)
                if b in (1, 3): mezclar(buf, palmada(rng), tb, .55)
                mezclar(buf, bajo(nota(rz), beat / 2 - .02), tb, .45)
                mezclar(buf, bajo(nota(rz + 12), beat / 2 - .02), tb + beat / 2, .35)
        t += compas; c += 1
    for ev in eventos:
        tipo, seg = ev.split('@'); seg = float(seg)
        if tipo == 'whoosh': mezclar(buf, whoosh(rng), seg - .25, .12)
        elif tipo == 'ding': mezclar(buf, ding(), seg, .35)
        elif tipo == 'pop': mezclar(buf, pop(), seg, .45)
        elif tipo == 'tada': mezclar(buf, tada(), seg, .45)
        elif tipo == 'riser': mezclar(buf, riser(), seg - 1.6, .6)
        elif tipo == 'buzz':
            tt = np.arange(int(.5 * SR)) / SR
            z = np.sign(np.sin(2 * np.pi * 160 * tt)) * (np.sin(2 * np.pi * 12 * tt) > -.2)
            mezclar(buf, np.convolve(z, np.ones(30) / 30, 'same') * .5, seg, .25)
    tt = np.arange(len(buf)) / SR    # bombeo suave al pulso
    fase = ((tt - inicio_ritmo) % beat) / beat
    buf *= np.where(tt >= inicio_ritmo, .55 + .45 * np.clip(fase * 4, 0, 1), 1.0)[:, None]
    n = int(dur * SR); buf = buf[:n]
    fi, fo = int(.4 * SR), int(1.2 * SR)
    buf[:fi] *= np.linspace(0, 1, fi)[:, None]
    buf[-fo:] *= np.linspace(1, 0, fo)[:, None]
    buf = np.tanh(buf * 1.2)
    return buf / (np.abs(buf).max() / .89)


def guardar(ruta, buf):
    with wave.open(ruta, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((buf * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    ev = sys.argv[3].split(',') if len(sys.argv) > 3 and sys.argv[3] else []
    guardar(sys.argv[1], crear(float(sys.argv[2]), ev, float(sys.argv[4]) if len(sys.argv) > 4 else 122))
    print('listo', sys.argv[1])
