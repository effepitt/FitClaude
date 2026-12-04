"""BP_Camminata: sottofondo 2D (vento, allodole, cornacchie) che parte da punti casuali dei loop,
passi sulla ghiaia con cadenza legata a SpeedKmh, volume generale (VolumeGenerale) via SoundMix."""
import sys; sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
import importlib, bp_common; importlib.reload(bp_common); from bp_common import *
from editor_toolset.toolsets.blueprint import ContainerType
A = '/Game/Toscana/Audio'
bp = get_bp('BP_Camminata', unreal.Pawn)
SOTTOFONDO = [('Vento', 'S_vento', 0.55), ('Allodole', 'S_allodole', 0.45), ('Cornacchie', 'S_cornacchie', 0.35)]
for nome, snd, vol in SOTTOFONDO:
    c = add_comp(bp, unreal.AudioComponent, 'Audio' + nome)
    c.set_editor_property('sound', unreal.load_asset(f'{A}/{snd}'))
    c.set_editor_property('auto_activate', False)
    c.set_editor_property('volume_multiplier', vol)
for n in ['VolumeGenerale', 'VolumeSottofondo', 'VolumePassi', 'FasePasso']:
    ensure_var(bp, n, 'float')
if 'Passi' not in [str(v) for v in BT.list_variables(bp)]:
    BT.add_object_variable(bp, 'Passi', unreal.SoundBase.static_class(), container_type=ContainerType.ARRAY)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
for n in ['VolumeGenerale', 'VolumeSottofondo', 'VolumePassi']:
    unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, n, True)
cdo = unreal.get_default_object(unreal.BlueprintEditorLibrary.generated_class(bp))
cdo.set_editor_property('VolumeGenerale', 1.0)
cdo.set_editor_property('VolumeSottofondo', 1.0)
cdo.set_editor_property('VolumePassi', 0.5)
cdo.set_editor_property('Passi', [unreal.load_asset(f'{A}/S_passo_ghiaia_{i}') for i in range(1, 5)])

MIX = f'"{A}/SMix_Toscana.SMix_Toscana"'; CLS = f'"{A}/SC_Toscana.SC_Toscana"'
fade = ''.join(f'''
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudio{n})
     :VolumeMultiplier (* {vol} (* (Variables|Default|GetVolumeSottofondo) (Math|Random|RandomFloatinRange :Min 0.7 :Max 1.0))))
  (Audio|Components|Audio|Play :self (Variables|Default|GetAudio{n}) :StartTime (Math|Random|RandomFloatinRange :Min 0.0 :Max 40.0))''' for n, _, vol in SOTTOFONDO)
g = BT.get_graph(bp, 'EventGraph')
BPC = '"/Game/Toscana/Blueprint/BP_PercorsoToscana.BP_PercorsoToscana_C"'
dsl = f'''
(event EventBeginPlay
  (Audio|SetSoundMixClassOverride :InSoundMixModifier {MIX} :InSoundClass {CLS} :Volume (Variables|Default|GetVolumeGenerale) :Pitch 1.0 :FadeInTime 0.0 :bApplyToChildren true)
  (Audio|PushSoundMixModifier :InSoundMixModifier {MIX}){fade}
  (bind a (Actor|GetActorOfClass :ActorClass {BPC}))
  (bind c (Actor|GetComponentbyClass :self a :ComponentClass "/Script/Engine.SplineComponent"))
  (bind sp (Utilities|Casting|CastToSplineComponent :Object c)
    (:then
      (Variables|Default|SetPercorso sp)
      (Variables|Default|SetLunghezza (Spline|GetSplineLength :self sp))
      (Variables|Default|SetDistanza (* (Variables|Default|GetKmPartenza) 100000.0)))
    (:CastFailed
      (Development|PrintString "BP_Camminata: percorso non trovato"))))

(event EventTick (DeltaSeconds)
  (bind sp (Variables|Default|GetPercorso))
  (bind v (Variables|Default|GetSpeedKmh))
  (bind d (Math|Float|%(Float) (+ (Variables|Default|GetDistanza) (* DeltaSeconds (* v 27.777778))) (Variables|Default|GetLunghezza)))
  (Variables|Default|SetDistanza d)
  (bind loc (Spline|GetLocationatDistanceAlongSpline :self sp :Distance d :CoordinateSpace "World"))
  (bind rot (Spline|GetRotationatDistanceAlongSpline :self sp :Distance d :CoordinateSpace "World"))
  (Transformation|SetActorLocationAndRotation
    :NewLocation (+ loc (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z (Variables|Default|GetAltezzaOcchi)))
    :NewRotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw (.yaw rot)))
  (bind L (Variables|Default|GetLunghezza))
  (bind dm (Math|Float|%(Float) (+ d 520.0) L))
  (bind lm (Spline|GetLocationatDistanceAlongSpline :self sp :Distance dm :CoordinateSpace "World"))
  (bind rm (Spline|GetRightVectoratDistanceAlongSpline :self sp :Distance dm :CoordinateSpace "World"))
  (bind ym (Spline|GetRotationatDistanceAlongSpline :self sp :Distance dm :CoordinateSpace "World"))
  (Transformation|SetWorldLocationAndRotation :self (Variables|Default|GetManny)
    :NewLocation (+ lm (* rm 300.0))
    :NewRotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw (- (.yaw ym) 90.0)))
  (bind dq (Math|Float|%(Float) (+ d 700.0) L))
  (bind lq (Spline|GetLocationatDistanceAlongSpline :self sp :Distance dq :CoordinateSpace "World"))
  (bind rq (Spline|GetRightVectoratDistanceAlongSpline :self sp :Distance dq :CoordinateSpace "World"))
  (bind yq (Spline|GetRotationatDistanceAlongSpline :self sp :Distance dq :CoordinateSpace "World"))
  (Transformation|SetWorldLocationAndRotation :self (Variables|Default|GetQuinn)
    :NewLocation (- lq (* rq 300.0))
    :NewRotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch 0.0 :Yaw (- (.yaw yq) 90.0)))
  (bind r (/ v 10.8))
  (Components|Animation|SetPlayRate :self (Variables|Default|GetManny) :Rate r)
  (Components|Animation|SetPlayRate :self (Variables|Default|GetQuinn) :Rate r)
  (if (> v 0.3)
    (bind f (+ (Variables|Default|GetFasePasso) (* DeltaSeconds (+ 0.9 (* v 0.18)))))
    (if (>= f 1.0)
      (Variables|Default|SetFasePasso (- f 1.0))
      (Audio|PlaySound2D
        :Sound (Utilities|Array|Get(acopy) (Variables|Default|GetPassi) (Math|Random|RandomIntegerinRange :Min 0 :Max 3))
        :VolumeMultiplier (* (Variables|Default|GetVolumePassi) (Math|Random|RandomFloatinRange :Min 0.75 :Max 1.0))
        :PitchMultiplier (Math|Random|RandomFloatinRange :Min 0.9 :Max 1.12))
      (else
        (Variables|Default|SetFasePasso f)))))
'''
BT.write_graph_dsl(g, dsl)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
EAL.save_loaded_asset(bp)
print(BT.read_graph_dsl(g)[-1500:])
