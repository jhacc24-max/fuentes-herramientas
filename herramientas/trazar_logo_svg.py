#!/usr/bin/env python3
"""Traza un logotipo (texto claro u oscuro) a SVG vectorial, sin IA.
Uso: python3 trazar_logo_svg.py RECORTE.png SALIDA.svg [--oscuro] [--color ffffff] [--escala 4] [--tolerancia 0.6]"""
import argparse, numpy as np
from PIL import Image, ImageFilter, ImageDraw
from skimage import measure
from skimage.filters import threshold_otsu
ap=argparse.ArgumentParser(); ap.add_argument('img'); ap.add_argument('svg'); ap.add_argument('--oscuro',action='store_true')
ap.add_argument('--color',default='ffffff'); ap.add_argument('--escala',type=int,default=4); ap.add_argument('--tolerancia',type=float,default=0.6)
a=ap.parse_args()
im=Image.open(a.img).convert('L'); im=im.resize((im.width*a.escala,im.height*a.escala),Image.LANCZOS).filter(ImageFilter.GaussianBlur(a.escala*0.6))
g=np.asarray(im).astype(float)
if a.oscuro: g=255-g
m=g>threshold_otsu(g)
cs=[measure.approximate_polygon(c,a.tolerancia*a.escala) for c in measure.find_contours(m.astype(float),0.5) if len(c)>20]
H,W=m.shape; d=''
for c in cs: d+='M'+' L'.join(f'{x:.1f},{y:.1f}' for y,x in c)+'Z '
open(a.svg,'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><path fill="#{a.color}" fill-rule="evenodd" d="{d.strip()}"/></svg>\n')
prev=Image.new('1',(W,H),0)
for c in cs:
    lay=Image.new('1',(W,H),0); ImageDraw.Draw(lay).polygon([(x,y) for y,x in c],fill=1)
    prev=Image.fromarray(np.asarray(prev)^np.asarray(lay))
prev.convert('L').save(a.svg.rsplit('.',1)[0]+'_vista.png')
print(a.svg, len(cs),'contornos', sum(len(c) for c in cs),'puntos')
