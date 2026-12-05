"""Manufatti leggeri per iPad (FBX in metri, pivot alla base). Uso: Blender -b --factory-startup -P manufatti.py -- OUTDIR
- SM_Imbocco: imbocco di tombino in pietra. Muro di testa 3,2 m (asse Y) spesso 0,5 m (asse X, la faccia vista
  guarda +X), da -1,5 a +0,7 m, cimasa sporgente, due muri d'ala inclinati, bocca ad arco scura (materiale 1).
- Elementi di facciata dei borghi (pivot al centro in basso, faccia vista verso +X, spessore che sporge dal muro):
  SM_F_Porta (portone in legno 1,3 x 2,4 m con cornice in pietra), SM_F_Finestra (0,9 x 1,3 m: cornice in pietra,
  davanzale, persiane aperte ai lati, vetro scuro), SM_F_Vaso (vaso di coccio con pianta, 0,35 m).
  Materiali: 0 pietra, 1 scuro (vetro/bocca), 2 legno, 3 persiane (tinta per istanza), 4 coccio, 5 foglie."""
import bpy, bmesh, math, sys
OUT = sys.argv[sys.argv.index('--') + 1]
def clear():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
def mat(n): return bpy.data.materials.get(n) or bpy.data.materials.new(n)
MATS = ['MAT_Pietra', 'MAT_Scuro', 'MAT_Legno', 'MAT_Persiane', 'MAT_Coccio', 'MAT_Foglie']
def obj(bm, name, nm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in MATS[:nm]: me.materials.append(mat(m))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); return ob
def uv_box(ob, size):
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=size); bpy.ops.object.mode_set(mode='OBJECT'); ob.select_set(False)
def export(ob, name):
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=f'{OUT}/{name}.fbx', use_selection=True, apply_unit_scale=True, mesh_smooth_type='FACE',
                             add_leaf_bones=False, bake_space_transform=True, axis_forward='-Y', axis_up='Z')
    print('MF', name, 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
def box(bm, x0, x1, y0, y1, z0, z1, mi=0, faces='nsewtb'):
    v = [bm.verts.new(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    q = {'s': (0, 1, 5, 4), 'e': (1, 2, 6, 5), 'n': (2, 3, 7, 6), 'w': (3, 0, 4, 7), 't': (4, 5, 6, 7), 'b': (3, 2, 1, 0)}
    for k in faces: bm.faces.new([v[i] for i in q[k]]).material_index = mi
def arco(x, yc, zb, r, h, n=8):
    """profilo di una bocca: rettangolo fino a zb + h, poi semicerchio di raggio r (punti nel piano x)"""
    pts = [(x, yc + r, zb), (x, yc + r, zb + h)]
    for i in range(1, n): a = math.pi * i / n; pts.append((x, yc + r * math.cos(a), zb + h + r * math.sin(a)))
    return pts + [(x, yc - r, zb + h), (x, yc - r, zb)]
def muro_con_buco(bm, x, y0, y1, z0, z1, r, zb, hb, n=8, mi=0):
    """faccia piana a x (vista da +X) con una bocca: rettangolo largo 2r da zb a zb+hb e arco di raggio r sopra.
    Ritorna i vertici del contorno della bocca (da y=+r alla base, su per l'arco, fino a y=-r alla base)."""
    zc = zb + hb; zt = zc + r
    def q(pts):
        bm.faces.new([bm.verts.new(p) for p in pts]).material_index = mi
    q([(x, y0, z0), (x, -r, z0), (x, -r, z1), (x, y0, z1)])          # fascia sinistra (y < -r)
    q([(x, r, z0), (x, y1, z0), (x, y1, z1), (x, r, z1)])            # fascia destra
    q([(x, -r, zt), (x, r, zt), (x, r, z1), (x, -r, z1)])            # sopra l'arco
    q([(x, -r, z0), (x, r, z0), (x, r, zb), (x, -r, zb)])            # sotto la bocca
    arc = [(x, r * math.cos(math.pi * i / n), zc + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for i in range(n):                                                  # pennacchi: ventagli dagli angoli in alto
        c = (x, r, zt) if i < n // 2 else (x, -r, zt)
        q([arc[i], c, arc[i + 1]] if i < n // 2 else [arc[i], c, arc[i + 1]])
    return [bm.verts.new(p) for p in [(x, r, zb)] + arc + [(x, -r, zb)]]

# ---------------- SM_Imbocco
clear(); bm = bmesh.new()
r, zb, hb = 0.6, -0.55, 0.25
inn = muro_con_buco(bm, 0.0, -1.6, 1.6, -1.5, 0.7, r, zb, hb)
buco = [v.co.copy() for v in inn]
box(bm, -0.5, 0.0, -1.6, 1.6, -1.5, 0.7, 0, 'nst')                        # spessore del muro (retro nascosto nel terreno)
box(bm, -0.55, 0.08, -1.7, 1.7, 0.7, 0.85, 0, 'nsewt')                     # cimasa
# canna del tombino: tubo scuro che rientra di 1,2 m
back = [bm.verts.new((-1.2, p.y, p.z)) for p in buco]
for i in range(-1, len(buco) - 1):           # -1: anche il fondo del condotto
    bm.faces.new((inn[i], inn[i + 1], back[i + 1], back[i])).material_index = 1
bm.faces.new(back[::-1]).material_index = 1
for s in (-1, 1):                                                         # muri d'ala aperti di 35 gradi
    a = math.radians(35); y0 = s * 1.6; dx, dy = math.cos(a) * 1.4, s * math.sin(a) * 1.4
    v = [bm.verts.new(p) for p in [(0, y0, -1.5), (dx, y0 + dy, -1.5), (dx, y0 + dy, 0.2), (0, y0, 0.7)]]
    w = [bm.verts.new((p.co.x, p.co.y + s * 0.4, p.co.z)) for p in v]
    for f in [(v[0], v[1], v[2], v[3]), (w[3], w[2], w[1], w[0]), (v[3], v[2], w[2], w[3]), (v[1], w[1], w[2], v[2])]:
        bm.faces.new(f if s > 0 else f[::-1]).material_index = 0
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
ob = obj(bm, 'SM_Imbocco', 2); uv_box(ob, 1.0); export(ob, 'SM_Imbocco')

# ---------------- SM_F_Porta: portone 1,3 x 2,4 con arco ribassato e cornice in pietra, sporge 0,12 m dal muro
clear(); bm = bmesh.new()
box(bm, 0.0, 0.12, -0.85, -0.65, 0.0, 2.75, 0, 'nsewt'); box(bm, 0.0, 0.12, 0.65, 0.85, 0.0, 2.75, 0, 'nsewt')
box(bm, 0.0, 0.14, -0.9, 0.9, 2.55, 2.85, 0, 'nsewtb')                     # architrave
box(bm, 0.0, 0.05, -0.65, 0.65, 0.0, 2.55, 2, 'e')                         # anta in legno (rientrata)
for k in range(4):                                                          # doghe/riquadri in rilievo
    z = 0.2 + k * 0.58; box(bm, 0.05, 0.08, -0.55, -0.05, z, z + 0.45, 2, 'nsewt'); box(bm, 0.05, 0.08, 0.05, 0.55, z, z + 0.45, 2, 'nsewt')
box(bm, 0.0, 0.25, -0.9, 0.9, -0.02, 0.06, 0, 'nsewt')                     # soglia
ob = obj(bm, 'SM_F_Porta', 3); uv_box(ob, 0.6); export(ob, 'SM_F_Porta')

# ---------------- SM_F_Finestra: 0,9 x 1,3, base a z 0 (davanzale), persiane aperte
clear(); bm = bmesh.new()
box(bm, 0.0, 0.03, -0.45, 0.45, 0.0, 1.3, 1, 'e')                           # vetro scuro
box(bm, 0.03, 0.05, -0.02, 0.02, 0.0, 1.3, 2, 'nsewt'); box(bm, 0.03, 0.05, -0.45, 0.45, 0.62, 0.66, 2, 'nsewtb')   # telaio
box(bm, 0.0, 0.1, -0.57, -0.45, 0.0, 1.42, 0, 'nsewt'); box(bm, 0.0, 0.1, 0.45, 0.57, 0.0, 1.42, 0, 'nsewt')         # stipiti
box(bm, 0.0, 0.11, -0.57, 0.57, 1.3, 1.45, 0, 'nsewtb')                    # architrave
box(bm, 0.0, 0.2, -0.62, 0.62, -0.08, 0.0, 0, 'nsewtb')                    # davanzale
for s in (-1, 1):                                                           # persiane aperte contro il muro, a lamelle
    y0, y1 = (0.6, 1.05) if s > 0 else (-1.05, -0.6)
    box(bm, 0.0, 0.035, y0, y1, 0.0, 1.32, 3, 'nsewt')
    for k in range(10):
        z = 0.08 + k * 0.125; box(bm, 0.035, 0.05, y0 + 0.04, y1 - 0.04, z, z + 0.05, 3, 'et')
ob = obj(bm, 'SM_F_Finestra', 4); uv_box(ob, 0.5); export(ob, 'SM_F_Finestra')

# ---------------- SM_F_Vaso: vaso di coccio con pianta (geranio stilizzato)
clear(); bm = bmesh.new()
n = 8; prof = [(0.0, 0.10), (0.24, 0.14), (0.27, 0.16), (0.30, 0.16)]
rings = []
for z, rr in prof:
    rings.append([bm.verts.new((rr * math.cos(2 * math.pi * i / n), rr * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
for a_, b_ in zip(rings, rings[1:]):
    for i in range(n): bm.faces.new((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i])).material_index = 4
bm.faces.new(rings[0][::-1]).material_index = 4
ico = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.22)
for v in ico['verts']: v.co.z = v.co.z * 0.8 + 0.42
for f in {f for v in ico['verts'] for f in v.link_faces}: f.material_index = 5
ob = obj(bm, 'SM_F_Vaso', 6); uv_box(ob, 0.3); export(ob, 'SM_F_Vaso')
