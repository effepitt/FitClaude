"""Cielo su iPad (mobile, ES3.1): lo SkyAtmosphere su mobile non si disegna da solo, serve una mesh con un materiale
IsSky che usa i nodi SkyAtmosphere. Senza, il cielo è nero e lo SkyLight (cattura della scena) cattura nero: i
compagni diventano sagome scure. Qui:
- M_CieloAtmosfera: non illuminato, opaco, IsSky; emissivo = SkyAtmosphereViewLuminance + disco del sole
  (SkyAtmosphereLightDiskLuminance, luce 0). Sul Mac dà lo stesso colore dell'atmosfera, quindi resta sempre visibile.
- attore Cielo_Atmosfera: SM_SkySphere centrata come la cupola delle nuvole (Cielo_Nuvole, raggio 150 km) ma più
  grande (180 km), così le nuvole traslucide restano davanti.
Salva il livello (fare prima il backup)."""
import unreal
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
P = '/Game/Toscana/Materiali/M_CieloAtmosfera'
if EAL.does_asset_exist(P):
    m = unreal.load_asset(P); MEL.delete_all_material_expressions(m)
else:
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_CieloAtmosfera', '/Game/Toscana/Materiali', unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
m.set_editor_property('is_sky', True)
m.set_editor_property('two_sided', True)
vl = MEL.create_material_expression(m, unreal.MaterialExpressionSkyAtmosphereViewLuminance, -500, 0)
dk = MEL.create_material_expression(m, unreal.MaterialExpressionSkyAtmosphereLightDiskLuminance, -500, 150)
ad = MEL.create_material_expression(m, unreal.MaterialExpressionAdd, -200, 50)
MEL.connect_material_expressions(vl, '', ad, 'A'); MEL.connect_material_expressions(dk, '', ad, 'B')
MEL.connect_material_property(ad, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(m); EAL.save_loaded_asset(m)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'Cielo_Atmosfera': a.destroy_actor()
sm = unreal.load_asset('/Engine/EngineSky/SM_SkySphere')
b = sm.get_bounding_box(); r = max(b.max.x, b.max.z)
a = EAS.spawn_actor_from_object(sm, unreal.Vector(806400, 806400, 0)); a.set_actor_label('Cielo_Atmosfera')
s = 18000000.0 / r; a.set_actor_scale3d(unreal.Vector(s, s, s))
c = a.static_mesh_component; c.set_material(0, m)
c.set_editor_property('cast_shadow', False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
c.set_collision_profile_name('NoCollision')
a.set_mobility(unreal.ComponentMobility.STATIC)
print('is_sky', m.get_editor_property('is_sky'), 'scala', round(s, 1))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print('OK')
