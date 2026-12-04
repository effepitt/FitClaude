"""BP_CieloToscano: variabile Variante (0 mattino limpido, 1 pomeriggio con cumuli, 2 tramonto).
Imposta sole, luce del cielo, foschia e MPC_Cielo dai valori negli array (uno per variante)."""
import sys; sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
import importlib, bp_common; importlib.reload(bp_common); from bp_common import *
from editor_toolset.toolsets.blueprint import ContainerType
LC = unreal.LinearColor
PRESET = {  # mattino limpido, pomeriggio con cumuli, tramonto
    'SolePitch': [-30.0, -42.0, -11.0], 'SoleYaw': [-160.0, -45.0, 17.0], 'SoleInt': [7.0, 8.0, 11.0],
    'CieloInt': [1.3, 1.4, 1.7], 'NebbiaDens': [0.0018, 0.0026, 0.0032],
    'Copertura': [0.3, 0.56, 0.42], 'Nitidezza': [4.0, 5.5, 4.0], 'OmbraSuolo': [0.22, 0.42, 0.25],
    'SoleColore': [LC(1.0, 0.97, 0.92, 1), LC(1.0, 0.93, 0.84, 1), LC(1.0, 0.84, 0.66, 1)],
    'NebbiaColore': [LC(0.6, 0.69, 0.82, 1), LC(0.7, 0.72, 0.78, 1), LC(0.86, 0.62, 0.46, 1)],
    'LuceNubi': [LC(1.0, 1.0, 1.0, 1), LC(1.0, 0.97, 0.92, 1), LC(1.0, 0.56, 0.32, 1)],
    'OmbraNubi': [LC(0.62, 0.68, 0.78, 1), LC(0.5, 0.55, 0.64, 1), LC(0.34, 0.27, 0.35, 1)],
    'Vento': [LC(700, 250, 0, 0), LC(900, 350, 0, 0), LC(500, 180, 0, 0)],
}
bp = get_bp('BP_CieloToscano', unreal.Actor)
have = [str(v) for v in BT.list_variables(bp)]
if 'Variante' not in have: BT.add_variable(bp, 'Variante', 'int')
for k, v in PRESET.items():
    if k in have: continue
    if isinstance(v[0], float): BT.add_variable(bp, k, 'float', container_type=ContainerType.ARRAY)
    else: BT.add_variable(bp, k, 'LinearColor', container_type=ContainerType.ARRAY)
for k in ['Variante'] + list(PRESET):
    BT.set_variable_instance_editable(bp, k, True)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
MPC = '"/Game/Toscana/Cielo/MPC_Cielo.MPC_Cielo"'
G = lambda n: f'(Utilities|Array|Get(acopy) (Variables|Default|Get{n}) i)'
body = f'''
  (bind i (Math|Integer|Clamp(Integer) (Variables|Default|GetVariante) 0 2))
  (bind sunA (Actor|GetActorOfClass :ActorClass "/Script/Engine.DirectionalLight"))
  (bind skyA (Actor|GetActorOfClass :ActorClass "/Script/Engine.SkyLight"))
  (bind fogA (Actor|GetActorOfClass :ActorClass "/Script/Engine.ExponentialHeightFog"))
  (Transformation|SetActorRotation :self sunA :NewRotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch {G("SolePitch")} :Yaw {G("SoleYaw")}))
  (Rendering|Material|SetScalarParameterValue :Collection {MPC} :ParameterName "Copertura" :ParameterValue {G("Copertura")})
  (Rendering|Material|SetScalarParameterValue :Collection {MPC} :ParameterName "Nitidezza" :ParameterValue {G("Nitidezza")})
  (Rendering|Material|SetScalarParameterValue :Collection {MPC} :ParameterName "OmbraNuvole" :ParameterValue {G("OmbraSuolo")})
  (Rendering|Material|SetVectorParameterValue :Collection {MPC} :ParameterName "ColoreLuce" :ParameterValue {G("LuceNubi")})
  (Rendering|Material|SetVectorParameterValue :Collection {MPC} :ParameterName "ColoreOmbra" :ParameterValue {G("OmbraNubi")})
  (Rendering|Material|SetVectorParameterValue :Collection {MPC} :ParameterName "Vento" :ParameterValue {G("Vento")})
  (Rendering|Material|SetVectorParameterValue :Collection {MPC} :ParameterName "SoleDir" :ParameterValue (Math|Conversions|ToLinearColor(Vector) (* (Transformation|GetActorForwardVector :self sunA) -1.0)))
  (bind sc (Utilities|Casting|CastToDirectionalLightComponent :Object (Actor|GetComponentbyClass :self sunA :ComponentClass "/Script/Engine.DirectionalLightComponent"))
    (:then
      (Rendering|Components|Light|SetIntensity :self sc :NewIntensity {G("SoleInt")})
      (Rendering|Components|Light|SetLightColor :self sc :NewLightColor {G("SoleColore")})
      (bind fc (Utilities|Casting|CastToExponentialHeightFogComponent :Object (Actor|GetComponentbyClass :self fogA :ComponentClass "/Script/Engine.ExponentialHeightFogComponent"))
        (:then
          (Rendering|Components|ExponentialHeightFog|SetFogDensity :self fc :Value {G("NebbiaDens")})
          (Rendering|Components|ExponentialHeightFog|SetFogInscatteringColor :self fc :Value {G("NebbiaColore")})
          (bind kc (Utilities|Casting|CastToSkyLightComponent :Object (Actor|GetComponentbyClass :self skyA :ComponentClass "/Script/Engine.SkyLightComponent"))
            (:then
              (Rendering|Components|SkyLight|SetIntensity :self kc :NewIntensity {G("CieloInt")})
              (Rendering|Components|SkyLight|RecaptureSky :self kc))
            (:CastFailed)))
        (:CastFailed)))
    (:CastFailed))'''
BT.write_graph_dsl(BT.get_graph(bp, 'UserConstructionScript'), '(fn ConstructionScript ()' + body + ')')
BT.write_graph_dsl(BT.get_graph(bp, 'EventGraph'), '(event EventBeginPlay' + body + ')')
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
cdo = unreal.get_default_object(unreal.BlueprintEditorLibrary.generated_class(bp))
cdo.set_editor_property('Variante', 1)
for k, v in PRESET.items(): cdo.set_editor_property(k, v)
EAL.save_loaded_asset(bp)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'CieloToscano': a.destroy_actor()
a = EAS.spawn_actor_from_class(unreal.EditorAssetLibrary.load_blueprint_class('/Game/Toscana/Blueprint/BP_CieloToscano'), unreal.Vector(806400, 806400, 70000))
a.set_actor_label('CieloToscano')
sun = [x for x in EAS.get_all_level_actors() if x.get_actor_label() == 'Luce_Sole'][0]
print('variante', a.get_editor_property('Variante'), 'sole', sun.get_actor_rotation())
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
