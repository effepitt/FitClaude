import unreal
MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary
D = '/Game/Toscana/Materiali'
def new_mat(name):
    p = f'{D}/{name}'
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    return AT.create_asset(name, D, unreal.Material, unreal.MaterialFactoryNew())
def E(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def C(a, ao, b, bi): MEL.connect_material_expressions(a, ao, b, bi)
def tex(p): return unreal.load_asset(f'/Game/Toscana/Texture/{p}')

# ---------------- Landscape
m = new_mat('M_LandscapeToscana')
wp = E(m, unreal.MaterialExpressionWorldPosition, -1600, 0)
mask2 = E(m, unreal.MaterialExpressionComponentMask, -1400, 0, r=True, g=True, b=False, a=False); C(wp, '', mask2, '')
macro = E(m, unreal.MaterialExpressionDivide, -1200, -100, const_b=1612800.0); C(mask2, '', macro, 'A')
det = E(m, unreal.MaterialExpressionDivide, -1200, 200, const_b=250.0); C(mask2, '', det, 'A')
tcol = E(m, unreal.MaterialExpressionTextureSample, -900, -300, texture=tex('T_Colormap')); C(macro, '', tcol, 'UVs')
tmsk = E(m, unreal.MaterialExpressionTextureSample, -900, 0, texture=tex('T_Maschere_RGB'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); C(macro, '', tmsk, 'UVs')
lum = []
for k, (n, y) in enumerate([('T_Ghiaia_D', 300), ('T_Erba_D', 550), ('T_Sottobosco_D', 800)]):
    t = E(m, unreal.MaterialExpressionTextureSample, -900, y, texture=tex(n)); C(det, '', t, 'UVs')
    dt = E(m, unreal.MaterialExpressionDotProduct, -650, y); C(t, 'RGB', dt, 'A')
    cst = E(m, unreal.MaterialExpressionConstant3Vector, -800, y + 150, constant=unreal.LinearColor(0.299, 0.587, 0.114, 1)); C(cst, '', dt, 'B')
    lum.append(dt)
# luminanza media delle texture ~ 0.62 / 0.45 / 0.28 -> normalizza a 1
nrm = []
for k, (l, mean) in enumerate(zip(lum, (0.70, 0.45, 0.30))):
    d = E(m, unreal.MaterialExpressionDivide, -450, 300 + 250 * k, const_b=mean); C(l, '', d, 'A'); nrm.append(d)
# blend: road (R) / field (G) / wood (B)
mr = E(m, unreal.MaterialExpressionComponentMask, -650, 0, r=True, g=False, b=False, a=False); C(tmsk, 'RGB', mr, '')
mb = E(m, unreal.MaterialExpressionComponentMask, -650, 100, r=False, g=False, b=True, a=False); C(tmsk, 'RGB', mb, '')
l1 = E(m, unreal.MaterialExpressionLinearInterpolate, -250, 500); C(nrm[1], '', l1, 'A'); C(nrm[2], '', l1, 'B'); C(mb, '', l1, 'Alpha')
l2 = E(m, unreal.MaterialExpressionLinearInterpolate, -100, 400); C(l1, '', l2, 'A'); C(nrm[0], '', l2, 'B'); C(mr, '', l2, 'Alpha')
# dissolvenza del dettaglio con la distanza (evita il tiling lontano)
dep = E(m, unreal.MaterialExpressionPixelDepth, -400, 800)
fd = E(m, unreal.MaterialExpressionDivide, -250, 800, const_b=8000.0); C(dep, '', fd, 'A')
sat = E(m, unreal.MaterialExpressionSaturate, -100, 800); C(fd, '', sat, '')
one = E(m, unreal.MaterialExpressionConstant, -100, 700, r=1.0)
l3 = E(m, unreal.MaterialExpressionLinearInterpolate, 50, 500); C(l2, '', l3, 'A'); C(one, '', l3, 'B'); C(sat, '', l3, 'Alpha')
strength = E(m, unreal.MaterialExpressionScalarParameter, 50, 700, parameter_name='ForzaDettaglio', default_value=0.6)
l4 = E(m, unreal.MaterialExpressionLinearInterpolate, 200, 500); C(one, '', l4, 'A'); C(l3, '', l4, 'B'); C(strength, '', l4, 'Alpha')
mul = E(m, unreal.MaterialExpressionMultiply, 400, -100); C(tcol, 'RGB', mul, 'A'); C(l4, '', mul, 'B')
MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
rg = E(m, unreal.MaterialExpressionConstant, 400, 200, r=0.92); MEL.connect_material_property(rg, '', unreal.MaterialProperty.MP_ROUGHNESS)
sp = E(m, unreal.MaterialExpressionConstant, 400, 300, r=0.25); MEL.connect_material_property(sp, '', unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(m); EAL.save_loaded_asset(m)

# ---------------- Master per mesh
m2 = new_mat('M_MeshToscana')
tp = E(m2, unreal.MaterialExpressionTextureSampleParameter2D, -800, 0, parameter_name='Diffusa', texture=tex('T_Fogliame_D'))
tint = E(m2, unreal.MaterialExpressionVectorParameter, -800, 300, parameter_name='Tinta', default_value=unreal.LinearColor(1, 1, 1, 1))
pir = E(m2, unreal.MaterialExpressionPerInstanceRandom, -800, 500)
var = E(m2, unreal.MaterialExpressionScalarParameter, -800, 600, parameter_name='Variazione', default_value=0.25)
r1 = E(m2, unreal.MaterialExpressionSubtract, -600, 500, const_b=0.5); C(pir, '', r1, 'A')
r2 = E(m2, unreal.MaterialExpressionMultiply, -450, 500); C(r1, '', r2, 'A'); C(var, '', r2, 'B')
r3 = E(m2, unreal.MaterialExpressionAdd, -300, 500, const_b=1.0); C(r2, '', r3, 'A')
a = E(m2, unreal.MaterialExpressionMultiply, -400, 100); C(tp, 'RGB', a, 'A'); C(tint, 'RGB', a, 'B')
b = E(m2, unreal.MaterialExpressionMultiply, -150, 200); C(a, '', b, 'A'); C(r3, '', b, 'B')
MEL.connect_material_property(b, '', unreal.MaterialProperty.MP_BASE_COLOR)
rp = E(m2, unreal.MaterialExpressionScalarParameter, -150, 400, parameter_name='Ruvidezza', default_value=0.85)
MEL.connect_material_property(rp, '', unreal.MaterialProperty.MP_ROUGHNESS)
m2.set_editor_property('used_with_instanced_static_meshes', True)
MEL.recompile_material(m2); EAL.save_loaded_asset(m2)

def mi(name, texn, tint, var=0.25):
    p = f'{D}/{name}'
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    i = AT.create_asset(name, D, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(i, m2)
    MEL.set_material_instance_texture_parameter_value(i, 'Diffusa', tex(texn))
    MEL.set_material_instance_vector_parameter_value(i, 'Tinta', unreal.LinearColor(*tint, 1))
    MEL.set_material_instance_scalar_parameter_value(i, 'Variazione', var)
    EAL.save_loaded_asset(i); return i
MI = {
 'cipresso': mi('MI_Fogliame_Cipresso', 'T_Fogliame_D', (0.55, 0.70, 0.55), 0.2),
 'olivo': mi('MI_Fogliame_Olivo', 'T_Fogliame_D', (1.25, 1.35, 1.15), 0.2),
 'quercia': mi('MI_Fogliame_Quercia', 'T_Fogliame_D', (1.05, 1.15, 0.85), 0.35),
 'bosco': mi('MI_Fogliame_Bosco', 'T_Fogliame_D', (0.80, 0.92, 0.70), 0.35),
 'corteccia': mi('MI_Corteccia', 'T_Corteccia_D', (1, 1, 1), 0.1),
 'pietra': mi('MI_Pietra', 'T_Pietra_D', (1, 1, 1), 0.12),
 'coppi': mi('MI_Coppi', 'T_Coppi_D', (1, 1, 1), 0.12),
 'fieno': mi('MI_Fieno', 'T_Fieno_D', (1, 1, 1), 0.15),
}
assign = {'SM_Cipresso': ['corteccia', 'cipresso'], 'SM_Olivo': ['corteccia', 'olivo'], 'SM_Quercia': ['corteccia', 'quercia'],
          'SM_AlberoBosco': ['corteccia', 'bosco'], 'SM_Casale': ['pietra', 'coppi'], 'SM_Rotoballa': ['fieno']}
for sm_name, mats in assign.items():
    sm = unreal.load_asset(f'/Game/Toscana/Mesh/{sm_name}')
    for k, key in enumerate(mats): sm.set_material(k, MI[key])
    EAL.save_loaded_asset(sm)
land = [x for x in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(x, unreal.Landscape)][0]
land.set_editor_property('landscape_material', m)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print('materiali ok')
