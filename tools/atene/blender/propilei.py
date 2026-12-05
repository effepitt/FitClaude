"""Propilei di Mnesicle (437-432 a.C.), parametrici, master + LOD per iPad.

Misure da Bohn 1882 (gia' in metri, p. 17-22), estratte il 4/12/2026. Pinacoteca dai DXF del CSA (sala, porta,
finestre, quote; spessore dei muri stimato). L'ala sud-ovest e la rampa sono semplificate e in parte stimate.

Sistema locale: x verso est (interno dell'Acropoli), y verso nord, z = stilobate del portico est.
Uso: python3 propilei.py --out CARTELLA [--lod 0 1 2] [--render]
"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import tempio_dorico as td

PROPILEI = dict(
    nome="Propilei",
    # portici dorici esastili est e ovest
    interassi=(3.385, 3.628, 5.440, 3.628, 3.385),
    d_inf=1.545, d_sup=1.22, h_est=8.59,          # colonna SE da PRcbSEco (CSA); Bohn 1,558/1,216/8,57
    h_ovest=8.810,
    inclinazione=8.57 / 114, entasi=0.019,
    h_echino=0.29, h_abaco=0.31, abaco=1.67,
    h_architrave=1.150, h_tenia=0.10, h_fregio=1.164, l_triglifo=0.709, h_geison=0.413, aggetto_geison=0.50,
    pendenza=math.radians(13.3),
    # corpo centrale
    muro_porte=1.275, porte=((4.185, 7.378), (3.00, 5.40), (1.50, 3.30)),  # centrale, intermedie, laterali (stima)
    profondita_est=5.6,                     # dal colonnato est al muro delle porte (stima)
    sala_ovest=(15.243, 18.128), dislivello=1.765,
    ionico_d=(1.035, 0.881), ionico_h=10.290, ionico_scan=24,
    gradini_ovest=(0.325, 0.297, 0.297, 0.297), pedata=0.60,
    # ali: Pinacoteca dai DXF del CSA Propylaea Project (PRnwWING, (c) CSA 2009, solo come misure), ala sud stimata
    pinacoteca=(10.75, 8.95), muro_pin=0.60,           # interno; spessore stimato (travi: muro >= 0,53)
    h_muro_pin=7.41, h_cornice_pin=0.38,               # coronamento interno 106,69-107,41; cornice PRcor 0,38
    porta_pin=(4.87, 7.21, 4.87),                      # luce x dalla faccia interna ovest; h (100,06-104,93)
    finestre_pin=((2.19, 3.01), (8.54, 9.35)), finestre_z=(2.47, 4.93),
    portico_pin=5.90, h_anta_pin=5.40,
    gronda_pin=(12.12, 16.70), pendenza_pin=math.radians(11.5),   # PRnwROOF: padiglione a N, S, O; niente falda a est                 # anta ovest: 5,90 oltre la faccia interna del muro sud, z max 105,40
    d_ali=1.03, h_ali=5.40,
    # ala sud-ovest (Bohn pp. 25-29, Taf. III/X): anta est, 3 colonne doriche, pilastro NO isolato in linea col muro
    # ovest della Pinacoteca; sala chiusa a sud, aperta a ovest; pavimento ~ sala ovest (142,59)
    interasse_sud=2.503, d_sud=1.105, h_sud=5.838, prof_sud=6.243, muro_sud=(8.968, 0.843), muro_est_sud=0.89,
    pilastro_sud=(1.757, 0.90),
    # accesso di Mnesicle (Bohn p. 38): strada a tornanti presso il Pyrgos di Nike fino al gradino inferiore
    # dell'esastilo ovest (141,64), tra muri obliqui a ~5 m. Il tracciato di dettaglio non e' noto: questo e' uno schema.
    # punti (dx dal piede dei gradini ovest, y, z locale); z locale = quota - 144,4
    # il piede sta sul pendio aperto a ovest del Pyrgos, alla quota del terreno (~131): sale verso nord lungo il muro
    # di sostegno inferiore, svolta e torna verso est fino al passaggio centrale
    # sotto il piede la strada scende sul pendio aperto verso ovest-sud-ovest (Kaupert 110 a ~100 m; Bohn: bivio per
    # la Pnice e l'Areopago); quote del tratto basso stimate sul pendio
    rampa=None,                                   # la strada d'accesso e' in acropoli.py (dati/accesso_propilei.csv)
    rampa_larghezza=5.0,
    scaletta_nike=(1.315, 7, 0.32, -2.44),        # larghezza, gradini, pedata, quota del piano del Pyrgos (141,96)
)


def ionica(M, x, y, z0, d0, d1, H, lod, nflute=24):
    """Colonna ionica: base attica, fusto a 24 scanalature con listelli, capitello a volute semplificato."""
    R0, R1 = d0 / 2, d1 / 2
    hb = 0.454
    nb = {0: 48, 1: 16, 2: 8}[lod]
    if lod == 0:
        base = [(z0, R0 * 1.42), (z0 + 0.08, R0 * 1.42), (z0 + 0.12, R0 * 1.36), (z0 + 0.16, R0 * 1.2), (z0 + 0.24, R0 * 1.18),
                (z0 + 0.30, R0 * 1.25), (z0 + 0.36, R0 * 1.22), (z0 + 0.42, R0 * 1.08), (z0 + hb, R0)]
    else:
        base = [(z0, R0 * 1.4), (z0 + 0.15, R0 * 1.35), (z0 + hb, R0)]
    M.rivoluzione("marmo", x, y, base, nb)
    hc = 0.533
    hf = H - hb - hc
    anelli = {0: 20, 1: 6, 2: 2}[lod]
    prof = [(z0 + hb + hf * i / anelli, R0 + (R1 - R0) * i / anelli + 0.008 * math.sin(math.pi * i / anelli)) for i in range(anelli + 1)]
    if lod == 0:
        n = nflute * 10
        def rf(th, r, z):
            fr = (th / (2 * math.pi) * nflute) % 1.0
            if fr < 0.18:          # listello piatto
                return r
            u = (fr - 0.18) / 0.82
            return r - 0.035 * (r / R0) * math.sin(math.pi * u)
    elif lod == 1:
        n = nflute * 2
        def rf(th, r, z):
            return r - 0.02 * (((th / (2 * math.pi) * nflute) % 1.0) > 0.5)
    else:
        n, rf = 10, None
    M.rivoluzione("marmo", x, y, prof, n, rf)
    zc = z0 + hb + hf
    # echino a ovoli + canale con volute
    M.rivoluzione("marmo", x, y, [(zc, R1), (zc + 0.12, R1 * 1.12), (zc + 0.18, R1 * 1.1)], 32 if lod == 0 else 12)
    w = d1 * 1.75
    M.box_c("marmo", x, y, zc + 0.12, d1 * 1.1, w * 0.62, 0.26)        # canale
    if lod < 2:
        for s in (-1, 1):                                                 # volute come dischi
            prof_v = []
            nv = 24 if lod == 0 else 10
            rv = 0.21
            V = []
            for k in range(nv):
                t = 2 * math.pi * k / nv
                V.append((x - d1 * 0.56, y + s * w * 0.40 + rv * math.cos(t), zc + 0.06 + rv * math.sin(t)))
            for k in range(nv):
                t = 2 * math.pi * k / nv
                V.append((x + d1 * 0.56, y + s * w * 0.40 + rv * math.cos(t), zc + 0.06 + rv * math.sin(t)))
            F = [tuple(range(nv - 1, -1, -1)), tuple(range(nv, 2 * nv))]
            F += [(k, (k + 1) % nv, nv + (k + 1) % nv, nv + k) for k in range(nv)]
            M.faces("marmo", V, F)
    M.box_c("marmo", x, y, zc + hc - 0.12, d1 * 1.2, w * 0.95, 0.12)      # abaco
    return z0 + H


def portico_dorico(M, P, xc, z0, H, lod, verso):
    """Esastilo dorico con trabeazione e frontone. verso=+1 guarda a est, -1 a ovest."""
    ys = [0.0]
    for d in P["interassi"]:
        ys.append(ys[-1] + d)
    off = ys[-1] / 2
    ys = [y - off for y in ys]
    Pc = dict(td.PARTENONE)
    Pc.update(h_echino=P["h_echino"], h_abaco=P["h_abaco"], abaco=P["abaco"], entasi=P["entasi"], scanalature=20)
    ztop = z0
    for y in ys:
        ly = -P["inclinazione"] * 0.0
        ztop = td.colonna(M, Pc, xc, y, z0, lod, (-verso * P["inclinazione"] * 0.5, 0), P["d_inf"], P["d_sup"], H)
    Y = ys[-1] + P["abaco"] / 2 - 0.06
    dep = 1.6
    xa, xb = (xc - dep / 2, xc + dep / 2)
    za = ztop
    M.box("marmo", xa, -Y, za, xb, Y, za + P["h_architrave"] - P["h_tenia"])
    M.box("rosso", xa - 0.03 * verso, -Y - 0.03, za + P["h_architrave"] - P["h_tenia"], xb + 0.03 * verso, Y + 0.03, za + P["h_architrave"])
    zf = za + P["h_architrave"]
    M.box("marmo", xa + 0.02, -Y + 0.02, zf, xb - 0.02, Y - 0.02, zf + P["h_fregio"])
    # triglifi: 2 per intercolumnio, 3 su quello centrale (largo)
    pos = []
    for i in range(len(ys) - 1):
        k = 3 if i == 2 else 2
        for j in range(k):
            pos.append(ys[i] + (ys[i + 1] - ys[i]) * j / k)
    pos.append(ys[-1])
    pos[0] = -Y + P["l_triglifo"] / 2; pos[-1] = Y - P["l_triglifo"] / 2
    xf = xb if verso > 0 else xa
    for y in pos:
        lt = P["l_triglifo"]
        if lod == 0:
            for o in (-0.27, 0, 0.27):
                M.box("blu", xf - 0.0, y + o - 0.075, zf, xf + verso * 0.06 if verso > 0 else xf, y + o + 0.075, zf + P["h_fregio"] * 0.9) if verso > 0 else \
                    M.box("blu", xf - 0.06, y + o - 0.075, zf, xf, y + o + 0.075, zf + P["h_fregio"] * 0.9)
        M.box("blu", min(xf, xf + verso * 0.03), y - lt / 2, zf, max(xf, xf + verso * 0.03), y + lt / 2, zf + P["h_fregio"])
    zg = zf + P["h_fregio"]
    ag = P["aggetto_geison"]
    M.box("marmo", xa - ag, -Y - ag, zg, xb + ag, Y + ag, zg + P["h_geison"])
    zr = zg + P["h_geison"]
    Yg = Y + ag
    hp = Yg * math.tan(P["pendenza"])
    xt = xf
    M.faces("timpano", [(xt, -Y, zr), (xt, Y, zr), (xt, 0, zr + Y * math.tan(P["pendenza"]))], [(0, 1, 2) if verso > 0 else (2, 1, 0)])
    xg = xb + ag if verso > 0 else xa - ag
    for side in (-1, 1):
        h = P["h_geison"] * 0.8
        v = [(xg - verso * 0.7, side * Yg, zr), (xg, side * Yg, zr), (xg, 0, zr + hp), (xg - verso * 0.7, 0, zr + hp)]
        v += [(a, b, c + h) for (a, b, c) in v]
        M.faces("rosso", v, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    return zr, Yg, hp, (xa - ag, xb + ag)


def costruisci(P, lod):
    M = td.Mesh()
    L = sum(P["interassi"])
    W_sala, Lsala = P["sala_ovest"][1], P["sala_ovest"][0]
    dz = P["dislivello"]
    x_est = 0.0                                  # asse colonne est
    x_muro = x_est - P["profondita_est"]         # muro delle porte
    x_ovest = x_muro - Lsala                     # asse colonne ovest
    Wc = L + P["d_inf"] + 1.4                    # larghezza corpo centrale
    # piattaforme
    M.box("marmo", x_muro - 0.6, -Wc / 2, -0.6, x_est + 1.4, Wc / 2, 0.0)
    M.box("marmo", x_ovest - 1.4, -Wc / 2, -dz - 0.6, x_muro + 0.6, Wc / 2, -dz)
    # gradini ovest (tranne il passaggio centrale, che e' una rampa)
    z = -dz
    for i, a in enumerate(P["gradini_ovest"]):
        x0 = x_ovest - 1.4 - (i + 1) * P["pedata"]
        for (y0, y1) in ((-Wc / 2 - i * 0.6, -2.6), (2.6, Wc / 2 + i * 0.6)):
            M.box("marmo", x0, y0, z - a, x0 + P["pedata"] + 0.01, y1, z)
        z -= a
    M.box("marmo", x_ovest - 1.4 - 4 * P["pedata"], -2.6, z, x_ovest - 1.4, 2.6, -dz - 0.02)       # passaggio centrale in pendio
    x_s = x_ovest - 1.4 - 4 * P["pedata"]
    if P["rampa"]:
        rampa(M, [(x_s + dx, y, zz) for dx, y, zz in P["rampa"]], P["rampa_larghezza"])
    # portici
    zr_e, Yg_e, hp_e, (xa_e, xb_e) = portico_dorico(M, P, x_est, 0.0, P["h_est"], lod, +1)
    zr_o, Yg_o, hp_o, (xa_o, xb_o) = portico_dorico(M, P, x_ovest, -dz, P["h_ovest"], lod, -1)
    # muri laterali del corpo centrale
    t = 1.0
    for s in (-1, 1):
        M.box("marmo", x_ovest + 0.8, s * Wc / 2 - (t if s > 0 else 0), -dz, x_est - 0.8, s * Wc / 2 + (0 if s > 0 else t), zr_o - 0.3)
    # muro delle cinque porte
    tm = P["muro_porte"]
    hmuro = zr_e - 0.3
    larg = [P["porte"][2], P["porte"][1], P["porte"][0], P["porte"][1], P["porte"][2]]
    pil = (Wc - 2 * t - sum(w for w, h in larg)) / 6
    y = -Wc / 2 + t
    for i, (w, h) in enumerate(larg + [(0, 0)]):
        M.box("marmo", x_muro - tm / 2, y, -dz if i in (2, 3) else 0.0, x_muro + tm / 2, y + pil, hmuro)
        y += pil
        if w:
            zb = -dz if i == 2 else 0.0
            M.box("marmo", x_muro - tm / 2, y, zb + h, x_muro + tm / 2, y + w, hmuro)
            if i != 2:
                M.box("marmo", x_muro - tm / 2, y, -dz, x_muro + tm / 2, y + w, 0.0)    # gradino delle porte laterali
            y += w
    # colonne ioniche della sala ovest (3 per lato del passaggio)
    for s in (-1, 1):
        for k in range(3):
            xi = x_ovest + Lsala * (k + 1) / 4          # 4 campate uguali (~3,8 m), come in Kawerau 1906 e nelle colonne OSM
            ionica(M, xi, s * 2.95, -dz, P["ionico_d"][0], P["ionico_d"][1], P["ionico_h"], lod, P["ionico_scan"])
    # tetti a capanna: sala ovest (piu' bassa) e parte est
    def tetto(x0, x1, zr, Yg, hp):
        for side in (-1, 1):
            v = [(x0, side * Yg, zr + 0.33), (x1, side * Yg, zr + 0.33), (x1, 0, zr + hp + 0.33), (x0, 0, zr + hp + 0.33)]
            M.faces("tegole", v, [(0, 1, 2, 3) if side < 0 else (3, 2, 1, 0)])
            M.box("marmo", x0, min(side * Yg, side * (Yg - 0.6)), zr, x1, max(side * Yg, side * (Yg - 0.6)), zr + 0.33)
    tetto(xa_o, x_muro + tm / 2, zr_o, Yg_o, hp_o)
    tetto(x_muro - tm / 2, xb_e, zr_e, Yg_e, hp_e)
    # parete di testata dove il tetto est sporge sopra quello ovest
    M.faces("marmo", [(x_muro - tm / 2, -Yg_e, zr_e), (x_muro - tm / 2, Yg_e, zr_e), (x_muro - tm / 2, 0, zr_e + hp_e + 0.33)], [(2, 1, 0)])
    M.box("marmo", x_muro - tm / 2, -Yg_e, zr_o, x_muro + tm / 2, Yg_e, zr_e)
    # ali ovest: Pinacoteca (nord) e ala sud, con portico dorico in antis rivolto verso il passaggio
    Pa = dict(td.PARTENONE); Pa.update(h_echino=0.26, h_abaco=0.19, abaco=1.1, scanalature=20)
    # posizione delle ali dalle impronte OSM e da Kawerau 1906 rispetto all'esastilo ovest: la Pinacoteca sporge ~8 m
    # a ovest dell'esastilo, l'ala sud-ovest (accorciata per il santuario di Nike) solo ~5,6 m
    pinacoteca(M, P, Pa, x_ovest - 8.0, Wc / 2 + 0.5, -dz - 1.2, lod)
    ala_sud(M, P, Pa, x_ovest - 5.2, -(Wc / 2 + 0.5), -dz, lod)
    return M


def rampa(M, punti, larg, spessore=0.5, h_parapetto=0.9):
    """Strada in salita lungo una polilinea (x, y, z): piano, fianchi e parapetti; il terreno viene portato sotto."""
    P = np.array(punti, float); n = len(P)
    N = np.zeros((n, 2))
    for k in range(n):
        a = P[max(k - 1, 0), :2]; b = P[min(k + 1, n - 1), :2]
        d = (b - a) / np.linalg.norm(b - a); N[k] = (-d[1], d[0])
    h = larg / 2
    def striscia(mat, o0, o1, dz0, dz1):
        V = []; F = []
        for k in range(n):
            x, y, z = P[k]
            for o, dzz in ((o0, dz0), (o1, dz0), (o1, dz1), (o0, dz1)):
                V.append((x + N[k, 0] * o, y + N[k, 1] * o, z + dzz))
        for k in range(n - 1):
            a, b = 4 * k, 4 * (k + 1)
            F += [(a + 3, a + 2, b + 2, b + 3), (a, b, b + 1, a + 1), (a, a + 3, b + 3, b), (a + 1, b + 1, b + 2, a + 2)]
        F += [(0, 1, 2, 3), (4 * n - 1, 4 * n - 2, 4 * n - 3, 4 * n - 4)]
        M.faces(mat, V, F)
    striscia("marmo_scuro", -h, h, -spessore, 0.0)                 # piano stradale
    for s in (-1, 1):                                               # muri di sponda
        striscia("marmo", s * h, s * (h + 0.6), -spessore - 1.0, h_parapetto)


def ala_sud(M, P, Pa, xw0, y_front, zb, lod):
    """Ala sud-ovest: portico verso nord (anta, 3 colonne, pilastro isolato), sala chiusa a sud e aperta a ovest."""
    ia, d, H = P["interasse_sud"], P["d_sud"], P["h_sud"]
    pd, pw = P["pilastro_sud"]
    xp = xw0 + pw / 2                                   # pilastro NO, in linea col muro ovest della Pinacoteca
    xc = [xp + ia * (k + 1) for k in range(3)]          # colonne (3a, 2a, 1a da ovest)
    xa = xp + 4 * ia                                    # anta est
    te = P["muro_est_sud"]; Ls, ts = P["muro_sud"]
    xe = xa + te / 2
    yc = y_front - 0.75
    ys = y_front - P["prof_sud"]                        # faccia interna del muro sud
    M.box("marmo", xw0 - 0.4, ys - ts - 0.4, zb - 0.6, xe + 0.4, y_front + 0.4, zb)                 # krepidoma
    M.box("marmo_scuro", xe - te - 9.01, ys, zb, xe - te, yc - 0.6, zb + 0.02)
    M.box("marmo", xe - Ls, ys - ts, zb, xe, ys, zb + H + 1.6)                                      # muro sud
    M.box("marmo", xe - te, ys, zb, xe, y_front, zb + H + 1.6)                                      # muro est con anta
    M.box("marmo", xe - Ls, ys, zb, xe - Ls + 0.502, ys + 1.6, zb + H)                              # testata ovest
    M.box("marmo", xp - pw / 2, yc - pd / 2, zb, xp + pw / 2, yc + pd / 2, zb + H)                 # pilastro
    for x in xc:
        td.colonna(M, Pa, x, yc, zb, lod, (0, 0), d, d * 0.78, H, scala=0.6)
    # trabeazione: fronte nord (con triglifi) e lato ovest (senza triglifi, dalla testata alla 3a colonna)
    za = zb + H; yb = y_front - 0.2
    M.box("marmo", xw0, yb - 1.1, za, xe, yb, za + 0.72)
    M.box("rosso", xw0 - 0.02, yb - 0.02, za + 0.64, xe + 0.02, yb + 0.02, za + 0.72)
    M.box("marmo", xw0, yb - 1.1, za + 0.72, xe, yb, za + 1.6)
    n = 10
    for k in range(n + 1):
        xt = xw0 + 0.25 + k * (xe - xw0 - 0.5) / n
        M.box("blu", xt - 0.25, yb, za + 0.72, xt + 0.25, yb + 0.06, za + 1.58)
    M.box("marmo", xe - Ls, ys, za, xe - Ls + 0.9, yb - 1.1, za + 1.6)
    # cornice e tetto a capanna con colmo nord-sud sopra la 2a colonna, frontone a nord
    zc = za + 1.6; ag = 0.3
    x0, x1, y0, y1 = xw0 - ag, xe + ag, ys - ts - ag, yb + ag
    M.box("marmo", x0, y0, zc, x1, y1, zc + 0.38)
    zr = zc + 0.38; xm = xc[1]; hr = max(xm - x0, x1 - xm) * math.tan(math.radians(13))
    v = [(x0, y0, zr), (x0, y1, zr), (xm, y1, zr + hr), (xm, y0, zr + hr), (x1, y1, zr), (x1, y0, zr)]
    M.faces("tegole", v, [(0, 3, 2, 1), (5, 4, 2, 3)])
    M.faces("timpano", [(x0 + 0.3, y1 - 0.25, zr), (x1 - 0.3, y1 - 0.25, zr), (xm, y1 - 0.25, zr + hr - 0.1)], [(0, 1, 2)])
    M.faces("marmo", [(x0, y0, zr), (x1, y0, zr), (xm, y0, zr + hr)], [(2, 1, 0)])
    # scaletta per Nike: dal piano del Pyrgos scende diritta verso nord, a ovest del pilastro
    w, ng, ped, ztop = P["scaletta_nike"]
    xs0, xs1 = xp - pw / 2 - 0.3 - w, xp - pw / 2 - 0.3
    for k in range(ng):
        M.box("marmo", xs0, y_front + 0.4 + k * ped, ztop - 1.5, xs1, y_front + 0.4 + (k + 1) * ped, ztop - 0.2 * (k + 1))


def muro_con_aperture(M, mat, x0, x1, y0, y1, z0, z1, aperture):
    """Muro lungo x con aperture [(xa, xb, za, zb)] (coordinate assolute)."""
    x = x0
    for xa, xb, za, zb in sorted(aperture):
        M.box(mat, x, y0, z0, xa, y1, z1)
        if za > z0:
            M.box(mat, xa, y0, z0, xb, y1, za)
        M.box(mat, xa, y0, zb, xb, y1, z1)
        x = xb
    M.box(mat, x, y0, z0, x1, y1, z1)


def pinacoteca(M, P, Pa, xw0, y_front, zb, lod):
    """Pinacoteca: sala 10,75 x 8,95 con porta fuori asse e due finestre a sud, portico dorico in antis a sud."""
    Li, Wi = P["pinacoteca"]; t = P["muro_pin"]; H = P["h_muro_pin"]
    xi0 = xw0 + t; xi1 = xi0 + Li                      # facce interne ovest/est
    yi0 = y_front + P["portico_pin"]; yi1 = yi0 + Wi    # faccia interna sud / nord
    xe0, xe1, ye1 = xi0 - t, xi1 + t, yi1 + t
    M.box("marmo", xe0 - 0.4, y_front - 0.5, zb - 0.6, xe1 + 0.4, ye1 + 0.4, zb)              # euthynteria/stilobate
    M.box("marmo_scuro", xi0, yi0, zb, xi1, yi1, zb + 0.02)                                  # pavimento della sala
    pa, pb, ph = P["porta_pin"]; fa, fb = P["finestre_z"]
    ap = [(xi0 + pa, xi0 + pb, zb + 0.06, zb + ph)] + [(xi0 + a, xi0 + b, zb + fa, zb + fb) for a, b in P["finestre_pin"]]
    muro_con_aperture(M, "marmo", xe0, xe1, yi0 - t, yi0, zb, zb + H, ap)                    # muro sud
    M.box("marmo", xe0, yi1, zb, xe1, ye1, zb + H)                                           # nord
    M.box("marmo", xe0, yi0, zb, xi0, yi1, zb + H)                                           # ovest
    M.box("marmo", xi1, yi0, zb, xe1, yi1, zb + H)                                           # est
    M.box("marmo", xe0 + 0.05, yi0 + 0.05, zb + H - 0.2, xe1 - 0.05, yi1 - 0.05, zb + H - 0.19)  # soffitto
    # portico: ante alle estremita' e 3 colonne doriche
    ha = P["h_anta_pin"]
    for xa, xb in ((xe0, xe0 + 0.9), (xe1 - 0.9, xe1)):
        M.box("marmo", xa, y_front, zb, xb, yi0 - t, zb + ha)
    yc = y_front + 0.75
    for k in range(3):
        xk = xe0 + 0.9 + (k + 1) * (xe1 - xe0 - 1.8) / 4
        td.colonna(M, Pa, xk, yc, zb, lod, (0, 0), P["d_ali"], P["d_ali"] * 0.78, ha, scala=0.55)
    # trabeazione del portico fino alla quota dei muri, poi cornice continua e tetto a padiglione
    ya = y_front + 0.2
    M.box("marmo", xe0, ya, zb + ha, xe1, yi0 - t, zb + ha + 0.78)
    M.box("rosso", xe0 - 0.02, ya - 0.02, zb + ha + 0.70, xe1 + 0.02, ya + 0.5, zb + ha + 0.78)
    M.box("marmo", xe0, ya + 0.04, zb + ha + 0.78, xe1, yi0 - t, zb + H)
    n = 12; lt = 0.5
    for k in range(n + 1):
        xt = xe0 + lt / 2 + k * (xe1 - xe0 - lt) / n
        M.box("blu", xt - lt / 2, ya + 0.02, zb + ha + 0.78, xt + lt / 2, ya + 0.12, zb + H - 0.02)
    zc = zb + H; hc = P["h_cornice_pin"]
    Lg, Wg = P["gronda_pin"]
    x0, x1 = xe1 - Lg, xe1                       # gronda: a est si appoggia all'edificio centrale
    ym = (y_front + ye1) / 2; y0, y1 = ym - Wg / 2, ym + Wg / 2
    M.box("marmo", x0, y0, zc, x1, y1, zc + hc)
    zr = zc + hc; hr = (Wg / 2) * math.tan(P["pendenza_pin"])
    dx = Wg / 2                                  # falda ovest con la stessa pendenza
    v = [(x0, y0, zr), (x1, y0, zr), (x1, y1, zr), (x0, y1, zr), (x0 + dx, ym, zr + hr), (x1, ym, zr + hr)]
    M.faces("tegole", v, [(0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4)])
    M.faces("marmo", v, [(1, 2, 5)])            # testata est (nascosta dall'edificio centrale)


def crea(P, lod):
    M = costruisci(P, lod)
    coll = bpy.data.collections.new(f"{P['nome']}_LOD{lod}")
    bpy.context.scene.collection.children.link(coll)
    tris = 0
    for mat, (V, F) in M.parti.items():
        me = bpy.data.meshes.new(f"{P['nome']}_LOD{lod}_{mat}")
        me.from_pydata(V, [], F); me.validate(); me.update()
        me.materials.append(td.materiale(mat))
        ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob)
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
    return coll, tris


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
    ap.add_argument("--lod", type=int, nargs="*", default=[0, 1, 2]); ap.add_argument("--render", action="store_true")
    a = ap.parse_args(argv); os.makedirs(a.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    colls = {}
    for lod in a.lod:
        c, tris = crea(PROPILEI, lod); colls[lod] = c
        p = os.path.join(a.out, f"propilei_LOD{lod}.glb"); td.esporta(c, p)
        print(f"LOD{lod}: {tris} triangoli -> {p} ({os.path.getsize(p) / 1e6:.1f} MB)")
    if a.render and 0 in colls:
        td.render([colls[0]], os.path.join(a.out, "propilei_LOD0_ovest.png"), (-62, -26, 6), (-12, 0, 2), suolo_z=-12)
        td.render([colls[0]], os.path.join(a.out, "propilei_LOD0_est.png"), (22, 14, 5), (-6, 0, 5), suolo_z=-12)
        td.render([colls[0]], os.path.join(a.out, "propilei_LOD0_pinacoteca.png"), (-60, -30, 6), (-30, -4, 0), suolo_z=-12)
