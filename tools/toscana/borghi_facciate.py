"""Dettagli di facciata per le case dei borghi attraversati (entro DIST m dalla strada).
Uso: .venv/bin/python borghi_facciate.py [out]  ->  out/facciate.csv (Tipo,X,Y,Z,Yaw,Scale)
Le case sono scatole SM_B_Casa (pivot al centro in basso, muri fino a 0,80 * SZ, dimensioni SX/SY/SZ in cm).
Per ogni facciata visibile dalla strada (normale verso la strada, o casa molto vicina) e non coperta da un'altra casa:
piani da 3,1 m, finestre ogni ~3,2 m (persiane verdi o marroni per casa), al piano terra un portone nella campata più
centrale della facciata rivolta alla strada, qualche vaso sui davanzali. Gli elementi hanno la faccia vista verso +X:
Yaw = direzione della normale uscente della facciata."""
import sys, os, csv, json, math
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), 'out')
DIST, PIANO, CAMPATA = 60.0, 3.1, 3.2
rng = np.random.default_rng(11)
meta = json.load(open(f'{OUT}/meta.json')); ZS = meta['landscape_scale'][2]
H = np.array(Image.open(f'{OUT}/heightmap_4033.png')).astype(np.float64)
def terra(x, y):   # m
    fx, fy = np.clip(x / 4.0, 0, H.shape[1] - 1.001), np.clip(y / 4.0, 0, H.shape[0] - 1.001); i, j = int(fx), int(fy); u, v = fx - i, fy - j
    h = H[j, i] * (1 - u) * (1 - v) + H[j, i + 1] * u * (1 - v) + H[j + 1, i] * (1 - u) * v + H[j + 1, i + 1] * u * v
    return (h - 32768.0) / 128.0 * ZS / 100.0
P = np.array([(float(r['X']), float(r['Y'])) for r in csv.DictReader(open(f'{OUT}/percorso_spline.csv'))]) / 100.0
tree = cKDTree(P)
case = []
for r in csv.DictReader(open(f'{OUT}/borghi.csv')):
    if r['Tipo'] != 'casa': continue
    c = dict(x=float(r['X']) / 100, y=float(r['Y']) / 100, z=float(r['Z']) / 100, yaw=math.radians(float(r['Yaw'])),
             sx=float(r['SX']) / 100, sy=float(r['SY']) / 100, sz=float(r['SZ']) / 100, borgo=r['Borgo'])
    case.append(c)
ctree = cKDTree([(c['x'], c['y']) for c in case])
def dentro(px, py, salta):
    for k in ctree.query_ball_point((px, py), 25.0):
        c = case[k]
        if c is salta: continue
        dx, dy = px - c['x'], py - c['y']; ca, sa = math.cos(-c['yaw']), math.sin(-c['yaw'])
        lx, ly = dx * ca - dy * sa, dx * sa + dy * ca
        if abs(lx) < c['sx'] / 2 + 0.3 and abs(ly) < c['sy'] / 2 + 0.3: return True
    return False
rows = []; ncase = 0
for c in case:
    d, k = tree.query((c['x'], c['y']))
    if d > DIST + max(c['sx'], c['sy']) / 2: continue
    ncase += 1
    verso = (P[k] - (c['x'], c['y'])) / max(d, 1e-6)
    persiana = 'finestra_v' if rng.random() < 0.6 else 'finestra_m'
    hm = 0.80 * c['sz']; npiani = max(1, int((hm - 0.6) / PIANO))
    ca, sa = math.cos(c['yaw']), math.sin(c['yaw'])
    porta_fatta = False
    facce = []
    for ax, sg in ((0, 1), (0, -1), (1, 1), (1, -1)):        # normale locale (+-X, +-Y)
        nl = (sg, 0) if ax == 0 else (0, sg)
        n = np.array([nl[0] * ca - nl[1] * sa, nl[0] * sa + nl[1] * ca])
        meta_prof = (c['sx'] if ax == 0 else c['sy']) / 2; lung = c['sy'] if ax == 0 else c['sx']
        facce.append((float(np.dot(n, verso)), n, meta_prof, lung))
    facce.sort(key=lambda f: -f[0])
    for j, (vis, n, mp, lung) in enumerate(facce):
        if vis < -0.3 and d > 25: continue
        t = np.array([-n[1], n[0]]); cen = np.array([c['x'], c['y']]) + n * mp
        nc = max(1, int(lung / CAMPATA)); passo = lung / nc
        for i in range(nc):
            off = -lung / 2 + passo * (i + 0.5)
            p = cen + t * off
            if dentro(*(p + n * 1.2), c) or dentro(*(p + t * 0.8 + n * 0.5), c) or dentro(*(p - t * 0.8 + n * 0.5), c): continue
            yaw = math.degrees(math.atan2(n[1], n[0])); pz = c['z']
            for piano in range(npiani):
                if piano == 0 and j == 0 and not porta_fatta and i == nc // 2:
                    zt = min(max(terra(*(p + n * 0.6)), pz - 0.4), pz + 0.8)
                    rows.append(('porta', p[0], p[1], zt, yaw, 1.0)); porta_fatta = True; continue
                zs = pz + piano * PIANO + (1.1 if piano == 0 else 0.9)
                if zs + 1.45 > pz + hm - 0.3: continue
                if piano == 0 and zs < terra(*(p + n * 0.6)) + 0.6: continue         # finestra interrata sul pendio
                rows.append((persiana, p[0], p[1], zs, yaw, 1.0))
                if rng.random() < 0.22:
                    q = p + n * 0.1
                    rows.append(('vaso', q[0] + t[0] * rng.uniform(-0.3, 0.3), q[1] + t[1] * rng.uniform(-0.3, 0.3), zs, yaw, rng.uniform(0.85, 1.15)))
with open(f'{OUT}/facciate.csv', 'w') as f:
    f.write('Tipo,X,Y,Z,Yaw,Scale\n')
    for tp, x, y, z, yaw, s in rows: f.write(f'{tp},{x * 100:.0f},{y * 100:.0f},{z * 100:.0f},{yaw:.1f},{s:.2f}\n')
cnt = {}
for r in rows: cnt[r[0]] = cnt.get(r[0], 0) + 1
print('FC case', ncase, cnt)
