# Stato attuale dell'Acropoli: dati di base (area ovest)

Sistema: EPSG:2100 (GGRS87 / Greek Grid). Quote in m s.l.m., datum greco.
Lo stesso datum della scala di Bohn usata nel progetto: il Pyrgos di Nike è a 141,96 in tutte e due.

## File

| File | Contenuto |
|---|---|
| `osm/acropoli_resti_poligoni_EPSG2100.geojson` | 48 poligoni: monumenti e resti (Propilei con le colonne, Nike, Agrippa, porta Beulé, Partenone, Eretteo, mura, teatri, stoà, roccia nuda) |
| `osm/acropoli_resti_linee_EPSG2100.geojson` | 171 linee: mura, muri, corrimano, scale e sentieri sull'Acropoli e sulle pendici |
| `osm/acropoli_punti_EPSG2100.geojson` | 16 punti storici o quotati |
| `quote_basi_edifici.csv` | 108 quote di stilobati, pavimenti, fondazioni e roccia vicina per tutti gli edifici della rocca: 98 da Kavvadias–Kawerau 1906 (fogli 1:200, pubblico dominio), le altre da Dinsmoor, Stevens e Bohn. Colonne: quota nella fonte, quota nel datum del progetto (Kawerau − 0,71 m), x/y EPSG:2100 con errore, tavola, affidabilità |
| `quote_misurate_ovest_EPSG2100.csv` | 39 quote misurate nell'area ovest: 33 di W. B. Dinsmoor Jr. 1979, 5 di Bohn 1882 e 1 di Kaupert 1878 |
| `modelli/zenodo_10319004_gizelis/acropoli_gizelis_CC-BY-4.0.glb` | modello fotogrammetrico da drone di tutta la rocca (circa 484 000 vertici, 2 texture) |

Anche questi due file del progetto contengono solo coordinate e quote:

- `../misure/accesso_stevens.json`: asse e bordi della rampa di Mnesicle (420 a.C.) misurati sulla fig. 7 di G. P. Stevens, Hesperia 15 (1946).
- `../misure/pendio_ovest.csv`: quote del pendio a ovest del piede della rampa.

## Attribuzioni e licenze

- **OpenStreetMap:** dati © OpenStreetMap contributors, disponibili con licenza Open Database License (ODbL) 1.0: https://www.openstreetmap.org/copyright. I GeoJSON sono un estratto del 5 dicembre 2026, convertito in EPSG:2100 e filtrato sui resti archeologici. Valgono le condizioni ODbL: attribuzione, e condivisione allo stesso modo dei database derivati.
- **Modello da drone:** "Parthenon - Acropolis, Athens Greece" di Nick G. Gizelis (aumakua), licenza CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
  - Fonte: Zenodo https://zenodo.org/records/10319004 (copia da Sketchfab https://sketchfab.com/3d-models/parthenon-acropolis-athens-greece-d5cc54ccd57a4bdeb3c164a96c677b59).
  - Il file non è modificato, è solo rinominato.
- **Quote misurate:** sono valori numerici letti dalle fonti citate in ogni riga, senza riproduzione delle tavole.
  - W. B. Dinsmoor Jr. 1979: pianta allo stato attuale in J. C. Wright, Hesperia 63 (1994), fig. 1.
  - R. Bohn 1882: Taf. XXI.
  - J. A. Kaupert 1878.

## Precisione

- **OSM:** circa ±0,5 m sui monumenti principali. Lo stilobate di Nike misura 8,46 × 5,6 m e la sala della Pinacoteca 10,74 × 8,88 m.
- **Quote Dinsmoor:** ±0,05 m in quota; ±1,5–2 m in pianta, perché la pianta è georeferenziata sul monumento di Agrippa e sull'angolo NO del Pyrgos presi da OSM.
- **Modello Gizelis:**
  - non è georeferenziato: è in unità arbitrarie, circa 6,4 m per unità;
  - è molto decimato: circa 1 m sul pianoro e 2–3 m sui bordi e sui Propilei;
  - va bene per la forma generale della rocca, non per l'ingresso ovest.

## Cosa manca

- **Un DTM fine.**
  - I DEM del Catasto greco (2 m e 5 m) si ottengono solo su richiesta, a inspire@ktimatologio.gr.
  - Il Copernicus GLO-30 è troppo grossolano: al piede del Pyrgos è basso di circa 3 m.
