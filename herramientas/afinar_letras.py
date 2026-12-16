#!/usr/bin/env python3
"""Afina AUTOMÁTICAMENTE una fuente estática para que cada letra tenga el alto, el ancho y el espacio que tiene
en la imagen: mide letra por letra contra el recorte limpio y escala cada glifo (y su espaciado).
Uso: python3 afinar_letras.py RECORTE.png "Texto" base_estatica.ttf salida.ttf [--vueltas 3] [--sin-espacio]
Después usar comparar_letras.py para ver qué queda distinto (forma), y editar esas letras a mano o con las otras herramientas."""
import argparse, numpy as np, shutil
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from fontTools.ttLib import TTFont
ap=argparse.ArgumentParser(); ap.add_argument('recorte'); ap.add_argument('texto'); ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--vueltas',type=int,default=3); ap.add_argument('--sin-espacio',action='store_true')
a=ap.parse_args(); txt=a.texto.replace(' ','')
def comps(m):
    lab,n=ndimage.label(m); obs=ndimage.find_objects(lab); out=[]
    for i,o in enumerate(obs):
        if (lab[o]==i+1).sum()<max(6,m.sum()*0.004): continue
        out.append(o)
    return sorted(out,key=lambda o:o[1].start)
T=np.asarray(Image.open(a.recorte).convert('L'))>127; tc=comps(T)
if len(tc)!=len(txt): raise SystemExit(f'El recorte tiene {len(tc)} piezas y el texto {len(txt)} letras')
ys,_=np.nonzero(T); Th=ys.max()-ys.min()+1
shutil.copy(a.src,a.out)
for v in range(a.vueltas):
    def render(size):
        f=ImageFont.truetype(a.out,size); img=Image.new('L',(size*len(a.texto)+40,size*2),0)
        ImageDraw.Draw(img).text((20,size//3),a.texto,font=f,fill=255); return np.asarray(img)>127
    size=60
    for _ in range(6):
        R=render(size); ry,_=np.nonzero(R); size=max(8,round(size*Th/(ry.max()-ry.min()+1)))
    R=render(size); rc=comps(R)
    if len(rc)!=len(txt): raise SystemExit(f'La fuente dibuja {len(rc)} piezas para {len(txt)} letras')
    f=TTFont(a.out); g=f['glyf']; hm=f['hmtx']; cmap=f.getBestCmap(); upm=f['head'].unitsPerEm; k=upm/size
    sx={}; sy={}; dsp={}
    for i,(ch,to,ro) in enumerate(zip(txt,tc,rc)):
        tw,th=to[1].stop-to[1].start,to[0].stop-to[0].start; rw,rh=ro[1].stop-ro[1].start,ro[0].stop-ro[0].start
        sx.setdefault(ch,[]).append(tw/rw); sy.setdefault(ch,[]).append(th/rh)
        if i+1<len(txt) and not a.sin_espacio:
            gt=tc[i+1][1].start-to[1].stop; gr=rc[i+1][1].start-ro[1].stop
            dsp.setdefault(ch,[]).append((gt-gr)*k)
    cambios=0
    for ch in sx:
        gn=cmap[ord(ch)]; G=g[gn]
        if G.isComposite() or G.numberOfContours<1: continue
        X=float(np.mean(sx[ch])); Y=float(np.mean(sy[ch]))
        X=1+(X-1)*0.8; Y=1+(Y-1)*0.8          # paso suave para no pasarse
        x0=G.xMin; oldw=G.xMax-G.xMin
        for j,(x,y) in enumerate(G.coordinates): G.coordinates[j]=(round(x0+(x-x0)*X), round(y*Y) if y>0 else y)
        G.recalcBounds(g); adv,lsb=hm[gn]
        adv=adv+(G.xMax-G.xMin-oldw)+round(np.mean(dsp.get(ch,[0]))*0.8)
        hm[gn]=(max(adv,G.xMax+1),G.xMin); cambios+=1
    f.save(a.out)
print('afinada ->',a.out)
