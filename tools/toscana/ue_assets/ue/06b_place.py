import unreal, time
try:
    eng = unreal.get_engine(); eng.set_editor_property('maximum_loop_iteration_count', 20000000); print('loop max', eng.get_editor_property('maximum_loop_iteration_count'))
except Exception as e: print('loopmax E', e)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'VegetazioneToscana': a.destroy_actor()
cls = unreal.EditorAssetLibrary.load_blueprint_class('/Game/Toscana/Blueprint/BP_VegetazioneToscana')
t0 = time.time()
a = EAS.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0)); a.set_actor_label('VegetazioneToscana')
print('tempo s', round(time.time() - t0, 1))
for c in a.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent):
    print(c.get_name(), c.get_instance_count())
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
