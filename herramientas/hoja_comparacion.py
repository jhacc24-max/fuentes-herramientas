#!/usr/bin/env python3
"""Hoja visual: recorte original arriba y debajo el mismo texto con cada candidata, a la misma altura.
Uso: python3 hoja_comparacion.py RECORTE.png "Texto" SALIDA.png fuente1.ttf[:peso] fuente2.ttf[:peso] ...
Colores opcionales: --fondo 4aa23c --tinta ffffff"""
import sys, argparse, numpy as np
from PIL import Image, ImageDraw, ImageFont
ap=argparse.ArgumentParser(); ap.add_argument('recorte'); ap.add_argument('texto'); ap.add_argument('salida'); ap.add_argument('fuentes',nargs='+')
ap.add_argument('--fondo',default='4aa23c'); ap.add_argument('--tinta',default='ffffff'); ap.add_argument('--alto',type=int,default=70)
a=ap.parse_args(); bg=tuple(int(a.fondo[i:i+2],16) for i in (0,2,4)); ink=tuple(int(a.tinta[i:i+2],16) for i in (0,2,4))
def crop_mask(g):
    ys,xs=np.nonzero(g>((g.max()+np.median(g))/2)); return ys.min(),ys.max()+1,xs.min(),xs.max()+1
o=Image.open(a.recorte).convert('RGB'); g=np.asarray(o.convert('L')).astype(float)
y0,y1,x0,x1=crop_mask(g); o=o.crop((x0,y0,x1,y1)); o=o.resize((round(o.width*a.alto/o.height),a.alto),Image.LANCZOS)
rows=[('ORIGINAL',o)]
for spec in a.fuentes:
    path,_,w=spec.partition(':'); f=ImageFont.truetype(path,240)
    if w:
        vals=[int(w) if 'eight' in str(x.get('name','')) else x['default'] for x in f.get_variation_axes()]; f.set_variation_by_axes(vals)
    t=Image.new('L',(len(a.texto)*300,500),0); ImageDraw.Draw(t).text((50,50),a.texto,font=f,fill=255)
    m=np.asarray(t); ys,xs=np.nonzero(m>127); t=t.crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
    t=t.resize((round(t.width*a.alto/t.height),a.alto),Image.LANCZOS)
    im=Image.new('RGB',t.size,bg); im.paste(Image.new('RGB',t.size,ink),(0,0),t)
    rows.append((path.split('/')[-1].rsplit('.',1)[0]+(f' {w}' if w else ''),im))
pad=18; lab=300; Wd=lab+max(r[1].width for r in rows)+2*pad; Ht=sum(r[1].height+pad for r in rows)+pad
sheet=Image.new('RGB',(Wd,Ht),(250,250,247)); d=ImageDraw.Draw(sheet); y=pad
try: lf=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
except Exception: lf=None
for name,im in rows:
    sheet.paste(Image.new('RGB',(im.width+16,im.height+8),bg),(lab+pad-8,y-4)); sheet.paste(im,(lab+pad,y))
    d.text((pad,y+im.height//2-10),name,fill=(30,30,30),font=lf); y+=im.height+pad
sheet.save(a.salida); print(a.salida, sheet.size)
