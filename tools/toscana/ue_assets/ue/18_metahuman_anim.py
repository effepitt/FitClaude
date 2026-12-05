"""Retarget di A_Camminata (scheletro UE5 Mannequin) sullo scheletro MetaHuman (metahuman_base_skel, condiviso da
Mateo e Vivian): IK rig del Mannequin generato automaticamente, IK_MH_IKRig del plugin come target, retargeter con le
operazioni di default e catene mappate per nome. Risultato: /Game/Toscana/MetaHumans/Retarget/A_Camminata_MH."""
import unreal
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
D = '/Game/Toscana/MetaHumans/Retarget'
SRC_MESH = unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple')
TGT_MESH = unreal.load_asset('/Game/Toscana/MetaHumans/Unpacked/MH_Mateo/Body/SKM_MH_Mateo_BodyMesh')
TGT_RIG = unreal.load_asset('/MetaHumanCharacter/Animation/Retargeting/IK_MH_IKRig')
ANIM = unreal.load_asset('/Game/Toscana/Anim/A_Camminata')

def get_or_create(name, cls, factory):
    p = f'{D}/{name}'
    if EAL.does_asset_exist(p): return unreal.load_asset(p), False
    return AT.create_asset(name, D, cls, factory), True

# IK rig del Mannequin = copia di IK_MH_IKRig sulla mesh del Mannequin: le ossa hanno gli stessi nomi, quindi catene
# identiche (la generazione automatica separava piede e gamba e mappava Root sul piede destro)
for old in ['RTG_Mannequin_MH', 'IK_Mannequin']:
    if EAL.does_asset_exist(f'{D}/{old}'): EAL.delete_asset(f'{D}/{old}')
rig = EAL.duplicate_asset(TGT_RIG.get_path_name().split('.')[0], f'{D}/IK_Mannequin')
rc = unreal.IKRigController.get_controller(rig)
print('compatibile', rc.is_skeletal_mesh_compatible(SRC_MESH))
rc.set_skeletal_mesh(SRC_MESH)
EAL.save_loaded_asset(rig)
print('IK_Mannequin catene', len(unreal.IKRigController.get_controller(rig).get_retarget_chains()))

rtg, new = get_or_create('RTG_Mannequin_MH', unreal.IKRetargeter, unreal.IKRetargetFactory())
if new:
    c = unreal.IKRetargeterController.get_controller(rtg)
    c.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, rig)
    c.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, TGT_RIG)
    c.set_preview_mesh(unreal.RetargetSourceOrTarget.SOURCE, SRC_MESH)
    c.set_preview_mesh(unreal.RetargetSourceOrTarget.TARGET, TGT_MESH)
    c.add_default_ops()
    c.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.SOURCE, rig)
    c.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, TGT_RIG)
    c.auto_map_chains(unreal.AutoMapChainType.EXACT, True)
    EAL.save_loaded_asset(rtg)

out = f'{D}/A_Camminata_MH'
ad = unreal.AssetRegistryHelpers.get_asset_registry().get_asset_by_object_path(ANIM.get_path_name())
res = unreal.IKRetargetBatchOperation.duplicate_and_retarget([ad], SRC_MESH, TGT_MESH, rtg, '', '', '', '_MH', D, False, False, True)
print('retarget', [str(a.package_name) for a in res])
a = unreal.load_asset(out)
print('A_Camminata_MH', a.get_play_length() if a else None, a.get_editor_property('skeleton').get_path_name() if a else None)
EAL.save_directory(D)

# tag 'Corpo' sul componente Body dei blueprint MetaHuman: BP_Camminata lo trova con FindComponentByTag
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SL = unreal.SubobjectDataBlueprintFunctionLibrary
for n in ['MH_Mateo', 'MH_Vivian']:
    bp = unreal.load_asset(f'/Game/Toscana/MetaHumans/Unpacked/{n}/BP_{n}')
    for h in SDS.k2_gather_subobject_data_for_blueprint(bp):
        d = SL.get_data(h)
        if str(SL.get_variable_name(d)) == 'Body':
            SL.get_object(d).set_editor_property('component_tags', ['Corpo'])
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp)
    print(n, 'tag Corpo')

# Camminata sul posto: il retarget mette l'avanzamento (4,5 m per ciclo) nel bacino invece che nella root,
# così force_root_lock non lo ferma e il corpo scivola avanti e torna indietro a ogni ciclo.
# Si sottrae dal bacino la traslazione della root di A_Camminata, fotogramma per fotogramma.
AL = unreal.AnimationLibrary
a = unreal.load_asset(out)
n = AL.get_num_frames(a) + 1; L = a.get_play_length(); opt = unreal.AnimPoseEvaluationOptions()
AP = unreal.AnimPoseExtensions; LOC = unreal.AnimPoseSpaces.LOCAL
WS = unreal.AnimPoseSpaces.WORLD
def pelvis(an): return [AP.get_bone_pose(AP.get_anim_pose_at_time(an, L * k / (n - 1), opt), 'pelvis', WS) for k in range(n)]
w0 = pelvis(a); rl = [AP.get_bone_pose(AP.get_anim_pose_at_time(a, L * k / (n - 1), opt), 'pelvis', LOC).rotation for k in range(n)]
src_root = [AP.get_bone_pose(AP.get_anim_pose_at_time(ANIM, L * k / (n - 1), opt), 'root', WS).translation for k in range(n)]
print('chiavi bacino', n, 'avanzamento bacino', round(w0[-1].translation.y - w0[0].translation.y), 'root sorgente', round(src_root[-1].y))
if abs(src_root[-1].y) > 100 and abs(w0[-1].translation.y - w0[0].translation.y) > 100:
    target = [unreal.Vector(t.translation.x - r.x, t.translation.y - r.y, t.translation.z) for t, r in zip(w0, src_root)]
    keys = list(target)
    for it in range(3):   # le chiavi locali possono avere uno scarto costante rispetto allo spazio mondo: si corregge
        a.controller.set_bone_track_keys('pelvis', keys, rl, [unreal.Vector(1, 1, 1)] * n, True)
        w = pelvis(a); err = [tg - x.translation for tg, x in zip(target, w)]
        print('scarto bacino', it, round(max(e.length() for e in err), 2))
        if max(e.length() for e in err) < 0.3: break
        keys = [k + e for k, e in zip(keys, err)]
    EAL.save_loaded_asset(a)
    print('bacino sul posto ->', round(w[-1].translation.y - w[0].translation.y), 'z', round(w[0].translation.z, 1), 'era', round(w0[0].translation.z, 1))
else:
    print('bacino già sul posto')
