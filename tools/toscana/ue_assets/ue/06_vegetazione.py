import sys; sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
import importlib, bp_common; importlib.reload(bp_common); from bp_common import *
import json
_N = json.load(open('/Users/main/fitclaude-toscana/tools/toscana/out/meta.json'))['counts']
TIPI = [  # nome, mesh, n (da meta.json), cull (cm)
    ('Bosco', 'SM_AlberoBosco', _N['bosco'], 150000), ('Quercia', 'SM_Quercia', _N['quercia'], 200000), ('Olivo', 'SM_Olivo', _N['olivo'], 200000),
    ('Cipresso', 'SM_Cipresso', _N['cipresso'], 600000), ('Casale', 'SM_Casale', _N['casale'], 600000), ('Rotoballa', 'Megascans/SM_MS_Rotoballa', _N['rotoballa'], 120000),
    ('Annesso', 'V2/SM_Annesso', _N['annesso'], 600000), ('Pioppo', 'V2/SM_Pioppo', _N['pioppo'], 200000), ('Salice', 'V2/SM_Salice', _N['salice'], 170000)]
unreal.EditorAssetLibrary.delete_asset('/Game/Toscana/Blueprint/BP_VegetazioneToscana')
bp = get_bp('BP_VegetazioneToscana', unreal.Actor)
for nome, mesh, n, cull in TIPI:
    c = add_comp(bp, unreal.HierarchicalInstancedStaticMeshComponent, 'HISM_' + nome)
    c.set_editor_property('static_mesh', unreal.load_asset(f'/Game/Toscana/Mesh/{mesh}'))
    c.set_editor_property('instance_start_cull_distance', int(cull * 0.85))
    c.set_editor_property('instance_end_cull_distance', int(cull))
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if nome == 'Rotoballa': c.set_editor_property('relative_location', unreal.Vector(0, 0, -60))  # pivot Megascans alla base, posizioni a +0,6 m
    c.set_editor_property('cast_shadow', nome != 'Bosco' or True)
from editor_toolset.toolsets.blueprint import ContainerType
BT.add_struct_variable(bp, 'Trasformi', unreal.Transform.static_struct(), container_type=ContainerType.ARRAY)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
g = BT.get_graph(bp, 'UserConstructionScript')
print([list(BT.find_node_types(g, f))[:3] for f in ['GetHISM_Bosco', 'GetTrasformi', 'Array|Clear', 'MakeRotator', 'MakeTransform']])
def ev(ct, row, var, inner):
    return f'(bind {var} (DataTable|EvaluateCurveTableRow :CurveTable "{ct}" :RowName "{row}" :InXY i) (:RowFound {inner}) (:RowNotFound))'
body = []
for nome, mesh, n, cull in TIPI:
    ct = f'/Game/Toscana/Dati/CT_Pos_{nome}.CT_Pos_{nome}'
    add = '(Utilities|Array|Add (Variables|Default|GetTrasformi) (Math|Transform|MakeTransform :Location (Math|Vector|MakeVector vx vy vz) :Rotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw vyaw) :Scale (Math|Vector|MakeVector vs vs vs)))'
    inner = ev(ct, 'X', 'vx', ev(ct, 'Y', 'vy', ev(ct, 'Z', 'vz', ev(ct, 'Yaw', 'vyaw', ev(ct, 'Scale', 'vs', add)))))
    body.append(f'''
  (bind c{nome} (Variables|Default|GetHISM{nome}))
  (Components|InstancedStaticMesh|ClearInstances :self c{nome})
  (Utilities|Array|Clear (Variables|Default|GetTrasformi))
  (for i (range 0 {n})
    {inner})
  (Components|InstancedStaticMesh|AddInstances :self c{nome} :InstanceTransforms (Variables|Default|GetTrasformi) :bShouldReturnIndices false :bWorldSpace false)''')
dsl = '(fn ConstructionScript ()' + ''.join(body) + '\n  (Utilities|Array|Clear (Variables|Default|GetTrasformi)))'
BT.write_graph_dsl(g, dsl)
print(BT.read_graph_dsl(g)[:1500])
unreal.EditorAssetLibrary.save_loaded_asset(bp)
