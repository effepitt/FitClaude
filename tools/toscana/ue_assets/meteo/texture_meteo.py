"""Texture procedurali della vetrina meteo (nessun asset di terzi).
Uso: .venv/bin/python -I texture_meteo.py  -> Saved/ImportSource/Meteo/T_Pioggia.png, T_Neve.png (scala di grigi, tile senza giunture)"""
import os, numpy as np
from PIL import Image
OUT = os.path.expanduser('~/Documents/Unreal Projects/FitClaudeToscana/Saved/ImportSource/Meteo'); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5)
# pioggia: righe verticali sottili e chiare, lunghezze e intensità diverse (tile 256 x 1024, ripetibile in x e y)
W, H = 256, 1024; img = np.zeros((H, W))
for _ in range(220):
    x = rng.integers(W); y = rng.integers(H); L = rng.integers(40, 160); a = rng.uniform(0.25, 1.0)
    prof = np.sin(np.linspace(0, np.pi, L)) ** 0.7 * a
    ys = (y + np.arange(L)) % H
    img[ys, x] = np.maximum(img[ys, x], prof)
    img[ys, (x + 1) % W] = np.maximum(img[ys, (x + 1) % W], prof * 0.35)
Image.fromarray((img * 255).astype(np.uint8)).save(f'{OUT}/T_Pioggia.png')
# neve: fiocchi morbidi di dimensioni diverse (tile 512 x 512)
N = 512; img = np.zeros((N, N)); yy, xx = np.mgrid[0:N, 0:N]
for _ in range(260):
    cx, cy = rng.uniform(0, N, 2); r = rng.choice([1.2, 1.8, 2.6, 3.6], p=[0.45, 0.3, 0.17, 0.08]); a = rng.uniform(0.5, 1.0)
    dx = (xx - cx + N / 2) % N - N / 2; dy = (yy - cy + N / 2) % N - N / 2
    img = np.maximum(img, a * np.exp(-(dx * dx + dy * dy) / (2 * r * r)))
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(f'{OUT}/T_Neve.png')
print('ok', OUT)
