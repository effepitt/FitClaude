# Scenario Toscana (Val d'Orcia)

Anello di 33,5 km su strada bianca larga 9 m (tre corsie da 3 m: centro = chi cammina, lati = compagni virtuali),
tra San Quirico d'Orcia, Pienza, Monticchiello e Bagno Vignoni. Terreno reale da Copernicus GLO-30.

```
pip install numpy scipy rasterio scikit-image pillow
python3 route.py work          # DEM + percorso
python3 build_toscana.py work out
python3 orizzonte.py work out   # mesh dell'orizzonte lontano
```

Output in `out/`: `heightmap_4033.png` (Landscape 4033x4033, scala in meta.json), `colormap_4096.png` (colore macro poderi/boschi/strada),
maschere `mask_*`, `percorso_spline.csv` (punti ogni 10 m, cm UE), `pos_*.csv` (cipressi, casali, olivi, querce, bosco, rotoballe).
Coordinate UE: angolo NW del landscape in (0,0,0), X est, Y sud.

DEM: Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA.

## Punti di riferimento (v2)
- `fiumi.csv`: tracciati di Orcia e torrenti (Line, Idx, X, Y, Z cm, larghezza acqua m, km² drenati) per nastri d'acqua; alvei già scavati nell'heightmap, `mask_water_4096.png`.
- `pos_pioppo.csv`, `pos_salice.csv`: vegetazione ripariale; `pos_ponte.csv`: ponticelli dove la strada attraversa un torrente (Scale = luce/6 m).
- `borghi.csv` (Name,Tipo,X,Y,Z,Yaw,SX,SY,SZ cm,Borgo): case, chiesa, campanile, torre, mura, cappella per Pienza, San Quirico, Monticchiello, Bagno Vignoni, Castiglione e Rocca d'Orcia, Cappella di Vitaleta. Z = base.
- `pos_casale.csv` (103) + `pos_annesso.csv`; cipressini di San Quirico in `pos_cipresso.csv`.
- `orizzonte.obj` + `orizzonte_color.png`: rilievo fino a ~35 km (Amiata, Val di Chiana) con curvatura terrestre, buco sul landscape. Vertici già in cm UE (X est, Y sud, Z su): importare senza conversione di assi/scala.
- `borghi_lontani.csv`: sagome di Montalcino, Radicofani (torre), Torrenieri, Castelmuzio sull'orizzonte.
