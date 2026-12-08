"""Riallinea i materiali alle Material Parameter Collection: i nodi CollectionParameter cercano il parametro per Id,
quindi se una MPC viene ricreata (come facevano 28/30b fino all'8 dicembre) i materiali compilano col materiale di
default. Qui ogni nodo che usa MPC_Meteo o MPC_Cielo riprende l'Id attuale dal nome; poi ricompila e salva.
Assicura anche MPC_Meteo.CoperturaNeve (senza toccare gli Id esistenti)."""
import unreal
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary
mpc = unreal.load_asset('/Game/Toscana/Cielo/MPC_Meteo')
sp = list(mpc.get_editor_property('scalar_parameters'))
if 'CoperturaNeve' not in [str(p.get_editor_property('parameter_name')) for p in sp]:
    p = unreal.CollectionScalarParameter(); p.set_editor_property('parameter_name', 'CoperturaNeve'); p.set_editor_property('default_value', 0.0)
    sp.append(p); mpc.set_editor_property('scalar_parameters', sp); EAL.save_loaded_asset(mpc)
print('MPC_Meteo', [str(p.get_editor_property('parameter_name')) for p in mpc.get_editor_property('scalar_parameters')])
mpcs = {'/Game/Toscana/Cielo/MPC_Meteo.MPC_Meteo', '/Game/Toscana/Cielo/MPC_Cielo.MPC_Cielo'}
for path in EAL.list_assets('/Game/Toscana', recursive=True, include_folder=False):
    d = EAL.find_asset_data(path)
    if str(d.asset_class_path.asset_name) != 'Material': continue
    m = d.get_asset(); n = 0
    for e in MEL.get_material_expressions(m):
        if isinstance(e, unreal.MaterialExpressionCollectionParameter):
            c = e.get_editor_property('collection')
            if c and c.get_path_name() in mpcs:
                nome = e.get_editor_property('parameter_name')
                e.set_editor_property('parameter_name', 'None'); e.set_editor_property('parameter_name', nome); n += 1
    if n:
        MEL.recompile_material(m); EAL.save_loaded_asset(m)
        print('riallineato', m.get_name(), n)
print('OK 33')
