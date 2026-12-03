import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
EAL = unreal.EditorAssetLibrary
SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
def get_bp(name, parent):
    p = f'/Game/Toscana/Blueprint/{name}'
    if EAL.does_asset_exist(p): return unreal.load_asset(p)
    return BT.create('/Game/Toscana/Blueprint', name, parent.static_class())
def add_comp(bp, cls, name, parent_name=None):
    handles = SDS.k2_gather_subobject_data_for_blueprint(bp)
    for h in handles:
        d = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
        if str(unreal.SubobjectDataBlueprintFunctionLibrary.get_variable_name(d)) == name:
            return unreal.SubobjectDataBlueprintFunctionLibrary.get_object(d)
    parent = handles[0]
    if parent_name:
        for h in handles:
            d = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
            if str(unreal.SubobjectDataBlueprintFunctionLibrary.get_variable_name(d)) == parent_name: parent = h
    nh, fail = SDS.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent, new_class=cls, blueprint_context=bp))
    SDS.rename_subobject(nh, unreal.Text(name))
    return unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(nh))
def ensure_var(bp, name, typ, default=None, obj_class=None, array=False):
    if name not in [str(v) for v in unreal.BlueprintEditorLibrary.list_member_variable_names(bp)]:
        ct = unreal.ContainerType.ARRAY if array and hasattr(unreal, 'ContainerType') else None
        if obj_class: BT.add_object_variable(bp, name, obj_class.static_class())
        elif typ == 'Transform' and array:
            from editor_toolset.toolsets.blueprint import ContainerType
            BT.add_struct_variable(bp, name, unreal.Transform.static_struct(), container_type=ContainerType.ARRAY)
        else: BT.add_variable(bp, name, typ)
        try: unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, name, True)
        except Exception: pass
def set_default(bp, name, value):
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(unreal.BlueprintEditorLibrary.generated_class(bp))
    cdo.set_editor_property(name, value)
