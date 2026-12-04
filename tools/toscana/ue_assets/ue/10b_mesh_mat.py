import unreal, os
AT = unreal.AssetToolsHelpers.get_asset_tools(); EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
SRC = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource', 'MeshV2'); DM = '/Game/Toscana/Mesh/V2'; D = '/Game/Toscana/Materiali'
o = unreal.FbxImportUI(); o.import_mesh = True; o.import_materials = False; o.import_textures = False; o.import_as_skeletal = False
o.static_mesh_import_data.combine_meshes = True; o.static_mesh_import_data.auto_generate_collision = False
tasks = []
for f in sorted(os.listdir(SRC)):
    t = unreal.AssetImportTask(); t.filename = os.path.join(SRC, f); t.destination_path = DM; t.automated = True; t.replace_existing = True; t.options = o; tasks.append(t)
AT.import_asset_tasks(tasks)
def E(m, cls, x, y, **p):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in p.items(): e.set_editor_property(k, v)
    return e
def C(a, ao, b, bi): MEL.connect_material_expressions(a, ao, b, bi)
# M_BorgoToscana: proiezione planare in coordinate mondo (le mesh dei borghi sono moduli da 1 m scalati in modo non uniforme)
p = f'{D}/M_BorgoToscana'
if EAL.does_asset_exist(p): EAL.delete_asset(p)
m = AT.create_asset('M_BorgoToscana', D, unreal.Material, unreal.MaterialFactoryNew())
wp = E(m, unreal.MaterialExpressionWorldPosition, -1400, 0)
sc = E(m, unreal.MaterialExpressionScalarParameter, -1400, 200, parameter_name='Scala', default_value=300.0)
uvw = E(m, unreal.MaterialExpressionDivide, -1200, 0); C(wp, '', uvw, 'A'); C(sc, '', uvw, 'B')
xz = E(m, unreal.MaterialExpressionComponentMask, -1000, -150, r=True, g=False, b=True, a=False); C(uvw, '', xz, '')
yz = E(m, unreal.MaterialExpressionComponentMask, -1000, 0, r=False, g=True, b=True, a=False); C(uvw, '', yz, '')
xy = E(m, unreal.MaterialExpressionComponentMask, -1000, 150, r=True, g=True, b=False, a=False); C(uvw, '', xy, '')
tex = unreal.load_asset('/Game/Toscana/Texture/Megascans/T_MS_Pietra_D')
t1 = E(m, unreal.MaterialExpressionTextureSampleParameter2D, -750, -200, parameter_name='Diffusa', texture=tex); C(xz, '', t1, 'UVs')
t2 = E(m, unreal.MaterialExpressionTextureSampleParameter2D, -750, 50, parameter_name='Diffusa', texture=tex); C(yz, '', t2, 'UVs')
t3 = E(m, unreal.MaterialExpressionTextureSampleParameter2D, -750, 300, parameter_name='Diffusa', texture=tex); C(xy, '', t3, 'UVs')
nw = E(m, unreal.MaterialExpressionVertexNormalWS, -1000, 400)
ax = E(m, unreal.MaterialExpressionAbs, -850, 450); C(nw, '', ax, '')
nx = E(m, unreal.MaterialExpressionComponentMask, -700, 450, r=True, g=False, b=False, a=False); C(ax, '', nx, '')
nz = E(m, unreal.MaterialExpressionComponentMask, -700, 550, r=False, g=False, b=True, a=False); C(ax, '', nz, '')
sx = E(m, unreal.MaterialExpressionRound, -550, 450); C(nx, '', sx, '')
sz = E(m, unreal.MaterialExpressionSmoothStep, -550, 550, const_min=0.55, const_max=0.75) if hasattr(unreal, 'MaterialExpressionSmoothStep') else None
if sz: C(nz, '', sz, 'Value')
l1 = E(m, unreal.MaterialExpressionLinearInterpolate, -400, -50); C(t1, 'RGB', l1, 'A'); C(t2, 'RGB', l1, 'B'); C(sx, '', l1, 'Alpha')
l2 = E(m, unreal.MaterialExpressionLinearInterpolate, -250, 50); C(l1, '', l2, 'A'); C(t3, 'RGB', l2, 'B'); C(sz if sz else nz, '', l2, 'Alpha')
tint = E(m, unreal.MaterialExpressionVectorParameter, -400, 250, parameter_name='Tinta', default_value=unreal.LinearColor(1, 1, 1, 1))
pir = E(m, unreal.MaterialExpressionPerInstanceRandom, -400, 400)
r1 = E(m, unreal.MaterialExpressionLinearInterpolate, -250, 400, const_a=0.85, const_b=1.15); C(pir, '', r1, 'Alpha')
a = E(m, unreal.MaterialExpressionMultiply, -100, 100); C(l2, '', a, 'A'); C(tint, 'RGB', a, 'B')
b = E(m, unreal.MaterialExpressionMultiply, 50, 150); C(a, '', b, 'A'); C(r1, '', b, 'B')
MEL.connect_material_property(b, '', unreal.MaterialProperty.MP_BASE_COLOR)
rg = E(m, unreal.MaterialExpressionConstant, 50, 300, r=0.85); MEL.connect_material_property(rg, '', unreal.MaterialProperty.MP_ROUGHNESS)
m.set_editor_property('used_with_instanced_static_meshes', True)
MEL.recompile_material(m); EAL.save_loaded_asset(m)
def mi(name, parent, texp, tint, extra=None):
    p = f'{D}/{name}'
    if not EAL.does_asset_exist(p): AT.create_asset(name, D, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    i = unreal.load_asset(p); MEL.set_material_instance_parent(i, unreal.load_asset(parent))
    MEL.set_material_instance_texture_parameter_value(i, 'Diffusa', unreal.load_asset(texp))
    MEL.set_material_instance_vector_parameter_value(i, 'Tinta', unreal.LinearColor(*tint, 1))
    for k, v in (extra or {}).items(): MEL.set_material_instance_scalar_parameter_value(i, k, v)
    EAL.save_loaded_asset(i); return i
MB = f'{D}/M_BorgoToscana.M_BorgoToscana'; MM = f'{D}/M_MeshToscana.M_MeshToscana'
pietra = mi('MI_Borgo_Pietra', MB, '/Game/Toscana/Texture/Megascans/T_MS_Pietra_D', (2.1, 1.85, 1.5), {'Scala': 400.0})   # travertino/ocra
coppi = mi('MI_Borgo_Coppi', MB, '/Game/Toscana/Texture/Megascans/T_MS_Coppi_D', (1.3, 1.15, 1.05), {'Scala': 250.0})
pioppo = mi('MI_Fogliame_Pioppo', MM, '/Game/Toscana/Texture/T_Fogliame_D', (2.1, 2.2, 1.85), {'Variazione': 0.2})
salice = mi('MI_Fogliame_Salice', MM, '/Game/Toscana/Texture/T_Fogliame_D', (1.2, 1.35, 0.85), {'Variazione': 0.3})
L = lambda n: unreal.load_asset(f'{D}/{n}')
assign = {'SM_B_Casa': [pietra, coppi], 'SM_B_Chiesa': [pietra, coppi], 'SM_B_Campanile': [pietra, coppi], 'SM_B_Torre': [pietra], 'SM_B_Mura': [pietra],
          'SM_Annesso': [L('MI_Pietra'), L('MI_Coppi')], 'SM_Ponte': [L('MI_Pietra')], 'SM_Pioppo': [L('MI_Corteccia'), pioppo], 'SM_Salice': [L('MI_Corteccia'), salice]}
for n, mats in assign.items():
    sm = unreal.load_asset(f'{DM}/{n}')
    for k, mm in enumerate(mats): sm.set_material(k, mm)
    EAL.save_loaded_asset(sm); print(n, sm.get_num_triangles(0), sm.get_bounding_box().min, sm.get_bounding_box().max)
