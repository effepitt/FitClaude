import unreal, json, os
a = [x for x in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if x.get_actor_label() == 'PercorsoToscana'][0]
sp = a.get_component_by_class(unreal.SplineComponent)
out = {}
for km in [0.0, 1.0, 7.0, 14.0, 25.0]:
    d = km * 100000
    p = sp.get_location_at_distance_along_spline(d, unreal.SplineCoordinateSpace.WORLD)
    r = sp.get_rotation_at_distance_along_spline(d, unreal.SplineCoordinateSpace.WORLD)
    out[str(km)] = [p.x, p.y, p.z + 165, 0.0, r.yaw]
json.dump(out, open('/private/tmp/claude-501/-Users-main-Documents-Unreal-Projects-PIttUnrealTest/ca13e46d-7114-4c13-9ad9-6c54b9f2e2f0/scratchpad/poses.json', 'w'))
print(out)
