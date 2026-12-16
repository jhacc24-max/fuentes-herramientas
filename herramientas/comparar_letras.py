#!/usr/bin/env python3
"""Compara LETRA POR LETRA un recorte limpio (texto blanco sobre negro, de recortar_enderezar.py --limpio)
contra una fuente: dice qué letra difiere y cómo (alto, ancho, grosor, posición), para saber qué editar.
Uso: python3 comparar_letras.py RECORTE.png "Texto" fuente.ttf[:peso] [--hoja salida.png]
Cada letra debe ser una pieza separada en el recorte (sin puntos de i/j)."""
import argparse, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
ap=argparse.ArgumentParser(); ap.add_argument('recorte'); ap.add_argument('texto'); ap.add_argument('fuente'); ap.add_argument('--hoja')
a=ap.parse_args(); txt=a.texto.replace(' ','')
def comps(m):
    lab,n=ndimage.label(m); obs=ndimage.find_objects(lab); out=[]
    for i,o in enumerate(obs):
        if (lab[o]==i+1).sum()<max(6,m.sum()*0.004): continue
        out.append((o[1].start,o,(lab==i+1)))
    return [ (o,mk) for _,o,mk in sorted(out,key=lambda t:t[0]) ]
T=np.asarray(Image.open(a.recorte).convert('L'))>127
tc=comps(T)
if len(tc)!=len(txt): raise SystemExit(f'El recorte tiene {len(tc)} piezas y el texto {len(txt)} letras')
path,_,w=a.fuente.partition(':')
def render(size):
    f=ImageFont.truetype(path,size)
    if w: f.set_variation_by_axes([int(w) if 'eight' in str(x.get('name','')) else x['default'] for x in f.get_variation_axes()])
    img=Image.new('L',(size*len(a.texto)+40,size*2),0); ImageDraw.Draw(img).text((20,size//3),a.texto,font=f,fill=255)
    return np.asarray(img)>127
ys,xs=np.nonzero(T); Th=ys.max()-ys.min()+1
# ajustar tamaño para que la palabra tenga el mismo alto total
size=60
for _ in range(6):
    R=render(size); ry,rx=np.nonzero(R); size=max(8,round(size*Th/(ry.max()-ry.min()+1)))
R=render(size); rc=comps(R)
if len(rc)!=len(txt): raise SystemExit(f'La fuente dibuja {len(rc)} piezas para {len(txt)} letras')
base_t=max(o[0].stop for o,_ in tc); base_r=max(o[0].stop for o,_ in rc)   # línea base aprox. (fondo más bajo)
filas=[]; tot=0
for ch,(to,tm),(ro,rm) in zip(txt,tc,rc):
    th,tw=to[0].stop-to[0].start,to[1].stop-to[1].start; rh,rw=ro[0].stop-ro[0].start,ro[1].stop-ro[1].start
    tgr=tm.sum()/max(1,ndimage.binary_erosion(tm).size and (tm ^ ndimage.binary_erosion(tm)).sum())
    rgr=rm.sum()/max(1,(rm ^ ndimage.binary_erosion(rm)).sum())
    # IoU alineando por abajo-izquierda
    H=max(th,rh); W=max(tw,rw); A=np.zeros((H,W),bool); B=np.zeros((H,W),bool)
    A[H-th:,:tw]=tm[to][:,:]; B[H-rh:,:rw]=rm[ro][:,:]
    iou=(A&B).sum()/max(1,(A|B).sum()); tot+=iou
    notas=[]
    if abs(rh-th)>=max(2,0.06*th): notas.append(f"{'más alta' if rh>th else 'más baja'} {abs(rh-th)}px")
    if abs(rw-tw)>=max(2,0.08*tw): notas.append(f"{'más ancha' if rw>tw else 'más angosta'} {abs(rw-tw)}px")
    if abs(rgr-tgr)>=0.25*tgr: notas.append('trazo más grueso' if rgr>tgr else 'trazo más delgado')
    filas.append((ch,iou,', '.join(notas) or 'bien'))
print(f"parecido medio por letra: {tot/len(txt):.3f}")
for ch,iou,n in filas: print(f"  {ch}: {iou:.2f}  {n}")
if a.hoja:
    s=6; Hh=max(T.shape[0],R.shape[0])
    out=Image.new('RGB',((T.shape[1]+10)*s,(Hh*2+10)*s),(250,250,247))
    out.paste(Image.fromarray((T*255).astype(np.uint8)).resize((T.shape[1]*s,T.shape[0]*s),Image.NEAREST),(0,0))
    ry,rx=np.nonzero(R); Rc=R[ry.min():ry.max()+1,rx.min():rx.max()+1]
    out.paste(Image.fromarray((Rc*255).astype(np.uint8)).resize((Rc.shape[1]*s,Rc.shape[0]*s),Image.NEAREST),(0,(Hh+10)*s))
    out.save(a.hoja); print('hoja',a.hoja)
