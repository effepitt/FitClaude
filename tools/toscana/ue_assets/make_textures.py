"""Texture di dettaglio tileable (1024) procedurali: ghiaia strada bianca, erba/campo, argilla, sottobosco, fogliame, corteccia, fieno, pietra, coppi."""
import numpy as np, sys
from PIL import Image
from scipy.ndimage import gaussian_filter
OUT = sys.argv[1]; S = 1024; rng = np.random.default_rng(3)
def noise(sig):  # tileable
    n = gaussian_filter(rng.standard_normal((S, S)), sig, mode='wrap'); return (n - n.mean()) / (n.std() + 1e-9)
def save(name, rgb, h=None):
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(f'{OUT}/T_{name}_D.png')
    if h is not None:  # normal map da altezza
        gy, gx = np.gradient(h); nx, ny = -gx * 2, -gy * 2; nz = np.ones_like(h)
        l = np.sqrt(nx**2 + ny**2 + nz**2); nm = np.dstack([nx / l, ny / l, nz / l]) * 127.5 + 127.5
        Image.fromarray(nm.astype(np.uint8)).save(f'{OUT}/T_{name}_N.png')
def col(base, var, n): return np.array(base)[None, None] * (1 + var * n[..., None])
# ghiaia / strada bianca: sassolini su polvere chiara
h = noise(1.5) * 0.4 + noise(6) * 0.3
pebbles = np.zeros((S, S))
for _ in range(9000):
    x, y = rng.integers(0, S, 2); r = rng.uniform(1.5, 5)
    yy, xx = np.ogrid[-6:7, -6:7]; d = np.clip(1 - (xx**2 + yy**2) / r**2, 0, 1)
    ys = (np.arange(y - 6, y + 7) % S)[:, None]; xs = (np.arange(x - 6, x + 7) % S)[None]
    pebbles[ys, xs] = np.maximum(pebbles[ys, xs], np.sqrt(d) * rng.uniform(0.6, 1))
h += pebbles * 2
g = col([200, 186, 156], 0.06, noise(2)) * (0.85 + 0.15 * pebbles[..., None]) + pebbles[..., None] * rng.choice([-12, 8], (S, S))[..., None] * 0
save('Ghiaia', g * (1 + 0.04 * noise(30)[..., None]), h)
# erba bassa / grano
blades = noise(0.7) * 0.6 + noise(2.5) * 0.4
gr = col([108, 132, 58], 0.18, blades) * (1 + 0.10 * noise(40)[..., None])
gr[..., 0] += 10 * noise(15)
save('Erba', gr, blades)
# argilla arata (crete senesi)
clods = noise(3) * 0.6 + noise(10) * 0.4 + 0.3 * np.sin(np.arange(S) / S * 2 * np.pi * 24)[None]
save('Argilla', col([150, 120, 86], 0.10, clods) * (1 + 0.05 * noise(30)[..., None]), clods)
# sottobosco: foglie secche e muschio
lf = noise(1.2) * 0.5 + noise(4) * 0.5; m = (noise(12) > 0.3)[..., None]
sb = np.where(m, col([70, 82, 40], 0.2, lf), col([96, 74, 48], 0.2, lf))
save('Sottobosco', sb, lf)
# fogliame (cipresso/quercia/olivo): tinta neutra verde scuro, macchiata
fo = noise(1) * 0.6 + noise(5) * 0.4
save('Fogliame', col([60, 78, 40], 0.25, fo), fo)
save('Corteccia', col([88, 74, 60], 0.18, noise(1) + 0.8 * np.sin(np.arange(S) / S * 2 * np.pi * 40)[:, None]), None)
# fieno (rotoballe): fibre
fib = gaussian_filter(rng.standard_normal((S, S)), (0.5, 8), mode='wrap'); fib /= fib.std()
save('Fieno', col([196, 168, 104], 0.12, fib), fib)
# pietra casale: blocchi irregolari
rows = (np.arange(S) // 64)[:, None]; off = (rows * 37) % 96
blk = ((np.arange(S)[None] + off) // 96 + rows * 13) % 7
mort = ((np.arange(S) % 64 < 4)[:, None] | (((np.arange(S)[None] + off) % 96) < 4))
st = col([182, 160, 128], 0.07, noise(2)) * (0.88 + 0.03 * blk[..., None])
st[mort] = [150, 140, 120]
save('Pietra', st, noise(2) * 0.3 - mort * 1.0)
# coppi
cop = np.sin(np.arange(S) / S * 2 * np.pi * 16)[None] ** 2
cp = col([170, 92, 60], 0.08, noise(3)) * (0.75 + 0.25 * cop[..., None])
cp *= (1 - 0.15 * ((np.arange(S) % 128) < 10)[:, None, None])
save('Coppi', cp, np.broadcast_to(cop, (S, S)).copy())
print('ok')
