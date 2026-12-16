#!/usr/bin/env python3
"""Cambia proporciones verticales de minúsculas en una fuente estática (TTF glyf):
 sube/baja la altura x (ojo de la letra) sin deformar la línea base, y fija la altura de ascendentes o de letras sueltas.
Uso: python3 ajustar_alturas.py entrada.ttf salida.ttf [--xh 1.06] [--asc CAP|numero] [--letra t=CAP ...]
 --xh: factor para la altura x. --asc: nueva altura de ascendentes (b d f h k l). --letra t=CAP: la t llega a la altura de mayúscula."""
import argparse, string
from fontTools.ttLib import TTFont
ap=argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--xh',type=float,default=1.0); ap.add_argument('--asc',default=None); ap.add_argument('--letra',action='append',default=[])
a=ap.parse_args()
f=TTFont(a.src); g=f['glyf']; cmap=f.getBestCmap(); o=f['OS/2']
cap=o.sCapHeight; xh=o.sxHeight
def val(v): return cap if v.upper()=='CAP' else int(v)
asc_old=g[cmap[ord('l')]].yMax
asc_new=val(a.asc) if a.asc else asc_old+xh*(a.xh-1)
tops={k:val(v) for k,v in (s.split('=') for s in a.letra)}
def mapy(y,top_old,top_new):
    if y<=xh: return y*a.xh
    if top_old<=xh: return y+xh*(a.xh-1)
    return xh*a.xh+(y-xh)*(top_new-xh*a.xh)/(top_old-xh)
for ch in string.ascii_lowercase:
    if ord(ch) not in cmap: continue
    G=g[cmap[ord(ch)]]
    if G.isComposite() or G.numberOfContours<1: continue
    top_old=G.yMax
    if ch in tops: top_new=tops[ch]
    elif top_old>xh*1.12: top_new=asc_new*(top_old/asc_old) if ch in 'bdfhkl' else top_old+xh*(a.xh-1)
    else: top_new=top_old*a.xh
    for i,(x,y) in enumerate(G.coordinates): G.coordinates[i]=(x,round(mapy(y,top_old,top_new)))
    G.recalcBounds(g)
o.sxHeight=round(xh*a.xh); f.save(a.out); print('alturas ajustadas ->',a.out)
