"""Attraversamenti strada/corsi d'acqua (v4): ponti e tombini coerenti con la strada.
Uso: .venv/bin/python attraversamenti.py [out]
- trova dove ogni corso d'acqua di fiumi.csv passa da un lato all'altro della strada (percorso_spline.csv);
- portata >= PONTE_KM2: ponte in pietra centrato sull'asse della strada, orientato come la strada, impalcato alla quota
  della strada, luce = larghezza dell'alveo + sponde (misurata lungo la strada); sotto l'impalcato l'alveo viene
  scavato nel heightmap, così l'acqua passa sotto il ponte e mai sopra;
- portata minore: tombino. La strada resta continua; ai due lati, dove finisce l'alveo, un imbocco in pietra con la
  bocca scura del condotto, rivolto verso il rio;
- scrive out/attraversamenti.csv (ponti, imbocchi) e out/fiumi_tagli.csv (tratti d'acqua da togliere dal nastro:
  tutto ciò che sta a meno di TAGLIO m dall'asse, tranne sotto i ponti);
- heightmap: copia di sicurezza heightmap_4033_v3.png alla prima esecuzione, poi scavo sotto i ponti."""
import sys, os, csv, json, math, shutil
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), 'out')
ROAD_HALF, TAGLIO, PONTE_KM2 = 4.5, 12.5, 9.0     # m; la fascia protetta di build_toscana è ROAD_HALF + 8
meta = json.load(open(f'{OUT}/meta.json')); ZS = meta['landscape_scale'][2]
P = np.array([(float(r['X']), float(r['Y']), float(r['Z'])) for r in csv.DictReader(open(f'{OUT}/percorso_spline.csv'))]) / 100.0
n = len(P); Tg = np.roll(P[:, :2], -1, 0) - np.roll(P[:, :2], 1, 0); Tg /= np.linalg.norm(Tg, axis=1)[:, None]
Lk = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))] / 1000.0
tree = cKDTree(P[:, :2])
def lato(q):
    """distanza con segno dall'asse (m, >0 a sinistra), indice del punto di strada più vicino"""
    d, k = tree.query(q[:, :2]); v = q[:, :2] - P[k, :2]
    return np.sign(Tg[k, 0] * v[:, 1] - Tg[k, 1] * v[:, 0]) * d, k
righe = list(csv.DictReader(open(f'{OUT}/fiumi.csv'))); linee = {}
for r in righe: linee.setdefault(int(r['Line']), []).append(r)
att, tagli = [], []
for li, rr in sorted(linee.items()):
    rr.sort(key=lambda r: int(r['Idx']))
    Q = np.array([(float(r['X']) / 100, float(r['Y']) / 100, float(r['Z']) / 100, float(r['Width_m']), float(r['Km2'])) for r in rr])
    s, k = lato(Q)
    for i in range(len(Q) - 1):
        if int(rr[i + 1]['Idx']) - int(rr[i]['Idx']) > 3: continue
        if np.sign(s[i]) != np.sign(s[i + 1]) and min(abs(s[i]), abs(s[i + 1])) < 15:
            t = abs(s[i]) / (abs(s[i]) + abs(s[i + 1]) + 1e-9); c = Q[i] + (Q[i + 1] - Q[i]) * t
            kk = k[i] if abs(s[i]) < abs(s[i + 1]) else k[i + 1]
            dr = Q[i + 1, :2] - Q[i, :2]; dr /= np.linalg.norm(dr) + 1e-9
            sen = abs(Tg[kk, 0] * dr[1] - Tg[kk, 1] * dr[0])          # seno dell'angolo strada/rio
            att.append(dict(linea=li, i=i, x=c[0], y=c[1], km2=c[4], w=c[3], k=kk, sen=max(sen, 0.2), dr=dr))
# ogni attraversamento ha il suo manufatto; se un rio serpeggia attorno alla strada, ponte solo sull'attraversamento
# con più portata (uno ogni 600 m per rio), gli altri diventano tombini
att.sort(key=lambda a: -a['km2']); scelti = []
for a in att:
    if all(abs(Lk[a['k']] - Lk[b['k']]) > 0.03 for b in scelti):
        a['ponte'] = a['km2'] >= PONTE_KM2 and a['sen'] >= 0.5 and \
            all(not b['ponte'] or b['linea'] != a['linea'] or abs(Lk[a['k']] - Lk[b['k']]) > 0.6 for b in scelti)
        scelti.append(a)
scelti.sort(key=lambda a: Lk[a['k']])
hm_p = f'{OUT}/heightmap_4033.png'; bak = f'{OUT}/heightmap_4033_v3.png'
if not os.path.exists(bak): shutil.copy(hm_p, bak)
H = np.array(Image.open(bak)).astype(np.float64)
def z2h(z): return z * 100.0 / ZS * 128.0 + 32768.0
def h2z(h): return (h - 32768.0) / 128.0 * ZS / 100.0
NQ = H.shape[0]
rows = []; moduli = []
for j, a in enumerate(scelti):
    k = a['k']; xr, yr = P[k, :2] + Tg[k] * np.dot(np.array([a['x'], a['y']]) - P[k, :2], Tg[k])   # sull'asse
    zr = P[k, 2]; yaw = math.degrees(math.atan2(Tg[k, 1], Tg[k, 0])); ryaw = math.degrees(math.atan2(a['dr'][1], a['dr'][0]))
    alveo = a['w'] * 1.6 + 2.0                                      # nastro d'acqua (w*1.6) + rive
    if a['ponte']:     # (rio quasi parallelo alla strada: tombino, non un ponte lunghissimo)
        luce = max(8.0, (alveo + 4.0) / a['sen'])
        prof = float(np.clip(1.6 + 0.35 * math.log1p(a['km2']), 2.0, 3.6))   # fondo sotto la strada
        rows.append(dict(Name=f'ponte{j}', Tipo='ponte', X=xr, Y=yr, Z=zr, Yaw=yaw, Luce=luce, Km2=a['km2'], RYaw=ryaw, Km=Lk[k]))
        # moduli ad arco (SM_Ponte: 6,8 m lungo X) affiancati lungo la strada, ciascuno alla quota e pendenza della strada
        nm = max(1, math.ceil(luce / 9.0)); lm = luce / nm
        # una sola pendenza per tutto il ponte (dalle quote della strada alle due testate), moduli allineati
        e0, e1 = tree.query(np.array([xr, yr]) - Tg[k] * luce / 2)[1], tree.query(np.array([xr, yr]) + Tg[k] * luce / 2)[1]
        za, zb_ = P[e0, 2], P[e1, 2]; pitch = math.degrees(math.atan2(zb_ - za, luce))
        for q in range(nm):
            o = (q - (nm - 1) / 2) * lm; c = np.array([xr, yr]) + Tg[k] * o
            zq = (za + zb_) / 2 + (zb_ - za) * o / luce
            moduli.append(dict(Name=f'ponte{j}_{q}', X=c[0], Y=c[1], Z=zq, Yaw=yaw, Pitch=pitch, SX=lm / 6.8))
        # scavo: punti entro mezzo alveo dalla linea del rio, dentro la fascia protetta e sotto la luce del ponte
        r_ = int((luce / 2 + 8) / 4) + 2; c0, r0 = int(round(xr / 4)), int(round(yr / 4))
        yy, xx = np.mgrid[max(r0 - r_, 0):min(r0 + r_ + 1, NQ), max(c0 - r_, 0):min(c0 + r_ + 1, NQ)]
        px, py = xx * 4.0 - xr, yy * 4.0 - yr
        across = np.abs(px * -a['dr'][1] + py * a['dr'][0])       # distanza dalla linea del rio
        along_road = np.abs(px * Tg[k, 0] + py * Tg[k, 1])
        u = np.clip((across - alveo / 2) / 3.0, 0, 1); u = u * u * (3 - 2 * u)
        zb = zr - prof * (1 - u)
        # un quad (4 m) dentro le testate: il raccordo col terreno resta sotto l'impalcato
        m = (along_road < luce / 2 - 4.5) & (across < alveo / 2 + 3.0) & (np.hypot(px, py) < TAGLIO + 6)
        cur = H[yy, xx]; H[yy[m], xx[m]] = np.minimum(cur[m], z2h(zb[m]))
    else:
        for sd in (-1, 1):                                          # imbocchi dove finisce l'alveo
            d = min((TAGLIO - 1.0) / a['sen'], 30.0)
            xi, yi = a['x'] + sd * a['dr'][0] * d, a['y'] + sd * a['dr'][1] * d
            # quota: terreno nel punto (dal heightmap) e muro rivolto verso il rio (verso l'esterno)
            hz = h2z(H[int(round(yi / 4)), int(round(xi / 4))])
            # fossetto davanti alla bocca: dal muro verso l'esterno per 10 m, fondo 0,6 m sotto il terreno
            r_ = 5; c0, r0 = int(round(xi / 4)), int(round(yi / 4))
            yy, xx = np.mgrid[max(r0 - r_, 0):min(r0 + r_ + 1, NQ), max(c0 - r_, 0):min(c0 + r_ + 1, NQ)]
            px, py = xx * 4.0 - xi, yy * 4.0 - yi
            lungo = (px * a['dr'][0] + py * a['dr'][1]) * sd; trav = np.abs(px * -a['dr'][1] + py * a['dr'][0])
            u = np.clip((trav - 1.2) / 3.0, 0, 1); u = u * u * (3 - 2 * u); w_ = np.clip(1 - (lungo - 6.0) / 6.0, 0, 1) * (lungo > -0.5)
            zf = hz - 0.6 * (1 - u) * w_
            cur = H[yy, xx]; H[yy, xx] = np.minimum(cur, z2h(zf))
            rows.append(dict(Name=f'imbocco{j}{"ab"[sd > 0]}', Tipo='imbocco', X=xi, Y=yi, Z=hz, Yaw=ryaw + (0 if sd > 0 else 180),
                             Luce=float(np.clip(a['w'] * 0.8 + 1.5, 2.0, 4.0)), Km2=a['km2'], RYaw=ryaw, Km=Lk[k]))
Image.fromarray(np.clip(np.round(H), 0, 65535).astype(np.uint16)).save(hm_p)
with open(f'{OUT}/attraversamenti.csv', 'w') as f:
    f.write('Name,Tipo,X,Y,Z,Yaw,Luce,Km2,RYaw,Km\n')
    for r in rows: f.write(f"{r['Name']},{r['Tipo']},{r['X'] * 100:.0f},{r['Y'] * 100:.0f},{r['Z'] * 100:.0f},{r['Yaw']:.1f},{r['Luce']:.1f},{r['Km2']:.1f},{r['RYaw']:.1f},{r['Km']:.2f}\n")
with open(f'{OUT}/ponti_moduli.csv', 'w') as f:
    f.write('Name,X,Y,Z,Yaw,Pitch,SX\n')
    for r in moduli: f.write(f"{r['Name']},{r['X'] * 100:.0f},{r['Y'] * 100:.0f},{r['Z'] * 100:.0f},{r['Yaw']:.1f},{r['Pitch']:.2f},{r['SX']:.3f}\n")
# nastro d'acqua: tagli entro TAGLIO m dall'asse, salvo sotto i ponti (lì l'alveo è scavato)
ponti = [r for r in rows if r['Tipo'] == 'ponte']
with open(f'{OUT}/fiumi_tagli.csv', 'w') as f:
    f.write('Line,Idx\n'); nt = 0
    for li, rr in linee.items():
        Q = np.array([(float(r['X']) / 100, float(r['Y']) / 100, 0, 0, 0) for r in rr]); s, k = lato(Q)
        for r, si, (x, y) in zip(rr, s, Q[:, :2]):
            if abs(si) < TAGLIO and not any(math.hypot(x - p['X'], y - p['Y']) < p['Luce'] / 2 + 1 for p in ponti):
                f.write(f"{r['Line']},{r['Idx']}\n"); nt += 1
print('AT attraversamenti', len(att), 'manufatti', len(scelti), 'ponti', len(ponti), 'imbocchi', len(rows) - len(ponti), 'punti d\'acqua tolti', nt)
for r in rows: print('AT', r['Name'], 'km %.2f' % r['Km'], 'km2 %.1f' % r['Km2'], 'luce %.1f' % r['Luce'])
