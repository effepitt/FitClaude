"""BP_MH_{Mateo,Vivian}_Greco: tag 'Corpo' sul Body (BP_Camminata lo cerca con FindComponentByTag) e stesse
impostazioni di tick/ombre del Body dei pellegrini, così prestazioni e ombre restano quelle dell'opzione Pellegrini."""
import unreal
EAL = unreal.EditorAssetLibrary
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor()
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SL = unreal.SubobjectDataBlueprintFunctionLibrary
def comps(bp):
    out = {}
    for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
        d = SL.get_data(h); o = SL.get_object(d)
        if isinstance(o, unreal.SkeletalMeshComponent): out[str(SL.get_variable_name(d))] = o
    return out
PROPS = ['visibility_based_anim_tick_option', 'enable_update_rate_optimizations', 'cast_shadow']
for chi in ['Mateo', 'Vivian']:
    rif = comps(unreal.load_asset(f'/Game/Toscana/MetaHumans/Unpacked/MH_{chi}/BP_MH_{chi}'))
    bp = unreal.load_asset(f'/Game/Toscana/MetaHumans/Greci/Unpacked/MH_{chi}_Greco/BP_MH_{chi}_Greco')
    gc = comps(bp)
    for n, c in gc.items():
        r = rif.get(n) or rif.get('Body')
        for p in PROPS:
            c.set_editor_property(p, r.get_editor_property(p))
    gc['Body'].set_editor_property('component_tags', ['Corpo'])
    print(chi, {n: [str(c.get_editor_property(p)) for p in PROPS] for n, c in gc.items()})
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); print('salvato', EAL.save_loaded_asset(bp))
print('OK')
