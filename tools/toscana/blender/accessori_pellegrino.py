"""Accessori low-poly del pellegrino della Francigena: cappello a tesa larga e bastone.
Uso: Blender -b --python accessori_pellegrino.py -- <cartella_uscita>
Esporta SM_Cappello.glb (origine = punto d'appoggio sulla testa) e SM_Bastone.glb (origine = impugnatura a 72 cm dalla punta,
asse del bastone lungo Z). Pochi triangoli e materiali a colore pieno: pensati per iPad."""
import bpy, bmesh, sys, math, os
out = sys.argv[sys.argv.index('--') + 1]
os.makedirs(out, exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(nome, rgb, rough):
    m = bpy.data.materials.new(nome); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    return m

def lathe(nome, profilo, seg):
    """profilo: lista (raggio, z) dal basso all'alto; rivoluzione attorno a Z."""
    bm = bmesh.new(); anelli = []
    for r, z in profilo:
        if r == 0:
            anelli.append([bm.verts.new((0, 0, z))]); continue
        anelli.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(anelli, anelli[1:]):
        if len(a) == 1:
            for i in range(seg): bm.faces.new((a[0], b[i], b[(i + 1) % seg]))
        elif len(b) == 1:
            for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[0]))
        else:
            for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    me = bpy.data.meshes.new(nome); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nome, me); bpy.context.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    return ob

def esporta(ob, file):
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, file), use_selection=True, export_format='GLB')
    print('ACC', file, 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))

# Cappello di feltro a tesa larga: tesa leggermente spiovente, cupola con fascia
reset()
c = lathe('SM_Cappello', [(0.215, -0.018), (0.20, -0.008), (0.16, 0.0), (0.105, 0.002), (0.104, 0.03), (0.1, 0.075),
                          (0.085, 0.105), (0.055, 0.118), (0, 0.12)], 16)
c.data.materials.append(mat('M_Feltro', (0.30, 0.22, 0.14), 0.9))
# fascia scura: le facce tra z 0.002 e 0.03
fascia = mat('M_Fascia', (0.09, 0.07, 0.05), 0.7); c.data.materials.append(fascia)
for p in c.data.polygons:
    zs = [c.data.vertices[v].co.z for v in p.vertices]
    if min(zs) >= 0.0015 and max(zs) <= 0.031: p.material_index = 1
esporta(c, 'SM_Cappello.glb')

# Bastone di castagno: 1.45 m, punta in basso, pomello in alto; origine all'impugnatura, 72 cm sopra la punta
# (altezza del pugno a braccio disteso): in BP_Camminata il bastone ruota attorno al pugno restando quasi verticale
reset()
g = -0.72
b = lathe('SM_Bastone', [(0, g), (0.009, g + 0.02), (0.013, g + 0.06), (0.0145, g + 0.6), (0.0155, g + 1.0), (0.016, g + 1.3),
                         (0.022, g + 1.36), (0.024, g + 1.41), (0.018, g + 1.44), (0, g + 1.45)], 7)
b.data.materials.append(mat('M_Castagno', (0.24, 0.15, 0.08), 0.75))
esporta(b, 'SM_Bastone.glb')
