"""Suoni ambientali segnaposto, sintetizzati (nessuna fonte esterna, quindi nessuna licenza da citare).
Uso: .venv/bin/python sintesi_suoni.py CARTELLA_OUT
Mono 22.05 kHz 16 bit. I loop lunghi contengono il suono più un silenzio: in gioco suonano in loop
con durate diverse fra loro, così il mix di fondo non si ripete mai uguale."""
import sys, os, numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 22050
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

def t(d): return np.arange(int(d * SR)) / SR
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def pink(n):
    w = np.fft.rfft(rng.standard_normal(n)); f = np.arange(len(w)); f[0] = 1
    return np.fft.irfft(w / np.sqrt(f), n)
def smooth_noise(n, rate):
    k = max(2, int(n * rate / SR)); v = rng.standard_normal(k)
    return np.interp(np.arange(n), np.linspace(0, n, k), v)
def env(n, a, r):
    e = np.ones(n); ai = int(a * SR); ri = int(r * SR)
    if ai: e[:ai] = np.linspace(0, 1, ai)
    if ri: e[-ri:] *= np.exp(-np.linspace(0, 6, ri))
    return e
def loopify(x, xf=1.5):
    """dissolvenza incrociata fine->inizio: il loop non ha scatti"""
    n = int(xf * SR); a = np.linspace(0, 1, n)
    y = x[n:].copy(); y[-n:] = y[-n:] * (1 - a) + x[:n] * a
    return y
def put(buf, s, at):
    i = int(at * SR); j = min(len(buf), i + len(s)); buf[i:j] += s[:j - i]
def save(name, x, peak=0.8):
    x = x / (np.abs(x).max() + 1e-9) * peak
    wavfile.write(os.path.join(OUT, name + '.wav'), SR, (x * 32767).astype(np.int16))
    print(name, f'{len(x) / SR:.1f}s')

# --- vento: rumore rosa filtrato, raffiche lente -------------------------------------------
n = int(63 * SR)
g = np.clip(0.55 + 0.45 * smooth_noise(n, 0.15) + 0.2 * smooth_noise(n, 0.6), 0.08, 1.4)
x = bp(pink(n), 120, 1400) * g + 0.25 * bp(pink(n), 1500, 4500) * g ** 2
save('vento', loopify(x), 0.7)

# --- allodole: frasi lunghe di trilli acuti, in alto e lontane -----------------------------
def trillo(d):
    tt = t(d); f0 = rng.uniform(2800, 4200)
    f = f0 + rng.uniform(300, 900) * np.sin(2 * np.pi * rng.uniform(18, 35) * tt) + rng.uniform(-600, 600) * tt / d
    a = (0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(8, 16) * tt)) ** 2
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * a * env(len(tt), 0.01, 0.03)
buf = np.zeros(int(47 * SR))
for frase, durata in [(1.0, 9), (17.0, 7), (30.0, 11)]:
    s = frase
    while s < frase + durata:
        d = rng.uniform(0.06, 0.35); put(buf, trillo(d) * rng.uniform(0.4, 1), s); s += d + rng.uniform(0.01, 0.12)
for _ in range(25):   # cinguettii sparsi di altri passeriformi
    tt = t(rng.uniform(0.05, 0.12)); f = np.linspace(rng.uniform(4000, 5500), rng.uniform(2500, 3500), len(tt))
    put(buf, np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(tt), 0.005, 0.04) * 0.3, rng.uniform(0, 46))
save('allodole', lp(buf, 6000), 0.5)

# --- cornacchie: gracchi lontani a gruppi ---------------------------------------------------
def gracchio(d=0.32, f0=None):
    tt = t(d); f0 = f0 or rng.uniform(380, 520)
    f = f0 * (1 + 0.15 * np.sin(np.pi * tt / d)) * (1 + 0.03 * rng.standard_normal(len(tt)).cumsum() / np.sqrt(len(tt)))
    ph = np.cumsum(f) / SR; saw = 2 * (ph % 1) - 1
    x = bp(saw, 900, 2400) + 0.6 * bp(saw, 1800, 3200) + 0.4 * bp(rng.standard_normal(len(tt)), 800, 3000) * saw
    return x * env(len(tt), 0.02, 0.12)
buf = np.zeros(int(71 * SR))
for at, k in [(3, 3), (21, 2), (44, 4), (58, 1)]:
    f0 = rng.uniform(400, 500)
    for i in range(k): put(buf, gracchio(f0=f0 * rng.uniform(0.95, 1.05)), at + i * rng.uniform(0.45, 0.6))
save('cornacchie', lp(buf, 3500), 0.55)

# --- campane: due campane a distesa, poi silenzio fino al giro successivo -------------------
def rintocco(f, d=7.0):
    tt = t(d)
    parz = [(0.5, 1.0, 0.9), (1.0, 0.8, 0.6), (1.19, 0.6, 0.45), (1.5, 0.45, 0.35), (2.0, 0.6, 0.3), (2.51, 0.3, 0.2), (3.0, 0.2, 0.15), (4.07, 0.12, 0.1)]
    x = sum(a * np.sin(2 * np.pi * f * r * tt + rng.uniform(0, 6)) * np.exp(-tt / (d * dec)) for r, a, dec in parz)
    x += 0.4 * np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt * 40)   # colpo del battaglio
    return x
buf = np.zeros(int(78 * SR))
for i in range(14):
    put(buf, rintocco(392 if i % 2 == 0 else 330), 1 + i * 1.35)
save('campane', lp(buf, 5000), 0.85)

# --- acqua: torrente, gorgoglii su fruscio ---------------------------------------------------
n = int(22 * SR); x = 0.5 * bp(pink(n), 300, 3000) * (0.7 + 0.3 * smooth_noise(n, 2))
for _ in range(1400):
    d = rng.uniform(0.015, 0.06); tt = t(d); f0 = rng.uniform(450, 1700)
    b = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 2.5 * tt / d)) / SR) * np.exp(-tt / (d / 3))
    put(x, b * rng.uniform(0.1, 0.5), rng.uniform(0, 21.9))
save('acqua', loopify(x, 1.0), 0.7)

# --- cane: abbaia a tratti -----------------------------------------------------------------
def abbaio():
    d = rng.uniform(0.16, 0.24); tt = t(d)
    f = np.interp(tt, [0, d * 0.3, d], [520, 700, 420]) * rng.uniform(0.9, 1.1)
    ph = np.cumsum(f) / SR; src = 2 * (ph % 1) - 1 + 0.3 * rng.standard_normal(len(tt))
    return (bp(src, 500, 1300) + 0.5 * bp(src, 1600, 2600)) * env(len(tt), 0.008, 0.1)
buf = np.zeros(int(53 * SR))
for at, k in [(2, 3), (6, 2), (31, 4)]:
    for i in range(k): put(buf, abbaio(), at + i * rng.uniform(0.35, 0.55))
save('cane', buf, 0.75)

# --- galline: chiocciare, ogni tanto il verso dell'uovo ------------------------------------
def coccode(f0, d):
    tt = t(d); f = f0 * np.interp(tt, [0, d], [1.1, 0.9])
    ph = np.cumsum(f) / SR; src = np.sign(np.sin(2 * np.pi * ph)) + 0.2 * rng.standard_normal(len(tt))
    return bp(src, 700, 2600) * env(len(tt), 0.01, d * 0.6)
buf = np.zeros(int(37 * SR))
s = 0.5
while s < 36:
    k = rng.integers(2, 6)
    for i in range(k): put(buf, coccode(rng.uniform(330, 420), rng.uniform(0.06, 0.1)) * 0.6, s + i * 0.16)
    s += k * 0.16 + rng.uniform(1.0, 4.0)
for at in [12.0, 29.0]:
    for i in range(3): put(buf, coccode(380, 0.07) * 0.7, at + i * 0.18)
    put(buf, coccode(600, 0.55), at + 0.6)
save('galline', buf, 0.6)

# --- campanacci delle pecore: rintocchi metallici irregolari -------------------------------
def campanaccio(f):
    tt = t(1.2)
    return sum(a * np.sin(2 * np.pi * f * r * tt) * np.exp(-tt * k) for r, a, k in [(1, 1, 6), (2.32, 0.6, 9), (3.94, 0.4, 14), (5.4, 0.25, 20)]) * env(len(tt), 0.002, 0)
buf = np.zeros(int(41 * SR)); camp = [rng.uniform(700, 1300) for _ in range(5)]
s = 0
while s < 40:
    c = rng.integers(len(camp))
    for i in range(rng.integers(1, 4)): put(buf, campanaccio(camp[c]) * rng.uniform(0.3, 1), s + i * rng.uniform(0.15, 0.4))
    s += rng.uniform(0.6, 3.5)
save('campanacci', lp(buf, 5000), 0.55)

# --- trattore lontano: passa in ~40 s, poi silenzio ----------------------------------------
n = int(95 * SR); tt = np.arange(n) / SR
rpm = 26 + 2 * smooth_noise(n, 0.3)
ph = np.cumsum(rpm) / SR
x = sum(np.sin(2 * np.pi * k * ph) / k ** 0.7 for k in range(1, 14)) * (1 + 0.3 * np.sin(2 * np.pi * ph))
x = lp(x, 900) + 0.15 * bp(pink(n), 200, 900)
e = np.clip(np.sin(np.pi * np.clip((tt - 2) / 42, 0, 1)), 0, 1) ** 1.5
save('trattore', x * e, 0.7)

# --- passi sulla ghiaia: 4 varianti --------------------------------------------------------
for v in range(4):
    d = 0.32; n = int(d * SR); x = np.zeros(n)
    for _ in range(rng.integers(160, 260)):   # sassolini che si spostano
        at = abs(rng.normal(0.05, 0.06)); g = t(rng.uniform(0.002, 0.008))
        put(x, rng.standard_normal(len(g)) * np.exp(-g * 900) * rng.uniform(0.2, 1), min(at, d - 0.01))
    x = bp(x, 900, 7000) + 0.5 * lp(x, 400)
    x = x * env(n, 0.004, 0.12)
    save(f'passo_ghiaia_{v + 1}', x, 0.8)
