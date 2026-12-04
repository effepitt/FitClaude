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

ORIGINE = (475838.0, 4202403.0)      # Partenone = origine locale (EPSG:2100)
CONV = 0.17                          # da azimut vero ad azimut di griglia (gradi)
MONUMENTI = [
    # nome file, x, y, azimut vero dell'asse est (gradi), quota dello z=0 locale (m), centro locale da allineare
    ("partenone", 475838.0, 4202403.0, 77.1, 156.5 - 1.585),
    ("eretteo", 475827.5, 4202466.0, 85.2, 149.6),          # stima
    ("propilei", 475713.0, 4202424.0, 77.5, 144.4),         # sala ovest 142,6 + 1,765
    ("nike", 475675.5, 4202399.3, 94.0, 141.96),            # sul Pyrgos a ovest dell'ala sud (Bohn: piano 141,96); posizione stimata +-5 m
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
        D = np.where(M, T - self.Z, 0.0)
        # raccordo morbido: media gaussiana delle correzioni sul bordo (niente spigoli da cella piu' vicina)
        sig = raccordo / (2 * self.passo)
        num = gaussian_filter(D, sig); den = gaussian_filter(M.astype(float), sig)
        dist = distance_transform_edt(~M, sampling=self.passo)
        f = np.clip(1 - dist / raccordo, 0, 1) ** 2 * (3 - 2 * np.clip(1 - dist / raccordo, 0, 1)) / 1.0
        Dm = np.where(den > 1e-4, num / np.maximum(den, 1e-4), 0.0)
        self.Z = np.where(M, T, self.Z + Dm * f)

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
             ("propilei_da_ovest", (-215, -30, 152), (-135, 10, 140), 38),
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
