"""Abiti greci per MetaHuman, da "Roman style outfits" (a9908244, Fab, CC-BY 4.0).
Uso: Blender -b --python abiti_greci.py -- <roman_style_outfits.glb> <corpo.fbx> <M|F> <cartella_out> [anteprima]
  M = himation del filosofo (drappo della toga sulla spalla sinistra + parte bassa della tunica come
      avvolgimento dai fianchi, niente tunica sopra: petto e spalla destra scoperti) + sandali.
  F = chitone lungo (Dress 2 + risvolto Top 2) + sandali.
Il capo viene scalato/allineato al corpo MetaHuman esportato da UE (spalle come riferimento), spinto
fuori dove il corpo lo attraversa, alleggerito per iPad, ricolorato in toni naturali tenui con un
solo materiale e texture cotta 1024, e pesato sullo scheletro MH copiando i pesi dal corpo.
Esporta FBX (armatura MH + mesh) per l'import come SkeletalMesh su metahuman_base_skel."""
import bpy, bmesh, sys, math, os
import mathutils
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index('--') + 1:]
GLB, FBX, SESSO, OUT = a[0], a[1], a[2], a[3]
ANTEPRIMA = len(a) > 4
os.makedirs(OUT, exist_ok=True)

CAPI = {
    'M': {'Himation': {'parti': ['Toga_8', 'Tunic_2'], 'taglio': ('Tunic_2', 1.02), 'tris': 9000,
                       'base': (0.42, 0.37, 0.28), 'bordo': (0.20, 0.13, 0.08)},
          'centro': 0.0, 'spalle': ['Tunic_2']},
    'F': {'Chitone': {'parti': ['Dress 2_4', 'Top 2_7'], 'taglio': None, 'tris': 9000,
                      'base': (0.52, 0.47, 0.37), 'bordo': (0.36, 0.17, 0.10)},
          'centro': 1.0, 'spalle': ['Top 2_7', 'Dress 2_4']},
}[SESSO]
SANDALI = {'parti': ['Sandals_1'], 'tris': 2400}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
prima = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=FBX)
nuovi = set(bpy.data.objects) - prima
corpo = next(o for o in nuovi if o.type == 'MESH')
arm = next(o for o in nuovi if o.type == 'ARMATURE')
dg = bpy.context.evaluated_depsgraph_get()
cm = corpo.evaluated_get(dg).to_mesh(); cm.transform(corpo.matrix_world)
CV = [v.co.copy() for v in cm.vertices]
bvh = BVHTree.FromPolygons(CV, [p.vertices[:] for p in cm.polygons])


def unisci(nomi, nome):
    """Copia (world space) delle mesh figlie degli empty `nomi`, unite in un unico oggetto."""
    obs = []
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.parent and o.parent.name in nomi:
            c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
            c.parent = None; c.matrix_world = o.matrix_world.copy(); c['parte'] = o.parent.name
            obs.append(c)
    for o in obs:
        o.data.transform(o.matrix_world); o.matrix_world = Matrix()
        at = o.data.attributes.new('parte_' + o['parte'].split('_')[0].replace(' ', ''), 'BOOLEAN', 'POINT')
        at.data.foreach_set('value', [True] * len(o.data.vertices))
    for o in bpy.context.scene.objects: o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join(); ob = bpy.context.view_layer.objects.active; ob.name = nome
    return ob


def zona(vs, cx):
    return [v for v in vs if 0.13 < abs(v.x - cx) < 0.21]


# --- scala e allineamento sulle spalle -------------------------------------------------------
gv = []
for o in bpy.data.objects:
    if o.type == 'MESH' and o.parent and o.parent.name in CAPI['spalle']:
        gv += [o.matrix_world @ v.co for v in o.data.vertices]
gz = zona(gv, CAPI['centro']); gs = max(v.z for v in gz)
gtop = [v for v in gz if v.z > gs - 0.03]; gy = sum(v.y for v in gtop) / len(gtop)
bz = zona(CV, 0.0); bs = max(v.z for v in bz)
btop = [v for v in bz if v.z > bs - 0.03]; by = sum(v.y for v in btop) / len(btop)
S = (bs + 0.012) / gs
DY = by - gy * S
FIT = Matrix.Translation((0, DY, 0)) @ Matrix.Scale(S, 4) @ Matrix.Translation((-CAPI['centro'], 0, 0))
print('GR spalle capo', round(gs, 3), 'corpo', round(bs, 3), 'scala', round(S, 4), 'dy', round(DY, 4))


def spingi_fuori(ob, off, giri=6):
    """Porta fuori dal corpo (a distanza `off`) i vertici che ci stanno dentro, poi liscia lo spostamento."""
    me = ob.data; n = len(me.vertices)
    vic = [[] for _ in range(n)]
    for e in me.edges:
        i, j = e.vertices; vic[i].append(j); vic[j].append(i)
    orig = [v.co.copy() for v in me.vertices]
    for it in range(giri):
        disp = [Vector() for _ in range(n)]; fuori = 0
        for i, v in enumerate(me.vertices):
            loc, nor, _, d = bvh.find_nearest(v.co)
            if loc is None: continue
            s = (v.co - loc).dot(nor)
            if s < off:
                disp[i] = nor * (off - s); fuori += 1
        # lisciatura: chi non è dentro eredita metà dello spostamento medio dei vicini
        for _ in range(4):
            nd = []
            for i in range(n):
                if disp[i].length > 0 or not vic[i]: nd.append(disp[i]); continue
                m = sum((disp[j] for j in vic[i]), Vector()) / len(vic[i]); nd.append(m * 0.5)
            disp = nd
        for i, v in enumerate(me.vertices): v.co += disp[i]
        print('GR', ob.name, 'giro', it, 'dentro', fuori)
        if fuori == 0: break
    me.update()


def decima(ob, tris):
    n0 = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if n0 > tris:
        bpy.context.view_layer.objects.active = ob
        d = ob.modifiers.new('dec', 'DECIMATE'); d.ratio = tris / n0; d.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier='dec')
    print('GR', ob.name, 'tris', n0, '->', sum(len(p.vertices) - 2 for p in ob.data.polygons))


def ricolora_e_cuoci(ob, base, bordo, nome_tex, res=1024):
    """Ogni materiale sorgente: luminosità della texture * tinta; le zone sature (righe rosse/blu,
    ricami) prendono il colore del bordo. Cotto su UV nuove in un'unica texture."""
    for m in ob.data.materials:
        nt = m.node_tree; b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
        lk = b.inputs['Base Color'].links
        src = lk[0].from_socket if lk else None
        hsv = nt.nodes.new('ShaderNodeSeparateColor'); hsv.mode = 'HSV'
        if src: nt.links.new(src, hsv.inputs['Color'])
        else: hsv.inputs['Color'].default_value = b.inputs['Base Color'].default_value
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.12; mr.inputs['From Max'].default_value = 0.35
        nt.links.new(hsv.outputs[1], mr.inputs['Value'])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        mix.inputs['A'].default_value = (*base, 1); mix.inputs['B'].default_value = (*bordo, 1)
        nt.links.new(mr.outputs['Result'], mix.inputs['Factor'])
        # luminosità: 0.35 + 0.65 * V per tenere le pieghe dipinte senza scurire troppo
        mv = nt.nodes.new('ShaderNodeMath'); mv.operation = 'MULTIPLY_ADD'
        nt.links.new(hsv.outputs[2], mv.inputs[0]); mv.inputs[1].default_value = 0.65; mv.inputs[2].default_value = 0.35
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
        nt.links.new(mix.outputs['Result'], mul.inputs['A'])
        cv = nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(mv.outputs[0], cv.inputs[k]) for k in range(3)]
        nt.links.new(cv.outputs[0], mul.inputs['B'])
        nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    uv0 = ob.data.uv_layers[0]; uvb = ob.data.uv_layers.new(name='bake')
    ob.data.uv_layers.active = uvb; uv0.active_render = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003); bpy.ops.object.mode_set(mode='OBJECT')
    img = bpy.data.images.new(nome_tex, res, res)
    for m in ob.data.materials:
        nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = img
        for x in nt.nodes: x.select = False
        n.select = True; nt.nodes.active = n
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
    sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.margin = 4
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
    img.filepath_raw = os.path.join(OUT, nome_tex + '.png'); img.file_format = 'PNG'; img.save()
    m = bpy.data.materials.new('M_' + ob.name); m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = 0.9
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    m.use_backface_culling = False
    ob.data.materials.clear(); ob.data.materials.append(m)
    for u in [u for u in ob.data.uv_layers if u.name != 'bake']: ob.data.uv_layers.remove(u)
    ob.data.uv_layers['bake'].active_render = True


def pesa(ob):
    """Pesi copiati dal corpo (faccia più vicina, interpolata), max 4 ossa per vertice."""
    for g in corpo.vertex_groups:
        if g.name not in ob.vertex_groups: ob.vertex_groups.new(name=g.name)
    bpy.context.view_layer.objects.active = ob
    dt = ob.modifiers.new('pesi', 'DATA_TRANSFER'); dt.object = corpo
    dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'POLYINTERP_NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
    bpy.ops.object.modifier_apply(modifier='pesi')
    # solo ossa del tronco/gambe (+ spalla sinistra per il drappo dell'himation): collo, testa, mani e
    # avambracci farebbero 'staccare' il tessuto (il drappo sul petto seguiva collo e braccio destro)
    vieta = ('neck', 'head', 'FACIAL', 'hand', 'lowerarm', 'thumb', 'index', 'middle', 'ring', 'pinky')
    if ob.name.startswith('SKM_Himation'): vieta += ('clavicle_r', 'upperarm_r')
    for g in list(ob.vertex_groups):
        if 'Sandali' not in ob.name and any(k in g.name for k in vieta): ob.vertex_groups.remove(g)
    fall = ob.vertex_groups.get('spine_04') or ob.vertex_groups.new(name='spine_04')
    orfani = [v.index for v in ob.data.vertices if sum(x.weight for x in v.groups) < 1e-4]
    if orfani: fall.add(orfani, 1.0, 'REPLACE')
    print('GR', ob.name, 'vertici senza peso ->spine_04', len(orfani))
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    ob.parent = arm; ob.matrix_parent_inverse = arm.matrix_world.inverted()
    am = ob.modifiers.new('Armature', 'ARMATURE'); am.object = arm


# ================= v2: rifiniture (bordi, strati, gonna, risvolto, pesi della gonna) =================
import numpy as np
ASSE = Vector((0.0, -0.03, 0.0))         # asse verticale del corpo (x, y)
CVN = np.array([tuple(v) for v in CV])


def maschera(ob, nome):
    at = ob.data.attributes.get('parte_' + nome)
    if at is None: return np.zeros(len(ob.data.vertices), bool)
    s = [False] * len(ob.data.vertices); at.data.foreach_get('value', s); return np.array(s, bool)


def coords(ob):
    a = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def set_coords(ob, P):
    ob.data.vertices.foreach_set('co', P.ravel()); ob.data.update()


def vicini(ob):
    vic = [[] for _ in ob.data.vertices]
    for e in ob.data.edges:
        i, j = e.vertices; vic[i].append(j); vic[j].append(i)
    return vic


def liscia_spost(ob, P0, P, giri=4, solo=None):
    """lisciatura dello spostamento P-P0 sui vicini (chi non si è mosso eredita metà della media)"""
    vic = vicini(ob); D = P - P0; mosso = np.linalg.norm(D, axis=1) > 1e-6
    for _ in range(giri):
        N = D.copy()
        for i in range(len(D)):
            if mosso[i] or not vic[i] or (solo is not None and not solo[i]): continue
            N[i] = D[vic[i]].mean(0) * 0.5
        D = N
    return P0 + D


def salda(ob, dist=0.0008):
    """le bande dell'orlo e i pannelli del modello sono pezzi separati con vertici coincidenti: saldati, le
    cuciture non sono più bordi (altrimenti la lisciatura dei bordi e lo spessore le aprono in fessure)"""
    bm = bmesh.new(); bm.from_mesh(ob.data); n0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    n1 = len(bm.verts); nb = sum(1 for e in bm.edges if e.is_boundary)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    print('GR2', ob.name, 'saldati', n0 - n1, 'vertici; spigoli di bordo rimasti', nb)


def autostrato(ob, parte='Toga', gap=0.01, giri=2, zmax=1.3):
    """pieghe del drappo una sopra l'altra: il vertice che ha un altro lembo del drappo appena fuori (entro gap,
    in direzione radiale) rientra un poco, così lo strato interno non buca quello esterno (scaglie chiare)"""
    m = maschera(ob, parte); tot = 0
    for _ in range(giri):
        P = coords(ob); P0 = P.copy(); me = ob.data
        F = [p.vertices[:] for p in me.polygons if all(m[k] for k in p.vertices)]
        b = BVHTree.FromPolygons([Vector(p) for p in P], F); n = 0
        for i in np.where(m & (P[:, 2] < zmax))[0]:
            co = Vector(P[i]); o = Vector((co.x - ASSE.x, co.y - ASSE.y, 0))
            if o.length < 0.03: continue
            o.normalize(); h = b.ray_cast(co + o * 0.002, o, gap)
            if h[0] is None or i in F[h[2]]: continue
            d = (h[0] - co).dot(o); P[i] -= np.array(o * (gap - d) * 0.8); n += 1
        set_coords(ob, liscia_spost(ob, P0, P, giri=2, solo=m)); tot += n
    print('GR2', ob.name, 'vertici del drappo rientrati sotto la piega esterna', tot)


def normali_fuori(ob):
    """normali coerenti per isola (dopo saldatura e decimazione alcune facce restavano girate: macchie scure o
    chiare) e rivolte verso l'esterno del corpo"""
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    lab = {}; isole = []
    for f in bm.faces:
        if f in lab: continue
        st = [f]; lab[f] = len(isole); c = [f]
        while st:
            x = st.pop()
            for e in x.edges:
                for g in e.link_faces:
                    if g not in lab: lab[g] = len(isole); st.append(g); c.append(g)
        isole.append(c)
    # poi faccia per faccia: un drappo ripiegato e saldato ha lembi che guardano dentro; la faccia vista da
    # fuori deve avere la normale verso fuori (altrimenti con l'ombreggiatura liscia esce una macchia scura)
    giro = []
    for f in bm.faces:
        p = f.calc_center_median(); o = Vector((p.x - ASSE.x, p.y - ASSE.y, 0))
        if o.length > 0.02 and f.normal.dot(o.normalized()) < -0.2: giro.append(f)
    if giro: bmesh.ops.reverse_faces(bm, faces=giro)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    print('GR2', ob.name, 'normali: isole', len(isole), 'facce girate verso fuori', len(giro))


def pulisci_isole(ob, minv=40):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table(); lab = {}; comps = []
    for v in bm.verts:
        if v in lab: continue
        st = [v]; lab[v] = len(comps); c = [v]
        while st:
            x = st.pop()
            for e in x.link_edges:
                o = e.other_vert(x)
                if o not in lab: lab[o] = len(comps); st.append(o); c.append(o)
        comps.append(c)
    via = [v for c in comps if len(c) < minv for v in c]
    bmesh.ops.delete(bm, geom=via, context='VERTS')
    # buchi piccoli (anelli di bordo corti) chiusi
    bordi = [e for e in bm.edges if e.is_boundary]
    r = bmesh.ops.holes_fill(bm, edges=bordi, sides=12)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    print('GR2', ob.name, 'isole tolte', sum(1 for c in comps if len(c) < minv), 'vertici', len(via), 'buchi chiusi', len(r['faces']))


def liscia_bordi(ob, giri=10, f=0.5):
    """i bordi del tessuto: ogni vertice di bordo verso la media dei due vicini di bordo (contorno pulito)"""
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    nb = {}
    for e in bm.edges:
        if e.is_boundary:
            a_, b_ = e.verts; nb.setdefault(a_.index, []).append(b_.index); nb.setdefault(b_.index, []).append(a_.index)
    bm.free()
    P = coords(ob); P0 = P.copy()
    for _ in range(giri):
        Q = P.copy()
        for i, n in nb.items():
            if len(n) == 2: Q[i] = P[i] * (1 - f) + P[n].mean(0) * f
        P = Q
    P = liscia_spost(ob, P0, P, giri=3)
    set_coords(ob, P); print('GR2', ob.name, 'vertici di bordo lisciati', len(nb))
    return set(nb)


def ammorbidisci(ob, giri=2, f=0.35, escludi=()):
    """pieghe più morbide: Laplaciano leggero sui vertici interni"""
    vic = vicini(ob); P = coords(ob)
    for _ in range(giri):
        Q = P.copy()
        for i, n in enumerate(vic):
            if n and i not in escludi: Q[i] = P[i] * (1 - f) + P[n].mean(0) * f
        P = Q
    set_coords(ob, P)


def stratifica(ob, sotto, sopra, gap=0.008, zmin=0.55):
    """lo strato `sopra` (drappo, risvolto) resta fuori dallo strato `sotto` di almeno `gap`: niente compenetrazioni"""
    ms, mo = maschera(ob, sotto), maschera(ob, sopra)
    me = ob.data; P = coords(ob); P0 = P.copy()
    F = [p.vertices[:] for p in me.polygons if all(ms[k] and not mo[k] for k in p.vertices)]
    if not F: return
    b = BVHTree.FromPolygons([Vector(p) for p in P], F); n = 0
    for i in np.where(mo & ~ms & (P[:, 2] > zmin))[0]:
        co = Vector(P[i]); loc, nor, _, d = b.find_nearest(co, 0.035)
        if loc is None: continue
        o = Vector((co.x - ASSE.x, co.y - ASSE.y, 0))
        if o.length < 1e-6: continue
        if nor.dot(o) < 0: nor = -nor
        s = (co - loc).dot(nor)
        if s < gap: P[i] = np.array(co + nor * (gap - s)); n += 1
    set_coords(ob, liscia_spost(ob, P0, P, giri=3, solo=mo))
    print('GR2', ob.name, sopra, 'staccato da', sotto, n)


def gonna_ampia(ob, z0=0.9, k=0.28, rmax=0.32):
    """sotto z0 la gonna si allarga verso l'orlo (fino a +k sul raggio): la gamba in passo resta dentro.
    I lembi già lontani dal corpo (drappo che pende dal braccio, raggio > rmax) non si toccano."""
    P = coords(ob); zh = P[:, 2].min(); h = np.clip((z0 - P[:, 2]) / (z0 - zh), 0, 1); h = h * h * (3 - 2 * h)
    h = h * np.clip((rmax - np.hypot(P[:, 0] - ASSE.x, P[:, 1] - ASSE.y)) / 0.06, 0, 1)
    P[:, 0] = ASSE.x + (P[:, 0] - ASSE.x) * (1 + k * h); P[:, 1] = ASSE.y + (P[:, 1] - ASSE.y) * (1 + k * h)
    set_coords(ob, P)


def risvolto_cadente(ob, parte='Top2'):
    """chitone: il risvolto davanti scende dritto dal punto più sporgente del petto (non ne segue la forma).
    Lo spostamento dipende solo dal corpo (x, z): tutti gli strati del risvolto si muovono insieme."""
    m = maschera(ob, parte); P = coords(ob); P0 = P.copy()
    fr = CVN[(CVN[:, 1] < -0.02) & (CVN[:, 2] > 1.0) & (CVN[:, 2] < 1.5) & (np.abs(CVN[:, 0]) < 0.25)]
    zb = P[m, 2].min(); n = 0
    def davanti(x, z):
        h = bvh.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)), 2.0)
        return h[0].y if h[0] is not None else None
    sel = np.where(m & (P[:, 1] < 0.0) & (np.abs(P[:, 0]) < 0.24))[0]
    # spinta richiesta per vertice, poi campo D(x, z) su griglia (massimo per cella, sfumato): tutti gli strati
    # del risvolto (orlo ripiegato, bande) si spostano insieme e non si separano
    C = 0.015; x0, z0_ = -0.26, zb - 0.03; NX, NZ = int(0.52 / C) + 1, int((1.55 - z0_) / C) + 1
    D = np.zeros((NZ, NX))
    for i in sel:
        x, z = P[i, 0], P[i, 2]
        w = fr[(np.abs(fr[:, 0] - x) < 0.10) & (fr[:, 2] > z - 0.01)]
        if not len(w) or P[i, 1] >= 0: continue
        d = P[i, 1] - (w[:, 1].min() - 0.022)
        if d > 0:
            gi, gj = int((z - z0_) / C), int((x - x0) / C)
            if 0 <= gi < NZ and 0 <= gj < NX: D[gi, gj] = max(D[gi, gj], d)
    for _ in range(3):        # dilata e sfuma
        E = D.copy()
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1): E = np.maximum(E, np.roll(np.roll(D, di, 0), dj, 1) * 0.85)
        D = E
    for _ in range(2): D = (D + np.roll(D, 1, 0) + np.roll(D, -1, 0) + np.roll(D, 1, 1) + np.roll(D, -1, 1)) / 5
    for i in sel:
        gi, gj = (P[i, 2] - z0_) / C, (P[i, 0] - x0) / C
        i0, j0 = int(np.clip(gi, 0, NZ - 2)), int(np.clip(gj, 0, NX - 2)); u, v = gi - i0, gj - j0
        u, v = min(max(u, 0), 1), min(max(v, 0), 1)
        d = D[i0, j0] * (1 - u) * (1 - v) + D[i0 + 1, j0] * u * (1 - v) + D[i0, j0 + 1] * (1 - u) * v + D[i0 + 1, j0 + 1] * u * v
        fade = min(max((0.24 - abs(P[i, 0])) / 0.04, 0), 1) * min(max(-P[i, 1] / 0.04, 0), 1)
        if d * fade > 1e-4: P[i, 1] -= d * fade; n += 1
    P = liscia_spost(ob, P0, P, giri=6, solo=m)
    set_coords(ob, P); ammorbidisci_parte(ob, m & (P[:, 1] < -0.02), giri=6)
    print('GR2', ob.name, 'risvolto: vertici portati in caduta', n, 'orlo z', round(zb, 3))
    return zb


def ammorbidisci_parte(ob, m, giri=3, f=0.4):
    vic = vicini(ob); P = coords(ob)
    for _ in range(giri):
        Q = P.copy()
        for i in np.where(m)[0]:
            if vic[i]: Q[i] = P[i] * (1 - f) + P[vic[i]].mean(0) * f
        P = Q
    set_coords(ob, P)


def pieghe_cintura(ob, parte, zc, amp=0.009, n=18, lung=0.3):
    """pieghe verticali che scendono dalla cintura: ondulazione radiale crescente sotto zc"""
    m = maschera(ob, parte); P = coords(ob)
    h = np.clip((zc - P[:, 2]) / lung, 0, 1); h = h * h * (3 - 2 * h) * m
    th = np.arctan2(P[:, 0] - ASSE.x, -(P[:, 1] - ASSE.y))
    r = np.hypot(P[:, 0] - ASSE.x, P[:, 1] - ASSE.y) + 1e-6
    d = amp * h * np.sin(th * n)
    P[:, 0] += (P[:, 0] - ASSE.x) / r * d; P[:, 1] += (P[:, 1] - ASSE.y) / r * d
    set_coords(ob, P)


def orlo_spesso(ob, sp=0.006):
    """spessore leggero sui bordi: Solidify solo bordo (niente secondo guscio, pochi triangoli)"""
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    s = ob.modifiers.new('orlo', 'SOLIDIFY'); s.thickness = sp; s.offset = -1; s.use_rim = True; s.use_rim_only = True
    bpy.ops.object.modifier_apply(modifier='orlo')
    print('GR2', ob.name, 'orlo spesso: tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))


def pesi_gonna(ob, z0=0.98, tmax=1.0, rmax=0.3):
    """sotto z0 (solo tessuto attorno alle gambe, raggio < rmax): niente polpaccio/piede; bacino che sfuma in
    una miscela delle due cosce secondo il lato, così la gonna segue entrambe le gambe senza aprirsi tra loro"""
    P = coords(ob); zh = P[:, 2].min(); r = np.hypot(P[:, 0] - ASSE.x, P[:, 1] - ASSE.y)
    for k in ('pelvis', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r'):
        if k not in ob.vertex_groups: ob.vertex_groups.new(name=k)
    nomi = {g.index: g.name for g in ob.vertex_groups}; n = 0
    for i in np.where((P[:, 2] < z0) & (r < rmax))[0]:
        v = ob.data.vertices[int(i)]
        old = {nomi[g.group]: g.weight for g in v.groups}
        tot = sum(old.values()) or 1.0
        h = min(max((z0 - P[i, 2]) / (z0 - 0.80), 0.0), 1.0); h = h * h * (3 - 2 * h)
        s = min(max((P[i, 0] + 0.07) / 0.14, 0.0), 1.0); s = s * s * (3 - 2 * s)
        a_ = min((z0 - P[i, 2]) / 0.06, 1.0) * min((rmax - r[i]) / 0.05, 1.0)   # raccordo coi pesi originali
        # dietro, sotto il ginocchio, un po' di polpaccio: l'orlo posteriore accompagna la gamba che spinge indietro
        c = 0.8 * min(max((0.6 - P[i, 2]) / 0.25, 0.0), 1.0) * min(max((P[i, 1] - ASSE.y) / 0.06, 0.0), 1.0)
        new = {'pelvis': 1 - tmax * h, 'thigh_l': tmax * h * s * (1 - c), 'thigh_r': tmax * h * (1 - s) * (1 - c),
               'calf_l': tmax * h * s * c, 'calf_r': tmax * h * (1 - s) * c}
        w = {k: (1 - a_) * old.get(k, 0) / tot + a_ * new.get(k, 0) for k in set(old) | set(new)}
        for k in old: ob.vertex_groups[k].remove([int(i)])
        for k, x in sorted(w.items(), key=lambda t: -t[1])[:4]:
            if x > 1e-3: ob.vertex_groups[k].add([int(i)], x, 'REPLACE')
        n += 1
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    print('GR2', ob.name, 'pesi gonna riscritti', n)


V2 = os.environ.get('ABITI_V1') is None
SALTA = set(os.environ.get('ABITI_SALTA', '').split(','))
fatti = []
for nome, spec in [(k, v) for k, v in CAPI.items() if isinstance(v, dict)] + [('Sandali', SANDALI)]:
    ob = unisci(spec['parti'], f'SKM_{nome}_{SESSO}')
    if nome == 'Sandali':
        # i sandali stanno sul manichino centrale (x=0): scala sulla lunghezza del piede MH
        piede = [v for v in CV if v.z < 0.06 and v.x > 0.04]
        lung_p = max(v.y for v in piede) - min(v.y for v in piede)
        sv = [v.co for v in ob.data.vertices if v.co.x > 0.02]
        lung_s = max(v.y for v in sv) - min(v.y for v in sv)
        ob.data.transform(Matrix.Scale(lung_p * 1.06 / lung_s, 4))
        print('GR sandali piede', round(lung_p, 3), 'sandalo', round(lung_s, 3))
    else:
        ob.data.transform(FIT)
    if spec.get('taglio'):
        parte, z = spec['taglio']; attr = 'parte_' + parte.split('_')[0]
        sel = [False] * len(ob.data.vertices); ob.data.attributes[attr].data.foreach_get('value', sel)
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
        via = [f for f in bm.faces if any(sel[v.index] for v in f.verts) and max(v.co.z for v in f.verts) > z]
        bmesh.ops.delete(bm, geom=via, context='FACES'); bm.to_mesh(ob.data); bm.free()
        print('GR', nome, 'tolte facce sopra', z, len(via))
    if nome == 'Himation':
        # il drappo originale passa anche sul petto destro (sotto la tunica, che qui non c'è): via le facce
        # davanti a destra sopra il torace, il petto e la spalla destra restano scoperti
        bm = bmesh.new(); bm.from_mesh(ob.data)
        via = [f for f in bm.faces if all((v.co.x < 0.03 and v.co.z > 1.2 and v.co.y < -0.02) or
                                          (abs(v.co.x) < 0.09 and v.co.z > 1.42 and v.co.y < 0.0) for v in f.verts)]
        bmesh.ops.delete(bm, geom=via, context='FACES'); bm.to_mesh(ob.data); bm.free()
        print('GR Himation tolte facce sul petto destro', len(via))
    if nome == 'Sandali':
        # un sandalo per piede: centro sul piede MH (ossa foot/ball), stessa scala del capo
        for lato, sx in (('l', 1), ('r', -1)):
            f = arm.matrix_world @ arm.data.bones['foot_' + lato].head_local
            b = arm.matrix_world @ arm.data.bones['ball_' + lato].head_local
            vs = [v for v in ob.data.vertices if v.co.x * sx > 0]
            c = sum((v.co for v in vs), Vector()) / len(vs)
            tgt = Vector(((f.x + b.x) / 2, (f.y + b.y) / 2 + 0.01, c.z))
            for v in vs: v.co += Vector((tgt.x - c.x, tgt.y - c.y, 0))
        zmin = min(v.co.z for v in ob.data.vertices)
        for v in ob.data.vertices: v.co.z -= zmin
    capo = V2 and nome != 'Sandali'
    if capo:
        salda(ob)
        # la texture si cuoce subito, sui pezzi ancora pieni: le bande colorate restano nette anche dopo
        # saldatura e decimazione (il colore viaggia con le UV della cottura)
        ricolora_e_cuoci(ob, spec['base'], spec['bordo'], f'T_{nome}_{SESSO}_D')
    spingi_fuori(ob, 0.006 if nome == 'Sandali' else 0.018)
    if capo:
        if 'isole' not in SALTA: pulisci_isole(ob)
        bordo = liscia_bordi(ob) if 'bordi' not in SALTA else set()
        if nome == 'Himation':
            ammorbidisci(ob, escludi=bordo)
            stratifica(ob, 'Tunic', 'Toga')
        else:
            zc = risvolto_cadente(ob) if 'risvolto' not in SALTA else 1.06
            pieghe_cintura(ob, 'Dress2', zc)
            if 'strati' not in SALTA: stratifica(ob, 'Dress2', 'Top2', zmin=0.9)
        gonna_ampia(ob)
        if 'spingi2' not in SALTA: spingi_fuori(ob, 0.018, giri=3)
    decima(ob, spec['tris'] - (1600 if capo else 0))
    if capo:
        if 'bordi2' not in SALTA: liscia_bordi(ob, giri=4)
        if nome == 'Himation':
            if 'autostrato' not in SALTA: autostrato(ob)
            stratifica(ob, 'Tunic', 'Toga', gap=0.006)
        elif 'strati' not in SALTA: stratifica(ob, 'Dress2', 'Top2', gap=0.006, zmin=0.9)
    spingi_fuori(ob, 0.004 if nome == 'Sandali' else 0.015, giri=2)
    if capo: normali_fuori(ob)
    if capo and 'orlo' not in SALTA: orlo_spesso(ob)
    if nome == 'Sandali': ricolora_e_cuoci(ob, (0.42, 0.30, 0.19), (0.30, 0.20, 0.12), f'T_Sandali_{SESSO}_D', 512)
    elif not capo: ricolora_e_cuoci(ob, spec['base'], spec['bordo'], f'T_{nome}_{SESSO}_D')
    pesa(ob)
    if capo: pesi_gonna(ob)
    fatti.append(ob)

for o in list(bpy.data.objects):
    if o not in fatti and o not in nuovi: bpy.data.objects.remove(o)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'abiti_greci_{SESSO}.blend'))

# --- export: un FBX per capo, con l'armatura MH -------------------------------------------
# l'import FBX di Blender trasforma l'osso 'root' di UE nell'oggetto armatura: lo rimetto come osso
# vero e chiamo l'oggetto 'Armature', nome che l'exporter salta, così la gerarchia è root > pelvis come in UE
arm.name = 'Armature'
for o in bpy.context.scene.objects: o.select_set(o == arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones; r = eb.new('root'); r.head = (0, 0, 0); r.tail = (0, 10, 0)
for b in eb:
    if b.parent is None and b != r: b.parent = r
bpy.ops.object.mode_set(mode='OBJECT')
for ob in fatti:
    for o in bpy.context.scene.objects: o.select_set(o in (ob, arm))
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, ob.name + '.fbx'), use_selection=True,
                             object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=False,
                             mesh_smooth_type='FACE', use_armature_deform_only=False)
    print('GR esportato', ob.name, len(ob.data.vertices), 'vert', sum(len(p.vertices) - 2 for p in ob.data.polygons), 'tris')

if ANTEPRIMA:
    sc = bpy.context.scene
    m = bpy.data.materials.new('pelle'); m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.55, 0.38, 0.3, 1)
    corpo.data.materials.clear(); corpo.data.materials.append(m)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.9
    l = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(l); l.rotation_euler = (0.8, 0.2, 0.3); l.data.energy = 3
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
    try: sc.render.engine = 'BLENDER_EEVEE_NEXT'
    except TypeError: sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = 600; sc.render.resolution_y = 1000
    for nm, loc, rot in (('F', (0, -6, 0.9), (math.pi / 2, 0, 0)), ('S', (6, 0, 0.9), (math.pi / 2, 0, math.pi / 2)),
                         ('B', (0, 6, 0.9), (math.pi / 2, 0, math.pi)), ('S2', (-6, 0, 0.9), (math.pi / 2, 0, -math.pi / 2))):
        cam.location = loc; cam.rotation_euler = rot
        sc.render.filepath = os.path.join(OUT, f'anteprima_{SESSO}_{nm}.png'); bpy.ops.render.render(write_still=True)
