import sys; sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
import importlib, bp_common; importlib.reload(bp_common); from bp_common import *
# animazione di camminata con root bloccata (in single-node mode la root motion non viene estratta)
AP = '/Game/Toscana/Anim/A_Camminata'
if not EAL.does_asset_exist(AP):
    EAL.duplicate_asset('/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd', AP)
anim = unreal.load_asset(AP)
anim.set_editor_property('force_root_lock', True)
EAL.save_loaded_asset(anim)

bp = get_bp('BP_Camminata', unreal.Pawn)
cam = add_comp(bp, unreal.CameraComponent, 'Camera')
cam.set_editor_property('field_of_view', 80.0)
for name, mesh, off in [('Manny', 'SKM_Manny_Simple', (520., 300.)), ('Quinn', 'SKM_Quinn_Simple', (700., -300.))]:
    sk = add_comp(bp, unreal.SkeletalMeshComponent, name)
    sk.set_editor_property('skeletal_mesh_asset', unreal.load_asset(f'/Game/Characters/Mannequins/Meshes/{mesh}'))
    sk.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    ad = unreal.SingleAnimationPlayData(); ad.set_editor_property('anim_to_play', anim)
    ad.set_editor_property('saved_looping', True); ad.set_editor_property('saved_playing', True); ad.set_editor_property('saved_play_rate', 1.0)
    sk.set_editor_property('animation_data', ad)
    sk.set_editor_property('relative_location', unreal.Vector(off[0], off[1], -165.0))
    sk.set_editor_property('relative_rotation', unreal.Rotator(0, 0, -90))  # roll,pitch,yaw order in py ctor -> check below
    sk.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION) if hasattr(sk,'set_collision_enabled') else None
    sk.set_editor_property('cast_shadow', True)
for n, t, d in [('SpeedKmh', 'float', 5.0), ('KmPartenza', 'float', 0.0), ('AltezzaOcchi', 'float', 165.0), ('Distanza', 'float', 0.0), ('Lunghezza', 'float', 1.0)]:
    ensure_var(bp, n, t)
if 'Percorso' not in [str(v) for v in BT.list_variables(bp)]: BT.add_object_variable(bp, 'Percorso', unreal.SplineComponent.static_class())
for n, t, d in [('SpeedKmh', 'float', 5.0), ('KmPartenza', 'float', 0.0), ('AltezzaOcchi', 'float', 165.0), ('Distanza', 'float', 0.0), ('Lunghezza', 'float', 1.0)]:
    set_default(bp, n, d)
cdo = unreal.get_default_object(unreal.BlueprintEditorLibrary.generated_class(bp))
cdo.set_editor_property('auto_possess_player', unreal.AutoReceiveInput.PLAYER0)
print('vars', [str(v) for v in BT.list_variables(bp)])
g = BT.get_graph(bp, 'EventGraph')
BPC = '"/Game/Toscana/Blueprint/BP_PercorsoToscana.BP_PercorsoToscana_C"'
dsl = f'''
(event EventBeginPlay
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
  (Components|Animation|SetPlayRate :self (Variables|Default|GetQuinn) :Rate r))
'''
BT.write_graph_dsl(g, dsl)
print(BT.read_graph_dsl(g))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
EAL.save_loaded_asset(bp)
for name in ['Manny']:
    pass
