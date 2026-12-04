"""Calcola dove mettere gli emettitori sonori spaziali (coordinate UE in cm, come i CSV di out/).
Uso: .venv/bin/python posizioni_audio.py  -> Saved/ImportSource/Audio/emettitori.json"""
import csv, json, os, numpy as np
from scipy.spatial import cKDTree
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'out')
DST = os.path.expanduser('~/Documents/Unreal Projects/FitClaudeToscana/Saved/ImportSource/Audio/emettitori.json')
rng = np.random.default_rng(3)
def rows(f): return list(csv.DictReader(open(os.path.join(OUT, f))))
def xyz(r): return np.array([float(r['X']), float(r['Y']), float(r['Z'])])

# percorso, campionato fitto, per misurare le distanze
P = np.array([xyz(r) for r in rows('percorso_spline.csv')])
seg = np.concatenate([np.linspace(a, b, max(2, int(np.linalg.norm(b - a) / 2000)), endpoint=False) for a, b in zip(P, P[1:])])
route = cKDTree(seg[:, :2])
def dist(p): return route.query(np.atleast_2d(p)[:, :2])[0]
def spread(pts, dmin):
    keep = []
    for p in pts:
        if all(np.linalg.norm(p[:2] - q[:2]) >= dmin for q in keep): keep.append(p)
    return keep
E = {}

# campane: chiese, cappelle e campanili dei borghi, in alto sulla torre
E['campane'] = [list(xyz(r) + [0, 0, 1800]) for r in rows('borghi.csv') if r['Tipo'] in ('chiesa', 'campanile', 'cappella')]

# acqua: un emettitore ogni ~150 m lungo i fiumi, solo entro 900 m dal percorso
acqua = []
lines = {}
for r in rows('fiumi.csv'): lines.setdefault(int(r['Line']), []).append(r)
for rr in lines.values():
    rr.sort(key=lambda r: int(r['Idx']))
    L = np.array([xyz(r) for r in rr])
    if len(L) < 2: continue
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L[:, :2], axis=0), axis=1))]
    for d in np.arange(0, s[-1], 15000):
        p = np.array([np.interp(d, s, L[:, k]) for k in range(3)])
        if dist(p)[0] < 90000: acqua.append(p + [0, 0, 120])
E['acqua'] = [list(p) for p in spread(acqua, 12000)]

# casali entro 1,2 km: cane o galline (a volte entrambi), spostati di 15-25 m dal casale
cas = [xyz(r) for r in rows('pos_casale.csv')]
cas = [p for p in cas if dist(p)[0] < 120000]
E['cane'], E['galline'] = [], []
for i, p in enumerate(cas):
    off = lambda: p + np.r_[rng.uniform(-2500, 2500, 2), 80]
    if i % 3 != 2: E['galline'].append(list(off()))
    if i % 2 == 0: E['cane'].append(list(off()))

# pecore e trattori nei campi aperti (dove ci sono le rotoballe)
camp = [xyz(r) for r in rows('pos_rotoballa.csv')]
rng.shuffle(camp)
d = np.array([dist(p)[0] for p in camp])
E['campanacci'] = [list(p + [0, 0, 80]) for p in spread([p for p, k in zip(camp, d) if 25000 < k < 70000], 160000)]
E['trattore'] = [list(p + [0, 0, 150]) for p in spread([p for p, k in zip(camp, d) if 50000 < k < 110000], 450000)]
json.dump({k: [[round(c) for c in p] for p in v] for k, v in E.items()}, open(DST, 'w'))
print({k: len(v) for k, v in E.items()})
