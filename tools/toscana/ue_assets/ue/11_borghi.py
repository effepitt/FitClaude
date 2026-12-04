import sys; sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
import importlib, bp_common, json, os; importlib.reload(bp_common); from bp_common import *
CNT = json.load(open(os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'Dati', 'conteggi_borghi.json')))
TIPI = [(f'B{k}', f'CT_Borgo_{k}', f'SM_B_{k}', n, 1100000) for k, n in CNT['borghi'].items()] + \
       [(f'L{k}', f'CT_Lontano_{k}', f'SM_B_{k}', n, 0) for k, n in CNT['lontani'].items()]
unreal.EditorAssetLibrary.delete_asset('/Game/Toscana/Blueprint/BP_BorghiToscana')
bp = get_bp('BP_BorghiToscana', unreal.Actor)
for nome, ct, mesh, n, cull in TIPI:
    c = add_comp(bp, unreal.HierarchicalInstancedStaticMeshComponent, 'HISM_' + nome)
    c.set_editor_property('static_mesh', unreal.load_asset(f'/Game/Toscana/Mesh/V2/{mesh}'))
    if cull:
        c.set_editor_property('instance_start_cull_distance', int(cull * 0.9)); c.set_editor_property('instance_end_cull_distance', int(cull))
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if nome.startswith('L'): c.set_editor_property('cast_shadow', False)
from editor_toolset.toolsets.blueprint import ContainerType
BT.add_struct_variable(bp, 'Trasformi', unreal.Transform.static_struct(), container_type=ContainerType.ARRAY)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
g = BT.get_graph(bp, 'UserConstructionScript')
def ev(ct, row, var, inner):
    return f'(bind {var} (DataTable|EvaluateCurveTableRow :CurveTable "{ct}" :RowName "{row}" :InXY i) (:RowFound {inner}) (:RowNotFound))'
body = []
for nome, ctn, mesh, n, cull in TIPI:
    ct = f'/Game/Toscana/Dati/{ctn}.{ctn}'
    add = '(Utilities|Array|Add (Variables|Default|GetTrasformi) (Math|Transform|MakeTransform :Location (Math|Vector|MakeVector vx vy vz) :Rotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw vyaw) :Scale (Math|Vector|MakeVector (/ sx 100.0) (/ sy 100.0) (/ sz 100.0))))'
    inner = ev(ct, 'X', 'vx', ev(ct, 'Y', 'vy', ev(ct, 'Z', 'vz', ev(ct, 'Yaw', 'vyaw', ev(ct, 'SX', 'sx', ev(ct, 'SY', 'sy', ev(ct, 'SZ', 'sz', add)))))))
    nn = nome.replace('_', '')
    body.append(f'''
  (bind c{nn} (Variables|Default|GetHISM{nn}))
  (Components|InstancedStaticMesh|ClearInstances :self c{nn})
  (Utilities|Array|Clear (Variables|Default|GetTrasformi))
  (for i (range 0 {n})
    {inner})
  (Components|InstancedStaticMesh|AddInstances :self c{nn} :InstanceTransforms (Variables|Default|GetTrasformi) :bShouldReturnIndices false :bWorldSpace false)''')
dsl = '(fn ConstructionScript ()' + ''.join(body) + '\n  (Utilities|Array|Clear (Variables|Default|GetTrasformi)))'
BT.write_graph_dsl(g, dsl)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'BorghiToscana': a.destroy_actor()
a = EAS.spawn_actor_from_class(unreal.EditorAssetLibrary.load_blueprint_class('/Game/Toscana/Blueprint/BP_BorghiToscana'), unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
a.set_actor_label('BorghiToscana')
for c in a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent): print(c.get_name(), c.get_instance_count())
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
