"""Ritmo dei passi dei compagni un po' più lento (richiesta di Fabio, 8 dicembre: sul tapis i suoi passi sono
leggermente meno frequenti). RitmoNaturale (vedi 16_audio_camminata.py) sfuma tra il ritmo 'senza scivolamento'
(km/h / 10,8) e la cadenza media di una persona (58 + 11,5 passi/min per km/h); 0,75 dà circa il 9% di passi in meno (8-11%):
a 5 km/h 105 passi/min invece di 116 (a 4 km/h 93 invece di 104, a 6 km/h 117 invece di 127), con i piedi che
scivolano meno. Imposta il valore nel Blueprint e nell'attore del livello (backup prima)."""
import unreal
RITMO = 0.75
bp = unreal.load_asset('/Game/Toscana/Blueprint/BP_Camminata')
cdo = unreal.get_default_object(unreal.BlueprintEditorLibrary.generated_class(bp))
cdo.set_editor_property('RitmoNaturale', RITMO); unreal.EditorAssetLibrary.save_loaded_asset(bp)
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if a.get_class().get_name() == 'BP_Camminata_C':
        a.set_editor_property('RitmoNaturale', RITMO); print('attore', a.get_actor_label(), a.get_editor_property('RitmoNaturale'))
unreal.EditorLevelLibrary.save_current_level()
print('OK 35')
