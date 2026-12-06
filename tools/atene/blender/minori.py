"""Edifici minori dell'Acropoli al 330 a.C. sulle impronte e quote di dati/attuale/resti_minori_EPSG2100.geojson.

Impronte: Kawerau 1906 e OSM; misure: Greco (a c. di), Topografia di Atene 1 (2010), usato solo come misura.
Ogni edificio e' costruito in un sistema locale (asse lungo = x, nord = +y) e ruotato sul rettangolo minimo
dell'impronta. Volumi semplici ma alle misure note:
  - Brauronion: stoa dorica a 10 colonne aperta a nord, muro di fondo a sud, avancorpo chiuso a est;
  - Calcoteca: sala chiusa (43 x 16 m) e portico dorico a nord;
  - Atena Promachos: base e statua bronzea (~9 m con la lancia);
  - tempio arcaico: solo il basamento in poros (nel 330 a.C. il tempio non era piu' in piedi come tale);
  - Arreforion: piccolo edificio con portico.
Esclusi perche' posteriori al 330 a.C.: tempio di Roma e Augusto, monumento di Agrippa, porta Beule'.
"""
import json, math, os
import numpy as np
import bpy
import tempio_dorico as td

DATI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dati")
POSTERIORI = ("Tempio di Roma", "Monumento di Agrippa", "Porta Beul")
Pa = dict(td.PARTENONE); Pa.update(h_echino=0.22, h_abaco=0.17, abaco=0.95, scanalature=20)


def rettangolo(W):
    """Rettangolo minimo: centro, lunghezza (lungo e1), larghezza (lungo e2, e2 verso nord)."""
    import cv2
    m = W.mean(0)
    (cx, cy), (a, b), ang = cv2.minAreaRect((W - m).astype(np.float32))
    t = math.radians(ang)
    e1 = np.array([math.cos(t), math.sin(t)])
    if b > a:
        a, b = b, a; e1 = np.array([-e1[1], e1[0]])
    e2 = np.array([-e1[1], e1[0]])
    if e2[1] < 0:
        e1, e2 = -e1, -e2
    return m + (cx, cy), a, b, e1, e2


def tetto_capanna(M, L, W, z, pend=13.0, sporto=0.4):
    h = (W / 2 + sporto) * math.tan(math.radians(pend))
    x0, x1, y0, y1 = -L / 2 - sporto, L / 2 + sporto, -W / 2 - sporto, W / 2 + sporto
    M.faces("tegole", [(x0, y0, z), (x1, y0, z), (x1, 0, z + h), (x0, 0, z + h)], [(0, 1, 2, 3)])
    M.faces("tegole", [(x0, 0, z + h), (x1, 0, z + h), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)])
    for x, s in ((x0 + sporto, 1), (x1 - sporto, -1)):
        M.faces("marmo", [(x, -W / 2, z), (x, W / 2, z), (x, 0, z + h - 0.1)], [(0, 1, 2) if s > 0 else (2, 1, 0)])


def colonnato(M, x0, x1, y, z, n, d, h, lod):
    for k in range(n):
        x = x0 + (k + 0.5) * (x1 - x0) / n
        td.colonna(M, Pa, x, y, z, lod, (0, 0), d, d * 0.78, h, scala=d / 1.9)


def stoa(M, L, W, z, n, lod, h=5.2, chiusa_davanti=False):
    """Stoa: muro di fondo a sud, testate, colonnato a nord, trabeazione e tetto."""
    t = 0.65
    M.box("marmo", -L / 2 - 0.4, -W / 2 - 0.4, z - 0.6, L / 2 + 0.4, W / 2 + 0.4, z)          # euthynteria/stilobate
    M.box("marmo", -L / 2, -W / 2, z, L / 2, -W / 2 + t, z + h + 0.9)                         # fondo
    for s in (-1, 1):
        M.box("marmo", s * L / 2 - (t if s > 0 else 0), -W / 2, z, s * L / 2 + (0 if s > 0 else t), W / 2, z + h + 0.9)
    if chiusa_davanti:
        M.box("marmo", -L / 2, W / 2 - t, z, L / 2, W / 2, z + h + 0.9)
    else:
        colonnato(M, -L / 2 + t, L / 2 - t, W / 2 - 0.6, z, n, 0.9, h, lod)
        M.box("marmo", -L / 2, W / 2 - 1.1, z + h, L / 2, W / 2, z + h + 0.55)                # architrave
        M.box("marmo", -L / 2, W / 2 - 1.1, z + h + 0.55, L / 2, W / 2, z + h + 0.9)          # fregio
        for k in range(int(L / 1.2)):
            x = -L / 2 + 0.3 + k * 1.2
            M.box("blu", x, W / 2, z + h + 0.56, x + 0.45, W / 2 + 0.04, z + h + 0.88)       # triglifi
    tetto_capanna(M, L, W, z + h + 0.9)


def edificio(nome, W, z, lod):
    """Restituisce (Mesh locale, centro, e1, e2) o None."""
    c, L, B, e1, e2 = rettangolo(W)
    M = td.Mesh()
    if nome.startswith("Brauronion, stoa"):
        stoa(M, L, B, z, 10, lod)
    elif nome.startswith("Brauronion, avancorpo") or nome.startswith("Calcoteca, sala"):
        stoa(M, L, B, z, 0, lod, h=6.5 if "Calcoteca" in nome else 5.2, chiusa_davanti=True)
        M.box("marmo_scuro", -1.2, B / 2 - 0.7, z, 1.2, B / 2 + 0.02, z + 3.6)                # porta verso nord
    elif nome.startswith("Calcoteca, portico"):
        M.box("marmo", -L / 2 - 0.3, -B / 2, z - 0.6, L / 2 + 0.3, B / 2 + 0.3, z)
        colonnato(M, -L / 2, L / 2, B / 2 - 0.6, z, max(2, round(L / 2.6)), 0.85, 5.6, lod)
        M.box("marmo", -L / 2, -B / 2, z + 5.6, L / 2, B / 2, z + 6.4)
        p = math.tan(math.radians(13)) * B                                                     # tetto a una falda
        M.faces("tegole", [(-L / 2 - 0.3, -B / 2, z + 6.4 + p), (L / 2 + 0.3, -B / 2, z + 6.4 + p),
                           (L / 2 + 0.3, B / 2 + 0.4, z + 6.4), (-L / 2 - 0.3, B / 2 + 0.4, z + 6.4)], [(0, 1, 2, 3)])
    elif nome.startswith("Base della Atena Promachos"):
        s = max(L, B)
        M.box("marmo", -s / 2, -s / 2, z - 0.6, s / 2, s / 2, z + 0.4)
        M.box("marmo", -s / 2 + 0.5, -s / 2 + 0.5, z + 0.4, s / 2 - 0.5, s / 2 - 0.5, z + 1.9)
        zs = z + 1.9
        M.box("bronzo", -0.9, -0.6, zs, 0.9, 0.6, zs + 1.2)                                      # piedi e veste
        M.rivoluzione("bronzo", 0, 0, [(zs + 1.2, 0.95), (zs + 3.5, 0.75), (zs + 5.3, 0.6), (zs + 6.0, 0.35),
                                        (zs + 6.2, 0.3), (zs + 6.9, 0.32), (zs + 7.3, 0.0)], 12)   # corpo ed elmo
        M.box("bronzo", 0.35, -0.12, zs + 4.6, 1.6, 0.12, zs + 4.9)                               # braccio
        M.box("bronzo", 1.5, -0.06, zs, 1.62, 0.06, zs + 9.0)                                     # lancia
        M.box("bronzo", -1.3, -0.15, zs + 2.6, -0.5, 1.0, zs + 4.4)                               # scudo
    elif nome.startswith("Tempio arcaico"):
        M.box("marmo_scuro", -L / 2, -B / 2, z - 2.0, L / 2, B / 2, z)
    elif nome.startswith("Casa delle Arrefore"):
        M.box("marmo", -L / 2, -B / 2, z - 0.6, L / 2, B / 2, z)
        stoa(M, L, B, z, 0, lod, h=4.2, chiusa_davanti=True)
    else:
        return None
    return M, c, e1, e2


def costruisci(ter, origine, lod=1):
    d = json.load(open(os.path.join(DATI, "attuale", "resti_minori_EPSG2100.geojson")))
    O = np.array(origine)
    radice = bpy.data.objects.new("Minori_330", None); bpy.context.scene.collection.objects.link(radice)
    for f in d["features"]:
        p = f["properties"]; nome = p["nome"]
        if nome.startswith(POSTERIORI):
            continue
        W = np.array(f["geometry"]["coordinates"][0])[:-1] - O
        q = p.get("quota_base")
        if q not in (None, "None", ""):
            z = float(q)
        else:                                                        # quota mancante: mediana della roccia dentro l'impronta
            from matplotlib.path import Path
            gx, gy = np.meshgrid(np.arange(W[:, 0].min(), W[:, 0].max(), 1.0), np.arange(W[:, 1].min(), W[:, 1].max(), 1.0))
            P = np.c_[gx.ravel(), gy.ravel()]; P = P[Path(W).contains_points(P)]
            z = float(np.median([ter.quota(x, y) for x, y in P])) if len(P) else float(min(ter.quota(x, y) for x, y in W)) + 0.3
        r = edificio(nome, W, z, lod)
        if r is None:
            continue
        M, c, e1, e2 = r
        vuoto = bpy.data.objects.new(nome[:50], None); bpy.context.scene.collection.objects.link(vuoto); vuoto.parent = radice
        for mat, (V, F) in M.parti.items():
            V = [(c[0] + x * e1[0] + y * e2[0], c[1] + x * e1[1] + y * e2[1], zz) for x, y, zz in V]
            me = bpy.data.meshes.new(nome[:40] + "_" + mat); me.from_pydata(V, [], F); me.validate(); me.update()
            me.materials.append(td.materiale(mat))
            ob = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(ob); ob.parent = vuoto
        bpy.context.view_layer.update()
        ter.appoggia(vuoto, z)
        print(f"  {nome}: {np.hypot(*(W.max(0) - W.min(0))):.1f} m, base {z:.2f}")
    return radice
