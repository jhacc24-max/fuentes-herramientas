#!/usr/bin/env python3
"""Recorta una zona de texto de una foto/captura y la endereza sola (busca el ángulo con líneas más nítidas).
Uso: python3 recortar_enderezar.py IMAGEN x0,y0,x1,y1 SALIDA.png [--oscuro] [--umbral 170]
Las coordenadas son en píxeles de la imagen ORIGINAL (no de la vista reducida)."""
import argparse, numpy as np
from PIL import Image
ap=argparse.ArgumentParser(); ap.add_argument('img'); ap.add_argument('caja'); ap.add_argument('salida')
ap.add_argument('--oscuro',action='store_true'); ap.add_argument('--limpio',action='store_true',help='guarda solo el texto en blanco sobre negro (quita tramas y degradados del fondo)'); ap.add_argument('--umbral',type=int,default=170)
a=ap.parse_args(); box=tuple(map(int,a.caja.split(',')))
c=Image.open(a.img).convert('RGB').crop(box); rgb=np.asarray(c).astype(int)
# texto claro: el canal MÁS BAJO debe ser alto (blanco de verdad, no verde o azul brillante); texto oscuro: el más alto bajo
m=(rgb.max(2)<255-a.umbral) if a.oscuro else (rgb.min(2)>a.umbral)
best=(-1,0)
for ang in np.arange(-35,35.01,0.25):
    p=(np.asarray(Image.fromarray(m.astype(np.uint8)*255).rotate(ang,expand=True))>127).sum(1).astype(float)
    s=(np.diff(p)**2).sum(); best=max(best,(s,ang))
fondo=tuple(int(v) for v in np.median(np.asarray(c).reshape(-1,3)[~m.reshape(-1)],axis=0))
out=c.rotate(best[1],resample=Image.BICUBIC,expand=True,fillcolor=fondo)
if a.limpio:
    from scipy import ndimage
    r=np.asarray(out).astype(int); mm=(r.max(2)<255-a.umbral) if a.oscuro else (r.min(2)>a.umbral)
    lab,n=ndimage.label(mm); sizes=ndimage.sum(mm,lab,range(1,n+1))
    keep=np.isin(lab,[i+1 for i,s in enumerate(sizes) if s>=max(8,0.01*sizes.max())])   # quita puntitos sueltos
    ys,xs=np.nonzero(keep); keep=keep[max(0,ys.min()-4):ys.max()+5,max(0,xs.min()-4):xs.max()+5]
    out=Image.fromarray((keep*255).astype(np.uint8))
out.save(a.salida)
print(a.salida,'ángulo',best[1])
