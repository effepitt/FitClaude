import sys; sys.path.insert(0, '/Users/main/fitclaude-toscana/tools/toscana/ue_assets/ue')
import importlib, bp_common; importlib.reload(bp_common); from bp_common import *
unreal.EditorAssetLibrary.delete_asset('/Game/Toscana/Blueprint/BP_PercorsoToscana')
bp = get_bp('BP_PercorsoToscana', unreal.Actor)
sp = add_comp(bp, unreal.SplineComponent, 'Percorso')
ensure_var(bp, 'NumPunti', 'int'); ensure_var(bp, 'Blocco', 'int')
set_default(bp, 'NumPunti', sum(1 for _ in open('/Users/main/fitclaude-toscana/tools/toscana/out/percorso_spline.csv')) - 1); set_default(bp, 'Blocco', 500)
g = BT.get_graph(bp, 'UserConstructionScript')
print([list(BT.find_node_types(g, f))[:4] for f in ['GetPercorso', 'GetNumPunti', 'Integer|Min', 'Min(Integer)']])
CT = '"/Game/Toscana/Dati/CT_Percorso.CT_Percorso"'
dsl = f'''
(fn ConstructionScript ()
  (bind sp (Variables|Default|GetPercorso))
  (Spline|ClearSplinePoints :self sp :bUpdateSpline false)
  (for b (range 0 7)
    (for i (range (* b (Variables|Default|GetBlocco)) (Math|Integer|Min(Integer) (* (+ b 1) (Variables|Default|GetBlocco)) (Variables|Default|GetNumPunti)))
      (bind px (DataTable|EvaluateCurveTableRow :CurveTable {CT} :RowName "X" :InXY i)
        (:RowFound
          (bind py (DataTable|EvaluateCurveTableRow :CurveTable {CT} :RowName "Y" :InXY i)
            (:RowFound
              (bind pz (DataTable|EvaluateCurveTableRow :CurveTable {CT} :RowName "Z" :InXY i)
                (:RowFound
                  (Spline|AddSplinePoint :self sp :Position (Math|Vector|MakeVector px py pz) :CoordinateSpace "Local" :bUpdateSpline false))
                (:RowNotFound)))
            (:RowNotFound)))
        (:RowNotFound)))
    (Spline|UpdateSpline :self sp))
  (Spline|SetClosedLoop :self sp :bInClosedLoop true :bUpdateSpline true))
'''
BT.write_graph_dsl(g, dsl)
print(BT.read_graph_dsl(g)[:3000])
unreal.EditorAssetLibrary.save_loaded_asset(bp)
