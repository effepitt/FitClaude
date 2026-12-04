"""Scenario Toscana (Val d'Orcia) per FitClaude.
Input: DEM Copernicus GLO-30 (merge salvato da route.py in work/z.npy, work/tr.pkl) + percorso work/routeXY.npy
Output (OUT): heightmap 16 bit per Landscape UE, maschere, mappa colore, posizionamenti CSV, spline percorso CSV.
Coordinate UE: origine = angolo NW del landscape, X verso est, Y verso sud, cm.
"""
import numpy as np, pickle, json, os, sys
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, distance_transform_edt, maximum_filter, zoom
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idro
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


# ---- corsi d'acqua: Orcia e fossi, dal DEM (griglia 16 m) ----
import rasterio
from rasterio.merge import merge as _merge
_tiles = [rasterio.open(f'{WORK}/cop_{t}.tif') for t in ('N43_00_E011_00', 'N42_00_E011_00')]
zb, trb = _merge(_tiles, bounds=(11.40, 42.80, 11.9998, 43.25))   # bacino dell'Orcia quasi intero
zb = gaussian_filter(zb[0].astype(float), 1.0)
filled, rec = idro.fill_and_receivers(zb)
cell_km2 = (trb.a * 111320 * np.cos(np.radians(lat0))) * (-trb.e * 110950) / 1e6
acc = idro.accumulate(filled, rec) * cell_km2
FOSSO_KM2, TORRENTE_KM2, FIUME_KM2 = 0.5, 8.0, 60.0
river_lines = []
from scipy.ndimage import uniform_filter1d
for ln in idro.trace(acc, rec, FOSSO_KM2, min_len=8):
    rr = np.array([r for r, c in ln], float); cc = np.array([c for r, c in ln], float)
    lon = trb.c + (cc + 0.5) * trb.a; lat = trb.f + (rr + 0.5) * trb.e
    x = (lon - tr.c) / tr.a * px - x0                 # m da bordo ovest landscape
    y = ynorth + (tr.f - lat) / (-tr.e) * py          # m verso sud dal bordo nord del landscape
    pts = np.c_[x, y]
    inside = (pts[:, 0] > -50) & (pts[:, 0] < SIZE + 50) & (pts[:, 1] > -50) & (pts[:, 1] < SIZE + 50)
    if inside.sum() < 4: continue
    kd = np.array([acc[r, c] for r, c in ln])
    # densifica a ~8 m e liscia
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    t_ = np.arange(0, seg[-1], 8.0)
    pts = np.c_[np.interp(t_, seg, pts[:, 0]), np.interp(t_, seg, pts[:, 1])]
    kd = np.interp(t_, seg, kd)
    if len(pts) > 7: pts[2:-2] = uniform_filter1d(pts, 7, axis=0, mode='nearest')[2:-2]
    river_lines.append((pts, kd))
# scavo dell'alveo, più naturale: larghezza che varia lungo il corso, sponda ripida sul lato esterno
# delle curve e ghiareto basso sul lato interno, profilo a U con scarpata di 2-5 m
carve = np.zeros((N, N)); bed = np.zeros((N, N)); water = np.zeros((N, N)); riva = np.zeros((N, N))
river_geom = []     # per ogni linea: (pts, kd, larghezza acqua, curvatura con segno)
for pts, kd in river_lines:
    n_ = len(pts)
    if n_ < 3: continue
    tg = np.gradient(pts, axis=0); tg /= (np.linalg.norm(tg, axis=1)[:, None] + 1e-9)
    nrm_ = np.c_[-tg[:, 1], tg[:, 0]]
    ang = np.unwrap(np.arctan2(tg[:, 1], tg[:, 0]))
    curv_ = gaussian_filter1d(np.gradient(ang) / 8.0, 3)         # 1/m, segno = lato della curva
    wvar = 1 + 0.35 * gaussian_filter1d(rng.standard_normal(n_), 4) * 2
    wdt_all = np.clip((1.5 + 2.2 * np.sqrt(kd)) * np.clip(wvar, 0.6, 1.5), 1.5, 26.0)
    river_geom.append((pts, kd, wdt_all, curv_, nrm_))
    for i, ((x, y), a) in enumerate(zip(pts, kd)):
        wdt = float(wdt_all[i])
        dep = float(np.clip(0.6 + 0.5 * np.log1p(a), 0.6, 3.0))
        bank = float(np.clip(2.0 + 0.6 * np.log1p(a), 2.0, 5.0))       # larghezza scarpata
        sgn = np.sign(curv_[i]) if abs(curv_[i]) > 0.004 else 0.0
        r_ = int((wdt / 2 + bank + 8) / Q) + 1
        c0, r0 = int(x / Q), int(y / Q)
        if not (-r_ < r0 < N + r_ and -r_ < c0 < N + r_): continue
        rs, cs = slice(max(r0 - r_, 0), min(r0 + r_ + 1, N)), slice(max(c0 - r_, 0), min(c0 + r_ + 1, N))
        yy, xx = np.mgrid[rs, cs]
        dx_, dy_ = xx * Q - x, yy * Q - y
        side = dx_ * nrm_[i, 0] + dy_ * nrm_[i, 1]          # >0 a sinistra
        dd = np.hypot(dx_, dy_)
        outer = (np.sign(side) == sgn) & (sgn != 0)
        bk = np.where(outer, bank * 0.5, bank * 1.6)          # esterno ripido, interno dolce
        u = np.clip((dd - wdt / 2) / bk, 0, 1)
        prof = dep * (1 - u * u * (3 - 2 * u))
        # ghiareto: sul lato interno il fondo resta a mezza profondità per un tratto
        inner_bar = (~outer) & (sgn != 0) & (dd > wdt * 0.25) & (dd < wdt / 2 + bank)
        prof = np.where(inner_bar, np.minimum(prof, dep * 0.45), prof)
        carve[rs, cs] = np.maximum(carve[rs, cs], prof)
        bed[rs, cs] = np.maximum(bed[rs, cs], (dd < wdt / 2 + 0.8).astype(float) * np.where(inner_bar, 1.0, 0.8))
        riva[rs, cs] = np.maximum(riva[rs, cs], ((dd >= wdt / 2) & (dd < wdt / 2 + bk)).astype(float))
        if a > TORRENTE_KM2 * 0.25:
            wv = (dd < wdt * (0.32 if a > TORRENTE_KM2 else 0.18)) & ~inner_bar
            water[rs, cs] = np.maximum(water[rs, cs], wv.astype(float))
protect = near & (dist < ROAD_HALF + 8)          # sotto la strada: ponte, non si scava
carve[protect] = 0; water[protect] = 0; riva[protect] = 0
H = H - gaussian_filter(carve, 0.7)
bridges = []
for pts, kd in river_lines:
    if kd.max() < 1.5: continue
    for j_ in range(0, len(pts) - 1, 2):
        (x, y), a = pts[j_], kd[j_]
        c0, r0 = int(x / Q), int(y / Q)
        if 0 <= r0 < N and 0 <= c0 < N and near[r0, c0] and dist[r0, c0] < ROAD_HALF + 1:
            # solo attraversamenti veri: corso d'acqua quasi perpendicolare alla strada
            g_ = D[min(nn[r0, c0], dense_n - 2) + 1, :2] - D[min(nn[r0, c0], dense_n - 2), :2]
            v_ = pts[j_ + 1] - pts[j_]
            g_ = np.array([g_[0], -g_[1]])   # D è in coordinate DEM (y nord): porta a y sud
            if abs(np.dot(g_, v_)) / (np.linalg.norm(g_) * np.linalg.norm(v_) + 1e-9) > 0.6: continue
            if all(np.hypot(x - bx, y - by) > 150 for bx, by, _ in bridges): bridges.append((x, y, a))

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
BEDCOL = np.array([126, 122, 106], float); WATERCOL = np.array([92, 108, 104], float)
bed_s = gaussian_filter(bed, 0.8); water_s = gaussian_filter(water, 0.8); riva_s = gaussian_filter(riva, 1.0)
RIVACOL = np.array([80, 84, 54], float)     # scarpata: terra umida ed erba bassa
col = col * (1 - 0.55 * riva_s[..., None]) + RIVACOL * 0.55 * riva_s[..., None]
col = col * (1 - 0.6 * bed_s[..., None]) + BEDCOL * 0.6 * bed_s[..., None]
col = col * (1 - water_s[..., None]) + WATERCOL * water_s[..., None]
col = col * (1 - road[..., None]) + ROADCOL * road[..., None]
# ombreggiatura morbida non serve: luce dinamica. Salva a 4096 (UE vuole potenze di 2)
img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).resize((4096, 4096), Image.LANCZOS)
img.save(f'{OUT}/colormap_4096.png')
for name, m in (('mask_riva', riva_s), ('mask_water', water_s), ('mask_road', road), ('mask_wood', wood), ('mask_field', np.clip(1 - road - wood, 0, 1))):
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

# ---- borghi reali e luoghi iconici ----
def ll2m(lon, lat):
    return (lon - tr.c) / tr.a * px - x0, ynorth + (tr.f - lat) / (-tr.e) * py
TOWNS = {  # nome: (lon, lat, raggio m, n. case, chiesa, torri)
    'Pienza': (11.6789, 43.0766, 210, 230, True, 2),
    'San Quirico d\'Orcia': (11.6047, 43.0583, 260, 300, True, 2),
    'Monticchiello': (11.7236, 43.0678, 95, 70, True, 2),
    'Bagno Vignoni': (11.6186, 43.0283, 70, 40, False, 0),
    'Castiglione d\'Orcia': (11.6158, 42.9983, 140, 120, True, 1),
    'Rocca d\'Orcia': (11.6217, 42.9942, 70, 40, False, 1),
}
TOWN_XY = [ll2m(lo, la) for lo, la, *_ in TOWNS.values()]
borgo = []   # (tipo, x, y, yaw, sx, sy, sz, borgo)
for name, (lo, la, R0, nh, church, ntow) in TOWNS.items():
    tx, ty = ll2m(lo, la)
    if not (0 < tx < SIZE and 0 < ty < SIZE): continue
    pts_ = []
    tries = 0
    while len(pts_) < nh and tries < nh * 60:
        tries += 1
        rr = R0 * np.sqrt(rng.random()) ** 1.3; a = rng.uniform(0, 2 * np.pi)
        x, y = tx + rr * np.cos(a), ty + rr * np.sin(a)
        r_, c_ = int(y / Q), int(x / Q)
        if not (0 <= r_ < N and 0 <= c_ < N) or (near[r_, c_] and dist[r_, c_] < 14): continue
        if any(np.hypot(x - u, y - v) < 11 for u, v in pts_): continue
        pts_.append((x, y))
        rad = np.degrees(a) + rng.choice([0, 90]) + rng.normal(0, 6)
        sx, sy = rng.uniform(8, 15), rng.uniform(7, 11)
        sz = rng.uniform(7, 12) * (1.15 if rr < R0 * 0.5 else 1.0)
        borgo.append(('casa', x, y, rad, sx, sy, sz, name))
    if church:
        borgo.append(('chiesa', tx, ty, rng.uniform(0, 360), 14, 32, 18, name))
        borgo.append(('campanile', tx + 12, ty + 10, 0, 6, 6, 34, name))
    for i in range(ntow):
        a = rng.uniform(0, 2 * np.pi)
        borgo.append(('torre', tx + np.cos(a) * R0 * 0.7, ty + np.sin(a) * R0 * 0.7, 0, 9, 9, 28 if name != 'Rocca d\'Orcia' else 38, name))
    # cinta muraria (tratti) e cipressi attorno
    for a in np.arange(0, 2 * np.pi, 12 / (R0 + 15)):
        if name in ('Monticchiello', 'Pienza', 'Rocca d\'Orcia', 'Castiglione d\'Orcia') and rng.random() < 0.85:
            borgo.append(('mura', tx + np.cos(a) * (R0 + 12), ty + np.sin(a) * (R0 + 12), np.degrees(a) + 90, 12.5, 2.2, 8, name))
    for a in np.arange(0, 2 * np.pi, 25 / (R0 + 40)):
        if rng.random() < 0.5:
            put('cipresso', tx + np.cos(a) * (R0 + 35 + rng.normal(0, 6)), ty + np.sin(a) * (R0 + 35 + rng.normal(0, 6)), s=rng.uniform(0.9, 1.2))
# Cappella di Vitaleta con i suoi cipressi; cipressini di San Quirico
vx, vy = ll2m(11.6303, 43.0614)
borgo.append(('cappella', vx, vy, 20, 7, 14, 10, 'Vitaleta'))
borgo.append(('campanile', vx + 4, vy - 7, 20, 3, 3, 16, 'Vitaleta'))
for i in range(-4, 5):
    if i: put('cipresso', vx + i * 7 * np.cos(np.radians(20)) - 14 * np.sin(np.radians(20)), vy + i * 7 * np.sin(np.radians(20)) + 14 * np.cos(np.radians(20)), s=1.15)
cx_, cy_ = ll2m(11.5980, 43.0480)
for a in np.linspace(0, 2 * np.pi, 13)[:-1]:
    put('cipresso', cx_ + 7 * np.cos(a), cy_ + 7 * np.sin(a), s=rng.uniform(1.0, 1.25))
put('cipresso', cx_, cy_, s=1.3)
with open(f'{OUT}/borghi.csv', 'w') as fo:
    fo.write('Name,Tipo,X,Y,Z,Yaw,SX,SY,SZ,Borgo\n')
    for i, (tp, x, y, yaw, sx, sy, sz, nm) in enumerate(borgo):
        if not (5 < x < SIZE - 5 and 5 < y < SIZE - 5): continue
        # base alla quota più bassa sotto la pianta, per non lasciare l'edificio sospeso
        zz = min(hat(np.clip(x + dx, 0, SIZE - 1), np.clip(y + dy, 0, SIZE - 1)) for dx in (-sx / 2, sx / 2) for dy in (-sy / 2, sy / 2)) - 0.5
        X, Y, Z = ue(x, y, zz)
        fo.write(f'{tp}{i},{tp},{X:.0f},{Y:.0f},{Z:.0f},{yaw:.1f},{sx * 100:.0f},{sy * 100:.0f},{sz * 100:.0f},{nm}\n')

# casali sulle sommità vicino al percorso (vista), con cipressi e uliveti
loc = (H == maximum_filter(H, size=int(260 / Q))) & (wood < 0.3)
cand = np.argwhere(loc)
rtree = cKDTree(np.c_[rx, ry])
for (r, c) in cand:
    xm, ym = c * Q, r * Q
    d, k = rtree.query([xm, ym])
    if 90 < d < 1500 and rng.random() < 0.85 and all(np.hypot(xm - a_, ym - b_) > 350 for a_, b_ in TOWN_XY):
        yaw = rng.uniform(0, 360); put('casale', xm, ym, yaw=yaw, s=rng.uniform(0.9, 1.2))
        if rng.random() < 0.7:   # annesso / fienile
            a = np.radians(yaw) + rng.choice([np.pi / 2, -np.pi / 2]); rr = rng.uniform(16, 24)
            put('annesso', xm + np.cos(a) * rr, ym + np.sin(a) * rr, yaw=yaw + rng.choice([0, 90]), s=rng.uniform(0.8, 1.1))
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
# vegetazione e oggetti di riva: pioppi e salici sull'argine, canneti e carici al bordo dell'acqua,
# sassi nell'alveo e sui ghiareti, rovi e arbusti sulla scarpata
for pts, kd, wdt_all, curv_, nrm_ in river_geom:
    for k_ in range(len(pts)):
        a = kd[k_]; x, y = pts[k_]; wdt = wdt_all[k_]
        nx_, ny_ = nrm_[k_]
        def ok(xx, yy, mind=10):
            r_, c_ = int(yy / Q), int(xx / Q)
            return 0 <= r_ < N and 0 <= c_ < N and not (near[r_, c_] and dist[r_, c_] < mind)
        for side in (-1, 1):
            if k_ % 2 == 0 and a >= 1.0 and rng.random() < (0.85 if a > TORRENTE_KM2 else 0.5):
                off = wdt / 2 + rng.uniform(3, 9); xx, yy = x + nx_ * off * side, y + ny_ * off * side
                if ok(xx, yy): put('pioppo' if rng.random() < 0.55 else 'salice', xx, yy, s=rng.uniform(0.8, 1.25))
            # canneti / carici al bordo dell'acqua, a ciuffi
            if rng.random() < (0.7 if a > 2 else 0.35):
                off = wdt * rng.uniform(0.28, 0.6); xx, yy = x + nx_ * off * side + rng.normal(0, 1), y + ny_ * off * side + rng.normal(0, 1)
                if ok(xx, yy, 7): put('canna' if (a > 3 and rng.random() < 0.6) else 'carice', xx, yy, s=rng.uniform(0.7, 1.3), zoff=-0.2)
            # rovi e arbusti sulla scarpata
            if k_ % 2 == 1 and rng.random() < 0.35:
                off = wdt / 2 + rng.uniform(0.5, 3.5); xx, yy = x + nx_ * off * side, y + ny_ * off * side
                if ok(xx, yy): put('arbusto_riva', xx, yy, s=rng.uniform(0.6, 1.2))
        # sassi: nell'alveo e sul ghiareto (lato interno della curva)
        nst = 1 + int(a > 2) + int(a > TORRENTE_KM2) * 2
        for _ in range(nst):
            if rng.random() < 0.6:
                sgn = np.sign(curv_[k_]) or rng.choice([-1, 1])
                off = rng.uniform(-0.45, 0.6) * wdt * (-sgn)
                xx, yy = x + nx_ * off + rng.normal(0, 1.5), y + ny_ * off + rng.normal(0, 1.5)
                if ok(xx, yy, 7): put('sasso', xx, yy, s=float(np.clip(rng.lognormal(-0.6, 0.6), 0.15, 2.0)), zoff=-0.15)
        # ghiareto come decal/piano di ghiaia sul lato interno delle curve marcate
        if k_ % 4 == 0 and abs(curv_[k_]) > 0.01 and a > 2:
            sgn = np.sign(curv_[k_]); off = -sgn * wdt * 0.35
            xx, yy = x + nx_ * off, y + ny_ * off
            if ok(xx, yy, 8):
                yaw = float(np.degrees(np.arctan2(-nx_, ny_)))
                put('ghiareto', xx, yy, yaw=yaw, s=float(np.clip(wdt / 8, 0.6, 3.0)), zoff=-0.1)
for x, y, a in bridges:
    k = rtree.query([x, y])[1]
    yaw = float(np.degrees(np.arctan2(T[k, 1], T[k, 0])))
    put('ponte', x, y, yaw=yaw, s=float(np.clip(1.5 + 2.2 * np.sqrt(a), 6, 30)) / 6.0)
# tracciati dei corsi d'acqua per nastri d'acqua in UE (larghezza variabile, punto per punto)
with open(f'{OUT}/fiumi.csv', 'w') as fo:
    fo.write('Line,Idx,X,Y,Z,Width_m,Km2\n')
    li = 0
    for pts, kd, wdt_all, curv_, nrm_ in river_geom:
        if kd.max() < TORRENTE_KM2 * 0.25: continue
        wrote = False
        for i, ((x, y), a) in enumerate(zip(pts, kd)):
            if not (0 < x < SIZE and 0 < y < SIZE) or a < TORRENTE_KM2 * 0.25: continue
            X, Y, Z = ue(x, y, hat(x, y) + 0.12)
            wf = 0.64 if a > TORRENTE_KM2 else 0.36
            fo.write(f'{li},{i},{X:.0f},{Y:.0f},{Z:.0f},{wdt_all[i] * wf:.1f},{a:.1f}\n'); wrote = True
        li += int(wrote)
# dentro i borghi niente bosco, querce, rotoballe, ulivi; suolo color pietra/coppi nella colormap
_tw = [(*ll2m(lo, la), R0) for lo, la, R0, *_ in TOWNS.values()]
for kind in ('bosco', 'quercia', 'rotoballa', 'olivo', 'pioppo', 'salice', 'canna', 'carice', 'sasso', 'arbusto_riva', 'ghiareto'):
    if kind in rows:
        rows[kind] = [r for r in rows[kind] if all(np.hypot(r[0] / 100 - a, r[1] / 100 - b_) > R0 + 25 for a, b_, R0 in _tw)]
_img = np.asarray(Image.open(f'{OUT}/colormap_4096.png')).astype(float)
_sc = 4096 / SIZE
_yy, _xx = np.mgrid[0:4096, 0:4096]
for a, b_, R0 in _tw:
    d_ = np.hypot(_xx / _sc - a, _yy / _sc - b_)
    w_ = np.clip(1 - (d_ - R0) / 25, 0, 1)[..., None] * 0.85
    _img = _img * (1 - w_) + np.array([168, 140, 112]) * w_
Image.fromarray(np.clip(_img, 0, 255).astype(np.uint8)).save(f'{OUT}/colormap_4096.png')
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
