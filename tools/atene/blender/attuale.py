"""Acropoli com'e' oggi: base per tornare indietro nei secoli.

Terreno attuale (DTM 1 m, EPSG:2100):
  1. DSM dal modello da drone di N. G. Gizelis (Zenodo 10319004, CC BY 4.0), agganciato con dati/attuale/gizelis_georef.json
     (perimetro del pianoro adattato al poligono OSM dell'Acropoli, IoU 0,92);
  2. edifici tolti: impronte OSM (+1,5 m) e, entro 6 m da esse, cio' che sporge > 1 m sull'apertura morfologica
     (21 m), svuotati e riempiti per interpolazione -> roccia e terreno;
  3. correzione locale verso le quote misurate (Dinsmoor Jr. 1979, Bohn, Kaupert) con raggio ~6 m;
  4. fuori dalla copertura del drone: Copernicus GLO-30, raccordato su 25 m.
Scena: terreno + modello da drone (stato attuale) + impronte OSM; viste frontale da ovest, pianta, da sud-ovest.
Con --glb mette i monumenti ricostruiti alla quota di base documentata (Kawerau 1906 ecc.) e adatta la roccia sotto di loro.

Uso: python3 attuale.py --dem glo30.tif --out CARTELLA [--glb CARTELLA_GLB]
"""
import argparse, csv, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import numpy as np
from mathutils.bvhtree import BVHTree
from matplotlib.path import Path
from scipy.interpolate import griddata
from scipy.ndimage import distance_transform_edt, gaussian_filter, binary_dilation, grey_opening
import acropoli as A

DATI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dati")
ATT = os.path.join(DATI, "attuale")
GLB = os.path.join(ATT, "modelli", "zenodo_10319004_gizelis", "acropoli_gizelis_CC-BY-4.0.glb")
O = np.array(A.ORIGINE)
SUOLO = ("roccia", "terreno", "fondo", "taglio", "piano", "soglia", "cortile", "gradin")   # elementi che sono suolo, non muri
PESO = {"alta": 1.0, "media": 0.6, "bassa": 0.25}
POSTERIORI = ("Scalinata romana", "Porta Beulé", "Monumento di Agrippa", "Tempio di Roma e Augusto", "Cisterna romana (Dexameni)")


def quote_basi():
    with open(os.path.join(ATT, "quote_basi_edifici.csv")) as f:
        return list(csv.DictReader(r for r in f if not r.startswith("#")))


def importa_drone():
    g = json.load(open(os.path.join(ATT, "gizelis_georef.json")))
    prima = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    nuovi = [o for o in bpy.data.objects if o not in prima]
    vuoto = bpy.data.objects.new("Drone_Gizelis", None); bpy.context.scene.collection.objects.link(vuoto)
    for o in nuovi:
        if o.parent is None:
            o.parent = vuoto
    t = g["traslazione_EPSG2100"]
    vuoto.scale = (g["scala"],) * 3
    vuoto.rotation_euler = (0, 0, math.radians(g["rotazione_z_gradi"]))
    vuoto.location = (t[0] - O[0], t[1] - O[1], t[2])
    bpy.context.view_layer.update()
    return vuoto


def dsm_drone(vuoto, xs, ys):
    V, F = [], []
    for o in vuoto.children_recursive:
        if o.type == "MESH":
            mw = o.matrix_world; b = len(V)
            V += [mw @ v.co for v in o.data.vertices]
            F += [[b + i for i in p.vertices] for p in o.data.polygons]
    bvh = BVHTree.FromPolygons(V, F)
    Z = np.full((len(ys), len(xs)), np.nan)
    down = mathutils.Vector((0, 0, -1))
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            h = bvh.ray_cast(mathutils.Vector((x, y, 400.0)), down)
            if h[0] is not None:
                Z[j, i] = h[0].z
    return Z


def impronte_osm(lx, ly, buffer_m=1.5, passo=1.0):
    osm = json.load(open(os.path.join(ATT, "osm", "acropoli_resti_poligoni_EPSG2100.geojson")))
    M = np.zeros(lx.shape, bool); poly = []
    for f in osm["features"]:
        p = f["properties"]
        if not (p.get("building") or p.get("historic") in ("ruins", "temple")):
            continue
        g = f["geometry"]; parts = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for part in parts:
            W = np.array(part[0]) - O
            a = 0.5 * abs(np.dot(W[:, 0], np.roll(W[:, 1], 1)) - np.dot(W[:, 1], np.roll(W[:, 0], 1)))
            if a > 3000:            # aree (teatri, santuari): non sono edifici da togliere
                continue
            M |= Path(W).contains_points(np.c_[lx.ravel(), ly.ravel()]).reshape(lx.shape)
            poly.append((p.get("name", ""), W))
    return binary_dilation(M, iterations=max(1, int(buffer_m / passo))), poly


def dtm(dem, half=(450, 350), passo=1.0, epoca="oggi"):
    ter = A.Terreno(dem, half=half, passo=passo, roccia=False)
    lx, ly = np.meshgrid(ter.xs, ter.ys)
    drone = importa_drone()
    print("DSM dal modello da drone...")
    D = dsm_drone(drone, ter.xs, ter.ys)
    cop = np.isfinite(D)
    Medif, poly = impronte_osm(lx, ly, passo=passo)
    # oltre alle impronte (che col drone possono sfasare di qualche metro), entro 6 m da esse si tolgono
    # anche le celle che sporgono > 1 m sopra l'apertura morfologica (finestra 21 m): muri, colonne, impalcature
    Dz = np.where(cop, D, np.nanmin(D[cop]))
    sporge = (Dz - grey_opening(Dz, size=(21, 21))) > 1.0
    vicino = binary_dilation(Medif, iterations=int(6 / passo))
    buco = cop & (Medif | (vicino & binary_dilation(sporge, iterations=1)))
    ok = cop & ~buco
    k = np.where(buco)
    if len(k[0]):
        # riempimento: media delle quote al bordo, pesata con la distanza
        sel = ok & binary_dilation(buco, iterations=4)
        D[k] = griddata(np.c_[lx[sel], ly[sel]], D[sel], (lx[k], ly[k]), method="linear")
        D[k] = np.where(np.isnan(D[k]), griddata(np.c_[lx[sel], ly[sel]], D[sel], (lx[k], ly[k]), method="nearest"), D[k])
    # correzione verso le quote misurate: Dinsmoor/Bohn a ovest (raggio ~6 m) e quote di roccia, terreno e piani
    # di calpestio da Kavvadias-Kawerau 1906 e altre fonti (quote_basi_edifici.csv, raggio ~4 m, peso per affidabilita')
    pts = [(float(r["x"]), float(r["y"]), float(r["z"]), 6.0, 1.0)
           for r in csv.DictReader(open(os.path.join(ATT, "quote_misurate_ovest_EPSG2100.csv")))]
    for r in quote_basi():
        if epoca == "330" and r["edificio"] in POSTERIORI and "roccia" not in r["elemento"].lower():
            continue                     # piani di opere successive al 330 a.C. (gradini, soglie): non sono il suolo di allora
        if any(k in r["elemento"].lower() for k in SUOLO):
            pts.append((float(r["x"]), float(r["y"]), float(r["z_datum_progetto"]), 4.0, PESO[r["affidabilita"]]))
    num = np.zeros(lx.shape); den = np.full(lx.shape, 0.15); res = []
    for x, y, z, s, w in pts:
        x, y = x - O[0], y - O[1]
        i, j = int(round((x - ter.xs[0]) / passo)), int(round((y - ter.ys[0]) / passo))
        if 0 <= j < D.shape[0] and 0 <= i < D.shape[1] and np.isfinite(D[j, i]):
            g = w * np.exp(-((lx - x) ** 2 + (ly - y) ** 2) / (s * s))
            num += g * (z - D[j, i]); den += g; res.append(z - D[j, i])
    res = np.array(res)
    print(f"quote misurate: {len(res)} punti, scarto drone-misura medio {res.mean():+.2f} m, mediano {np.median(res):+.2f}, "
          f"|scarto| > 2 m in {np.sum(np.abs(res) > 2)} punti")
    D = np.where(cop, D + num / den, D)
    # raccordo con GLO-30 fuori dalla copertura
    dist = distance_transform_edt(cop, sampling=passo)
    f = np.clip(dist / 25.0, 0, 1); f = f * f * (3 - 2 * f)
    Dn = np.where(cop, D, ter.Z)
    ter.Z = np.where(cop, ter.Z * (1 - f) + gaussian_filter(Dn, 0.6) * f, ter.Z)
    return ter, drone, poly


def impronte_mesh(ter, poly):
    M = A.td.Mesh()
    for nome, W in poly:
        # contorno drappeggiato: lati spezzati ogni ~1 m, nastro da -0,3 a +0,4 m sul terreno
        P = []
        for a, b in zip(W[:-1], W[1:]):
            n = max(1, int(np.hypot(*(b - a))))
            P += [a + (b - a) * t for t in np.arange(n) / n]
        n = len(P)
        if n < 3:
            continue
        z = [ter.quota(x, y) for x, y in P]
        V = [(x, y, zz - 0.3) for (x, y), zz in zip(P, z)] + [(x, y, zz + 0.4) for (x, y), zz in zip(P, z)]
        F = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        M.faces("osm", V, F)
    me = bpy.data.meshes.new("Impronte_OSM"); V, F = M.parti["osm"]; me.from_pydata(V, [], F); me.update()
    m = bpy.data.materials.new("osm"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.9, 0.15, 0.1, 1)
    b.inputs["Emission Color"].default_value = (0.9, 0.15, 0.1, 1); b.inputs["Emission Strength"].default_value = 0.6
    me.materials.append(m)
    ob = bpy.data.objects.new("Impronte_OSM", me); bpy.context.scene.collection.objects.link(ob)
    return ob


def render(out, nome, loc, tgt, lens=35, orto=None):
    sc = bpy.context.scene; cam = sc.camera
    cam.location = loc
    if orto:
        cam.data.type = "ORTHO"; cam.data.ortho_scale = orto; cam.rotation_euler = (0, 0, 0)
    else:
        cam.data.type = "PERSP"; cam.data.lens = lens
        d = mathutils.Vector(tgt) - mathutils.Vector(loc); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, nome + ".png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--dem", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--glb"); ap.add_argument("--lod", type=int, default=1)
    ap.add_argument("--epoca", choices=["oggi", "330"], default="oggi",
                    help="330: senza scalinata romana, porta Beule', Agrippa; con la rampa di Mnesicle")
    ap.add_argument("--rampa", choices=["korres", "diritta", "stevens"], default="korres")
    a = ap.parse_args(argv); os.makedirs(a.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ter, drone, poly = dtm(a.dem, epoca=a.epoca)
    # monumenti ricostruiti alla quota di base documentata (vincolo): la roccia si adatta sotto di loro
    mons = []
    if a.glb:
        for nome, x, y, az, z0 in A.MONUMENTI[:4]:
            e = A.importa(os.path.join(a.glb, f"{nome}_LOD{a.lod}.glb"), nome)
            e.location = (x - O[0], y - O[1], z0); e.rotation_euler = (0, 0, math.radians(90 - (az + A.CONV)))
            bpy.context.view_layer.update()
            ter.appoggia(e, z0)
            mons.append(e)
    if a.epoca == "330":
        if a.rampa == "korres":
            A.rampa_korres(ter)          # accesso spezzato di Korres (YSMA): scelta di Fabio, 6/12/2026
        elif a.rampa == "stevens":
            A.accesso(ter)               # rampa a tornante (Stevens 1946, fig. 7)
        else:
            A.rampa_diritta(ter)         # rampa rettilinea di Mnesicle (Greco 2010, par. 1.1): scelta di Fabio, 5/12/2026
        import minori
        mons.append(minori.costruisci(ter, A.ORIGINE, a.lod))     # Brauronion, Calcoteca, Promachos, tempio arcaico, Arreforion
    ter.salva_tif(os.path.join(a.out, f"terreno_{'attuale' if a.epoca == 'oggi' else '330'}_1m.tif"))
    terr = ter.mesh("Terreno_attuale")
    imp = impronte_mesh(ter, poly)
    sc = bpy.context.scene
    sun = bpy.data.objects.new("Sole", bpy.data.lights.new("Sole", "SUN"))
    sun.data.energy = 3.5; sun.rotation_euler = (math.radians(55), 0, math.radians(-60)); sc.collection.objects.link(sun)  # sole del pomeriggio da OSO: illumina la fronte ovest
    w = bpy.data.worlds.new("Cielo"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.70, 0.95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 32; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1800, 1000; sc.view_settings.view_transform = "AgX"
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_end = 3000
    viste = [("attuale_frontale_ovest", (-330, 30, 128), (-60, 10, 146), 40, None),
             ("attuale_da_sudovest", (-330, -260, 260), (-40, 20, 140), 40, None),
             ("attuale_pianta", (-60, 30, 600), None, None, 360),
             ("attuale_alta_ovest", (-320, 10, 270), (-50, 15, 135), 32, None),          # prospettica dall'alto da ovest
             ("attuale_ingresso_alta", (-278, -73, 185), (-148, 12, 136), 38, None)]     # ingresso ovest, dall'alto da OSO
    def mostra(oggetti, si):
        for o in oggetti:
            for c in [o] + list(o.children_recursive):
                c.hide_render = not si
    if a.epoca == "330":
        mostra([drone, imp], False); mostra(mons + [terr], True)
        for nome, loc, tgt, lens, orto in viste[2:] + [("attuale_ingresso_vicina", (-218, -33, 165), (-148, 12, 136), 38, None),
                                                       ("attuale_spianata", (-150, -150, 230), (-20, 25, 150), 35, None),
                                                       ("attuale_svolta", (-330, -150, 205), (-200, -15, 125), 35, None)]:
            render(a.out, nome.replace("attuale", "a330"), loc, tgt, lens or 35, orto)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, "acropoli_330.blend"))
        sys.exit(0)
    # 1) modello da drone (stato attuale reale) + impronte OSM
    mostra(mons, False); mostra([terr], False); mostra([drone], True)
    for nome, loc, tgt, lens, orto in viste:
        render(a.out, nome + "_drone", loc, tgt, lens or 35, orto)
    # 2) roccia senza edifici, con i piani di posa dei monumenti alla quota documentata + impronte OSM
    mostra([drone], False); mostra([terr], True)
    for nome, loc, tgt, lens, orto in viste:
        render(a.out, nome + "_terreno", loc, tgt, lens or 35, orto)
    # 3) monumenti ricostruiti sulla roccia vincolata, e sul modello da drone per confronto
    if mons:
        mostra(mons, True)
        for nome, loc, tgt, lens, orto in viste:
            render(a.out, nome + "_vincolato", loc, tgt, lens or 35, orto)
        mostra([terr], False); mostra([drone], True)
        for nome, loc, tgt, lens, orto in viste:
            render(a.out, nome + "_confronto", loc, tgt, lens or 35, orto)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, "acropoli_attuale.blend"))
