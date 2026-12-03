import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'PercorsoToscana': a.destroy_actor()
cls = unreal.EditorAssetLibrary.load_blueprint_class('/Game/Toscana/Blueprint/BP_PercorsoToscana')
a = EAS.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0)); a.set_actor_label('PercorsoToscana')
sp = a.get_component_by_class(unreal.SplineComponent)
print('punti', sp.get_number_of_spline_points(), 'lunghezza km', sp.get_spline_length() / 100000, 'chiusa', sp.is_closed_loop())
print('p0', sp.get_location_at_spline_point(0, unreal.SplineCoordinateSpace.WORLD), 'plast', sp.get_location_at_spline_point(sp.get_number_of_spline_points() - 1, unreal.SplineCoordinateSpace.WORLD))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
