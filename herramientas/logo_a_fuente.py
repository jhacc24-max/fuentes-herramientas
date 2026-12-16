#!/usr/bin/env python3
"""Convierte las letras de un logotipo (recorte) en glifos de una fuente: al escribir esas letras sale el logo.
Toma una fuente base libre (TTF estática, OFL), reemplaza los glifos indicados por los trazos del recorte,
copia el espaciado del logo y cambia el nombre.
Uso: python3 logo_a_fuente.py RECORTE.png "CMR" base.ttf salida.ttf "Nombre Nuevo" [--oscuro] [--escala 8] [--tolerancia 0.12]
Cada letra debe ser una pieza separada en el recorte (de izquierda a derecha)."""
import argparse, numpy as np
from PIL import Image, ImageFilter
from skimage import measure
from skimage.filters import threshold_otsu
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
ap=argparse.ArgumentParser(); ap.add_argument('img'); ap.add_argument('letras'); ap.add_argument('base'); ap.add_argument('salida'); ap.add_argument('nombre')
ap.add_argument('--oscuro',action='store_true'); ap.add_argument('--escala',type=int,default=8); ap.add_argument('--tolerancia',type=float,default=0.12)
ap.add_argument('--suavizar',type=float,default=0.7,help='desenfoque antes de trazar, en píxeles del recorte (más = bordes más lisos)')
ap.add_argument('--canal-min',action='store_true',help='usa el canal más bajo (blanco de verdad): ignora tramas de color del fondo')
a=ap.parse_args()
im0=Image.open(a.img).convert('RGB'); s=a.escala
im=Image.fromarray(np.asarray(im0).min(2).astype(np.uint8)) if a.canal_min else im0.convert('L')
im=im.resize((im.width*s,im.height*s),Image.LANCZOS).filter(ImageFilter.GaussianBlur(s*a.suavizar))
g=np.asarray(im).astype(float); g=255-g if a.oscuro else g
m=g>threshold_otsu(g)
lab=measure.label(m); props=[p for p in measure.regionprops(lab) if p.area>0.002*m.size]
props.sort(key=lambda p:p.bbox[1])
if len(props)!=len(a.letras): raise SystemExit(f'Hay {len(props)} piezas y {len(a.letras)} letras: ajusta el recorte')
f=TTFont(a.base); upm=f['head'].unitsPerEm; cap=getattr(f['OS/2'],'sCapHeight',0) or int(upm*0.7)
top=min(p.bbox[0] for p in props); base=np.median([p.bbox[2] for p in props])   # línea base = mediana de los pies
k=cap/(base-top)                                   # píxeles -> unidades de fuente
cmap=f.getBestCmap(); glyf=f['glyf']; hmtx=f['hmtx']
gaps=[props[i+1].bbox[1]-props[i].bbox[3] for i in range(len(props)-1)]
gap=(np.mean(gaps) if gaps else 0.1*(base-top))*k
for i,(ch,p) in enumerate(zip(a.letras,props)):
    sub=(lab==p.label)
    x0=p.bbox[1]
    pen=TTGlyphPen(None)
    cs=[measure.approximate_polygon(c,a.tolerancia*s) for c in measure.find_contours(np.pad(sub,1).astype(float),0.5)]
    cs=[c for c in cs if len(c)>3]
    for ci,c in enumerate(cs):
        pts=[((x-1-x0)*k+gap/2,(base-(y-1))*k) for y,x in c[:-1]]
        area=sum(pts[j][0]*pts[(j+1)%len(pts)][1]-pts[(j+1)%len(pts)][0]*pts[j][1] for j in range(len(pts)))
        # hueco = contorno dentro de un número impar de otros contornos (ej. el centro de A, O, B)
        hueco=sum(measure.points_in_poly(c[:1],o)[0] for oj,o in enumerate(cs) if oj!=ci)%2==1
        # TrueType: exterior en sentido horario (área<0), hueco antihorario (área>0)
        if (area>0)!=hueco: pts=pts[::-1]
        pen.moveTo(tuple(map(round,pts[0])))
        for q in pts[1:]: pen.lineTo(tuple(map(round,q)))
        pen.closePath()
    gn=cmap[ord(ch)]; glyf[gn]=pen.glyph(); glyf[gn].recalcBounds(glyf)
    hmtx[gn]=(round((p.bbox[3]-p.bbox[1])*k+gap), round(gap/2))
for t in ('GPOS','kern'):          # quitar el kerning de la base para que mande el espaciado del logo
    if t in f and t=='kern': del f[t]
ps=a.nombre.replace(' ','')
for rec in f['name'].names:
    if rec.nameID in (1,4,16,21): rec.string=a.nombre
    elif rec.nameID==6: rec.string=ps+'-Regular'
    elif rec.nameID==3: rec.string=ps+';prueba'
f.save(a.salida); print('guardada',a.salida,'letras',a.letras)
