import unreal, os
SRC = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource')
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary
# struct di prova non più usata
unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).close_all_editors_for_asset(unreal.load_asset('/Game/Toscana/Dati/S_PuntoXYZ')) if EAL.does_asset_exist('/Game/Toscana/Dati/S_PuntoXYZ') else None
if EAL.does_asset_exist('/Game/Toscana/Dati/S_PuntoXYZ'): EAL.delete_asset('/Game/Toscana/Dati/S_PuntoXYZ')

def imp(files, dest, factory=None, opts=None):
    tasks = []
    for f in files:
        t = unreal.AssetImportTask(); t.filename = f; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = False
        if factory: t.factory = factory
        if opts: t.options = opts
        tasks.append(t)
    AT.import_asset_tasks(tasks)
    return [p for t in tasks for p in t.imported_object_paths]

# --- texture
tex = imp([os.path.join(SRC, 'Texture', f) for f in sorted(os.listdir(os.path.join(SRC, 'Texture')))], '/Game/Toscana/Texture')
tex += imp([os.path.join(SRC, 'Dati', f) for f in ('T_Colormap.png', 'T_Maschere_RGB.png')], '/Game/Toscana/Texture')
for p in tex:
    t = unreal.load_asset(p)
    n = t.get_name()
    if n.endswith('_N'):
        t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property('srgb', False)
    if n == 'T_Maschere_RGB':
        t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT); t.set_editor_property('srgb', False)
        t.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); t.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
    if n == 'T_Colormap':
        t.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); t.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
    if n not in ('T_Colormap', 'T_Maschere_RGB'):
        t.set_editor_property('max_texture_size', 1024)
        t.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
    EAL.save_loaded_asset(t)
print('texture', len(tex))

# --- mesh
o = unreal.FbxImportUI(); o.import_mesh = True; o.import_materials = False; o.import_textures = False; o.import_as_skeletal = False
o.static_mesh_import_data.combine_meshes = True; o.static_mesh_import_data.auto_generate_collision = False
o.static_mesh_import_data.set_editor_property('import_uniform_scale', 1.0)
meshes = imp([os.path.join(SRC, 'Mesh', f) for f in sorted(os.listdir(os.path.join(SRC, 'Mesh')))], '/Game/Toscana/Mesh', opts=o)
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for p in meshes:
    sm = unreal.load_asset(p)
    b = sm.get_bounding_box(); print(sm.get_name(), b.min, b.max, 'tris', SMS.get_number_triangles(sm, 0) if hasattr(SMS,'get_number_triangles') else '')
    EAL.save_loaded_asset(sm)

# --- CurveTable
ctf = unreal.CSVImportFactory(); s = ctf.automated_import_settings
s.import_type = unreal.CSVImportType.ECSV_CURVE_TABLE
s.import_curve_interp_mode = unreal.RichCurveInterpMode.RCIM_LINEAR
cts = imp([os.path.join(SRC, 'Dati', f) for f in sorted(os.listdir(os.path.join(SRC, 'Dati'))) if f.endswith('.csv')], '/Game/Toscana/Dati', factory=ctf)
for p in cts: EAL.save_loaded_asset(unreal.load_asset(p))
print('curvetable', cts)
