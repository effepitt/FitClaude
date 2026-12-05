"""Ponti, tombini e dettagli di facciata (v4).
Dati: out/ponti_moduli.csv e out/attraversamenti.csv (attraversamenti.py), out/facciate.csv (borghi_facciate.py);
mesh: Saved/ImportSource/Manufatti (blender/manufatti.py), nastro d'acqua tagliato SM_FiumiV3 (make_meshes_rive.py).
- importa SM_Imbocco, SM_F_Porta, SM_F_Finestra, SM_F_Vaso in /Game/Toscana/Mesh/Manufatti con i loro materiali;
- sostituisce i vecchi attori Ponte_* con moduli ad arco (SM_Ponte) centrati sull'asse e alla quota della strada;
- aggiunge gli imbocchi dei tombini (Imbocco_*), attori singoli senza collisione;
- attore FacciateBorghi: HISM per porte, finestre (persiane verdi / marroni) e vasi, con distanza di cull;
- reimporta SM_FiumiV3 (niente acqua sulla strada, fuori dai ponti)."""
import unreal, os, csv
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
OUT = '/Users/main/fitclaude-toscana/tools/toscana/out'
SAV = os.path.join(unreal.Paths.project_saved_dir(), 'ImportSource')
DM, D = '/Game/Toscana/Mesh/Manufatti', '/Game/Toscana/Materiali'
CULL = (9000, 12000)          # cm: dettagli di facciata visibili fino a 120 m

def mi(name, tex, tint, var=0.1):
    p = f'{D}/{name}'
    if not EAL.does_asset_exist(p): AT.create_asset(name, D, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    i = unreal.load_asset(p); MEL.set_material_instance_parent(i, unreal.load_asset(f'{D}/M_MeshToscana'))
    MEL.set_material_instance_texture_parameter_value(i, 'Diffusa', unreal.load_asset(tex))
    MEL.set_material_instance_vector_parameter_value(i, 'Tinta', unreal.LinearColor(*tint, 1))
    MEL.set_material_instance_scalar_parameter_value(i, 'Variazione', var)
    EAL.save_loaded_asset(i); return i
PIETRA = unreal.load_asset(f'{D}/MI_Pietra')
SCURO = mi('MI_F_Scuro', '/Game/Toscana/Texture/T_Pietra_D', (0.035, 0.035, 0.04), 0.0)
LEGNO = mi('MI_F_Legno', '/Game/Toscana/Texture/T_Corteccia_D', (0.85, 0.55, 0.33), 0.3)
VERDI = mi('MI_F_PersianeVerdi', '/Game/Toscana/Texture/Megascans/T_MS_Pietra_D', (0.26, 0.47, 0.30), 0.15)
MARRONI = mi('MI_F_PersianeMarroni', '/Game/Toscana/Texture/Megascans/T_MS_Pietra_D', (0.55, 0.33, 0.2), 0.15)
bo = SCURO.get_editor_property('base_property_overrides')        # bocca del tombino: vista anche da dentro
bo.set_editor_property('override_two_sided', True); bo.set_editor_property('two_sided', True)
SCURO.set_editor_property('base_property_overrides', bo); MEL.update_material_instance(SCURO); EAL.save_loaded_asset(SCURO)
COCCIO = unreal.load_asset(f'{D}/MI_Coppi'); FOGLIE = unreal.load_asset(f'{D}/MI_Fogliame_Quercia')

o = unreal.FbxImportUI(); o.import_mesh = True; o.import_materials = False; o.import_textures = False; o.import_as_skeletal = False
o.static_mesh_import_data.combine_meshes = True; o.static_mesh_import_data.auto_generate_collision = False
tasks = []
for f in ['SM_Imbocco', 'SM_F_Porta', 'SM_F_Finestra', 'SM_F_Vaso']:
    t = unreal.AssetImportTask(); t.filename = os.path.join(SAV, 'Manufatti', f + '.fbx'); t.destination_path = DM
    t.automated = True; t.replace_existing = True; t.save = True; t.options = o; tasks.append(t)
t = unreal.AssetImportTask(); t.filename = os.path.join(SAV, 'MeshRive', 'SM_FiumiV3.fbx'); t.destination_path = '/Game/Toscana/Mesh/Rive'
o2 = unreal.FbxImportUI(); o2.import_mesh = True; o2.import_materials = False; o2.import_textures = False; o2.import_as_skeletal = False
o2.static_mesh_import_data.combine_meshes = True; o2.static_mesh_import_data.auto_generate_collision = False
o2.static_mesh_import_data.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
t.automated = True; t.replace_existing = True; t.save = True; t.options = o2; tasks.append(t)
AT.import_asset_tasks(tasks)
SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
MATS = {'SM_Imbocco': [PIETRA, SCURO], 'SM_F_Porta': [PIETRA, SCURO, LEGNO], 'SM_F_Finestra': [PIETRA, SCURO, LEGNO, VERDI],
        'SM_F_Vaso': [PIETRA, SCURO, LEGNO, VERDI, COCCIO, FOGLIE]}
for n, ms in MATS.items():
    sm = unreal.load_asset(f'{DM}/{n}')
    for k, m in enumerate(ms[:len(sm.static_materials)]): sm.set_material(k, m)
    SMS.remove_collisions(sm); EAL.save_loaded_asset(sm)
fm = unreal.load_asset('/Game/Toscana/Mesh/Rive/SM_FiumiV3'); fm.set_material(0, unreal.load_asset(f'{D}/M_AcquaRiva')); SMS.remove_collisions(fm); EAL.save_loaded_asset(fm)

for a in EAS.get_all_level_actors():
    if a.get_actor_label().startswith(('Ponte_', 'Imbocco_', 'FacciateBorghi')): EAS.destroy_actor(a)
def piazza(sm, loc, rot, scala, label, ombra=True):
    a = EAS.spawn_actor_from_object(sm, loc, rot); a.set_actor_scale3d(scala); a.set_actor_label(label); a.set_folder_path('Manufatti')
    c = a.static_mesh_component; c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_editor_property('cast_shadow', ombra)
    return a
ponte = unreal.load_asset('/Game/Toscana/Mesh/V2/SM_Ponte'); n = 0
for r in csv.DictReader(open(f'{OUT}/ponti_moduli.csv')):
    piazza(ponte, unreal.Vector(float(r['X']), float(r['Y']), float(r['Z']) - 3.0), unreal.Rotator(roll=0, pitch=float(r['Pitch']), yaw=float(r['Yaw'])),
           unreal.Vector(float(r['SX']), 1.0, 1.0), 'Ponte_' + r['Name']); n += 1
imb = unreal.load_asset(f'{DM}/SM_Imbocco'); m = 0
# correzioni di imbocchi_fuori_strada.py: imbocchi la cui impronta toccava la strada (spostati lungo il rio o tolti)
CORR = {r['Name']: r for r in csv.DictReader(open(f'{OUT}/imbocchi_corretti.csv'))} if os.path.exists(f'{OUT}/imbocchi_corretti.csv') else {}
for r in csv.DictReader(open(f'{OUT}/attraversamenti.csv')):
    if r['Tipo'] != 'imbocco': continue
    if r['Name'] in CORR:
        if not CORR[r['Name']]['X']: continue
        r = dict(r, **{k: CORR[r['Name']][k] for k in ('X', 'Y', 'Z', 'Yaw')})
    s = min(max(float(r['Luce']) / 2.8, 0.9), 1.4)
    piazza(imb, unreal.Vector(float(r['X']), float(r['Y']), float(r['Z'])), unreal.Rotator(roll=0, pitch=0, yaw=float(r['Yaw'])), unreal.Vector(s, s, s), 'Imbocco_' + r['Name']); m += 1
print('MA ponti (moduli)', n, 'imbocchi', m)

# facciate: un attore con HISM aggiunti come sotto-oggetti dell'istanza
fa = EAS.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0)); fa.set_actor_label('FacciateBorghi'); fa.set_folder_path('Manufatti')
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
root = SDS.k2_gather_subobject_data_for_instance(fa)[0]
righe = list(csv.DictReader(open(f'{OUT}/facciate.csv')))
TIPI = [('porta', 'SM_F_Porta', None, True), ('finestra_v', 'SM_F_Finestra', VERDI, True), ('finestra_m', 'SM_F_Finestra', MARRONI, True), ('vaso', 'SM_F_Vaso', None, False)]
for tipo, mesh, pers, ombra in TIPI:
    h, fail = SDS.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.HierarchicalInstancedStaticMeshComponent))
    SDS.rename_subobject(h, unreal.Text('HISM_' + tipo))
    c = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h))
    c.set_static_mesh(unreal.load_asset(f'{DM}/{mesh}'))
    if pers: c.set_material(3, pers)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.set_editor_property('cast_shadow', ombra)
    c.set_editor_property('instance_start_cull_distance', CULL[0]); c.set_editor_property('instance_end_cull_distance', CULL[1])
    tr = [unreal.Transform(unreal.Vector(float(r['X']), float(r['Y']), float(r['Z'])), unreal.Rotator(roll=0, pitch=0, yaw=float(r['Yaw'])),
                           unreal.Vector(float(r['Scale']), float(r['Scale']), float(r['Scale']))) for r in righe if r['Tipo'] == tipo]
    c.add_instances(tr, False, True)
    print('MA', tipo, c.get_instance_count())
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print('MA salvato')
