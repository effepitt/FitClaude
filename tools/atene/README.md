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

## blender/propilei.py
Propilei di Mnesicle da Bohn 1882: portici dorici esastili est e ovest (interassi 3,385/3,628/5,440), muro delle cinque porte,
sala ovest con 6 colonne ioniche, dislivello di 1,765 m, tetti a due quote. Ali (Pinacoteca e ala sud) e rampa semplificate e stimate,
da verificare sui DWG del CSA Propylaea Project. LOD0 ~256k, LOD1 ~21k, LOD2 ~4k triangoli.

## Hephaisteion
Stesso script: `python3 tempio_dorico.py --tempio hephaisteion --out OUT`. Misure da Penrose cap. XI e Stuart vol. 3;
contrazione angolare, d_sup e cella stimati. LOD0 ~445k, LOD1 ~34k, LOD2 ~6k triangoli.

## blender/ionici.py
Eretteo (Paton & Stevens 1927, solo misure) con portico est, portico nord su suolo 3 m piu' basso, loggia delle Cariatidi,
muro ovest con semicolonne; tempio di Atena Nike sul bastione (Bohn, misure in scala). `--monumento eretteo nike`.

## blender/acropoli.py
Prova d'insieme: carica i glb e li posiziona in EPSG:2100 (centri dall'ortofoto catastale, azimut da Penrose) sul terreno
Copernicus GLO-30. La roccia dell'Acropoli a 30 m e' solo indicativa.
