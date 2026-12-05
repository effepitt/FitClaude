"""Verifica degli abiti greci in passo: pose di camminata sintetiche (coscia avanti/indietro, ginocchio piegato)
sull'armatura MH del .blend prodotto da abiti_greci.py; misura quanta gamba esce dal tessuto e fa le anteprime.
Uso: Blender -b --python verifica_abiti.py -- <abiti_greci_X.blend> <prefisso_out> [render]
Uscita: righe 'VA posa ... gamba scoperta %' e, con render, <prefisso>_<posa>_<vista>.png (fronte, lato, dietro)."""
import bpy, sys, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); PRE = a[1]; RENDER = len(a) > 2
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
capi = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('SKM_') and 'Sandali' not in o.name and 'BodyMesh' not in o.name]
corpo = next(o for o in sc.objects if o.type == 'MESH' and 'BodyMesh' in o.name)
pb = arm.pose.bones
if not sc.camera:
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.9
    l = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(l); l.rotation_euler = (0.8, 0.2, 0.3); l.data.energy = 3
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
    m = bpy.data.materials.new('pelle'); m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.55, 0.38, 0.3, 1)
    corpo.data.materials.clear(); corpo.data.materials.append(m)
    try: sc.render.engine = 'BLENDER_EEVEE_NEXT'
    except TypeError: sc.render.engine = 'BLENDER_EEVEE'
def ruota(nome, gradi):
    """rotazione attorno all'asse X del mondo (piano sagittale) con perno sulla testa dell'osso"""
    b = pb[nome]; h = b.head.copy()
    R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(gradi), 4, 'X') @ Matrix.Translation(-h)
    b.matrix = R @ b.matrix; bpy.context.view_layer.update()
def azzera():
    for b in pb: b.matrix_basis = Matrix()
    bpy.context.view_layer.update()
# segno: avanti = piede verso -Y (davanti del MetaHuman)
azzera(); f0 = pb['foot_l'].head.copy(); ruota('thigh_l', 20); s = 1 if pb['foot_l'].head.y < f0.y else -1; azzera()
POSE = {'fermo': [], 'passo_sx': [('thigh_l', 32 * s), ('calf_l', -10 * s), ('thigh_r', -18 * s), ('calf_r', -35 * s)],
        'passo_dx': [('thigh_r', 32 * s), ('calf_r', -10 * s), ('thigh_l', -18 * s), ('calf_l', -35 * s)],
        'ginocchio': [('thigh_l', 45 * s), ('calf_l', -60 * s)]}
GAMBE = [g.index for g in corpo.vertex_groups if any(k in g.name for k in ('thigh', 'calf'))]
dg = bpy.context.evaluated_depsgraph_get()
for posa, rot in POSE.items():
    azzera()
    for n, g in rot: ruota(n, g)
    dg.update()
    cm = corpo.evaluated_get(dg).to_mesh(); cm.transform(corpo.matrix_world)
    V, F = [], []
    for c in capi:
        m = c.evaluated_get(dg).to_mesh(); m.transform(c.matrix_world); o = len(V)
        V += [v.co.copy() for v in m.vertices]; F += [[i + o for i in p.vertices] for p in m.polygons]
        c.evaluated_get(dg).to_mesh_clear()
    bvh = BVHTree.FromPolygons(V, F); zorlo = min(v.z for v in V)
    tot = sco = 0; zs = {}
    for v in corpo.data.vertices:
        if not any(g.group in GAMBE and g.weight > 0.3 for g in v.groups): continue
        p = cm.vertices[v.index].co; n = cm.vertices[v.index].normal
        if not (zorlo + 0.08 < p.z < 0.9): continue
        tot += 1
        hit = bvh.ray_cast(p + n * 0.002, n, 0.35)
        if hit[0] is None:
            sco += 1; k = round(p.z, 1); zs[k] = zs.get(k, 0) + 1
    corpo.evaluated_get(dg).to_mesh_clear()
    print('VA', posa, 'gamba sotto l\'orlo esposta', sco, 'su', tot, '= %.1f %%' % (100 * sco / max(tot, 1)), 'per quota', dict(sorted(zs.items())))
    if RENDER and posa != 'ginocchio':
        cam = sc.camera
        for vista, loc, r in (('fronte', (0, -6, 0.9), (math.pi / 2, 0, 0)), ('lato', (6, 0, 0.9), (math.pi / 2, 0, math.pi / 2)),
                              ('dietro', (0, 6, 0.9), (math.pi / 2, 0, math.pi))):
            cam.location = loc; cam.rotation_euler = r
            sc.render.resolution_x = 360; sc.render.resolution_y = 600
            sc.render.filepath = f'{PRE}_{posa}_{vista}.png'; bpy.ops.render.render(write_still=True)
