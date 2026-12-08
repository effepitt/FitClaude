"""BP_Camminata: sottofondo 2D (vento, allodole, cornacchie) che parte da punti casuali dei loop,
passi sulla ghiaia sincronizzati con l'animazione dei compagni (contatti del piede in A_Camminata: 0,23 s + k*0,375 s
su 1,5 s, cioè quando il piede smette di avanzare e la punta tocca terra, misurati sulle ossa foot/ball;
RitardoPassi, in secondi, sposta tutti i colpi per la regolazione fine), spazializzati su ciascun compagno; i passi di chi cammina (2D) seguono
la stessa cadenza. Quinn è sfasata di un passo esatto (0,375 s): piede opposto, ma i colpi cadono
insieme a quelli di Manny e ai propri, così si sente una sola cadenza. Volume generale (VolumeGenerale) via SoundMix.
AspettoCompagni (enum E_AspettoCompagni, nei Details dell'attore BP_Camminata, categoria Default):
- Manichini: si vedono i manichini Manny e Quinn;
- Pellegrini (predefinito): i manichini restano invisibili ma continuano ad animarsi e a guidare i passi; al loro
  posto si vedono i MetaHuman Mateo e Vivian (ChildActor agganciati a Manny e Quinn) con zaino, cappello e bastone,
  il cui corpo (tag 'Corpo') riproduce A_Camminata_MH_Bastone fotogramma per fotogramma alla posizione del manichino;
- Greci: come Pellegrini, ma i ChildActor diventano BP_MH_*_Greco (chitone/himation e sandali), senza accessori,
  con A_Camminata_MH (camminata senza bastone).
Le variabili interne Umani e Pellegrini si ricavano dall'enum all'inizio del BeginPlay (funzione AggiornaAspetto).
Tapis-roulant (UsaTapis, falso di default): ricevitore e client OSC, vedi tapis_osc.py; con UsaTapis il BeginPlay
chiama AvviaTapis e la velocità (SpeedKmh) segue quella del tapis. Sull'iPad (piattaforma IOS) UsaTapis si accende da solo
all'avvio, mentre nel livello resta spento: il ponte sul Mac va lanciato con --host <IP dell'iPad>.
Dati del tapis a schermo (DatiTapis, TextRender agganciato alla camera, in basso al centro): velocità, pendenza,
km del percorso e tempo di cammino; visibile solo con UsaTapis e MostraDati (vero di default), aggiornato ogni 0,5 s.
Ritmo dei compagni: la velocità di riproduzione di A_Camminata (4 passi in 1,5 s, cioè 160 passi/min a ritmo 1)
segue la cadenza di una persona vera, circa 58 + 11,5 passi/min per km/h (92 a 3 km/h, 104 a 4, 116 a 5, 127 a 6);
sotto 1 km/h scende a zero. Con UsaTapis la velocità ricevuta (VelocitaTapis) si segue nel Tick: in salita fino a 4 km/h
al secondo, in discesa al massimo RallentamentoTapis km/h al secondo (0,65 di default), così allo STOP percorso e
compagni rallentano come il nastro invece di fermarsi di colpo. RitmoNaturale (0..1, nei Details) sfuma tra il vecchio ritmo (0: piedi senza
scivolamento ma passi lenti) e la cadenza reale (1, predefinito: a 4 km/h i piedi scivolano un po' all'indietro). Prima era proporzionale ai km/h (ritmo 1 a 10,8 km/h): a 4 km/h sembravano al rallentatore."""
import sys; sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
import importlib, bp_common; importlib.reload(bp_common); from bp_common import *
import tapis_osc; importlib.reload(tapis_osc)
from editor_toolset.toolsets.blueprint import ContainerType
A = '/Game/Toscana/Audio'
bp = get_bp('BP_Camminata', unreal.Pawn)
SOTTOFONDO = [('Vento', 'S_vento', 0.55), ('Allodole', 'S_allodole', 0.45), ('Cornacchie', 'S_cornacchie', 0.35)]
for nome, snd, vol in SOTTOFONDO:
    c = add_comp(bp, unreal.AudioComponent, 'Audio' + nome)
    c.set_editor_property('sound', unreal.load_asset(f'{A}/{snd}'))
    c.set_editor_property('auto_activate', False)
    c.set_editor_property('volume_multiplier', vol)
for n in ['VolumeGenerale', 'VolumeSottofondo', 'VolumePassi', 'FasePasso', 'RitardoPassi']:
    ensure_var(bp, n, 'float')
for n in ['PassoManny', 'PassoQuinn', 'PassoIo']:
    ensure_var(bp, n, 'int')
ENUM = unreal.load_asset('/Game/Toscana/Blueprint/E_AspettoCompagni')   # creato da 25_enum_aspetto.py
for n in ['Umani', 'Pellegrini']:
    ensure_var(bp, n, 'bool')
    unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, n, False)
if 'AspettoCompagni' not in [str(v) for v in unreal.BlueprintEditorLibrary.list_member_variable_names(bp)]:
    t = unreal.BlueprintEditorLibrary.get_basic_type_by_name('byte')
    t.import_text(t.export_text().replace('PinSubCategoryObject=None', f'PinSubCategoryObject="{ENUM.get_path_name()}"'))
    unreal.BlueprintEditorLibrary.add_member_variable(bp, 'AspettoCompagni', t)
# campane a intervalli casuali (solo il campanile più vicino) e uccelli radi e più bassi
for n in ['IntervalloCampaneMin', 'IntervalloCampaneMax', 'VolumeCampane', 'VolumeUccelli',
          'ProssimaCampana', 'FineCampana', 'ProssimoUccello', 'FineUccello']:
    ensure_var(bp, n, 'float')
for n in ['VolAllodole', 'VolCornacchie', 'VolCampana', 'TgtAllodole', 'TgtCornacchie', 'TgtCampana']:
    ensure_var(bp, n, 'float')
for n in ['CampanaSuona', 'UccelliAttivi', 'CampanaValida']:
    ensure_var(bp, n, 'bool')
ensure_var(bp, 'CampanaAttiva', None, obj_class=unreal.AudioComponent)
for m in ['Manny', 'Quinn']:   # bastone: punto del puntale (a terra o in volo), punto di stacco, stato
    ensure_var(bp, 'Punta' + m, 'Vector'); ensure_var(bp, 'Stacco' + m, 'Vector'); ensure_var(bp, 'Piantato' + m, 'bool')
for n in ['CorpoManny', 'CorpoQuinn']:
    ensure_var(bp, n, None, obj_class=unreal.SkeletalMeshComponent)
MH = '/Game/Toscana/MetaHumans/Unpacked'
ANIM_MH = '"/Game/Toscana/MetaHumans/Retarget/A_Camminata_MH_Bastone.A_Camminata_MH_Bastone"'   # vedi 21_bastone_presa.py
for comp, mani, chi in [('UmanoManny', 'Manny', 'MH_Mateo'), ('UmanoQuinn', 'Quinn', 'MH_Vivian')]:
    m = add_comp(bp, unreal.SkeletalMeshComponent, mani)   # esiste già: serve per l'opzione di tick
    m.set_editor_property('visibility_based_anim_tick_option', unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    c = add_comp(bp, unreal.ChildActorComponent, comp, mani)
    c.set_editor_property('child_actor_class', unreal.load_asset(f'{MH}/{chi}/BP_{chi}').generated_class())
# Pellegrini della Francigena: zaino su spine_05, cappello su head, bastone nella mano destra (hand_r).
# Le trasformazioni relative all'osso si calcolano dalla posa di A_Camminata_MH a t=0 (braccio a metà oscillazione),
# partendo da dove si vuole l'oggetto nello spazio del corpo (avanti = +Y, su = +Z): il bastone segue così
# l'oscillazione della mano. La rotazione del bastone si ricalcola a ogni Tick (vedi 'bastone' più sotto): resta quasi
# verticale e si inclina di poco verso dove va la mano, invece di ruotare con il polso.
P = '/Game/Toscana/MetaHumans/Pellegrino'
ML = unreal.MathLibrary; AP = unreal.AnimPoseExtensions; WS = unreal.AnimPoseSpaces.WORLD
_posa = AP.get_anim_pose_at_time(unreal.load_asset(ANIM_MH.strip('"').split('.')[0]), 0.0, unreal.AnimPoseEvaluationOptions())
def osso(n): return AP.get_bone_pose(_posa, n, WS)
def rel(nome_osso, pos, z, y=None):
    """pos, z, y nello spazio del corpo -> trasformazione relativa all'osso"""
    b = osso(nome_osso); q = b.rotation
    lz = q.unrotate_vector(unreal.Vector(*z)); ly = q.unrotate_vector(unreal.Vector(*y)) if y else None
    r = ML.make_rot_from_zy(lz, ly) if ly else ML.make_rot_from_z(lz)
    return unreal.Transform(q.unrotate_vector(pos - b.translation), r, unreal.Vector(1, 1, 1))
_sp, _hd, _mano, _dito = osso('spine_05').translation, osso('head').translation, osso('hand_r').translation, osso('middle_01_r').translation
_su = unreal.Vector(0, 0.15, 1.0); _su.normalize()
_pugno = _mano + (_dito - _mano) * 0.55
ACCESSORI = {  # nome: (mesh, osso, trasformazione relativa all'osso)
    'Zaino': ('SM_Zaino/StaticMeshes/SM_Zaino', 'spine_05', rel('spine_05', _sp + unreal.Vector(0, -7.5, -6.0), (0, 0, 1), (0, 1, 0))),
    'Cappello': ('SM_Cappello/StaticMeshes/SM_Cappello', 'head', rel('head', _hd + unreal.Vector(0, 0.5, 13.5), (0, 0.1, 1), (0, 1, 0))),
    'Bastone': ('SM_Bastone/StaticMeshes/SM_Bastone', 'hand_r', rel('hand_r', _pugno, _su.to_tuple())),
}
for k, (_, o, t) in ACCESSORI.items(): print('ACC', k, o, [round(v, 1) for v in t.translation.to_tuple()], t.rotation.rotator())
for comp in ['UmanoManny', 'UmanoQuinn']:
    for nome, (mesh, osso, t) in ACCESSORI.items():
        c = add_comp(bp, unreal.StaticMeshComponent, nome + comp[5:], comp)
        c.set_editor_property('static_mesh', unreal.load_asset(f'{P}/{mesh}'))
        c.set_editor_property('relative_location', t.translation)
        c.set_editor_property('relative_rotation', t.rotation.rotator())
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        c.set_editor_property('generate_overlap_events', False)
# dati del tapis a schermo: testo agganciato alla camera (campo visivo 80°: a 1 m la mezza larghezza è ~84 cm)
# Materiale M_TestoHUD: non illuminato, traslucido, senza test di profondità né nebbia, luminosità alzata
# (l'esposizione automatica scurisce il testo bianco nelle scene chiare); il font predefinito è a campo di distanza.
MEL = unreal.MaterialEditingLibrary
_font = unreal.load_asset('/Engine/EngineFonts/RobotoDistanceField')
_mp = '/Game/Toscana/Blueprint/M_TestoHUD'
if EAL.does_asset_exist(_mp):
    mt = unreal.load_asset(_mp); MEL.delete_all_material_expressions(mt)
else:
    mt = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_TestoHUD', '/Game/Toscana/Blueprint', unreal.Material, unreal.MaterialFactoryNew())
mt.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
mt.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
mt.set_editor_property('two_sided', True)
mt.set_editor_property('disable_depth_test', True)
mt.set_editor_property('use_translucency_vertex_fog', False)
_fs = MEL.create_material_expression(mt, unreal.MaterialExpressionFontSampleParameter, -600, 0)
_fs.set_editor_property('parameter_name', 'Font'); _fs.set_editor_property('font', _font); _fs.set_editor_property('font_texture_page', 0)
_vc = MEL.create_material_expression(mt, unreal.MaterialExpressionVertexColor, -600, -200)
_lum = MEL.create_material_expression(mt, unreal.MaterialExpressionScalarParameter, -600, -320)
_lum.set_editor_property('parameter_name', 'Luminosita'); _lum.set_editor_property('default_value', 3.0)
_mul = MEL.create_material_expression(mt, unreal.MaterialExpressionMultiply, -300, -250)
MEL.connect_material_expressions(_vc, '', _mul, 'A'); MEL.connect_material_expressions(_lum, '', _mul, 'B')
MEL.connect_material_property(_mul, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
# bordo del glifo: soglia 0,5 sul campo di distanza, larga ~1 pixel (fwidth) -> nitido a qualsiasi dimensione e risoluzione
_sm = MEL.create_material_expression(mt, unreal.MaterialExpressionCustom, -300, 50)
_sm.set_editor_property('code', 'float w = max(fwidth(D), 1e-4) * 0.7;\nreturn saturate((D - 0.5) / (2.0 * w) + 0.5);')
_sm.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1); _sm.set_editor_property('description', 'BordoNitido')
_ci = unreal.CustomInput(); _ci.set_editor_property('input_name', 'D'); _sm.set_editor_property('inputs', [_ci])
MEL.connect_material_expressions(_fs, 'A', _sm, 'D')
_op = MEL.create_material_expression(mt, unreal.MaterialExpressionMultiply, -100, 50)
MEL.connect_material_expressions(_sm, '', _op, 'A'); MEL.connect_material_expressions(_vc, 'A', _op, 'B')
MEL.connect_material_property(_op, '', unreal.MaterialProperty.MP_OPACITY)
MEL.recompile_material(mt); EAL.save_loaded_asset(mt)
# due testi: ombra scura appena dietro e spostata in basso a destra, poi il testo chiaro (leggibile su cielo e terreno)
for nome, dl, col, prio in [('DatiTapisOmbra', unreal.Vector(100.3, 0.25, -40.25), unreal.Color(r=0, g=0, b=0, a=170), 0),
                            ('DatiTapis', unreal.Vector(100.0, 0.0, -40.0), unreal.Color(r=255, g=250, b=235, a=255), 1)]:
    hud = add_comp(bp, unreal.TextRenderComponent, nome, 'Camera')
    hud.set_editor_property('relative_location', dl)
    hud.set_editor_property('relative_rotation', unreal.Rotator(0.0, 0.0, 180.0))   # roll, pitch, yaw: il testo guarda la camera
    hud.set_editor_property('world_size', 6.3)
    hud.set_editor_property('font', _font)
    hud.set_editor_property('text_material', mt)
    hud.set_editor_property('horizontal_alignment', unreal.HorizTextAligment.EHTA_CENTER)   # centrato: su iPad (4:3) i lati si tagliano
    hud.set_editor_property('vertical_alignment', unreal.VerticalTextAligment.EVRTA_TEXT_BOTTOM)
    hud.set_editor_property('text_render_color', col)
    hud.set_editor_property('translucency_sort_priority', prio)
    hud.set_editor_property('text', '')
    hud.set_editor_property('cast_shadow', False)
    hud.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    hud.set_editor_property('visible', False)
ensure_var(bp, 'MostraDati', 'bool')
ensure_var(bp, 'RitmoNaturale', 'float')
ensure_var(bp, 'RallentamentoTapis', 'float')
for n in ['TempoCammino', 'ProssimoHUD']:
    ensure_var(bp, n, 'float')
    unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, n, False)
# attenuazione dei passi dei compagni
AT_ = unreal.AssetToolsHelpers.get_asset_tools()
if not EAL.does_asset_exist(f'{A}/ATT_passi'):
    att = AT_.create_asset('ATT_passi', A, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    st = att.get_editor_property('attenuation'); st.set_editor_property('attenuation_shape_extents', unreal.Vector(250, 0, 0))
    st.set_editor_property('falloff_distance', 2500); st.set_editor_property('spatialize', True); st.set_editor_property('attenuate', True)
    att.set_editor_property('attenuation', st); EAL.save_loaded_asset(att)
if 'Passi' not in [str(v) for v in BT.list_variables(bp)]:
    BT.add_object_variable(bp, 'Passi', unreal.SoundBase.static_class(), container_type=ContainerType.ARRAY)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
for n in ['VolumeGenerale', 'VolumeSottofondo', 'VolumePassi', 'RitardoPassi', 'AspettoCompagni', 'MostraDati', 'RitmoNaturale', 'RallentamentoTapis',
          'IntervalloCampaneMin', 'IntervalloCampaneMax', 'VolumeCampane', 'VolumeUccelli']:
    unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, n, True)
cdo = unreal.get_default_object(unreal.BlueprintEditorLibrary.generated_class(bp))
cdo.set_editor_property('VolumeGenerale', 1.0)
cdo.set_editor_property('VolumeSottofondo', 1.0)
cdo.set_editor_property('VolumePassi', 0.5)
cdo.set_editor_property('MostraDati', True)
cdo.set_editor_property('RallentamentoTapis', 0.65)   # km/h al secondo allo STOP: il C80 da 5 km/h si ferma in ~7-8 s (prova del 7/12)
cdo.set_editor_property('RitmoNaturale', 1.0)   # 1 = cadenza di una persona vera; 0 = vecchio ritmo senza scivolamento dei piedi
cdo.set_editor_property('RitardoPassi', 0.0)
cdo.set_editor_property('AspettoCompagni', type(cdo.get_editor_property('AspettoCompagni')).PELLEGRINI)   # Manichini, Pellegrini (predefinito), Greci
cdo.set_editor_property('IntervalloCampaneMin', 180.0)   # secondi tra un suono di campane e il successivo
cdo.set_editor_property('IntervalloCampaneMax', 480.0)
cdo.set_editor_property('VolumeCampane', 1.0)
cdo.set_editor_property('VolumeUccelli', 0.45)           # circa -7 dB rispetto a prima
cdo.set_editor_property('Passi', [unreal.load_asset(f'{A}/S_passo_ghiaia_{i}') for i in range(1, 5)])
tapis_osc.prepara(bp, ensure_var)   # variabili e funzioni OSC del tapis (UsaTapis resta falso)

MIX = f'"{A}/SMix_Toscana.SMix_Toscana"'; CLS = f'"{A}/SC_Toscana.SC_Toscana"'
fade = ''.join(f'''
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudio{n})
     :VolumeMultiplier (* {vol} (* (Variables|Default|GetVolumeSottofondo) (Math|Random|RandomFloatinRange :Min 0.7 :Max 1.0))))
''' + (f'''
  (Audio|Components|Audio|Play :self (Variables|Default|GetAudio{n}) :StartTime (Math|Random|RandomFloatinRange :Min 0.0 :Max 40.0))''' if n == 'Vento' else f'''
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudio{n}) :VolumeMultiplier 0.01)
  (Audio|Components|Audio|Play :self (Variables|Default|GetAudio{n}) :StartTime (Math|Random|RandomFloatinRange :Min 0.0 :Max 40.0))''') for n, _, vol in SOTTOFONDO)
fade += '''
  (Variables|Default|SetProssimaCampana (+ (Utilities|Time|GetGameTimeinSeconds) (Math|Random|RandomFloatinRange :Min 20.0 :Max 60.0)))
  (Variables|Default|SetProssimoUccello (+ (Utilities|Time|GetGameTimeinSeconds) (Math|Random|RandomFloatinRange :Min 4.0 :Max 12.0)))
  (Variables|Default|SetCampanaSuona false)
  (Variables|Default|SetUccelliAttivi false)
  (Variables|Default|SetCampanaValida false)
  (Variables|Default|SetVolAllodole 0.0) (Variables|Default|SetVolCornacchie 0.0)
  (Variables|Default|SetTgtAllodole 0.0) (Variables|Default|SetTgtCornacchie 0.0)'''
# uccelli: brevi frasi (5-15 s) con pause casuali (10-40 s); campane: ogni IntervalloCampaneMin..Max secondi
# suona per 12-25 s solo il campanile (attore con tag 'Campanile') più vicino, poi sfuma
uccelli_campane = '''
  (bind t (Utilities|Time|GetGameTimeinSeconds))
  (if (Variables|Default|GetUccelliAttivi)
    (if (> t (Variables|Default|GetFineUccello))
      (Variables|Default|SetTgtAllodole 0.0)
      (Variables|Default|SetTgtCornacchie 0.0)
      (Variables|Default|SetUccelliAttivi false)
      (Variables|Default|SetProssimoUccello (+ t (Math|Random|RandomFloatinRange :Min 10.0 :Max 40.0)))))
  (if (Math|Boolean|NOTBoolean (Variables|Default|GetUccelliAttivi))
    (if (> t (Variables|Default|GetProssimoUccello))
      (Variables|Default|SetUccelliAttivi true)
      (Variables|Default|SetFineUccello (+ t (Math|Random|RandomFloatinRange :Min 5.0 :Max 15.0)))
      (if (Math|Random|RandomBoolwithWeight :Weight 0.75)
        (Variables|Default|SetTgtAllodole (Math|Random|RandomFloatinRange :Min 0.6 :Max 1.0)))
      (if (Math|Random|RandomBoolwithWeight :Weight 0.35)
        (Variables|Default|SetTgtCornacchie (Math|Random|RandomFloatinRange :Min 0.6 :Max 1.0)))))
  (Variables|Default|SetVolAllodole (Math|Interpolation|FInterpTo :Current (Variables|Default|GetVolAllodole) :Target (Variables|Default|GetTgtAllodole) :DeltaTime DeltaSeconds :InterpSpeed 0.8))
  (Variables|Default|SetVolCornacchie (Math|Interpolation|FInterpTo :Current (Variables|Default|GetVolCornacchie) :Target (Variables|Default|GetTgtCornacchie) :DeltaTime DeltaSeconds :InterpSpeed 0.8))
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudioAllodole)
    :VolumeMultiplier (* 0.45 (* (Variables|Default|GetVolumeSottofondo) (* (Variables|Default|GetVolumeUccelli) (Variables|Default|GetVolAllodole)))))
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudioCornacchie)
    :VolumeMultiplier (* 0.35 (* (Variables|Default|GetVolumeSottofondo) (* (Variables|Default|GetVolumeUccelli) (Variables|Default|GetVolCornacchie)))))
  (if (Variables|Default|GetCampanaSuona)
    (if (> t (Variables|Default|GetFineCampana))
      (Variables|Default|SetTgtCampana 0.0)
      (Variables|Default|SetCampanaSuona false)))
  (if (Variables|Default|GetCampanaValida)
    (Variables|Default|SetVolCampana (Math|Interpolation|FInterpTo :Current (Variables|Default|GetVolCampana) :Target (Variables|Default|GetTgtCampana) :DeltaTime DeltaSeconds :InterpSpeed 0.6))
    (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetCampanaAttiva)
      :VolumeMultiplier (* (Variables|Default|GetVolumeCampane) (Variables|Default|GetVolCampana))))
  (if (> t (Variables|Default|GetProssimaCampana))
    (Variables|Default|SetProssimaCampana (+ t (Math|Random|RandomFloatinRange :Min (Variables|Default|GetIntervalloCampaneMin) :Max (Variables|Default|GetIntervalloCampaneMax))))
    (bind (dc ca) (Actor|FindNearestActor :Origin (Transformation|GetActorLocation) :ActorsToCheck (Actor|GetAllActorswithTag :Tag "Campanile")))
    (bind ac (Utilities|Casting|CastToAudioComponent :Object (Actor|GetComponentbyClass :self ca :ComponentClass "/Script/Engine.AudioComponent"))
      (:then
        (Variables|Default|SetCampanaAttiva ac)
        (Variables|Default|SetCampanaValida true)
        (Variables|Default|SetCampanaSuona true)
        (Variables|Default|SetVolCampana 0.05)
        (Variables|Default|SetTgtCampana 1.0)
        (Variables|Default|SetFineCampana (+ t (Math|Random|RandomFloatinRange :Min 12.0 :Max 25.0)))
        (Class|AudioComponent|SetVolumeMultiplier :self ac :VolumeMultiplier 0.05)
        (Audio|Components|Audio|Play :self ac :StartTime (Math|Random|RandomFloatinRange :Min 0.0 :Max 120.0)))))'''
g = BT.get_graph(bp, 'EventGraph')
def attacchi(m):
    return ''.join(f'''
        (Transformation|AttachComponentToComponent :self (Variables|Default|Get{n}{m}) :Parent (Variables|Default|GetCorpo{m}) :SocketName "{osso}" :LocationRule "KeepRelative" :RotationRule "KeepRelative" :ScaleRule "KeepRelative" :bWeldSimulatedBodies false)''' for n, (_, osso, _) in ACCESSORI.items())
ANIM_LIBERA = '"/Game/Toscana/MetaHumans/Retarget/A_Camminata_MH.A_Camminata_MH"'   # senza bastone (Greci)
GRECO = {'Manny': '"/Game/Toscana/MetaHumans/Greci/Unpacked/MH_Mateo_Greco/BP_MH_Mateo_Greco.BP_MH_Mateo_Greco_C"',
         'Quinn': '"/Game/Toscana/MetaHumans/Greci/Unpacked/MH_Vivian_Greco/BP_MH_Vivian_Greco.BP_MH_Vivian_Greco_C"'}
def nascondi_accessori(m):
    return ''.join(f'''
      (Rendering|SetVisibility :self (Variables|Default|Get{n}{m}) :bNewVisibility false :bPropagateToChildren false)''' for n in ACCESSORI)
def blocco_umani(m, seguito=''):
    # i rami del cast non riprendono dopo il blocco: il resto (seguito) va ripetuto in entrambi i rami.
    # Greci: il ChildActor cambia classe (il vecchio attore viene distrutto e ne nasce uno nuovo, già agganciato).
    return f'''
  (if (Variables|Default|GetUmani)
    (if (Math|Boolean|NOTBoolean (Variables|Default|GetPellegrini))
      (ChildActorComponent|SetChildActorClass :self (Variables|Default|GetUmano{m}) :InClass {GRECO[m]}){nascondi_accessori(m)})
    (Rendering|SetVisibility :self (Variables|Default|Get{m}) :bNewVisibility false :bPropagateToChildren false)
    (bind c{m} (Utilities|Casting|CastToSkeletalMeshComponent :Object (Actor|FindComponentbyTag :self (Class|ChildActorComponent|GetChildActor :self (Variables|Default|GetUmano{m})) :ComponentClass "/Script/Engine.SkeletalMeshComponent" :Tag "Corpo"))
      (:then
        (Variables|Default|SetCorpo{m} c{m})
        (if (Variables|Default|GetPellegrini)
          (Components|Animation|PlayAnimation :self c{m} :NewAnimToPlay {ANIM_MH} :bLooping true){attacchi(m)}
          (else
            (Components|Animation|PlayAnimation :self c{m} :NewAnimToPlay {ANIM_LIBERA} :bLooping true)))
        (Components|Animation|SetPlayRate :self c{m} :Rate 0.0){seguito})
      (:CastFailed
        (Development|PrintString "BP_Camminata: corpo MetaHuman {m} non trovato"){seguito})))'''
umani = ''.join(f'''
  (if (Math|Boolean|NOTBoolean (Variables|Default|GetUmani))
    (Rendering|SetVisibility :self (Variables|Default|GetUmano{m}) :bNewVisibility false :bPropagateToChildren true))''' for m in ['Manny', 'Quinn'])
umani += blocco_umani('Manny', blocco_umani('Quinn'))
sync = ''.join(f'''
  (if (Variables|Default|GetUmani)
    (Components|Animation|SetPosition :self (Variables|Default|GetCorpo{m}) :InPos (Components|Animation|GetPosition :self (Variables|Default|Get{m})) :bFireNotifies false))''' for m in ['Manny', 'Quinn'])
# Bastone da pellegrino: il puntale si pianta a terra davanti e a destra quando appoggia il piede sinistro
# (fase 0 = t 0,45 s + k*0,75 s di A_Camminata), resta fermo mentre il corpo avanza (fase < 0,30), poi si
# stacca e torna avanti con un piccolo arco; il bastone va dal puntale al palmo (osso middle_metacarpal_r),
# quindi non attraversa mai il terreno e passa nella mano chiusa a pugno.
bastone = ''.join(f'''
  (if (Variables|Default|GetPellegrini)
    (bind f{m} (Math|Float|%(Float) (+ (Components|Animation|GetPosition :self (Variables|Default|Get{m})) 0.30) 0.75))
    (bind fw{m} (Transformation|GetRightVector :self (Variables|Default|GetCorpo{m})))
    (bind tg{m} (+ (Transformation|GetWorldLocation :self (Variables|Default|GetCorpo{m}))
      (+ (* fw{m} 60.0) (* (Transformation|GetForwardVector :self (Variables|Default|GetCorpo{m})) -26.0))))
    (if (< f{m} 0.30)
      (if (Math|Boolean|NOTBoolean (Variables|Default|GetPiantato{m}))
        (Variables|Default|SetPunta{m} tg{m})
        (Variables|Default|SetPiantato{m} true))
      (else
        (if (Variables|Default|GetPiantato{m})
          (Variables|Default|SetStacco{m} (Variables|Default|GetPunta{m}))
          (Variables|Default|SetPiantato{m} false))
        (bind s{m} (/ (- f{m} 0.30) 0.45))
        (Variables|Default|SetPunta{m} (+ (Math|Vector|Lerp(Vector) :A (Variables|Default|GetStacco{m}) :B tg{m} :Alpha s{m})
          (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z (* 40.0 (* s{m} (- 1.0 s{m}))))))))
    (bind pu{m} (Variables|Default|GetPunta{m}))
    (bind dir{m} (Math|Vector|Normalize (- (Transformation|GetSocketLocation :self (Variables|Default|GetCorpo{m}) :InSocketName "middle_metacarpal_r") pu{m})))
    (Transformation|SetWorldLocationAndRotation :self (Variables|Default|GetBastone{m})
      :NewLocation (+ pu{m} (* dir{m} 72.0))
      :NewRotation (Math|Rotator|MakeRotfromZX :Z dir{m} :X fw{m})
      :bSweep false :bTeleport true))''' for m in ['Manny', 'Quinn'])
BPC = '"/Game/Toscana/Blueprint/BP_PercorsoToscana.BP_PercorsoToscana_C"'
def _cat(*xs):   # concatenazione di stringhe con Append annidati
    return xs[0] if len(xs) == 1 else f'(Utilities|String|Append :A {xs[0]} :B {_cat(*xs[1:])})'
def _num(x, dec, intmin=1):
    return (f'(Utilities|String|ToString(Text) (Utilities|Text|ToText(Float) :Value {x} :bUseGrouping false '
            f':MinimumIntegralDigits {intmin} :MinimumFractionalDigits {dec} :MaximumFractionalDigits {dec}))')
def _int(x, intmin=1):
    return f'(Utilities|String|ToString(Text) (Utilities|Text|ToText(Integer) :Value {x} :bUseGrouping false :MinimumIntegralDigits {intmin}))'
# dati del tapis a schermo, ogni 0,5 s: "4.2 km/h   1 %   km 6.61   12:05" (tempo di cammino, conta solo sopra 0,1 km/h)
hud_testo = _cat(_num('v', 1), '"  km/h     "', _num('(Variables|Default|GetPendenzaTapis)', 0), '" %     km "',
                 _num('(/ (Variables|Default|GetDistanza) 100000.0)', 2), '"     "',
                 _int('(Math|Float|Floor (/ tc 60.0))'), '":"', _int('(Math|Float|Floor (Math|Float|%(Float) tc 60.0))', 2))
hud = f'''
  (if (> v 0.1)
    (Variables|Default|SetTempoCammino (+ (Variables|Default|GetTempoCammino) DeltaSeconds)))
  (if (Variables|Default|GetUsaTapis)
    (if (> (Utilities|Time|GetGameTimeinSeconds) (Variables|Default|GetProssimoHUD))
      (Variables|Default|SetProssimoHUD (+ (Utilities|Time|GetGameTimeinSeconds) 0.5))
      (bind tc (Variables|Default|GetTempoCammino))
      (bind tx (Utilities|Text|ToText(String) {hud_testo}))
      (Rendering|Components|TextRender|SetText :self (Variables|Default|GetDatiTapis) :Value tx)
      (Rendering|Components|TextRender|SetText :self (Variables|Default|GetDatiTapisOmbra) :Value tx)))'''
dsl = f'''
(event EventBeginPlay
  (bind asp (Math|Conversions|ToInteger(Byte) (Variables|Default|GetAspettoCompagni)))   ; Manichini 0, Pellegrini 1, Greci 2
  (Variables|Default|SetUmani (!= asp 0))
  (Variables|Default|SetPellegrini (== asp 1))
  (Variables|Default|SetTempoCammino 0.0)
  (if (Utilities|String|EqualExactly(String) :A (Game|GetPlatformName) :B "IOS")   ; sull'iPad si ascolta sempre il tapis
    (Variables|Default|SetUsaTapis true))
  (Variables|Default|SetVelocitaTapis (Variables|Default|GetSpeedKmh))
  (if (Variables|Default|GetUsaTapis)
    (CallFunction|AvviaTapis))
  (if (Variables|Default|GetUsaTapis)
    (if (Variables|Default|GetMostraDati)
      (Rendering|SetVisibility :self (Variables|Default|GetDatiTapis) :bNewVisibility true :bPropagateToChildren false)
      (Rendering|SetVisibility :self (Variables|Default|GetDatiTapisOmbra) :bNewVisibility true :bPropagateToChildren false)))
  (Audio|SetSoundMixClassOverride :InSoundMixModifier {MIX} :InSoundClass {CLS} :Volume (Variables|Default|GetVolumeGenerale) :Pitch 1.0 :FadeInTime 0.0 :bApplyToChildren true)
  (Audio|PushSoundMixModifier :InSoundMixModifier {MIX}){fade}
  (Components|Animation|SetPosition :self (Variables|Default|GetQuinn) :InPos 0.375 :bFireNotifies false)
  (bind a (Actor|GetActorOfClass :ActorClass {BPC}))
  (bind c (Actor|GetComponentbyClass :self a :ComponentClass "/Script/Engine.SplineComponent"))
  (bind sp (Utilities|Casting|CastToSplineComponent :Object c)
    (:then
      (Variables|Default|SetPercorso sp)
      (Variables|Default|SetLunghezza (Spline|GetSplineLength :self sp))
      (Variables|Default|SetDistanza (* (Variables|Default|GetKmPartenza) 100000.0)){umani})
    (:CastFailed
      (Development|PrintString "BP_Camminata: percorso non trovato"))))

(event EventTick (DeltaSeconds)
  (if (Variables|Default|GetUsaTapis)   ; velocità del tapis con rallentamento graduale (e salita un po' smussata)
    (bind vt (Variables|Default|GetVelocitaTapis))
    (bind vc (Variables|Default|GetSpeedKmh))
    (bind giu (- vc (* (Variables|Default|GetRallentamentoTapis) DeltaSeconds)))
    (bind su (+ vc (* 4.0 DeltaSeconds)))
    (Variables|Default|SetSpeedKmh (select (< vt vc) (select (> giu vt) giu vt) (select (< su vt) su vt))))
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
  (bind r (Math|Float|Lerp :A (/ v 10.8) :B (/ (+ (* 58.0 (Math|Float|Clamp(Float) :Value v :Min 0.0 :Max 1.0)) (* 11.5 v)) 160.0)
    :Alpha (Variables|Default|GetRitmoNaturale))){hud}
  (Components|Animation|SetPlayRate :self (Variables|Default|GetManny) :Rate r)
  (Components|Animation|SetPlayRate :self (Variables|Default|GetQuinn) :Rate r){sync}{bastone}
  (Variables|Default|SetFasePasso (Math|Float|%(Float) (+ (Variables|Default|GetFasePasso) (* DeltaSeconds r)) 1.5))
  (bind iManny (Math|Float|Floor (/ (Math|Float|%(Float) (+ (Components|Animation|GetPosition :self (Variables|Default|GetManny)) (- 2.77 (Variables|Default|GetRitardoPassi))) 1.5) 0.375)))
  (if (!= iManny (Variables|Default|GetPassoManny))
    (Variables|Default|SetPassoManny iManny)
    (Audio|PlaySoundatLocation :Sound (Utilities|Array|Get(acopy) (Variables|Default|GetPassi) (Math|Random|RandomIntegerinRange :Min 0 :Max 3)) :Location (Transformation|GetWorldLocation :self (Variables|Default|GetManny))
      :VolumeMultiplier (* (Variables|Default|GetVolumePassi) (Math|Random|RandomFloatinRange :Min 0.8 :Max 1.0))
      :PitchMultiplier (Math|Random|RandomFloatinRange :Min 0.92 :Max 1.1) :AttenuationSettings "/Game/Toscana/Audio/ATT_passi.ATT_passi"))
  (bind iQuinn (Math|Float|Floor (/ (Math|Float|%(Float) (+ (Components|Animation|GetPosition :self (Variables|Default|GetQuinn)) (- 2.77 (Variables|Default|GetRitardoPassi))) 1.5) 0.375)))
  (if (!= iQuinn (Variables|Default|GetPassoQuinn))
    (Variables|Default|SetPassoQuinn iQuinn)
    (Audio|PlaySoundatLocation :Sound (Utilities|Array|Get(acopy) (Variables|Default|GetPassi) (Math|Random|RandomIntegerinRange :Min 0 :Max 3)) :Location (Transformation|GetWorldLocation :self (Variables|Default|GetQuinn))
      :VolumeMultiplier (* (Variables|Default|GetVolumePassi) (Math|Random|RandomFloatinRange :Min 0.8 :Max 1.0))
      :PitchMultiplier (Math|Random|RandomFloatinRange :Min 0.92 :Max 1.1) :AttenuationSettings "/Game/Toscana/Audio/ATT_passi.ATT_passi"))
  (bind iIo (Math|Float|Floor (/ (Math|Float|%(Float) (+ (Components|Animation|GetPosition :self (Variables|Default|GetManny)) (- 2.77 (Variables|Default|GetRitardoPassi))) 1.5) 0.375)))
  (if (!= iIo (Variables|Default|GetPassoIo))
    (Variables|Default|SetPassoIo iIo)
    (Audio|PlaySound2D :Sound (Utilities|Array|Get(acopy) (Variables|Default|GetPassi) (Math|Random|RandomIntegerinRange :Min 0 :Max 3))
      :VolumeMultiplier (* (* (Variables|Default|GetVolumePassi) 0.7) (Math|Random|RandomFloatinRange :Min 0.75 :Max 1.0))
      :PitchMultiplier (Math|Random|RandomFloatinRange :Min 0.9 :Max 1.12))){uccelli_campane})
'''
# write_graph_dsl sostituisce gli eventi ma lascia nel grafo i nodi puri delle versioni precedenti:
# si svuota il grafo prima di riscriverlo (contiene solo BeginPlay e Tick, generati qui sotto)
_vecchi = BT.find_nodes(g)
for _n in _vecchi: BT.delete_node(_n)
print('nodi rimossi', len(_vecchi))
print("WR", BT.write_graph_dsl(g, dsl))
tapis_osc.collega(bp)   # Assign OnOscMessageReceived dopo AvviaTapis (il DSL non sa creare i nodi delegate)
print('nodi ora', len(BT.find_nodes(g)))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
if 'ViaggiatoriUmani' in [str(v) for v in unreal.BlueprintEditorLibrary.list_member_variable_names(bp)]:
    print('RM ViaggiatoriUmani', BT.remove_variable(bp, 'ViaggiatoriUmani'))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
EAL.save_loaded_asset(bp)
# (niente read_graph_dsl qui: sul grafo intero blocca l'editor per circa un minuto)
