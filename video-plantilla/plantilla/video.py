"""Genera el video desde un config JSON.

  python plantilla/video.py ejemplo/config.json salida.mp4
  python plantilla/video.py ejemplo/config.json vista.png --cuadro 12.5     # un cuadro fijo para revisar
  python plantilla/video.py ejemplo/config.json prueba.mp4 --desde 8 --hasta 16
  opciones: --sin-musica  --hilos 4  --calidad 19 (crf: menor = mejor)
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estado  # noqa: E402

_V = None


def iniciar(ruta):
    global _V
    estado.cargar(ruta)
    from escenas import Video
    _V = Video()


def cuadro(t):
    return _V.cuadro(t).tobytes()


def main():
    ap = argparse.ArgumentParser(description='Video de producto con celular 3D desde un config JSON')
    ap.add_argument('config'); ap.add_argument('salida')
    ap.add_argument('--cuadro', type=float, help='guarda solo el cuadro de ese segundo (PNG)')
    ap.add_argument('--desde', type=float, default=0.0); ap.add_argument('--hasta', type=float)
    ap.add_argument('--sin-musica', action='store_true')
    ap.add_argument('--hilos', type=int, default=os.cpu_count() or 2)
    ap.add_argument('--calidad', type=int, default=19)
    a = ap.parse_args()

    iniciar(a.config)
    S = estado.S
    if a.cuadro is not None:
        _V.cuadro(a.cuadro).save(a.salida)
        print('cuadro guardado', a.salida); return

    ff = shutil.which('ffmpeg')
    if not ff:
        sys.exit('Falta FFmpeg: instálalo (Windows: winget install Gyan.FFmpeg · Linux: apt install ffmpeg) y vuelve a correr.')
    fin = min(a.hasta or _V.FIN, _V.FIN)
    ts = [a.desde + i / S.FPS for i in range(int((fin - a.desde) * S.FPS))]
    tmp = tempfile.mkdtemp(prefix='video-plantilla-')
    solo_video = os.path.join(tmp, 'video.mp4')
    p = subprocess.Popen([ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{S.W}x{S.H}', '-r', str(S.FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(a.calidad), '-pix_fmt', 'yuv420p',
                          '-movflags', '+faststart', solo_video], stdin=subprocess.PIPE)
    with Pool(max(1, a.hilos), initializer=iniciar, initargs=(a.config,)) as pool:
        for i, b in enumerate(pool.imap(cuadro, ts, chunksize=2)):
            p.stdin.write(b)
            if i % 90 == 0: print(f'{i}/{len(ts)} cuadros', flush=True)
    p.stdin.close(); p.wait()

    m = S.cfg.get('musica', {})
    if a.sin_musica or m.get('activar', True) is False:
        shutil.move(solo_video, a.salida)
    else:
        if m.get('archivo'):    # música propia (revisa que tengas derecho a usarla)
            audio = S.ruta(m['archivo'])
        else:
            import musica
            audio = os.path.join(tmp, 'musica.wav')
            musica.guardar(audio, musica.crear(_V.FIN, _V.eventos_sonido(), float(m.get('bpm', 122)), _V.T_I + .1))
        subprocess.run([ff, '-y', '-loglevel', 'error', '-i', solo_video, '-ss', str(a.desde), '-i', audio,
                        '-filter:a', f'volume={float(m.get("volumen", 1.0))}', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                        '-shortest', a.salida], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print('listo', a.salida)


if __name__ == '__main__':
    main()
