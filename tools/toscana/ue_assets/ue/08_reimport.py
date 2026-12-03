import unreal, os
SRC = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'Dati')
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary
def imp(files, dest, factory=None):
    tasks = []
    for f in files:
        t = unreal.AssetImportTask(); t.filename = f; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = True
        if factory: t.factory = factory
        tasks.append(t)
    AT.import_asset_tasks(tasks); return [p for t in tasks for p in t.imported_object_paths]
for p in imp([os.path.join(SRC, f) for f in ('T_Colormap.png', 'T_Maschere_RGB.png')], '/Game/Toscana/Texture'):
    t = unreal.load_asset(p); n = t.get_name()
    if n == 'T_Maschere_RGB': t.set_editor_property('srgb', False)
    t.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); t.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
    EAL.save_loaded_asset(t); print('tex', n)
ctf = unreal.CSVImportFactory(); s = ctf.automated_import_settings
s.import_type = unreal.CSVImportType.ECSV_CURVE_TABLE; s.import_curve_interp_mode = unreal.RichCurveInterpMode.RCIM_LINEAR
cts = imp([os.path.join(SRC, f) for f in sorted(os.listdir(SRC)) if f.endswith('.csv')], '/Game/Toscana/Dati', factory=ctf)
print('ct', cts)
