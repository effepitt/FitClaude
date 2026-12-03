import unreal
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if a.get_actor_label() == 'Luce_Foschia':
        fc = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        fc.set_editor_property('fog_density', 0.0025); fc.set_editor_property('fog_height_falloff', 0.2)
        a.set_actor_location(unreal.Vector(806400, 806400, -5000), False, False)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
