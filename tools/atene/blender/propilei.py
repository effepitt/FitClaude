"""Propilei di Mnesicle (437-432 a.C.), parametrici, master + LOD per iPad.

Misure da Bohn 1882 (gia' in metri, p. 17-22), estratte il 4/12/2026. Le ali (Pinacoteca a nord-ovest,
ala sud-ovest) e la rampa sono semplificate e in parte stimate: da verificare sui DWG del CSA Propylaea Project.

Sistema locale: x verso est (interno dell'Acropoli), y verso nord, z = stilobate del portico est.
Uso: python3 propilei.py --out CARTELLA [--lod 0 1 2] [--render]
"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import tempio_dorico as td

PROPILEI = dict(
    nome="Propilei",
    # portici dorici esastili est e ovest
    interassi=(3.385, 3.628, 5.440, 3.628, 3.385),
    d_inf=1.558, d_sup=1.216, h_est=8.570, h_ovest=8.810,
    inclinazione=8.57 / 114, entasi=0.019,
    h_echino=0.40, h_abaco=0.291, abaco=1.66,
    h_architrave=1.150, h_tenia=0.10, h_fregio=1.164, l_triglifo=0.709, h_geison=0.413, aggetto_geison=0.50,
    pendenza=math.radians(13.3),
    # corpo centrale
    muro_porte=1.275, porte=((4.185, 7.378), (3.00, 5.40), (1.50, 3.30)),  # centrale, intermedie, laterali (stima)
    profondita_est=5.6,                     # dal colonnato est al muro delle porte (stima)
    sala_ovest=(15.243, 18.128), dislivello=1.765,
    ionico_d=(1.035, 0.881), ionico_h=10.290, ionico_scan=24,
    gradini_ovest=(0.325, 0.297, 0.297, 0.297), pedata=0.60,
    # ali (stime)
    pinacoteca=(10.76, 8.97), ala_sud=(5.2, 8.0), d_ali=1.03, h_ali=5.85,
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
    M.box("marmo", x_ovest - 1.4 - 4 * P["pedata"] - 12, -2.6, z, x_ovest - 1.4, 2.6, -dz - 0.02)   # rampa (semplificata piana)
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
            xi = x_ovest + 2.6 + k * (Lsala - 4.0) / 2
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
    for s, (lw, ld) in ((1, P["pinacoteca"]), (-1, P["ala_sud"])):
        y0 = s * (Wc / 2 + 0.5)
        y1 = y0 + s * ld
        xw0, xw1 = x_ovest - 1.4 - lw * 0.15, x_ovest - 1.4 + lw * 0.85
        zb = -dz - 1.2
        M.box("marmo", min(xw0, xw1) - 0.6, min(y0, y1) - 0.6, zb - 0.6, max(xw0, xw1) + 0.6, max(y0, y1) + 0.6, zb)
        yp = y0 + s * 3.0                                 # linea del portico
        for k in range(3):
            xk = xw0 + 1.6 + k * (lw - 3.2) / 2 if s > 0 else xw0 + 1.6 + k * 1.2
            if s < 0 and k == 2:
                continue
            td.colonna(M, Pa, xk, yp, zb, lod, (0, 0), P["d_ali"], P["d_ali"] * 0.78, P["h_ali"], scala=0.55)
        ht = zb + P["h_ali"] + 1.6
        # cella dell'ala
        ya, yb = sorted((yp + s * 1.2, y1))
        M.box("marmo_scuro", xw0, ya, zb, xw1, yb, ht)
        # trabeazione e tetto a falda unica (semplificati)
        yc0, yc1 = sorted((yp - s * 0.7, y1))
        M.box("marmo", xw0 - 0.3, yc0, zb + P["h_ali"], xw1 + 0.3, yc1, ht)
        M.box("blu", xw0 - 0.3, min(yp - s * 0.7, yp - s * 0.75), zb + P["h_ali"] + 0.7, xw1 + 0.3, max(yp - s * 0.7, yp - s * 0.75), zb + P["h_ali"] + 1.3)
        v = [(xw0 - 0.5, yp - s * 0.9, ht), (xw1 + 0.5, yp - s * 0.9, ht), (xw1 + 0.5, y1, ht + 1.0), (xw0 - 0.5, y1, ht + 1.0)]
        M.faces("tegole", v, [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)])
    return M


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
