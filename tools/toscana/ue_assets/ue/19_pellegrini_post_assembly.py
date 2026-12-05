"""Da rilanciare dopo ogni Assembly di Mateo e Vivian (l'Assembly rigenera BP_MH_* e i materiali in Unpacked):
1) tag 'Corpo' sul componente Body (BP_Camminata lo cerca con FindComponentByTag);
2) colori sobri e terrosi dell'outfit "pellegrino della Francigena", un po' diversi tra i due.
Mateo: pantaloni cargo color sabbia, maglione verde muschio, scarponi in cuoio.
Vivian: pantaloni cargo verde oliva scuro, maglione color ruggine con polsini crema, scarponi in cuoio scuro.
(I jeans slim sono stati scartati: il blu del denim è nella texture e non si tinge in tinte terrose.)
I valori sono colori lineari dei parametri dei materiali Epic (diffuse_color_1 = tessuto, diffuse_color_2 = accenti,
C_color = cuoio degli scarponi, diffuse_color_2 degli scarponi = lacci)."""
import unreal
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
U = '/Game/Toscana/MetaHumans/Unpacked'
COLORI = {
    'MH_Mateo': {
        'MI_WI_OA_Cargopants_M_btm_cargopants': {'diffuse_color_1': (0.16, 0.125, 0.075), 'diffuse_color_2': (0.07, 0.055, 0.035)},
        'MI_WI_OA_Sweater_M_top_sweater': {'diffuse_color_1': (0.075, 0.075, 0.04), 'diffuse_color_2': (0.05, 0.04, 0.025)},
        'MI_WI_OA_Boots_M_shs_boots': {'C_color': (0.13, 0.075, 0.035), 'diffuse_color_2': (0.2, 0.15, 0.09)},
    },
    'MH_Vivian': {
        'MI_WI_OA_Cargopants_M_btm_cargopants': {'diffuse_color_1': (0.05, 0.055, 0.03), 'diffuse_color_2': (0.04, 0.03, 0.02)},
        'MI_WI_OA_Sweater_M_top_sweater': {'diffuse_color_1': (0.2, 0.075, 0.035), 'diffuse_color_2': (0.32, 0.27, 0.19)},
        'MI_WI_OA_Boots_M_shs_boots': {'C_color': (0.09, 0.055, 0.03), 'diffuse_color_2': (0.16, 0.12, 0.08)},
    },
}
for n, mats in COLORI.items():
    for mi, params in mats.items():
        m = unreal.load_asset(f'{U}/{n}/Clothing/{mi}')
        if not m: print('PE manca', n, mi); continue
        for p, rgb in params.items():
            MEL.set_material_instance_vector_parameter_value(m, p, unreal.LinearColor(*rgb, 1.0))
        MEL.update_material_instance(m); EAL.save_loaded_asset(m)
        print('PE', n, mi, list(params))
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SL = unreal.SubobjectDataBlueprintFunctionLibrary
for n in COLORI:
    bp = unreal.load_asset(f'{U}/{n}/BP_{n}')
    for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
        d = SL.get_data(h)
        if str(SL.get_variable_name(d)) == 'Body':
            SL.get_object(d).set_editor_property('component_tags', ['Corpo'])
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp)
    print('PE', n, 'tag Corpo')
