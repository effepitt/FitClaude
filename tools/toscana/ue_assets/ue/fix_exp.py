import unreal
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if a.get_actor_label() == 'Luce_PostProcess':
        s = a.settings
        s.set_editor_property('override_auto_exposure_bias', True); s.set_editor_property('auto_exposure_bias', 0.0)
        s.set_editor_property('override_auto_exposure_apply_physical_camera_exposure', True); s.set_editor_property('auto_exposure_apply_physical_camera_exposure', False)
        a.set_editor_property('settings', s)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
