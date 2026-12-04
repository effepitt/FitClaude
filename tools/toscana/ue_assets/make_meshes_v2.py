"""Mesh v2 (borghi, ripariali, annesso, ponte). Moduli da 1 m con pivot alla base: in UE scala = SX/100, SY/100, SZ/100.
Uso: Blender -b --factory-startup -P make_meshes_v2.py -- OUTDIR"""
import bpy, bmesh, math, random, sys
from mathutils import Vector, noise
sys.path.insert(0, __file__.rsplit('/', 1)[0])
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(7)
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
    bpy.ops.export_scene.fbx(filepath=f'{OUT}/{name}.fbx', use_selection=True, apply_unit_scale=True, mesh_smooth_type='FACE', add_leaf_bones=False, bake_space_transform=True, axis_forward='-Y', axis_up='Z')
    print(name, 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
def box(bm, x0, x1, y0, y1, z0, z1, mi=0, top=True, bottom=False):
    v = [bm.verts.new(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    q = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    if top: q.append((4, 5, 6, 7))
    if bottom: q.append((3, 2, 1, 0))
    for f in q: bm.faces.new([v[i] for i in f]).material_index = mi
def roof_hip(bm, x0, x1, y0, y1, z0, z1, o, ridge_frac=0.35, mi=1):
    e = [bm.verts.new(p) for p in [(x0 - o, y0 - o, z0), (x1 + o, y0 - o, z0), (x1 + o, y1 + o, z0), (x0 - o, y1 + o, z0)]]
    w, d = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if w >= d:
        r = [bm.verts.new((x0 + d * ridge_frac, cy, z1)), bm.verts.new((x1 - d * ridge_frac, cy, z1))]
        fs = [(e[0], e[1], r[1], r[0]), (e[2], e[3], r[0], r[1]), (e[1], e[2], r[1]), (e[3], e[0], r[0])]
    else:
        r = [bm.verts.new((cx, y0 + w * ridge_frac, z1)), bm.verts.new((cx, y1 - w * ridge_frac, z1))]
        fs = [(e[1], e[2], r[1], r[0]), (e[3], e[0], r[0], r[1]), (e[0], e[1], r[0]), (e[2], e[3], r[1])]
    for f in fs: bm.faces.new(f).material_index = mi
    bm.faces.new((e[3], e[2], e[1], e[0])).material_index = mi
def roof_gable_y(bm, x0, x1, y0, y1, z0, z1, o, mi_roof=1, mi_wall=0):
    cx = (x0 + x1) / 2
    a = [bm.verts.new(p) for p in [(x0 - o, y0 - o, z0), (x1 + o, y0 - o, z0), (x1 + o, y1 + o, z0), (x0 - o, y1 + o, z0), (cx, y0 - o, z1), (cx, y1 + o, z1)]]
    bm.faces.new((a[0], a[3], a[5], a[4])).material_index = mi_roof
    bm.faces.new((a[2], a[1], a[4], a[5])).material_index = mi_roof
    t = [bm.verts.new(p) for p in [(x0, y0, z0), (x1, y0, z0), (cx, y0, z1 - 0.01), (x0, y1, z0), (x1, y1, z0), (cx, y1, z1 - 0.01)]]
    bm.faces.new((t[0], t[1], t[2])).material_index = mi_wall
    bm.faces.new((t[4], t[3], t[5])).material_index = mi_wall
def pyramid(bm, x0, x1, y0, y1, z0, z1, o, mi=1):
    e = [bm.verts.new(p) for p in [(x0 - o, y0 - o, z0), (x1 + o, y0 - o, z0), (x1 + o, y1 + o, z0), (x0 - o, y1 + o, z0)]]
    t = bm.verts.new(((x0 + x1) / 2, (y0 + y1) / 2, z1))
    for i in range(4): bm.faces.new((e[i], e[(i + 1) % 4], t)).material_index = mi
SW = ['MAT_Pietra', 'MAT_Coppi']
# casa: muri 0..0.80, tetto a padiglione 0.80..1.0 (pianta 1x1 m)
clear(); bm = bmesh.new(); box(bm, -.5, .5, -.5, .5, -0.05, 0.80, top=False); roof_hip(bm, -.5, .5, -.5, .5, 0.78, 1.0, 0.04)
ob = obj_from_bm(bm, 'SM_B_Casa', SW); uv_box(ob, 1.0); export(ob, 'SM_B_Casa')
# chiesa (e cappella): navata lunga su Y, muri 0..0.72, tetto a capanna fino a 1.0, facciata a salienti semplice
clear(); bm = bmesh.new(); box(bm, -.5, .5, -.5, .5, -0.05, 0.72, top=False); roof_gable_y(bm, -.5, .5, -.5, .5, 0.72, 1.0, 0.02)
ob = obj_from_bm(bm, 'SM_B_Chiesa', SW); uv_box(ob, 1.0); export(ob, 'SM_B_Chiesa')
# campanile: fusto 0..0.82, cella campanaria (aperture simulate con fascia rientrata) 0.82..0.9, cuspide piramidale
clear(); bm = bmesh.new(); box(bm, -.5, .5, -.5, .5, -0.03, 0.80, top=False); box(bm, -.44, .44, -.44, .44, 0.80, 0.88, top=False)
box(bm, -.52, .52, -.52, .52, 0.88, 0.91, top=False, bottom=True); pyramid(bm, -.5, .5, -.5, .5, 0.91, 1.0, 0.0)
ob = obj_from_bm(bm, 'SM_B_Campanile', SW); uv_box(ob, 1.0); export(ob, 'SM_B_Campanile')
# torre: fusto con beccatelli (aggetto) e merli
clear(); bm = bmesh.new(); box(bm, -.5, .5, -.5, .5, -0.03, 0.90, top=False); box(bm, -.56, .56, -.56, .56, 0.90, 0.95, bottom=True)
for i in range(4):
    for s in (-1, 1):
        c = s * 0.36
        box(bm, c - .1, c + .1, -.56, -.46, 0.95, 1.0) if True else None
        box(bm, c - .1, c + .1, .46, .56, 0.95, 1.0)
        box(bm, -.56, -.46, c - .1, c + .1, 0.95, 1.0); box(bm, .46, .56, c - .1, c + .1, 0.95, 1.0)
    break
ob = obj_from_bm(bm, 'SM_B_Torre', ['MAT_Pietra']); uv_box(ob, 1.0); export(ob, 'SM_B_Torre')
# mura: tratto con merli (12.5 x 2.2 x 8 m tipici)
clear(); bm = bmesh.new(); box(bm, -.5, .5, -.5, .5, -0.1, 0.9)
for k in range(5):
    x = -0.5 + 0.1 + k * 0.2; box(bm, x - 0.05, x + 0.05, -.5, .5, 0.9, 1.0)
ob = obj_from_bm(bm, 'SM_B_Mura', ['MAT_Pietra']); uv_box(ob, 1.0); export(ob, 'SM_B_Mura')
# annesso/fienile 9 x 6 x 5 m (pivot base), tetto a capanna, metri reali (scala ~1)
clear(); bm = bmesh.new(); box(bm, -4.5, 4.5, -3, 3, -0.8, 3.8, top=False); roof_gable_y(bm, -4.5, 4.5, -3, 3, 3.8, 5.3, 0.4)
ob = obj_from_bm(bm, 'SM_Annesso', SW); uv_box(ob, 3.0); export(ob, 'SM_Annesso')
# ponte in pietra: luce 6 m lungo X (direzione della strada), larghezza 11 m, parapetti; arco sotto
clear(); bm = bmesh.new()
box(bm, -3.4, 3.4, -5.5, 5.5, -0.7, 0.05, bottom=True)
box(bm, -3.4, 3.4, -5.6, -5.1, 0.05, 0.95); box(bm, -3.4, 3.4, 5.1, 5.6, 0.05, 0.95)
for s in (-1, 1): box(bm, s * 3.4 - 0.6, s * 3.4 + 0.6, -5.6, 5.6, -5.0, 0.05, top=False)
# intradosso ad arco (semicerchio ribassato)
n = 8; prev = None
for i in range(n + 1):
    a = math.pi * i / n; x = -3.0 * math.cos(a); z = -0.7 - 2.2 * (1 - math.sin(a))
    p = (bm.verts.new((x, -5.5, z)), bm.verts.new((x, 5.5, z)))
    if prev: bm.faces.new((prev[0], prev[1], p[1], p[0])).material_index = 0
    prev = p
ob = obj_from_bm(bm, 'SM_Ponte', ['MAT_Pietra']); uv_box(ob, 2.0); export(ob, 'SM_Ponte')
# pioppo cipressino: colonnare chiaro, ~22 m
def lathe(bm, profile, sides, mi, jitter=0.0, seed=0):
    rings = []
    for (z, r) in profile:
        ring = []
        for i in range(sides):
            a = 2 * math.pi * i / sides; p = Vector((math.cos(a) * r, math.sin(a) * r, z))
            if jitter and r > 0.05:
                d = noise.noise(p * 0.5 + Vector((seed, seed, 0))); p.x *= 1 + jitter * d; p.y *= 1 + jitter * d
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(sides): bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i])).material_index = mi
    bm.faces.new(rings[-1]).material_index = mi
clear(); bm = bmesh.new(); lathe(bm, [(-0.3, 0.25), (2.5, 0.2)], 6, 0)
lathe(bm, [(2.0, 0.9), (5, 1.7), (9, 2.0), (13, 1.8), (17, 1.3), (20, 0.7), (22, 0.1)], 8, 1, jitter=0.25, seed=3)
ob = obj_from_bm(bm, 'SM_Pioppo', ['MAT_Corteccia', 'MAT_Fogliame']); uv_box(ob, 3.0); export(ob, 'SM_Pioppo', smooth=True)
# salice: chioma larga e bassa, ricadente, ~10 m
clear(); bm = bmesh.new(); lathe(bm, [(-0.3, 0.35), (2.8, 0.3)], 6, 0)
lathe(bm, [(1.2, 2.8), (2.5, 4.6), (4.5, 5.2), (6.5, 4.6), (8.3, 3.2), (9.5, 1.5), (10.0, 0.2)], 10, 1, jitter=0.3, seed=9)
ob = obj_from_bm(bm, 'SM_Salice', ['MAT_Corteccia', 'MAT_Fogliame']); uv_box(ob, 3.0); export(ob, 'SM_Salice', smooth=True)
