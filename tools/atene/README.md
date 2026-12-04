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
Copernicus GLO-30 ricampionato a 2 m e corretto da `roccia.py`. Il terreno sotto ogni monumento viene portato al fondo
della sua base (raggio dal basso) con un raccordo di 4 m; muro di cinta lungo il contorno; esporta il GeoTIFF delle quote
(EPSG:2100) e 5 viste. `python3 acropoli.py --glb DIR --dem glo30.tif --out DIR [--lod 1] [--passo 2] [--viste a,b]`.

## blender/roccia.py e dati/
Roccia dell'Acropoli: fuori dalle mura GLO-30 corretto verso le quote Kaupert 1878 (`dati/quote_kaupert.csv`, +-10 m) e
il profilo di Bohn 1882 verso la porta Beule' (`dati/profilo_bohn.csv`); dentro, spianata interpolata da mura, profilo e
vetta (156,2); parete ripida sotto il muro, con il piede abbassato dove il DEM liscio spalma la parete.
`dati/mura_acropoli.csv`: contorno dall'ortofoto catastale, quota della cima stimata +-3 m (lati est/SE alzati a 152).
Kaupert disegna l'Acropoli a tratteggio: niente isoipse. La corte d'ingresso fra le ali dei Propilei e' tenuta a
141,4 (cima della rampa). Le pareti sono una stima di forma, non un rilievo.

## Accesso ai Propilei (propilei.py)
Ala sud-ovest da Bohn (pp. 25-29): anta, 3 colonne doriche (interasse 2,503, d 1,105, h 5,838), pilastro NO isolato,
sala chiusa a sud e aperta a ovest, pavimento alla quota della sala ovest. Accesso di Mnesicle: Bohn (p. 38) esclude la
scalinata (romana) e descrive una strada a tornanti dal Pyrgos (~134,6) al gradino dell'esastilo (141,64) fra muri
obliqui a ~5 m; il tracciato e' uno schema (parametro `rampa`). Scaletta per Nike (1,315 m, 7 gradini) verso nord.
