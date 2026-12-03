"""Importa i Megascans (texture 1K + rotoballa low) e sostituisce i segnaposto."""
import unreal, os, re
SRC = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'Megascans')
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
DT = '/Game/Toscana/Texture/Megascans'
TEX = {  # nome UE: (cartella, file)
 'T_MS_Ghiaia_D': ('ground_gravel_sezndd1a_1k', 'Ground_Gravel_sezndd1a_1K_BaseColor.jpg'),
 'T_MS_Erba_D': ('dried_grass_pjwfo0_1k', 'Dried_Grass_pjwfo0_1K_BaseColor.jpg'),
 'T_MS_Sottobosco_D': ('forest_floor_sfjmafua_1k', 'Forest_Floor_sfjmafua_1K_BaseColor.jpg'),
 'T_MS_Corteccia_D': ('oak_bark_thqpeg2s_1k', 'Oak_Bark_thqpeg2s_1K_BaseColor.jpg'),
 'T_MS_Coppi_D': ('red_roof_tiles_tfqnfggs_1k', 'Red_Roof_Tiles_tfqnfggs_1K_BaseColor.jpg'),
 'T_MS_Pietra_D': ('stone_wall_teqlebdg_1k', 'Stone_Wall_teqlebdg_1K_BaseColor.jpg'),
 'T_MS_Rotoballa_D': ('round_hay_bale_rlcay_low', 'Round_Hay_Bale_rlCay_Low_1K_BaseColor.jpg'),
}
tasks = []
for name, (d, f) in TEX.items():
    t = unreal.AssetImportTask(); t.filename = os.path.join(SRC, d, f); t.destination_path = DT; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = False; tasks.append(t)
AT.import_asset_tasks(tasks)
for name in TEX:
    t = unreal.load_asset(f'{DT}/{name}')
    t.set_editor_property('max_texture_size', 1024); t.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
    EAL.save_loaded_asset(t)
print('texture', len(TEX))

# --- rotoballa Megascans (low)
o = unreal.FbxImportUI(); o.import_mesh = True; o.import_materials = False; o.import_textures = False; o.import_as_skeletal = False
o.static_mesh_import_data.combine_meshes = True; o.static_mesh_import_data.auto_generate_collision = False
t = unreal.AssetImportTask(); t.filename = os.path.join(SRC, 'round_hay_bale_rlcay_low', 'Round_Hay_Bale_rlCay_Low.fbx')
t.destination_path = '/Game/Toscana/Mesh/Megascans'; t.destination_name = 'SM_MS_Rotoballa'; t.automated = True; t.replace_existing = True; t.options = o
AT.import_asset_tasks([t])
sm = unreal.load_asset('/Game/Toscana/Mesh/Megascans/SM_MS_Rotoballa')
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
b = sm.get_bounding_box()
print('rotoballa bounds', b.min, b.max, 'LOD', SMS.get_lod_count(sm), 'tris', [SMS.get_number_triangles(sm, l) if hasattr(SMS, 'get_number_triangles') else '?' for l in range(SMS.get_lod_count(sm))], 'slot', sm.get_num_sections(0))
