import unreal, os
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary
SRC = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'Dati')
out = {}
for f, name in [('orizzonte.obj', 'SM_Orizzonte'), ('fiumi.obj', 'SM_Fiumi')]:
    t = unreal.AssetImportTask(); t.filename = os.path.join(SRC, f); t.destination_path = '/Game/Toscana/Mesh/V2'; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    AT.import_asset_tasks([t]); print(f, list(t.imported_object_paths))
for p in EAL.list_assets('/Game/Toscana/Mesh/V2', recursive=False):
    if 'rizzonte' in p or 'iumi' in p:
        a = unreal.load_asset(p); print(p, type(a).__name__, a.get_bounding_box() if isinstance(a, unreal.StaticMesh) else '')
# niente collisioni: la box semplice dell'orizzonte coprirebbe tutto il landscape
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for n in ('SM_Orizzonte', 'SM_Fiumi'):
    sm = unreal.load_asset(f'/Game/Toscana/Mesh/V2/{n}'); SMS.remove_collisions(sm); EAL.save_loaded_asset(sm)
