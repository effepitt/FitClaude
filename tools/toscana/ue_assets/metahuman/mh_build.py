"""Crea i viaggiatori MetaHuman (da preset) e li costruisce con la pipeline OPTIMIZED/LOW (mobile)."""
import unreal, time
EAL = unreal.EditorAssetLibrary
ss = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
D = '/Game/Toscana/MetaHumans'
NOMI = [line.strip() for line in open('/Users/main/fitclaude-toscana/tools/toscana/ue_assets/metahuman/viaggiatori.txt') if line.strip()]
for n in NOMI:
    dst = f'{D}/MH_{n}'
    if not EAL.does_asset_exist(dst): EAL.duplicate_asset(f'/MetaHumanCharacter/Optional/Presets/{n}', dst)
    ch = unreal.load_asset(dst)
    print(n, 'can build', ss.can_build_meta_human(ch) if hasattr(ss, 'can_build_meta_human') else '?')
    if not ss.try_add_object_to_edit(ch): print('non modificabile', n); continue
    try:
        t0 = time.time()
        bp = unreal.MetaHumanCharacterEditorBuildParameters()
        bp.pipeline_type = unreal.MetaHumanDefaultPipelineType.OPTIMIZED
        bp.pipeline_quality = unreal.MetaHumanQualityLevel.LOW
        bp.absolute_build_path = f'{D}/Build'
        bp.common_folder_path = f'{D}/Common'
        bp.enable_wardrobe_item_validation = False
        ss.build_meta_human(character=ch, params=bp)
        print(n, 'build s', round(time.time() - t0, 1))
    finally:
        if ss.is_object_added_for_editing(ch): ss.remove_object_to_edit(ch)
    EAL.save_loaded_asset(ch)
print([a for a in EAL.list_assets(f'{D}/Build', recursive=True)][:60])
