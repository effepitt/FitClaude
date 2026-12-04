"""Rive dei fiumi (v3): texture e mesh (make_textures_rive.py, make_meshes_rive.py), materiali
(M_CardToscana con vento, M_AcquaRiva con corrente, bordo chiaro e schiuma), BP_RiveToscana e BP_SassiToscana (HISM
dai CurveTable CT_Pos_*), nuovo nastro d'acqua SM_FiumiV3 nell'attore 'Fiumi'."""
import sys; sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
import importlib, os, bp_common, ombra_nuvole; importlib.reload(bp_common); importlib.reload(ombra_nuvole)
from bp_common import *
from ombra_nuvole import E, custom, add_shadow
import unreal
AT = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
SAV = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource')
DT, DM, D = '/Game/Toscana/Texture/Rive', '/Game/Toscana/Mesh/Rive', '/Game/Toscana/Materiali'

# --- texture ---
tasks = []
for f in ['T_Canna_D', 'T_Carice_D', 'T_AcquaOnde_N', 'T_Schiuma']:
    t = unreal.AssetImportTask(); t.filename = os.path.join(SAV, 'Rive', f + '.png'); t.destination_path = DT
    t.automated = True; t.replace_existing = True; t.save = True; tasks.append(t)
t = unreal.AssetImportTask(); t.filename = os.path.join(SAV, 'Dati', 'T_Maschere2_RGB.png'); t.destination_path = '/Game/Toscana/Texture'
t.automated = True; t.replace_existing = True; t.save = True; tasks.append(t)
AT.import_asset_tasks(tasks)
for f in ['T_AcquaOnde_N', 'T_Schiuma']:
    tx = unreal.load_asset(f'{DT}/{f}'); tx.set_editor_property('srgb', False)
    if f.endswith('_N'): tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
    else: tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_GRAYSCALE)
    EAL.save_loaded_asset(tx)
for f in ['T_Canna_D', 'T_Carice_D']:
    tx = unreal.load_asset(f'{DT}/{f}')
    for k, v in [('do_scale_mips_for_alpha_coverage', True), ('alpha_coverage_thresholds', unreal.Vector4(0, 0, 0, 0.5)), ('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_SHARPEN4)]:
        try: tx.set_editor_property(k, v)
        except Exception as e: print('tex prop', k, e)
    EAL.save_loaded_asset(tx)
m2 = unreal.load_asset('/Game/Toscana/Texture/T_Maschere2_RGB'); m2.set_editor_property('srgb', False); EAL.save_loaded_asset(m2)

# --- mesh ---
o = unreal.FbxImportUI(); o.import_mesh = True; o.import_materials = False; o.import_textures = False; o.import_as_skeletal = False
o.static_mesh_import_data.combine_meshes = True; o.static_mesh_import_data.auto_generate_collision = False
o.static_mesh_import_data.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
tasks = []
for f in sorted(os.listdir(os.path.join(SAV, 'MeshRive'))):
    t = unreal.AssetImportTask(); t.filename = os.path.join(SAV, 'MeshRive', f); t.destination_path = DM
    t.automated = True; t.replace_existing = True; t.save = True; t.options = o; tasks.append(t)
AT.import_asset_tasks(tasks)
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

def newm(n):
    # aggiorna sul posto: cancellare un materiale usato dalle istanze apre il dialogo di sovrascrittura
    p = f'{D}/{n}'
    if EAL.does_asset_exist(p):
        m_ = unreal.load_asset(p); MEL.delete_all_material_expressions(m_); return m_
    return AT.create_asset(n, D, unreal.Material, unreal.MaterialFactoryNew())
def C(a, ao, b, bi): MEL.connect_material_expressions(a, ao, b, bi)

# --- M_CardToscana: card mascherate a due facce, vento leggero sulle cime ---
m = newm('M_CardToscana')
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED); m.set_editor_property('two_sided', True)
m.set_editor_property('used_with_instanced_static_meshes', True)
tex = E(m, unreal.MaterialExpressionTextureSampleParameter2D, -900, 0, parameter_name='Diffusa', texture=unreal.load_asset(f'{DT}/T_Canna_D'))
tint = E(m, unreal.MaterialExpressionVectorParameter, -900, 250, parameter_name='Tinta', default_value=unreal.LinearColor(1, 1, 1, 1))
pir = E(m, unreal.MaterialExpressionPerInstanceRandom, -900, 400)
r1 = E(m, unreal.MaterialExpressionLinearInterpolate, -700, 400, const_a=0.8, const_b=1.2); C(pir, '', r1, 'Alpha')
a = E(m, unreal.MaterialExpressionMultiply, -500, 100); C(tex, 'RGB', a, 'A'); C(tint, 'RGB', a, 'B')
b = E(m, unreal.MaterialExpressionMultiply, -350, 150); C(a, '', b, 'A'); C(r1, '', b, 'B')
MEL.connect_material_property(b, '', unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(tex, 'A', unreal.MaterialProperty.MP_OPACITY_MASK)
rg = E(m, unreal.MaterialExpressionConstant, -350, 300, r=0.85); MEL.connect_material_property(rg, '', unreal.MaterialProperty.MP_ROUGHNESS)
WIND = '''
float h = saturate(1.0 - UV.y); h *= h;
float s = sin(T * 1.7 + WP.x / 300.0 + WP.y / 410.0) + 0.4 * sin(T * 3.1 + WP.y / 170.0);
return float3(s * Amp * h, s * Amp * 0.6 * h, 0.0);
'''
wc = custom(m, WIND, ['UV', 'T', 'WP', 'Amp'], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -350, 500, 'Vento')
C(E(m, unreal.MaterialExpressionTextureCoordinate, -600, 500), '', wc, 'UV'); C(E(m, unreal.MaterialExpressionTime, -600, 570), '', wc, 'T')
C(E(m, unreal.MaterialExpressionWorldPosition, -600, 640), '', wc, 'WP')
C(E(m, unreal.MaterialExpressionScalarParameter, -600, 710, parameter_name='Vento', default_value=8.0), '', wc, 'Amp')
MEL.connect_material_property(wc, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
add_shadow(m); MEL.recompile_material(m); EAL.save_loaded_asset(m)

def mi(name, parent, texp, tint, scal=None):
    p = f'{D}/{name}'
    if not EAL.does_asset_exist(p): AT.create_asset(name, D, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    i = unreal.load_asset(p); MEL.set_material_instance_parent(i, unreal.load_asset(parent))
    MEL.set_material_instance_texture_parameter_value(i, 'Diffusa', unreal.load_asset(texp))
    MEL.set_material_instance_vector_parameter_value(i, 'Tinta', unreal.LinearColor(*tint, 1))
    for k, v in (scal or {}).items(): MEL.set_material_instance_scalar_parameter_value(i, k, v)
    EAL.save_loaded_asset(i); return i
MC, MM = f'{D}/M_CardToscana.M_CardToscana', f'{D}/M_MeshToscana.M_MeshToscana'
mats = {
    'SM_Canna': mi('MI_Canna', MC, f'{DT}/T_Canna_D', (1.0, 1.0, 0.95), {'Vento': 10.0}),
    'SM_Carice': mi('MI_Carice', MC, f'{DT}/T_Carice_D', (0.95, 1.0, 0.9), {'Vento': 4.0}),
    'SM_Sasso_1': mi('MI_Sasso', MM, '/Game/Toscana/Texture/T_MS_Pietra_D', (1.35, 1.3, 1.2), {'Variazione': 0.25}),
    'SM_ArbustoRiva': mi('MI_Fogliame_Rovo', MM, '/Game/Toscana/Texture/T_Fogliame_D', (0.75, 0.9, 0.6), {'Variazione': 0.35}),
    'SM_Ghiareto': mi('MI_Ghiareto', MM, '/Game/Toscana/Texture/T_MS_Ghiaia_D', (1.3, 1.25, 1.12), {'Variazione': 0.1}),
}
mats['SM_Sasso_2'] = mats['SM_Sasso_3'] = mats['SM_Sasso_1']
for n, mm in mats.items():
    sm = unreal.load_asset(f'{DM}/{n}'); sm.set_material(0, mm); SMS.remove_collisions(sm); EAL.save_loaded_asset(sm)

# --- M_AcquaRiva: opaca (mobile), corrente lungo v, bordo basso più chiaro, schiuma vicino ai sassi ---
w = newm('M_AcquaRiva')
COL = '''
float f = 0.22 + VC.g * 0.35 + VC.r * 0.35;
float e = abs(UV.x * 2.0 - 1.0);
float sh = smoothstep(0.35, 0.9, e);
float3 deep = float3(0.016, 0.036, 0.032), shallow = float3(0.14, 0.13, 0.095);
float3 c = lerp(deep, shallow, sh);
float fm = saturate(VC.r * 0.8 + sh * 0.08);
float nz = Texture2DSample(TS, TSSampler, UV * float2(2.0, 1.2) + float2(0.0, -T * f * 0.6)).r * 0.6
         + Texture2DSample(TS, TSSampler, UV * float2(3.3, 2.1) + float2(0.31, -T * f * 0.9)).r * 0.4;
float foam = saturate((nz - (1.0 - fm * 0.7)) * 6.0) * 0.9;
c = lerp(c, float3(0.8, 0.82, 0.8), foam);
return float4(c, lerp(0.05, 0.7, foam));
'''
NRM = '''
float f = 0.22 + VC.g * 0.35 + VC.r * 0.35;
float3 a = Texture2DSample(TN, TNSampler, UV * float2(1.3, 0.8) + float2(0.0, -T * f * 0.5)).xyz * 2.0 - 1.0;
float3 b = Texture2DSample(TN, TNSampler, UV * float2(2.1, 1.4) + float2(0.43, -T * f * 0.8)).xyz * 2.0 - 1.0;
float3 n = float3(a.xy + b.xy, a.z * b.z);
n.xy *= (0.35 + VC.r * 0.5);
return normalize(n);
'''
uv = E(w, unreal.MaterialExpressionTextureCoordinate, -900, 0); vc = E(w, unreal.MaterialExpressionVertexColor, -900, 100)
tm = E(w, unreal.MaterialExpressionTime, -900, 200)
ts = E(w, unreal.MaterialExpressionTextureObject, -900, 300, texture=unreal.load_asset(f'{DT}/T_Schiuma'))
tn = E(w, unreal.MaterialExpressionTextureObject, -900, 450, texture=unreal.load_asset(f'{DT}/T_AcquaOnde_N'))
c1 = custom(w, COL, ['UV', 'VC', 'T', 'TS'], unreal.CustomMaterialOutputType.CMOT_FLOAT4, -500, 0, 'AcquaColore')
c2 = custom(w, NRM, ['UV', 'VC', 'T', 'TN'], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -500, 300, 'AcquaNormale')
for c in (c1, c2): C(uv, '', c, 'UV'); C(vc, '', c, 'VC'); C(tm, '', c, 'T')
C(ts, '', c1, 'TS'); C(tn, '', c2, 'TN')
rgb = E(w, unreal.MaterialExpressionComponentMask, -250, 0, r=True, g=True, b=True, a=False); C(c1, '', rgb, '')
ro = E(w, unreal.MaterialExpressionComponentMask, -250, 120, r=False, g=False, b=False, a=True); C(c1, '', ro, '')
MEL.connect_material_property(rgb, '', unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(ro, '', unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(c2, '', unreal.MaterialProperty.MP_NORMAL)
sp = E(w, unreal.MaterialExpressionConstant, -250, 250, r=0.6); MEL.connect_material_property(sp, '', unreal.MaterialProperty.MP_SPECULAR)
add_shadow(w); MEL.recompile_material(w); EAL.save_loaded_asset(w)
fm = unreal.load_asset(f'{DM}/SM_FiumiV3'); fm.set_material(0, w); SMS.remove_collisions(fm); EAL.save_loaded_asset(fm)

# --- attore Fiumi con il nuovo nastro ---
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for x in EAS.get_all_level_actors():
    if x.get_actor_label() == 'Fiumi': x.destroy_actor()
fa = EAS.spawn_actor_from_object(fm, unreal.Vector(0, 0, 0)); fa.set_actor_label('Fiumi')
o_, e_ = fa.get_actor_bounds(False); print('FiumiV3 bounds', o_, e_)
if o_.y < 0: fa.set_actor_scale3d(unreal.Vector(1, -1, 1)); print('Y invertita')
fa.set_actor_location(unreal.Vector(0, 0, 10), False, False)
c = fa.static_mesh_component; c.set_editor_property('cast_shadow', False); c.set_collision_profile_name('NoCollision')
c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); fa.set_mobility(unreal.ComponentMobility.STATIC)
print('Fiumi', fa.get_actor_bounds(False))

# --- BP con HISM ---
import json
_N = json.load(open('/Users/main/fitclaude-toscana/tools/toscana/out/meta.json'))['counts']
import csv
def ncsv(n): return len(open(os.path.join(SAV, 'Dati', f'CT_Pos_{n}.csv')).readline().split(',')) - 1
GRUPPI = {
    'BP_RiveToscana': [('Canna', 'SM_Canna', ncsv('Canna'), 30000, False), ('Carice', 'SM_Carice', ncsv('Carice'), 30000, False),
                       ('Arbusto_riva', 'SM_ArbustoRiva', ncsv('Arbusto_riva'), 50000, True), ('Ghiareto', 'SM_Ghiareto', ncsv('Ghiareto'), 40000, False)],
    'BP_SassiToscana': [(f'Sasso{k}', f'SM_Sasso_{k}', ncsv(f'Sasso{k}'), 15000, False) for k in (1, 2, 3)]}
from editor_toolset.toolsets.blueprint import ContainerType
for bpn, TIPI in GRUPPI.items():
    # il BP si riusa se esiste (cancellarlo con un attore nel livello apre un dialogo)
    bp = get_bp(bpn, unreal.Actor)
    for nome, mesh, n, cull, shadow in TIPI:
        cn = nome.replace('_', '')
        c = add_comp(bp, unreal.HierarchicalInstancedStaticMeshComponent, 'HISM_' + cn)
        c.set_editor_property('static_mesh', unreal.load_asset(f'{DM}/{mesh}'))
        c.set_editor_property('instance_start_cull_distance', int(cull * 0.8)); c.set_editor_property('instance_end_cull_distance', int(cull))
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_editor_property('cast_shadow', shadow)
    BT.add_struct_variable(bp, 'Trasformi', unreal.Transform.static_struct(), container_type=ContainerType.ARRAY)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    g = BT.get_graph(bp, 'UserConstructionScript')
    def ev(ct, row, var, inner):
        return f'(bind {var} (DataTable|EvaluateCurveTableRow :CurveTable "{ct}" :RowName "{row}" :InXY i) (:RowFound {inner}) (:RowNotFound))'
    body = []
    for nome, mesh, n, cull, shadow in TIPI:
        cn = nome.replace('_', '')
        ct = f'/Game/Toscana/Dati/CT_Pos_{nome}.CT_Pos_{nome}'
        add = '(Utilities|Array|Add (Variables|Default|GetTrasformi) (Math|Transform|MakeTransform :Location (Math|Vector|MakeVector vx vy vz) :Rotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw vyaw) :Scale (Math|Vector|MakeVector vs vs vs)))'
        inner = ev(ct, 'X', 'vx', ev(ct, 'Y', 'vy', ev(ct, 'Z', 'vz', ev(ct, 'Yaw', 'vyaw', ev(ct, 'Scale', 'vs', add)))))
        body.append(f'''
  (bind c{cn} (Variables|Default|GetHISM{cn}))
  (Components|InstancedStaticMesh|ClearInstances :self c{cn})
  (Utilities|Array|Clear (Variables|Default|GetTrasformi))
  (for i (range 0 {n})
    {inner})
  (Components|InstancedStaticMesh|AddInstances :self c{cn} :InstanceTransforms (Variables|Default|GetTrasformi) :bShouldReturnIndices false :bWorldSpace false)''')
    BT.write_graph_dsl(g, '(fn ConstructionScript ()' + ''.join(body) + '\n  (Utilities|Array|Clear (Variables|Default|GetTrasformi)))')
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp)
    lab = bpn.replace('BP_', '')
    for x in EAS.get_all_level_actors():
        if x.get_actor_label() == lab: x.destroy_actor()
    ac = EAS.spawn_actor_from_class(EAL.load_blueprint_class(f'/Game/Toscana/Blueprint/{bpn}'), unreal.Vector(0, 0, 0)); ac.set_actor_label(lab)
    for c in ac.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent): print(lab, c.get_name(), c.get_instance_count())
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
