"""Cielo notturno della Val d'Orcia: texture T_Stelle (azimut x altezza, 4096x1024, dall'orizzonte allo zenit)
con le stelle vere fino alla magnitudine 6 (posizioni e colori da d3-celestial, licenza BSD, vedi
cielo_notte_dati/LICENSE.d3-celestial), la Via Lattea (modello semplice in coordinate galattiche) e una cometa
con la coda verso l'alto. Cielo visto da latitudine 43,1° N con tempo siderale 19,5 h (fine estate, prima sera):
Cigno e Lira allo zenit, Via Lattea da nord-est a sud-ovest, Orsa Maggiore bassa a nord-ovest.
Coordinate della texture: u = azimut da nord verso est (0..1), v = 0 allo zenit, 1 all'orizzonte.
Uscita: Saved/ImportSource/CieloNotte/T_Stelle.png (RGB, sRGB)."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter
QUI = os.path.dirname(os.path.abspath(__file__)); DATI = os.path.join(QUI, '..', 'cielo_notte_dati')
OUT = os.path.expanduser('~/Documents/Unreal Projects/FitClaudeToscana/Saved/ImportSource/CieloNotte')
os.makedirs(OUT, exist_ok=True)
W, H = 4096, 1024
LAT = math.radians(43.1); LST = 19.5 * 15.0

def altaz(ra, dec):   # gradi -> radianti (alt, az da nord verso est)
    ha = np.radians(LST - ra); d = np.radians(dec)
    sa = np.sin(LAT) * np.sin(d) + np.cos(LAT) * np.cos(d) * np.cos(ha)
    alt = np.arcsin(np.clip(sa, -1, 1))
    az = np.arctan2(-np.cos(d) * np.sin(ha), np.sin(d) * np.cos(LAT) - np.cos(d) * np.cos(ha) * np.sin(LAT))
    return alt, np.mod(az, 2 * np.pi)

img = np.zeros((H, W, 3), np.float32)
# --- Via Lattea: modello in coordinate galattiche (banda di ~8°, più larga e luminosa verso il centro nel
# Sagittario, fenditura scura del Cigno), con grana irregolare ---
u = (np.arange(W) + 0.5) / W; v = (np.arange(H) + 0.5) / H
az = u[None, :] * 2 * np.pi; alt = (1.0 - v[:, None]) * (np.pi / 2)
sd = np.sin(alt) * np.sin(LAT) + np.cos(alt) * np.cos(LAT) * np.cos(az)
dec = np.arcsin(np.clip(sd, -1, 1))
ha = np.arctan2(-np.sin(az) * np.cos(alt), np.sin(alt) * np.cos(LAT) - np.cos(alt) * np.cos(az) * np.sin(LAT))
ra = np.radians(np.mod(LST - np.degrees(ha), 360.0))
rag, deg_, lnc = np.radians(192.85948), np.radians(27.12825), np.radians(122.93192)
sb = np.sin(dec) * np.sin(deg_) + np.cos(dec) * np.cos(deg_) * np.cos(ra - rag)
gb = np.degrees(np.arcsin(np.clip(sb, -1, 1)))
gl = np.degrees(lnc - np.arctan2(np.cos(dec) * np.sin(ra - rag), np.sin(dec) * np.cos(deg_) - np.cos(dec) * np.sin(deg_) * np.cos(ra - rag)))
gl = (gl + 180.0) % 360.0 - 180.0            # -180..180, 0 = centro galattico
larg = 6.0 + 6.0 * np.exp(-(gl / 40.0) ** 2)
m = np.exp(-(gb / larg) ** 2) * (0.45 + 0.55 * np.exp(-(gl / 55.0) ** 2))
rift = np.exp(-((gb - 1.5) / 2.2) ** 2) * np.exp(-((gl - 50.0) / 28.0) ** 2) * 0.6 + np.exp(-((gb + 1.0) / 2.0) ** 2) * np.exp(-((gl - 8.0) / 12.0) ** 2) * 0.4
m = m * (1.0 - rift)
rng = np.random.default_rng(3)
grana = np.asarray(Image.fromarray((rng.random((H // 2, W // 2)) * 255).astype(np.uint8)).resize((W, H)).filter(ImageFilter.GaussianBlur(2)), np.float32) / 255.0
m = m * (0.55 + 0.9 * grana * grana)
img += (m ** 1.2)[..., None] * np.array([0.20, 0.21, 0.25], np.float32)
# stelline deboli della Via Lattea (non risolte)
n = 60000; ys = rng.integers(0, H, n); xs = rng.integers(0, W, n); keep = rng.random(n) < m[ys, xs] ** 1.5
img[ys[keep], xs[keep]] += rng.random((keep.sum(), 1)).astype(np.float32) * 0.35

# --- stelle ---
def colore(bv):
    try: bv = float(bv)
    except Exception: bv = 0.6
    t = np.clip((bv + 0.3) / 2.0, 0, 1)
    return np.array([0.75 + 0.25 * t, 0.82 + 0.05 * (1 - abs(t - 0.4)), 1.0 - 0.45 * t], np.float32)
stars = json.load(open(os.path.join(DATI, 'stars.6.json')))['features']
nv = 0
for s in stars:
    ra, de = s['geometry']['coordinates']; mag = s['properties']['mag']
    a, z = altaz(np.array([ra % 360.0]), np.array([de]))
    a = float(a[0]); z = float(z[0])
    if a < -0.02: continue
    nv += 1
    x = z / (2 * np.pi) * W; y = (1.0 - a / (np.pi / 2)) * H
    b = min(10 ** (-0.4 * (mag - 1.5)), 8.0) ** 0.55 * 1.6
    sg = 0.6 + max(0.0, 3.5 - mag) * 0.3
    su = sg / max(math.cos(a), 0.06); r = int(math.ceil(3 * max(su, sg)))
    x0, y0 = int(x), int(y)
    for yy in range(max(0, y0 - r), min(H, y0 + r + 1)):
        for xx in range(x0 - int(3 * su) - 1, x0 + int(3 * su) + 2):
            g = math.exp(-(((xx + 0.5 - x) / su) ** 2 + ((yy + 0.5 - y) / sg) ** 2) / 2)
            if g > 0.003: img[yy, xx % W] += colore(s['properties'].get('bv')) * (b * g)
print('stelle sopra l\'orizzonte', nv)

# --- cometa: nucleo + chioma a ovest-nord-ovest, coda lunga verso l'alto e un po' a destra ---
cz, ca = math.radians(292.0), math.radians(17.0)
for i in range(1400):
    t = i / 1400.0
    zz = cz + math.radians(6.0) * t + math.radians(2.0) * t * t; aa = ca + math.radians(16.0) * t
    x = zz / (2 * np.pi) * W; y = (1.0 - aa / (np.pi / 2)) * H
    w = (1.5 + 14.0 * t) ; inten = 0.05 * (1 - t) ** 1.4
    r = int(3 * w)
    for yy in range(max(0, int(y) - r), min(H, int(y) + r + 1)):
        for xx in range(int(x) - r, int(x) + r + 1):
            g = math.exp(-(((xx - x) ** 2 + (yy - y) ** 2) / (2 * w * w)))
            img[yy, xx % W] += np.array([0.75, 0.9, 1.0], np.float32) * inten * g
x = cz / (2 * np.pi) * W; y = (1.0 - ca / (np.pi / 2)) * H
for yy in range(int(y) - 12, int(y) + 13):
    for xx in range(int(x) - 12, int(x) + 13):
        d2 = (xx - x) ** 2 + (yy - y) ** 2
        img[yy, xx] += np.array([0.9, 1.0, 1.0], np.float32) * (1.6 * math.exp(-d2 / 3.0) + 0.35 * math.exp(-d2 / 30.0))

out = np.clip(img, 0, 1) ** (1 / 2.2)
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'T_Stelle.png'))
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).resize((1024, 256)).save(os.path.join(OUT, 'anteprima_stelle.png'))
print('ok', OUT)
