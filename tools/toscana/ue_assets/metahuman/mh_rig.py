"""Auto-rigging (servizio cloud Epic, solo giunti) dei viaggiatori elencati in viaggiatori.txt.
Richiede il login Epic nell'editor. Lanciato su richiesta esplicita di Fabio (scelta A)."""
import unreal, time
EAL = unreal.EditorAssetLibrary
ss = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
D = '/Game/Toscana/MetaHumans'
NOMI = [l.strip() for l in open('/Users/main/fitclaude-toscana/tools/toscana/ue_assets/metahuman/viaggiatori.txt') if l.strip()]
for n in NOMI:
    dst = f'{D}/MH_{n}'
    if not EAL.does_asset_exist(dst): EAL.duplicate_asset(f'/MetaHumanCharacter/Optional/Presets/{n}', dst)
    ch = unreal.load_asset(dst)
    if ss.can_build_meta_human(ch): print(n, 'già pronto'); continue
    if not ss.try_add_object_to_edit(ch): print(n, 'non modificabile'); continue
    try:
        p = unreal.MetaHumanCharacterAutoRiggingRequestParams()
        p.blocking = True; p.report_progress = False
        p.rig_type = unreal.MetaHumanRigType.JOINTS_ONLY
        t = time.time(); ss.request_auto_rigging(ch, p)
        print(n, 'rig s', round(time.time() - t, 1), 'can build', ss.can_build_meta_human(ch, True))
    finally:
        if ss.is_object_added_for_editing(ch): ss.remove_object_to_edit(ch)
    EAL.save_loaded_asset(ch)
