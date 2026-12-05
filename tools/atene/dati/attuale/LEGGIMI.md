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
| `resti_minori_EPSG2100.geojson` | 10 impronte dei resti non ancora modellati, con quota di base, fonte e affidabilità: tempio arcaico, tempio di Roma, base della Promachos, Calcoteca (sala e portico), Brauronion (stoa e avancorpo est), Agrippa, porta Beulé, Arreforion. Pianta da Kawerau 1906 (Πίναξ Α΄ e fogli V–VI georiferiti, ±2–3 m) e OSM; dimensioni di Calcoteca e Brauronion da Greco 2010 |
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

## Pubblicazioni YSMA scaricabili (rassegna del 5/12/2026)

**Licenza.** Tutto il materiale su www.ysma.gr è del Ministero greco della Cultura (ΥΠΠΟΑ). Le condizioni d'uso (https://www.ysma.gr/wp-content/uploads/2022/03/OROIXRHSHS_YSMA.pdf, §2) vietano riproduzione e ridistribuzione. Ammettono solo la copia per uso strettamente personale e non commerciale.
- Nessun PDF o immagine YSMA va nel repository: solo link e misure ricavate, con la citazione.
- Copie locali in `~/Documents/FitClaude_Atene/dati/disegni/ysma/`, solo sul Mac.
- L'elenco completo (307 PDF) si ottiene dall'API WordPress: `https://www.ysma.gr/wp-json/wp/v2/media?mime_type=application/pdf&per_page=100&page=1..4`.

| Pubblicazione | Contenuto utile | Monumenti | Valore per noi |
|---|---|---|---|
| **M. Korres, «Acropolis of Athens, Western Part and Slope»** (3 tavole; [Acropolis_Anavasis.pdf](https://www.ysma.gr/wp-content/uploads/2025/09/Acropolis_Anavasis.pdf)) | Pianta del versante ovest con curve di livello a 1 m (106–128), quote puntuali in nero (stato attuale) e in rosso (progetto) lungo l'asse dei Propilei, griglia locale a 20 m e legenda di strade, terrazze, mura e porte. Quote leggibili: 142,8 nei Propilei; 133,55 e 133,65 al piede della scala romana; sull'asse della rampa 128,1 → 126,2 → 125,4 → 124,4 → 123,5 → 122,5 → 121,5 → 120,5 → 119,8; 116–118 ai piedi. Tavola 3: proposta di risistemazione dell'accesso. | Propilei, rampa, Nike, Agrippa, Beulé, roccia | **Alta.** È la fonte migliore per il terreno della rampa e per un DTM del versante ovest. Da georiferire sulla griglia a 20 m e sugli spigoli dei Propilei. Datum da verificare, probabilmente quello del progetto. |
| **Acropolis Restoration News 7** (luglio 2007, inglese; [newsletter_2007_en.pdf](https://www.ysma.gr/wp-content/uploads/2023/03/newsletter_2007_en.pdf)) | Sezioni N-S ed E-W della Casa delle Arrefore (Manidaki 2006): rinterro, muri di fondazione, roccia. Piante del tempio di Nike e del Pyrgos, con il piano arcaico 1,83 m sotto il tempio marmoreo. Rassegna 2000–07 dei restauri, con il progetto GIS della roccia e il rilievo fotogrammetrico delle mura. | Arreforion, Nike, Eretteo, Partenone, mura | **Media.** I disegni sono raster a bassa risoluzione e le quote non si leggono. Il dato 1,83 m sul Pyrgos si può usare. |
| **Ενημερωτικές ειδήσεις 1–9** (edizione greca dello stesso bollettino; [Newsletter_N_gr.pdf](https://www.ysma.gr/wp-content/uploads/2020/06/Newsletter_3_gr.pdf), N = 1–9, manca l'8) | Stessi contenuti per anno: foto dei cantieri, pochi disegni piccoli. Il testo usa un font greco legacy e non è ricercabile. | tutti | **Bassa** per le misure; utile come cronologia dei restauri. |
| **Studio per le mura nord, settore B14** (ottobre 2018; [C_YSMA_TEIXOS_MELETH_B14.pdf](https://www.ysma.gr/wp-content/uploads/2018/12/C_YSMA_TEIXOS_MELETH_B14.pdf)) | Rilievo del paramento 1:100 con la mappatura delle fasi costruttive e dei danni, sezioni T1–T4. Nel testo: mura tra 143 e 150 m s.l.m. e roccia tra 125 e 144 m, a 17–25 m dall'angolo E del settore B14. | mura nord, roccia | **Media** per il profilo della roccia sul lato nord. |
| **ESMA, «The works on the Acropolis»** (marzo 2021; [ESMA_ACROPOLIS_WALKWAYS_EN.pdf](https://www.ysma.gr/wp-content/uploads/2021/09/ESMA_ACROPOLIS_WALKWAYS_EN.pdf)) | Solo testo, sui nuovi percorsi e sul rapporto con le quote originarie del suolo. Niente piante. | Propilei, superficie | Bassa. |
| **Mappe per i visitatori e percorsi didattici** (AcropolisMap_ENG_IN/OUT, Acropolis_*_trail, ΠΡΟΠΥΛΑΙΑ/ΝΙΚΗ/ΕΡΕΧΘΕΙΟ/ΠΑΡΘΕΝΩΝ ΓΙΑ ΜΑΘΗΤΕΣ) | Piante schematiche senza scala né quote. | tutti | Nessuno per le misure. |
| **Bandi e capitolati** (ΔΙΑΚΗΡΥΞΗ_3D_ΠΡΟΠΥΛΑΙΑ 2021, YSMA_A.TEIXOS, gare per attrezzi) | Testi di gara, tra cui quella per il rilievo 3D dei Propilei. Il rilievo stesso non è pubblicato. | Propilei, mura est | Nessuno. Il rilievo 3D va eventualmente chiesto a YSMA. |

Fuori da www.ysma.gr:
- **repository-ysma.ekt.gr** (DSpace) contiene soprattutto l'archivio fotografico e documentale del restauro dell'Eretteo, 1979–87. Va consultato a parte per l'Eretteo.
- **acropolisrestoration.ysma.gr** ha schede divulgative senza misure.

### Pianta di Korres georiferita (6/12/2026)
`../misure/korres_versante_ovest_EPSG2100.geojson` contiene quote e linee lette dalla tavola 2 di Korres, «Acropolis of Athens, Western Part and Slope», e portate in EPSG:2100. Il disegno non è incluso.
- **Georiferimento:** colonnato est dei Propilei = origine del modello; asse del disegno = azimut 77,67°; scala 26,4 px/m a 200 dpi. Scarti di controllo: ~0,5 m sulla Porta Beulé e ~1,5 m sul tempio di Nike. Precisione stimata ±1,5 m.
- **Quote nere:** stato attuale. Ce ne sono 33, lungo il muro nord e il limite sud della rampa e sulla via delle Panatenee.
- **Quote rosse:** livelli della rampa mnesiclea ricostruiti da Korres. Ce ne sono 13, in genere circa 0,5 m sotto le nere.
- **Linee:** muro nord, limite sud, asse ricostruito, svolta verso la via delle Panatenee, via delle Panatenee/Peripato, piede della scala del proaulio.
- **Attenzione:** Korres giudica impossibile la rampa diritta coassiale e la ricostruisce spezzata. I dettagli sono in `rampa_diritta.json`, `_meta.attenzione_korres`.
