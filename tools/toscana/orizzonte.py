"""Orizzonte lontano (Monte Amiata, Montalcino, Radicofani...) come mesh OBJ attorno al landscape.
Uso: python3 orizzonte.py work out   (dopo build_toscana.py: usa out/meta.json)
Coordinate UE come il landscape (cm, X est, Y sud, origine angolo NW). Include curvatura terrestre.
"""
import sys, os, json, pickle
import numpy as np, rasterio
from rasterio.merge import merge
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image

W, OUT = sys.argv[1], sys.argv[2]
meta = json.load(open(f'{OUT}/meta.json'))
tr = pickle.load(open(f'{W}/tr.pkl', 'rb')); R = np.load(f'{W}/routeXY.npy')
lat0 = 43.05; px = tr.a * 111320 * np.cos(np.radians(lat0)); py = -tr.e * 110950
SIZE = meta['size_m']; hmin = meta['hmin']; zscale = meta['landscape_scale'][2]
cx = (R[:, 0].min() + R[:, 0].max()) / 2; cy = (R[:, 1].min() + R[:, 1].max()) / 2
x0 = cx - SIZE / 2; ynorth = cy + SIZE / 2
tiles = [rasterio.open(f'{W}/cop_{t}.tif') for t in ('N43_00_E011_00', 'N42_00_E011_00')]
z, trb = merge(tiles, bounds=(11.20, 42.70, 11.9998, 43.40))
z = gaussian_filter(z[0].astype(float), 2)
STEP = 250.0
def ll2m(lon, lat):
    return (lon - tr.c) / tr.a * px - x0, ynorth + (tr.f - lat) / (-tr.e) * py
# griglia in metri landscape
xa, ya = ll2m(trb.c, trb.f); xb, yb = ll2m(trb.c + z.shape[1] * trb.a, trb.f + z.shape[0] * trb.e)
gx = np.arange(xa, xb, STEP); gy = np.arange(ya, yb, STEP)
GX, GY = np.meshgrid(gx, gy)
lon = tr.c + (GX + x0) / px * tr.a; lat = tr.f - (GY - ynorth) / py * (-tr.e)
col = (lon - trb.c) / trb.a; row = (lat - trb.f) / trb.e
H = map_coordinates(z, [row, col], order=1, mode='nearest')
mx, my = SIZE / 2, SIZE / 2
d = np.hypot(GX - mx, GY - my)
H = H - d ** 2 / (2 * 6371000 / 0.87)             # curvatura con rifrazione
inside = (GX > 150) & (GX < SIZE - 150) & (GY > 150) & (GY < SIZE - 150)
# vicino al bordo del landscape abbassa di 3 m per non sovrapporsi
edge = (GX > -STEP) & (GX < SIZE + STEP) & (GY > -STEP) & (GY < SIZE + STEP)
H[edge] -= 3.0
n, m = H.shape
Zcm = (H - hmin) * 100 - 256 * zscale
# colore: campi chiari in basso, boschi scuri in montagna (Amiata), un po' di rumore
rng = np.random.default_rng(3)
gy_, gx_ = np.gradient(H, STEP); sl = np.hypot(gx_, gy_)
noise = gaussian_filter(rng.random(H.shape), 1.5)
wood = np.clip((H - 650) / 250, 0, 1) + np.clip((sl - 0.18) / 0.15, 0, 1) * 0.6
wood = np.clip(wood + (noise - 0.5), 0, 1)
fields = np.array([150, 140, 90]) * (0.85 + 0.3 * noise[..., None])
img = fields * (1 - wood[..., None]) + np.array([58, 70, 42]) * wood[..., None]
Image.fromarray(img.astype(np.uint8)).resize((2048, 2048), Image.BILINEAR).save(f'{OUT}/orizzonte_color.png')
with open(f'{OUT}/orizzonte.obj', 'w') as fo:
    fo.write('# orizzonte FitClaude Toscana, cm UE\nmtllib orizzonte.mtl\nusemtl orizzonte\n')
    for r in range(n):
        for c in range(m):
            # OBJ: Y-up convenzione? qui scriviamo X, Y, Z di UE: importare con "Convert Scene" disattivato
            fo.write(f'v {GX[r, c] * 100:.0f} {GY[r, c] * 100:.0f} {Zcm[r, c]:.0f}\n')
    for r in range(n):
        for c in range(m):
            fo.write(f'vt {c / (m - 1):.5f} {1 - r / (n - 1):.5f}\n')
    for r in range(n - 1):
        for c in range(m - 1):
            if inside[r, c] and inside[r + 1, c + 1] and inside[r + 1, c] and inside[r, c + 1]: continue
            a = r * m + c + 1; b = a + 1; cc = a + m; dd = cc + 1
            fo.write(f'f {a}/{a} {cc}/{cc} {b}/{b}\nf {b}/{b} {cc}/{cc} {dd}/{dd}\n')
open(f'{OUT}/orizzonte.mtl', 'w').write('newmtl orizzonte\nmap_Kd orizzonte_color.png\n')
# borghi lontani (sagome): Montalcino, Radicofani, Torrenieri, Contignano
far = {'Montalcino': (11.4892, 43.0581, 300, 260, 2), 'Radicofani': (11.7700, 42.8964, 160, 90, 1),
       'Torrenieri': (11.5486, 43.0864, 180, 90, 0), 'Castelmuzio': (11.6083, 43.1406, 90, 40, 1)}
zfun = lambda x, y: map_coordinates(H, [[(y - gy[0]) / STEP], [(x - gx[0]) / STEP]], order=1)[0]
with open(f'{OUT}/borghi_lontani.csv', 'w') as fo:
    fo.write('Name,Tipo,X,Y,Z,Yaw,SX,SY,SZ,Borgo\n'); i = 0
    for nm, (lo, la, R0, nh, ntow) in far.items():
        tx, ty = ll2m(lo, la)
        if 0 < tx < SIZE and 0 < ty < SIZE: continue
        for _ in range(nh):
            rr = R0 * np.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi)
            x, y = tx + rr * np.cos(a), ty + rr * np.sin(a)
            fo.write(f'casa{i},casa,{x * 100:.0f},{y * 100:.0f},{(zfun(x, y) - hmin) * 100 - 256 * zscale - 100:.0f},{np.degrees(a):.0f},{rng.uniform(900, 1500):.0f},{rng.uniform(700, 1100):.0f},{rng.uniform(800, 1300):.0f},{nm}\n'); i += 1
        for k in range(ntow):
            x, y = tx + 30 * k, ty
            fo.write(f'torre{i},torre,{x * 100:.0f},{y * 100:.0f},{(zfun(x, y) - hmin) * 100 - 256 * zscale:.0f},0,1200,1200,{4500 if nm == "Radicofani" else 3000},{nm}\n'); i += 1
print('vertici', n * m, 'griglia', n, m)
