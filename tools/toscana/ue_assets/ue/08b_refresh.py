import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
A = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}
sp = A['PercorsoToscana'].get_component_by_class(unreal.SplineComponent)
L = sp.get_spline_length(); print('punti', sp.get_number_of_spline_points(), 'km', L/1e5)
world = unreal.EditorLevelLibrary.get_editor_world()
err = []
for k in range(0, 33):
    p = sp.get_location_at_distance_along_spline(k*100000.0 % L, unreal.SplineCoordinateSpace.WORLD)
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(p.x, p.y, 300000), unreal.Vector(p.x, p.y, -300000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    z = hit.to_tuple()[4].z if hit else None
    err.append(round(p.z - z) if z is not None else None)
print('spline - terreno (cm) per km:', err)
vg = A['VegetazioneToscana']
print('istanze', sum(c.get_instance_count() for c in vg.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
