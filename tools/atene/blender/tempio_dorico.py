"""Tempio dorico periptero parametrico (primo caso: Partenone, c. 330 a.C.).

Genera la stessa architettura a piu' livelli di dettaglio:
  LOD0 = master ad alta qualita' (scanalature, entasi, curvature, triglifi, mutuli e gocce, tegole)
  LOD1 = versione iPad vicina (scanalature semplificate, niente gocce/tegole singole)
  LOD2 = versione iPad lontana (prismi, blocchi)

Uso (Blender 4.x/5.x o modulo bpy):
  python3 tempio_dorico.py --out /percorso/cartella [--lod 0 1 2] [--render]

Le misure sono quelle note del Partenone (Penrose 1888, Dinsmoor). Sono PROVVISORIE:
vanno verificate sulle tavole di Penrose quando sono scaricate. Tutte in metri.
"""
import argparse, math, os, sys

import bpy

# ---------------------------------------------------------------- parametri
PARTENONE = dict(
    # misure da Penrose 1888 (piedi inglesi x 0,3048), estratte il 4/12/2026; "stima" = da verificare
    nome="Partenone",
    stilobate=(69.537, 30.889),      # lunghezza (x, est-ovest), larghezza (y)  [p. 11-12]
    alzate=(0.516, 0.516, 0.553), pedata=0.709,   # [p. 12, 17]
    colonne=(17, 8),                 # sui fianchi, sulla fronte
    interasse_angolo=(3.701, 3.685), # fianco, fronte (contrazione angolare) [Tav. IV, derivati]
    margine_asse=1.020,              # bordo stilobate -> asse colonna d'angolo [Tav. IV, derivato]
    h_colonna=10.430, d_inf=1.905, d_inf_angolo=1.947, d_sup=1.488,   # [p. 13, 15, 17]
    scanalature=20, prof_scan=0.045,
    entasi=0.0174, inclinazione=0.0695,          # entasi a 4,21 m [p. 40]; 1:150 [p. 37]
    h_echino=0.513, h_abaco=0.350, abaco=2.059, abaco_angolo=2.090,  # [p. 16]
    h_architrave=1.349, h_tenia=0.114, h_fregio=1.346, l_triglifo=0.843,  # [p. 17]
    h_geison=0.595, aggetto_geison=0.62,         # aggetto: stima da Tav. XVI
    pendenza_tetto=math.radians(13.50),          # 6:25
    curv_lungo=0.110, curv_corto=0.0695,         # [p. 30-32]
    # cella: esterno 59,05 x 21,741 sul gradino superiore; naos interno 29,915 x 19,205; muri 1,167
    cella=(51.0, 21.741), spessore_muro=1.167, gradini_cella=2, alzata_cella=0.345,
    pronao_asse=28.67, d_pronao=1.647, d_opistodomo=1.717, h_pronao=10.0, colonne_pronao=6,
    tramezzo_x=-8.6,
)

HEFESTEION = dict(PARTENONE)
HEFESTEION.update(
    # misure da Penrose cap. XI / Tav. XXXV e Stuart vol. 3 (estratte 4/12/2026); "stima" = da verificare
    nome="Hephaisteion",
    stilobate=(31.769, 13.719), alzate=(0.360, 0.357), pedata=0.45,
    colonne=(13, 6), interasse_angolo=(2.35, 2.35), margine_asse=0.64,   # angolo e margine: stime
    h_colonna=5.710, d_inf=1.001, d_inf_angolo=1.038, d_sup=0.79, prof_scan=0.024,  # d_sup stima
    entasi=0.007, inclinazione=5.71 / 150,
    h_echino=0.27, h_abaco=0.17, abaco=1.143, abaco_angolo=1.17,
    h_architrave=0.835, h_tenia=0.07, h_fregio=0.826, l_triglifo=0.52,
    h_geison=0.332, aggetto_geison=0.36, pendenza_tetto=math.radians(14.5),
    curv_lungo=0.032, curv_corto=0.019,
    cella=(19.0, 7.9), spessore_muro=0.75, gradini_cella=1, alzata_cella=0.20,  # cella: stima
    pronao_asse=10.6, d_pronao=0.95, d_opistodomo=0.95, colonne_pronao=2, tramezzo_x=-3.5,
)
TEMPLI = {"partenone": PARTENONE, "hephaisteion": HEFESTEION}

COLORI = {
    "marmo": (0.86, 0.82, 0.74, 1.0),
    "marmo_scuro": (0.74, 0.70, 0.62, 1.0),   # cella e soffitti, un po' in ombra
    "blu": (0.05, 0.09, 0.22, 1.0),           # triglifi, mutuli
    "rosso": (0.55, 0.12, 0.08, 1.0),         # tenia, regule, sima
    "timpano": (0.10, 0.22, 0.48, 1.0),
    "tegole": (0.80, 0.76, 0.68, 1.0),
    "bronzo": (0.55, 0.40, 0.18, 1.0),
}


class Mesh:
    """Accumula vertici e facce per materiale."""
    def __init__(self):
        self.parti = {}

    def _p(self, mat):
        return self.parti.setdefault(mat, ([], []))

    def faces(self, mat, verts, faces):
        V, F = self._p(mat)
        o = len(V)
        V.extend(verts)
        F.extend([tuple(i + o for i in f) for f in faces])

    def box(self, mat, x0, y0, z0, x1, y1, z1):
        # piccolo margine diverso per ogni blocco: evita facce complanari (macchie nere in Cycles)
        self._n = getattr(self, "_n", 0) + 1
        e = 0.0008 * (self._n % 7 + 1)
        x0, x1 = min(x0, x1) + e, max(x0, x1) - e
        y0, y1 = min(y0, y1) + e, max(y0, y1) - e
        z0, z1 = min(z0, z1), max(z0, z1) - e * 0.5
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.faces(mat, v, f)

    def box_c(self, mat, cx, cy, cz, sx, sy, sz):
        self.box(mat, cx - sx / 2, cy - sy / 2, cz, cx + sx / 2, cy + sy / 2, cz + sz)

    def rivoluzione(self, mat, cx, cy, profilo, n, raggio_fn=None, chiudi=True, lean=(0, 0), z0=0, H=1):
        """profilo = [(z, r)], raggio_fn(theta, r, z) per le scanalature."""
        V, F = [], []
        for (z, r) in profilo:
            for k in range(n):
                t = 2 * math.pi * k / n
                rr = raggio_fn(t, r, z) if raggio_fn else r
                f = (z - z0) / H
                V.append((cx + rr * math.cos(t) + lean[0] * f, cy + rr * math.sin(t) + lean[1] * f, z))
        R = len(profilo)
        for i in range(R - 1):
            for k in range(n):
                a = i * n + k; b = i * n + (k + 1) % n
                F.append((a, b, b + n, a + n))
        if chiudi:
            F.append(tuple(range(n - 1, -1, -1)))
            F.append(tuple((R - 1) * n + k for k in range(n)))
        self.faces(mat, V, F)


# ---------------------------------------------------------------- costruzione
def posizioni_colonne(P):
    L, W = P["stilobate"]
    e = P["margine_asse"]
    nl, nw = P["colonne"]
    def assi(lun, n):
        c = P["interasse_angolo"][0 if n == nl else 1]
        s = (lun - 2 * e - 2 * c) / (n - 3)
        xs = [-lun / 2 + e, -lun / 2 + e + c]
        for i in range(n - 4):
            xs.append(xs[-1] + s)
        xs += [lun / 2 - e - c, lun / 2 - e]
        return xs
    xs, ys = assi(L, nl), assi(W, nw)
    pos = set()
    for x in xs:
        pos.add((round(x, 4), round(ys[0], 4))); pos.add((round(x, 4), round(ys[-1], 4)))
    for y in ys:
        pos.add((round(xs[0], 4), round(y, 4))); pos.add((round(xs[-1], 4), round(y, 4)))
    return sorted(pos), xs, ys


def colonna(M, P, x, y, z0, lod, lean, d_inf=None, d_sup=None, H=None, scala=1.0, abaco=None):
    d_inf = d_inf or P["d_inf"]; d_sup = d_sup or P["d_sup"]; H = H or P["h_colonna"]
    h_cap = (P["h_echino"] + P["h_abaco"]) * scala
    h_fusto = H - h_cap
    R0, R1 = d_inf / 2, d_sup / 2
    anelli = {0: 28, 1: 8, 2: 3}[lod]
    prof = []
    for i in range(anelli + 1):
        t = i / anelli
        r = R0 + (R1 - R0) * t + P["entasi"] * math.sin(math.pi * min(1, t / 0.9)) * (lod < 2)
        prof.append((z0 + h_fusto * t, r))
    nf = P["scanalature"]
    if lod == 0:
        n = nf * 8
        def rf(th, r, z):
            fr = (th / (2 * math.pi) * nf) % 1.0
            return r - P["prof_scan"] * (r / R0) * math.sin(math.pi * fr) ** 0.8
    elif lod == 1:
        n = nf * 2
        def rf(th, r, z):
            fr = (th / (2 * math.pi) * nf) % 1.0
            return r - 0.6 * P["prof_scan"] * (r / R0) * (fr > 0.25 and fr < 0.75)
    else:
        n, rf = 10, None
    M.rivoluzione("marmo", x, y, prof, n, rf, lean=lean, z0=z0, H=H)
    # capitello: anuli + echino + abaco
    zc = z0 + h_fusto
    lx, ly = lean
    cx, cy = x + lx * h_fusto / H, y + ly * h_fusto / H
    he = P["h_echino"] * scala
    rA = (abaco or P["abaco"]) / 2 * 0.96 * scala
    ne = {0: 64, 1: 20, 2: 8}[lod]
    if lod == 0:
        ech = [(zc, R1 * 0.98), (zc + 0.03, R1 * 1.0), (zc + 0.04, R1 * 0.99), (zc + 0.07, R1 * 1.01), (zc + 0.08, R1 * 1.0)]
        for i in range(1, 9):
            t = i / 8
            ech.append((zc + 0.08 + (he - 0.08) * t, R1 + (rA - R1) * (0.35 * t + 0.65 * t ** 0.5)))
    else:
        ech = [(zc, R1), (zc + he * 0.5, R1 + (rA - R1) * 0.7), (zc + he, rA)]
    M.rivoluzione("marmo", cx, cy, ech, ne)
    a = (abaco or P["abaco"]) * scala; ha = P["h_abaco"] * scala
    M.box_c("marmo", cx, cy, zc + he, a, a, ha)
    return zc + he + ha


def costruisci(P, lod):
    M = Mesh()
    L, W = P["stilobate"]
    alz, ped = P["alzate"], P["pedata"]
    g = len(alz)
    # crepidoma
    z = 0.0
    for i in range(g):
        k = g - 1 - i
        M.box("marmo", -L / 2 - k * ped, -W / 2 - k * ped, z, L / 2 + k * ped, W / 2 + k * ped, z + alz[i])
        z += alz[i]
    zs = z
    pos, xs, ys = posizioni_colonne(P)
    inc = P["inclinazione"]
    ztop = zs
    for (x, y) in pos:
        lx = -inc * (1 if x > 0 else -1) if abs(abs(x) - abs(xs[0])) < 0.01 else 0
        ly = -inc * (1 if y > 0 else -1) if abs(abs(y) - abs(ys[0])) < 0.01 else 0
        angolo = lx != 0 and ly != 0
        ztop = colonna(M, P, x, y, zs, lod, (lx, ly), d_inf=P["d_inf_angolo"] if angolo else None,
                       d_sup=P["d_sup"] * P["d_inf_angolo"] / P["d_inf"] if angolo else None,
                       abaco=P["abaco_angolo"] if angolo else None)
    # trabeazione: telaio rettangolare attorno al peristilio
    ex, ey = abs(xs[0]), abs(ys[0])
    fo = P["abaco"] / 2 - 0.08     # faccia esterna dell'architrave dall'asse
    fi = 0.95                       # faccia interna
    def telaio(mat, out, inn, z0, z1):
        X0, Y0, X1, Y1 = ex + out, ey + out, ex - inn, ey - inn
        M.box(mat, -X0, -Y0, z0, X0, -Y1, z1); M.box(mat, -X0, Y1, z0, X0, Y0, z1)
        M.box(mat, -X0, -Y1, z0, -X1, Y1, z1); M.box(mat, X1, -Y1, z0, X0, Y1, z1)
    za = ztop
    telaio("marmo", fo, fi, za, za + P["h_architrave"] - P["h_tenia"])
    zt = za + P["h_architrave"] - P["h_tenia"]
    telaio("rosso", fo + 0.04, fi, zt, zt + P["h_tenia"])
    zf = za + P["h_architrave"]
    ff = fo - 0.03
    telaio("marmo", ff, fi, zf, zf + P["h_fregio"])
    # triglifi
    if True:
        lt = P["l_triglifo"]; hf = P["h_fregio"]
        lati = [((-ex - ff, -ey - ff), (ex + ff, -ey - ff), (0, -1)), ((-ex - ff, ey + ff), (ex + ff, ey + ff), (0, 1)),
                ((-ex - ff, -ey - ff), (-ex - ff, ey + ff), (-1, 0)), ((ex + ff, -ey - ff), (ex + ff, ey + ff), (1, 0))]
        for (a, b, nrm) in lati:
            lung = math.dist(a, b)
            ntr = 2 * (P["colonne"][0] - 1) + 1 if nrm[1] != 0 else 2 * (P["colonne"][1] - 1) + 1
            for i in range(ntr):
                t = (lt / 2 + i * (lung - lt) / (ntr - 1)) / lung
                cx, cy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                tang = (abs(b[0] - a[0]) > 0.1)
                def pezzo(mat, off, w, sporg, z0, z1):
                    if tang:
                        M.box(mat, cx + off - w / 2, cy - (sporg if nrm[1] < 0 else 0), z0, cx + off + w / 2, cy + (sporg if nrm[1] > 0 else 0), z1)
                    else:
                        M.box(mat, cx - (sporg if nrm[0] < 0 else 0), cy + off - w / 2, z0, cx + (sporg if nrm[0] > 0 else 0), cy + off + w / 2, z1)
                if lod == 0:
                    pezzo("blu", 0, lt, 0.02, zf, zf + hf * 0.9)
                    for off in (-0.33 * lt / 0.845, 0, 0.33 * lt / 0.845):
                        pezzo("blu", off, 0.18 * lt / 0.845, 0.06, zf, zf + hf * 0.9)
                    pezzo("blu", 0, lt, 0.07, zf + hf * 0.9, zf + hf)
                    # regula con gocce sotto la tenia
                    q = lt / 0.845
                    pezzo("rosso", 0, lt, 0.05 * q, zt - 0.06 * q, zt)
                    for j in range(6):
                        off = -lt / 2 + lt * (j + 0.5) / 6
                        pezzo("marmo", off, 0.07 * q, 0.04 * q, zt - 0.12 * q, zt - 0.06 * q)
                else:
                    pezzo("blu", 0, lt, 0.05, zf, zf + hf)
    # geison orizzontale
    zg = zf + P["h_fregio"]
    ag = P["aggetto_geison"]
    telaio("marmo", ff + ag, fi, zg, zg + P["h_geison"])
    if lod == 0:  # mutuli blu sotto il soffitto del geison, con 3x6 gocce
        for (X, Y, dx, dy, n) in [(None, -1, 1, 0, 2 * (P["colonne"][0] - 1)), (None, 1, 1, 0, 2 * (P["colonne"][0] - 1)),
                                  (-1, None, 0, 1, 2 * (P["colonne"][1] - 1)), (1, None, 0, 1, 2 * (P["colonne"][1] - 1))]:
            lung = 2 * (ex if dx else ey)
            for i in range(n + 1):
                s = -lung / 2 + i * lung / n
                for j in range(3):
                    d = ff + 0.12 + j * (ag - 0.2) / 2.5
                    kk = P["l_triglifo"] / 0.843
                    for k in range(6):
                        o = s + kk * (-0.36 + k * 0.144)
                        gx = o if dx else X * (ex + d)
                        gy = Y * (ey + d) if dx else o
                        M.box_c("marmo", gx, gy, zg - 0.05 * kk, 0.07 * kk, 0.07 * kk, 0.05 * kk)
                cxm = s if dx else X * (ex + ff + ag / 2)
                cym = Y * (ey + ff + ag / 2) if dx else s
                M.box_c("blu", cxm, cym, zg, (0.84 * kk if dx else ag - 0.1), (ag - 0.1 if dx else 0.84 * kk), 0.03)
    zr = zg + P["h_geison"]
    # frontoni e tetto
    Xg, Yg = ex + ff + ag, ey + ff + ag
    pend = math.tan(P["pendenza_tetto"])
    hcol = Yg * pend
    for s in (-1, 1):
        xt = s * (ex + ff)
        # timpano arretrato al piano del fregio
        v = [(xt, -ey - ff, zr), (xt, ey + ff, zr), (xt, 0, zr + (ey + ff) * pend)]
        M.faces("timpano", v, [(0, 1, 2) if s > 0 else (2, 1, 0)])
        # geison obliquo
        for side in (-1, 1):
            a0 = (s * Xg, side * Yg, zr); a1 = (s * Xg, 0, zr + hcol)
            h = P["h_geison"] * 0.8
            v = [(a0[0] - s * 0.8, a0[1], a0[2]), (a0[0], a0[1], a0[2]), (a1[0], 0, a1[2]), (a1[0] - s * 0.8, 0, a1[2]),
                 (a0[0] - s * 0.8, a0[1], a0[2] + h), (a0[0], a0[1], a0[2] + h), (a1[0], 0, a1[2] + h), (a1[0] - s * 0.8, 0, a1[2] + h)]
            f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
            M.faces("rosso", v, f)
    # falde del tetto
    hr = P["h_geison"] * 0.8
    for side in (-1, 1):  # sima sui fianchi: chiude la gronda tra geison e tetto
        M.box("marmo", -Xg, min(side * Yg, side * (Yg - 0.8)), zr, Xg, max(side * Yg, side * (Yg - 0.8)), zr + hr - 0.12)
        M.box("rosso", -Xg, min(side * Yg, side * (Yg - 0.8)), zr + hr - 0.12, Xg, max(side * Yg, side * (Yg - 0.8)), zr + hr)
    for side in (-1, 1):
        v = [(-Xg, side * Yg, zr + hr), (Xg, side * Yg, zr + hr), (Xg, 0, zr + hcol + hr), (-Xg, 0, zr + hcol + hr)]
        M.faces("tegole", v, [(0, 1, 2, 3) if side < 0 else (3, 2, 1, 0)])
        if lod == 0:  # coppi
            nt = int(2 * Xg / 0.72)
            for i in range(nt + 1):
                x = -Xg + i * 2 * Xg / nt
                for (w, hh) in [(0.16, 0.12)]:
                    v = [(x - w / 2, side * Yg, zr + hr), (x + w / 2, side * Yg, zr + hr), (x, side * Yg, zr + hr + hh),
                         (x - w / 2, 0, zr + hcol + hr), (x + w / 2, 0, zr + hcol + hr), (x, 0, zr + hcol + hr + hh)]
                    M.faces("tegole", v, [(0, 2, 5, 3), (2, 1, 4, 5)])
                # antefissa
                M.box_c("marmo", x, side * (Yg + 0.02), zr + hr, 0.12, 0.04, 0.35)
    # acroteri
    if lod < 2:
        for s in (-1, 1):
            ka = P["l_triglifo"] / 0.843
            M.box_c("bronzo", s * Xg, 0, zr + hcol + hr, 0.12, 1.0 * ka, 1.5 * ka)
            for side in (-1, 1):
                M.box_c("marmo", s * Xg, side * (Yg - 0.4 * ka), zr + hr, 0.12, 0.6 * ka, 0.9 * ka)
    # soffitto del peristilio (cassettonato semplice)
    M.box("marmo_scuro", -ex + fi, -ey + fi, za - 0.01, ex - fi, ey - fi, za)
    # cella
    zc0 = zs
    for i in range(P["gradini_cella"]):
        cl, cw = P["cella"]
        M.box("marmo", -cl / 2 - 3.5, -cw / 2 - 0.6 + i * 0.3, zc0, cl / 2 + 3.5, cw / 2 + 0.6 - i * 0.3, zc0 + P["alzata_cella"])
        zc0 += P["alzata_cella"]
    cl, cw = P["cella"]; t = P["spessore_muro"]
    hm = za - zc0
    M.box("marmo_scuro", -cl / 2, -cw / 2, zc0, cl / 2, -cw / 2 + t, za)
    M.box("marmo_scuro", -cl / 2, cw / 2 - t, zc0, cl / 2, cw / 2, za)
    for s in (-1, 1):  # muri di testata con porta, arretrati dietro il pronao
        xm = s * (cl / 2 - 3.0)
        porta = 4.9
        M.box("marmo_scuro", xm - t / 2, -cw / 2, zc0, xm + t / 2, -porta / 2, za)
        M.box("marmo_scuro", xm - t / 2, porta / 2, zc0, xm + t / 2, cw / 2, za)
        M.box("marmo_scuro", xm - t / 2, -porta / 2, zc0 + 9.8, xm + t / 2, porta / 2, za)
        M.box("bronzo", xm - 0.1, -porta / 2, zc0, xm + 0.1, porta / 2, zc0 + 9.8)
        # pronao/opistodomo esastilo
        xp = s * P["pronao_asse"]
        n = P["colonne_pronao"]
        for i in range(n):
            y = -cw / 2 + 0.9 + i * (cw - 1.8) / (n - 1)
            dp = P["d_pronao"] if s > 0 else P["d_opistodomo"]
            colonna(M, P, xp, y, zc0, lod, (0, 0), dp, dp * 0.78, za - zc0, scala=0.85)
        M.box("marmo", min(xp, s * cl / 2) - (0.9 if s > 0 else 0), -cw / 2, za - 1.2, max(xp, s * cl / 2) + (0.9 if s < 0 else 0), cw / 2, za)
    M.box("marmo_scuro", P["tramezzo_x"] - t / 2, -cw / 2, zc0, P["tramezzo_x"] + t / 2, cw / 2, za)
    return M, (L, W)


def curvatura(P, verts):
    L, W = P["stilobate"]
    out = []
    for (x, y, z) in verts:
        u = max(0.0, 1 - (2 * x / L) ** 2); v = max(0.0, 1 - (2 * y / W) ** 2)
        out.append((x, y, z + P["curv_lungo"] * u + P["curv_corto"] * v))
    return out


def materiale(nome):
    m = bpy.data.materials.get(nome) or bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = COLORI[nome]
    b.inputs["Roughness"].default_value = 0.55 if nome != "bronzo" else 0.35
    if nome == "bronzo":
        b.inputs["Metallic"].default_value = 0.9
    return m


def crea_oggetti(P, lod):
    M, _ = costruisci(P, lod)
    coll = bpy.data.collections.new(f"{P['nome']}_LOD{lod}")
    bpy.context.scene.collection.children.link(coll)
    tris = 0
    for mat, (V, F) in M.parti.items():
        V = curvatura(P, V)
        me = bpy.data.meshes.new(f"{P['nome']}_LOD{lod}_{mat}")
        me.from_pydata(V, [], F)
        me.validate(); me.update()
        me.materials.append(materiale(mat))
        ob = bpy.data.objects.new(me.name, me)
        coll.objects.link(ob)
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
    return coll, tris


def esporta(coll, path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in coll.objects:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format="GLB", export_yup=True)


def render(coll_list, path, cam_loc, target, res=(1600, 900), suolo_z=-0.01):
    sc = bpy.context.scene
    for c in bpy.data.collections:
        c.hide_render = c not in coll_list
    cam = bpy.data.objects.get("Cam") or bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    cam.data.lens = 28
    cam.location = cam_loc
    import mathutils
    d = mathutils.Vector(target) - mathutils.Vector(cam_loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    if not bpy.data.objects.get("Sole"):
        sun = bpy.data.objects.new("Sole", bpy.data.lights.new("Sole", "SUN"))
        sun.data.energy = 4.5; sun.data.angle = math.radians(1.5)
        sun.rotation_euler = (math.radians(50), 0, math.radians(140))
        sc.collection.objects.link(sun)
        w = bpy.data.worlds.new("Cielo"); sc.world = w; w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.70, 0.95, 1)
        w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
        me = bpy.data.meshes.new("Suolo")
        me.from_pydata([(-200, -200, suolo_z), (200, -200, suolo_z), (200, 200, suolo_z), (-200, 200, suolo_z)], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new("roccia"); m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.45, 0.40, 0.33, 1)
        me.materials.append(m)
        ob = bpy.data.objects.new("Suolo", me); sc.collection.objects.link(ob)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--lod", type=int, nargs="*", default=[0, 1, 2])
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--tempio", default="partenone", choices=list(TEMPLI))
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    colls = {}
    for lod in a.lod:
        T = TEMPLI[a.tempio]
        c, tris = crea_oggetti(T, lod)
        colls[lod] = c
        p = os.path.join(a.out, f"{a.tempio}_LOD{lod}.glb")
        esporta(c, p)
        print(f"LOD{lod}: {tris} triangoli -> {p} ({os.path.getsize(p) / 1e6:.1f} MB)")
    if a.render:
        for lod, c in colls.items():
            k = TEMPLI[a.tempio]["stilobate"][0] / 69.537
            render([c], os.path.join(a.out, f"{a.tempio}_LOD{lod}_nordovest.png"), (-58 * k, -38 * k, 9 * k + 1.6 * (1 - k)), (0, 0, 9 * k))
            if lod == 0:
                render([c], os.path.join(a.out, f"{a.tempio}_LOD0_dettaglio.png"), (-37.5 * k, -19.5 * k, 4.5 * k), (-33 * k, -14 * k, 11.5 * k))
