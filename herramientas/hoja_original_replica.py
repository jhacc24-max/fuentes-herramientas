#!/usr/bin/env python3
"""Hoja final: recorte en color (enderezado) a la izquierda y la réplica escrita con la fuente a la derecha,
en el mismo lugar y tamaño. Uso: python3 hoja_original_replica.py salida.png RECORTE_COLOR.png "Texto" fuente.ttf [RECORTE2 "Texto2" fuente2 ...] [--umbral 200] [--escala 4] [--oscuro]
--oscuro: texto oscuro o de color sobre fondo claro (logos sobre blanco); la réplica usa el color del texto."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
args=sys.argv[1:]; um=200; es=4; osc='--oscuro' in args
if osc: args.remove('--oscuro'); um=150
if '--umbral' in args: i=args.index('--umbral'); um=int(args[i+1]); del args[i:i+2]
if '--escala' in args: i=args.index('--escala'); es=int(args[i+1]); del args[i:i+2]
out=args[0]; trios=[args[i:i+3] for i in range(1,len(args),3)]
filas=[]
for rec,txt,fp in trios:
    c=Image.open(rec).convert('RGB'); r=np.asarray(c).astype(int); m=(r.min(2)<um) if osc else (r.min(2)>um)
    lab,n=ndimage.label(m); s=ndimage.sum(m,lab,range(1,n+1)); m=np.isin(lab,[i+1 for i,v in enumerate(s) if v>=max(8,0.01*max(s))])
    ys,xs=np.nonzero(m); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    # recortar al texto con margen
    pad=int((y1-y0)*0.6); bx=(max(0,x0-pad),max(0,y0-pad),min(c.width,x1+pad),min(c.height,y1+pad))
    c=c.crop(bx); m=m[bx[1]:bx[3],bx[0]:bx[2]]; ys,xs=np.nonzero(m); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    bg=tuple(int(v) for v in np.median(r[bx[1]:bx[3],bx[0]:bx[2]][~m],axis=0))
    tinta=tuple(int(v) for v in np.median(r[bx[1]:bx[3],bx[0]:bx[2]][m],axis=0)) if osc else (255,255,255)
    C=c.resize((c.width*es,c.height*es),Image.LANCZOS)
    rep=Image.new('RGB',C.size,bg); d=ImageDraw.Draw(rep); sz=20
    while True:
        f=ImageFont.truetype(fp,sz); b=f.getbbox(txt)
        if b[3]-b[1]>=(y1-y0)*es: break
        sz+=1
    d.text((x0*es-b[0],y0*es-b[1]),txt,font=f,fill=tinta)
    filas.append((C,rep,fp.split('/')[-1]))
W=max(a.width for a,_,_ in filas); lf=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',26)
sheet=Image.new('RGB',(W*2+60,sum(a.height+60 for a,_,_ in filas)+20),(250,250,247)); dd=ImageDraw.Draw(sheet); y=10
for a,b,name in filas:
    dd.text((20,y),'Original',fill=(30,30,30),font=lf); dd.text((W+40,y),'Réplica: '+name,fill=(30,30,30),font=lf)
    sheet.paste(a,(20,y+40)); sheet.paste(b,(W+40,y+40)); y+=a.height+60
sheet.save(out); print(out,sheet.size)
