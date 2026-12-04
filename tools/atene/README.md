# Atene di Aristotele (c. 330 a.C.)

Scenario 3D per FitClaude. Ricerca fonti: https://claude.ai/artifact/DGXnjsGcafsGXz6Nipeocq

## blender/tempio_dorico.py
Tempio dorico periptero parametrico, primo caso il Partenone. Genera tre livelli di dettaglio dallo stesso script:

| LOD | Uso | Triangoli |
| --- | --- | --- |
| 0 | master (Unreal desktop, render) | ~675k |
| 1 | iPad, vicino | ~51k |
| 2 | iPad, lontano | ~9k |

    pip install bpy   # oppure Blender: blender -b -P tempio_dorico.py -- --out ...
    python3 tempio_dorico.py --out OUT [--lod 0 1 2] [--render]

Misure del Partenone da Penrose 1888 (estratte dalle tavole il 4/12/2026; aggetto del geison e colonne del pronao ancora stimati).
Policromia ipotetica (triglifi e mutuli blu, tenia e sima rosse, timpano blu).
Mancano ancora: sculture di frontoni e metope, cella interna e statua di Atena, cassettoni.
