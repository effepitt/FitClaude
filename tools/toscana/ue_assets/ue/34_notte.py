"""Notte stellata (vetrina e modalità notte), parte asset:
- T_Stelle (cielo_notte/texture_stelle.py): stelle vere fino a magnitudine 6, Via Lattea e una cometa, in coordinate
  azimut/altezza (nord = -Y del mondo, est = +X);
- MPC_Meteo.Notte (0..1) senza toccare gli Id dei parametri esistenti;
- M_CieloAtmosfera: di notte il cielo dell'atmosfera si spegne (x0,05) e compaiono stelle, Via Lattea, cometa,
  la luna (disco con mari, nella direzione MPC_Cielo.SoleDir: di notte la luce direzionale fa da luna) e una
  stella cadente ogni ~7 s; tutto in un nodo Custom, nessun costo di giorno oltre a un campionamento;
- BP_Camminata: una lucina calda in cima a ciascun bastone (PointLight senza ombre, raggio 7 m, intensità 0 di
  giorno: la accende BP_CieloToscano con la notte) e un piccolo globo luminoso (M_Lucina, emissivo).
Da eseguire dopo 29 e 33; poi 30b (che gestisce il parametro Notte)."""
import unreal, os, sys
sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
import importlib, bp_common; importlib.reload(bp_common); from bp_common import add_comp
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
LC = unreal.LinearColor
DC = '/Game/Toscana/Cielo'
# --- texture ---
t = unreal.AssetImportTask(); t.filename = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'CieloNotte', 'T_Stelle.png')
t.destination_path = DC; t.automated = True; t.replace_existing = True; t.save = False
AT.import_asset_tasks([t])
tx = unreal.load_asset(f'{DC}/T_Stelle')
tx.set_editor_property('srgb', True); tx.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_SKYBOX)
tx.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
tx.set_editor_property('address_x', unreal.TextureAddress.TA_WRAP); tx.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
EAL.save_loaded_asset(tx)
# --- MPC ---
mpc = unreal.load_asset(f'{DC}/MPC_Meteo'); sp = list(mpc.get_editor_property('scalar_parameters'))
if 'Notte' not in [str(p.get_editor_property('parameter_name')) for p in sp]:
    p = unreal.CollectionScalarParameter(); p.set_editor_property('parameter_name', 'Notte'); p.set_editor_property('default_value', 0.0)
    sp.append(p); mpc.set_editor_property('scalar_parameters', sp); EAL.save_loaded_asset(mpc)
mpcc = unreal.load_asset(f'{DC}/MPC_Cielo')

def E(m, cls, x, y, **pp):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in pp.items(): e.set_editor_property(k, v)
    return e
CODE = '''
float3 d = normalize(D);
float3 c = Cielo * lerp(1.0, 0.05, N);
if (N < 0.001) return c;
float3 s = 0;
if (d.z > -0.02) {
  float az = atan2(d.x, -d.y);
  float2 uv = float2(frac(az / 6.2831853), 1.0 - asin(saturate(d.z)) / 1.5707963);
  s = Texture2DSampleLevel(Tex, TexSampler, uv, 0).rgb * Lum * saturate(d.z * 12.0 + 0.25);
}
// luna: disco con mari, nella direzione della luce direzionale
float3 m = normalize(Luna);
float cm = dot(d, m);
float r = 0.0105;
float dl = sqrt(max(0.0, 2.0 * (1.0 - cm)));
if (dl < r * 1.04) {
  float3 tu = normalize(cross(m, float3(0, 0, 1))); float3 tv = cross(tu, m);
  float2 q = float2(dot(d - m, tu), dot(d - m, tv)) / r;
  float mare = 0.75 + 0.25 * sin(q.x * 5.1 + 1.3) * sin(q.y * 4.3 - 0.7) + 0.08 * sin(q.x * 17.0) * sin(q.y * 13.0);
  float bordo = 1.0 - smoothstep(0.97, 1.04, dl / r);
  s = lerp(s, float3(1.0, 0.98, 0.92) * Lum * 3.2 * mare, bordo);
}
s += float3(0.75, 0.82, 1.0) * Lum * 0.5 * exp(-dl * dl / (0.05 * 0.05)) * 0.25;   // alone lunare
// stella cadente: una ogni 7 s (non sempre), dura 0,9 s
float k = floor(T / 7.0); float ph = T - k * 7.0;
float h1 = frac(sin(k * 12.9898) * 43758.5453), h2 = frac(sin(k * 78.233) * 12543.31), h3 = frac(sin(k * 39.425) * 24634.63);
if (h3 > 0.25 && ph < 0.9) {
  float a0 = h1 * 6.2831853, e0 = 0.45 + 0.5 * h2;
  float3 S = float3(sin(a0) * cos(e0), -cos(a0) * cos(e0), sin(e0));
  float3 tg = normalize(cross(S, float3(0, 0, 1)) * (h2 > 0.5 ? 1.0 : -1.0) - float3(0, 0, 0.6));
  float p = ph / 0.9;
  float3 A = normalize(S + tg * 0.22 * max(p - 0.35, 0.0)); float3 B = normalize(S + tg * 0.22 * p);
  float3 ab = B - A; float tt = saturate(dot(d - A, ab) / max(dot(ab, ab), 1e-6));
  float dd = length(d - (A + ab * tt));
  s += float3(0.9, 0.95, 1.0) * Lum * 2.5 * exp(-dd * dd / (0.0012 * 0.0012)) * tt * sin(p * 3.14159);
}
return c + s * N;
'''
P = '/Game/Toscana/Materiali/M_CieloAtmosfera'
m = unreal.load_asset(P)
em = MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
if isinstance(em, unreal.MaterialExpressionCustom) and em.get_editor_property('description') == 'CieloNotte':
    em.set_editor_property('code', CODE); print('codice cielo notte aggiornato')
else:
    c = E(m, unreal.MaterialExpressionCustom, 200, 0, code=CODE, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description='CieloNotte')
    ins = []
    for n in ['Cielo', 'D', 'N', 'Tex', 'Lum', 'Luna', 'T']:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    c.set_editor_property('inputs', ins)
    MEL.connect_material_expressions(em, '', c, 'Cielo')
    cam = E(m, unreal.MaterialExpressionCameraVectorWS, -200, 300)    # dalla superficie verso la camera
    neg = E(m, unreal.MaterialExpressionMultiply, -50, 300, const_b=-1.0)
    MEL.connect_material_expressions(cam, '', neg, 'A'); MEL.connect_material_expressions(neg, '', c, 'D')
    MEL.connect_material_expressions(E(m, unreal.MaterialExpressionCollectionParameter, -200, 380, collection=mpc, parameter_name='Notte'), '', c, 'N')
    MEL.connect_material_expressions(E(m, unreal.MaterialExpressionTextureObject, -200, 440, texture=tx), '', c, 'Tex')
    MEL.connect_material_expressions(E(m, unreal.MaterialExpressionScalarParameter, -200, 520, parameter_name='LuminanzaStelle', default_value=1.0), '', c, 'Lum')
    sd = E(m, unreal.MaterialExpressionCollectionParameter, -400, 580, collection=mpcc, parameter_name='SoleDir')
    msk = E(m, unreal.MaterialExpressionComponentMask, -200, 580, r=True, g=True, b=True, a=False)
    MEL.connect_material_expressions(sd, '', msk, ''); MEL.connect_material_expressions(msk, '', c, 'Luna')
    MEL.connect_material_expressions(E(m, unreal.MaterialExpressionTime, -200, 660), '', c, 'T')
    MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    print('cielo notte: nodi aggiunti')
m.set_editor_property('float_precision_mode', unreal.MaterialFloatPrecisionMode.MFPM_FULL)
MEL.recompile_material(m); EAL.save_loaded_asset(m)

# --- lucina dei bastoni ---
PL = '/Game/Toscana/Materiali/M_Lucina'
if EAL.does_asset_exist(PL):
    ml = unreal.load_asset(PL); MEL.delete_all_material_expressions(ml)
else:
    ml = AT.create_asset('M_Lucina', '/Game/Toscana/Materiali', unreal.Material, unreal.MaterialFactoryNew())
ml.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
col = E(ml, unreal.MaterialExpressionConstant3Vector, -400, 0, constant=LC(1.0, 0.72, 0.38, 1))
k = E(ml, unreal.MaterialExpressionMultiply, -200, 0, const_b=1.0)
MEL.connect_material_expressions(col, '', k, 'A')
nn = E(ml, unreal.MaterialExpressionCollectionParameter, -400, 120, collection=mpc, parameter_name='Notte')
k2 = E(ml, unreal.MaterialExpressionMultiply, -50, 60, const_b=12.0)
mm = E(ml, unreal.MaterialExpressionMultiply, 100, 0)
MEL.connect_material_expressions(nn, '', k2, 'A'); MEL.connect_material_expressions(k, '', mm, 'A'); MEL.connect_material_expressions(k2, '', mm, 'B')
MEL.connect_material_property(mm, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(ml); EAL.save_loaded_asset(ml)

bp = unreal.load_asset('/Game/Toscana/Blueprint/BP_Camminata')
for b in ['Manny', 'Quinn']:
    lp = add_comp(bp, unreal.PointLightComponent, f'LuceBastone{b}', f'Bastone{b}')
    lp.set_editor_property('relative_location', unreal.Vector(0, 0, 80))
    lp.set_editor_property('intensity_units', unreal.LightUnits.CANDELAS)
    lp.set_editor_property('intensity', 0.0)
    lp.set_editor_property('attenuation_radius', 700.0)
    lp.set_editor_property('light_color', unreal.Color(r=255, g=185, b=110, a=255))
    lp.set_editor_property('source_radius', 3.0)
    lp.set_editor_property('cast_shadows', False)
    gl = add_comp(bp, unreal.StaticMeshComponent, f'Globo{b}', f'Bastone{b}')
    gl.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Sphere'))
    gl.set_material(0, ml)
    gl.set_editor_property('relative_location', unreal.Vector(0, 0, 77))
    gl.set_editor_property('relative_scale3d', unreal.Vector(0.045, 0.045, 0.045))
    gl.set_editor_property('cast_shadow', False)
    gl.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    gl.set_editor_property('visible', False)
unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp)
print('OK 34')
