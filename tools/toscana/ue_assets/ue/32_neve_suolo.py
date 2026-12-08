"""Neve che si posa: MPC_Meteo.CoperturaNeve (0..1, la fa salire e sciogliere BP_CieloToscano) imbianca le superfici
rivolte verso l'alto, prima le più piane e poi le più ripide man mano che la copertura cresce.
- terreno (M_LandscapeToscanaMS, strade comprese), master M_MeshToscana (tetti, pietre, fieno; sulle chiome solo un
  velo, ridotto dal parametro Fogliame) e M_BorgoToscana (case del borgo);
- un solo nodo Custom sul colore di base (e sulla ruvidità del terreno): costo trascurabile anche su iPad;
- campanili: filtro passa-basso attivo (a 20 kHz, cioè trasparente) così BP_CieloToscano può ovattare le campane
  con nebbia, pioggia e neve.
Da eseguire dopo 30a e 31; poi 30b."""
import unreal
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
mpc = unreal.load_asset('/Game/Toscana/Cielo/MPC_Meteo')
sp = list(mpc.get_editor_property('scalar_parameters'))
if 'CoperturaNeve' not in [str(p.get_editor_property('parameter_name')) for p in sp]:
    p = unreal.CollectionScalarParameter(); p.set_editor_property('parameter_name', 'CoperturaNeve'); p.set_editor_property('default_value', 0.0)
    sp.append(p); mpc.set_editor_property('scalar_parameters', sp); EAL.save_loaded_asset(mpc)

CODE = '''
float up = saturate((N.z - 0.45) / 0.45);
float k = saturate(S * 2.2 - (1.0 - up) * 1.5) * Q;   // S = 0: niente neve; cresce prima sul piano
return lerp(B, float3(0.86, 0.88, 0.92), k);
'''
def E(m, cls, x, y, **pp):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in pp.items(): e.set_editor_property(k, v)
    return e
def neve(path, quanto=None):
    m = unreal.load_asset(path)
    base = MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR)
    if base is None:
        print('NESSUN BASECOLOR', path); return
    if isinstance(base, unreal.MaterialExpressionCustom) and base.get_editor_property('description') == 'Neve':
        base.set_editor_property('code', CODE); MEL.recompile_material(m); EAL.save_loaded_asset(m)
        print('codice neve aggiornato', path); return
    c = E(m, unreal.MaterialExpressionCustom, 1500, 700, code=CODE, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description='Neve')
    ins = []
    for n in ['B', 'N', 'S', 'Q']:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    c.set_editor_property('inputs', ins)
    MEL.connect_material_expressions(base, '', c, 'B')
    MEL.connect_material_expressions(E(m, unreal.MaterialExpressionVertexNormalWS, 1300, 760), '', c, 'N')
    MEL.connect_material_expressions(E(m, unreal.MaterialExpressionCollectionParameter, 1300, 820, collection=mpc, parameter_name='CoperturaNeve'), '', c, 'S')
    if quanto is None:
        MEL.connect_material_expressions(E(m, unreal.MaterialExpressionConstant, 1300, 880, r=1.0), '', c, 'Q')
    else:
        MEL.connect_material_expressions(quanto(m), '', c, 'Q')
    MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.recompile_material(m); EAL.save_loaded_asset(m)
    print('neve su', path)

def chiome(m):   # alberi: sulle chiome solo un velo (Fogliame 1 -> 0.4)
    l = E(m, unreal.MaterialExpressionLinearInterpolate, 1300, 880, const_a=1.0, const_b=0.4)
    MEL.connect_material_expressions(E(m, unreal.MaterialExpressionScalarParameter, 1150, 900, parameter_name='Fogliame', default_value=0.0), '', l, 'Alpha')
    return l

neve('/Game/Toscana/Materiali/M_LandscapeToscanaMS')
neve('/Game/Toscana/Materiali/M_MeshToscana', chiome)
neve('/Game/Toscana/Materiali/M_BorgoToscana')

# campanili: passa-basso attivo ma trasparente
n = 0
for a in unreal.EditorLevelLibrary.get_all_level_actors():
    if 'Campanile' in [str(t) for t in a.tags]:
        for ac in a.get_components_by_class(unreal.AudioComponent):
            ac.set_editor_property('enable_low_pass_filter', True); ac.set_editor_property('low_pass_filter_frequency', 20000.0); n += 1
print('campanili con passa-basso', n)
unreal.EditorLevelLibrary.save_current_level()
print('OK 32')
