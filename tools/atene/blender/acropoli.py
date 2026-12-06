"""Assemblaggio di prova: monumenti (glb) posizionati in EPSG:2100 sul terreno Copernicus GLO-30.

Posizioni: centri dall'ortofoto catastale 25 cm, azimut da Penrose Tav. II (estratti il 4/12/2026).
Quote: stilobate del Partenone 156,5 m (GLO-30), le altre dal profilo di Bohn o stimate.
Terreno: GLO-30 a passo 2 m, corretto con roccia.py (mura, profilo di Bohn, quote di Kaupert);
il terreno sotto ogni monumento viene portato al fondo della sua base. Esporta anche il GeoTIFF delle quote.

Uso: python3 acropoli.py --glb CARTELLA_GLB --dem glo30.tif --out CARTELLA [--lod 1] [--passo 2] [--viste nome1,nome2]
"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import numpy as np
import rasterio
from pyproj import Transformer
from mathutils.bvhtree import BVHTree
from scipy.ndimage import distance_transform_edt, gaussian_filter
import roccia as rc
import tempio_dorico as td
from matplotlib.path import Path

ORIGINE = (475838.0, 4202403.0)      # Partenone = origine locale (EPSG:2100)
CONV = 0.17                          # da azimut vero ad azimut di griglia (gradi)
MONUMENTI = [
    # nome file, x, y, azimut vero dell'asse est (gradi), quota dello z=0 locale (m), centro locale da allineare
    ("partenone", 475838.8, 4202400.6, 77.1, 156.51 - 1.585),   # centro dalla crepidine OSM e ortofoto (era 2,4 m a nord); stilobate 156,49-156,53 (Kawerau 1906)
    ("eretteo", 475827.5, 4202466.0, 85.2, 153.25 - 0.732),   # stilobate est 153,25, portico nord 150,25 (Kawerau 1906)
    ("propilei", 475720.9, 4202427.1, 77.5, 144.33),        # asse del colonnato est (origine del modello) da OSM e Kawerau 1906; portico est 144,33, sala ovest 142,56
    ("nike", 475686.9, 4202403.9, 95.2, 141.96),            # centro e asse dallo stilobate OSM (8,5 x 5,6 m) sul Pyrgos; piano 141,96 (Bohn)
    ("hephaisteion", 475383.3, 4202859.5, 103.0, None),     # quota dal DEM
]


def campiona_dem(dem, X, Y):
    """Quote GLO-30 (bilineare) nei punti X, Y in EPSG:2100."""
    r = rasterio.open(dem); a = r.read(1).astype(float)
    lon, lat = Transformer.from_crs("EPSG:2100", "EPSG:4326", always_xy=True).transform(X.ravel(), Y.ravel())
    fr, fc = ~r.transform * (lon, lat)
    fr, fc = np.asarray(fr) - 0.5, np.asarray(fc) - 0.5
    c0, r0 = np.floor(fr).astype(int), np.floor(fc).astype(int)
    tx, ty = fr - c0, fc - r0
    z = (a[r0, c0] * (1 - tx) * (1 - ty) + a[r0, c0 + 1] * tx * (1 - ty)
         + a[r0 + 1, c0] * (1 - tx) * ty + a[r0 + 1, c0 + 1] * tx * ty)
    return z.reshape(X.shape)


class Terreno:
    """Griglia di quote in coordinate locali (origine = Partenone)."""
    def __init__(self, dem, half=(700, 600), passo=2.0, roccia=True):
        self.half, self.passo = half, passo
        self.xs = np.arange(-half[0], half[0] + 0.01, passo); self.ys = np.arange(-half[1], half[1] + 0.01, passo)
        lx, ly = np.meshgrid(self.xs, self.ys)
        X, Y = lx + ORIGINE[0], ly + ORIGINE[1]
        self.Z = campiona_dem(dem, X, Y)
        self.mura = None
        if roccia:
            self.Z, v, _ = rc.modella(X, Y, self.Z)
            self.mura = v - np.array([ORIGINE[0], ORIGINE[1], 0])

    def quota(self, x, y):
        i = (x + self.half[0]) / self.passo; j = (y + self.half[1]) / self.passo
        i0, j0 = int(i), int(j); tx, ty = i - i0, j - j0
        Z = self.Z
        return Z[j0, i0] * (1 - tx) * (1 - ty) + Z[j0, i0 + 1] * tx * (1 - ty) + Z[j0 + 1, i0] * (1 - tx) * ty + Z[j0 + 1, i0 + 1] * tx * ty

    def appoggia(self, vuoto, z0, sopra=3.0, raccordo=4.0):
        """Porta il terreno sotto il monumento al fondo della sua base (raggio dal basso), raccordo di qualche metro."""
        V, F = [], []
        for o in vuoto.children_recursive:
            if o.type != "MESH":
                continue
            mw = o.matrix_world; base = len(V)
            V += [mw @ v.co for v in o.data.vertices]
            F += [[base + i for i in p.vertices] for p in o.data.polygons]
        if not V:
            return
        bvh = BVHTree.FromPolygons(V, F)
        xs = [v.x for v in V]; ys = [v.y for v in V]
        i0, i1 = np.searchsorted(self.xs, [min(xs), max(xs)]); j0, j1 = np.searchsorted(self.ys, [min(ys), max(ys)])
        M = np.zeros(self.Z.shape, bool); T = np.zeros(self.Z.shape)
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                hit = bvh.ray_cast(mathutils.Vector((self.xs[i], self.ys[j], z0 - 60)), mathutils.Vector((0, 0, 1)))
                if hit[0] is not None and hit[0].z < z0 + sopra:
                    M[j, i] = True; T[j, i] = hit[0].z - 0.03
        if not M.any():
            return
        # continuita' roccia-fondazione: sotto l'impronta (+ margine) la roccia arriva al fondo della base;
        # fuori, il pendio non puo' scendere piu' ripido di 1:1,5 (rinfianco/roccia sotto la fondazione sugli strapiombi)
        # ne' salire piu' di 1:1 sopra la base (niente lembi di roccia che risalgono fino all'edificio).
        dist, (jj, ii) = distance_transform_edt(~M, sampling=self.passo, return_indices=True)
        Tn = T[jj, ii]; margine = 1.5; d = np.maximum(dist - margine, 0.0)
        basso = Tn - 1.5 * d; alto = Tn + 1.0 * d + 0.3
        R = max(raccordo, 20.0); vicino = dist <= R
        w = np.clip((R - dist) / 5.0, 0, 1)
        Z = np.where(dist <= margine, Tn, np.clip(self.Z, basso, alto))
        Z = Z * w + self.Z * (1 - w)
        # raccordo morbido delle pieghe del vincolo, senza toccare l'impronta
        Zs = gaussian_filter(Z, 1.0 / self.passo)
        self.Z = np.where(M, T, np.where(vicino & (dist > margine), Zs, Z))

    def mesh(self, nome="Terreno"):
        xs, ys, Z = self.xs, self.ys, self.Z
        nx, ny = len(xs), len(ys)
        lx, ly = np.meshgrid(xs, ys)
        V = np.c_[lx.ravel(), ly.ravel(), Z.ravel()]
        j, i = np.meshgrid(np.arange(ny - 1), np.arange(nx - 1), indexing="ij")
        a = (j * nx + i).ravel()
        F = np.c_[a, a + 1, a + nx + 1, a + nx]
        me = bpy.data.meshes.new(nome)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
        me.update(); me.validate()
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        me.materials.append(mat_roccia())
        ob = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(ob)
        return ob

    def salva_tif(self, path):
        tr = rasterio.transform.from_origin(ORIGINE[0] + self.xs[0] - self.passo / 2, ORIGINE[1] + self.ys[-1] + self.passo / 2, self.passo, self.passo)
        with rasterio.open(path, "w", driver="GTiff", height=len(self.ys), width=len(self.xs), count=1, dtype="float32",
                           crs="EPSG:2100", transform=tr, compress="deflate") as f:
            f.write(self.Z[::-1].astype(np.float32), 1)


def accesso(ter):
    """Strada d'accesso ai Propilei, terrazza inferiore e muri (dati/accesso_propilei.csv); adatta il terreno."""
    rows = rc.leggi("accesso_propilei.csv")
    O = np.array([ORIGINE[0], ORIGINE[1], 0.0])
    S = np.array([[float(r["x"]), float(r["y"]), float(r["z"])] for r in rows if r["tipo"] == "strada"]) - O
    Wd = [float(r["larghezza"] or 4) for r in rows if r["tipo"] == "strada"]
    T = np.array([[float(r["x"]), float(r["y"]), float(r["z"])] for r in rows if r["tipo"] == "terrazza"]).reshape(-1, 3) - O
    Pd = np.array([[float(r["x"]), float(r["y"]), float(r["z"])] for r in rows if r["tipo"] == "pendio"]).reshape(-1, 3) - O
    muri = {}
    for r in rows:
        if r["tipo"] == "muro":
            muri.setdefault(r["id"], []).append(np.array([float(r["x"]), float(r["y"]), float(r["z"])]) - O)
    lx, ly = np.meshgrid(ter.xs, ter.ys)
    # pendio costruito: dentro l'inviluppo della strada e della terrazza (+6 m) niente parete di roccia,
    # ma un versante a gradoni interpolato dalle quote della strada (Bohn: strada retta da terrazzamenti e muri)
    from scipy.interpolate import griddata
    from scipy.spatial import ConvexHull
    P = [S[k] + t * (S[k + 1] - S[k]) for k in range(len(S) - 1) for t in np.linspace(0, 1, 12)] + [t for t in T] + [p + (0, 0, 0.5) for p in Pd]
    P = np.array(P); h = ConvexHull(P[:, :2]); cx, cy = P[h.vertices, :2].mean(0)
    hull = np.array([(x + 6 * (x - cx) / np.hypot(x - cx, y - cy), y + 6 * (y - cy) / np.hypot(x - cx, y - cy)) for x, y in P[h.vertices, :2]])
    inv = Path(hull).contains_points(np.c_[lx.ravel(), ly.ravel()]).reshape(lx.shape)
    Zi = griddata(P[:, :2], P[:, 2] - 0.5, (lx, ly), method="linear")
    Zn = griddata(P[:, :2], P[:, 2] - 0.5, (lx, ly), method="nearest")
    Zi = np.where(np.isnan(Zi), Zn, Zi)
    dist = distance_transform_edt(inv, sampling=ter.passo); f = np.clip(dist / 6.0, 0, 1)
    ter.Z = np.where(inv, ter.Z * (1 - f) + gaussian_filter(Zi, 1.5) * f, ter.Z)
    # terrazza (se presente): piano ai minimi quadrati sui vertici
    if len(T) >= 3:
        A = np.c_[T[:, 0], T[:, 1], np.ones(len(T))]; c = np.linalg.lstsq(A, T[:, 2], rcond=None)[0]
        dentro = Path(T[:, :2]).contains_points(np.c_[lx.ravel(), ly.ravel()]).reshape(lx.shape)
        ter.Z[dentro] = (c[0] * lx + c[1] * ly + c[2])[dentro]
    # strada: distanza dalla polilinea e quota interpolata
    D = np.full(lx.shape, np.inf); Zs = np.zeros(lx.shape); Wl = np.zeros(lx.shape)
    for k in range(len(S) - 1):
        (x0, y0, z0), (x1, y1, z1) = S[k], S[k + 1]
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((lx - x0) * dx + (ly - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(lx - x0 - t * dx, ly - y0 - t * dy); m = d < D
        D[m] = d[m]; Zs[m] = (z0 + t * (z1 - z0))[m]; Wl[m] = Wd[k]
    h = Wl / 2 + 0.7
    f = np.clip(1 - (D - h) / 5.0, 0, 1); f = f * f * (3 - 2 * f)        # raccordo di 5 m (scarpata)
    ter.Z = np.where(D <= h, Zs - 0.35, ter.Z * (1 - f) + (Zs - 0.35) * f)
    # mesh della strada con muretti di sponda
    M = td.Mesh(); n = len(S); N = np.zeros((n, 2))
    for k in range(n):
        a = S[max(k - 1, 0), :2]; b = S[min(k + 1, n - 1), :2]; d = (b - a) / np.linalg.norm(b - a); N[k] = (-d[1], d[0])
    def striscia(mat, o0, o1, dz0, dz1):
        V, F = [], []
        for k in range(n):
            x, y, z = S[k]; w = Wd[min(k, n - 2)] / 2
            for o, dzz in ((o0(w), dz0), (o1(w), dz0), (o1(w), dz1), (o0(w), dz1)):
                V.append((x + N[k, 0] * o, y + N[k, 1] * o, z + dzz))
        for k in range(n - 1):
            a, b = 4 * k, 4 * (k + 1)
            F += [(a + 3, a + 2, b + 2, b + 3), (a, b, b + 1, a + 1), (a, a + 3, b + 3, b), (a + 1, b + 1, b + 2, a + 2)]
        M.faces(mat, V, F)
    striscia("strada", lambda w: -w, lambda w: w, -0.6, 0.0)
    for s in (-1, 1):
        striscia("mura", lambda w, s=s: s * w, lambda w, s=s: s * (w + 0.5), -1.5, 0.8)
    for pts in muri.values():
        (x0, y0, z0), (x1, y1, z1) = pts
        L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L; px, py = -uy * 0.45, ux * 0.45
        zb0, zb1 = ter.quota(x0, y0) - 2, ter.quota(x1, y1) - 2
        V = [(x0 - px, y0 - py, zb0), (x0 + px, y0 + py, zb0), (x1 + px, y1 + py, zb1), (x1 - px, y1 - py, zb1),
             (x0 - px, y0 - py, z0), (x0 + px, y0 + py, z0), (x1 + px, y1 + py, z1), (x1 - px, y1 - py, z1)]
        M.faces("mura", V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    coll = bpy.context.scene.collection
    for mat, (V, F) in M.parti.items():
        me = bpy.data.meshes.new("Accesso_" + mat); me.from_pydata(V, [], F); me.validate(); me.update()
        m = bpy.data.materials.new(mat); m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.36, 0.31, 0.24, 1) if mat == "strada" else (0.40, 0.34, 0.26, 1)
        me.materials.append(m); coll.objects.link(bpy.data.objects.new(me.name, me))


RAMPA_DIRITTA = dict(
    # Greco (a c. di), Topografia di Atene 1 (2010), par. 1.1: rampa rettilinea di Mnesicle, ~80 m, larga il doppio della
    # arcaica (10 m), dal Peripatos ai Propilei, muro di sostegno nord in poros sotto la terrazza di Agrippa; in uso fino
    # alla scalinata di eta' claudia. Asse = asse dei Propilei; arriva al piede della crepidine ovest.
    lunghezza=80.0, larghezza=20.0, fine=-24.8,   # fine: distanza lungo l'asse dall'origine dei Propilei (piede dei 4 gradini)
    z_fine=141.35, muro=0.9, parapetto=1.0)


def rampa_diritta(ter, P=RAMPA_DIRITTA):
    """Rampa rettilinea a pendenza costante sull'asse dei Propilei; adatta il terreno (rilevato con muri di sostegno)."""
    _, xp, yp, az, _ = [m for m in MONUMENTI if m[0] == "propilei"][0]
    g = math.radians(az + CONV); u = np.array([math.sin(g), math.cos(g)]); v = np.array([-u[1], u[0]])
    o = np.array([xp - ORIGINE[0], yp - ORIGINE[1]])
    a1 = P["fine"]; a0 = a1 - P["lunghezza"]; W = P["larghezza"] / 2
    z1 = P["z_fine"]; z0 = ter.quota(*(o + a0 * u))
    pend = (z1 - z0) / P["lunghezza"]
    print(f"rampa diritta: {P['lunghezza']:.0f} m da {z0:.2f} a {z1:.2f}, pendenza {100 * pend:.1f}%")
    lx, ly = np.meshgrid(ter.xs, ter.ys)
    A = (lx - o[0]) * u[0] + (ly - o[1]) * u[1]; C = (lx - o[0]) * v[0] + (ly - o[1]) * v[1]
    Zr = z1 + (np.clip(A, a0, a1) - a1) * pend
    dc = np.maximum(np.abs(C) - W - P["muro"], 0); da = np.maximum(np.maximum(a0 - A, A - a1), 0)
    d = np.hypot(dc, np.where(A < a0, da, 0))                  # oltre la fine (a est) restano i Propilei: niente raccordo
    dentro = (np.abs(C) <= W + P["muro"]) & (A >= a0) & (A <= a1)
    f = np.clip(1 - d / 4.0, 0, 1); f = f * f * (3 - 2 * f)
    fuori = ~dentro & (A <= a1)
    # mesh: lastricato e due muri di sponda (dal terreno a 1 m sopra la rampa)
    M = td.Mesh(); n = 17
    ts = np.linspace(a0, a1, n)
    V = [tuple(o + t * u + s * W * v) + (z1 + (t - a1) * pend,) for t in ts for s in (-1, 1)]
    M.faces("strada", V, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n - 1)])
    for s in (-1, 1):
        for k in range(n - 1):
            ta, tb = ts[k], ts[k + 1]
            q = [o + ta * u + s * W * v, o + tb * u + s * W * v, o + tb * u + s * (W + P["muro"]) * v, o + ta * u + s * (W + P["muro"]) * v]
            ztop = [z1 + (t - a1) * pend + P["parapetto"] for t in (ta, tb, tb, ta)]
            zbot = [min(ter.quota(*p), z1 + (t - a1) * pend) - 1.5 for p, t in zip(q, (ta, tb, tb, ta))]
            V = [(p[0], p[1], zb) for p, zb in zip(q, zbot)] + [(p[0], p[1], zt) for p, zt in zip(q, ztop)]
            M.faces("mura", V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ter.Z = np.where(dentro, Zr - 0.05, np.where(fuori, ter.Z * (1 - f) + np.minimum(ter.Z, Zr) * f, ter.Z))
    coll = bpy.context.scene.collection; obs = []
    for mat, (V, F) in M.parti.items():
        me = bpy.data.meshes.new("Rampa_" + mat); me.from_pydata(V, [], F); me.validate(); me.update()
        m = bpy.data.materials.new(mat); m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.37, 0.30, 1) if mat == "strada" else (0.62, 0.56, 0.46, 1)
        me.materials.append(m); ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob); obs.append(ob)
    return obs


def _oggetti(M, prefisso, colori):
    coll = bpy.context.scene.collection; obs = []
    for mat, (V, F) in M.parti.items():
        me = bpy.data.meshes.new(prefisso + mat); me.from_pydata(V, [], F); me.validate(); me.update()
        m = bpy.data.materials.new(mat); m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = colori.get(mat, (0.6, 0.55, 0.45, 1))
        me.materials.append(m); ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob); obs.append(ob)
    return obs


def rampa_korres(ter):
    """Accesso ovest secondo M. Korres, «Acropolis of Athens, Western Part and Slope» (YSMA, tav. 2), georiferita
    (dati/misure/korres_versante_ovest_EPSG2100.geojson, +-1,5 m): scala di Mnesicle nel cortile davanti ai Propilei
    (141,35 -> 133,55, larga ~22 m), rampa larga ~26 m verso ovest fra muro nord e limite sud, tratto obliquo verso
    sud-ovest fino alla svolta (120,5) e strada verso nord-ovest fino alla via delle Panatenee (118,5)."""
    import json
    K = json.load(open(os.path.join(rc.DATI, "misure", "korres_versante_ovest_EPSG2100.geojson")))
    L = {f["properties"]["nome"]: np.array(f["geometry"]["coordinates"]) - ORIGINE
         for f in K["features"] if f["geometry"]["type"] == "LineString"}
    _, xp, yp, az, _ = [m for m in MONUMENTI if m[0] == "propilei"][0]
    g = math.radians(az + CONV); u = np.array([math.sin(g), math.cos(g)]); v = np.array([-u[1], u[0]])
    o = np.array([xp - ORIGINE[0], yp - ORIGINE[1]])
    lx, ly = np.meshgrid(ter.xs, ter.ys); P2 = np.c_[lx.ravel(), ly.ravel()]
    Z0 = ter.Z.copy()
    M = td.Mesh()
    # 1. scala nel cortile: dal piede dei gradini ovest dei Propilei alla linea del piede della scala
    piede = L["scala_mnesiclea_proaulio_piede"]
    ap = [float((p - o) @ u) for p in piede]; cp = sorted(float((p - o) @ v) for p in piede)
    a_alto, a_basso = -24.8, float(np.mean(ap)); z_alto, z_basso = 141.35, 133.55
    n = max(2, round((z_alto - z_basso) / 0.30)); al = (z_alto - z_basso) / n; ped = (a_alto - a_basso) / n
    def W(a, c, z):
        p = o + a * u + c * v
        return (float(p[0]), float(p[1]), z)
    for k in range(n):
        a0 = a_basso + k * ped; z1 = z_basso + (k + 1) * al
        q = [(a0, cp[0]), (a_alto, cp[0]), (a_alto, cp[1]), (a0, cp[1])]
        V = [W(a, c, z_basso - 1.0) for a, c in q] + [W(a, c, z1) for a, c in q]
        M.faces("gradini", V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    A = (lx - o[0]) * u[0] + (ly - o[1]) * u[1]; C = (lx - o[0]) * v[0] + (ly - o[1]) * v[1]
    in_scala = (A >= a_basso) & (A <= a_alto) & (C >= cp[0]) & (C <= cp[1])
    ter.Z = np.where(in_scala, z_basso + (A - a_basso) / (a_alto - a_basso) * (z_alto - z_basso) - 0.4, ter.Z)
    # 2. rampa fra muro nord e limite sud, quota dal profilo dell'asse (quote rosse e nere di Korres)
    asse = L["asse_rampa_korres"]
    z_asse = np.array([133.55, 127.0, 126.0, 124.8, 123.0, 122.0, 121.5, 121.0, 120.5])[:len(asse)]
    def z_su_asse(X, Y):
        best = np.full(X.shape, np.inf); zz = np.zeros(X.shape)
        for k in range(len(asse) - 1):
            (x0, y0), (x1, y1) = asse[k], asse[k + 1]; dx, dy = x1 - x0, y1 - y0
            t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
            d = np.hypot(X - x0 - t * dx, Y - y0 - t * dy); m = d < best
            best[m] = d[m]; zz[m] = (z_asse[k] + t * (z_asse[k + 1] - z_asse[k]))[m]
        return zz
    poli = np.vstack([L["muro_nord_rampa"], L["limite_sud_rampa"][::-1]])
    dentro = Path(poli).contains_points(P2).reshape(lx.shape) & ~in_scala
    Zr = z_su_asse(lx, ly)
    # 3. strada della svolta verso la via delle Panatenee (larga ~8 m)
    S = L["strada_svolta_verso_panatenee"]; zS = np.array([120.5, 119.6, 118.5])
    D = np.full(lx.shape, np.inf); ZS = np.zeros(lx.shape)
    for k in range(len(S) - 1):
        (x0, y0), (x1, y1) = S[k], S[k + 1]; dx, dy = x1 - x0, y1 - y0
        t = np.clip(((lx - x0) * dx + (ly - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(lx - x0 - t * dx, ly - y0 - t * dy); m = d < D
        D[m] = d[m]; ZS[m] = (zS[k] + t * (zS[k + 1] - zS[k]))[m]
    strada = (D <= 4.0) & ~dentro
    sup = dentro | strada
    Zsup = np.where(dentro, Zr, ZS)
    dist = distance_transform_edt(~sup, sampling=ter.passo); f = np.clip(1 - dist / 4.0, 0, 1); f = f * f * (3 - 2 * f)
    ter.Z = np.where(sup, Zsup - 0.05, np.where(in_scala, ter.Z, ter.Z * (1 - f) + np.minimum(ter.Z, gaussian_filter(np.where(sup, Zsup, ter.Z), 2)) * f))
    # lastricato (celle di 1 m) e muri di sostegno lungo muro nord e limite sud
    # superficie continua: vertici agli angoli delle celle, quota = media delle celle adiacenti della rampa
    Zp = np.pad(np.where(sup, Zsup, 0.0), 1); Sp = np.pad(sup.astype(float), 1)
    somma = Zp[:-1, :-1] + Zp[1:, :-1] + Zp[:-1, 1:] + Zp[1:, 1:]
    conta = Sp[:-1, :-1] + Sp[1:, :-1] + Sp[:-1, 1:] + Sp[1:, 1:]
    Zc = gaussian_filter(np.where(conta > 0, somma / np.maximum(conta, 1), 0.0), 0.7) / np.maximum(gaussian_filter((conta > 0).astype(float), 0.7), 1e-6)
    h = ter.passo / 2; idx = {}; V = []; F = []
    def vert(jc, ic):
        if (jc, ic) not in idx:
            idx[(jc, ic)] = len(V)
            V.append((ter.xs[0] - h + ic * ter.passo, ter.ys[0] - h + jc * ter.passo, float(Zc[jc, ic]) + 0.03))
        return idx[(jc, ic)]
    for j, i in zip(*np.where(sup)):
        F.append((vert(j, i), vert(j, i + 1), vert(j + 1, i + 1), vert(j + 1, i)))
    M.faces("strada", V, F)
    Zcella = (Zc[:-1, :-1] + Zc[1:, :-1] + Zc[:-1, 1:] + Zc[1:, 1:]) / 4
    ter.Z = np.where(sup, np.minimum(ter.Z, Zcella - 0.3), ter.Z)                          # roccia sotto il lastricato
    for nome in ("muro_nord_rampa", "limite_sud_rampa"):
        pts = L[nome]
        for k in range(len(pts) - 1):
            a, b = pts[k], pts[k + 1]; Lk = np.hypot(*(b - a))
            for t0 in np.arange(0, Lk, 2.0):
                t1 = min(Lk, t0 + 2.0); p0 = a + (b - a) * t0 / Lk; p1 = a + (b - a) * t1 / Lk
                nrm = np.array([-(b - a)[1], (b - a)[0]]) / Lk * 0.45
                zt0 = float(z_su_asse(np.array([p0[0]]), np.array([p0[1]]))[0]) + 1.0
                zt1 = float(z_su_asse(np.array([p1[0]]), np.array([p1[1]]))[0]) + 1.0
                zb0 = min(ter.quota(*p0), zt0 - 1) - 2.0; zb1 = min(ter.quota(*p1), zt1 - 1) - 2.0
                q = [p0 - nrm, p1 - nrm, p1 + nrm, p0 + nrm]; zt = [zt0, zt1, zt1, zt0]; zb = [zb0, zb1, zb1, zb0]
                V = [(p[0], p[1], z) for p, z in zip(q, zb)] + [(p[0], p[1], z) for p, z in zip(q, zt)]
                M.faces("mura", V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    print(f"accesso Korres: scala {n} gradini ({al:.2f} x {ped:.2f} m), rampa {int(dentro.sum())} m2, strada {int(strada.sum())} m2")
    return _oggetti(M, "Korres_", {"strada": (0.42, 0.37, 0.30, 1), "mura": (0.62, 0.56, 0.46, 1), "gradini": (0.80, 0.76, 0.68, 1)})


def mat_roccia():
    m = bpy.data.materials.new("roccia"); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.9
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); cr = nt.nodes.new("ShaderNodeValToRGB")
    nz.inputs["Scale"].default_value = 0.08; nz.inputs["Detail"].default_value = 8
    cr.color_ramp.elements[0].color = (0.11, 0.085, 0.06, 1); cr.color_ramp.elements[1].color = (0.27, 0.21, 0.15, 1)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bs.inputs["Base Color"])
    return m


def mura_mesh(ter, spessore=rc.FASCIA + 0.5):
    """Muro di cinta lungo il contorno (esclusi i segmenti dell'ingresso), dal piede esterno alla cima stimata."""
    v = ter.mura; idx = rc.catena_muro(ter.mura)
    P = np.array([v[k] for k in idx])
    n = len(P); N = np.zeros((n, 2))
    for k in range(n):
        a = P[max(k - 1, 0), :2]; b = P[min(k + 1, n - 1), :2]
        d = (b - a) / np.linalg.norm(b - a)
        N[k] = (d[1], -d[0])                      # verso l'interno (contorno orario)
    V, F = [], []
    for k in range(n):
        x, y, zt = P[k]
        ox, oy = x - N[k, 0] * 1.5, y - N[k, 1] * 1.5
        zb = min(ter.quota(ox, oy), ter.quota(x, y)) - 1.0
        ix, iy = x + N[k, 0] * spessore, y + N[k, 1] * spessore
        V += [(x, y, zb), (x, y, zt), (ix, iy, zt), (ix, iy, min(zt - 3, ter.quota(ix, iy) - 1))]
    for k in range(n - 1):
        a, b = 4 * k, 4 * (k + 1)
        F += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2), (a + 2, b + 2, b + 3, a + 3)]
    F += [(0, 1, 2, 3), (4 * (n - 1) + 3, 4 * (n - 1) + 2, 4 * (n - 1) + 1, 4 * (n - 1))]
    me = bpy.data.meshes.new("Mura"); me.from_pydata(V, [], F); me.update()
    m = bpy.data.materials.new("mura"); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.40, 0.34, 0.26, 1)
    me.materials.append(m)
    ob = bpy.data.objects.new("Mura", me); bpy.context.scene.collection.objects.link(ob)
    return ob


def importa(path, nome):
    prima = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    nuovi = [o for o in bpy.data.objects if o not in prima]
    vuoto = bpy.data.objects.new(nome, None); bpy.context.scene.collection.objects.link(vuoto)
    for o in nuovi:
        if o.parent is None:
            o.parent = vuoto
    return vuoto


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", required=True); ap.add_argument("--dem", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--lod", type=int, default=1)
    ap.add_argument("--passo", type=float, default=2.0); ap.add_argument("--senza-roccia", action="store_true")
    ap.add_argument("--viste", default="")
    a = ap.parse_args(argv); os.makedirs(a.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ter = Terreno(a.dem, passo=a.passo, roccia=not a.senza_roccia)
    for nome, x, y, az, z0 in MONUMENTI:
        e = importa(os.path.join(a.glb, f"{nome}_LOD{a.lod}.glb"), nome)
        lx, ly = x - ORIGINE[0], y - ORIGINE[1]
        if z0 is None:
            z0 = ter.quota(lx, ly) - 0.5
        e.location = (lx, ly, z0)
        e.rotation_euler = (0, 0, math.radians(90 - (az + CONV)))
        bpy.context.view_layer.update()
        print(f"{nome}: locale ({lx:.1f}, {ly:.1f}) z0 {z0:.1f}  terreno prima {ter.quota(lx, ly):.1f}")
        ter.appoggia(e, z0, raccordo=12.0 if nome == "propilei" else 4.0)   # Propilei: terrazza della rampa
    accesso(ter)
    ter.mesh()
    if ter.mura is not None:
        mura_mesh(ter)
    ter.salva_tif(os.path.join(a.out, f"terreno_acropoli_{a.passo:g}m.tif"))
    sc = bpy.context.scene
    sun = bpy.data.objects.new("Sole", bpy.data.lights.new("Sole", "SUN"))
    sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(140)); sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("Cielo"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.70, 0.95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1800, 1000
    sc.view_settings.view_transform = "AgX"
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    viste = [("acropoli_da_sudovest", (-330, -260, 260), (-40, 20, 140), 40),
             ("propilei_da_ovest", (-235, -45, 156), (-140, 5, 136), 36),
             ("accesso_da_sudovest", (-215, -60, 150), (-150, 15, 136), 32),
             ("acropoli_dalla_pnice", (-420, -60, 135), (-60, 30, 150), 55),
             ("acropoli_dall_areopago", (-250, 125, 124), (-40, 10, 143), 45),
             ("acropoli_da_nordest", (330, 330, 190), (0, 20, 135), 45),
             ("agora_efesteion", (-280, 300, 150), (-455, 455, 70), 35)]
    for nome, loc, tgt, lens in viste:
        if a.viste and nome not in a.viste.split(","):
            continue
        cam.location = loc; cam.data.lens = lens
        d = mathutils.Vector(tgt) - mathutils.Vector(loc)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(a.out, nome + ".png")
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, "acropoli_prova.blend"))
