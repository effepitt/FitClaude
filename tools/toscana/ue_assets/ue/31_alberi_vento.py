"""Alberi mossi dal vento (iPad compreso): World Position Offset nel master M_MeshToscana, solo per le istanze con lo
static switch 'VentoAlberi' (corteccia e fogliame degli alberi; case, fieno e pietre restano senza WPO e senza costo).
- flessione: tutto l'albero si piega nella direzione del vento (MPC_Cielo.Vento), più in alto più si sposta
  (stessa formula per tronco e chioma, così non si staccano); fase diversa per ogni istanza (posizione);
- chioma: leggero ondeggiare lento per vertice solo sul fogliame (parametro Fogliame = 1), niente fremito veloce;
- frequenze fisse e basse (periodi 5-9 s): il vento cambia solo l'ampiezza, così i cambi di meteo non fanno scattare;
- intensità da MPC_Meteo.Vento (0 = quasi fermi col solleone, 1 = temporale);
- oltre ~80 m il movimento si spegne nel materiale (dissolvenza); niente WPO disable distance negli HISM
  (sull'iPad bloccava il movimento anche da vicino).
Da eseguire dopo 04_materials.py / 09b / 10b e 30a (MPC_Meteo)."""
import unreal
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
D = '/Game/Toscana/Materiali'
m = unreal.load_asset(f'{D}/M_MeshToscana')
def E(cls, x, y, **pp):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in pp.items(): e.set_editor_property(k, v)
    return e
# rifacimento idempotente: toglie i nodi del vento di un'esecuzione precedente
old = MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
if old:
    def via(n):
        for x in MEL.get_inputs_for_material_expression(m, n) or []:
            if x: via(x)
        try: MEL.delete_material_expression(m, n)
        except Exception: pass
    via(old)
CODE = '''
// oscillazione lenta e ampia, frequenze FISSE (se la frequenza dipendesse dal vento, cambiando il vento la fase
// salterebbe: era la causa degli scatti); il vento cambia solo l'ampiezza, che MPC_Meteo.Vento porta già in modo graduale
float z = max(WP.z - OP.z, 0.0);
float h = min(pow(z / 700.0, 1.3), 1.3);
float2 dir = normalize(W.xy + float2(1e-3, 0.0));
float ph = dot(OP.xy, float2(0.0013, 0.0017));
float amp = 12.0 + 40.0 * V + 170.0 * V * V * V;   // dolce col solleone (15), ~150 col Nuvoloso, ~220 col temporale
float sway = amp * (0.5 + 0.35 * sin(T * 1.3 + ph) + 0.15 * sin(T * 0.71 + ph * 1.9));
float side = amp * 0.12 * sin(T * 0.93 + ph * 2.3);
float3 off = float3(dir * sway * h + float2(-dir.y, dir.x) * side * h, 0.0);
// chioma: solo un leggero ondeggiare lento, niente fremito ad alta frequenza
float fl = Fog * lerp(0.5, 4.0, V) * sin(T * 1.9 + dot(WP, float3(0.012, 0.010, 0.015)));
off += float3(fl, fl * 0.7, fl * 0.3) * saturate(z / 300.0);
float fade = saturate(1.0 - (length(OP - Cam) - 5000.0) / 3000.0);
return off * fade;
'''
c = E(unreal.MaterialExpressionCustom, -500, 900, code=CODE, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description='VentoAlberi')
ins = []
for n in ['WP', 'OP', 'W', 'V', 'T', 'Cam', 'Fog']:
    ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
c.set_editor_property('inputs', ins)
mpcc = unreal.load_asset('/Game/Toscana/Cielo/MPC_Cielo'); mpcm = unreal.load_asset('/Game/Toscana/Cielo/MPC_Meteo')
MEL.connect_material_expressions(E(unreal.MaterialExpressionWorldPosition, -900, 800), '', c, 'WP')
# origine della singola istanza (negli HISM ObjectPositionWS è l'origine dell'attore, non dell'albero: con quella
# l'altezza risultava negativa e il movimento nullo)
orig = E(unreal.MaterialExpressionTransformPosition, -900, 860, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE,
         transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
MEL.connect_material_expressions(E(unreal.MaterialExpressionConstant3Vector, -1100, 860, constant=unreal.LinearColor(0, 0, 0, 0)), '', orig, '')
MEL.connect_material_expressions(orig, '', c, 'OP')
MEL.connect_material_expressions(E(unreal.MaterialExpressionCollectionParameter, -900, 920, collection=mpcc, parameter_name='Vento'), '', c, 'W')
MEL.connect_material_expressions(E(unreal.MaterialExpressionCollectionParameter, -900, 980, collection=mpcm, parameter_name='Vento'), '', c, 'V')
MEL.connect_material_expressions(E(unreal.MaterialExpressionTime, -900, 1040), '', c, 'T')
MEL.connect_material_expressions(E(unreal.MaterialExpressionCameraPositionWS, -900, 1100), '', c, 'Cam')
MEL.connect_material_expressions(E(unreal.MaterialExpressionScalarParameter, -900, 1160, parameter_name='Fogliame', default_value=0.0), '', c, 'Fog')
sw = E(unreal.MaterialExpressionStaticSwitchParameter, -200, 900, parameter_name='VentoAlberi', default_value=False)
zero = E(unreal.MaterialExpressionConstant3Vector, -400, 1100, constant=unreal.LinearColor(0, 0, 0, 0))
MEL.connect_material_expressions(c, '', sw, 'True'); MEL.connect_material_expressions(zero, '', sw, 'False')
MEL.connect_material_property(sw, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
MEL.recompile_material(m); EAL.save_loaded_asset(m)
for nome, fog in [('MI_Corteccia', 0.0), ('MI_Fogliame_Cipresso', 0.6), ('MI_Fogliame_Olivo', 1.0), ('MI_Fogliame_Quercia', 1.0),
                  ('MI_Fogliame_Bosco', 1.0), ('MI_Fogliame_Pioppo', 1.0), ('MI_Fogliame_Salice', 1.0)]:
    mi = unreal.load_asset(f'{D}/{nome}')
    MEL.set_material_instance_static_switch_parameter_value(mi, 'VentoAlberi', True)
    MEL.set_material_instance_scalar_parameter_value(mi, 'Fogliame', fog)
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi)
# HISM degli alberi
import sys; sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
from bp_common import add_comp
bp = unreal.load_asset('/Game/Toscana/Blueprint/BP_VegetazioneToscana')
for nome in ['Bosco', 'Quercia', 'Olivo', 'Cipresso', 'Pioppo', 'Salice']:
    cmp = add_comp(bp, unreal.HierarchicalInstancedStaticMeshComponent, 'HISM_' + nome)
    # 0 = mai disattivato dal motore: con 8000 sull'iPad gli alberi restavano fermi (la distanza di spegnimento
    # del WPO negli HISM su mobile non si comporta come sul Mac); oltre 80 m il movimento lo spegne già il materiale
    cmp.set_editor_property('world_position_offset_disable_distance', 0)
    cmp.set_editor_property('bounds_scale', 1.4)   # le chiome escono dai bounds col vento forte: niente sparizioni ai bordi
unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp)
print('OK alberi vento')
