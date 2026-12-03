import unreal, os
SRC = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'Dati', 'T_AltezzeRG.png')
t = unreal.AssetImportTask(); t.filename = SRC; t.destination_path = '/Game/Toscana/Dati'; t.automated = True; t.replace_existing = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
tex = unreal.load_asset('/Game/Toscana/Dati/T_AltezzeRG')
tex.set_editor_property('srgb', False)
tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
tex.set_editor_property('filter', unreal.TextureFilter.TF_NEAREST)
tex.set_editor_property('never_stream', True)
tex.set_editor_property('power_of_two_mode', unreal.TexturePowerOfTwoSetting.NONE)
print('tex', tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
world = unreal.EditorLevelLibrary.get_editor_world()
RL = unreal.RenderingLibrary
rt = RL.create_render_target2d(world, 4033, 4033, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
canvas, size, ctx = RL.begin_draw_canvas_to_render_target(world, rt)
canvas.draw_texture(tex, unreal.Vector2D(0, 0), unreal.Vector2D(4033, 4033), unreal.Vector2D(0, 0), unreal.Vector2D(1, 1), unreal.LinearColor(1, 1, 1, 1), unreal.BlendMode.BLEND_OPAQUE)
RL.end_draw_canvas_to_render_target(world, ctx)
for px in [(2000, 2000), (3000, 100)]:
    c = RL.read_render_target_raw_pixel(world, rt, px[0], px[1], False) if hasattr(RL, 'read_render_target_raw_pixel') else RL.read_render_target_pixel(world, rt, px[0], px[1])
    print('rt pixel', px, c)
land = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, unreal.Landscape)][0]
print('import', land.landscape_import_heightmap_from_render_target(rt, True))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
