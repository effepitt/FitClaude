"""Texture procedurali per le rive: card di canneto e carice (RGBA, alfa = maschera), normale delle increspature
dell'acqua e rumore della schiuma (tileabili). Uso: .venv/bin/python make_textures_rive.py OUTDIR"""
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5)

def card(name, W, H, n_steli, h_rng, curva, col_fusto, col_cima=None, pannocchie=False, larg=(2, 4)):
    """steli/foglie disegnati dal basso; la card occupa tutta l'immagine (base = fondo)"""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for _ in range(n_steli):
        x0 = rng.normal(W / 2, W * 0.18); h = rng.uniform(*h_rng) * H
        bend = rng.normal(0, curva) * W; w = rng.uniform(*larg)
        pts = []
        for t in np.linspace(0, 1, 14):
            pts.append((x0 + bend * t ** 2, H - t * h))
        c = np.array(col_fusto) * rng.uniform(0.75, 1.2)
        for (xa, ya), (xb, yb), t in zip(pts, pts[1:], np.linspace(0, 1, 13)):
            cc = c if col_cima is None else c * (1 - t) + np.array(col_cima) * t
            d.line([(xa, ya), (xb, yb)], fill=tuple(int(v) for v in np.clip(cc, 0, 255)) + (255,), width=max(1, int(w * (1 - 0.7 * t))))
        if pannocchie:   # foglie nastriformi lungo il culmo e pannocchia piumosa in cima (cannuccia di palude)
            for t in rng.uniform(0.15, 0.8, 4):
                k = int(t * 13); xa, ya = pts[k]; sd = rng.choice([-1, 1]); L = rng.uniform(0.12, 0.22) * H
                lf = [(xa + sd * L * u * 0.8, ya - L * (u - 0.9 * u * u)) for u in np.linspace(0, 1, 8)]
                lc = tuple(int(v) for v in np.clip(np.array(col_fusto) * rng.uniform(0.8, 1.1), 0, 255)) + (255,)
                for (x1, y1), (x2, y2), u in zip(lf, lf[1:], np.linspace(0, 1, 7)): d.line([(x1, y1), (x2, y2)], fill=lc, width=max(1, int(9 * (1 - u))))
            xe, ye = pts[-1]
            for _ in range(70):
                px, py = xe + rng.normal(0, W * 0.009) + bend * 0.03, ye + abs(rng.normal(0, H * 0.025))
                g = rng.uniform(0.9, 1.1)
                pc = (int(168 * g), int(156 * g), int(128 * g), 255)
                d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=pc)
    img = img.filter(ImageFilter.SMOOTH)
    a = np.array(img); a[..., 3] = np.where(a[..., 3] > 90, 255, 0)   # alfa netta per masked
    # colore anche sotto l'alfa: evita aloni scuri con il mipmap
    rgb = a[..., :3].astype(float); m = a[..., 3] > 0
    mean = rgb[m].mean(0) if m.any() else np.array([90, 100, 60])
    rgb[~m] = mean; a[..., :3] = rgb.astype(np.uint8)
    Image.fromarray(a).save(f'{OUT}/{name}.png'); print(name)

card('T_Canna_D', 512, 1024, 45, (0.7, 0.96), 0.10, (112, 124, 66), (146, 138, 92), pannocchie=True, larg=(6, 9))
card('T_Carice_D', 512, 512, 80, (0.45, 0.95), 0.35, (78, 102, 46), (128, 132, 72), larg=(5, 10))

def tile_noise(N, sig):
    w = np.fft.fft2(rng.standard_normal((N, N)))
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N)))
    return np.real(np.fft.ifft2(w * np.exp(-(f * N / sig) ** 2)))
N = 512
h = tile_noise(N, 24) + 0.5 * tile_noise(N, 60) + 0.25 * tile_noise(N, 120)
h = (h - h.min()) / (h.max() - h.min())
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 6; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 6
nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
nm = np.dstack([(-gx * nz + 1) * 127.5, (-gy * nz + 1) * 127.5, (nz + 1) * 127.5])
Image.fromarray(nm.astype(np.uint8)).save(f'{OUT}/T_AcquaOnde_N.png'); print('T_AcquaOnde_N')
s = tile_noise(N, 40) + 0.6 * tile_noise(N, 110)
s = (s - s.min()) / (s.max() - s.min())
Image.fromarray((s * 255).astype(np.uint8)).save(f'{OUT}/T_Schiuma.png'); print('T_Schiuma')
