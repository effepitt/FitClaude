"""Grilli della notte, sintetizzati (nessuna fonte esterna, nessuna licenza da citare).
Uso: ../.venv/bin/python prepara_grilli.py
Uscita: Saved/ImportSource/AudioMeteo/grilli.wav (mono 22050 Hz, 40 s, loop senza scatti).
Ogni grillo: cri-cri di 3-4 impulsi a ~4,4-5,2 kHz (impulsi di ~18 ms, ~32 al secondo), un cri ogni 0,5-0,9 s con
piccole irregolarità; più grilli a distanze diverse (volume e passa-basso), più un leggero fondo di grilli lontani."""
import os
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

SR = 22050; DUR = 40.0
OUT = os.path.join(os.path.expanduser('~/Documents/Unreal Projects/FitClaudeToscana/Saved/ImportSource'), 'AudioMeteo')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(11)
N = int(DUR * SR)


def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)


def grillo(freq, periodo, impulsi, vol, taglio):
    y = np.zeros(N + SR)
    tp = np.arange(int(0.018 * SR)) / SR
    inv = np.sin(np.pi * tp / tp[-1]) ** 2                       # inviluppo di un impulso
    t = rng.uniform(0, periodo)
    while t < DUR:
        f = freq * rng.uniform(0.99, 1.01)
        for k in range(impulsi):
            i = int((t + k / 32.0) * SR)
            s = np.sin(2 * np.pi * f * tp) * inv * (0.8 + 0.2 * rng.random())
            y[i:i + len(s)] += s
        t += periodo * rng.uniform(0.9, 1.12) + (0.6 if rng.random() < 0.06 else 0.0)   # ogni tanto una pausa
    y = y[:N] * vol
    return lp(y, taglio) if taglio else y


x = np.zeros(N)
for freq, per, imp, vol, tag in [(4700, 0.62, 3, 0.30, None), (4450, 0.80, 4, 0.18, 6000), (5100, 0.55, 3, 0.12, 5000),
                                 (4900, 0.72, 3, 0.09, 4200), (4300, 0.95, 4, 0.07, 3800)]:
    x += grillo(freq, per, imp, vol, tag)
fondo = bp(rng.standard_normal(N), 4200, 5200) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 16 * np.arange(N) / SR)))
x += 0.012 * fondo
# loop: dissolvenza incrociata di 2 s tra la fine e l'inizio
n = 2 * SR; a = np.linspace(0, 1, n)
x[:n] = x[:n] * a + x[-n:] * (1 - a); x = x[:-n]
x = x / np.max(np.abs(x)) * 0.5
sf.write(os.path.join(OUT, 'grilli.wav'), x.astype(np.float32), SR, subtype='PCM_16')
print('grilli.wav', round(len(x) / SR, 1), 's')
