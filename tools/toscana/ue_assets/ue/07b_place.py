import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() in ('Camminata',) or isinstance(a, unreal.PlayerStart): print('rm', a.get_actor_label()); EAS.destroy_actor(a)
cls = unreal.EditorAssetLibrary.load_blueprint_class('/Game/Toscana/Blueprint/BP_Camminata')
a = EAS.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0))
a.set_actor_label('Camminata')
a.set_editor_property('auto_possess_player', unreal.AutoReceiveInput.PLAYER0)
print(a.get_editor_property('auto_possess_player'), a.get_editor_property('SpeedKmh'), a.get_editor_property('Percorso'))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
