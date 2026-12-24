"""Dibuja 4 pantallas de ejemplo de una app ficticia ("Tienda Demo") para probar la plantilla.
Con tu app real, cambia esto por capturas de 780 × 1688 (o cualquier celular vertical: se ajustan solas).
  python ejemplo/generar_pantallas.py
"""
import os
import sys

from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'plantilla'))
import estado  # noqa: E402
estado.S.base = AQUI
from motor import fuente  # noqa: E402

W, H = 780, 1688
CREMA, TINTA, GRIS, ACENTO, ACENTO2 = (250, 246, 240), (28, 22, 18), (120, 108, 98), (22, 150, 104), (31, 59, 115)
OUT = os.path.join(AQUI, 'pantallas')
os.makedirs(OUT, exist_ok=True)


def base(titulo):
    im = Image.new('RGBA', (W, H), CREMA + (255,)); d = ImageDraw.Draw(im)
    d.text((40, 22), '9:41', font=fuente('ui', 26), fill=TINTA)
    d.text((40, 125), titulo, font=fuente('titulo', 44), fill=TINTA, anchor='ls')
    # barra inferior
    d.rounded_rectangle((60, 1540, 720, 1650), 55, fill=(32, 28, 26, 255))
    for i, t in enumerate(['Inicio', 'Vender', 'Stock', 'Más']):
        x = 142 + i * 165
        d.ellipse((x - 14, 1562, x + 14, 1590), fill=ACENTO if i == 0 else (90, 84, 80))
        d.text((x, 1624), t, font=fuente('ui_medio', 22), fill=(240, 236, 230), anchor='ms')
    return im, d


def tarjeta(d, r, color=(255, 255, 255)):
    d.rounded_rectangle(r, 34, fill=color + (255,))


# 01 · inicio
im, d = base('Hola, Tienda Demo')
tarjeta(d, (20, 160, 760, 540), ACENTO2)
d.text((64, 190), 'Ventas de hoy', font=fuente('ui_medio', 30), fill=(220, 228, 245))
d.text((66, 338), '41', font=fuente('ui', 104), fill=(255, 255, 255), anchor='ls')
d.text((66, 400), 'productos vendidos', font=fuente('ui_medio', 28), fill=(220, 228, 245), anchor='ls')
for i in range(7):
    h = [60, 90, 70, 120, 100, 140, 110][i]
    d.rounded_rectangle((420 + i * 44, 500 - h, 450 + i * 44, 500), 8, fill=(120, 200, 170))
tarjeta(d, (20, 570, 760, 1000))
d.text((64, 640), 'Resumen', font=fuente('ui', 32), fill=TINTA)
for i, (n, t) in enumerate([('389', 'en stock'), ('17', 'por agotarse'), ('41', 'vendidos')]):
    x = 66 + i * 230
    d.text((x + 26, 752), n, font=fuente('ui', 80), fill=TINTA, anchor='ls')
    d.text((x + 26, 800), t, font=fuente('ui_medio', 24), fill=GRIS, anchor='ls')
d.rounded_rectangle((64, 860, 716, 960), 24, fill=(252, 236, 214))
d.text((92, 922), 'Quedan 3 de la talla M', font=fuente('ui_medio', 28), fill=(140, 84, 30), anchor='ls')
tarjeta(d, (20, 1030, 760, 1300))
for i, t in enumerate(['Vender', 'Stock', 'Pedidos', 'Reporte']):
    x = 90 + i * 165
    d.ellipse((x - 50, 1080, x + 50, 1180), fill=(ACENTO if i == 0 else (235, 228, 220)) + (255,))
    d.text((x, 1240), t, font=fuente('ui_medio', 26), fill=TINTA, anchor='ms')
tarjeta(d, (20, 1330, 760, 1450), (236, 246, 240))
d.text((64, 1402), 'Consejo: escanea para vender más rápido', font=fuente('ui_medio', 26), fill=(30, 100, 70), anchor='ls')
im.save(os.path.join(OUT, '01-inicio.png'))

# 02 · escanear
im, d = base('Escanear')
d.rounded_rectangle((32, 252, 748, 968), 36, fill=(52, 44, 38, 255))
d.rounded_rectangle((150, 430, 630, 780), 16, fill=(176, 128, 86, 255))
d.polygon([(150, 430), (200, 380), (680, 380), (630, 430)], fill=(196, 150, 104))
d.polygon([(630, 430), (680, 380), (680, 730), (630, 780)], fill=(140, 98, 62))
d.rounded_rectangle((300, 470, 480, 650), 10, fill=(255, 255, 255, 255))
for gx in range(6):
    for gy in range(6):
        if (gx * 7 + gy * 3) % 4 < 2:
            d.rectangle((318 + gx * 24, 488 + gy * 24, 338 + gx * 24, 508 + gy * 24), fill=TINTA)
d.text((390, 1000 + 40), 'Apunta al código de la caja', font=fuente('ui_medio', 28), fill=GRIS, anchor='ms')
d.text((40, 1180), 'Productos a vender', font=fuente('ui', 30), fill=TINTA, anchor='ls')
d.rounded_rectangle((32, 1205, 748, 1318), 28, outline=(220, 210, 200), width=3)
d.text((390, 1272), 'Aún no hay productos', font=fuente('ui_medio', 26), fill=GRIS, anchor='ms')
d.rounded_rectangle((32, 1360, 748, 1480), 40, fill=(200, 194, 188, 255))
d.text((390, 1430), 'Confirmar venta', font=fuente('ui', 36), fill=(255, 255, 255), anchor='mm')
im.save(os.path.join(OUT, '02-escanear.png'))

# 03 · cobro
im, d = base('Cobrar')
tarjeta(d, (20, 170, 760, 470))
d.text((64, 250), 'Total a cobrar', font=fuente('ui_medio', 30), fill=GRIS)
d.text((64, 400), 'S/ 120.00', font=fuente('titulo', 110), fill=TINTA, anchor='ls')
d.text((40, 560), 'Cómo paga', font=fuente('ui', 30), fill=TINTA, anchor='ls')
for i, (t, c) in enumerate([('Efectivo', (235, 228, 220)), ('Billetera digital', (214, 241, 253))]):
    y = 600 + i * 170
    d.rounded_rectangle((32, y, 748, y + 140), 30, fill=c + (255,))
    d.ellipse((60, y + 35, 130, y + 105), fill=(ACENTO if i else GRIS) + (255,))
    d.text((160, y + 82), t, font=fuente('ui', 34), fill=TINTA, anchor='ls')
d.rounded_rectangle((32, 1360, 748, 1480), 40, fill=ACENTO + (255,))
d.text((390, 1430), 'Registrar venta', font=fuente('ui', 36), fill=(255, 255, 255), anchor='mm')
im.save(os.path.join(OUT, '03-cobro.png'))

# 04 · reporte
im, d = base('Reporte del mes')
d.rounded_rectangle((520, 60, 748, 130), 35, fill=(33, 115, 70, 255))
d.text((634, 97), 'Excel', font=fuente('ui', 28), fill=(255, 255, 255), anchor='mm')
for i, (n, v) in enumerate([('Polo básico', 30), ('Casaca ligera', 18), ('Gorra', 12), ('Mochila', 9), ('Medias', 6)]):
    y = 190 + i * 210
    tarjeta(d, (20, y, 760, y + 180))
    d.text((64, y + 76), n, font=fuente('ui', 34), fill=TINTA, anchor='ls')
    d.text((64, y + 126), f'{v} vendidos este mes', font=fuente('ui_medio', 26), fill=GRIS, anchor='ls')
    d.rounded_rectangle((470, y + 70, 470 + v * 8, y + 110), 12, fill=ACENTO + (255,))
im.save(os.path.join(OUT, '04-reporte.png'))
print('pantallas en', OUT)
