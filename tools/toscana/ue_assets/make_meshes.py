"""Mesh leggere (mobile) per lo scenario Toscana. Uso: Blender -b -P make_meshes.py -- OUTDIR"""
import bpy, bmesh, math, random, sys
from mathutils import Vector, noise
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(5)

def clear():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)

def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)

def obj_from_bm(bm, name, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(mat(m))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); return ob

def uv_box(ob, size=2.0):
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=size); bpy.ops.object.mode_set(mode='OBJECT'); ob.select_set(False)

def lathe(bm, profile, sides, mat_index, jitter=0.0, seed=0, z0=0):
    """profile: lista (z, r). Restituisce facce."""
    rings = []
    for (z, r) in profile:
        ring = []
        for i in range(sides):
            a = 2 * math.pi * i / sides
            p = Vector((math.cos(a) * r, math.sin(a) * r, z + z0))
            if jitter and r > 0.05:
                d = noise.noise(p * 0.6 + Vector((seed, seed, 0)))
                p.x *= 1 + jitter * d; p.y *= 1 + jitter * d
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(sides):
            f = bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i])); f.material_index = mat_index
    top = bm.faces.new(rings[-1]); top.material_index = mat_index
    return rings

def blob(bm, center, radius, scale, subdiv, mat_index, jitter, seed):
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    for v in res['verts']:
        d = noise.noise(v.co * (1.2 / radius) + Vector((seed, 0, 0)))
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2])) * (1 + jitter * d) + Vector(center)
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = mat_index

def export(ob, name):
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.shade_smooth() if name.startswith('SM_Albero') or name in ('SM_Olivo','SM_Quercia','SM_Cipresso') else None
    bpy.ops.export_scene.fbx(filepath=f'{OUT}/{name}.fbx', use_selection=True, apply_unit_scale=True, mesh_smooth_type='FACE', add_leaf_bones=False, bake_space_transform=True, axis_forward='-Y', axis_up='Z')
    print(name, 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))

# --- Cipresso italiano: fuso affusolato 15 m, raggio max 1.25 m a ~30%
clear(); bm = bmesh.new()
lathe(bm, [(0, 0.18), (1.0, 0.16)], 6, 0)
prof = [(0.8, 0.6), (2.0, 1.1), (4.0, 1.25), (6.5, 1.15), (9.0, 0.9), (11.5, 0.6), (13.5, 0.32), (14.6, 0.12), (15.0, 0.02)]
lathe(bm, prof, 10, 1, jitter=0.18, seed=1)
ob = obj_from_bm(bm, 'SM_Cipresso', ['MAT_Corteccia', 'MAT_Fogliame']); uv_box(ob, 2.0); export(ob, 'SM_Cipresso')

# --- Olivo: tronco contorto 1.6 m + chioma larga argentea
clear(); bm = bmesh.new()
lathe(bm, [(0, 0.35), (0.6, 0.25), (1.4, 0.22), (2.0, 0.15)], 6, 0, jitter=0.4, seed=3)
for k in range(3):
    a = k * 2.1; blob(bm, (math.cos(a) * 1.0, math.sin(a) * 1.0, 3.0 + 0.3 * k), 1.6, (1.0, 1.0, 0.7), 2, 1, 0.35, 10 + k)
blob(bm, (0, 0, 3.6), 1.5, (1.1, 1.1, 0.7), 1, 1, 0.3, 20)
ob = obj_from_bm(bm, 'SM_Olivo', ['MAT_Corteccia', 'MAT_Fogliame']); uv_box(ob, 2.0); export(ob, 'SM_Olivo')

# --- Quercia / roverella isolata nei campi: 11 m, chioma ampia
clear(); bm = bmesh.new()
lathe(bm, [(0, 0.6), (0.5, 0.45), (3.5, 0.38), (5.5, 0.25)], 8, 0, jitter=0.15, seed=4)
for k, (x, y, z, r) in enumerate([(0, 0, 8.0, 4.0), (3.0, 1.0, 6.8, 3.0), (-2.6, 1.8, 7.0, 3.0), (0.5, -3.0, 6.6, 3.0), (-1.0, -0.5, 9.8, 2.8)]):
    blob(bm, (x, y, z), r, (1, 1, 0.75), 2, 1, 0.3, 30 + k)
ob = obj_from_bm(bm, 'SM_Quercia', ['MAT_Corteccia', 'MAT_Fogliame']); uv_box(ob, 3.0); export(ob, 'SM_Quercia')

# --- Albero del bosco (leccio/roverella ceduo): 8 m, chioma compatta, pochissimi triangoli
clear(); bm = bmesh.new()
lathe(bm, [(0, 0.25), (3.0, 0.15)], 5, 0)
blob(bm, (0, 0, 5.2), 2.6, (1, 1, 1.0), 2, 1, 0.35, 50)
blob(bm, (1.2, 0.4, 4.2), 1.8, (1, 1, 0.8), 1, 1, 0.35, 51)
ob = obj_from_bm(bm, 'SM_AlberoBosco', ['MAT_Corteccia', 'MAT_Fogliame']); uv_box(ob, 3.0); export(ob, 'SM_AlberoBosco')

# --- Casale toscano: corpo principale 16x9x7.5 m + torretta colombaia 4x4x11 + annesso 8x7x4.5, tetti a coppi (pendenza bassa)
clear(); bm = bmesh.new()
def box_roof(cx, cy, w, d, h, rh, along_x=True):
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    v = [bm.verts.new(p) for p in [(x0, y0, -1.0), (x1, y0, -1.0), (x1, y1, -1.0), (x0, y1, -1.0), (x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)]]
    for q in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]: bm.faces.new([v[i] for i in q]).material_index = 0
    o = 0.5  # sporto
    e = [bm.verts.new(p) for p in [(x0 - o, y0 - o, h - 0.15), (x1 + o, y0 - o, h - 0.15), (x1 + o, y1 + o, h - 0.15), (x0 - o, y1 + o, h - 0.15)]]
    if along_x:  # padiglione: colmo lungo X
        r = [bm.verts.new((x0 + d * 0.35, cy, h + rh)), bm.verts.new((x1 - d * 0.35, cy, h + rh))]
        faces = [(e[0], e[1], r[1], r[0]), (e[2], e[3], r[0], r[1]), (e[1], e[2], r[1]), (e[3], e[0], r[0])]
    else:
        r = [bm.verts.new((cx, cy, h + rh))]; faces = [(e[0], e[1], r[0]), (e[1], e[2], r[0]), (e[2], e[3], r[0]), (e[3], e[0], r[0])]
    for f in faces: bm.faces.new(f).material_index = 1
    bm.faces.new((e[3], e[2], e[1], e[0])).material_index = 1  # sottotetto
box_roof(0, 0, 16, 9, 7.5, 2.0)
box_roof(-6.5, -1.0, 4.2, 4.2, 11.0, 1.4, along_x=False)
box_roof(11.5, 1.0, 8, 7, 4.5, 1.6)
ob = obj_from_bm(bm, 'SM_Casale', ['MAT_Pietra', 'MAT_Coppi']); uv_box(ob, 3.0); export(ob, 'SM_Casale')

# --- Rotoballa: cilindro r 0.75, lungo 1.2, asse orizzontale (Y), pivot al centro
clear(); bm = bmesh.new()
res = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.75, radius2=0.75, depth=1.2)
bmesh.ops.rotate(bm, verts=res['verts'], cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(math.pi / 2, 3, 'X'))
ob = obj_from_bm(bm, 'SM_Rotoballa', ['MAT_Fieno']); uv_box(ob, 1.5); export(ob, 'SM_Rotoballa')
