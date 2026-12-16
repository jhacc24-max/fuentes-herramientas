#!/usr/bin/env python3
"""Prueba si agrandar una imagen chica (superresolución) ayuda a identificar o trazar letras.
Compara cada método contra una versión en alta del mismo texto (IoU de la forma de las letras).
Uso: python3 probar_superresolucion.py chica_color.png alta_mascara.png [--oscuro] [--modelos /carpeta/modelos]
  chica_color.png: recorte enderezado de la foto chica (texto claro sobre fondo, o --oscuro).
  alta_mascara.png: recorte en alta del mismo texto, texto blanco sobre negro.
Modelos opcionales (abiertos): RealESRGAN_x4plus.pth y RealESRGAN_x4plus_anime_6B.pth (guardarlos en ./modelos o indicar --modelos; github.com/xinntao/Real-ESRGAN,
releases; se cargan con `pip install spandrel`), FSRCNN_x4.pb (github.com/Saafke/FSRCNN_Tensorflow) y EDSR_x4.pb
(github.com/Saafke/EDSR_Tensorflow) con `pip install "opencv-contrib-python-headless<5"`.
Prueba tarjeta Interbank (2026-12): Lanczos 0,80 = FSRCNN 0,80 = EDSR 0,80 > Real-ESRGAN anime 0,79 > Real-ESRGAN 0,70.
La superresolución con IA inventa textura y deforma letras: no recupera la forma real."""
import sys, os, numpy as np, cv2
from PIL import Image
from skimage import measure, filters
a=sys.argv[1:]; osc='--oscuro' in a; a=[x for x in a if x!='--oscuro']
dm='modelos'
if '--modelos' in a: i=a.index('--modelos'); dm=a[i+1]; del a[i:i+2]
src=np.array(Image.open(a[0]).convert('RGB'))
def bbox(m): ys,xs=np.nonzero(m); return m[ys.min():ys.max()+1, xs.min():xs.max()+1]
hd=bbox(np.array(Image.open(a[1]).convert('L'))>128)
def up(n):
    if n=='lanczos': return cv2.resize(src,None,fx=4,fy=4,interpolation=cv2.INTER_LANCZOS4)
    if n in('fsrcnn','edsr'):
        s=cv2.dnn_superres.DnnSuperResImpl_create(); s.readModel(f'{dm}/{n.upper()}_x4.pb'); s.setModel(n,4)
        return s.upsample(src[:,:,::-1])[:,:,::-1]
    import torch; from spandrel import ModelLoader
    m=ModelLoader().load_from_file(f'{dm}/{n}.pth').model.eval()
    with torch.no_grad(): o=m(torch.from_numpy(src).permute(2,0,1).float()[None]/255)[0].clamp(0,1).permute(1,2,0).numpy()
    return (o*255).astype(np.uint8)
def mask(img):
    mn=img.min(2).astype(float); mn=255-mn if osc else mn
    m=mn>filters.threshold_otsu(mn); lab=measure.label(m); ps=measure.regionprops(lab); big=max(p.area for p in ps)
    return bbox(np.isin(lab,[p.label for p in ps if p.area>0.05*big]))
ms=['lanczos']+[n for n,f in [('fsrcnn','FSRCNN_x4.pb'),('edsr','EDSR_x4.pb'),('RealESRGAN_x4plus_anime_6B','RealESRGAN_x4plus_anime_6B.pth'),('RealESRGAN_x4plus','RealESRGAN_x4plus.pth')] if os.path.exists(f'{dm}/{f}')]
for n in ms:
    try: m=mask(up(n))
    except Exception as e: print(n,'no se pudo:',e); continue
    r=np.array(Image.fromarray(m.astype(np.uint8)*255).resize((hd.shape[1],hd.shape[0]),Image.LANCZOS))>128
    print(f'{n:28s} parecido con la alta {(r&hd).sum()/(r|hd).sum():.3f}')
