"""Camminata col bastone per i pellegrini: copia di A_Camminata_MH (A_Camminata_MH_Bastone) con
- braccio destro avanti e piegato (IK a due ossa fotogramma per fotogramma: mano davanti al fianco destro,
  gomito verso l'esterno/dietro, piccola oscillazione col passo);
- mano destra chiusa a pugno (dita index/middle/ring/pinky piegate attorno all'asse locale -Z, pollice chiuso).
La mano resta rigida rispetto all'avambraccio, quindi con l'avambraccio in avanti la linea delle nocche è
verticale e il bastone (quasi verticale) passa nel palmo. Il bastone stesso lo muove BP_Camminata a ogni Tick
(puntale piantato a terra col passo del piede sinistro, vedi 16_audio_camminata.py)."""
import unreal, math
EAL = unreal.EditorAssetLibrary; AL = unreal.AnimationLibrary
AP = unreal.AnimPoseExtensions; LOC = unreal.AnimPoseSpaces.LOCAL; WS = unreal.AnimPoseSpaces.WORLD
SRC = '/Game/Toscana/MetaHumans/Retarget/A_Camminata_MH'
DST = '/Game/Toscana/MetaHumans/Retarget/A_Camminata_MH_Bastone'
if not EAL.does_asset_exist(DST): EAL.duplicate_asset(SRC, DST)
src = unreal.load_asset(SRC); a = unreal.load_asset(DST)
n = AL.get_num_frames(src) + 1; L = src.get_play_length(); opt = unreal.AnimPoseEvaluationOptions()
V = unreal.Vector

def rot_asse(asse, gradi): return unreal.MathLibrary.rotator_from_axis_and_angle(asse, gradi).quaternion()
def tra(q, v): return q.rotate_vector(v)
def tra_tra(v0, v1):
    """quaternione che porta la direzione v0 su v1"""
    a0 = v0.normal(); a1 = v1.normal(); ax = a0.cross(a1); s = ax.length()
    if s < 1e-6: return unreal.Quat()
    ang = math.degrees(math.atan2(s, a0.dot(a1)))
    return rot_asse(ax * (1.0 / s), ang)

# spazio del componente: avanti = +Y, destra = -X, su = +Z (camminata sul posto)
DITA = {'index': (-55, -75, -45), 'middle': (-65, -80, -50), 'ring': (-70, -85, -50), 'pinky': (-75, -85, -50)}
POLLICE = {'thumb_02_r': -25, 'thumb_03_r': -35}
OSSA = ['upperarm_r', 'lowerarm_r'] + [f'{d}_0{i}_r' for d in DITA for i in (1, 2, 3)] + list(POLLICE)
chiavi = {b: ([], [], []) for b in OSSA}
errore = 0
for k in range(n):
    t = L * k / (n - 1)
    p = AP.get_anim_pose_at_time(src, t, opt)
    S = AP.get_bone_pose(p, 'upperarm_r', WS); E0 = AP.get_bone_pose(p, 'lowerarm_r', WS); H0 = AP.get_bone_pose(p, 'hand_r', WS)
    l1 = (E0.translation - S.translation).length(); l2 = (H0.translation - E0.translation).length()
    fase = 2 * math.pi * ((t - 0.45) % 0.75) / 0.75          # 0 = appoggio del piede sinistro
    T = S.translation + V(-6.0, 24.0 + 3.0 * math.cos(fase), -30.0 + 1.5 * math.sin(fase))
    polo = S.translation + V(-15.0, -15.0, -20.0)
    d = T - S.translation; dl = min(d.length(), (l1 + l2) * 0.98); du = d.normal()
    aa = (l1 * l1 + dl * dl - l2 * l2) / (2 * dl); h = math.sqrt(max(l1 * l1 - aa * aa, 0.0))
    pp = polo - S.translation; pp = (pp - du * pp.dot(du)).normal()
    E = S.translation + du * aa + pp * h; T = S.translation + du * dl
    q1 = tra_tra(E0.translation - S.translation, E - S.translation)
    up_w = unreal.Transform(S.translation, (q1 * S.rotation).rotator(), S.scale3d)
    p = AP.set_bone_pose(p, up_w, 'upperarm_r', WS) or p
    E1 = AP.get_bone_pose(p, 'lowerarm_r', WS); H1 = AP.get_bone_pose(p, 'hand_r', WS)
    q2 = tra_tra(H1.translation - E1.translation, T - E1.translation)
    lo_w = unreal.Transform(E1.translation, (q2 * E1.rotation).rotator(), E1.scale3d)
    p = AP.set_bone_pose(p, lo_w, 'lowerarm_r', WS) or p
    errore = max(errore, (AP.get_bone_pose(p, 'hand_r', WS).translation - T).length())
    for dito, angoli in DITA.items():
        for i, g in enumerate(angoli, 1):
            b = f'{dito}_0{i}_r'; l = AP.get_bone_pose(p, b, LOC)
            p = AP.set_bone_pose(p, unreal.Transform(l.translation, (l.rotation * rot_asse(V(0, 0, 1), g)).rotator(), l.scale3d), b, LOC) or p
    for b, g in POLLICE.items():
        l = AP.get_bone_pose(p, b, LOC)
        p = AP.set_bone_pose(p, unreal.Transform(l.translation, (l.rotation * rot_asse(V(0, 0, 1), g)).rotator(), l.scale3d), b, LOC) or p
    for b in OSSA:
        l = AP.get_bone_pose(p, b, LOC)
        chiavi[b][0].append(l.translation); chiavi[b][1].append(l.rotation); chiavi[b][2].append(l.scale3d)
print('BA IK errore max sulla mano (cm)', round(errore, 2))
for b, (pos, rot, sc) in chiavi.items():
    a.controller.set_bone_track_keys(b, pos, rot, sc, True)
EAL.save_loaded_asset(a)
# verifica sull'animazione scritta
for k in (0, 11, 22, 33):
    t = L * k / (n - 1)
    p = AP.get_anim_pose_at_time(a, t, opt); q = AP.get_anim_pose_at_time(src, t, opt)
    h = AP.get_bone_pose(p, 'hand_r', WS).translation; s = AP.get_bone_pose(p, 'upperarm_r', WS).translation
    print('BA t %.2f mano rispetto spalla' % t, [round(x, 1) for x in (h - s).to_tuple()],
          'indice-pollice', round((AP.get_bone_pose(p, 'index_03_r', WS).translation - AP.get_bone_pose(p, 'thumb_01_r', WS).translation).length(), 1),
          'prima', round((AP.get_bone_pose(q, 'index_03_r', WS).translation - AP.get_bone_pose(q, 'thumb_01_r', WS).translation).length(), 1))
