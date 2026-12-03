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
for n in ['cipresso', 'casale', 'olivo', 'quercia', 'bosco', 'rotoballa']:
    print(n, conv(f'{OUT}/pos_{n}.csv', f'{DST}/CT_Pos_{n.capitalize()}.csv', ['X', 'Y', 'Z', 'Yaw', 'Scale']))
m = [np.array(Image.open(f'{OUT}/mask_{k}_4096.png')) for k in ('road', 'field', 'wood')]
Image.fromarray(np.dstack(m).astype(np.uint8)).save(f'{DST}/T_Maschere_RGB.png')
