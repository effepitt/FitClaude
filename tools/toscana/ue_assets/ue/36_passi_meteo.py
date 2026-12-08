"""Passi secondo il tempo: importa passo_bagnato_1..4 e passo_neve_1..4 (audio/prepara_passi_meteo.py) in
/Game/Toscana/Audio/Meteo con le stesse impostazioni dei passi sulla ghiaia (attenuazione, classe, qualità).
BP_CieloToscano (30b) scambia l'elenco Passi di BP_Camminata: bagnati solo mentre piove (non dopo la pioggia), neve quando
il suolo è imbiancato, ghiaia altrimenti. Da eseguire prima di 30b."""
import unreal, os
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary
src = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'AudioMeteo'); D = '/Game/Toscana/Audio/Meteo'
nomi = [f'passo_{k}_{i}' for k in ['bagnato', 'neve'] for i in range(1, 5)]
tasks = []
for n in nomi:
    t = unreal.AssetImportTask(); t.filename = os.path.join(src, n + '.wav'); t.destination_path = D
    t.destination_name = 'S_' + n; t.replace_existing = True; t.automated = True; t.save = False; tasks.append(t)
AT.import_asset_tasks(tasks)
ref = unreal.load_asset('/Game/Toscana/Audio/S_passo_ghiaia_1')
for n in nomi:
    w = unreal.load_asset(f'{D}/S_{n}')
    for k in ['attenuation_settings', 'sound_class_object', 'compression_quality', 'virtualization_mode']:
        try: w.set_editor_property(k, ref.get_editor_property(k))
        except Exception as e: print('salto', k, e)
    w.set_editor_property('looping', False)
    EAL.save_loaded_asset(w)
print('OK 36', nomi)
