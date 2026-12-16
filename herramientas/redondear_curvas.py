#!/usr/bin/env python3
"""Vuelve más redondas (elípticas) las curvas "cuadradas" de letras concretas, sin tocar los trazos rectos.
Mueve cada punto del glifo con un mapa radial superelipse -> elipse alrededor del centro de la curva.
Uso: python3 redondear_curvas.py entrada.ttf salida.ttf [--letras "oceBab"] [--n 3.2] [--fuerza 1.0]
 --n: qué tan cuadrada es la curva original (2 = ya es elipse, 4 = rectángulo redondeado). --fuerza 0..1.
Para letras con asta (b, B, a, d, p, q, n...) solo toca la zona del lado de la panza (excluye el ancho del asta,
que mide con la letra l)."""
import argparse, math
from fontTools.ttLib import TTFont
ap=argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--letras',default='oceBab'); ap.add_argument('--n',type=float,default=3.2); ap.add_argument('--fuerza',type=float,default=1.0)
a=ap.parse_args()
f=TTFont(a.src); g=f['glyf']; cmap=f.getBestCmap()
l=g[cmap[ord('l')]]; stem=(l.xMax-l.xMin)*1.05
ASTA_IZQ=set('bBDPRhknmprE');ASTA_DER=set('adqgu')
def remap(G,idx,n,k):
    pts=[G.coordinates[i] for i in idx]
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2; rx,ry=(max(xs)-min(xs))/2 or 1,(max(ys)-min(ys))/2 or 1
    for i in idx:
        x,y=G.coordinates[i]; u,v=(x-cx)/rx,(y-cy)/ry; r2=math.hypot(u,v)
        if r2<1e-6: continue
        rn=(abs(u)**n+abs(v)**n)**(1/n); s=1+k*(rn/r2-1)
        G.coordinates[i]=(round(cx+u*s*rx),round(cy+v*s*ry))
for ch in a.letras:
    G=g[cmap[ord(ch)]]
    if G.isComposite() or G.numberOfContours<1: continue
    N=len(G.coordinates)
    if ch in ASTA_IZQ:
        lim=G.xMin+stem; idx=[i for i in range(N) if G.coordinates[i][0]>lim]
        if ch=='B':   # dos panzas: arriba y abajo
            mid=(G.yMin+G.yMax)/2
            for part in ([i for i in idx if G.coordinates[i][1]>=mid],[i for i in idx if G.coordinates[i][1]<mid]): remap(G,part,a.n,a.fuerza)
            G.recalcBounds(g); continue
    elif ch in ASTA_DER:
        lim=G.xMax-stem; idx=[i for i in range(N) if G.coordinates[i][0]<lim]
        if ch=='a':   # solo la panza de abajo
            xh=getattr(f['OS/2'],'sxHeight',0) or G.yMax; idx=[i for i in idx if G.coordinates[i][1]<xh*0.62]
    else: idx=list(range(N))
    if idx: remap(G,idx,a.n,a.fuerza)
    G.recalcBounds(g)
f.save(a.out); print('curvas redondeadas en',a.letras,'->',a.out)
