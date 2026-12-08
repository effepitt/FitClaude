"""Vetrina meteo (fase 2), parte A: asset.
- importa i suoni (Saved/ImportSource/AudioMeteo, da audio/prepara_meteo2.py) e le texture (Saved/ImportSource/Meteo,
  da meteo/texture_meteo.py);
- MPC_Meteo: aggiunge Pioggia, Neve, Bagnato, Lampo, Caldo (0..1) agli esistenti;
- M_Precipitazione + MI_Pioggia_Vicina/Lontana, MI_Neve_Vicina/Lontana: cilindri traslucidi attorno alla camera
  (coordinate cilindriche dal mondo, righe/fiocchi che scendono; niente particelle né volumetrie: leggero su iPad);
- M_LandscapeToscanaMS: terreno bagnato (più scuro e lucido) con MPC_Meteo.Bagnato.
Da eseguire dopo 28_meteo_fase1.py; poi 30b_meteo_vetrina_bp.py."""
import unreal, os
EAL = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
LC = unreal.LinearColor
SAV = unreal.Paths.project_saved_dir()
DA = '/Game/Toscana/Audio/Meteo'; DC = '/Game/Toscana/Cielo'

# --- suoni ---
src = os.path.join(SAV, 'ImportSource', 'AudioMeteo'); tasks = []
for f in sorted(os.listdir(src)):
    if not f.endswith('.wav'): continue
    t = unreal.AssetImportTask(); t.filename = os.path.join(src, f); t.destination_path = DA
    t.destination_name = 'S_' + f[:-4]; t.replace_existing = True; t.automated = True; t.save = False; tasks.append(t)
AT.import_asset_tasks(tasks)
classe = unreal.load_asset('/Game/Toscana/Audio/SC_Toscana')
for f in os.listdir(src):
    if not f.endswith('.wav'): continue
    n = f[:-4]; w = unreal.load_asset(f'{DA}/S_{n}')
    w.set_editor_property('looping', not n.startswith('tuono'))
    w.set_editor_property('sound_class_object', classe)
    w.set_editor_property('compression_quality', 35)
    EAL.save_loaded_asset(w)
print('suoni', sorted(f for f in os.listdir(src) if f.endswith('.wav')))

# --- texture ---
srt = os.path.join(SAV, 'ImportSource', 'Meteo')
for n in ['T_Pioggia', 'T_Neve']:
    t = unreal.AssetImportTask(); t.filename = os.path.join(srt, n + '.png'); t.destination_path = DC
    t.replace_existing = True; t.automated = True; t.save = False
    AT.import_asset_tasks([t])
    tx = unreal.load_asset(f'{DC}/{n}')
    tx.set_editor_property('srgb', False)
    tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_GRAYSCALE)
    tx.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
    EAL.save_loaded_asset(tx)

# --- MPC_Meteo ---
mpc = unreal.load_asset(f'{DC}/MPC_Meteo')
sp = list(mpc.get_editor_property('scalar_parameters')); have = [str(p.get_editor_property('parameter_name')) for p in sp]
for k in ['Pioggia', 'Neve', 'Bagnato', 'Lampo', 'Caldo']:
    if k in have: continue
    p = unreal.CollectionScalarParameter(); p.set_editor_property('parameter_name', k); p.set_editor_property('default_value', 0.0); sp.append(p)
mpc.set_editor_property('scalar_parameters', sp); EAL.save_loaded_asset(mpc)
print('MPC_Meteo', [str(p.get_editor_property('parameter_name')) for p in mpc.get_editor_property('scalar_parameters')])

# --- M_Precipitazione ---
def E(m, cls, x, y, **pp):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in pp.items(): e.set_editor_property(k, v)
    return e
p = f'{DC}/M_Precipitazione'
if EAL.does_asset_exist(p): m = unreal.load_asset(p); MEL.delete_all_material_expressions(m)
else: m = AT.create_asset('M_Precipitazione', DC, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('two_sided', True)
m.set_editor_property('float_precision_mode', unreal.MaterialFloatPrecisionMode.MFPM_FULL)
for prop, val in [('use_translucency_vertex_fog', False), ('writes_to_velocity', False)]:
    try: m.set_editor_property(prop, val)
    except Exception: pass
CODE = '''
float3 d = WP - OP;
float r = max(length(d.xy), 1.0);
float u = (atan2(d.y, d.x) / 6.2831853 + 0.5) * TileU;
float v = d.z / ScalaV + T * Vel;
u += sin(T * 0.9 + v * 2.3) * Ond;
float s = Texture2DSample(Tex, TexSampler, float2(u, v)).r;
float lato = saturate(1.0 - abs(N.z) * 1.5);
float alto = saturate(1.0 - abs(d.z) / Alt);
float vicino = saturate((length(WP - Cam) - 60.0) / 120.0);
return s * lato * alto * vicino * Forza * lerp(PPio, PNev, UsaNeve);
'''
c = E(m, unreal.MaterialExpressionCustom, -300, 0, code=CODE, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, description='Precipitazione')
ins = []
for n in ['Tex', 'WP', 'OP', 'N', 'Cam', 'T', 'TileU', 'ScalaV', 'Vel', 'Ond', 'Alt', 'Forza', 'UsaNeve', 'PPio', 'PNev']:
    ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
c.set_editor_property('inputs', ins)
def S(name, v, y): return E(m, unreal.MaterialExpressionScalarParameter, -700, y, parameter_name=name, default_value=v)
tobj = E(m, unreal.MaterialExpressionTextureObjectParameter, -700, -400, parameter_name='Texture', texture=unreal.load_asset(f'{DC}/T_Pioggia'))
MEL.connect_material_expressions(tobj, '', c, 'Tex')
MEL.connect_material_expressions(E(m, unreal.MaterialExpressionWorldPosition, -700, -320), '', c, 'WP')
MEL.connect_material_expressions(E(m, unreal.MaterialExpressionObjectPositionWS, -700, -260), '', c, 'OP')
MEL.connect_material_expressions(E(m, unreal.MaterialExpressionVertexNormalWS, -700, -200), '', c, 'N')
MEL.connect_material_expressions(E(m, unreal.MaterialExpressionCameraPositionWS, -700, -140), '', c, 'Cam')
MEL.connect_material_expressions(E(m, unreal.MaterialExpressionTime, -700, -80), '', c, 'T')
for i, (n, v) in enumerate([('TileU', 24.0), ('ScalaV', 500.0), ('Vel', 1.6), ('Ond', 0.0), ('Alt', 1400.0), ('Forza', 0.5), ('UsaNeve', 0.0)]):
    MEL.connect_material_expressions(S(n, v, i * 60), '', c, n)
mpc = unreal.load_asset(f'{DC}/MPC_Meteo')
for i, (pin, name) in enumerate([('PPio', 'Pioggia'), ('PNev', 'Neve')]):
    MEL.connect_material_expressions(E(m, unreal.MaterialExpressionCollectionParameter, -700, 460 + i * 60, collection=mpc, parameter_name=name), '', c, pin)
MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_OPACITY)
col = E(m, unreal.MaterialExpressionVectorParameter, -300, -200, parameter_name='Colore', default_value=LC(0.62, 0.66, 0.72, 1))
MEL.connect_material_property(col, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(m); EAL.save_loaded_asset(m)

# istanze: (nome, texture, TileU, ScalaV cm per ripetizione, velocità ripetizioni/s, ondeggio, forza, neve, colore)
ISTANZE = [('MI_Pioggia_Vicina', 'T_Pioggia', 10.0, 700.0, 1.25, 0.0, 0.55, 0.0, LC(0.66, 0.7, 0.76, 1)),
           ('MI_Pioggia_Lontana', 'T_Pioggia', 26.0, 450.0, 1.7, 0.0, 0.45, 0.0, LC(0.6, 0.64, 0.7, 1)),
           ('MI_Neve_Vicina', 'T_Neve', 8.0, 400.0, 0.28, 0.025, 0.9, 1.0, LC(0.95, 0.96, 1.0, 1)),
           ('MI_Neve_Lontana', 'T_Neve', 20.0, 300.0, 0.38, 0.015, 0.8, 1.0, LC(0.9, 0.92, 0.96, 1))]
for nome, tn, tu, sv, vel, ond, fz, neve, cc in ISTANZE:
    pi = f'{DC}/{nome}'
    if not EAL.does_asset_exist(pi):
        AT.create_asset(nome, DC, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi = unreal.load_asset(pi); MEL.set_material_instance_parent(mi, m)
    MEL.set_material_instance_texture_parameter_value(mi, 'Texture', unreal.load_asset(f'{DC}/{tn}'))
    for k, v in [('TileU', tu), ('ScalaV', sv), ('Vel', vel), ('Ond', ond), ('Forza', fz), ('UsaNeve', neve)]:
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.set_material_instance_vector_parameter_value(mi, 'Colore', cc)
    EAL.save_loaded_asset(mi)
print('precipitazioni ok')

# --- terreno bagnato ---
ml = unreal.load_asset('/Game/Toscana/Materiali/M_LandscapeToscanaMS')
base = MEL.get_material_property_input_node(ml, unreal.MaterialProperty.MP_BASE_COLOR)
if not (isinstance(base, unreal.MaterialExpressionMultiply) and base.get_editor_property('desc') == 'Bagnato'):
    bag = E(ml, unreal.MaterialExpressionCollectionParameter, 900, 1100, collection=mpc, parameter_name='Bagnato')
    lc = E(ml, unreal.MaterialExpressionLinearInterpolate, 1050, 1000, const_a=1.0, const_b=0.62)
    MEL.connect_material_expressions(bag, '', lc, 'Alpha')
    mul = E(ml, unreal.MaterialExpressionMultiply, 1200, 800, desc='Bagnato')
    MEL.connect_material_expressions(base, '', mul, 'A'); MEL.connect_material_expressions(lc, '', mul, 'B')
    MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
    lr = E(ml, unreal.MaterialExpressionLinearInterpolate, 1050, 1200, const_a=0.92, const_b=0.32)
    MEL.connect_material_expressions(bag, '', lr, 'Alpha'); MEL.connect_material_property(lr, '', unreal.MaterialProperty.MP_ROUGHNESS)
    ls = E(ml, unreal.MaterialExpressionLinearInterpolate, 1050, 1300, const_a=0.25, const_b=0.5)
    MEL.connect_material_expressions(bag, '', ls, 'Alpha'); MEL.connect_material_property(ls, '', unreal.MaterialProperty.MP_SPECULAR)
    print('terreno bagnato: nodi aggiunti')
MEL.recompile_material(ml); EAL.save_loaded_asset(ml)
print('OK 30a')
