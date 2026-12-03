"""Scenario Toscana (Val d'Orcia) per FitClaude.
Input: DEM Copernicus GLO-30 (merge salvato da route.py in work/z.npy, work/tr.pkl) + percorso work/routeXY.npy
Output (OUT): heightmap 16 bit per Landscape UE, maschere, mappa colore, posizionamenti CSV, spline percorso CSV.
Coordinate UE: origine = angolo NW del landscape, X verso est, Y verso sud, cm.
"""
import numpy as np, pickle, json, os, sys
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt, maximum_filter, zoom
from scipy.spatial import cKDTree
from PIL import Image

WORK = sys.argv[1] if len(sys.argv) > 1 else 'work'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'out'
os.makedirs(OUT, exist_ok=True)
N = 4033            # vertici landscape (UE: 63 quad x 8 sezioni x 8 componenti + 1 ... 4033 = 32x126+1)
Q = 4.0             # metri per quad
SIZE = (N - 1) * Q  # 16.128 km
ROAD_HALF = 4.5     # strada bianca 9 m: 3 corsie da 3 m
BLEND = 10.0
WOOD_FRAC = 0.13   # la Val d'Orcia è aperta: ~13% bosco
rng = np.random.default_rng(42)

z = np.load(f'{WORK}/z.npy'); tr = pickle.load(open(f'{WORK}/tr.pkl', 'rb'))
lat0 = 43.05; px = tr.a * 111320 * np.cos(np.radians(lat0)); py = -tr.e * 110950
R = np.load(f'{WORK}/routeXY.npy')               # x est (m), y nord (m, negativo verso sud), z strada
cx = (R[:, 0].min() + R[:, 0].max()) / 2; cy = (R[:, 1].min() + R[:, 1].max()) / 2
x0 = cx - SIZE / 2; ynorth = cy + SIZE / 2       # angolo NW in coordinate DEM
# griglia landscape -> coordinate DEM in pixel
g = np.arange(N) * Q
GX, GY = np.meshgrid(x0 + g, ynorth - g)         # righe = sud
zs = gaussian_filter(z, 1.2)
H = map_coordinates(zs, [-GY / py, GX / px], order=3, mode='nearest')
# microrilievo frattale (ondulazioni dei campi)
def fbm(shape, octaves):
    acc = np.zeros(shape)
    for sigma, amp in octaves:
        acc += gaussian_filter(rng.standard_normal(shape), sigma) * amp * sigma
    return acc
H += fbm((N, N), [(30, 0.06), (10, 0.05), (3, 0.04)])

# strada: piano a quota z_road, raccordo smoothstep
t = np.linspace(0, 1, len(R), endpoint=False)
dense_n = len(R) * 5
idx = np.arange(dense_n) / 5.0
i0 = np.floor(idx).astype(int) % len(R); i1 = (i0 + 1) % len(R); f = (idx - np.floor(idx))[:, None]
D = R[i0] * (1 - f) + R[i1] * f                    # 1 m di passo
ux = (D[:, 0] - x0) / Q; uy = (ynorth - D[:, 1]) / Q   # in unità vertice
tree = cKDTree(np.c_[ux, uy])
ys_, xs_ = np.mgrid[0:N, 0:N]
dist, nn = tree.query(np.c_[xs_.ravel(), ys_.ravel()], distance_upper_bound=(ROAD_HALF + BLEND + 40) / Q)
dist = dist.reshape(N, N) * Q; nn = nn.reshape(N, N)
near = np.isfinite(dist)
zr = np.where(near, D[np.minimum(nn, dense_n - 1), 2], 0)
w = np.clip(1 - (dist - ROAD_HALF) / BLEND, 0, 1); w = w * w * (3 - 2 * w); w[~near] = 0
H = H * (1 - w) + zr * w
road = np.clip(1 - (dist - ROAD_HALF + 0.5) / 1.0, 0, 1); road[~near] = 0   # bordo morbido 1 m

hmin, hmax = float(H.min()) - 2, float(H.max()) + 2
h16 = ((H - hmin) / (hmax - hmin) * 65535).round().astype(np.uint16)
Image.fromarray(h16).save(f'{OUT}/heightmap_4033.png')
zscale = (hmax - hmin) / 512.0 * 100.0

# pendenza, esposizione
gy_, gx_ = np.gradient(H, Q, Q); slope = np.hypot(gx_, gy_)
south = -gy_ / np.maximum(slope, 1e-6)   # +1 = versante esposto a sud (righe crescono verso sud)
# bosco: fossi e versanti ripidi (Copernicus DSM: le macchie boscate sono anche rilievi locali)
curv = gaussian_filter(H, 6) - gaussian_filter(H, 25)
wood = np.clip((slope - 0.20) / 0.12, 0, 1) + np.clip((-curv - 3.0) / 4.0, 0, 1)
wood = gaussian_filter(np.clip(wood, 0, 1), 3)
wscore = wood + gaussian_filter(rng.random((N, N)), 8) * 0.8
wood = (wscore > np.quantile(wscore, 1 - WOOD_FRAC)).astype(float)
wood = gaussian_filter(wood, 2) * (1 - np.clip(1 - (dist - 12) / 8, 0, 1) * near)   # niente bosco sulla strada

# poderi: celle di Voronoi con colture
ns = 1500
seeds = np.c_[rng.uniform(0, N, ns), rng.uniform(0, N, ns)]
st = cKDTree(seeds)
# campi più grandi in pianura: distorsione con rumore
wx = gaussian_filter(rng.standard_normal((N, N)), 40) * 900; wy = gaussian_filter(rng.standard_normal((N, N)), 40) * 900
_, pid = st.query(np.c_[(xs_ + wx).ravel(), (ys_ + wy).ravel()]); pid = pid.reshape(N, N)
# tipi: 0 grano verde (inverno), 1 arato argilla, 2 stoppie dorate, 3 pascolo, 4 fieno/erba medica
crop_p = np.array([0.30, 0.25, 0.18, 0.17, 0.10])
crop = rng.choice(5, size=ns, p=crop_p)
CROPCOL = np.array([[118, 140, 62], [150, 118, 82], [196, 168, 98], [128, 138, 78], [160, 158, 84]], float)
col = CROPCOL[crop[pid]] * (0.92 + 0.16 * rng.random(ns)[pid])[..., None]
# solchi/strisce dentro i campi
ang = rng.uniform(0, np.pi, ns)[pid]
stripe = 0.5 + 0.5 * np.sin((xs_ * np.cos(ang) + ys_ * np.sin(ang)) * 2.2)
col *= (0.94 + 0.08 * stripe)[..., None]
# confini (siepi/capezzagne)
edge = (maximum_filter(pid, 3) != pid) | (maximum_filter(-pid, 3) != -pid)
col[edge] = col[edge] * 0.8 + np.array([90, 95, 55]) * 0.2
WOODCOL = np.array([62, 72, 40], float); ROADCOL = np.array([206, 192, 160], float)
col = col * (1 - wood[..., None]) + WOODCOL * wood[..., None]
col = col * (1 - road[..., None]) + ROADCOL * road[..., None]
# ombreggiatura morbida non serve: luce dinamica. Salva a 4096 (UE vuole potenze di 2)
img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).resize((4096, 4096), Image.LANCZOS)
img.save(f'{OUT}/colormap_4096.png')
for name, m in (('mask_road', road), ('mask_wood', wood), ('mask_field', np.clip(1 - road - wood, 0, 1))):
    Image.fromarray((m * 255).astype(np.uint8)).resize((4096, 4096), Image.BILINEAR).save(f'{OUT}/{name}_4096.png')

def ue(xm, ym, zm):   # metri landscape (col,row in m) -> cm UE con quota assoluta mappata
    return xm * 100, ym * 100, (zm - hmin) / (hmax - hmin) * 512 * zscale - 256 * zscale

def hat(xm, ym):
    return map_coordinates(H, [[ym / Q], [xm / Q]], order=1)[0]

# percorso: spline ogni 5 m (punti UE), più tangenti
rx = (R[:, 0] - x0); ry = (ynorth - R[:, 1])
with open(f'{OUT}/percorso_spline.csv', 'w') as fo:
    fo.write('Name,X,Y,Z\n')
    for k in range(0, len(R), 2):   # ogni 10 m
        X, Y, Z = ue(rx[k], ry[k], R[k, 2])
        fo.write(f'P{k:05d},{X:.1f},{Y:.1f},{Z:.1f}\n')

rows = {}
def put(kind, xm, ym, yaw=None, s=1.0, zoff=0.0):
    if not (20 < xm < SIZE - 20 and 20 < ym < SIZE - 20): return
    X, Y, Z = ue(xm, ym, hat(xm, ym) + zoff)
    rows.setdefault(kind, []).append((X, Y, Z, rng.uniform(0, 360) if yaw is None else yaw, s))

# tangenti percorso
T = np.gradient(np.c_[rx, ry], axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
Nrm = np.c_[-T[:, 1], T[:, 0]]
L = len(R) * 5
# viali di cipressi in alcuni tratti (km)
for a_km, b_km in [(0.4, 1.3), (6.0, 6.8), (12.5, 13.6), (19.0, 19.7), (27.5, 28.6), (32.2, 33.3)]:
    for k in (k_ % len(R) for k_ in range(int(a_km * 200), int(b_km * 200), 2)):   # 10 m, modulo: lunghezza anello varia
        for side in (-1, 1):
            off = 7.5 + rng.normal(0, 0.2)
            put('cipresso', rx[k] + Nrm[k, 0] * off * side, ry[k] + Nrm[k, 1] * off * side, s=rng.uniform(0.85, 1.15))
# casali sulle sommità vicino al percorso (vista), con cipressi e uliveti
loc = (H == maximum_filter(H, size=int(500 / Q))) & (wood < 0.3)
cand = np.argwhere(loc)
rtree = cKDTree(np.c_[rx, ry])
for (r, c) in cand:
    xm, ym = c * Q, r * Q
    d, k = rtree.query([xm, ym])
    if 120 < d < 1800 and rng.random() < 0.8:
        yaw = rng.uniform(0, 360); put('casale', xm, ym, yaw=yaw, s=rng.uniform(0.9, 1.2))
        for j in range(rng.integers(3, 9)):
            a = rng.uniform(0, 2 * np.pi); rr = rng.uniform(25, 45)
            put('cipresso', xm + np.cos(a) * rr, ym + np.sin(a) * rr, s=rng.uniform(0.8, 1.2))
        # viale d'accesso a cipressi verso la strada se vicino
        if d < 700 and rng.random() < 0.6:
            vx, vy = rx[k] - xm, ry[k] - ym; n_ = np.hypot(vx, vy); vx /= n_; vy /= n_
            for s_ in np.arange(40, d - 15, 11):
                for side in (-1, 1):
                    put('cipresso', xm + vx * s_ - vy * 3.5 * side, ym + vy * s_ + vx * 3.5 * side, s=rng.uniform(0.85, 1.1))
        # uliveto sul versante sud
        if rng.random() < 0.6:
            a0 = np.pi / 2 + rng.normal(0, 0.6)
            for i in range(-5, 6):
                for j in range(2, 12):
                    xx = xm + np.cos(a0) * j * 7 + np.cos(a0 + np.pi / 2) * i * 7
                    yy = ym + np.sin(a0) * j * 7 + np.sin(a0 + np.pi / 2) * i * 7
                    put('olivo', xx + rng.normal(0, .5), yy + rng.normal(0, .5), s=rng.uniform(0.8, 1.2))
# querce isolate nei campi e alberi del bosco
for _ in range(3500):
    xm, ym = rng.uniform(0, SIZE, 2)
    r_, c_ = int(ym / Q), int(xm / Q)
    if wood[r_, c_] < 0.1 and not (near[r_, c_] and dist[r_, c_] < 15): put('quercia', xm, ym, s=rng.uniform(0.8, 1.3))
pts = rng.uniform(0, SIZE, (400000, 2))
wv = map_coordinates(wood, [pts[:, 1] / Q, pts[:, 0] / Q], order=1)
keep = rng.random(len(pts)) < wv * 0.9
for xm, ym in pts[keep]: put('bosco', xm, ym, s=rng.uniform(0.7, 1.3))
# rotoballe sulle stoppie
for pi_ in np.where(crop == 2)[0][:400]:
    sx, sy = seeds[pi_]
    for _ in range(rng.integers(4, 14)):
        xm, ym = (sx + rng.normal(0, 12)) * Q, (sy + rng.normal(0, 12)) * Q
        r_, c_ = int(np.clip(ym / Q, 0, N - 1)), int(np.clip(xm / Q, 0, N - 1))
        if pid[r_, c_] == pi_ and dist[r_, c_] > 15: put('rotoballa', xm, ym, s=1.0, zoff=0.6)
for kind, lst in rows.items():
    with open(f'{OUT}/pos_{kind}.csv', 'w') as fo:
        fo.write('Name,X,Y,Z,Yaw,Scale\n')
        for i, (X, Y, Z, yaw, s) in enumerate(lst): fo.write(f'{kind}{i},{X:.0f},{Y:.0f},{Z:.0f},{yaw:.1f},{s:.2f}\n')
meta = dict(N=N, quad_m=Q, size_m=SIZE, hmin=hmin, hmax=hmax, landscape_scale=[Q * 100, Q * 100, zscale],
            landscape_location=[0, 0, 0], route_length_km=L / 1000,
            counts={k: len(v) for k, v in rows.items()},
            origin_note='X est, Y sud, angolo NW landscape = (0,0)',
            dem='Copernicus GLO-30 (c) DLR/Airbus, Copernicus programme')
json.dump(meta, open(f'{OUT}/meta.json', 'w'), indent=1)
print(json.dumps(meta, indent=1))
