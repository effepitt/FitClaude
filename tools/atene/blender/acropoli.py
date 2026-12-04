"""Assemblaggio di prova: monumenti (glb) posizionati in EPSG:2100 sul terreno Copernicus GLO-30.

Posizioni: centri dall'ortofoto catastale 25 cm, azimut da Penrose Tav. II (estratti il 4/12/2026).
Quote: stilobate del Partenone 156,5 m (GLO-30), le altre dal profilo di Bohn o stimate.
Il terreno GLO-30 a 30 m e' solo indicativo: la roccia dell'Acropoli va rifatta col profilo di Bohn.

Uso: python3 acropoli.py --glb CARTELLA_GLB --dem glo30.tif --out CARTELLA [--lod 1]
"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import numpy as np
import rasterio
from pyproj import Transformer
import tempio_dorico as td

ORIGINE = (475838.0, 4202403.0)      # Partenone = origine locale (EPSG:2100)
CONV = 0.17                          # da azimut vero ad azimut di griglia (gradi)
MONUMENTI = [
    # nome file, x, y, azimut vero dell'asse est (gradi), quota dello z=0 locale (m), centro locale da allineare
    ("partenone", 475838.0, 4202403.0, 77.1, 156.5 - 1.585),
    ("eretteo", 475827.5, 4202466.0, 85.2, 149.6),          # stima
    ("propilei", 475713.0, 4202424.0, 77.5, 144.4),         # sala ovest 142,6 + 1,765
    ("nike", 475685.0, 4202405.0, 94.0, 141.75),            # 0,85 sotto l'ala sud dei Propilei (stima)
    ("hephaisteion", 475383.3, 4202859.5, 103.0, None),     # quota dal DEM
]


def terreno(dem, half=(700, 600), passo=10.0):
    r = rasterio.open(dem); a = r.read(1).astype(float)
    to_wgs = Transformer.from_crs("EPSG:2100", "EPSG:4326", always_xy=True)
    xs = np.arange(-half[0], half[0] + 1, passo); ys = np.arange(-half[1], half[1] + 1, passo)
    V = []; Z = np.zeros((len(ys), len(xs)))
    for j, y in enumerate(ys):
        lon, lat = to_wgs.transform(ORIGINE[0] + xs, np.full_like(xs, ORIGINE[1] + y))
        for i in range(len(xs)):
            fr, fc = ~r.transform * (lon[i], lat[i])
            c0, r0 = int(math.floor(fr - 0.5)), int(math.floor(fc - 0.5))
            tx, ty = fr - 0.5 - c0, fc - 0.5 - r0
            q = a[r0:r0 + 2, c0:c0 + 2]
            Z[j, i] = (q[0, 0] * (1 - tx) * (1 - ty) + q[0, 1] * tx * (1 - ty) + q[1, 0] * (1 - tx) * ty + q[1, 1] * tx * ty)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            V.append((x, y, Z[j, i]))
    nx = len(xs)
    F = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(len(ys) - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new("Terreno_GLO30"); me.from_pydata(V, [], F); me.update()
    for p in me.polygons:
        p.use_smooth = True
    m = bpy.data.materials.new("roccia"); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.22, 0.18, 0.12, 1)
    me.materials.append(m)
    ob = bpy.data.objects.new("Terreno_GLO30", me); bpy.context.scene.collection.objects.link(ob)
    def quota(x, y):
        i = (x + half[0]) / passo; j = (y + half[1]) / passo
        i0, j0 = int(i), int(j); tx, ty = i - i0, j - j0
        return Z[j0, i0] * (1 - tx) * (1 - ty) + Z[j0, i0 + 1] * tx * (1 - ty) + Z[j0 + 1, i0] * (1 - tx) * ty + Z[j0 + 1, i0 + 1] * tx * ty
    return ob, quota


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
    a = ap.parse_args(argv); os.makedirs(a.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ter, quota = terreno(a.dem)
    for nome, x, y, az, z0 in MONUMENTI:
        e = importa(os.path.join(a.glb, f"{nome}_LOD{a.lod}.glb"), nome)
        lx, ly = x - ORIGINE[0], y - ORIGINE[1]
        if z0 is None:
            z0 = quota(lx, ly) - 0.5
        e.location = (lx, ly, z0)
        e.rotation_euler = (0, 0, math.radians(90 - (az + CONV)))
        print(f"{nome}: locale ({lx:.1f}, {ly:.1f}) z0 {z0:.1f}  terreno {quota(lx, ly):.1f}")
    sc = bpy.context.scene
    sun = bpy.data.objects.new("Sole", bpy.data.lights.new("Sole", "SUN"))
    sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(140)); sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("Cielo"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.70, 0.95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1800, 1000
    sc.view_settings.view_transform = "AgX"
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    for nome, loc, tgt, lens in [("acropoli_da_sudovest", (-330, -260, 260), (-40, 20, 140), 40),
                                 ("acropoli_dalla_pnice", (-420, -60, 135), (-60, 30, 150), 55),
                                 ("agora_efesteion", (-280, 300, 150), (-455, 455, 70), 35)]:
        cam.location = loc; cam.data.lens = lens
        d = mathutils.Vector(tgt) - mathutils.Vector(loc)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(a.out, nome + ".png")
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, "acropoli_prova.blend"))
