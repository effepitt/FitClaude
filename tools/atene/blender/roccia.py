"""Roccia dell'Acropoli: corregge il DEM liscio (GLO-30) con mura, profilo di Bohn e quote di Kaupert.

Dati in tools/atene/dati/ (EPSG:2100):
  mura_acropoli.csv  contorno delle mura con quota stimata della cima (ortofoto catastale / Kaupert)
  profilo_bohn.csv   quote scritte del profilo Partenone -> Propilei -> porta Beule' (Bohn 1882)
  quote_kaupert.csv  punti quotati di Kaupert 1878 attorno all'Acropoli

Metodo (tutto su una griglia regolare X, Y, Z in metri EPSG:2100):
  1. fuori dalle mura: GLO-30 + correzione gaussiana verso le quote Kaupert e Bohn (residui);
  2. dentro le mura: spianata interpolata (IDW) dalla cima delle mura - 1 m (parapetto),
     dal profilo di Bohn e dalla vetta di Kaupert (156,2);
  3. a ridosso delle mura, all'esterno: parete di roccia (pendenza RIPIDA) dal piede del muro in giu',
     finche' non incontra il pendio, che al piede viene abbassato (CALO) perche' il DEM liscio
     ci spalma la parete; niente parete davanti all'ingresso dei Propilei;
  4. rugosita' leggera sulle pareti.
Le quote della cima delle mura sui lati est e sud-est (GLO-30 ~139,7) sono alzate a 152 m: GLO-30 smussa la parete.
"""
import csv, os
import numpy as np
from matplotlib.path import Path

DATI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dati")
INGRESSO = {1, 2}          # segmenti nike_NW -> propilei_O -> pinacoteca_NO: ingresso, non muro
MIN_EST = (19, 26, 152.0)  # vertici 19..26: quota minima della cima
PARAPETTO = 1.0            # spianata = cima del muro - parapetto
H_MURO = 6.0               # altezza del muro sopra il piede esterno
RIPIDA = 2.2               # pendenza della parete di roccia (dz/dx, ~66 gradi)
Q_CORTE = 141.4            # gradino inferiore dell'esastilo ovest (Bohn 141,64) - pendenza della rampa
FASCIA = 4.0               # spessore del muro di cinta (m); il mesh del muro lo copre
CALO, CALO_L = 12.0, 25.0  # il DEM liscio e' troppo alto al piede della parete: abbassamento 12 m che svanisce in ~25 m


def leggi(nome):
    with open(os.path.join(DATI, nome)) as f:
        return list(csv.DictReader(r for r in f if not r.startswith("#")))


def mura():
    """Vertici (n, 3) del poligono chiuso (ultimo = primo), con le quote corrette."""
    v = np.array([[float(r["x"]), float(r["y"]), float(r["z_cima_stimata"])] for r in leggi("mura_acropoli.csv")])
    a, b, zmin = MIN_EST
    v[a:b + 1, 2] = np.maximum(v[a:b + 1, 2], zmin)
    return v


def catena_muro(v):
    """Indici del muro come catena aperta: da pinacoteca_NO, in senso orario, fino a nike_NW."""
    n = len(v) - 1
    return [(3 + k) % n for k in range(n - 1)]


def _dist_tratti(X, Y, v, tratti):
    """Distanza minima dai segmenti indicati e quota della cima nel punto piu' vicino."""
    D = np.full(X.shape, np.inf); Zw = np.zeros(X.shape)
    for k in tratti:
        (x0, y0, z0), (x1, y1, z1) = v[k], v[k + 1]
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(X - (x0 + t * dx), Y - (y0 + t * dy))
        m = d < D
        D[m] = d[m]; Zw[m] = (z0 + t * (z1 - z0))[m]
    return D, Zw


def Zin_full(dentro, Zin):
    out = np.zeros(dentro.shape); out[dentro] = Zin
    return out


def _bilineare(X, Y, Z, px, py):
    x0, y0 = X[0, 0], Y[0, 0]; p = X[0, 1] - X[0, 0]
    i = (px - x0) / p; j = (py - y0) / p
    i0 = np.clip(np.floor(i).astype(int), 0, X.shape[1] - 2); j0 = np.clip(np.floor(j).astype(int), 0, X.shape[0] - 2)
    tx, ty = i - i0, j - j0
    return (Z[j0, i0] * (1 - tx) * (1 - ty) + Z[j0, i0 + 1] * tx * (1 - ty)
            + Z[j0 + 1, i0] * (1 - tx) * ty + Z[j0 + 1, i0 + 1] * tx * ty)


def _rumore(shape, passo, seme=7):
    rng = np.random.default_rng(seme); out = np.zeros(shape)
    for scala, amp in [(24, 1.0), (10, 0.6), (4, 0.35)]:
        c = max(2, int(scala / passo))
        g = rng.standard_normal((shape[0] // c + 3, shape[1] // c + 3))
        jj = np.arange(shape[0]) / c; ii = np.arange(shape[1]) / c
        j0 = jj.astype(int)[:, None]; i0 = ii.astype(int)[None, :]
        ty = (jj % 1)[:, None]; tx = (ii % 1)[None, :]
        out += amp * (g[j0, i0] * (1 - tx) * (1 - ty) + g[j0, i0 + 1] * tx * (1 - ty)
                      + g[j0 + 1, i0] * (1 - tx) * ty + g[j0 + 1, i0 + 1] * tx * ty)
    return out / 1.95


def modella(X, Y, Zb):
    """X, Y, Zb: griglie (ny, nx) in EPSG:2100 e quote GLO-30. Restituisce Z corretto e i vertici delle mura."""
    v = mura()
    poly = Path(v[:-1, :2])
    dentro = poly.contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)

    # 1. correzione esterna verso Kaupert (sigma 60 m) e Bohn fuori dalle mura (sigma 15 m)
    pts = []
    for r in leggi("quote_kaupert.csv"):
        x, y, z = float(r["x"]), float(r["y"]), float(r["z"])
        if not poly.contains_point((x, y)):
            pts.append((x, y, z, 60.0, 1.0 if r["leggibilita"] == "chiara" else 0.4))
    bohn = [(float(r["x"]), float(r["y"]), float(r["z"])) for r in leggi("profilo_bohn.csv")]
    for x, y, z in bohn:
        if not poly.contains_point((x, y)):
            pts.append((x, y, z, 15.0, 1.0))
    P = np.array(pts)
    res = P[:, 2] - _bilineare(X, Y, Zb, P[:, 0], P[:, 1])
    num = np.zeros(X.shape); den = np.full(X.shape, 0.25)
    for (x, y, _, s, w), r in zip(P, res):
        g = w * np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (s * s))
        num += g * r; den += g
    Zout = Zb + num / den

    # 2. spianata interna (IDW, potenza 2)
    C = [(x, y, z - PARAPETTO) for x, y, z in v[:-1]]
    C += [(x, y, z) for x, y, z in bohn if poly.contains_point((x, y))]
    C.append((475926.6, 4202438.3, 156.2))
    C = np.array(C)
    xi, yi = X[dentro], Y[dentro]
    w = 1.0 / (np.hypot(xi[:, None] - C[None, :, 0], yi[:, None] - C[None, :, 1]) ** 2 + 25.0)
    Zin = (w * C[None, :, 2]).sum(1) / w.sum(1)

    # 3. parete di roccia sotto il muro (distanze dai soli tratti di muro; davanti all'ingresso niente calo)
    D, Zw = _dist_tratti(X, Y, v, [k for k in range(len(v) - 1) if k not in INGRESSO])
    Di, _ = _dist_tratti(X, Y, v, sorted(INGRESSO))
    parete = Zw - H_MURO - RIPIDA * D
    piede = Zout - CALO * np.exp(-D / CALO_L) * np.clip((Di - 5) / 25, 0, 1)
    Z = np.where(dentro, Zin_full(dentro, Zin), np.maximum(piede, parete))
    # la spianata non supera il parapetto: al muro sta a cima - PARAPETTO e sale al massimo del 15 % verso l'interno
    Z = np.where(dentro, np.minimum(Z, Zw - PARAPETTO + 0.15 * D), Z)
    # corte d'ingresso fra le ali dei Propilei: alla quota della cima della rampa (141,4), poi risale piano
    Z = np.where(dentro, np.minimum(Z, Q_CORTE + 0.3 * np.maximum(Di - 15.0, 0)), Z)
    # sotto lo spessore del muro (FASCIA m all'interno) il terreno resta al piede: niente denti fuori dal muro
    fascia = dentro & (D < FASCIA)
    Z[fascia] = (Zw - H_MURO)[fascia]
    muro = np.ones(X.shape, bool)

    # 4. rugosita' sulle pareti (0 sulla spianata e lontano dalle mura)
    passo = X[0, 1] - X[0, 0]
    roccia = (~dentro) & muro & (np.abs(Z - parete) < 0.5)
    amp = np.where(roccia, 1.2, 0.0) + np.where((~dentro) & (D < 60), 0.4 * (1 - D / 60), 0.0)
    Z += amp * _rumore(X.shape, passo)
    return Z, v, dentro
