"""Alleggerimenti per iPad, senza toccare la qualità su Mac/desktop.

1. Capelli MetaHuman: su iOS l'engine (BaseIOSEngine.ini) usa già le card senza simulazione
   (r.HairStrands.Strands=0, Simulation=0); qui lo ribadiamo nel device profile IOS.
2. MetaHuman: LOD scheletrico abbassato di uno su iOS (r.SkeletalMeshLODBias=1) e animazione a metà frequenza
   (a.URO.ForceAnimRate=2). ForceAnimRate agisce solo sui componenti con Update Rate Optimizations attive:
   le accendiamo su tutti gli SkeletalMesh dei 4 BP MetaHuman (su Mac, da vicino, URO aggiorna ogni frame).
3. Audio: concorrenza 'SCon_Ambiente' (max 20 voci, si fermano le più lontane) sui suoni ambientali ripetuti;
   le campane restano fuori dal limite. I loop sono virtualizzati (Restart), quindi riprendono avvicinandosi.
4. Ombre dinamiche: su iOS r.Shadow.DistanceScale=0.3 nelle ShadowQuality alte (sole: 120 m -> ~36 m).
"""
import unreal, os
EAL = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor()
CFG = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_config_dir())

# --- 1, 2: device profile IOS ---
open(os.path.join(CFG, 'DefaultDeviceProfiles.ini'), 'w').write("""; generato da tools/toscana/ue_assets/ue/27_profilo_leggero.py
[IOS DeviceProfile]
+CVars=r.HairStrands.Strands=0
+CVars=r.HairStrands.Simulation=0
+CVars=r.SkeletalMeshLODBias=1
+CVars=a.URO.ForceAnimRate=2
""")
# --- 4 (e LOD anche via scalability, che altrimenti potrebbe sovrascrivere il device profile) ---
os.makedirs(os.path.join(CFG, 'IOS'), exist_ok=True)
sc = '; generato da tools/toscana/ue_assets/ue/27_profilo_leggero.py\n'
for i, d in enumerate([0.2, 0.25, 0.3, 0.3]):
    sc += f'[ShadowQuality@{i}]\nr.Shadow.DistanceScale={d}\n\n'
for i, b in enumerate([2, 1, 1, 1]):
    sc += f'[ViewDistanceQuality@{i}]\nr.SkeletalMeshLODBias={b}\n\n'
open(os.path.join(CFG, 'IOS', 'IOSScalability.ini'), 'w').write(sc)
print('ini scritti in', CFG)

# --- 2: URO sui MetaHuman ---
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SL = unreal.SubobjectDataBlueprintFunctionLibrary
for p in ['/Game/Toscana/MetaHumans/Unpacked/MH_Mateo/BP_MH_Mateo', '/Game/Toscana/MetaHumans/Unpacked/MH_Vivian/BP_MH_Vivian',
          '/Game/Toscana/MetaHumans/Greci/Unpacked/MH_Mateo_Greco/BP_MH_Mateo_Greco',
          '/Game/Toscana/MetaHumans/Greci/Unpacked/MH_Vivian_Greco/BP_MH_Vivian_Greco']:
    bp = unreal.load_asset(p); n = 0
    for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
        o = SL.get_object(SL.get_data(h))
        if isinstance(o, unreal.SkeletalMeshComponent) and not o.get_editor_property('enable_update_rate_optimizations'):
            o.set_editor_property('enable_update_rate_optimizations', True); n += 1
    if n:
        unreal.BlueprintEditorLibrary.compile_blueprint(bp); print(p.split('/')[-1], 'URO su', n, 'componenti, salvato', EAL.save_loaded_asset(bp))
    else: print(p.split('/')[-1], 'URO già attivo')

# --- 3: concorrenza audio ---
D = '/Game/Toscana/Audio'
c = unreal.load_asset(f'{D}/SCon_Ambiente') if EAL.does_asset_exist(f'{D}/SCon_Ambiente') else \
    AT.create_asset('SCon_Ambiente', D, unreal.SoundConcurrency, unreal.SoundConcurrencyFactory())
s = c.get_editor_property('concurrency')
s.set_editor_property('max_count', 20)
s.set_editor_property('resolution_rule', unreal.MaxConcurrentResolutionRule.STOP_FARTHEST_THEN_OLDEST)
c.set_editor_property('concurrency', s); EAL.save_loaded_asset(c)
for k in ['acqua', 'cane', 'galline', 'campanacci', 'trattore']:
    w = unreal.load_asset(f'{D}/S_{k}')
    w.set_editor_property('override_concurrency', False)
    w.set_editor_property('concurrency_set', [c])
    print('concorrenza', k, w.get_editor_property('concurrency_set'), w.get_editor_property('virtualization_mode'), EAL.save_loaded_asset(w))
print('OK')
