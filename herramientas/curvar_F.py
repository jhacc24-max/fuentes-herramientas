#!/usr/bin/env python3
"""Ejemplo: redibuja la F de una fuente (tipo Gemunu Libre: barra superior + asta) con la esquina superior
izquierda curva, como en la tarjeta CMR. Uso: python3 curvar_F.py entrada.ttf salida.ttf [radio]"""
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
src,out=sys.argv[1:3]; r=int(sys.argv[3]) if len(sys.argv)>3 else 110
f=TTFont(src); g=f['glyf']; n=f.getBestCmap()[ord('F')]; c=g[n].coordinates
xs=[x for x,y in c]; ys=[y for x,y in c]
L,T=min(xs),max(ys)                         # borde izquierdo y alto de la F
stemR=sorted(set(xs))[2]                     # borde derecho del asta (179 en Gemunu 650)
topR=max(xs); barB=min(y for x,y in c if x==topR)          # barra superior: derecha y borde de abajo
midR=sorted(set(xs))[-2]; midT=max(y for x,y in c if x==midR); midB=min(y for x,y in c if x==midR)
ri=r//3
p=TTGlyphPen(None)
p.moveTo((L,0)); p.lineTo((L,T-r)); p.qCurveTo((L,T),(L+r,T))          # esquina curva exterior
p.lineTo((topR,T)); p.lineTo((topR,barB)); p.lineTo((stemR+ri,barB)); p.qCurveTo((stemR,barB),(stemR,barB-ri))
p.lineTo((stemR,midT)); p.lineTo((midR,midT)); p.lineTo((midR,midB)); p.lineTo((stemR,midB)); p.lineTo((stemR,0)); p.closePath()
g[n]=p.glyph(); g[n].recalcBounds(g); f.save(out); print('F curva guardada en',out)
