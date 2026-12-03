# Scenario Toscana (Val d'Orcia)

Anello di 33,5 km su strada bianca larga 9 m (tre corsie da 3 m: centro = chi cammina, lati = compagni virtuali),
tra San Quirico d'Orcia, Pienza, Monticchiello e Bagno Vignoni. Terreno reale da Copernicus GLO-30.

```
pip install numpy scipy rasterio scikit-image pillow
python3 route.py work          # DEM + percorso
python3 build_toscana.py work out
```

Output in `out/`: `heightmap_4033.png` (Landscape 4033x4033, scala in meta.json), `colormap_4096.png` (colore macro poderi/boschi/strada),
maschere `mask_*`, `percorso_spline.csv` (punti ogni 10 m, cm UE), `pos_*.csv` (cipressi, casali, olivi, querce, bosco, rotoballe).
Coordinate UE: angolo NW del landscape in (0,0,0), X est, Y sud.

DEM: Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA.
