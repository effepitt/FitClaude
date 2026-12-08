"""Meteo dinamico, fase 2 (vetrina meteo), generato da 28_meteo_fase1.py + estensioni: rigenera BP_CieloToscano.
Novità rispetto alla fase 1:
- parametri in più: Pio (pioggia), Nev (neve), Lam (temporale: lampi e tuoni), Bag (terreno bagnato), Cal (solleone);
- preset 7..14 = fenomeni della vetrina: Solleone, Velato, Nuvoloso, Nebbia in valle, Pioggia leggera, Temporale,
  Dopo la pioggia, Neve;
- gesti sull'iPad (al sollevarsi delle dita): due dita = fenomeno successivo (Solleone ... Neve, transizione di 6 s e nome in basso), tre dita = momento del giorno successivo (alba, mezzogiorno, crepuscolo, notte), quattro dita = vetrina automatica;
- ModalitaVetrina (nei Details di RegistaMeteo, spenta nel livello salvato; sull'iPad si accende/spegne toccando
  lo schermo con quattro dita): 15 s per fenomeno, transizioni di 5 s,
  ciclo continuo; 3 s prima di ogni fenomeno la scritta in basso «Tra poco: …» (stile del cartello del tapis);
- pioggia e neve: cilindri traslucidi attorno alla camera (M_Precipitazione, 30a), lampi (cielo e nuvole che si
  illuminano) con tuono ritardato, suoni: cicale, pioggia, temporale, gocce, campane ovattate nella nebbia;
  neve e brutto tempo abbassano uccelli e animali, che tornano dopo la pioggia.
- suoni legati al fenomeno ATTIVO (preset di arrivo, non ai valori in transizione): cicale solo col solleone, fruscio
  di pioggia solo con la pioggia, temporale e tuoni solo col temporale, gocce solo dopo la pioggia; a ogni cambio
  sfumano in ~1,5 s (AggiornaAudio, FInterpTo), quindi niente avanzi del fenomeno precedente;
- campane: solo pochi rintocchi (8 s) nella nebbia, poi sfumano; quelle dei campanili (BP_Camminata) sono più basse
  e ovattate (passa-basso) con nebbia, pioggia e neve;
- neve al suolo: CopNeve sale mentre nevica e si scioglie dopo (in vetrina bianco entro i 15 s della neve e
  sciolto nella fase dopo; nel meteo normale in qualche minuto), in MPC_Meteo.CoperturaNeve (materiali da 32);
- seconda nebbia (di valle) densa fino a 8 m sotto il camminatore e sempre più fitta scendendo: la «Nebbia in valle» si vede anche da vicino.
Da eseguire dopo 30a_meteo_vetrina_asset.py, 31_alberi_vento.py e 32_neve_suolo.py.

--- descrizione della fase 1 ---
Meteo dinamico, fase 1 (cielo, nuvole, luce, nebbia): regista del meteo dentro BP_CieloToscano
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
# solo i parametri mancanti: quelli esistenti tengono il loro Id (i materiali li cercano per Id, ricrearli li rompe)
mpc = unreal.load_asset(f'{D}/MPC_Meteo'); sp = list(mpc.get_editor_property('scalar_parameters'))
have_p = [str(p.get_editor_property('parameter_name')) for p in sp]
for k in ['CoperturaNuvole', 'NuvoleScure', 'Nebbia', 'NebbiaValle', 'Vento', 'Banchi', 'Pioggia', 'Neve', 'Bagnato', 'Lampo', 'Caldo', 'CoperturaNeve', 'Notte']:
    if k in have_p: continue
    p = unreal.CollectionScalarParameter(); p.set_editor_property('parameter_name', k); p.set_editor_property('default_value', 0.0); sp.append(p)
vps = list(mpc.get_editor_property('vector_parameters'))
if 'ColoreBanchi' not in [str(v.get_editor_property('parameter_name')) for v in vps]:
    vp = unreal.CollectionVectorParameter(); vp.set_editor_property('parameter_name', 'ColoreBanchi'); vp.set_editor_property('default_value', LC(0.7, 0.72, 0.75, 1)); vps.append(vp)
if len(sp) != len(have_p) or len(vps) != len(mpc.get_editor_property('vector_parameters')):
    mpc.set_editor_property('scalar_parameters', sp); mpc.set_editor_property('vector_parameters', vps); EAL.save_loaded_asset(mpc)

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
# Momenti del giorno (Variante / tocco con tre dita): 0 Alba, 1 Mezzogiorno, 2 Crepuscolo, 3 Notte.
# Il sole sta a est (+X) all'alba, a sud (+Y) a mezzogiorno, a ovest (-X) al crepuscolo; di notte la luce direzionale
# è la luna (34_notte: cielo stellato, luna in MPC_Cielo.SoleDir). NotOra: quanto è notte (stelle, luna, lucine dei
# bastoni, grilli); al crepuscolo un po' (lucine tenui, prime stelle). CieloColore tinge la luce del cielo.
ORE = ['Alba', 'Mezzogiorno', 'Crepuscolo', 'Notte']
BASE = {
    'SolePitch': [-6.0, -58.0, -5.0, -40.0], 'SoleYaw': [-175.0, -90.0, 10.0, -120.0], 'SoleInt': [6.0, 8.5, 8.0, 7.0],
    'CieloInt': [1.2, 1.4, 1.3, 1.4], 'NebbiaDens': [0.003, 0.0022, 0.0032, 0.0026], 'Nitidezza': [4.0, 5.5, 4.0, 5.5], 'OmbraSuolo': [0.2, 0.42, 0.2, 0.42],
    'NotOra': [0.08, 0.0, 0.18, 1.0], 'CieloLum': [3.0, 1.0, 2.6, 1.0],   # CieloLum: luminosità dell'atmosfera (sole basso: cielo meno scuro)
    'SoleColore': [LC(1.0, 0.72, 0.5, 1), LC(1.0, 0.96, 0.9, 1), LC(1.0, 0.62, 0.38, 1), LC(1.0, 0.93, 0.84, 1)],
    'NebbiaColore': [LC(0.86, 0.7, 0.62, 1), LC(0.62, 0.7, 0.82, 1), LC(0.8, 0.52, 0.42, 1), LC(0.7, 0.72, 0.78, 1)],
    'LuceNubi': [LC(1.0, 0.72, 0.58, 1), LC(1.0, 1.0, 1.0, 1), LC(1.0, 0.48, 0.28, 1), LC(1.0, 0.97, 0.92, 1)],
    'OmbraNubi': [LC(0.45, 0.4, 0.5, 1), LC(0.6, 0.66, 0.76, 1), LC(0.3, 0.24, 0.32, 1), LC(0.5, 0.55, 0.64, 1)],
    'CieloColore': [LC(1.0, 0.86, 0.82, 1), LC(1.0, 1.0, 1.0, 1), LC(1.0, 0.8, 0.68, 1), LC(1.0, 1.0, 1.0, 1)],
}
#           Sereno Velato Nuvoloso Coperto PreTemp NebbiaMatt NebbiaFitta | vetrina: Solleone Velato Nuvoloso NebbiaValle Pioggia Temporale DopoPioggia Neve
PRESET = {'PCop':  [0.12, 0.38, 0.56, 0.92, 1.0, 0.3, 0.75,   0.04, 0.4, 0.62, 0.3, 0.92, 1.0, 0.42, 0.97],
          'PScu':  [0.0, 0.05, 0.15, 0.45, 0.9, 0.1, 0.2,     0.0, 0.05, 0.2, 0.1, 0.5, 0.95, 0.08, 0.3],
          'PNeb':  [0.0, 0.1, 0.05, 0.25, 0.15, 0.15, 1.0,    0.0, 0.1, 0.05, 0.3, 0.3, 0.25, 0.08, 0.5],
          'PNebV': [0.0, 0.25, 0.0, 0.1, 0.0, 1.0, 0.6,       0.0, 0.15, 0.0, 1.0, 0.1, 0.0, 0.35, 0.2],
          'PVen':  [0.25, 0.3, 0.45, 0.5, 0.95, 0.05, 0.1,    0.08, 0.3, 0.85, 0.05, 0.4, 1.0, 0.2, 0.08],
          'PPio':  [0.0] * 7 + [0.0, 0.0, 0.0, 0.0, 0.65, 1.0, 0.0, 0.0],
          'PNev':  [0.0] * 7 + [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0],
          'PLam':  [0.0] * 7 + [0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0],
          'PBag':  [0.0] * 7 + [0.0, 0.0, 0.0, 0.0, 0.7, 1.0, 0.85, 0.0],
          'PCal':  [0.0] * 7 + [1.0, 0.15, 0.0, 0.0, 0.0, 0.0, 0.1, 0.0]}
NOMI = ['Sereno', 'Velato', 'Nuvoloso', 'Coperto', 'PreTemporale', 'NebbiaMattino', 'NebbiaFitta',
        'Solleone', 'Velato', 'Nuvoloso', 'Nebbia in valle', 'Pioggia leggera', 'Temporale', 'Dopo la pioggia', 'Neve']
# fenomeni aggiunti dopo: Nebbia fitta (11) e Notte stellata (16, parametro Not: luna, stelle, lucine dei bastoni)
NUOVI = {11: dict(PCop=0.8, PScu=0.15, PNeb=1.0, PNebV=0.6, PVen=0.05),
         16: dict(PCop=0.06, PNeb=0.04, PNebV=0.35, PVen=0.12, PNot=1.0)}
PRESET['PNot'] = [0.0] * len(NOMI)
for i in sorted(NUOVI):
    for kk in PRESET: PRESET[kk].insert(i, NUOVI[i].get(kk, 0.0))
NOMI.insert(11, 'Nebbia fitta'); NOMI.append('Notte stellata')
NV = len(NOMI) - 8   # fenomeni della vetrina (dal preset 7 in poi; la Notte stellata, ultimo, no: è un'ora del giorno)
PAR = ['Cop', 'Scu', 'Neb', 'NebV', 'Ven', 'Pio', 'Nev', 'Lam', 'Bag', 'Cal', 'Not']
NP = len(NOMI) - 1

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
for k in [f'{pre}{p}' for pre in ['Ora', 'Da', 'A'] for p in PAR] + ['T0', 'ProssimoCambio', 'AccAudio', 'VolUccelliBase',
                                                                   'VolCampaneBase', 'FineCampane', 'VCic', 'VPio', 'VTem', 'VGoc', 'VTuo', 'VCam', 'CopNeve']:
    if k not in have: BT.add_variable(bp, k, 'float')
for k, cls in [('CompSole', unreal.DirectionalLightComponent), ('CompCielo', unreal.SkyLightComponent),
               ('CompNebbia', unreal.ExponentialHeightFogComponent), ('CompAtmosfera', unreal.SkyAtmosphereComponent)]:
    if k not in have: BT.add_object_variable(bp, k, cls.static_class())
for k in ['Deriva', 'Lampo', 'TLampo', 'ProssimoLampo', 'TTuono', 'DurataCorrente', 'VetrinaT0']:
    if k not in have: BT.add_variable(bp, k, 'float')
if 'NumBanchi' not in have: BT.add_variable(bp, 'NumBanchi', 'int')
for k in ['TerrenoPassi', 'DiagN']:
    if k not in have: BT.add_variable(bp, k, 'int')
if 'DiagT' not in have: BT.add_variable(bp, 'DiagT', 'float')
for k in ['PassiNormali', 'PassiBagnati', 'PassiNeve']:
    if k not in have: BT.add_object_variable(bp, k, unreal.SoundBase.static_class(), container_type=ContainerType.ARRAY)
for k in ['VetrinaFase', 'MaxDita']:
    if k not in have: BT.add_variable(bp, k, 'int')
for k in ['TuonoInArrivo', 'Tocco2', 'Tocco3', 'Tocco4']:
    if k not in have: BT.add_variable(bp, k, 'bool')
if 'ModalitaVetrina' not in have: BT.add_variable(bp, 'ModalitaVetrina', 'bool')
if 'ModalitaNotte' not in have: BT.add_variable(bp, 'ModalitaNotte', 'bool')
for k in ['OraDa', 'OraA', 'ImprontaK', 'PassoImpr']:
    if k not in have: BT.add_variable(bp, k, 'int')
for k in ['OraS', 'OraT0', 'VGri', 'MeteoT0']:
    if k not in have: BT.add_variable(bp, k, 'float')
if 'NomiOra' not in have: BT.add_variable(bp, 'NomiOra', 'string', container_type=ContainerType.ARRAY)
if 'AttoreSole' not in have: BT.add_object_variable(bp, 'AttoreSole', unreal.Actor.static_class())
# impronte sulla neve: anello di NI istanze riusate (37_ora_impronte_asset.py)
NI = 160
imp = add_comp(bp, unreal.InstancedStaticMeshComponent, 'Impronte')
imp.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Plane'))
imp.set_material(0, unreal.load_asset(f'{D}/M_Impronta'))
imp.set_editor_property('cast_shadow', False)
imp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
imp.set_editor_property('generate_overlap_events', False)
imp.set_editor_property('translucency_sort_priority', 3)
imp.set_editor_property('bounds_scale', 1.0)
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
# suoni non spaziali del meteo (volume 0 all'inizio, regolati da AggiornaAudio)
AUD = {'AudCicale': 'S_cicale', 'AudGrilli': 'S_grilli', 'AudPioggia': 'S_pioggia', 'AudTemporale': 'S_temporale', 'AudGocce': 'S_gocce',
       'AudTuono': 'S_tuono_1', 'AudTuono2': 'S_tuono_2', 'AudCampane': None}
for nome, sn in AUD.items():
    ac = add_comp(bp, unreal.AudioComponent, nome)
    ac.set_editor_property('sound', unreal.load_asset(f'/Game/Toscana/Audio/Meteo/{sn}') if sn else unreal.load_asset(f'{A}/S_campane'))
    ac.set_editor_property('auto_activate', nome not in ('AudTuono', 'AudTuono2', 'AudCampane'))
    ac.set_editor_property('volume_multiplier', 0.0 if nome not in ('AudTuono', 'AudTuono2', 'AudCampane') else 0.6)
    ac.set_editor_property('allow_spatialization', False)
    if nome == 'AudCampane':   # campane lontane e ovattate dalla nebbia
        ac.set_editor_property('enable_low_pass_filter', True); ac.set_editor_property('low_pass_filter_frequency', 700.0)
        ac.set_editor_property('volume_multiplier', 0.35)
# pioggia e neve: cilindri attorno alla camera (BasicShapes/Cylinder: raggio 50, altezza 100)
pr = add_comp(bp, unreal.SceneComponent, 'Precipitazioni')
for nome, mi, rr in [('PioggiaVicina', 'MI_Pioggia_Vicina', 350.0), ('PioggiaLontana', 'MI_Pioggia_Lontana', 900.0),
                     ('NeveVicina', 'MI_Neve_Vicina', 300.0), ('NeveLontana', 'MI_Neve_Lontana', 800.0)]:
    cmp = add_comp(bp, unreal.StaticMeshComponent, nome, 'Precipitazioni')
    cmp.set_editor_property('static_mesh', unreal.load_asset('/Engine/BasicShapes/Cylinder'))
    cmp.set_material(0, unreal.load_asset(f'{D}/{mi}'))
    cmp.set_editor_property('relative_scale3d', unreal.Vector(rr / 50.0, rr / 50.0, 28.0))
    cmp.set_editor_property('relative_location', unreal.Vector(0, 0, 0))
    cmp.set_editor_property('cast_shadow', False)
    cmp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    cmp.set_editor_property('generate_overlap_events', False)
    cmp.set_editor_property('translucency_sort_priority', 5)
    cmp.set_editor_property('bounds_scale', 4.0)
# didascalia della vetrina, stesso stile del cartello del tapis (M_TestoHUD + ombra)
_font = unreal.load_asset('/Engine/EngineFonts/RobotoDistanceField')
for nome, col_, prio in [('DidascaliaOmbra', unreal.Color(r=0, g=0, b=0, a=170), 20), ('Didascalia', unreal.Color(r=255, g=250, b=235, a=255), 21)]:
    tr = add_comp(bp, unreal.TextRenderComponent, nome)
    tr.set_editor_property('world_size', 5.2)
    tr.set_editor_property('font', _font)
    tr.set_editor_property('text_material', unreal.load_asset('/Game/Toscana/Blueprint/M_TestoHUD'))
    tr.set_editor_property('horizontal_alignment', unreal.HorizTextAligment.EHTA_CENTER)
    tr.set_editor_property('vertical_alignment', unreal.VerticalTextAligment.EVRTA_TEXT_BOTTOM)
    tr.set_editor_property('text_render_color', col_)
    tr.set_editor_property('translucency_sort_priority', prio)
    tr.set_editor_property('text', '')
    tr.set_editor_property('cast_shadow', False)
    tr.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    tr.set_editor_property('visible', False)
if 'ModalitaVetrina' not in EDIT: EDIT['ModalitaVetrina'] = 'bool'
EDIT.setdefault('ModalitaNotte', 'bool')
for k in list(EDIT) + list(BASE) + list(PRESET) + ['NomiPreset', 'NomiOra', 'OraDa', 'OraA', 'OraT0', 'CopNeve']:
    BT.set_variable_instance_editable(bp, k, True)
BEL.compile_blueprint(bp)


def funzione(nome, parametri):
    # fase 2: le firme cambiano (parametri nuovi), quindi la funzione si ricrea da zero
    esistenti = [str(f.get_editor_property('name')) for f in BT.list_functions(bp)]
    if nome in esistenti and nome != 'UserConstructionScript':
        BT.remove_function_graph(bp, nome); BEL.compile_blueprint(bp)
        esistenti.remove(nome)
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
  (bind i (Math|Integer|Clamp(Integer) (Variables|Default|GetVariante) 0 3))
  (bind sunA (Actor|GetActorOfClass :ActorClass "/Script/Engine.DirectionalLight"))
  (Variables|Default|SetAttoreSole sunA)
  (Transformation|SetActorRotation :self sunA :NewRotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch {arr("SolePitch")} :Yaw {arr("SoleYaw")}))
  (Rendering|Material|SetVectorParameterValue :Collection {MPCC} :ParameterName "SoleDir" :ParameterValue (Math|Conversions|ToLinearColor(Vector) (* (Transformation|GetActorForwardVector :self sunA) -1.0)))
  (Variables|Default|SetCompSole (Utilities|Casting|CastToDirectionalLightComponent :Object (Actor|GetComponentbyClass :self sunA :ComponentClass "/Script/Engine.DirectionalLightComponent")))
  (Variables|Default|SetCompCielo (Utilities|Casting|CastToSkyLightComponent :Object (Actor|GetComponentbyClass :self (Actor|GetActorOfClass :ActorClass "/Script/Engine.SkyLight") :ComponentClass "/Script/Engine.SkyLightComponent")))
  (Variables|Default|SetCompAtmosfera (Utilities|Casting|CastToSkyAtmosphereComponent :Object (Actor|GetComponentbyClass :self (Actor|GetActorOfClass :ActorClass "/Script/Engine.SkyAtmosphere") :ComponentClass "/Script/Engine.SkyAtmosphereComponent")))
  (Variables|Default|SetCompNebbia (Utilities|Casting|CastToExponentialHeightFogComponent :Object (Actor|GetComponentbyClass :self (Actor|GetActorOfClass :ActorClass "/Script/Engine.ExponentialHeightFog") :ComponentClass "/Script/Engine.ExponentialHeightFogComponent"))))''')

# Applica: tutti gli effetti a partire dai 5 parametri e dalla quota della camera
g = funzione('Applica', [(p, 'float') for p in PAR] + [('CamZ', 'float')])
x_ov = sat('(/ (- Cop 0.55) 0.4)')
def arr(n, i='i'):   # in Applica: valore del momento del giorno, fuso fra OraDa e OraA
    if i != 'i': return f'(Utilities|Array|Get(acopy) (Variables|Default|Get{n}) {i})'
    a, b = f'(Utilities|Array|Get(acopy) (Variables|Default|Get{n}) ia)', f'(Utilities|Array|Get(acopy) (Variables|Default|Get{n}) ib)'
    return lerpc(a, b, 'so') if n in ('SoleColore', 'NebbiaColore', 'LuceNubi', 'OmbraNubi', 'CieloColore') else lerp(a, b, 'so')
BT.write_graph_dsl(g, f'''
(fn Applica (Cop Scu Neb NebV Ven CamZ)
  (bind ia (Math|Integer|Clamp(Integer) (Variables|Default|GetOraDa) 0 3))
  (bind ib (Math|Integer|Clamp(Integer) (Variables|Default|GetOraA) 0 3))
  (bind so (Variables|Default|GetOraS))
  (bind sunA (Variables|Default|GetAttoreSole))
  (Transformation|SetActorRotation :self sunA :NewRotation (Math|Rotator|MakeRotator :Roll 0.0 :Pitch {arr("SolePitch")} :Yaw {arr("SoleYaw")}) :bTeleportPhysics true)
  (Rendering|Material|SetVectorParameterValue :Collection {MPCC} :ParameterName "SoleDir" :ParameterValue (Math|Conversions|ToLinearColor(Vector) (* (Transformation|GetActorForwardVector :self sunA) -1.0)))
  (Rendering|Components|SkyLight|SetLightColor :self (Variables|Default|GetCompCielo) :NewLightColor {arr("CieloColore")})
  (bind lum {arr("CieloLum")})
  (Rendering|SetSkyLuminanceFactor :self (Variables|Default|GetCompAtmosfera) :NewValue (Utilities|Struct|MakeLinearColor :R lum :G lum :B lum :A 1.0))
  (bind x {x_ov})
  (bind ov (* (* x x) (- 3.0 (* 2.0 x))))
  (bind dv {sat('(* NebV (Math|Float|Power :Base 2.0 :Exp (/ (* -0.67 (+ CamZ 18000.0)) 1000.0)))')})
  (bind fk {sat('(+ (* Neb 1.4) (* dv 1.5))')})
  (bind k {sat('(+ (* Cop 0.45) (* Scu 0.75))')})
  (bind lp (Variables|Default|GetLampo))
  (bind sv {lerp(300.0, 2400.0, 'Ven')}){scal(MPCM, "Pioggia", "Pio")}{scal(MPCM, "Neve", "Nev")}{scal(MPCM, "Bagnato", "Bag")}{scal(MPCM, "Lampo", "lp")}{scal(MPCM, "Caldo", "Cal")}{scal(MPCM, "Notte", "Not")}{scal(MPCM, "CoperturaNuvole", "Cop")}{scal(MPCM, "NuvoleScure", "Scu")}{scal(MPCM, "Nebbia", "Neb")}{scal(MPCM, "NebbiaValle", "NebV")}{scal(MPCM, "Vento", "Ven")}{scal(MPCM, "Banchi", "(* 0.6 " + sat("(+ (* Neb 1.5) (* dv 1.5))") + ")")}{scal(MPCC, "Copertura", "(+ Cop (* 4.0 (select (> Cop 0.8) (- Cop 0.8) 0.0)))")}{scal(MPCC, "Nitidezza", lerp(arr("Nitidezza"), 2.2, "ov"))}{scal(MPCC, "OmbraNuvole", f'(* {arr("OmbraSuolo")} (* {sat("(* (- 0.95 Cop) 3.0)")} (- 1.0 {sat("(* Neb 2.0)")})))')}{scal(MPCC, "Opacita", "(- 1.0 (* 0.9 fk))")}
  (Rendering|Material|SetVectorParameterValue :Collection {MPCC} :ParameterName "ColoreLuce" :ParameterValue {lerpc(lerpc(lerpc(arr("LuceNubi"), col(0.55, 0.57, 0.6), "k"), col(2.6, 2.6, 2.9), "lp"), col(0.09, 0.10, 0.14), "Not")})
  (Rendering|Material|SetVectorParameterValue :Collection {MPCC} :ParameterName "ColoreOmbra" :ParameterValue {lerpc(lerpc(arr("OmbraNubi"), col(0.22, 0.23, 0.26), "k"), col(0.03, 0.035, 0.05), "Not")})
  (Rendering|Material|SetVectorParameterValue :Collection {MPCC} :ParameterName "Vento" :ParameterValue (Utilities|Struct|MakeLinearColor :R (* sv 0.93) :G (* sv 0.36) :B 0.0 :A 0.0))
  (bind sole (Variables|Default|GetCompSole))
  (Rendering|Components|Light|SetIntensity :self sole :NewIntensity (* {arr("SoleInt")} (* (- 1.0 (* 0.97 ov)) (* (- 1.0 (* 0.35 Scu)) (* (- 1.0 (* 0.8 {sat("(* Neb 1.2)")})) (* (- 1.0 (* 0.7 dv)) (* (+ 1.0 (* 0.3 Cal)) {lerp(1.0, 0.14, 'Not')})))))))
  (Rendering|Components|Light|SetLightColor :self sole :NewLightColor {lerpc(lerpc(lerpc(arr("SoleColore"), col(0.82, 0.87, 1.0), "ov"), col(1.0, 0.84, 0.62), "(* 0.7 Cal)"), col(0.48, 0.6, 1.0), "Not")})
  (Rendering|Components|SkyLight|SetIntensity :self (Variables|Default|GetCompCielo) :NewIntensity (* {arr("CieloInt")} (* (+ 1.0 (* 0.25 ov)) (* (- 1.0 (* 0.4 Scu)) (* (+ 1.0 (+ (* 7.0 lp) (* 0.25 Nev))) {lerp(1.0, 0.3, 'Not')})))))
  (bind nb (Variables|Default|GetCompNebbia))
  (bind d0 {arr("NebbiaDens")})
  (Rendering|Components|ExponentialHeightFog|SetFogDensity :self nb :Value (+ d0 (* (- 0.55 d0) (Math|Float|Power :Base Neb :Exp 2.5))))
  (Rendering|Components|ExponentialHeightFog|SetFogHeightFalloff :self nb :Value {lerp(0.2, 0.03, sat("(* Neb 2.0)"))})
  (Rendering|Components|ExponentialHeightFog|SetStartDistance :self nb :Value (* 2000.0 (- 1.0 {sat("(* Neb 3.0)")})))
  (bind fc {lerpc(arr("NebbiaColore"), lerpc(col(0.6, 0.62, 0.65), col(0.36, 0.38, 0.41), "ov"), sat("(+ (* Neb 1.5) (+ (* Cop 0.3) (* NebV 0.5)))"))})
  (bind fcn {lerpc('fc', col(0.035, 0.045, 0.08), 'Not')})
  (Rendering|Components|ExponentialHeightFog|SetFogInscatteringColor :self nb :Value fcn)
  (Rendering|Material|SetVectorParameterValue :Collection {MPCM} :ParameterName "ColoreBanchi" :ParameterValue fcn)
  (Rendering|Components|ExponentialHeightFog|SetSecondFogDensity :self nb :Value (* NebV 0.25))
  (Rendering|Components|ExponentialHeightFog|SetSecondFogHeightFalloff :self nb :Value 1.2)
  (Rendering|Components|ExponentialHeightFog|SetSecondFogHeightOffset :self nb :Value (+ CamZ 20200.0)))   ; strato denso fino a 8 m sotto il camminatore (nebbia a -21000), più fitto nei fondovalle''')

def arr(n, i='i'): return f'(Utilities|Array|Get(acopy) (Variables|Default|Get{n}) {i})'

# VaiA: inizia una transizione verso il preset P
g = funzione('VaiA', [('P', 'int')])
BT.write_graph_dsl(g, '(fn VaiA (P)\n  (bind t (Utilities|Time|GetGameTimeinSeconds))' + ''.join(
    f'\n  (Variables|Default|SetDa{p} (Variables|Default|GetOra{p}))\n  (Variables|Default|SetA{p} {arr("P" + p, "P")})' for p in PAR) + '''
  (Variables|Default|SetT0 t)
  (Variables|Default|SetDurataCorrente (Variables|Default|GetDurataTransizione))
  (if (or (or (== P 5) (== P 6)) (or (== P 10) (== P 11)))   ; pochi rintocchi (8 s) da un punto a caso della registrazione, poi sfumano
    (Audio|Components|Audio|Play :self (Variables|Default|GetAudCampane) :StartTime (Math|Random|RandomFloatinRange :Min 0.0 :Max 180.0))
    (Variables|Default|SetFineCampane (+ t 8.0)))
  (if (< ''' + arr('PLam', 'P') + ''' 0.5) (Variables|Default|SetTuonoInArrivo false))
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
def fi(v, tgt): return f'(Math|Interpolation|FInterpTo :Current (Variables|Default|Get{v}) :Target {tgt} :DeltaTime 0.5 :InterpSpeed 1.2)'
bad = sat('(select (> (Variables|Default|GetOraScu) (* (- (Variables|Default|GetOraCop) 0.6) 2.5)) (Variables|Default|GetOraScu) (* (- (Variables|Default|GetOraCop) 0.6) 2.5))')
BT.write_graph_dsl(g, f'''
(fn AggiornaAudio ()
  (bind b0 (select (> {bad} (* (Variables|Default|GetOraNeb) 0.6)) {bad} (* (Variables|Default|GetOraNeb) 0.6)))
  (bind b1 (select (> b0 (Variables|Default|GetOraPio)) b0 (Variables|Default|GetOraPio)))
  (bind brutto (select (> b1 (* 0.9 (Variables|Default|GetOraNev))) b1 (* 0.9 (Variables|Default|GetOraNev))))
  (bind bn (select (> brutto (Variables|Default|GetOraNot)) brutto (Variables|Default|GetOraNot)))
  (bind bm {sat('(+ (+ (Variables|Default|GetOraNeb) (Variables|Default|GetOraNebV)) (+ (Variables|Default|GetOraPio) (Variables|Default|GetOraNev)))')})
  (bind tl (> (Variables|Default|GetALam) 0.5))
  (bind ap (Variables|Default|GetAPio))
  (bind tn (Utilities|Time|GetGameTimeinSeconds))
  (bind nott (Variables|Default|GetOraNot))
  (Variables|Default|SetVCic {fi('VCic', '(select (> (Variables|Default|GetACal) 0.5) (* 0.8 (- 1.0 ' + sat('(* nott 2.0)') + ')) 0.0)')})
  (Variables|Default|SetVGri {fi('VGri', '(* 0.45 (* ' + sat('(* (- nott 0.2) 1.5)') + ' (- 1.0 brutto)))')})
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudGrilli) :VolumeMultiplier (Variables|Default|GetVGri))
  (Variables|Default|SetVPio {fi('VPio', '(select (and (> ap 0.01) (not tl)) (* 0.9 ap) 0.0)')})
  (Variables|Default|SetVTem {fi('VTem', '(select tl 1.0 0.0)')})
  (Variables|Default|SetVTuo {fi('VTuo', '(select tl 0.9 0.0)')})
  (Variables|Default|SetVGoc {fi('VGoc', '(select (< ap 0.01) (* 0.7 (Variables|Default|GetABag)) 0.0)')})
  (Variables|Default|SetVCam {fi('VCam', '(select (< tn (Variables|Default|GetFineCampane)) (* 0.3 (- 1.0 (* 0.5 bm))) 0.0)')})
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudCicale) :VolumeMultiplier (Variables|Default|GetVCic))
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudPioggia) :VolumeMultiplier (Variables|Default|GetVPio))
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudTemporale) :VolumeMultiplier (Variables|Default|GetVTem))
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudGocce) :VolumeMultiplier (Variables|Default|GetVGoc))
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudTuono) :VolumeMultiplier (Variables|Default|GetVTuo))
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudTuono2) :VolumeMultiplier (Variables|Default|GetVTuo))
  (Class|AudioComponent|SetVolumeMultiplier :self (Variables|Default|GetAudCampane) :VolumeMultiplier (Variables|Default|GetVCam))
  (Audio|SetSoundMixClassOverride :InSoundMixModifier "{A}/SMix_Meteo.SMix_Meteo" :InSoundClass "{A}/SC_Animali.SC_Animali"
    :Volume (- 1.0 (* 0.8 bn)) :Pitch 1.0 :FadeInTime 0.5 :bApplyToChildren true)
  (bind bc (Utilities|Casting|CastToBP_Camminata :Object (Actor|GetActorOfClass :ActorClass "/Game/Toscana/Blueprint/BP_Camminata.BP_Camminata_C"))
    (:then
      (if (< (Variables|Default|GetVolUccelliBase) 0.0)
        (Variables|Default|SetVolUccelliBase (Class|BPCamminata|GetVolumeUccelli :self bc)))
      (Class|BPCamminata|SetVolumeUccelli :self bc :VolumeUccelli (* (Variables|Default|GetVolUccelliBase) (- 1.0 (* 0.85 bn))))
      (bind terr (select (> (Variables|Default|GetCopNeve) 0.3) 2 (select (> (Variables|Default|GetOraPio) 0.3) 1 0)))
      (if (!= terr (Variables|Default|GetTerrenoPassi))
        (Variables|Default|SetTerrenoPassi terr)
        (if (== terr 2)
          (Class|BPCamminata|SetPassi :self bc :Passi (Variables|Default|GetPassiNeve))
          (elif (== terr 1)
            (Class|BPCamminata|SetPassi :self bc :Passi (Variables|Default|GetPassiBagnati))
            (else
              (Class|BPCamminata|SetPassi :self bc :Passi (Variables|Default|GetPassiNormali))))))
      (bind nt (Variables|Default|GetOraNot))
      (Rendering|Components|Light|SetIntensity :self (Class|BPCamminata|GetLuceBastoneManny :self bc) :NewIntensity (* nt 10.0))
      (Rendering|Components|Light|SetIntensity :self (Class|BPCamminata|GetLuceBastoneQuinn :self bc) :NewIntensity (* nt 10.0))
      (Rendering|SetVisibility :self (Class|BPCamminata|GetGloboManny :self bc) :bNewVisibility (> nt 0.05) :bPropagateToChildren false)
      (Rendering|SetVisibility :self (Class|BPCamminata|GetGloboQuinn :self bc) :bNewVisibility (> nt 0.05) :bPropagateToChildren false)
      (if (< (Variables|Default|GetVolCampaneBase) 0.0)
        (Variables|Default|SetVolCampaneBase (Class|BPCamminata|GetVolumeCampane :self bc)))
      (Class|BPCamminata|SetVolumeCampane :self bc :VolumeCampane (* (Variables|Default|GetVolCampaneBase) (- 1.0 (* 0.6 bm))))
      (if (Class|BPCamminata|GetCampanaValida :self bc)
        (Class|AudioComponent|SetLowPassFilterFrequency :self (Class|BPCamminata|GetCampanaAttiva :self bc) :LowPassFilterFrequency {lerp(20000.0, 900.0, 'bm')}))
      (Class|AudioComponent|SetVolumeMultiplier :self (Class|BPCamminata|GetAudioVento :self bc)
        :VolumeMultiplier (* 0.55 (* (Class|BPCamminata|GetVolumeSottofondo :self bc) (* (+ 0.12 (* 1.5 (* (Variables|Default|GetOraVen) (Variables|Default|GetOraVen)))) (- 1.0 (* 0.6 (Variables|Default|GetOraNev))))))))
    (:CastFailed)))''')
# Impronte sulla neve: a ogni appoggio dei compagni (stesso calcolo dei passi di BP_Camminata, 16_audio_camminata:
# appoggi a 0,23 s + k*0,375 s del ciclo di 1,5 s; Quinn è sfasata di un passo, quindi appoggia nello stesso istante)
# un'impronta sotto il piede più basso, orientata dal collo del piede (foot) alla pianta (ball); NI istanze ad anello.
g = funzione('Impronta', [('Chi', 'int')])   # 0 Manny, 1 Quinn
def sock(n): return f'(Transformation|GetSocketLocation :self Corpo :InSocketName "{n}")'
BT.write_graph_dsl(g, f'''
(fn Impronta (Chi)
  (bind bc (Utilities|Casting|CastToBP_Camminata :Object (Actor|GetActorOfClass :ActorClass "/Game/Toscana/Blueprint/BP_Camminata.BP_Camminata_C"))
    (:then
  (bind Corpo (select (== Chi 0) (Class|BPCamminata|GetManny :self bc) (Class|BPCamminata|GetQuinn :self bc)))
  (bind bl {sock("ball_l")})
  (bind br {sock("ball_r")})
  (bind fl {sock("foot_l")})
  (bind fr {sock("foot_r")})
  (bind sx (< (.z bl) (.z br)))
  (bind bx (select sx (.x bl) (.x br)))
  (bind by (select sx (.y bl) (.y br)))
  (bind fx (select sx (.x fl) (.x fr)))
  (bind fy (select sx (.y fl) (.y fr)))
  (bind c (Math|Vector|MakeVector (* 0.5 (+ bx fx)) (* 0.5 (+ by fy)) (+ (.z (Transformation|GetWorldLocation :self Corpo)) 2.5)))
  (bind tz (+ 1.0 (Math|Float|%(Float) (Utilities|Time|GetGameTimeinSeconds) 1000.0)))
  (bind tr (Math|Transform|MakeTransform :Location c :Rotation (Math|Rotator|MakeRotfromX :X (Math|Vector|MakeVector (- bx fx) (- by fy) 0.0))
    :Scale (Math|Vector|MakeVector 0.3 0.11 tz)))
  (bind k (Variables|Default|GetImprontaK))
  (if (< (Components|InstancedStaticMesh|GetInstanceCount :self (Variables|Default|GetImpronte)) {NI})
    (Components|InstancedStaticMesh|AddInstance :self (Variables|Default|GetImpronte) :InstanceTransform tr :bWorldSpace true)
    (else
      (Components|InstancedStaticMesh|UpdateInstanceTransform :self (Variables|Default|GetImpronte) :InstanceIndex k :NewInstanceTransform tr
        :bWorldSpace true :bMarkRenderStateDirty true :bTeleport true)))
  (Variables|Default|SetImprontaK (Math|Integer|%(Integer) (+ k 1) {NI})))
    (:CastFailed)))''')
g = funzione('AggiornaImpronte', [])
BT.write_graph_dsl(g, '''
(fn AggiornaImpronte ()
  (if (> (Variables|Default|GetCopNeve) 0.25)
    (bind bc (Utilities|Casting|CastToBP_Camminata :Object (Actor|GetActorOfClass :ActorClass "/Game/Toscana/Blueprint/BP_Camminata.BP_Camminata_C"))
      (:then
        (bind mn (Class|BPCamminata|GetManny :self bc))
        (bind idx (Math|Float|Floor (/ (Math|Float|%(Float) (+ (Components|Animation|GetPosition :self mn) (- 2.77 (Class|BPCamminata|GetRitardoPassi :self bc))) 1.5) 0.375)))
        (if (!= idx (Variables|Default|GetPassoImpr))
          (Variables|Default|SetPassoImpr idx)
          (CallFunction|Impronta :Chi 0)
          (CallFunction|Impronta :Chi 1)))
      (:CastFailed))))''')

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
INIZIO = f'''
  (bind o0 (select (Variables|Default|GetModalitaNotte) 3 (Math|Integer|Clamp(Integer) (Variables|Default|GetVariante) 0 3)))
  (Variables|Default|SetOraDa o0)
  (Variables|Default|SetOraA o0)
  (Variables|Default|SetOraS 1.0)
  (Variables|Default|SetOraT0 -100.0)
  (Variables|Default|SetMeteoT0 -100.0)
  (CallFunction|ImpostaBase)
  (bind p (Math|Integer|Clamp(Integer) (select (>= (Variables|Default|GetPresetForzato) 0) (Variables|Default|GetPresetForzato) (Variables|Default|GetPresetIniziale)) 0 {NP}))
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
  (Variables|Default|SetVolCampaneBase -1.0)
  (Variables|Default|SetCopNeve 0.0)
  (Variables|Default|SetFineCampane -100.0)
  (Variables|Default|SetNumBanchi (select (Utilities|String|EqualExactly(String) :A (Game|GetPlatformName) :B "IOS") 6 12))
  (Variables|Default|SetProssimoCambio (+ (Utilities|Time|GetGameTimeinSeconds) (Math|Random|RandomFloatinRange :Min (Variables|Default|GetPermanenzaMin) :Max (Variables|Default|GetPermanenzaMax))))
  (Audio|PushSoundMixModifier :InSoundMixModifier "{A}/SMix_Meteo.SMix_Meteo")
  (Variables|Default|SetDurataCorrente (Variables|Default|GetDurataTransizione))
  (Variables|Default|SetVetrinaFase -1)
  (Variables|Default|SetProssimoLampo 0.0)
  (Variables|Default|SetTLampo -100.0)
  (Variables|Default|SetVetrinaT0 (+ (Utilities|Time|GetGameTimeinSeconds) 3.0))
  (Variables|Default|SetTerrenoPassi 0)
  (Variables|Default|SetDiagT -1.0)
  (Variables|Default|SetImprontaK 0)
  (Variables|Default|SetPassoImpr -1)
  (Components|InstancedStaticMesh|ClearInstances :self (Variables|Default|GetImpronte))
  (if (Utilities|String|Contains :SearchIn (Utilities|GetCommandLine) :Substring "diagvento")
    (Variables|Default|SetDurataTransizione 1.0)
    (Variables|Default|SetPresetForzato 4)
    (Variables|Default|SetDiagT (+ (Utilities|Time|GetGameTimeinSeconds) 15.0))
    (Variables|Default|SetDiagN 0)))

(event EventTick (DeltaSeconds)
  (bind t (Utilities|Time|GetGameTimeinSeconds))
  (bind f (Variables|Default|GetPresetForzato))
  ; gesti: si conta il massimo di dita appoggiate e si agisce quando si sollevano tutte
  ; (2 dita: fenomeno successivo, 3: momento del giorno successivo, 4: vetrina automatica sì/no)
  (bind (tx1 ty1 dito1) (Game|Player|GetInputTouchState :self (Game|GetPlayerController :PlayerIndex 0) :FingerIndex "Touch1"))
  (bind (tx ty dito2) (Game|Player|GetInputTouchState :self (Game|GetPlayerController :PlayerIndex 0) :FingerIndex "Touch2"))
  (bind (tx3 ty3 dito3) (Game|Player|GetInputTouchState :self (Game|GetPlayerController :PlayerIndex 0) :FingerIndex "Touch3"))
  (bind (tx4 ty4 dito4) (Game|Player|GetInputTouchState :self (Game|GetPlayerController :PlayerIndex 0) :FingerIndex "Touch4"))
  (bind nd (select dito4 4 (select dito3 3 (select dito2 2 (select dito1 1 0)))))
  (bind md (Variables|Default|GetMaxDita))
  (if (> nd md) (Variables|Default|SetMaxDita nd))
  (if (and (== nd 0) (> md 0))
    (Variables|Default|SetMaxDita 0)
    (if (== md 4)
      (Variables|Default|SetModalitaVetrina (not (Variables|Default|GetModalitaVetrina)))
      (Variables|Default|SetVetrinaT0 (+ t 3.0))
      (Variables|Default|SetVetrinaFase -1)
      (Variables|Default|SetPresetForzato -1)
      (if (not (Variables|Default|GetModalitaVetrina))
        (CallFunction|VaiA :P (Variables|Default|GetPresetIniziale)))
      (elif (== md 3)
        (Variables|Default|SetOraDa (Variables|Default|GetOraA))
        (Variables|Default|SetOraA (Math|Integer|%(Integer) (+ (Variables|Default|GetOraA) 1) 4))
        (Variables|Default|SetOraT0 t)
        (elif (== md 2)
          (Variables|Default|SetModalitaVetrina false)
          (Variables|Default|SetVetrinaFase (Math|Integer|%(Integer) (+ (Variables|Default|GetVetrinaFase) 1) {NV}))
          (Variables|Default|SetPresetForzato (+ 7 (Variables|Default|GetVetrinaFase)))
          (CallFunction|VaiA :P (Variables|Default|GetPresetForzato))
          (Variables|Default|SetDurataCorrente 6.0)
          (Variables|Default|SetMeteoT0 t)))))
  (if (and (> (Variables|Default|GetDiagT) 0.0) (> t (Variables|Default|GetDiagT) ))
    (Development|ExecuteConsoleCommand :Command "shot")
    (Variables|Default|SetDiagN (+ (Variables|Default|GetDiagN) 1))
    (Variables|Default|SetDiagT (select (< (Variables|Default|GetDiagN) 6) (+ t 0.7) -1.0))
    (bind bcd (Utilities|Casting|CastToBP_Camminata :Object (Actor|GetActorOfClass :ActorClass "/Game/Toscana/Blueprint/BP_Camminata.BP_Camminata_C"))
      (:then (Class|BPCamminata|SetSpeedKmh :self bcd :SpeedKmh 0.0) (Class|BPCamminata|SetUsaTapis :self bcd :UsaTapis false))
      (:CastFailed)))
  (bind vt (Variables|Default|GetModalitaVetrina))
  (if (and vt (>= t (Variables|Default|GetVetrinaT0)))
    (bind k (Math|Float|Floor (/ (+ (- t (Variables|Default|GetVetrinaT0)) 1800.0) 15.0)))
    (bind fase (Math|Integer|%(Integer) k {NV}))
    (if (!= fase (Variables|Default|GetVetrinaFase))
      (Variables|Default|SetVetrinaFase fase)
      (CallFunction|VaiA :P (+ fase 7))
      (Variables|Default|SetDurataCorrente 5.0)))
  (if (and (not vt) (and (>= f 0) (!= f (Variables|Default|GetPresetAttuale))))
    (CallFunction|VaiA :P (Math|Integer|Clamp(Integer) f 0 {NP})))
  (if (and (not vt) (and (Variables|Default|GetMeteoAutomatico) (and (< f 0) (> t (Variables|Default|GetProssimoCambio)))))
    (CallFunction|ScegliProssimo))
  (bind a {sat('(/ (- t (Variables|Default|GetT0)) (select (> (Variables|Default|GetDurataCorrente) 1.0) (Variables|Default|GetDurataCorrente) 1.0))')})
  (bind s (* (* a a) (- 3.0 (* 2.0 a)))){interp}
  (bind ao {sat('(/ (- t (Variables|Default|GetOraT0)) 8.0)')})
  (Variables|Default|SetOraS (* (* ao ao) (- 3.0 (* 2.0 ao))))
  (Variables|Default|SetOraNot {lerp(arr('NotOra', '(Variables|Default|GetOraDa)'), arr('NotOra', '(Variables|Default|GetOraA)'), '(Variables|Default|GetOraS)')})
  (bind cm (Game|GetPlayerCameraManager :PlayerIndex 0))
  (bind veloce (or vt (>= f 0)))
  (bind vneve (select (> (Variables|Default|GetOraNev) 0.5) (select veloce 0.06 0.004) (select veloce -0.3 -0.0015)))
  (Variables|Default|SetCopNeve {sat('(+ (Variables|Default|GetCopNeve) (* DeltaSeconds vneve))')}){scal(MPCM, "CoperturaNeve", "(Variables|Default|GetCopNeve)")}
  (bind cl (Camera|GetCameraLocation :self cm))
  (bind cr (Camera|GetCameraRotation :self cm))
  (bind lam (Variables|Default|GetOraLam))
  (if (and (and (> lam 0.3) (> (Variables|Default|GetALam) 0.5)) (> t (Variables|Default|GetProssimoLampo)))
    (Variables|Default|SetTLampo t)
    (Variables|Default|SetProssimoLampo (+ t (Math|Random|RandomFloatinRange :Min 3.5 :Max 8.0)))
    (Variables|Default|SetTTuono (+ t (Math|Random|RandomFloatinRange :Min 0.7 :Max 2.8)))
    (Variables|Default|SetTuonoInArrivo true))
  (bind dl (- t (Variables|Default|GetTLampo)))
  (bind e1 (Math|Float|Exp (* dl -9.0)))
  (bind e2 (select (> dl 0.2) (Math|Float|Exp (* (- dl 0.2) -12.0)) 0.0))
  (Variables|Default|SetLampo (* lam {sat('(+ e1 (* 0.8 e2))')}))
  (if (and (Variables|Default|GetTuonoInArrivo) (> t (Variables|Default|GetTTuono)))   ; tuono solo se il fenomeno attivo è il temporale
    (Variables|Default|SetTuonoInArrivo false)
    (if (Math|Random|RandomBool)
      (Audio|Components|Audio|Play :self (Variables|Default|GetAudTuono) :StartTime 0.0)
      (else
        (Audio|Components|Audio|Play :self (Variables|Default|GetAudTuono2) :StartTime 0.0))))
  (bind pv (> (+ (Variables|Default|GetOraPio) (Variables|Default|GetOraNev)) 0.01))
  (Rendering|SetVisibility :self (Variables|Default|GetPrecipitazioni) :bNewVisibility pv :bPropagateToChildren true)
  (if pv
    (Transformation|SetWorldLocation :self (Variables|Default|GetPrecipitazioni) :NewLocation cl :bSweep false :bTeleport true))
  (bind e (+ (- t (Variables|Default|GetVetrinaT0)) 1800.0))
  (bind dora (< (- t (Variables|Default|GetOraT0)) 4.0))
  (bind dmet (< (- t (Variables|Default|GetMeteoT0)) 4.0))
  (bind dv (or (or dora dmet) (and vt (> (Math|Float|%(Float) e 15.0) 12.0))))
  (Rendering|SetVisibility :self (Variables|Default|GetDidascalia) :bNewVisibility dv :bPropagateToChildren false)
  (Rendering|SetVisibility :self (Variables|Default|GetDidascaliaOmbra) :bNewVisibility dv :bPropagateToChildren false)
  (if dv
    (bind testo (Utilities|Text|ToText(String) :InString (select dora (Utilities|Array|Get(acopy) (Variables|Default|GetNomiOra) (Variables|Default|GetOraA)) (select dmet (Utilities|Array|Get(acopy) (Variables|Default|GetNomiPreset) (Variables|Default|GetPresetAttuale))
      (Utilities|String|Append :A "Tra poco: "
        :B (Utilities|Array|Get(acopy) (Variables|Default|GetNomiPreset) (+ 7 (Math|Integer|%(Integer) (+ (Math|Float|Floor (/ e 15.0)) 1) {NV}))))))))
    (Rendering|Components|TextRender|SetText :self (Variables|Default|GetDidascalia) :Value testo)
    (Rendering|Components|TextRender|SetText :self (Variables|Default|GetDidascaliaOmbra) :Value testo)
    (bind giu (Math|Rotator|MakeRotfromXZ :X (Math|Vector|RotateVector :A (Math|Vector|MakeVector :X -1.0 :Y 0.0 :Z 0.0) :B cr)
                                         :Z (Math|Vector|RotateVector :A (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z 1.0) :B cr)))
    (Transformation|SetWorldLocationAndRotation :self (Variables|Default|GetDidascalia)
      :NewLocation (+ cl (Math|Vector|RotateVector :A (Math|Vector|MakeVector :X 100.0 :Y 0.0 :Z -31.0) :B cr)) :NewRotation giu :bSweep false :bTeleport true)
    (Transformation|SetWorldLocationAndRotation :self (Variables|Default|GetDidascaliaOmbra)
      :NewLocation (+ cl (Math|Vector|RotateVector :A (Math|Vector|MakeVector :X 100.3 :Y 0.22 :Z -31.22) :B cr)) :NewRotation giu :bSweep false :bTeleport true))
  {APPLICA} :CamZ (.z cl))
  (Variables|Default|SetDeriva (+ (Variables|Default|GetDeriva) (* DeltaSeconds {lerp(80.0, 500.0, "(Variables|Default|GetOraVen)")})))
  (CallFunction|AggiornaBanchi :CX (.x cl) :CY (.y cl) :CZ (.z cl) :Vis (> (+ (Variables|Default|GetOraNeb) (Variables|Default|GetOraNebV)) 0.03))
  (CallFunction|AggiornaImpronte)
  (Variables|Default|SetAccAudio (+ (Variables|Default|GetAccAudio) DeltaSeconds))
  (if (> (Variables|Default|GetAccAudio) 0.5)
    (Variables|Default|SetAccAudio 0.0)
    (CallFunction|AggiornaAudio)))
''')
BEL.compile_blueprint(bp)
print('stato BP', bp.get_editor_property('status'))
cdo = unreal.get_default_object(BEL.generated_class(bp))
for k, v in list(BASE.items()) + list(PRESET.items()): cdo.set_editor_property(k, v)
A_ = '/Game/Toscana/Audio'
for k, v in [('PassiNormali', [unreal.load_asset(f'{A_}/S_passo_ghiaia_{i}') for i in range(1, 5)]),
             ('PassiBagnati', [unreal.load_asset(f'{A_}/Meteo/S_passo_bagnato_{i}') for i in range(1, 5)]),
             ('PassiNeve', [unreal.load_asset(f'{A_}/Meteo/S_passo_neve_{i}') for i in range(1, 5)]),
             ('NomiPreset', NOMI), ('NomiOra', ORE), ('ModalitaVetrina', False), ('ModalitaNotte', False), ('Variante', 1), ('PresetIniziale', 2), ('PresetForzato', -1), ('MeteoAutomatico', True),
             ('DurataTransizione', 240.0), ('PermanenzaMin', 300.0), ('PermanenzaMax', 720.0)]:
    cdo.set_editor_property(k, v)
EAL.save_loaded_asset(bp)

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    if a.get_class().get_name() == 'BP_CieloToscano_C':
        a.set_actor_label('RegistaMeteo')
        for k, v in list(BASE.items()) + list(PRESET.items()) + [('NomiPreset', NOMI), ('NomiOra', ORE), ('ModalitaVetrina', False), ('ModalitaNotte', False), ('Variante', 1)]: a.set_editor_property(k, v)
        print('attore', a.get_actor_label(), 'variante', a.get_editor_property('Variante'), 'preset', a.get_editor_property('PresetIniziale'))
print('salvato livello', unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
print('OK')
