"""Ombra delle nuvole (stessa formula di 13_cielo.py) da aggiungere al colore base di un materiale."""
import unreal
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
mpc = unreal.load_asset('/Game/Toscana/Cielo/MPC_Cielo'); tx = unreal.load_asset('/Game/Toscana/Cielo/T_Nuvole')
DENS = '''
float2 w = Wind.xy * T;
float n = Texture2DSample(Tex, TexSampler, (Pp + w) / 600000.0).r * 0.82 + Texture2DSample(Tex, TexSampler, (Pp + w * 1.6) / 140000.0).g * 0.18;
'''
SHADOW = '''
float2 Pp = WP.xy + SunDir.xy / max(SunDir.z, 0.2) * (H - WP.z);
''' + DENS + '''
return 1.0 - Str * saturate((n - (1.0 - Cov)) * Sharp);
'''
def E(m, cls, x, y, **p):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in p.items(): e.set_editor_property(k, v)
    return e
def P(m, name, x, y): return E(m, unreal.MaterialExpressionCollectionParameter, x, y, collection=mpc, parameter_name=name)
def custom(m, code, ins, out_type, x, y, desc):
    c = E(m, unreal.MaterialExpressionCustom, x, y, code=code, output_type=out_type, description=desc)
    ci = []
    for n in ins:
        i = unreal.CustomInput(); i.set_editor_property('input_name', n); ci.append(i)
    c.set_editor_property('inputs', ci); return c
def add_shadow(mat):
    prev = MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_BASE_COLOR)
    out = MEL.get_material_property_input_node_output_name(mat, unreal.MaterialProperty.MP_BASE_COLOR)
    c = custom(mat, SHADOW, ['Tex', 'T', 'WP', 'Cov', 'Sharp', 'Wind', 'H', 'SunDir', 'Str'], unreal.CustomMaterialOutputType.CMOT_FLOAT1, 400, 600, 'OmbraNuvole')
    x0, y0 = -100, 600
    ts = E(mat, unreal.MaterialExpressionTextureObject, x0, y0, texture=tx); MEL.connect_material_expressions(ts, '', c, 'Tex')
    tm = E(mat, unreal.MaterialExpressionTime, x0, y0 + 80); MEL.connect_material_expressions(tm, '', c, 'T')
    wp = E(mat, unreal.MaterialExpressionWorldPosition, x0, y0 + 160); MEL.connect_material_expressions(wp, '', c, 'WP')
    for i, (pin, name) in enumerate([('Cov', 'Copertura'), ('Sharp', 'Nitidezza'), ('Wind', 'Vento'), ('H', 'AltezzaNubi'), ('SunDir', 'SoleDir'), ('Str', 'OmbraNuvole')]):
        MEL.connect_material_expressions(P(mat, name, x0, y0 + 240 + i * 70), '', c, pin)
    mul = E(mat, unreal.MaterialExpressionMultiply, 700, 300)
    MEL.connect_material_expressions(prev, out, mul, 'A'); MEL.connect_material_expressions(c, '', mul, 'B')
    MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
