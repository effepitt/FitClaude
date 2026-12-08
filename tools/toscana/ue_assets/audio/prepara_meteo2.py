"""Suoni della vetrina meteo (fase 2), dalle registrazioni CC0 / pubblico dominio di Wikimedia Commons (vedi CREDITI.txt).
Uso: .venv/bin/python -I prepara_meteo2.py
Legge Saved/ImportSource/AudioCC0/raw/* e scrive in Saved/ImportSource/AudioMeteo/ (mono 22.05 kHz):
  cicale (loop), pioggia (loop, pioggia leggera), temporale (loop, pioggia forte senza tuoni),
  tuono_1 / tuono_2 (eventi singoli), gocce (loop di gocciolio rado)."""
import os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
R = os.path.expanduser('~/Documents/Unreal Projects/FitClaudeToscana/Saved/ImportSource/AudioCC0/raw')
OUT = os.path.expanduser('~/Documents/Unreal Projects/FitClaudeToscana/Saved/ImportSource/AudioMeteo')
os.makedirs(OUT, exist_ok=True)
SR = 22050
rng = np.random.default_rng(23)

def leggi(nome, a=0.0, b=None):
    x, sr = sf.read(os.path.join(R, nome), always_2d=True)
    x = x.mean(1)[int(a * sr):(int(b * sr) if b else None)]
    g = np.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g)
    return x - x.mean()
def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x)
def hp(x, f): return sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x)
def fade(x, a=0.05, b=0.3):
    x = x.copy(); ai, bi = int(a * SR), int(b * SR)
    if ai: x[:ai] *= np.linspace(0, 1, ai)
    if bi: x[-bi:] *= np.linspace(1, 0, bi)
    return x
def loopify(x, xf=2.0):
    n = int(xf * SR); a = np.linspace(0, 1, n)
    y = x[n:].copy(); y[-n:] = y[-n:] * (1 - a) + x[:n] * a
    return y
def put(buf, s, at):
    i = int(at * SR); j = min(len(buf), i + len(s)); buf[i:j] += s[:j - i]
def save(nome, x, peak=0.85):
    x = x / (np.abs(x).max() + 1e-9) * peak
    sf.write(os.path.join(OUT, nome + '.wav'), x.astype(np.float32), SR, subtype='PCM_16')
    print(nome, f'{len(x) / SR:.1f}s')

# cicale: Cicada orni (la cicala mediterranea), loop di 60 s
save('cicale', loopify(hp(leggi('Cicada orni.ogg'), 900), 3), 0.55)
# pioggia leggera: fruscio continuo, tolti i bassi del microfono
save('pioggia', loopify(hp(leggi('Rain (1).ogg.mp3'), 200), 3), 0.8)
# temporale: tratto di pioggia forte senza tuoni vicini (60-150 s), loop
save('temporale', loopify(hp(leggi('Thunderstorm after hot summer day 17 minutes 01 of 04.ogg.mp3', 60, 150), 120), 4), 0.8)
# tuoni: due eventi della stessa registrazione (rombo lungo e tuono più secco)
save('tuono_1', fade(leggi('Thunderstorm after hot summer day 17 minutes 01 of 04.ogg.mp3', 157.5, 178), 0.05, 4), 0.95)
save('tuono_2', fade(leggi('Thunderstorm after hot summer day 17 minutes 01 of 04.ogg.mp3', 4.5, 16), 0.05, 3), 0.95)
# gocce: singole gocce della registrazione sparse a caso su 30 s (dopo la pioggia)
x = hp(leggi('LL-Q1860 (eng)-Knites-Water dripping.wav'), 300)
e = np.convolve(np.abs(x), np.ones(220) / 220, 'same'); s = e > e.max() * 0.25
on = [i for i in np.flatnonzero(s[1:] & ~s[:-1])]
goc = [fade(x[max(0, i - 200):i + int(0.25 * SR)], 0.005, 0.1) for i in on[:12]] or [fade(x[:int(0.3 * SR)])]
buf = np.zeros(30 * SR); t = 0.3
while t < 29.5:
    put(buf, goc[rng.integers(len(goc))] * rng.uniform(0.35, 1.0), t); t += rng.uniform(0.25, 1.4)
save('gocce', buf, 0.6)
print('gocce trovate', len(on))
