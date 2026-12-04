import unreal, json
exec(open('/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue/03_heights.py').read())
meta = json.load(open('/Users/main/fitclaude-toscana/tools/toscana/out/meta.json'))
land = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, unreal.Landscape)][0]
s = meta['landscape_scale']; land.set_actor_scale3d(unreal.Vector(*s)); print('scala', land.get_actor_scale3d(), land.get_actor_location())
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
