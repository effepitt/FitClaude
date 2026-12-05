"""Crea /Game/Toscana/Blueprint/E_AspettoCompagni (le voci si aggiungono dall'editor dell'enum: Python non lo permette)."""
import unreal
EAL = unreal.EditorAssetLibrary
P = '/Game/Toscana/Blueprint/E_AspettoCompagni'
if not EAL.does_asset_exist(P):
    e = unreal.AssetToolsHelpers.get_asset_tools().create_asset('E_AspettoCompagni', '/Game/Toscana/Blueprint', unreal.UserDefinedEnum, unreal.EnumFactory())
    EAL.save_loaded_asset(e)
e = unreal.load_asset(P)
unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).open_editor_for_assets([e])
print('OK')
