"""Disegna il percorso (e i nomi dei luoghi) sopra una cattura panoramica, proiettando la spline con la stessa camera.
Uso: .venv/bin/python pano_percorso.py in.png out.png "x y z pitch yaw fov" [out_dir]"""
import sys, csv, json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
src, dst, cam = sys.argv[1], sys.argv[2], [float(v) for v in sys.argv[3].split()]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
H = np.array(Image.open(f'{OUT}/heightmap_4033.png')).astype(float); ZS = json.load(open(f'{OUT}/meta.json'))['landscape_scale'][2]
def g(x, y): return (H[int(np.clip(y / 400, 0, 4032)), int(np.clip(x / 400, 0, 4032))] - 32768) / 128 * ZS
P = np.array([(float(r['X']), float(r['Y'])) for r in csv.DictReader(open(f'{OUT}/percorso_spline.csv'))])
L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))] / 1e5
im = Image.open(src).convert('RGB'); W, Hh = im.size; d = ImageDraw.Draw(im, 'RGBA')
cx, cy, cz, pit, yaw, fov = cam; p, y = math.radians(pit), math.radians(yaw)
f = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])
r = np.array([-math.sin(y), math.cos(y), 0.0]); u = np.array([-math.sin(p) * math.cos(y), -math.sin(p) * math.sin(y), math.cos(p)])
k = (W / 2) / math.tan(math.radians(fov / 2))
def proj(x, yy, z):
    v = np.array([x - cx, yy - cy, z - cz]); zf = v @ f
    if zf < 100: return None
    return (W / 2 + (v @ r) / zf * k, Hh / 2 - (v @ u) / zf * k)
pts = [proj(x, yy, g(x, yy) + 200) for x, yy in P] + [None]
lw = max(3, int(W / 400))
seg = []
for q in pts:
    if q is None or not (-W < q[0] < 2 * W and -Hh < q[1] < 2 * Hh):
        if len(seg) > 1: d.line(seg, fill=(255, 70, 20, 230), width=lw, joint='curve')
        seg = []
    else: seg.append(q)
try: font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', max(16, int(W / 70)))
except Exception: font = ImageFont.load_default()
def etichetta(testo, x, yy, z):
    q = proj(x, yy, z)
    if q and 0 < q[0] < W and 0 < q[1] < Hh:
        d.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], fill=(255, 255, 255, 240), outline=(0, 0, 0, 200))
        tw = d.textlength(testo, font=font)
        d.rectangle([q[0] + 9, q[1] - 14, q[0] + 17 + tw, q[1] + 14], fill=(0, 0, 0, 140))
        d.text((q[0] + 13, q[1] - 11), testo, fill=(255, 255, 255, 255), font=font)
LUOGHI = [('Vitaleta', 1.65), ('Pienza', 6.83), ('Monticchiello', 10.80), ('Ponte sull\'Orcia', 16.55), ('Bagno Vignoni', 25.61), ('San Quirico', 30.04)]
for nome, km in LUOGHI:
    i = int(np.argmin(np.abs(L - km))); etichetta(f'{nome} · km {km:.1f}'.replace('.', ','), P[i, 0], P[i, 1], g(*P[i]) + 200)
im.save(dst); print('PP', dst)
