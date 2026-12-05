"""Mesh delle rive (v3) e nuovo nastro d'acqua. Unità Blender = metri, pivot alla base.
Uso: Blender -b --factory-startup -P make_meshes_rive.py -- OUTDIR CARTELLA_OUT_TOSCANA
- SM_Sasso_1..3: ciottoli/massi, diametro 1 m (Scale = diametro in m)
- SM_Canna: canneto, 3 card incrociate 2,6 m; SM_Carice: ciuffo basso 0,7 m (UV v=0 in alto, 1 alla base)
- SM_ArbustoRiva: rovo/arbusto basso a cupola ~2,4 x 1,4 m
- SM_Ghiareto: banco di ghiaia 12 x 5 m lungo X (Scale = lato/8 m), bordi sotto il terreno
- SM_FiumiV3: nastro d'acqua da fiumi.csv, 5 vertici per sezione, UV0 (u = traverso 0..1, v = lungo / 4 m),
  colore vertice R = schiuma (sassi vicini + pendenza), G = portata (km² drenati, normalizzati)"""
import bpy, bmesh, math, random, sys, csv
from mathutils import Vector, noise, kdtree
a = sys.argv[sys.argv.index('--') + 1:]; OUT, SRC = a[0], a[1]
random.seed(21)
def clear():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
def mat(name): return bpy.data.materials.get(name) or bpy.data.materials.new(name)
def obj_from_bm(bm, name, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(mat(m))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); return ob
def uv_box(ob, size=1.0):
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=size); bpy.ops.object.mode_set(mode='OBJECT'); ob.select_set(False)
def export(ob, name, smooth=False):
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    if smooth: bpy.ops.object.shade_smooth()
    bpy.ops.export_scene.fbx(filepath=f'{OUT}/{name}.fbx', use_selection=True, apply_unit_scale=True, mesh_smooth_type='FACE',
                             add_leaf_bones=False, bake_space_transform=True, axis_forward='-Y', axis_up='Z', colors_type='LINEAR')
    print(name, 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons), 'verts', len(ob.data.vertices))

# --- sassi: icosfera deformata e schiacciata, base un po' interrata ---
for k, (sub, flat, rough, seed) in enumerate([(2, 0.55, 0.28, 1.3), (2, 0.7, 0.2, 4.1), (1, 0.42, 0.33, 7.7)]):
    clear(); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=0.5)
    for v in bm.verts:
        p = v.co.copy(); d = noise.noise(p * 2.2 + Vector((seed, seed, seed))) * rough + noise.noise(p * 5 + Vector((seed, 0, 0))) * rough * 0.35
        v.co = p * (1 + d); v.co.z = v.co.z * flat + 0.5 * flat * 0.65
        v.co.x *= 1.0 + 0.15 * (k - 1)
    ob = obj_from_bm(bm, f'SM_Sasso_{k + 1}', ['MAT_Pietra']); uv_box(ob, 0.6); export(ob, f'SM_Sasso_{k + 1}', smooth=True)

# --- card incrociate (canna, carice) ---
def cards(name, H, W, n, tilt, gruppi=1, spread=0.0):
    clear(); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    for gi in range(gruppi):
      gx, gy = (random.uniform(-spread, spread), random.uniform(-spread, spread)) if gi else (0.0, 0.0)
      Hs = H * (random.uniform(0.75, 1.05) if gi else 1.0)
      for i in range(n):
        H_ = Hs
        ang = math.pi * i / n + random.uniform(-0.2, 0.2) + gi * 0.7; c, s = math.cos(ang), math.sin(ang)
        ox, oy = gx + random.uniform(-0.1, 0.1) * W, gy + random.uniform(-0.1, 0.1) * W
        tx = math.sin(tilt) * H_ * random.choice([-1, 1]) * 0.3
        v = [bm.verts.new((ox - c * W / 2, oy - s * W / 2, -0.05)), bm.verts.new((ox + c * W / 2, oy + s * W / 2, -0.05)),
             bm.verts.new((ox + c * W / 2 - s * tx, oy + s * W / 2 + c * tx, H_)), bm.verts.new((ox - c * W / 2 - s * tx, oy - s * W / 2 + c * tx, H_))]
        f = bm.faces.new(v)
        for l, (uu, vv) in zip(f.loops, [(0, 1), (1, 1), (1, 0), (0, 0)]): l[uv].uv = (uu, 1 - vv)
    ob = obj_from_bm(bm, name, ['MAT_Card']); export(ob, name)
cards('SM_Canna', 2.6, 1.5, 3, 0.15, gruppi=5, spread=1.6)
cards('SM_Carice', 0.75, 0.9, 3, 0.25, gruppi=4, spread=0.8)

# --- arbusto di riva: cupola irregolare bassa ---
clear(); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
for v in bm.verts:
    p = v.co.copy(); d = noise.noise(p * 1.7 + Vector((3.3, 1.1, 0))) * 0.35
    v.co = Vector((p.x * 1.2, p.y * 1.0, max(p.z, -0.25) * 0.75)) * (1 + d); v.co.z += 0.55
ob = obj_from_bm(bm, 'SM_ArbustoRiva', ['MAT_Fogliame']); uv_box(ob, 1.5); export(ob, 'SM_ArbustoRiva', smooth=True)

# --- ghiareto: disco ellittico irregolare, centro rialzato 8 cm, bordo 30 cm sotto il terreno ---
clear(); bm = bmesh.new(); R = 18; rings = [0.0, 0.45, 0.8, 1.0]; vs = []
for ri, r in enumerate(rings):
    ring = []
    for i in range(R if r else 1):
        t = 2 * math.pi * i / R
        jit = 1 + 0.18 * noise.noise(Vector((math.cos(t) * 2, math.sin(t) * 2, 0.5))) if r else 1
        x, y = math.cos(t) * 6.0 * r * jit, math.sin(t) * 2.5 * r * jit * (1 + 0.25 * math.cos(t))
        z = 0.08 * (1 - r * r) - (0.3 if r == 1.0 else 0)
        ring.append(bm.verts.new((x, y, z)))
    vs.append(ring)
for i in range(R): bm.faces.new((vs[0][0], vs[1][i], vs[1][(i + 1) % R]))
for a_, b_ in zip(vs[1:-1], vs[2:]):
    for i in range(R): bm.faces.new((a_[i], b_[i], b_[(i + 1) % R], a_[(i + 1) % R]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
ob = obj_from_bm(bm, 'SM_Ghiareto', ['MAT_Ghiaia']); uv_box(ob, 3.0); export(ob, 'SM_Ghiareto', smooth=True)

# --- nastro d'acqua v3 ---
import json, numpy as np
META = json.load(open(f'{SRC}/meta.json')); NQ = META['N']; ZS = META['landscape_scale'][2]
img = bpy.data.images.load(f'{SRC}/heightmap_4033.png'); img.colorspace_settings.name = 'Non-Color'
HM = np.array(img.pixels[:], dtype=np.float32).reshape(NQ, NQ, -1)[::-1, :, 0]      # righe dall'alto (Y sud)
def terra(x, y):
    # quota del landscape in metri UE (bilineare sulla griglia da 4 m)
    fx, fy = min(max(x / 4.0, 0), NQ - 1.001), min(max(y / 4.0, 0), NQ - 1.001); i, j = int(fx), int(fy); u, v = fx - i, fy - j
    h = HM[j, i] * (1 - u) * (1 - v) + HM[j, i + 1] * u * (1 - v) + HM[j + 1, i] * (1 - u) * v + HM[j + 1, i + 1] * u * v
    return (h * 512.0 - 256.0) * ZS / 100.0
rows = list(csv.DictReader(open(f'{SRC}/fiumi.csv')))
sassi = list(csv.DictReader(open(f'{SRC}/pos_sasso.csv')))
kd = kdtree.KDTree(len(sassi))
for i, r in enumerate(sassi): kd.insert((float(r['X']) / 100, float(r['Y']) / 100, 0), i)
kd.balance()
# v4: niente acqua sulla strada. fiumi_tagli.csv (attraversamenti.py) elenca i punti entro la fascia della strada,
# salvo quelli sotto i ponti: si tolgono e il nastro si spezza lì
import os
TAGLI = set()
if os.path.exists(f'{SRC}/fiumi_tagli.csv'):
    TAGLI = {(int(r['Line']), int(r['Idx'])) for r in csv.DictReader(open(f'{SRC}/fiumi_tagli.csv'))}
rows = [r for r in rows if (int(r['Line']), int(r['Idx'])) not in TAGLI]
print('RIVE punti tolti', len(TAGLI))
lines = {}
for r in rows: lines.setdefault(int(r['Line']), []).append(r)
clear(); bm = bmesh.new(); uv = bm.loops.layers.uv.new(); col = bm.loops.layers.color.new('Col')
ACROSS = [(-0.62, -0.30), (-0.32, -0.04), (0.0, 0.0), (0.32, -0.04), (0.62, -0.30)]   # (frazione di larghezza, dz m)
nf = 0
for li, rr in lines.items():
    rr.sort(key=lambda r: int(r['Idx']))
    segs, cur = [], [rr[0]]
    for p_, q_ in zip(rr, rr[1:]):
        if int(q_['Idx']) - int(p_['Idx']) > 3 or any((li, x) in TAGLI for x in range(int(p_['Idx']) + 1, int(q_['Idx']))): segs.append(cur); cur = []
        cur.append(q_)
    segs.append(cur)
    for sg in segs:
        if len(sg) < 3: continue
        P = [Vector((float(r['X']) / 100, float(r['Y']) / 100, float(r['Z']) / 100)) for r in sg]
        Wd = [max(float(r['Width_m']), 0.8) * 1.6 for r in sg]          # il nastro va oltre la riva e ci si infila sotto
        A = [float(r['Km2']) for r in sg]
        s_acc = 0.0; prev_ring = None; prev_v = 0.0
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); t.z = 0; t.normalize()
            n = Vector((-t.y, t.x, 0))
            if i: s_acc += (p - P[i - 1]).length
            slope = abs(P[min(i + 1, len(P) - 1)].z - P[max(i - 1, 0)].z) / max((P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).length, 1)
            ring = []
            taper = min(1.0, 0.35 + 0.65 * min(i, len(P) - 1 - i) / 3.0)
            tc = terra(p.x, p.y)
            te = min(terra(*(p + n * (sd * 0.6 * Wd[i])).xy) for sd in (-1, 1))
            L = tc + min(max(0.55 * (te - tc), 0.05), 0.3)      # pelo dell'acqua: poco sopra il fondo, sotto le sponde
            for fr, dz in ACROSS:
                jit = 1 + 0.22 * noise.noise(Vector((s_acc / 9.0, fr * 3 + li, 0.5))) if fr else 1   # riva irregolare
                q = p + n * (fr * Wd[i] * jit * taper); q.z = L + dz
                vv = bm.verts.new(q)
                near = sum(math.exp(-d / 1.0) for _, _, d in kd.find_range((q.x, q.y, 0), 2.5))
                foam = min(1.0, near * 0.18 + min(slope * 6, 0.25))
                ring.append((vv, fr, foam))
            if prev_ring:
                for j in range(len(ACROSS) - 1):
                    f = bm.faces.new((prev_ring[j][0], ring[j][0], ring[j + 1][0], prev_ring[j + 1][0])); nf += 1
                    for l, (rv, vv_) in zip(f.loops, [(prev_ring[j], prev_v), (ring[j], s_acc / 4), (ring[j + 1], s_acc / 4), (prev_ring[j + 1], prev_v)]):
                        l[uv].uv = (rv[1] / 1.24 + 0.5, vv_)
                        g = min(1.0, math.sqrt(A[i]) / 15)
                        l[col] = (rv[2], g, 0.0, 1.0)
            prev_ring = ring; prev_v = s_acc / 4
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    if f.normal.z < 0: f.normal_flip()
ob = obj_from_bm(bm, 'SM_FiumiV3', ['MAT_Acqua']); export(ob, 'SM_FiumiV3', smooth=True)
