import unreal
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MAP = '/Game/Toscana/Mappe/Toscana_ValDOrcia'
if unreal.EditorAssetLibrary.does_asset_exist(MAP): LES.load_level(MAP)
else:
    try: LES.new_level(MAP, False)
    except TypeError: LES.new_level(MAP)
def spawn(cls, loc=(0, 0, 0), rot=(0, 0, 0), label=None):
    a = EAS.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot)); 
    if label: a.set_actor_label(label)
    return a
for a in EAS.get_all_level_actors():
    if a.get_actor_label().startswith('Luce_'): a.destroy_actor()
C = (806400, 806400, 60000)  # centro del landscape (16,128 km)
sun = spawn(unreal.DirectionalLight, C, (-32, 135, 0), 'Luce_Sole')  # pitch roll yaw: sole basso da sud-ovest (pomeriggio)
sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=-32, yaw=-135), False)
lc = sun.light_component
lc.set_mobility(unreal.ComponentMobility.MOVABLE); lc.set_intensity(8.0)
lc.set_editor_property('atmosphere_sun_light', True); lc.set_light_color(unreal.LinearColor(1.0, 0.95, 0.86))
lc.set_editor_property('dynamic_shadow_distance_movable_light', 12000.0)
lc.set_editor_property('dynamic_shadow_cascades', 3)
lc.set_editor_property('far_shadow_cascade_count', 0)
sky = spawn(unreal.SkyAtmosphere, C, label='Luce_Atmosfera')
skl = spawn(unreal.SkyLight, C, label='Luce_Cielo')
skc = skl.get_component_by_class(unreal.SkyLightComponent)
skc.set_mobility(unreal.ComponentMobility.MOVABLE); skc.set_editor_property('real_time_capture', False); skc.set_intensity(1.0)
fog = spawn(unreal.ExponentialHeightFog, (C[0], C[1], 30000), label='Luce_Foschia')
fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
fc.set_editor_property('fog_density', 0.012); fc.set_editor_property('fog_height_falloff', 0.06)
fc.set_editor_property('fog_inscattering_luminance', unreal.LinearColor(0.62, 0.68, 0.78))
fc.set_editor_property('start_distance', 800.0)
pp = spawn(unreal.PostProcessVolume, C, label='Luce_PostProcess')
pp.set_editor_property('unbound', True)
s = pp.settings
s.set_editor_property('override_auto_exposure_method', True); s.set_editor_property('auto_exposure_method', unreal.AutoExposureMethod.AEM_MANUAL)
s.set_editor_property('override_auto_exposure_bias', True); s.set_editor_property('auto_exposure_bias', 12.5)
s.set_editor_property('override_bloom_intensity', True); s.set_editor_property('bloom_intensity', 0.3)
pp.set_editor_property('settings', s)
skc.recapture_sky()
LES.save_current_level()
print('livello ok', unreal.EditorLevelLibrary.get_editor_world().get_path_name())
