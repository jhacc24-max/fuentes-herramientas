#!/usr/bin/env python3
"""Compara un recorte de texto (claro sobre fondo, o al revés) contra fuentes candidatas.
Uso: python3 comparar_fuentes.py RECORTE.png "Texto exacto" CARPETA_FUENTES [--top 15] [--oscuro]
Dibuja el mismo texto con cada fuente (y varios pesos si es variable), lo ajusta al tamaño
del recorte y puntúa por coincidencia de píxeles (IoU) y proporción ancho/alto. Sin IA, sin tokens."""
import sys, glob, os, math, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap=argparse.ArgumentParser()
ap.add_argument('recorte'); ap.add_argument('texto'); ap.add_argument('carpeta')
ap.add_argument('--top',type=int,default=15); ap.add_argument('--oscuro',action='store_true',help='texto oscuro sobre fondo claro')
ap.add_argument('--pesos',default='300,400,500,600,700,800')
ap.add_argument('--cursivas',action='store_true',help='incluye también las cursivas (italic)')
a=ap.parse_args()

def bbox_mask(m):
    ys,xs=np.nonzero(m)
    return m[ys.min():ys.max()+1, xs.min():xs.max()+1]

g=np.asarray(Image.open(a.recorte).convert('L')).astype(float)
if a.oscuro: g=255-g
try:
    from skimage.filters import threshold_otsu; thr=threshold_otsu(g)
except Exception:
    thr=(g.max()+np.median(g))/2
thr=thr+0.15*(g.max()-thr)  # sube un poco el umbral: las fotos 'inflan' el trazo
T=bbox_mask(g>thr)
H=60; W=max(8,round(T.shape[1]*H/T.shape[0]))
Tm=np.asarray(Image.fromarray((T*255).astype(np.uint8)).resize((W,H),Image.BILINEAR))>127
ta=T.shape[1]/T.shape[0]

def render(font):
    img=Image.new('L',(len(a.texto)*260+200,400),0)
    ImageDraw.Draw(img).text((50,50),a.texto,font=font,fill=255)
    m=np.asarray(img)>127
    if not m.any(): return None
    return bbox_mask(m)

def score(R):
    ra=R.shape[1]/R.shape[0]
    Rm=np.asarray(Image.fromarray((R*255).astype(np.uint8)).resize((W,H),Image.BILINEAR))>127
    iou=(Rm&Tm).sum()/max(1,(Rm|Tm).sum())
    return iou*math.exp(-3*abs(math.log(ra/ta))), iou, ra/ta

res=[]
files=[f for f in glob.glob(os.path.join(a.carpeta,'**','*.[ot]tf'),recursive=True) if a.cursivas or 'italic' not in f.lower()]
for f in files:
    try: font=ImageFont.truetype(f,200)
    except Exception: continue
    variantes=[]
    try:
        axes=font.get_variation_axes()
        names=[ (x.get('name') or b'').decode() if isinstance(x.get('name'),bytes) else str(x.get('name')) for x in axes]
        for w in map(int,a.pesos.split(',')):
            vals=[]
            ok=True
            for ax in axes:
                n=str(ax.get('name','')).lower()
                if 'weight' in n:
                    if not(ax['minimum']<=w<=ax['maximum']): ok=False
                    vals.append(w)
                else: vals.append(ax['default'])
            if ok: variantes.append((f'wght{w}',vals))
    except Exception: pass
    if variantes:
        for tag,vals in variantes:
            try:
                ft=ImageFont.truetype(f,200); ft.set_variation_by_axes(vals)
                R=render(ft)
                if R is not None: res.append((*score(R),os.path.basename(f),tag))
            except Exception: pass
    else:
        R=render(font)
        if R is not None: res.append((*score(R),os.path.basename(f),''))
res.sort(reverse=True)
print(f"recorte {T.shape[1]}x{T.shape[0]}  fuentes probadas: {len(res)}")
print("puntaje  IoU   ancho/alto_rel  fuente")
for s,iou,r,f,t in res[:a.top]: print(f"{s:.3f}  {iou:.3f}  {r:.2f}  {f} {t}")
