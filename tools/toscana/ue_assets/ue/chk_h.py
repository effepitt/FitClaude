import unreal
land = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, unreal.Landscape)][0]
print('prima', land.get_actor_location())
land.set_actor_location(land.get_actor_location() + unreal.Vector(806400, 806400, 0), False, False)
print('dopo', land.get_actor_location(), land.get_actor_bounds(False)[0])
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
world = unreal.EditorLevelLibrary.get_editor_world()
out = []
for (i, j) in [(500, 500), (2000, 2000), (3000, 100), (100, 3000), (1000, 3500), (3500, 1200)]:
    x, y = i * 400.0, j * 400.0
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 200000), unreal.Vector(x, y, -200000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    out.append((i, j, round(hit.to_tuple()[4].z) if hit else None))
print(out)
