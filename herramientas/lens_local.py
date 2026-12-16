#!/usr/bin/env python3
"""Corre el modelo Lens (github.com/mixfont/lens) sobre un recorte local, sin OCR ni descarga.
Uso: python3 -I lens_local.py RUTA_REPO_LENS RECORTE.png [--invertir] [--top 8]
Licencia de Lens: uso personal/no comercial; para uso comercial pedir permiso a Mixfont."""
import sys, argparse
from pathlib import Path
ap=argparse.ArgumentParser(); ap.add_argument('repo'); ap.add_argument('img'); ap.add_argument('--invertir',action='store_true'); ap.add_argument('--top',type=int,default=8)
a=ap.parse_args(); sys.path.insert(0,a.repo)
from PIL import Image, ImageOps
import lens_inference as L
im=Image.open(a.img).convert('L')
if a.invertir: im=ImageOps.invert(im)
im=ImageOps.autocontrast(im).convert('RGB')
b=L.get_model_bundle(Path(a.repo)/'model'/'font_classifier.pt')
for r in L.run_model(im,b,a.top): print(r)
