# FitClaudeToscana – pipeline Unreal (UE 5.8, iPad)

Script usati per costruire il progetto `~/Documents/Unreal Projects/FitClaudeToscana` a partire da `out/`.

1. `prep_ue_data.py out <Saved/ImportSource/Dati>`: CSV → CurveTable CSV (righe X,Y,Z[,Yaw,Scale]), maschere RGB.
2. `make_textures.py`, `make_meshes.py` (Blender `-b -P`): texture procedurali e mesh low-poly segnaposto.
3. Nell'editor (coda `ue/init_unreal.py` in `Content/Python`, client `ue_run.py script.py`):
   `01_setup` → `02_level` → `03_heights` → `04_materials` → `05a/05b` (spline a blocchi da CurveTable) →
   `06/06b` (vegetazione HISM, conteggi da meta.json) → `07/07b` (BP_Camminata + Manny/Quinn) →
   `08/08b` (reimport dopo aver rigenerato i dati) → `09/09b` (Megascans 1K da Fab, scaricati a mano in `Saved/ImportSource/Megascans`).
4. `cap.py` cattura il viewport via MCP (porta 8000).

I Megascans non sono nel repo (licenza Quixel/Fab, file nella libreria Fab dell'utente).
