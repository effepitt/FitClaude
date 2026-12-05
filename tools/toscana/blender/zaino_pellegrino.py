"""Zaino del pellegrino: "Backpack for a wandering wizard" (a9908244, Fab, CC-BY) ridotto per iPad.
Uso: Blender -b --python zaino_pellegrino.py -- <in.glb> <out.glb> <rot_z_gradi> [tris]
Unisce le mesh, ruota di rot_z attorno a Z perché le cinghie guardino -Y, scala a 55 cm di altezza,
porta l'origine al centro della faccia con le cinghie, decima a ~tris triangoli e riduce le texture a 1024 px."""
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index('--') + 1:]
src, dst, rz = a[0], a[1], float(a[2]); tris = int(a[3]) if len(a) > 3 else 6000
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
print('ZA meshes', len(ms), 'tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ms))
for o in bpy.context.scene.objects: o.select_set(o in ms)
bpy.context.view_layer.objects.active = ms[0]
bpy.ops.object.join(); ob = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
for o in list(bpy.context.scene.objects):
    if o != ob: bpy.data.objects.remove(o)
ob.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
ob.data.transform(mathutils.Matrix.Rotation(math.radians(rz), 4, 'Z'))
bb = [ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box]
mn = mathutils.Vector([min(v[i] for v in bb) for i in range(3)]); mx = mathutils.Vector([max(v[i] for v in bb) for i in range(3)])
print('ZA dim prima', [round(x, 3) for x in (mx - mn)])
s = 0.55 / (mx.z - mn.z)
ob.data.transform(mathutils.Matrix.Scale(s, 4) @ mathutils.Matrix.Translation((-(mn.x + mx.x) / 2, -mn.y, -(mn.z + mx.z) / 2)))
n0 = sum(len(p.vertices) - 2 for p in ob.data.polygons)
if n0 > tris:
    d = ob.modifiers.new('dec', 'DECIMATE'); d.ratio = tris / n0
    bpy.ops.object.modifier_apply(modifier='dec')
print('ZA tris', n0, '->', sum(len(p.vertices) - 2 for p in ob.data.polygons), 'dim', [round(x, 3) for x in ob.dimensions], 'mat', [m.name for m in ob.data.materials])
# un solo materiale: il colore di tutti i 25 materiali originali cotto su un atlante 1024 (UV nuove)
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
uv0 = ob.data.uv_layers[0]; uvb = ob.data.uv_layers.new(name='bake')
ob.data.uv_layers.active = uvb; uv0.active_render = True
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004); bpy.ops.object.mode_set(mode='OBJECT')
img = bpy.data.images.new('T_Zaino_D', 1024, 1024)
for m in ob.data.materials:
    nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = img
    for x in nt.nodes: x.select = False
    n.select = True; nt.nodes.active = n
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.margin = 4
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
img.filepath_raw = dst.replace('.glb', '_D.png'); img.file_format = 'PNG'; img.save()
m = bpy.data.materials.new('M_Zaino'); m.use_nodes = True
b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = 0.8
t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img
m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
ob.data.materials.clear(); ob.data.materials.append(m)
for u in [u for u in ob.data.uv_layers if u.name != 'bake']: ob.data.uv_layers.remove(u)
ob.data.uv_layers['bake'].active_render = True
print('ZA bake ok', len(ob.data.uv_layers))
ob.name = 'SM_Zaino'
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=85)
