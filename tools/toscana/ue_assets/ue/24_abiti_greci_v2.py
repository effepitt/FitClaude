"""Abiti greci v2 (blender/abiti_greci.py -> Saved/ImportSource/AbitiGreci/out_v2) in /Game/Comuni/AbitiGreci:
reimporta mesh (scheletro metahuman_base_skel) e texture, materiali a due facce (il drappo ripiegato mostra
anche il rovescio), e nel BeginPlay di BP_MH_*_Greco rimette la leader pose del Body su tutti i figli (abito,
sandali; il Face ha un suo AnimBP e EnableMasterPose lo salta), come fa già lo script di costruzione: così vale anche per gli attori creati a runtime."""
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor(), 'PIE in corso: non tocco nulla'
D = '/Game/Comuni/AbitiGreci'
O = unreal.Paths.project_saved_dir() + 'ImportSource/AbitiGreci/out_v2'
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary
skel = unreal.load_asset('/MetaHumanCharacter/Female/Medium/NormalWeight/Body/metahuman_base_skel')
tasks = []
for n in ['SKM_Himation_M', 'SKM_Sandali_M', 'SKM_Chitone_F', 'SKM_Sandali_F']:
    t = unreal.AssetImportTask(); t.filename = f'{O}/{n}.fbx'; t.destination_path = D; t.destination_name = n
    t.automated = True; t.replace_existing = True; t.save = True
    ui = unreal.FbxImportUI(); ui.import_mesh = True; ui.import_as_skeletal = True; ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    ui.skeleton = skel; ui.import_materials = True; ui.import_textures = False; ui.import_animations = False; ui.create_physics_asset = False
    ui.skeletal_mesh_import_data.set_editor_property('import_morph_targets', False)
    ui.skeletal_mesh_import_data.set_editor_property('use_t0_as_ref_pose', False)
    t.options = ui; tasks.append(t)
for n in ['T_Himation_M_D', 'T_Sandali_M_D', 'T_Chitone_F_D', 'T_Sandali_F_D']:
    t = unreal.AssetImportTask(); t.filename = f'{O}/{n}.png'; t.destination_path = D; t.destination_name = n
    t.automated = True; t.replace_existing = True; t.save = True; tasks.append(t)
import os
if not os.environ.get('SOLO_BP'): AT.import_asset_tasks(tasks)
for t in tasks: print('AG import', t.destination_name, len(t.imported_object_paths))
for n in ['Himation_M', 'Sandali_M', 'Chitone_F', 'Sandali_F']:
    sk = unreal.load_asset(f'{D}/SKM_{n}')
    m = unreal.load_asset(f'{D}/M_SKM_{n}')
    o = m.get_editor_property('base_property_overrides')
    o.set_editor_property('override_two_sided', True); o.set_editor_property('two_sided', True)
    m.set_editor_property('base_property_overrides', o)
    if 'Sandali' not in n: unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(m, 'DiffuseColorMapWeight', 0.8)
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(m, 'SpecularColor', unreal.LinearColor(0.04, 0.04, 0.04, 1))
    unreal.MaterialEditingLibrary.update_material_instance(m); EAL.save_loaded_asset(m)
    mats = [s.get_editor_property('material_interface') for s in sk.get_editor_property('materials')]
    print('AG', n, 'materiali', [x.get_name() if x else None for x in mats], 'due facce', o.get_editor_property('two_sided'),
          'lod0 tris', sk.get_editor_property('skeleton').get_name())
BEGIN = '''(event EventBeginPlay
  (CallFunction|EnableMasterPose :SkeletalMeshComponent (Variables|Default|GetAbito))
  (CallFunction|EnableMasterPose :SkeletalMeshComponent (Variables|Default|GetSandali)))'''
for chi in ('Mateo', 'Vivian'):
    bp = unreal.load_asset(f'/Game/Toscana/MetaHumans/Greci/Unpacked/MH_{chi}_Greco/BP_MH_{chi}_Greco')
    g = BT.get_graph(bp, 'EventGraph')
    BT.write_graph_dsl(g, BEGIN)        # sostituisce solo l'evento BeginPlay, gli altri eventi restano
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp)
    print('AG BeginPlay', chi, BT.read_graph_dsl(g).replace('\n', ' ')[:700])
print('OK')
