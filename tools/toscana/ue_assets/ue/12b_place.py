import unreal, os
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
SRC = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'Dati'); D = '/Game/Toscana/Materiali'
t = unreal.AssetImportTask(); t.filename = os.path.join(SRC, 'orizzonte_color.png'); t.destination_path = '/Game/Toscana/Texture'; t.destination_name = 'T_Orizzonte'
t.automated = True; t.replace_existing = True; t.save = True; AT.import_asset_tasks([t])
tx = unreal.load_asset('/Game/Toscana/Texture/T_Orizzonte'); tx.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); tx.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP); EAL.save_loaded_asset(tx)
def E(m, cls, x, y, **p):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in p.items(): e.set_editor_property(k, v)
    return e
def newm(n):
    p = f'{D}/{n}'
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    return AT.create_asset(n, D, unreal.Material, unreal.MaterialFactoryNew())
m = newm('M_Orizzonte')
ts = E(m, unreal.MaterialExpressionTextureSample, -500, 0, texture=tx)
MEL.connect_material_property(ts, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
r = E(m, unreal.MaterialExpressionConstant, -300, 200, r=1.0); MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
s = E(m, unreal.MaterialExpressionConstant, -300, 300, r=0.1); MEL.connect_material_property(s, '', unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m); EAL.save_loaded_asset(m)
w = newm('M_Acqua')
c = E(w, unreal.MaterialExpressionConstant3Vector, -500, 0, constant=unreal.LinearColor(0.025, 0.055, 0.05, 1)); MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
r = E(w, unreal.MaterialExpressionConstant, -300, 200, r=0.07); MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
s = E(w, unreal.MaterialExpressionConstant, -300, 300, r=0.6); MEL.connect_material_property(s, '', unreal.MaterialProperty.MP_SPECULAR)
w.set_editor_property('two_sided', True)
MEL.recompile_material(w); EAL.save_loaded_asset(w)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for lab, mesh, mat, shadow in [('Orizzonte', 'SM_Orizzonte', m, False), ('Fiumi', 'SM_Fiumi', w, False)]:
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == lab: a.destroy_actor()
    sm = unreal.load_asset(f'/Game/Toscana/Mesh/V2/{mesh}')
    for i in range(sm.get_num_sections(0)): sm.set_material(i, mat)
    EAL.save_loaded_asset(sm)
    a = EAS.spawn_actor_from_object(sm, unreal.Vector(0, 0, 0)); a.set_actor_label(lab)
    a.set_actor_scale3d(unreal.Vector(1, -1, 1))   # l'import OBJ inverte Y
    if lab == "Fiumi": a.set_actor_location(unreal.Vector(0, 0, 45), False, False)   # +45 cm: i nastri non affondano nel terreno
    c = a.static_mesh_component; c.set_editor_property('cast_shadow', shadow); c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_mobility(unreal.ComponentMobility.STATIC)
    print(lab, a.get_actor_bounds(False))
# ponti: attori singoli, luce = 6 m * Scale lungo X (direzione strada), larghezza fissa
import csv
for a in EAS.get_all_level_actors():
    if a.get_actor_label().startswith('Ponte_'): a.destroy_actor()
sm = unreal.load_asset('/Game/Toscana/Mesh/V2/SM_Ponte')
for r in csv.DictReader(open('/Users/main/fitclaude-toscana/tools/toscana/out/pos_ponte.csv')):
    a = EAS.spawn_actor_from_object(sm, unreal.Vector(float(r['X']), float(r['Y']), float(r['Z'])), unreal.Rotator(0, 0, float(r['Yaw'])))
    s = float(r['Scale']); a.set_actor_scale3d(unreal.Vector(s, 1, min(1.0 + 0.25 * (s - 1), 2.0))); a.set_actor_label('Ponte_' + r['Name'])
    a.static_mesh_component.set_collision_profile_name('NoCollision'); a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
