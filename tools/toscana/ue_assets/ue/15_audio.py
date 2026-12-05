"""Suoni ambientali: importa i WAV (Saved/ImportSource/Audio), crea classe e mix sonori, attenuazioni,
e piazza nel livello gli emettitori spaziali calcolati da audio/posizioni_audio.py (cartella 'Audio')."""
import unreal, os, json
EAL = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'Audio')
D = '/Game/Toscana/Audio'

def crea(nome, cls, factory):
    p = f'{D}/{nome}'
    return unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(nome, D, cls, factory)

classe = crea('SC_Toscana', unreal.SoundClass, unreal.SoundClassFactory())
mix = crea('SMix_Toscana', unreal.SoundMix, unreal.SoundMixFactory())
EAL.save_loaded_asset(classe); EAL.save_loaded_asset(mix)

# import
tasks = []
for f in sorted(os.listdir(SRC)):
    if not f.endswith('.wav'): continue
    t = unreal.AssetImportTask(); t.filename = os.path.join(SRC, f); t.destination_path = D
    t.destination_name = 'S_' + f[:-4]; t.replace_existing = True; t.automated = True; t.save = False
    tasks.append(t)
AT.import_asset_tasks(tasks)

# attenuazioni: (nome, raggio interno cm, distanza di dissolvenza cm)
ATT = {'campane': (8000, 150000), 'acqua': (600, 11000), 'cane': (1500, 30000), 'galline': (800, 9000),
       'campanacci': (1500, 22000), 'trattore': (5000, 120000)}
att = {}
for k, (r, fall) in ATT.items():
    a = crea(f'ATT_{k}', unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    s = a.get_editor_property('attenuation')
    s.set_editor_property('attenuate', True); s.set_editor_property('spatialize', True)
    s.set_editor_property('attenuation_shape', unreal.AttenuationShape.SPHERE)
    s.set_editor_property('attenuation_shape_extents', unreal.Vector(r, 0, 0))
    s.set_editor_property('falloff_distance', fall)
    s.set_editor_property('distance_algorithm', unreal.AttenuationDistanceModel.NATURAL_SOUND)
    try: s.set_editor_property('attenuate_with_lpf', True); s.set_editor_property('lpf_radius_min', r); s.set_editor_property('lpf_radius_max', r + fall)
    except Exception as e: print('lpf', e)
    a.set_editor_property('attenuation', s); EAL.save_loaded_asset(a); att[k] = a

LOOP = ['vento', 'allodole', 'cornacchie', 'acqua', 'cane', 'galline', 'campanacci', 'trattore']
for f in os.listdir(SRC):
    if not f.endswith('.wav'): continue
    n = f[:-4]; w = unreal.load_asset(f'{D}/S_{n}')
    w.set_editor_property('looping', n in LOOP)
    w.set_editor_property('sound_class_object', classe)
    w.set_editor_property('compression_quality', 35)
    if n.replace('_2', '') in att: w.set_editor_property('attenuation_settings', att[n.replace('_2', '')])
    try: w.set_editor_property('virtualization_mode', unreal.VirtualizationMode.RESTART if n in LOOP else unreal.VirtualizationMode.DISABLED)
    except Exception as e: print('virt', e)
    EAL.save_loaded_asset(w)

# emettitori nel livello
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    if str(a.get_folder_path()).startswith('Audio'): a.destroy_actor()
E = json.load(open(os.path.join(SRC, 'emettitori.json')))
VOL = {'campane': 1.0, 'acqua': 0.55, 'cane': 0.7, 'galline': 0.6, 'campanacci': 0.6, 'trattore': 0.5}
tot = 0
for k, pts in E.items():
    for i, p in enumerate(pts):
        w = unreal.load_asset(f'{D}/S_{k}_2' if k == 'campane' and i % 2 else f'{D}/S_{k}')   # due campanili diversi
        a = EAS.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(*p), unreal.Rotator(0, 0, 0))
        a.set_actor_label(f'Suono_{k}_{i:03d}'); a.set_folder_path(f'Audio/{k}')
        c = a.get_component_by_class(unreal.AudioComponent)
        c.set_editor_property('sound', w); c.set_editor_property('volume_multiplier', VOL[k])
        # le campane non sono in loop: le fa suonare BP_Camminata ogni tanto, solo dal campanile più vicino
        c.set_editor_property('auto_activate', k != 'campane')
        if k == 'campane': a.tags = [unreal.Name('Campanile')]
        # sfasa i loop di emettitori dello stesso tipo, così non suonano all'unisono
        c.set_editor_property('pitch_multiplier', 1.0 + ((i * 37) % 11 - 5) * 0.012)
        tot += 1
print('emettitori', tot, {k: len(v) for k, v in E.items()})
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
