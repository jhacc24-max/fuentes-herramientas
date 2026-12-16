#!/usr/bin/env python3
"""Ejemplo de fuente a medida con fontTools: toma una instancia estática (TTF con glyf),
alarga la pierna de la R por debajo de la línea base, junta un poco C-M-R y cambia el nombre.
Uso: python3 ejemplo_modificar_R.py base_estatica.ttf salida.ttf "Nombre Nuevo" [bajar] [derecha] [apretar]"""
import sys
from fontTools.ttLib import TTFont
src,out,name=sys.argv[1:4]
bajar=int(sys.argv[4]) if len(sys.argv)>4 else 70
derecha=int(sys.argv[5]) if len(sys.argv)>5 else 55
apretar=int(sys.argv[6]) if len(sys.argv)>6 else 70
f=TTFont(src); g=f['glyf']; R=g['R']
xmid=(R.xMin+R.xMax)/2
cs=R.coordinates
for i,(x,y) in enumerate(cs):
    if x>xmid and y<110:                       # puntos del pie de la pierna
        cs[i]=(x+derecha, y-bajar)
    elif x>xmid and 110<=y<270 and i>15:      # tramo medio de la pierna, menos movimiento
        cs[i]=(x+derecha//2, y-bajar//3)
R.recalcBounds(g)
for n in ('C','M'):
    adv,lsb=f['hmtx'][n]; f['hmtx'][n]=(adv-apretar,lsb)
# nombre nuevo (obligatorio por la licencia OFL si la fuente tiene "Reserved Font Name"; buena práctica siempre)
ps=name.replace(' ','')
for rec in f['name'].names:
    if rec.nameID in (1,4,16,21): rec.string=name
    elif rec.nameID==6: rec.string=ps+'-Regular'
    elif rec.nameID==3: rec.string=ps+';prueba'
f.save(out); print('guardada',out)
