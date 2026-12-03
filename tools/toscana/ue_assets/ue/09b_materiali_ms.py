import unreal, re
MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
# LOD per la rotoballa Megascans (786 tris -> LOD1 ~30%)
sm = unreal.load_asset('/Game/Toscana/Mesh/Megascans/SM_MS_Rotoballa')
opt = unreal.EditorScriptingMeshReductionOptions(); opt.auto_compute_lod_screen_size = True
opt.reduction_settings = [unreal.EditorScriptingMeshReductionSettings(1.0, 1.0), unreal.EditorScriptingMeshReductionSettings(0.3, 0.25)]
print('lod', SMS.set_lods_with_notification(sm, opt, False), [sm.get_num_triangles(l) for l in range(SMS.get_lod_count(sm))])
EAL.save_loaded_asset(sm)

# Materiale landscape con dettagli Megascans: stesso grafo di 04_materials (3 campioni di dettaglio), nuove texture e medie di luminanza
src = open('/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue/04_materials.py').read()
land = src[:src.index('# ---------------- Master per mesh')]
land = land.replace("new_mat('M_LandscapeToscana')", "new_mat('M_LandscapeToscanaMS')")
land = land.replace("('T_Ghiaia_D', 300), ('T_Erba_D', 550), ('T_Sottobosco_D', 800)", "('Megascans/T_MS_Ghiaia_D', 300), ('Megascans/T_MS_Erba_D', 550), ('Megascans/T_MS_Sottobosco_D', 800)")
land = land.replace("(0.70, 0.45, 0.30)", "(0.174, 0.091, 0.040)")
assert 'M_LandscapeToscanaMS' in land and 'T_MS_Erba_D' in land and '0.091' in land
exec(land)
mland = unreal.load_asset('/Game/Toscana/Materiali/M_LandscapeToscanaMS')
L = [x for x in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(x, unreal.Landscape)][0]
L.set_editor_property('landscape_material', mland)

# Mesh: corteccia, pietra, coppi -> Megascans; rotoballa -> mesh + texture Megascans
def t(n): return unreal.load_asset(f'/Game/Toscana/Texture/Megascans/{n}')
for mi_name, tn in [('MI_Corteccia', 'T_MS_Corteccia_D'), ('MI_Pietra', 'T_MS_Pietra_D'), ('MI_Coppi', 'T_MS_Coppi_D')]:
    i = unreal.load_asset(f'/Game/Toscana/Materiali/{mi_name}')
    MEL.set_material_instance_texture_parameter_value(i, 'Diffusa', t(tn))
    MEL.set_material_instance_vector_parameter_value(i, 'Tinta', unreal.LinearColor(1, 1, 1, 1))
    EAL.save_loaded_asset(i)
p = '/Game/Toscana/Materiali/MI_MS_Rotoballa'
if not EAL.does_asset_exist(p):
    AT.create_asset('MI_MS_Rotoballa', '/Game/Toscana/Materiali', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
i = unreal.load_asset(p); MEL.set_material_instance_parent(i, unreal.load_asset('/Game/Toscana/Materiali/M_MeshToscana'))
MEL.set_material_instance_texture_parameter_value(i, 'Diffusa', t('T_MS_Rotoballa_D'))
MEL.set_material_instance_vector_parameter_value(i, 'Tinta', unreal.LinearColor(1, 1, 1, 1))
MEL.set_material_instance_scalar_parameter_value(i, 'Variazione', 0.15)
EAL.save_loaded_asset(i)
sm.set_material(0, i); EAL.save_loaded_asset(sm)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print('ok materiali MS')
