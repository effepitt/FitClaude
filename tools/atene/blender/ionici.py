"""Eretteo e tempio di Atena Nike, parametrici (master + LOD per iPad).

Misure (estratte il 4/12/2026, vedi dati/misure sul Mac):
  Eretteo: Paton & Stevens 1927 (usate solo come misure; tavole protette in UE fino al 2033).
  Nike: Bohn 1882 Taf. X e XX, quasi tutto letto in scala (stima).
Sistema locale: x = asse verso est, y = nord, z = 0 al gradino piu' basso del portico est (Eretteo)
o al piano del bastione (Nike).
Uso: python3 ionici.py --out CARTELLA [--monumento eretteo nike] [--lod 0 1 2] [--render]
"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import tempio_dorico as td
from propilei import ionica

ERETTEO = dict(
    corpo=(24.078, 13.004), gradini=3, alzata=0.244, pedata=0.321,
    muro_trasversale=7.318, spessore=0.60,
    salto=3.01, suolo_nord=-3.24,
    est=dict(n=6, interasse=2.114, d=(0.692, 0.589), h=6.586),
    trab_est=dict(architrave=0.63, fregio=0.617, cornice=0.45), pendenza=math.radians(14.0),
    nord=dict(nf=4, interasse=3.135, lato=2.94, d=(0.827, 0.68), h=7.635, alzata=0.322, pedata=0.50),
    trab_nord=dict(architrave=0.72, fregio=0.683, cornice=0.52),
    porta_nord=(4.882, 2.427),
    cariatidi=dict(n_fronte=4, interasse=1.70, lato=1.64, h=2.374, podio=1.772),
    trab_car=dict(architrave=0.442, cornice=0.448),
    ovest=dict(n=4, h=5.613, base=0.793),
)

NIKE = dict(
    gradino=(9.560, 6.796), stilobate=(8.3, 5.6), gradini=3,
    n=4, interasse=1.51, d=(0.53, 0.45), h=3.99,
    trab=dict(architrave=0.50, fregio=0.44, cornice=0.44), frontone=0.72,
    cella=(4.15, 3.80),
    bastione=dict(nord=9.2, ovest=10.8, sud=9.8, h=8.2, parapetto=0.5, h_parapetto=1.0),
)


def trabeazione_ionica(M, x0, y0, x1, y1, z, arch, fregio, cornice, lod, fasce=3, colore_fregio="marmo"):
    """Architrave a fasce, fregio continuo, cornice (con dentelli in LOD0 se fregio==0)."""
    h = arch / fasce
    for i in range(fasce):
        o = 0.015 * i
        M.box("marmo", x0 - o, y0 - o, z + i * h, x1 + o, y1 + o, z + (i + 1) * h)
    z += arch
    if fregio:
        M.box(colore_fregio, x0 + 0.01, y0 + 0.01, z, x1 - 0.01, y1 - 0.01, z + fregio)
        z += fregio
    elif lod == 0:  # dentelli (loggia delle Cariatidi)
        M.box("marmo", x0 + 0.05, y0 + 0.05, z, x1 - 0.05, y1 - 0.05, z + cornice * 0.4)
        step = 0.16
        for side in range(4):
            if side < 2:
                yy = y0 if side == 0 else y1
                n = int((x1 - x0) / step)
                for k in range(n):
                    xx = x0 + (k + 0.5) * step
                    M.box_c("marmo", xx, yy, z, 0.09, 0.12, cornice * 0.4)
            else:
                xx = x0 if side == 2 else x1
                n = int((y1 - y0) / step)
                for k in range(n):
                    yy = y0 + (k + 0.5) * step
                    M.box_c("marmo", xx, yy, z, 0.12, 0.09, cornice * 0.4)
        z += cornice * 0.4
        cornice *= 0.6
    M.box("marmo", x0 - 0.25, y0 - 0.25, z, x1 + 0.25, y1 + 0.25, z + cornice * 0.75)
    M.box("rosso", x0 - 0.28, y0 - 0.28, z + cornice * 0.75, x1 + 0.28, y1 + 0.28, z + cornice)
    return z + cornice


def tetto_capanna(M, x0, x1, ywid, z, pend, asse="x", timpano_dentro=0.25):
    """Tetto a due falde con colmo lungo l'asse dato e frontoni alle due testate."""
    hp = ywid / 2 * math.tan(pend)
    if asse == "x":
        y0, y1 = -ywid / 2, ywid / 2
        for side in (-1, 1):
            v = [(x0, side * ywid / 2, z), (x1, side * ywid / 2, z), (x1, 0, z + hp), (x0, 0, z + hp)]
            M.faces("tegole", v, [(0, 1, 2, 3) if side < 0 else (3, 2, 1, 0)])
        for xx, s in ((x0, -1), (x1, 1)):
            M.faces("timpano", [(xx - s * timpano_dentro, y0 + 0.2, z), (xx - s * timpano_dentro, y1 - 0.2, z), (xx - s * timpano_dentro, 0, z + hp - 0.15)],
                    [(0, 1, 2) if s > 0 else (2, 1, 0)])
            for side in (-1, 1):
                v = [(xx - s * 0.5, side * ywid / 2, z), (xx, side * ywid / 2, z), (xx, 0, z + hp), (xx - s * 0.5, 0, z + hp)]
                v += [(a, b, c + 0.3) for (a, b, c) in v]
                M.faces("rosso", v, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    return hp


def cariatide(M, x, y, z0, h, lod):
    """Figura stilizzata: plinto, veste a pieghe (fusto rastremato scanalato), busto, testa, polos e capitello."""
    hl = h * 0.06
    M.box_c("marmo", x, y, z0, 0.62, 0.62, hl)
    z = z0 + hl
    hv = h * 0.52
    nf = 16
    n = {0: 96, 1: 24, 2: 8}[lod]
    def rf(th, r, zz):
        return r * (1 - 0.06 * (math.sin(th * nf) > 0)) if lod < 2 else r
    prof = [(z, 0.30), (z + hv * 0.5, 0.25), (z + hv, 0.23)]
    M.rivoluzione("marmo", x, y, prof, n, rf)
    z += hv
    hb = h * 0.18
    M.rivoluzione("marmo", x, y, [(z, 0.23), (z + hb * 0.6, 0.26), (z + hb, 0.18)], 24 if lod < 2 else 8)
    z += hb
    M.rivoluzione("marmo", x, y, [(z, 0.07), (z + 0.05, 0.08), (z + 0.12, 0.11), (z + 0.24, 0.10), (z + 0.30, 0.06)], 20 if lod < 2 else 6)
    z += 0.30
    hc = h - (z - z0)
    M.rivoluzione("marmo", x, y, [(z, 0.12), (z + hc * 0.5, 0.20), (z + hc * 0.7, 0.22)], 24 if lod < 2 else 8)
    M.box_c("marmo", x, y, z + hc * 0.7, 0.55, 0.55, hc * 0.3)
    return z0 + h


def eretteo(P, lod):
    M = td.Mesh()
    L, W = P["corpo"]
    g, a, p = P["gradini"], P["alzata"], P["pedata"]
    zn = P["suolo_nord"]
    # crepidoma est (solo sul lato est e sud, dove il suolo e' alto)
    xm0 = L / 2 - P["muro_trasversale"] - 2.0
    for i in range(g):
        M.box("marmo", xm0, -W / 2 + i * p, i * a, L / 2 - i * p, W / 2 - i * p, (i + 1) * a)
    zs = g * a
    Ls, Ws = L - 2 * g * p, W - 2 * g * p
    xe = Ls / 2 - 0.55                              # asse colonne est
    t = P["spessore"]
    xw = -Ls / 2                                    # faccia esterna muro ovest
    xc_est = xe - 2.3                               # muro est della cella (con porta)
    # zoccolo: la parte ovest e nord scende al suolo basso
    M.box("marmo", xw, -Ws / 2, zn, Ls / 2, Ws / 2, zs)
    # colonnato est
    E = P["est"]
    span = (E["n"] - 1) * E["interasse"]
    ytop = zs
    for i in range(E["n"]):
        y = -span / 2 + i * E["interasse"]
        ytop = ionica(M, xe, y, zs, E["d"][0], E["d"][1], E["h"], lod)
    zt = ytop
    # muri della cella
    hmuro = zt - zn
    M.box("marmo", xw, -Ws / 2, zs, xc_est, -Ws / 2 + t, zt)                    # sud (alto)
    M.box("marmo", xw, Ws / 2 - t, zn, xc_est, Ws / 2, zt)                      # nord (dal suolo basso)
    M.box("marmo", xw, -Ws / 2, zn, xw + t, Ws / 2, zt)                         # ovest
    # muro est con porta e due finestre
    for (y0, y1, z0, z1) in ((-Ws / 2, -1.2, zs, zt), (1.2, Ws / 2, zs, zt), (-1.2, 1.2, zs + 4.9, zt)):
        M.box("marmo", xc_est - t / 2, y0, z0, xc_est + t / 2, y1, z1)
    M.box("bronzo", xc_est - 0.05, -1.2, zs, xc_est + 0.05, 1.2, zs + 4.9)
    xm = Ls / 2 - P["muro_trasversale"]
    M.box("marmo_scuro", xm - t / 2, -Ws / 2, zn, xm + t / 2, Ws / 2, zt)
    # ante del portico est
    for s in (-1, 1):
        M.box("marmo", xc_est, s * Ws / 2 - (0.6 if s > 0 else 0), zs, xe - 0.4, s * Ws / 2 + (0 if s > 0 else 0.6), zt)
    T = P["trab_est"]
    ztop = trabeazione_ionica(M, xw, -Ws / 2, xe + 0.42, Ws / 2, zt, T["architrave"], T["fregio"], T["cornice"], lod, colore_fregio="timpano")
    tetto_capanna(M, xw - 0.25, xe + 0.67, Ws + 0.5, ztop, P["pendenza"])
    # semicolonne del muro ovest
    O = P["ovest"]
    zb = zn + O["base"] + 2.6
    for i in range(O["n"]):
        y = -Ws / 2 + 1.6 + i * (Ws - 3.2) / (O["n"] - 1)
        ionica(M, xw - 0.05, y, zb, 0.62, 0.53, min(O["h"], zt - zb), lod)
    # portico nord
    N = P["nord"]
    zsn = zs - P["salto"]
    span_n = (N["nf"] - 1) * N["interasse"]
    xn = xw + 2.0                                     # centro del portico (sporge a ovest)
    yb = Ws / 2
    ycol = yb + 2 * N["lato"]
    for i in range(3):
        M.box("marmo", xn - span_n / 2 - 1.5 - (2 - i) * N["pedata"], yb, zn + i * N["alzata"],
              xn + span_n / 2 + 1.5 + (2 - i) * N["pedata"], ycol + 1.0 + (2 - i) * N["pedata"], zn + (i + 1) * N["alzata"])
    zsn = zn + 3 * N["alzata"]
    tops = zsn
    for i in range(N["nf"]):
        tops = ionica(M, xn - span_n / 2 + i * N["interasse"], ycol, zsn, N["d"][0], N["d"][1], N["h"], lod)
    for s in (-1, 1):
        ionica(M, xn + s * span_n / 2, ycol - N["lato"], zsn, N["d"][0], N["d"][1], N["h"], lod)
    Tn = P["trab_nord"]
    ztn = trabeazione_ionica(M, xn - span_n / 2 - 0.5, yb - 0.2, xn + span_n / 2 + 0.5, ycol + 0.5, tops, Tn["architrave"], Tn["fregio"], Tn["cornice"], lod, colore_fregio="timpano")
    # tetto del portico nord (colmo nord-sud, frontone a nord)
    wid = span_n + 1.0 + 0.5
    hp = wid / 2 * math.tan(P["pendenza"])
    for side in (-1, 1):
        v = [(xn + side * wid / 2, yb, ztn), (xn + side * wid / 2, ycol + 0.75, ztn), (xn, ycol + 0.75, ztn + hp), (xn, yb, ztn + hp)]
        M.faces("tegole", v, [(0, 1, 2, 3) if side > 0 else (3, 2, 1, 0)])
    M.faces("timpano", [(xn - wid / 2 + 0.2, ycol + 0.5, ztn), (xn + wid / 2 - 0.2, ycol + 0.5, ztn), (xn, ycol + 0.5, ztn + hp - 0.15)], [(0, 1, 2)])
    # porta nord
    pw, ph = P["porta_nord"][1], P["porta_nord"][0]
    M.box("bronzo", xn - pw / 2, yb - 0.02, zsn, xn + pw / 2, yb + 0.02, zsn + ph)
    # loggia delle Cariatidi (lato sud, verso ovest)
    C = P["cariatidi"]
    xcar = xw + 4.2
    span_c = (C["n_fronte"] - 1) * C["interasse"]
    ycar = -Ws / 2 - C["lato"] - 0.4
    M.box("marmo", xcar - span_c / 2 - 0.5, ycar - 0.5, zs, xcar + span_c / 2 + 0.5, -Ws / 2, zs + C["podio"])
    for i in range(3):
        M.box("marmo", xcar + span_c / 2 + 0.5 + i * 0.32, ycar - 0.5, zs, xcar + span_c / 2 + 0.5 + (i + 1) * 0.32, ycar + 0.6, zs + C["podio"] - (i + 1) * 0.244)
    zc = zs + C["podio"]
    for i in range(C["n_fronte"]):
        cariatide(M, xcar - span_c / 2 + i * C["interasse"], ycar, zc, C["h"], lod)
    for s in (-1, 1):
        cariatide(M, xcar + s * span_c / 2, ycar + C["lato"], zc, C["h"], lod)
    Tc = P["trab_car"]
    ztc = trabeazione_ionica(M, xcar - span_c / 2 - 0.35, ycar - 0.35, xcar + span_c / 2 + 0.35, -Ws / 2, zc + C["h"], Tc["architrave"], 0, Tc["cornice"], lod)
    M.box("tegole", xcar - span_c / 2 - 0.5, ycar - 0.5, ztc, xcar + span_c / 2 + 0.5, -Ws / 2, ztc + 0.12)
    return M


def nike(P, lod):
    M = td.Mesh()
    B = P["bastione"]
    # bastione (piano superiore a z=0); lati irregolari semplificati in un trapezio
    v = [(-B["ovest"] / 2 - 1.0, -B["sud"] / 2 - 0.5, -B["h"]), (B["ovest"] / 2, -B["sud"] / 2, -B["h"] + 1.0),
         (B["ovest"] / 2, B["nord"] / 2, -B["h"] + 1.0), (-B["ovest"] / 2 - 1.0, B["nord"] / 2 + 0.5, -B["h"])]
    v += [(-B["ovest"] / 2 - 1.0, -B["sud"] / 2 - 0.5, 0), (B["ovest"] / 2, -B["sud"] / 2, 0), (B["ovest"] / 2, B["nord"] / 2, 0), (-B["ovest"] / 2 - 1.0, B["nord"] / 2 + 0.5, 0)]
    M.faces("marmo_scuro", v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    tp, hp = B["parapetto"], B["h_parapetto"]
    x0, x1, y0, y1 = -B["ovest"] / 2 - 1.0, B["ovest"] / 2, -B["sud"] / 2 - 0.5, B["nord"] / 2 + 0.5
    M.box("marmo", x0, y0, 0, x1, y0 + tp, hp); M.box("marmo", x0, y1 - tp, 0, x1, y1, hp); M.box("marmo", x0, y0, 0, x0 + tp, y1, hp)
    # crepidoma
    gl, gw = P["gradino"]; sl, sw = P["stilobate"]
    g = P["gradini"]
    for i in range(g):
        f = i / (g - 1) if g > 1 else 1
        l = gl + (sl - gl) * f; w = gw + (sw - gw) * f
        M.box("marmo", -l / 2, -w / 2, i * 0.25, l / 2, w / 2, (i + 1) * 0.25)
    zs = g * 0.25
    span = (P["n"] - 1) * P["interasse"]
    xc = sl / 2 - 0.45
    top = zs
    for s in (-1, 1):
        for i in range(P["n"]):
            top = ionica(M, s * xc, -span / 2 + i * P["interasse"], zs, P["d"][0], P["d"][1], P["h"], lod)
    cl, cw = P["cella"]
    t = 0.45
    M.box("marmo", -cl / 2, -cw / 2, zs, cl / 2, -cw / 2 + t, top)
    M.box("marmo", -cl / 2, cw / 2 - t, zs, cl / 2, cw / 2, top)
    M.box("marmo", -cl / 2, -cw / 2, zs, -cl / 2 + t, cw / 2, top)
    for (ya, yb) in ((-cw / 2, -cw / 2 + 0.55), (-0.25, 0.25), (cw / 2 - 0.55, cw / 2)):   # pilastri sul fronte est
        M.box("marmo", cl / 2 - t, ya, zs, cl / 2, yb, top)
    T = P["trab"]
    zt = trabeazione_ionica(M, -xc - 0.35, -span / 2 - 0.35, xc + 0.35, span / 2 + 0.35, top, T["architrave"], T["fregio"], T["cornice"], lod, colore_fregio="timpano")
    tetto_capanna(M, -xc - 0.6, xc + 0.6, span + 1.2, zt, math.atan(P["frontone"] / ((span + 1.2) / 2)), timpano_dentro=0.2)
    return M


def crea(nome, M):
    coll = bpy.data.collections.new(nome)
    bpy.context.scene.collection.children.link(coll)
    tris = 0
    for mat, (V, F) in M.parti.items():
        me = bpy.data.meshes.new(f"{nome}_{mat}")
        me.from_pydata(V, [], F); me.validate(); me.update()
        me.materials.append(td.materiale(mat))
        ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob)
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
    return coll, tris


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
    ap.add_argument("--monumento", nargs="*", default=["eretteo", "nike"])
    ap.add_argument("--lod", type=int, nargs="*", default=[0, 1, 2]); ap.add_argument("--render", action="store_true")
    a = ap.parse_args(argv); os.makedirs(a.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for mon in a.monumento:
        for lod in a.lod:
            M = eretteo(ERETTEO, lod) if mon == "eretteo" else nike(NIKE, lod)
            c, tris = crea(f"{mon}_LOD{lod}", M)
            p = os.path.join(a.out, f"{mon}_LOD{lod}.glb"); td.esporta(c, p)
            print(f"{mon} LOD{lod}: {tris} triangoli -> {os.path.getsize(p) / 1e6:.1f} MB")
            if a.render and lod == 0:
                if mon == "eretteo":
                    td.render([c], os.path.join(a.out, "eretteo_LOD0_sudovest.png"), (-24, -22, 4), (-2, 0, 3), suolo_z=-3.25)
                    td.render([c], os.path.join(a.out, "eretteo_LOD0_nordovest.png"), (-22, 26, 2), (-3, 2, 2), suolo_z=-3.25)
                else:
                    td.render([c], os.path.join(a.out, "nike_LOD0.png"), (-17, -14, 3), (0, 0, 1), suolo_z=-8.3)
