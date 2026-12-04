"""Texture di nuvole tileabile per il cielo e le ombre (UE, mobile).
R: cumuli (Worley invertito a 3 ottave, modulato da rumore frattale a bassa frequenza), G: dettaglio fine.
Uso: python make_nuvole.py OUT.png"""
import sys, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
N = 1024
ii, jj = np.meshgrid(np.arange(N) + 0.5, np.arange(N) + 0.5, indexing='ij'); P = np.c_[ii.ravel(), jj.ravel()]
def worley(cells, seed):
    r = np.random.default_rng(seed); pts = r.random((cells * cells, 2)) * N
    d, _ = cKDTree(pts, boxsize=N).query(P, k=1)
    d = d.reshape(N, N) / (N / cells); return 1 - np.clip(d / 0.75, 0, 1)
fx = np.fft.fftfreq(N)[:, None]; fy = np.fft.fftfreq(N)[None, :]; f = np.sqrt(fx**2 + fy**2); f[0, 0] = 1
def frattale(beta, fmax, seed):
    r = np.random.default_rng(seed); s = (r.normal(size=(N, N)) + 1j * r.normal(size=(N, N))) * f ** (-beta / 2)
    s[f > fmax] = 0; s[0, 0] = 0; a = np.real(np.fft.ifft2(s)); return (a - a.mean()) / a.std()
def norm(a, lo=0.5, hi=99.5):
    p0, p1 = np.percentile(a, [lo, hi]); return np.clip((a - p0) / (p1 - p0), 0, 1)
w = 0.55 * worley(6, 1) + 0.3 * worley(14, 2) + 0.15 * worley(32, 3)
mask = norm(frattale(3.0, 0.02, 4))           # dove ci sono banchi di nuvole
R = norm(w * (0.35 + 0.65 * mask))
G = norm(0.6 * worley(48, 5) + 0.4 * worley(96, 6))
Image.fromarray((np.dstack([R, G, np.zeros_like(R)]) * 255).astype(np.uint8)).save(sys.argv[1]); print('ok', round(R.mean(), 3), round(G.mean(), 3))
