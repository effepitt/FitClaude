"""Converte i CSV di out/ in CurveTable CSV (righe = campi, colonne = indice punto) e impacchetta le maschere RGB."""
import csv, sys, os, numpy as np
from PIL import Image
OUT, DST = sys.argv[1], sys.argv[2]; os.makedirs(DST, exist_ok=True)
def conv(src, dst, fields):
    rows = list(csv.DictReader(open(src)))
    with open(dst, 'w') as f:
        f.write('Name,' + ','.join(str(i) for i in range(len(rows))) + '\n')
        for k in fields: f.write(k + ',' + ','.join(r[k] for r in rows) + '\n')
    return len(rows)
print('percorso', conv(f'{OUT}/percorso_spline.csv', f'{DST}/CT_Percorso.csv', ['X', 'Y', 'Z']))
import json
for n in json.load(open(f'{OUT}/meta.json'))['counts']:
    print(n, conv(f'{OUT}/pos_{n}.csv', f'{DST}/CT_Pos_{n.capitalize()}.csv', ['X', 'Y', 'Z', 'Yaw', 'Scale']))
# v3: sassi in 3 varianti di mesh (righe alternate)
if os.path.exists(f'{OUT}/pos_sasso.csv'):
    rows = list(csv.DictReader(open(f'{OUT}/pos_sasso.csv')))
    for k in range(3):
        rr = rows[k::3]
        with open(f'{DST}/CT_Pos_Sasso{k + 1}.csv', 'w') as f:
            f.write('Name,' + ','.join(str(i) for i in range(len(rr))) + '\n')
            for fld in ['X', 'Y', 'Z', 'Yaw', 'Scale']: f.write(fld + ',' + ','.join(r[fld] for r in rr) + '\n')
        print('sasso', k + 1, len(rr))
m = [np.array(Image.open(f'{OUT}/mask_{k}_4096.png')) for k in ('road', 'field', 'wood')]
Image.fromarray(np.dstack(m).astype(np.uint8)).save(f'{DST}/T_Maschere_RGB.png')
# v3: R = scarpata delle rive, G = acqua (per il materiale del landscape)
m2 = [np.array(Image.open(f'{OUT}/mask_{k}_4096.png')) for k in ('riva', 'water')]
Image.fromarray(np.dstack(m2 + [np.zeros_like(m2[0])]).astype(np.uint8)).save(f'{DST}/T_Maschere2_RGB.png')

# v2: borghi (per mesh) e borghi lontani -> CurveTable con righe X,Y,Z,Yaw,SX,SY,SZ
MESH = {'casa': 'Casa', 'chiesa': 'Chiesa', 'cappella': 'Chiesa', 'campanile': 'Campanile', 'torre': 'Torre', 'mura': 'Mura'}
def split(src, prefix):
    rows = list(csv.DictReader(open(src))); g = {}
    for r in rows: g.setdefault(MESH[r['Tipo']], []).append(r)
    out = {}
    for k, rr in g.items():
        with open(f'{DST}/CT_{prefix}_{k}.csv', 'w') as f:
            f.write('Name,' + ','.join(str(i) for i in range(len(rr))) + '\n')
            for fld in ['X', 'Y', 'Z', 'Yaw', 'SX', 'SY', 'SZ']: f.write(fld + ',' + ','.join(r[fld] for r in rr) + '\n')
        out[k] = len(rr)
    return out
cnt = {'borghi': split(f'{OUT}/borghi.csv', 'Borgo'), 'lontani': split(f'{OUT}/borghi_lontani.csv', 'Lontano')}
json.dump(cnt, open(f'{DST}/conteggi_borghi.json', 'w')); print(cnt)
# v2: nastri d'acqua (OBJ in cm UE come orizzonte.obj: X est, Y sud, Z su)
rows = list(csv.DictReader(open(f'{OUT}/fiumi.csv'))); lines = {}
for r in rows: lines.setdefault(int(r['Line']), []).append(r)
V, F = [], []
for li, rr in lines.items():
    rr.sort(key=lambda r: int(r['Idx']))
    # spezza dove gli indici saltano
    segs, cur = [], [rr[0]]
    for a, b in zip(rr, rr[1:]):
        if int(b['Idx']) - int(a['Idx']) > 3: segs.append(cur); cur = []
        cur.append(b)
    segs.append(cur)
    for sg in segs:
        if len(sg) < 2: continue
        P = np.array([[float(r['X']), float(r['Y']), float(r['Z'])] for r in sg]); W = np.array([float(r['Width_m']) * 100 for r in sg])
        T = np.gradient(P[:, :2], axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        Nn = np.c_[-T[:, 1], T[:, 0]]
        base = len(V)
        for p, n, w in zip(P, Nn, W):
            V.append((p[0] + n[0] * w / 2, p[1] + n[1] * w / 2, p[2])); V.append((p[0] - n[0] * w / 2, p[1] - n[1] * w / 2, p[2]))
        for i in range(len(sg) - 1):
            a = base + 2 * i + 1; F.append((a, a + 2, a + 1)); F.append((a + 1, a + 2, a + 3))
with open(f'{DST}/fiumi.obj', 'w') as f:
    f.write('# nastri acqua, cm UE\n')
    for v in V: f.write(f'v {v[0]:.0f} {v[1]:.0f} {v[2]:.0f}\n')
    for i, (x, y, z) in enumerate(V): f.write(f'vt {x / 500:.4f} {y / 500:.4f}\n')
    for a, b, c in F: f.write(f'f {a}/{a} {b}/{b} {c}/{c}\n')
print('fiumi', len(V), 'vertici', len(F), 'triangoli')
# immagini e mesh copiate così come sono + altezze a 16 bit in R/G per l'import da render target (03_heights)
import shutil
from PIL import Image
for a, b in [('colormap_4096.png', 'T_Colormap.png'), ('heightmap_4033.png', 'heightmap_4033.png'),
             ('orizzonte.obj', 'orizzonte.obj'), ('orizzonte_color.png', 'orizzonte_color.png')]:
    shutil.copy(f'{OUT}/{a}', f'{DST}/{b}')
h = np.array(Image.open(f'{OUT}/heightmap_4033.png')).astype(np.uint32)
Image.fromarray(np.dstack([(h >> 8) & 255, h & 255, np.zeros_like(h)]).astype(np.uint8)).save(f'{DST}/T_AltezzeRG.png'); print('altezze RG', h.min(), h.max())
