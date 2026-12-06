"""Meteo dinamico, fase 1 (cielo, nuvole, luce, nebbia): regista del meteo dentro BP_CieloToscano
(sostituisce la logica di 14_bp_cielo.py; l'attore nel livello si chiama 'RegistaMeteo').

Parametri del meteo (0..1), anche in MPC_Meteo per i materiali delle fasi successive:
  CoperturaNuvole, NuvoleScure, Nebbia (nebbia generale nel punto in cui si cammina), NebbiaValle (nebbia legata
  alla quota: strato denso nel fondovalle dell'Orcia, sopra ~100 m si esce e si vede il 'mare di nebbia'), Vento.
Preset (indice): 0 Sereno, 1 Velato, 2 Nuvoloso, 3 Coperto, 4 PreTemporale, 5 NebbiaMattino, 6 NebbiaFitta.
Nei Details dell'attore RegistaMeteo:
  Variante (ora del giorno: 0 mattino, 1 pomeriggio, 2 tramonto), PresetIniziale, PresetForzato (-1 = nessuno;
  in editor mostra subito il preset, in gioco ci va con una transizione), MeteoAutomatico (sequenza casuale
  realistica), DurataTransizione (s), PermanenzaMin/Max (s, quanto dura un tempo prima del cambio successivo).
Ogni cambio è una transizione morbida (smoothstep) di DurataTransizione secondi verso i valori del preset.
Effetti: copertura/nitidezza/colore/scorrimento delle nuvole (M_Nuvole via MPC_Cielo), ombre delle nuvole a terra,
sole (intensità, colore più freddo col coperto), luce del cielo, nebbia d'altezza (densità, colore, base) e seconda
nebbia di valle con base a z -18000; nuvole attenuate quando si è nella nebbia. Audio: vento più forte col Vento,
uccelli (VolumeUccelli di BP_Camminata) e animali (classe SC_Animali, mix SMix_Meteo) più bassi col brutto tempo.
Da eseguire dopo 15_audio.py e 16_audio_camminata.py."""
import sys; sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
import importlib, bp_common; importlib.reload(bp_common); from bp_common import *
from editor_toolset.toolsets.blueprint import ContainerType
assert not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor()
LC = unreal.LinearColor; BEL = unreal.BlueprintEditorLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
D = '/Game/Toscana/Cielo'; A = '/Game/Toscana/Audio'

# --- MPC_Meteo ---
if not EAL.does_asset_exist(f'{D}/MPC_Meteo'):
    AT.create_asset('MPC_Meteo', D, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
mpc = unreal.load_asset(f'{D}/MPC_Meteo'); sp = []
for k in ['CoperturaNuvole', 'NuvoleScure', 'Nebbia', 'NebbiaValle', 'Vento', 'Banchi']:
    p = unreal.CollectionScalarParameter(); p.set_editor_property('parameter_name', k); p.set_editor_property('default_value', 0.0); sp.append(p)
vp = unreal.CollectionVectorParameter(); vp.set_editor_property('parameter_name', 'ColoreBanchi'); vp.set_editor_property('default_value', LC(0.7, 0.72, 0.75, 1))
mpc.set_editor_property('scalar_parameters', sp); mpc.set_editor_property('vector_parameters', [vp]); EAL.save_loaded_asset(mpc)

# --- banchi di foschia: card verticali traslucide attorno al camminatore (posizioni fisse nel mondo che scorrono col vento) ---
MEL = unreal.MaterialEditingLibrary
if EAL.does_asset_exist(f'{D}/M_BancoNebbia'):   # riusato (è referenziato dal BP): si svuota e si ricostruisce
    mb = unreal.load_asset(f'{D}/M_BancoNebbia'); MEL.delete_all_material_expressions(mb)
else: mb = AT.create_asset('M_BancoNebbia', D, unreal.Material, unreal.MaterialFactoryNew())
mb.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
mb.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
mb.set_editor_property('two_sided', True)
def EX(cls, x, y, **pp):
    e = MEL.create_material_expression(mb, cls, x, y)
    for k, v in pp.items(): e.set_editor_property(k, v)
    return e
cu = EX(unreal.MaterialExpressionCustom, -300, 0, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, description='BancoNebbia', code='''
float2 c = (UV - 0.5) * 2.0;
float shape = saturate(1.0 - dot(c, c)); shape *= shape;
float n = Texture2DSample(Tex, TexSampler, UV * float2(0.6, 0.25) + ObjP.xy / 40000.0 + T * 0.004).r;
float d = distance(WP, Cam);
float vicino = saturate((d - 800.0) / 1500.0);
float lontano = saturate((9000.0 - d) / 3000.0);
return saturate(shape * (0.25 + n) * vicino * lontano * B);''')
ins = []
for n in ['UV', 'Tex', 'T', 'ObjP', 'WP', 'Cam', 'B']:
    ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
cu.set_editor_property('inputs', ins)
MEL.connect_material_expressions(EX(unreal.MaterialExpressionTextureCoordinate, -700, -200), '', cu, 'UV')
MEL.connect_material_expressions(EX(unreal.MaterialExpressionTextureObject, -700, -120, texture=unreal.load_asset(f'{D}/T_Nuvole')), '', cu, 'Tex')
MEL.connect_material_expressions(EX(unreal.MaterialExpressionTime, -700, -40), '', cu, 'T')
MEL.connect_material_expressions(EX(unreal.MaterialExpressionObjectPositionWS, -700, 40), '', cu, 'ObjP')
MEL.connect_material_expressions(EX(unreal.MaterialExpressionWorldPosition, -700, 120), '', cu, 'WP')
MEL.connect_material_expressions(EX(unreal.MaterialExpressionCameraPositionWS, -700, 200), '', cu, 'Cam')
MEL.connect_material_expressions(EX(unreal.MaterialExpressionCollectionParameter, -700, 280, collection=mpc, parameter_name='Banchi'), '', cu, 'B')
MEL.connect_material_property(cu, '', unreal.MaterialProperty.MP_OPACITY)
MEL.connect_material_property(EX(unreal.MaterialExpressionCollectionParameter, -300, -200, collection=mpc, parameter_name='ColoreBanchi'), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(mb); EAL.save_loaded_asset(mb)

# --- audio: classe degli animali (figlia di SC_Toscana) e mix del meteo ---
def crea(nome, cls, factory):
    p = f'{A}/{nome}'
    return unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(nome, A, cls, factory)
toscana = unreal.load_asset(f'{A}/SC_Toscana')
animali = crea('SC_Animali', unreal.SoundClass, unreal.SoundClassFactory())
animali.set_editor_property('parent_class', toscana)
figli = list(toscana.get_editor_property('child_classes'))
if animali not in figli: toscana.set_editor_property('child_classes', figli + [animali])
EAL.save_loaded_asset(animali); EAL.save_loaded_asset(toscana)
crea('SMix_Meteo', unreal.SoundMix, unreal.SoundMixFactory()); EAL.save_loaded_asset(unreal.load_asset(f'{A}/SMix_Meteo'))
for k in ['cane', 'galline', 'campanacci']:
    w = unreal.load_asset(f'{A}/S_{k}'); w.set_editor_property('sound_class_object', animali); EAL.save_loaded_asset(w)

# --- BP ---
BASE = {  # per Variante (ora del giorno), come in 14_bp_cielo.py
    'SolePitch': [-30.0, -42.0, -11.0], 'SoleYaw': [-160.0, -45.0, 17.0], 'SoleInt': [7.0, 8.0, 11.0],
    'CieloInt': [1.3, 1.4, 1.7], 'NebbiaDens': [0.0018, 0.0026, 0.0032], 'Nitidezza': [4.0, 5.5, 4.0], 'OmbraSuolo': [0.22, 0.42, 0.25],
    'SoleColore': [LC(1.0, 0.97, 0.92, 1), LC(1.0, 0.93, 0.84, 1), LC(1.0, 0.84, 0.66, 1)],
    'NebbiaColore': [LC(0.6, 0.69, 0.82, 1), LC(0.7, 0.72, 0.78, 1), LC(0.86, 0.62, 0.46, 1)],
    'LuceNubi': [LC(1.0, 1.0, 1.0, 1), LC(1.0, 0.97, 0.92, 1), LC(1.0, 0.56, 0.32, 1)],
    'OmbraNubi': [LC(0.62, 0.68, 0.78, 1), LC(0.5, 0.55, 0.64, 1), LC(0.34, 0.27, 0.35, 1)],
}
#           Sereno Velato Nuvoloso Coperto PreTemp NebbiaMatt NebbiaFitta
PRESET = {'PCop':  [0.12, 0.38, 0.56, 0.92, 1.0, 0.3, 0.75],
          'PScu':  [0.0, 0.05, 0.15, 0.45, 0.9, 0.1, 0.2],
          'PNeb':  [0.0, 0.1, 0.05, 0.25, 0.15, 0.15, 1.0],
          'PNebV': [0.0, 0.25, 0.0, 0.1, 0.0, 1.0, 0.6],
          'PVen':  [0.25, 0.3, 0.45, 0.5, 0.95, 0.05, 0.1]}
NOMI = ['Sereno', 'Velato', 'Nuvoloso', 'Coperto', 'PreTemporale', 'NebbiaMattino', 'NebbiaFitta']
PAR = ['Cop', 'Scu', 'Neb', 'NebV', 'Ven']

bp = get_bp('BP_CieloToscano', unreal.Actor)
have = [str(v) for v in BT.list_variables(bp)]
for k, v in list(BASE.items()) + list(PRESET.items()):
    if k in have: continue
    BT.add_variable(bp, k, 'float' if isinstance(v[0], float) else 'LinearColor', container_type=ContainerType.ARRAY)
if 'NomiPreset' not in have: BT.add_variable(bp, 'NomiPreset', 'string', container_type=ContainerType.ARRAY)
EDIT = {'Variante': 'int', 'PresetIniziale': 'int', 'PresetForzato': 'int', 'MeteoAutomatico': 'bool',
        'DurataTransizione': 'float', 'PermanenzaMin': 'float', 'PermanenzaMax': 'float', 'PresetAttuale': 'int'}
for k, t in EDIT.items():
    if k not in have: BT.add_variable(bp, k, t)
for k in [f'{pre}{p}' for pre in ['Ora', 'Da', 'A'] for p in PAR] + ['T0', 'ProssimoCambio', 'AccAudio', 'VolUccelliBase']:
    if k not in have: BT.add_variable(bp, k, 'float')
for k, cls in [('CompSole', unreal.DirectionalLightComponent), ('CompCielo', unreal.SkyLightComponent),
               ('CompNebbia', unreal.ExponentialHeightFogComponent)]:
    if k not in have: BT.add_object_variable(bp, k, cls.static_class())
for k in ['Deriva']:
    if k not in have: BT.add_variable(bp, k, 'float')
if 'NumBanchi' not in have: BT.add_variable(bp, 'NumBanchi', 'int')
import random; random.seed(7)
NB = 12   # card di foschia (6 su iPad)
OFF = [(random.uniform(0, 12000), random.uniform(0, 12000), random.uniform(250, 900)) for _ in range(NB)]
for i in range(NB):
    cmp = add_comp(bp, unreal.StaticMeshComponent, f'Banco{i}')
    cmp.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Plane'))
    cmp.set_material(0, mb)
    cmp.set_editor_property('relative_scale3d', unreal.Vector(16, 45, 1))
    cmp.set_editor_property('cast_shadow', False)
    cmp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    cmp.set_editor_property('generate_overlap_events', False)
    cmp.set_editor_property('translucency_sort_priority', 10)
for k in list(EDIT) + list(BASE) + list(PRESET) + ['NomiPreset']:
    BT.set_variable_instance_editable(bp, k, True)
BEL.compile_blueprint(bp)


def funzione(nome, parametri):
    esistenti = [str(f.get_editor_property('name')) for f in BT.list_functions(bp)]
    g = BT.add_function_graph(bp, nome)
    if nome not in esistenti:
        for pn, pt in parametri: BT.add_function_param(g, pn, pt, True)
    for n in BT.find_nodes(g, ''):
        if not isinstance(n, (unreal.K2Node_FunctionEntry, unreal.K2Node_FunctionResult)): BT.delete_node(n)
    return g


MPCC = '"/Game/Toscana/Cielo/MPC_Cielo.MPC_Cielo"'; MPCM = '"/Game/Toscana/Cielo/MPC_Meteo.MPC_Meteo"'
def col(r, g, b): return f'(Utilities|Struct|MakeLinearColor :R {r} :G {g} :B {b} :A 1.0)'
def sat(x): return f'(Math|Float|Clamp(Float) :Value {x} :Min 0.0 :Max 1.0)'
def lerp(a, b, t): return f'(Math|Float|Lerp :A {a} :B {b} :Alpha {t})'
def lerpc(a, b, t): return f'(Math|Color|Lerp(LinearColor) :A {a} :B {b} :Alpha {t})'
def arr(n, i='i'): return f'(Utilities|Array|Get(acopy) (Variables|Default|Get{n}) {i})'
def scal(m, n, v): return f'\n  (Rendering|Material|SetScalarParameterValue :Collection {m} :ParameterName "{n}" :ParameterValue {v})'

# ImpostaBase: trova e memorizza luci e nebbia, orienta il sole secondo la Variante
g = funzione('ImpostaBase', [])
BT.write_graph_dsl(g, f'''
(fn ImpostaBase ()
  (bind i (Math|Integer|Clamp(Integer) (Variables|Default|GetVariante) 0 2))
  (bind sunA (Actor|GetActorOfClass :ActorClass "/Script/Engine.DirectionalLight"))
  (Transformation|SetActorRotation :self sunA :NewRotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch {arr("SolePitch")} :Yaw {arr("SoleYaw")}))
  (Rendering|Material|SetVectorParameterValue :Collection {MPCC} :ParameterName "SoleDir" :ParameterValue (Math|Conversions|ToLinearColor(Vector) (* (Transformation|GetActorForwardVector :self sunA) -1.0)))
  (Variables|Default|SetCompSole (Utilities|Casting|CastToDirectionalLightComponent :Object (Actor|GetComponentbyClass :self sunA :ComponentClass "/Script/Engine.DirectionalLightComponent")))
  (Variables|Default|SetCompCielo (Utilities|Casting|CastToSkyLightComponent :Object (Actor|GetComponentbyClass :self (Actor|GetActorOfClass :ActorClass "/Script/Engine.SkyLight") :ComponentClass "/Script/Engine.SkyLightComponent")))
  (Variables|Default|SetCompNebbia (Utilities|Casting|CastToExponentialHeightFogComponent :Object (Actor|GetComponentbyClass :self (Actor|GetActorOfClass :ActorClass "/Script/Engine.ExponentialHeightFog") :ComponentClass "/Script/Engine.ExponentialHeightFogComponent"))))''')

# Applica: tutti gli effetti a partire dai 5 parametri e dalla quota della camera
g = funzione('Applica', [(p, 'float') for p in PAR] + [('CamZ', 'float')])
x_ov = sat('(/ (- Cop 0.55) 0.4)')
BT.write_graph_dsl(g, f'''
(fn Applica (Cop Scu Neb NebV Ven CamZ)
  (bind i (Math|Integer|Clamp(Integer) (Variables|Default|GetVariante) 0 2))
  (bind x {x_ov})
  (bind ov (* (* x x) (- 3.0 (* 2.0 x))))
  (bind dv {sat('(* NebV (Math|Float|Power :Base 2.0 :Exp (/ (* -0.67 (+ CamZ 18000.0)) 1000.0)))')})
  (bind fk {sat('(+ (* Neb 1.4) (* dv 1.5))')})
  (bind k {sat('(+ (* Cop 0.45) (* Scu 0.75))')})
  (bind sv {lerp(300.0, 2400.0, 'Ven')}){scal(MPCM, "CoperturaNuvole", "Cop")}{scal(MPCM, "NuvoleScure", "Scu")}{scal(MPCM, "Nebbia", "Neb")}{scal(MPCM, "NebbiaValle", "NebV")}{scal(MPCM, "Vento", "Ven")}{scal(MPCM, "Banchi", "(* 0.6 " + sat("(+ (* Neb 1.5) (* dv 1.5))") + ")")}{scal(MPCC, "Copertura", "(+ Cop (* 4.0 (select (> Cop 0.8) (- Cop 0.8) 0.0)))")}{scal(MPCC, "Nitidezza", lerp(arr("Nitidezza"), 2.2, "ov"))}{scal(MPCC, "OmbraNuvole", f'(* {arr("OmbraSuolo")} (* {sat("(* (- 0.95 Cop) 3.0)")} (- 1.0 {sat("(* Neb 2.0)")})))')}{scal(MPCC, "Opacita", "(- 1.0 (* 0.9 fk))")}
  (Rendering|Material|SetVectorParameterValue :Collection {MPCC} :ParameterName "ColoreLuce" :ParameterValue {lerpc(arr("LuceNubi"), col(0.55, 0.57, 0.6), "k")})
  (Rendering|Material|SetVectorParameterValue :Collection {MPCC} :ParameterName "ColoreOmbra" :ParameterValue {lerpc(arr("OmbraNubi"), col(0.22, 0.23, 0.26), "k")})
  (Rendering|Material|SetVectorParameterValue :Collection {MPCC} :ParameterName "Vento" :ParameterValue (Utilities|Struct|MakeLinearColor :R (* sv 0.93) :G (* sv 0.36) :B 0.0 :A 0.0))
  (bind sole (Variables|Default|GetCompSole))
  (Rendering|Components|Light|SetIntensity :self sole :NewIntensity (* {arr("SoleInt")} (* (- 1.0 (* 0.97 ov)) (* (- 1.0 (* 0.35 Scu)) (* (- 1.0 (* 0.8 {sat("(* Neb 1.2)")})) (- 1.0 (* 0.7 dv)))))))
  (Rendering|Components|Light|SetLightColor :self sole :NewLightColor {lerpc(arr("SoleColore"), col(0.82, 0.87, 1.0), "ov")})
  (Rendering|Components|SkyLight|SetIntensity :self (Variables|Default|GetCompCielo) :NewIntensity (* {arr("CieloInt")} (* (+ 1.0 (* 0.25 ov)) (- 1.0 (* 0.4 Scu)))))
  (bind nb (Variables|Default|GetCompNebbia))
  (bind d0 {arr("NebbiaDens")})
  (Rendering|Components|ExponentialHeightFog|SetFogDensity :self nb :Value (+ d0 (* (- 0.55 d0) (Math|Float|Power :Base Neb :Exp 2.5))))
  (Rendering|Components|ExponentialHeightFog|SetFogHeightFalloff :self nb :Value {lerp(0.2, 0.03, sat("(* Neb 2.0)"))})
  (Rendering|Components|ExponentialHeightFog|SetStartDistance :self nb :Value (* 2000.0 (- 1.0 {sat("(* Neb 3.0)")})))
  (bind fc {lerpc(arr("NebbiaColore"), lerpc(col(0.6, 0.62, 0.65), col(0.36, 0.38, 0.41), "ov"), sat("(+ (* Neb 1.5) (+ (* Cop 0.3) (* NebV 0.5)))"))})
  (Rendering|Components|ExponentialHeightFog|SetFogInscatteringColor :self nb :Value fc)
  (Rendering|Material|SetVectorParameterValue :Collection {MPCM} :ParameterName "ColoreBanchi" :ParameterValue fc)
  (Rendering|Components|ExponentialHeightFog|SetSecondFogDensity :self nb :Value (* NebV 0.22))
  (Rendering|Components|ExponentialHeightFog|SetSecondFogHeightFalloff :self nb :Value 0.67)
  (Rendering|Components|ExponentialHeightFog|SetSecondFogHeightOffset :self nb :Value 3000.0))''')

# VaiA: inizia una transizione verso il preset P
g = funzione('VaiA', [('P', 'int')])
BT.write_graph_dsl(g, '(fn VaiA (P)\n  (bind t (Utilities|Time|GetGameTimeinSeconds))' + ''.join(
    f'\n  (Variables|Default|SetDa{p} (Variables|Default|GetOra{p}))\n  (Variables|Default|SetA{p} {arr("P" + p, "P")})' for p in PAR) + '''
  (Variables|Default|SetT0 t)
  (Variables|Default|SetPresetAttuale P)
  (Variables|Default|SetProssimoCambio (+ t (+ (Variables|Default|GetDurataTransizione)
    (Math|Random|RandomFloatinRange :Min (Variables|Default|GetPermanenzaMin) :Max (Variables|Default|GetPermanenzaMax))))))''')

# ScegliProssimo: sequenza realistica (passi di un grado tra Sereno..PreTemporale, nebbie del mattino ogni tanto)
g = funzione('ScegliProssimo', [])
BT.write_graph_dsl(g, '''
(fn ScegliProssimo ()
  (bind c (Variables|Default|GetPresetAttuale))
  (if (>= c 5)
    (CallFunction|VaiA :P (Math|Random|RandomIntegerinRange :Min 0 :Max 1))
    (elif (and (<= c 1) (Math|Random|RandomBoolwithWeight :Weight 0.15))
      (CallFunction|VaiA :P (select (Math|Random|RandomBoolwithWeight :Weight 0.25) 6 5))
      (elif (== c 4)
        (CallFunction|VaiA :P 3)
        (else
          (CallFunction|VaiA :P (Math|Integer|Clamp(Integer) (+ c (select (Math|Random|RandomBool) 1 -1)) 0 4)))))))''')

# AggiornaAudio: vento, uccelli e animali secondo il meteo
g = funzione('AggiornaAudio', [])
bad = sat('(select (> (Variables|Default|GetOraScu) (* (- (Variables|Default|GetOraCop) 0.6) 2.5)) (Variables|Default|GetOraScu) (* (- (Variables|Default|GetOraCop) 0.6) 2.5))')
BT.write_graph_dsl(g, f'''
(fn AggiornaAudio ()
  (bind brutto (select (> {bad} (* (Variables|Default|GetOraNeb) 0.6)) {bad} (* (Variables|Default|GetOraNeb) 0.6)))
  (Audio|SetSoundMixClassOverride :InSoundMixModifier "{A}/SMix_Meteo.SMix_Meteo" :InSoundClass "{A}/SC_Animali.SC_Animali"
    :Volume (- 1.0 (* 0.8 brutto)) :Pitch 1.0 :FadeInTime 0.5 :bApplyToChildren true)
  (bind bc (Utilities|Casting|CastToBP_Camminata :Object (Actor|GetActorOfClass :ActorClass "/Game/Toscana/Blueprint/BP_Camminata.BP_Camminata_C"))
    (:then
      (if (< (Variables|Default|GetVolUccelliBase) 0.0)
        (Variables|Default|SetVolUccelliBase (Class|BPCamminata|GetVolumeUccelli :self bc)))
      (Class|BPCamminata|SetVolumeUccelli :self bc :VolumeUccelli (* (Variables|Default|GetVolUccelliBase) (- 1.0 (* 0.85 brutto))))
      (Class|AudioComponent|SetVolumeMultiplier :self (Class|BPCamminata|GetAudioVento :self bc)
        :VolumeMultiplier (* 0.55 (* (Class|BPCamminata|GetVolumeSottofondo :self bc) (+ 0.45 (* 1.6 (Variables|Default|GetOraVen)))))))
    (:CastFailed)))''')
g = funzione('AggiornaBanchi', [('CX', 'float'), ('CY', 'float'), ('CZ', 'float'), ('Vis', 'bool')])
corpo = '(fn AggiornaBanchi (CX CY CZ Vis)\n  (bind dr (Variables|Default|GetDeriva))\n  (bind nb (Variables|Default|GetNumBanchi))'
for i, (ox, oy, oz) in enumerate(OFF):
    corpo += f"""
  (bind v{i} (and Vis (< {i} nb)))
  (Rendering|SetVisibility :self (Variables|Default|GetBanco{i}) :bNewVisibility v{i} :bPropagateToChildren false)
  (if v{i}
    (bind rx{i} (- (Math|Float|%(Float) (+ (- (+ {ox:.1f} (* dr 0.93)) CX) 6006000.0) 12000.0) 6000.0))
    (bind ry{i} (- (Math|Float|%(Float) (+ (- (+ {oy:.1f} (* dr 0.36)) CY) 6006000.0) 12000.0) 6000.0))
    (Transformation|SetWorldLocationAndRotation :self (Variables|Default|GetBanco{i})
      :NewLocation (Math|Vector|MakeVector :X (+ CX rx{i}) :Y (+ CY ry{i}) :Z (+ CZ {oz - 170:.1f}))
      :NewRotation (Math|Rotator|MakeRotfromZX :Z (Math|Vector|MakeVector :X (- rx{i}) :Y (- ry{i}) :Z 0.0) :X (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z 1.0))
      :bSweep false :bTeleport true))"""
BT.write_graph_dsl(g, corpo + ')')
BEL.compile_blueprint(bp)

def preset_di(expr): return ''.join(f'\n  (Variables|Default|SetOra{p} {arr("P" + p, "p")})\n  (Variables|Default|SetDa{p} (Variables|Default|GetOra{p}))\n  (Variables|Default|SetA{p} (Variables|Default|GetOra{p}))' for p in PAR)
APPLICA = '(CallFunction|Applica ' + ' '.join(f':{p} (Variables|Default|GetOra{p})' for p in PAR)
INIZIO = '''
  (CallFunction|ImpostaBase)
  (bind p (Math|Integer|Clamp(Integer) (select (>= (Variables|Default|GetPresetForzato) 0) (Variables|Default|GetPresetForzato) (Variables|Default|GetPresetIniziale)) 0 6))
  (Variables|Default|SetPresetAttuale p)''' + preset_di('p')
cs = funzione('UserConstructionScript', [])
BT.write_graph_dsl(cs, '(fn ConstructionScript ()' + INIZIO + '\n  ' + APPLICA + ' :CamZ -10000.0))')

ev = BT.get_graph(bp, 'EventGraph')
for n in BT.find_nodes(ev, ''): BT.delete_node(n)
interp = ''.join(f'\n  (Variables|Default|SetOra{p} {lerp(f"(Variables|Default|GetDa{p})", f"(Variables|Default|GetA{p})", "s")})' for p in PAR)
BT.write_graph_dsl(ev, f'''
(event EventBeginPlay{INIZIO}
  (Variables|Default|SetT0 -100000.0)
  (Variables|Default|SetVolUccelliBase -1.0)
  (Variables|Default|SetNumBanchi (select (Utilities|String|EqualExactly(String) :A (Game|GetPlatformName) :B "IOS") 6 12))
  (Variables|Default|SetProssimoCambio (+ (Utilities|Time|GetGameTimeinSeconds) (Math|Random|RandomFloatinRange :Min (Variables|Default|GetPermanenzaMin) :Max (Variables|Default|GetPermanenzaMax))))
  (Audio|PushSoundMixModifier :InSoundMixModifier "{A}/SMix_Meteo.SMix_Meteo"))

(event EventTick (DeltaSeconds)
  (bind t (Utilities|Time|GetGameTimeinSeconds))
  (bind f (Variables|Default|GetPresetForzato))
  (if (and (>= f 0) (!= f (Variables|Default|GetPresetAttuale)))
    (CallFunction|VaiA :P (Math|Integer|Clamp(Integer) f 0 6)))
  (if (and (Variables|Default|GetMeteoAutomatico) (and (< f 0) (> t (Variables|Default|GetProssimoCambio))))
    (CallFunction|ScegliProssimo))
  (bind a {sat('(/ (- t (Variables|Default|GetT0)) (select (> (Variables|Default|GetDurataTransizione) 1.0) (Variables|Default|GetDurataTransizione) 1.0))')})
  (bind s (* (* a a) (- 3.0 (* 2.0 a)))){interp}
  (bind cl (Camera|GetCameraLocation :self (Game|GetPlayerCameraManager :PlayerIndex 0)))
  {APPLICA} :CamZ (.z cl))
  (Variables|Default|SetDeriva (+ (Variables|Default|GetDeriva) (* DeltaSeconds {lerp(80.0, 500.0, "(Variables|Default|GetOraVen)")})))
  (CallFunction|AggiornaBanchi :CX (.x cl) :CY (.y cl) :CZ (.z cl) :Vis (> (+ (Variables|Default|GetOraNeb) (Variables|Default|GetOraNebV)) 0.03))
  (Variables|Default|SetAccAudio (+ (Variables|Default|GetAccAudio) DeltaSeconds))
  (if (> (Variables|Default|GetAccAudio) 0.5)
    (Variables|Default|SetAccAudio 0.0)
    (CallFunction|AggiornaAudio)))
''')
BEL.compile_blueprint(bp)
print('stato BP', bp.get_editor_property('status'))
cdo = unreal.get_default_object(BEL.generated_class(bp))
for k, v in list(BASE.items()) + list(PRESET.items()): cdo.set_editor_property(k, v)
for k, v in [('NomiPreset', NOMI), ('Variante', 1), ('PresetIniziale', 2), ('PresetForzato', -1), ('MeteoAutomatico', True),
             ('DurataTransizione', 240.0), ('PermanenzaMin', 300.0), ('PermanenzaMax', 720.0)]:
    cdo.set_editor_property(k, v)
EAL.save_loaded_asset(bp)

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    if a.get_class().get_name() == 'BP_CieloToscano_C':
        a.set_actor_label('RegistaMeteo')
        for k, v in list(BASE.items()) + list(PRESET.items()) + [('NomiPreset', NOMI)]: a.set_editor_property(k, v)
        print('attore', a.get_actor_label(), 'variante', a.get_editor_property('Variante'), 'preset', a.get_editor_property('PresetIniziale'))
print('salvato livello', unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
print('OK')
