"""Asset per l'ora del giorno e le impronte sulla neve (usati da 30b):
- S_grilli (audio/prepara_grilli.py): grilli della notte, loop non spaziale come S_cicale;
- M_Impronta: impronta di scarpa sulla neve per le istanze di BP_CieloToscano.Impronte (Plane di Engine/BasicShapes,
  -50..50 in X e Y; X lungo il piede, tallone verso -X). Traslucida illuminata, forma procedurale (tallone + pianta).
  Il momento in cui l'impronta è stata lasciata sta nella scala Z dell'istanza (il piano è piatto, la scala Z non lo
  deforma): Z = 1 + (tempo di gioco mod 1000); Z < 0,5 = istanza libera, invisibile.
  Resta piena per 18 s, poi sfuma in 10 s; si vede solo se il suolo è innevato (MPC_Meteo.CoperturaNeve > 0,25)."""
import unreal, os
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
D = '/Game/Toscana/Audio/Meteo'
src = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'AudioMeteo', 'grilli.wav')
t = unreal.AssetImportTask(); t.filename = src; t.destination_path = D; t.destination_name = 'S_grilli'
t.replace_existing = True; t.automated = True; t.save = False
AT.import_asset_tasks([t])
ref = unreal.load_asset(f'{D}/S_cicale'); w = unreal.load_asset(f'{D}/S_grilli')
for k in ['sound_class_object', 'compression_quality', 'virtualization_mode', 'attenuation_settings']:
    try: w.set_editor_property(k, ref.get_editor_property(k))
    except Exception as e: print('salto', k, e)
w.set_editor_property('looping', True)
EAL.save_loaded_asset(w)

P = '/Game/Toscana/Cielo/M_Impronta'
if EAL.does_asset_exist(P):
    m = unreal.load_asset(P); MEL.delete_all_material_expressions(m)
else:
    m = AT.create_asset('M_Impronta', '/Game/Toscana/Cielo', unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
m.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE)
m.set_editor_property('used_with_instanced_static_meshes', True)
def E(cls, x, y, **pp):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in pp.items(): e.set_editor_property(k, v)
    return e
mpc = unreal.load_asset('/Game/Toscana/Cielo/MPC_Meteo')
# scala Z dell'istanza, calcolata nel vertex shader e passata ai pixel
TP = unreal.MaterialPositionTransformSource
c0 = E(unreal.MaterialExpressionConstant3Vector, -1500, 400, constant=unreal.LinearColor(0, 0, 0, 0))
c1 = E(unreal.MaterialExpressionConstant3Vector, -1500, 500, constant=unreal.LinearColor(0, 0, 1, 0))
p0 = E(unreal.MaterialExpressionTransformPosition, -1300, 400, transform_source_type=TP.TRANSFORMPOSSOURCE_INSTANCE, transform_type=TP.TRANSFORMPOSSOURCE_WORLD)
p1 = E(unreal.MaterialExpressionTransformPosition, -1300, 500, transform_source_type=TP.TRANSFORMPOSSOURCE_INSTANCE, transform_type=TP.TRANSFORMPOSSOURCE_WORLD)
MEL.connect_material_expressions(c0, '', p0, ''); MEL.connect_material_expressions(c1, '', p1, '')
sub = E(unreal.MaterialExpressionSubtract, -1100, 450)
MEL.connect_material_expressions(p1, '', sub, 'A'); MEL.connect_material_expressions(p0, '', sub, 'B')
ln = E(unreal.MaterialExpressionLength, -950, 450); MEL.connect_material_expressions(sub, '', ln, '')
vi = E(unreal.MaterialExpressionVertexInterpolator, -800, 450); MEL.connect_material_expressions(ln, '', vi, '')
cu = E(unreal.MaterialExpressionCustom, -400, 200, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, description='Impronta', code='''
if (S < 0.5) return 0.0;
float nasce = S - 1.0;
float eta = fmod(fmod(T, 1000.0) - nasce + 2000.0, 1000.0);
float vita = saturate(1.0 - (eta - 18.0) / 10.0);
float neve = saturate((Cop - 0.25) * 2.5);
float x = LP.x / 50.0, y = LP.y / 50.0;
float d1 = pow((x + 0.55) / 0.42, 2.0) + pow(y / 0.70, 2.0);
float d2 = pow((x - 0.28) / 0.70, 2.0) + pow(y / 0.95, 2.0);
float d = min(d1, d2);
float forma = saturate((1.0 - d) * 4.0);
return forma * vita * neve * 0.75;''')
ins = []
for n in ['LP', 'S', 'T', 'Cop']:
    ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
cu.set_editor_property('inputs', ins)
MEL.connect_material_expressions(E(unreal.MaterialExpressionLocalPosition, -800, 200), '', cu, 'LP')
MEL.connect_material_expressions(vi, '', cu, 'S')
MEL.connect_material_expressions(E(unreal.MaterialExpressionTime, -800, 550), '', cu, 'T')
MEL.connect_material_expressions(E(unreal.MaterialExpressionCollectionParameter, -800, 650, collection=mpc, parameter_name='CoperturaNeve'), '', cu, 'Cop')
MEL.connect_material_property(cu, '', unreal.MaterialProperty.MP_OPACITY)
MEL.connect_material_property(E(unreal.MaterialExpressionConstant3Vector, -400, -100, constant=unreal.LinearColor(0.40, 0.46, 0.57, 1)), '', unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(E(unreal.MaterialExpressionConstant, -400, 0, r=0.9), '', unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(E(unreal.MaterialExpressionConstant, -400, 80, r=0.2), '', unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m); EAL.save_loaded_asset(m)
print('OK 37')
