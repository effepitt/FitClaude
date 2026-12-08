"""Passi secondo il tempo: 4 passi 'bagnati' (pozzanghere) e 4 'sulla neve' (ovattati) ricavati dai passi sulla ghiaia
già usati (Saved/ImportSource/Audio/passo_ghiaia_1..4.wav):
- bagnati: passo sulla ghiaia attenuato e un po' più cupo + uno schizzo d'acqua vero, preso dai picchi di
  'Bathtub water splashes' (Wikimedia Commons, gradha, pubblico dominio; trascrizione mp3 di Commons);
- neve: passo sulla ghiaia filtrato passa-basso (ovattato, più basso) + scricchiolio sintetico della neve compressa
  (rumore filtrato a granelli, attacco morbido).
Uscita: Saved/ImportSource/AudioMeteo/passo_bagnato_1..4.wav e passo_neve_1..4.wav (mono, 22050 Hz)."""
import os
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
B = os.path.expanduser('~/Documents/Unreal Projects/FitClaudeToscana/Saved/ImportSource')
OUT = os.path.join(B, 'AudioMeteo'); SR = 22050
rng = np.random.default_rng(11)
def lp(x, f, o=4): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def bp(x, a, b): return sosfilt(butter(3, [a, b], 'band', fs=SR, output='sos'), x)
passi = [sf.read(os.path.join(B, 'Audio', f'passo_ghiaia_{i}.wav'))[0] for i in range(1, 5)]
n = len(passi[0])
d, sr = sf.read(os.path.join(B, 'AudioCC0', 'raw', 'Bathtub water splashes.ogg.mp3'))
x = d if d.ndim == 1 else d.mean(1)
x = resample_poly(x, SR, sr)
w = int(SR * 0.01); e = np.sqrt(np.convolve(x * x, np.ones(w) / w, 'same'))
picchi = []
for i in np.argsort(e)[::-1]:
    if all(abs(i - p) > SR * 0.6 for p in picchi) and n < i < len(x) - n:
        picchi.append(int(i))
    if len(picchi) == 8: break
fade = np.ones(n); k = int(0.06 * SR); fade[-k:] = np.linspace(1, 0, k); fade[:64] = np.linspace(0, 1, 64)
for j, p in enumerate(passi):
    pk = np.abs(p).max()
    s = x[picchi[j] - int(0.015 * SR): picchi[j] - int(0.015 * SR) + n] * fade
    s2 = x[picchi[j + 4] - int(0.01 * SR): picchi[j + 4] - int(0.01 * SR) + n] * fade
    sch = s / np.abs(s).max() + 0.5 * np.roll(s2 / np.abs(s2).max(), int(0.03 * SR))
    wet = 0.45 * lp(p, 2500) / pk + 0.8 * sch
    wet = wet / np.abs(wet).max() * pk * 0.95
    sf.write(os.path.join(OUT, f'passo_bagnato_{j + 1}.wav'), wet.astype(np.float32), SR, subtype='PCM_16')
    # neve
    t = np.arange(n) / SR
    gr = np.zeros(n)
    for _ in range(45):
        t0 = rng.uniform(0.005, 0.17); i0 = int(t0 * SR)
        L = int(rng.uniform(0.004, 0.012) * SR)
        if i0 + L < n: gr[i0:i0 + L] += rng.uniform(0.3, 1.0) * np.exp(-np.arange(L) / (L / 3))
    cr = bp(rng.standard_normal(n), 700, 2800) * gr
    env = np.minimum(t / 0.012, 1.0) * np.exp(-t / 0.09)
    snow = 0.55 * lp(p, 700, 2) / pk + 0.6 * cr / (np.abs(cr).max() + 1e-9) * env
    snow = lp(snow, 3500) * fade
    snow = snow / np.abs(snow).max() * pk * 0.6
    sf.write(os.path.join(OUT, f'passo_neve_{j + 1}.wav'), snow.astype(np.float32), SR, subtype='PCM_16')
print('ok', [round(p / SR, 2) for p in picchi])
