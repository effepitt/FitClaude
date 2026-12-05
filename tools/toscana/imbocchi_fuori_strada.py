"""Imbocchi dei tombini fuori dalla strada (correzione di attraversamenti.py v4, senza toccare il heightmap).
Nella v4 l'imbocco stava a (TAGLIO-1)/sen m dall'attraversamento lungo la retta del rio: dove rio e strada sono quasi
paralleli (sen piccolo) la retta resta sulla strada e l'imbocco finiva sulla carreggiata (es. km 1,86).
Qui ogni imbocco si cerca camminando lungo la polilinea vera del rio, dall'attraversamento verso l'esterno, fino al primo
punto in cui l'impronta del muro (SM_Imbocco, scala come in 23_manufatti) dista almeno MARGINE m dall'asse stradale;
l'imbocco guarda verso il rio in quel punto. Scrive out/imbocchi_corretti.csv (Name,X,Y,Z,Yaw,Scala,Spostamento_m)
solo per gli imbocchi la cui impronta oggi tocca la fascia ROAD_HALF + 1,5 m."""
import os, csv, json, math, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
ROAD_HALF, MARGINE = 4.5, 7.5
HX, HY = 1.17, 2.80   # mezza impronta di SM_Imbocco a scala 1 (m): X = spessore (verso il rio), Y = larghezza del muro con le ali
meta = json.load(open(f'{OUT}/meta.json')); ZS = meta['landscape_scale'][2]
P = np.array([(float(r['X']), float(r['Y'])) for r in csv.DictReader(open(f'{OUT}/percorso_spline.csv'))]) / 100.0
tr = cKDTree(P)
def dist_asse(q):
    _, k = tr.query(q); best = 1e9
    for j in (k - 2, k - 1, k, k + 1):
        a = P[j % len(P)]; b = P[(j + 1) % len(P)]; ab = b - a
        t = np.clip(np.dot(q - a, ab) / max(np.dot(ab, ab), 1e-9), 0, 1); best = min(best, np.linalg.norm(q - (a + ab * t)))
    return best
def impronta(x, y, yaw, s):
    c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return min(dist_asse(np.array([x + dx * c - dy * sn, y + dx * sn + dy * c])) for dx in (-HX * s, 0, HX * s) for dy in (-HY * s, 0, HY * s))
H = np.array(Image.open(f'{OUT}/heightmap_4033.png')).astype(np.float64)
def quota(x, y): return (H[int(round(y / 4)), int(round(x / 4))] - 32768.0) / 128.0 * ZS / 100.0
linee = {}
for r in csv.DictReader(open(f'{OUT}/fiumi.csv')): linee.setdefault(int(r['Line']), []).append(r)
for rr in linee.values(): rr.sort(key=lambda r: int(r['Idx']))
polil = {li: np.array([(float(r['X']) / 100, float(r['Y']) / 100) for r in rr]) for li, rr in linee.items()}
righe = list(csv.DictReader(open(f'{OUT}/attraversamenti.csv'))); nuove = []
for r in righe:
    if r['Tipo'] != 'imbocco': continue
    x, y, yaw = float(r['X']) / 100, float(r['Y']) / 100, float(r['Yaw']); s = min(max(float(r['Luce']) / 2.8, 0.9), 1.4)
    if impronta(x, y, yaw, s) >= ROAD_HALF + 1.5: continue
    # attraversamento: punto di partenza = imbocco gemello (stessa coppia a/b) -> centro della coppia
    gem = next(g for g in righe if g['Name'] == r['Name'][:-1] + ('b' if r['Name'][-1] == 'a' else 'a'))
    cx, cy = (x + float(gem['X']) / 100) / 2, (y + float(gem['Y']) / 100) / 2
    # rio: la polilinea che passa più vicino al centro della coppia; verso: quello che si allontana dal gemello
    li, iv = min(((li, int(np.argmin(np.hypot(*(Q - (cx, cy)).T)))) for li, Q in polil.items()), key=lambda t: np.hypot(*(polil[t[0]][t[1]] - (cx, cy))))
    Q = polil[li]; gx, gy = float(gem['X']) / 100, float(gem['Y']) / 100
    passo = 1 if np.hypot(*(Q[min(iv + 3, len(Q) - 1)] - (gx, gy))) > np.hypot(*(Q[max(iv - 3, 0)] - (gx, gy))) else -1
    trovato = None; j = iv
    while 0 <= j + passo < len(Q):
        a, b = Q[j], Q[j + passo]
        for t in np.linspace(0, 1, 9)[1:]:
            p = a + (b - a) * t; d = b - a; yw = math.degrees(math.atan2(d[1], d[0])) % 360   # come nella v4: +X del muro verso l'esterno, lungo il rio
            if impronta(p[0], p[1], yw, s) >= MARGINE: trovato = (p, yw); break
        if trovato: break
        j += passo
    if not trovato: print('IF', r['Name'], 'nessun punto libero lungo il rio: si rimuove'); nuove.append(dict(Name=r['Name'], X='', Y='', Z='', Yaw='', Scala=s, Sp='')); continue
    p, yw = trovato
    # orientamento come nella v4: Yaw = direzione del rio (verso l'esterno) per il lato b, +180 per il lato a
    print('IF', r['Name'], 'da', round(impronta(x, y, yaw, s), 1), 'm a', round(impronta(p[0], p[1], yw, s), 1), 'm dall\'asse, spostato di', round(math.hypot(p[0] - x, p[1] - y), 1), 'm')
    nuove.append(dict(Name=r['Name'], X=p[0] * 100, Y=p[1] * 100, Z=quota(*p) * 100, Yaw=yw, Scala=s, Sp=math.hypot(p[0] - x, p[1] - y)))
with open(f'{OUT}/imbocchi_corretti.csv', 'w') as f:
    f.write('Name,X,Y,Z,Yaw,Scala,Spostamento_m\n')
    for n in nuove:
        f.write(f"{n['Name']},{n['X'] if n['X'] == '' else round(n['X'])},{n['Y'] if n['Y'] == '' else round(n['Y'])},{n['Z'] if n['Z'] == '' else round(n['Z'])},{n['Yaw'] if n['Yaw'] == '' else round(n['Yaw'], 1)},{n['Scala']:.2f},{n['Sp'] if n['Sp'] == '' else round(n['Sp'], 1)}\n")
print('IF imbocchi da correggere', len(nuove))
