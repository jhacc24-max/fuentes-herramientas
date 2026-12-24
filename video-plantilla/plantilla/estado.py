"""Estado compartido del video: tamaño, colores, fuentes y configuración.

Se llena con `cargar(ruta_config)` antes de dibujar. Todos los módulos leen de `S`.
"""
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TEMAS = {
    # tonos cálidos oscuros
    'oscuro': {
        'fondo1': [38, 22, 13], 'fondo2': [92, 58, 36], 'manchas': [[139, 97, 69], [66, 186, 138], [200, 150, 110]],
        'particulas': [255, 225, 190], 'acento': [130, 213, 175], 'acento2': [66, 186, 138],
        'texto': [255, 255, 255], 'texto_sub': [240, 220, 205], 'sombra_texto': 0.75,
        'cuerpo_celular': [150, 112, 84], 'dorso_celular': [86, 56, 38],
    },
    # fondo claro: textos oscuros, sombras suaves
    'claro': {
        'fondo1': [250, 245, 238], 'fondo2': [233, 222, 208], 'manchas': [[255, 214, 170], [150, 215, 190], [210, 200, 255]],
        'particulas': [180, 140, 100], 'acento': [22, 150, 104], 'acento2': [22, 150, 104],
        'texto': [28, 22, 18], 'texto_sub': [90, 72, 60], 'sombra_texto': 0.18,
        'cuerpo_celular': [60, 60, 66], 'dorso_celular': [40, 40, 46],
    },
}

FUENTES = {
    'titulo': 'BricolageGrotesque.ttf@800',
    'marca': 'BricolageGrotesque.ttf@800',
    'sub': 'Inter.ttf@500',
    'ui': 'Inter.ttf@700',
    'ui_medio': 'Inter.ttf@500',
}


class Estado:
    def __init__(self):
        self.cfg = {}
        self.base = RAIZ          # carpeta del config (rutas relativas)
        self.W, self.H, self.FPS = 1080, 1920, 30
        self.vertical = True
        self.F = 1900.0           # distancia focal de la cámara 3D
        self.col = dict(TEMAS['oscuro'])
        self.fuentes = dict(FUENTES)

    def ruta(self, p):
        if not p:
            return None
        return p if os.path.isabs(p) else os.path.join(self.base, p)


S = Estado()


def _tupla(c):
    return tuple(int(v) for v in c)


def cargar(ruta):
    with open(ruta, encoding='utf-8') as f:
        cfg = json.load(f)
    S.cfg = cfg
    S.base = os.path.dirname(os.path.abspath(ruta))
    S.vertical = cfg.get('formato', 'vertical') != 'horizontal'
    S.W, S.H = (1080, 1920) if S.vertical else (1920, 1080)
    S.FPS = int(cfg.get('fps', 30))
    S.F = 1900.0 if S.vertical else 1050.0
    tema = dict(TEMAS.get(cfg.get('tema', 'oscuro'), TEMAS['oscuro']))
    tema.update(cfg.get('colores', {}))
    S.col = {k: ([_tupla(x) for x in v] if k == 'manchas' else (v if isinstance(v, float) else _tupla(v)))
             for k, v in tema.items()}
    S.fuentes = dict(FUENTES)
    S.fuentes.update(cfg.get('fuentes', {}))
    return cfg
