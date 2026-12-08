"""Esposizione e colore della Val d'Orcia: immagini meno slavate, più contrasto e saturazione.
Diagnosi (stato precedente):
- esposizione manuale, bias 0, niente fotocamera fisica: non è la causa (niente auto exposure che "pompa");
- foschia: base a z -5000 ma il fondovalle dell'Orcia è a -18000/-20000, quindi sotto la base la densità cresce
  in modo esponenziale e la valle diventa un velo latteo (inscattering 0.70/0.72/0.78, quasi bianco);
- strada bianca nella colormap (206,192,160 sRGB, albedo ~0.6): sotto il sole diventa quasi bianca e domina la scena;
- SkyLight 1.4: ombre troppo aperte, poco contrasto.
Correzione: foschia più leggera con la base in fondovalle e colore azzurrino più scuro, SkyLight 1.0, bias -0.2,
leggero contrasto/saturazione nel PostProcess, strada scurita del 25% nel materiale del landscape."""
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); MEL = unreal.MaterialEditingLibrary
P = dict(
    nebbia_densita=0.0011, nebbia_base_z=-21000.0, nebbia_falloff=0.2, nebbia_colore=(0.42, 0.50, 0.64), nebbia_inizio=2000.0,
    cielo_intensita=1.0, bias=-0.2, saturazione=1.12, contrasto=1.08, strada_scura=0.6)
A = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}
f = A['Luce_Foschia']; fc = f.get_component_by_class(unreal.ExponentialHeightFogComponent)
fc.set_editor_property('fog_density', P['nebbia_densita']); fc.set_editor_property('fog_height_falloff', P['nebbia_falloff'])
fc.set_editor_property('fog_inscattering_luminance', unreal.LinearColor(*P['nebbia_colore'], 1))
fc.set_editor_property('start_distance', P['nebbia_inizio'])
l = f.get_actor_location(); f.set_actor_location(unreal.Vector(l.x, l.y, P['nebbia_base_z']), False, False)
A['Luce_Cielo'].get_component_by_class(unreal.SkyLightComponent).set_editor_property('intensity', P['cielo_intensita'])
pp = A['Luce_PostProcess']; s = pp.settings
for k, v in [('auto_exposure_bias', P['bias']),
             ('color_saturation', unreal.Vector4(P['saturazione'], P['saturazione'], P['saturazione'], 1)),
             ('color_contrast', unreal.Vector4(P['contrasto'], P['contrasto'], P['contrasto'], 1))]:
    s.set_editor_property('override_' + k, True); s.set_editor_property(k, v)
pp.set_editor_property('settings', s)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()

# strada più scura: BaseColor *= lerp(1, strada_scura, maschera strada) nel materiale del landscape
m = unreal.load_asset('/Game/Toscana/Materiali/M_LandscapeToscanaMS')
base = MEL.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR)
if not isinstance(base, unreal.MaterialExpressionMultiply) or base.get_editor_property('desc') != 'StradaScura':
    E = lambda cls, x, y: MEL.create_material_expression(m, cls, x, y)
    wp = E(unreal.MaterialExpressionWorldPosition, 0, 900)
    mk = E(unreal.MaterialExpressionComponentMask, 150, 900); mk.set_editor_property('r', True); mk.set_editor_property('g', True)
    dv = E(unreal.MaterialExpressionDivide, 300, 900); dv.set_editor_property('const_b', 1612800.0)
    tx = E(unreal.MaterialExpressionTextureSample, 450, 900)
    tx.set_editor_property('texture', unreal.load_asset('/Game/Toscana/Texture/T_Maschere_RGB'))
    tx.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    r = E(unreal.MaterialExpressionComponentMask, 700, 900); r.set_editor_property('r', True)
    sc = E(unreal.MaterialExpressionScalarParameter, 700, 1000); sc.set_editor_property('parameter_name', 'StradaScura'); sc.set_editor_property('default_value', P['strada_scura'])
    one = E(unreal.MaterialExpressionConstant, 700, 800); one.set_editor_property('r', 1.0)
    lp = E(unreal.MaterialExpressionLinearInterpolate, 850, 900)
    mul = E(unreal.MaterialExpressionMultiply, 1000, 700); mul.set_editor_property('desc', 'StradaScura')
    MEL.connect_material_expressions(wp, '', mk, ''); MEL.connect_material_expressions(mk, '', dv, 'A')
    MEL.connect_material_expressions(dv, '', tx, 'UVs'); MEL.connect_material_expressions(tx, 'RGB', r, '')
    MEL.connect_material_expressions(one, '', lp, 'A'); MEL.connect_material_expressions(sc, '', lp, 'B'); MEL.connect_material_expressions(r, '', lp, 'Alpha')
    MEL.connect_material_expressions(base, '', mul, 'A'); MEL.connect_material_expressions(lp, '', mul, 'B')
    MEL.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
    print('ES strada: nodo aggiunto')
else:
    for x in MEL.get_inputs_for_material_expression(m, base):
        if isinstance(x, unreal.MaterialExpressionLinearInterpolate):
            for y in MEL.get_inputs_for_material_expression(m, x):
                if isinstance(y, unreal.MaterialExpressionScalarParameter): y.set_editor_property('default_value', P['strada_scura'])
    print('ES strada: nodo già presente, parametro StradaScura aggiornato')
# iOS/ES3.1: in mezza precisione WorldPosition (~806400 cm) perde i decimali -> campi piatti e a strisce
m.set_editor_property('float_precision_mode', unreal.MaterialFloatPrecisionMode.MFPM_FULL)
MEL.recompile_material(m); unreal.EditorAssetLibrary.save_loaded_asset(m)
print('ES fatto', P)
