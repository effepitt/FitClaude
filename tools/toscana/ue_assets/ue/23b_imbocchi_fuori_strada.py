"""Applica out/imbocchi_corretti.csv (imbocchi_fuori_strada.py) agli attori Imbocco_* già nel livello, senza rifare 23_manufatti."""
import unreal, csv
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
CORR = {'Imbocco_' + r['Name']: r for r in csv.DictReader(open('/Users/main/fitclaude-toscana/tools/toscana/out/imbocchi_corretti.csv'))}
for a in EAS.get_all_level_actors():
    r = CORR.get(a.get_actor_label())
    if not r: continue
    if not r['X']: print('IB tolto', a.get_actor_label()); EAS.destroy_actor(a); continue
    a.set_actor_location_and_rotation(unreal.Vector(float(r['X']), float(r['Y']), float(r['Z'])), unreal.Rotator(roll=0, pitch=0, yaw=float(r['Yaw'])), False, False)
    print('IB spostato', a.get_actor_label(), r['Spostamento_m'], 'm')
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(); print('IB livello salvato')
print('OK')
