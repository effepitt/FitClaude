"""Monta i suoni definitivi dalle registrazioni CC0 / pubblico dominio scaricate (vedi CREDITI.txt).
Uso: .venv/bin/python -I prepara_cc0.py
Legge  Saved/ImportSource/AudioCC0/raw/*  e scrive i WAV (mono 22.05 kHz) in Saved/ImportSource/Audio/,
sovrascrivendo i segnaposto con lo stesso nome. Il vento resta sintetico (sintesi_suoni.py)."""
import os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
R = os.path.expanduser('~/Documents/Unreal Projects/FitClaudeToscana/Saved/ImportSource/AudioCC0/raw')
OUT = os.path.expanduser('~/Documents/Unreal Projects/FitClaudeToscana/Saved/ImportSource/Audio')
SR = 22050
rng = np.random.default_rng(11)

def leggi(nome):
    x, sr = sf.read(os.path.join(R, nome), always_2d=True)
    x = x.mean(1)
    g = np.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g)
    return x - x.mean()
def lp(x, f): return sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x)
def hp(x, f): return sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x)
def rms(x): return np.sqrt(np.mean(x ** 2)) + 1e-12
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
def eventi(x, soglia_db=-12, minimo=0.25):
    """inizi dei suoni (passi, gracchi): dove l'inviluppo supera la soglia rispetto al picco"""
    e = np.convolve(np.abs(x), np.ones(int(0.01 * SR)) / int(0.01 * SR), 'same')
    s = e > e.max() * 10 ** (soglia_db / 20); on = []
    for i in np.flatnonzero(s[1:] & ~s[:-1]):
        if not on or i - on[-1] > minimo * SR: on.append(i)
    return on

# campane: Angelus di Dardine (Trentino), poi silenzio; seconda variante Leverkusen
x = leggi('Campane Dardine - Angelus Mezzogiorno.wav.mp3')
save('campane', np.r_[fade(x, 0.5, 4), np.zeros(70 * SR)])
x = leggi('Church bells - Leverkusen, 2007.oga.mp3')
save('campane_2', np.r_[fade(x, 0.5, 4), np.zeros(95 * SR)])

# acqua: torrente in primo piano, loop con dissolvenza incrociata
save('acqua', loopify(hp(leggi('433589 jackthemurray stream-river-water-up-close.wav.mp3'), 120), 3), 0.7)

# uccelli (asset S_allodole): coro dell'alba, loop lungo
save('allodole', loopify(hp(leggi('Réveil des oiseaux.ogg.mp3'), 300), 3), 0.6)

# cornacchie: i gracchi della registrazione sparsi in 71 s
x = hp(leggi('Corvus cornix.ogg'), 250); buf = np.zeros(71 * SR)
for at in [3, 24, 46]: put(buf, fade(x, 0.02, 0.4), at)
save('cornacchie', buf, 0.6)

# cane: due serie di latrati su 53 s
x = leggi('dog_barking_mono.wav'); buf = np.zeros(53 * SR)
put(buf, fade(x), 2); put(buf, fade(x) * 0.8, 31)
save('cane', buf, 0.75)

# galline: tre registrazioni in sequenza, con pause
buf = np.zeros(48 * SR)
for nome, at, g in [('Chickens demanding food.ogg.mp3', 1, 1), ('Hen announcing shes lain an egg.ogg.mp3', 18, 0.8), ('Hens leaving coop.ogg.mp3', 33, 0.9)]:
    x = leggi(nome); put(buf, fade(x, 0.2, 1.0) / rms(x) * g, at)
save('galline', hp(buf, 200), 0.6)

# campanacci: mandria con campanacci, poi pecore al pascolo, dissolvenza incrociata
a = leggi('457569 florianreichelt peaceful-sound-of-a-herd-of-cows-in-the-swiss-alps.wav.mp3')
b = leggi('Corner of a sheep field in summer.ogg.mp3')
a = a[:int(26 * SR)] / rms(a[:int(26 * SR)]); b = b / rms(b) * 0.6
n = 2 * SR; w = np.linspace(0, 1, n)
x = np.r_[a[:-n], a[-n:] * (1 - w) + b[:n] * w, b[n:]]
save('campanacci', loopify(hp(x, 150), 2), 0.6)

# trattore lontano: motore diesel, filtrato come da lontano, entra ed esce, poi silenzio
x = lp(leggi('Lawnmover diesel.ogg.mp3'), 1100)[int(3 * SR):int(72 * SR)]
e = np.sin(np.pi * np.linspace(0, 1, len(x))) ** 1.2
save('trattore', np.r_[x * e, np.zeros(30 * SR)], 0.7)

# passi sulla ghiaia: 4 passi ritagliati dalla registrazione
x = hp(leggi('Walking-on-gravel-38827.ogg'), 80); on = eventi(x)
print('passi trovati', len(on))
scelti = sorted(on, key=lambda i: -np.abs(x[i:i + int(0.25 * SR)]).max())[:4]
for k, i in enumerate(sorted(scelti)):
    s = x[max(0, i - int(0.01 * SR)): i + int(0.34 * SR)]
    save(f'passo_ghiaia_{k + 1}', fade(s, 0.005, 0.12), 0.8)
