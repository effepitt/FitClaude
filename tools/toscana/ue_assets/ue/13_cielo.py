"""Cielo leggero per mobile: texture di nuvole procedurale, MPC_Cielo, M_Nuvole (cupola traslucida unlit
con proiezione su un piano di nubi), attore 'Cielo_Nuvole' e ombre delle nuvole su terreno e mesh."""
import unreal, os
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
D = '/Game/Toscana/Cielo'
SRC = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'Cielo', 'T_Nuvole.png')
t = unreal.AssetImportTask(); t.filename = SRC; t.destination_path = D; t.automated = True; t.replace_existing = True; t.save = True
AT.import_asset_tasks([t])
tx = unreal.load_asset(f'{D}/T_Nuvole')
tx.set_editor_property('srgb', False); tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)   # non compressa: su iPad l'ASTC rende i bordi delle nuvole a puntini
tx.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD); EAL.save_loaded_asset(tx)

# --- MPC ---
if not EAL.does_asset_exist(f'{D}/MPC_Cielo'):
    AT.create_asset('MPC_Cielo', D, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
mpc = unreal.load_asset(f'{D}/MPC_Cielo')
SC = {'Copertura': 0.5, 'Nitidezza': 5.0, 'AltezzaNubi': 180000.0, 'OmbraNuvole': 0.35, 'Opacita': 1.0}
VC = {'Vento': unreal.LinearColor(900, 350, 0, 0), 'SoleDir': unreal.LinearColor(-0.6, 0.6, 0.53, 0),
      'ColoreLuce': unreal.LinearColor(1.0, 0.97, 0.92, 1), 'ColoreOmbra': unreal.LinearColor(0.55, 0.6, 0.7, 1)}
sp = []
for k, v in SC.items():
    p = unreal.CollectionScalarParameter(); p.set_editor_property('parameter_name', k); p.set_editor_property('default_value', v); sp.append(p)
vp = []
for k, v in VC.items():
    p = unreal.CollectionVectorParameter(); p.set_editor_property('parameter_name', k); p.set_editor_property('default_value', v); vp.append(p)
mpc.set_editor_property('scalar_parameters', sp); mpc.set_editor_property('vector_parameters', vp); EAL.save_loaded_asset(mpc)

def E(m, cls, x, y, **p):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in p.items(): e.set_editor_property(k, v)
    return e
def P(m, name, x, y):
    return E(m, unreal.MaterialExpressionCollectionParameter, x, y, collection=mpc, parameter_name=name)
def custom(m, code, ins, out_type, x, y, desc):
    c = E(m, unreal.MaterialExpressionCustom, x, y, code=code, output_type=out_type, description=desc)
    ci = []
    for n in ins:
        i = unreal.CustomInput(); i.set_editor_property('input_name', n); ci.append(i)
    c.set_editor_property('inputs', ci)
    return c
# bias di mip 2: il dettaglio fine della texture, tagliato dalla Nitidezza, dava bordi a puntini (visibili su iPad senza TSR)
DENS = '''
float2 w = Wind.xy * T;
float n = Texture2DSampleBias(Tex, TexSampler, (Pp + w) / 600000.0, 2.0).r * 0.88 + Texture2DSampleBias(Tex, TexSampler, (Pp + w * 1.6) / 140000.0, 3.0).g * 0.12;
'''
SKY = '''
float3 d = normalize(WP - Cam);
float dz = max(d.z, 0.012);
float2 Pp = Cam.xy + d.xy * max(H - Cam.z, 1000.0) / dz;
''' + DENS + '''
float dens = saturate((n - (1.0 - Cov)) * Sharp);
float2 so = normalize(SunDir.xy + 1e-4) * 6000.0;
float2 P2 = Pp + so;
float n2 = Texture2DSampleBias(Tex, TexSampler, (P2 + w) / 600000.0, 2.0).r * 0.88 + Texture2DSampleBias(Tex, TexSampler, (P2 + w * 1.6) / 140000.0, 3.0).g * 0.12;
float d2 = saturate((n2 - (1.0 - Cov)) * Sharp);
float lit = saturate(0.6 + (dens - d2) * 1.8 - dens * 0.3);
float3 col = lerp(COmbra, CLuce, lit);
float fade = saturate((d.z - 0.015) * 5.0);
return float4(col, dens * fade * Opac);
'''
SHADOW = '''
float2 Pp = WP.xy + SunDir.xy / max(SunDir.z, 0.2) * (H - WP.z);
''' + DENS + '''
return 1.0 - Str * saturate((n - (1.0 - Cov)) * Sharp);
'''
def wire_custom(m, c, x0, y0, extra, vi=False):
    ts = E(m, unreal.MaterialExpressionTextureObject, x0, y0, texture=tx)
    MEL.connect_material_expressions(ts, '', c, 'Tex')
    tm = E(m, unreal.MaterialExpressionTime, x0, y0 + 80); MEL.connect_material_expressions(tm, '', c, 'T')
    wp = E(m, unreal.MaterialExpressionWorldPosition, x0, y0 + 160)
    if vi:   # cupola a 180 km: su iPad la WorldPosition per pixel è rumorosa (nuvole a puntini), la si prende dal vertex shader
        v = E(m, unreal.MaterialExpressionVertexInterpolator, x0 + 200, y0 + 160); MEL.connect_material_expressions(wp, '', v, ''); wp = v
    MEL.connect_material_expressions(wp, '', c, 'WP')
    for i, (pin, name) in enumerate([('Cov', 'Copertura'), ('Sharp', 'Nitidezza'), ('Wind', 'Vento'), ('H', 'AltezzaNubi'), ('SunDir', 'SoleDir')] + extra):
        MEL.connect_material_expressions(P(m, name, x0, y0 + 240 + i * 70), '', c, pin)

# --- M_Nuvole ---
if EAL.does_asset_exist(f'{D}/M_Nuvole'): EAL.delete_asset(f'{D}/M_Nuvole')
m = AT.create_asset('M_Nuvole', D, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('float_precision_mode', unreal.MaterialFloatPrecisionMode.MFPM_FULL)   # su iPad la mezza precisione rende le nuvole a chiazze
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('two_sided', True)
for prop, val in [('use_translucency_vertex_fog', False), ('apply_fogging', False), ('apply_cloud_fogging', False), ('disable_depth_test', False), ('writes_to_velocity', False)]:
    try: m.set_editor_property(prop, val)
    except Exception as e: print('prop', prop, 'n/a')
c = custom(m, SKY, ['Tex', 'T', 'WP', 'Cam', 'Cov', 'Sharp', 'Wind', 'H', 'SunDir', 'CLuce', 'COmbra', 'Opac'], unreal.CustomMaterialOutputType.CMOT_FLOAT4, -400, 0, 'Nuvole')
wire_custom(m, c, -900, -200, [('CLuce', 'ColoreLuce'), ('COmbra', 'ColoreOmbra'), ('Opac', 'Opacita')], vi=True)
cam = E(m, unreal.MaterialExpressionCameraPositionWS, -900, 700); MEL.connect_material_expressions(cam, '', c, 'Cam')
rgb = E(m, unreal.MaterialExpressionComponentMask, -150, -60, r=True, g=True, b=True, a=False)
al = E(m, unreal.MaterialExpressionComponentMask, -150, 80, r=False, g=False, b=False, a=True)
MEL.connect_material_expressions(c, '', rgb, ''); MEL.connect_material_expressions(c, '', al, '')
MEL.connect_material_property(rgb, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.connect_material_property(al, '', unreal.MaterialProperty.MP_OPACITY)
MEL.recompile_material(m); EAL.save_loaded_asset(m); print('M_Nuvole ok')

# --- funzione ombra nelle materiali esistenti (moltiplica il colore base) ---
def add_shadow(path):
    mat = unreal.load_asset(path)
    if mat is None: print('manca', path); return
    for e in MEL.get_material_expressions(mat) if hasattr(MEL, 'get_material_expressions') else []:
        if isinstance(e, unreal.MaterialExpressionCustom) and e.get_editor_property('description') == 'OmbraNuvole':
            print('già presente', path); return
    prev = MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_BASE_COLOR)
    out = MEL.get_material_property_input_node_output_name(mat, unreal.MaterialProperty.MP_BASE_COLOR)
    c = custom(mat, SHADOW, ['Tex', 'T', 'WP', 'Cov', 'Sharp', 'Wind', 'H', 'SunDir', 'Str'], unreal.CustomMaterialOutputType.CMOT_FLOAT1, 400, 600, 'OmbraNuvole')
    wire_custom(mat, c, -100, 600, [('Str', 'OmbraNuvole')])
    mul = E(mat, unreal.MaterialExpressionMultiply, 700, 300)
    MEL.connect_material_expressions(prev, out, mul, 'A'); MEL.connect_material_expressions(c, '', mul, 'B')
    MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.recompile_material(mat); EAL.save_loaded_asset(mat); print('ombra ->', path, 'da', prev.get_name() if prev else None, out)
for p in ['/Game/Toscana/Materiali/M_LandscapeToscana', '/Game/Toscana/Materiali/M_MeshToscana', '/Game/Toscana/Materiali/M_BorgoToscana']:
    add_shadow(p)

# --- cupola ---
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'Cielo_Nuvole': a.destroy_actor()
sm = unreal.load_asset('/Engine/EngineSky/SM_SkySphere')
b = sm.get_bounding_box(); r = max(b.max.x, b.max.z); print('skysphere r', r)
a = EAS.spawn_actor_from_object(sm, unreal.Vector(806400, 806400, 0)); a.set_actor_label('Cielo_Nuvole')
s = 15000000.0 / r; a.set_actor_scale3d(unreal.Vector(s, s, s))
c = a.static_mesh_component; c.set_material(0, m)
c.set_editor_property('cast_shadow', False); c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
c.set_editor_property('bounds_scale', 1.0); c.set_editor_property('translucency_sort_priority', -100)
a.set_mobility(unreal.ComponentMobility.STATIC)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(); print('cielo ok')
