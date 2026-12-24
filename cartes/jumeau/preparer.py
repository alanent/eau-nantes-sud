"""Découpe, pour un cadre, le nuage LiDAR et les emprises de bâtiments (BD TOPO) que « roofer » attend.
    .venv/bin/python -I cartes/jumeau/preparer.py essai"""
import collections, json, os, sys
import laspy, numpy as np

# L'île de Nantes en carrés de 500 m : colonne (0 = pointe ouest) et rang (0 = sud). « essai » est le carré des Nefs, le premier fait.
ILE = [(0, 0), (0, 1), (1, 0), (2, 0), (2, 1), (2, 2), (3, 0), (3, 1), (4, 0), (4, 1), (5, 0), (5, 1), (5, 2), (6, 0), (6, 1), (6, 2), (7, 1), (7, 2), (8, 1), (8, 2), (9, 2), (9, 3)]
CADRES = {"essai": (354250, 6688100, 354750, 6688600), **{f"c{i}{j}": (353750 + 500 * i, 6687600 + 500 * j, 354250 + 500 * i, 6688100 + 500 * j) for i, j in ILE}}
# Même grille, autres quartiers : v = centre-ville, b = butte Sainte-Anne, p = Pirmil. Le nom garde colonne et rang, décalés de 2 quand ils seraient négatifs.
VILLE = {"v": [(1, 2), (3, 2), (4, 2), (0, 3), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (1, 4), (2, 4), (3, 4), (4, 4), (5, 4), (2, 5), (3, 5)], "b": [(-2, 0), (-1, 0), (-2, 1), (-1, 1), (-1, 2), (0, 2)], "p": [(3, -1), (4, -1), (5, -1), (4, -2), (5, -2)]}
# r = nord de Rezé (Trentemoult, Pont-Rousseau, centre) ; colonne décalée de 2, rang de 4.
REZE = [(-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (-2, -2), (-1, -2), (0, -2), (1, -2), (2, -2), (3, -2), (0, -3), (1, -3), (2, -3), (3, -3), (4, -3), (5, -3), (0, -4), (1, -4), (2, -4), (3, -4), (4, -4), (5, -4), (6, -4)]
# n = le reste de Nantes, tranche par tranche ; nom : colonne et rang sur deux chiffres, décalés de 10. ANNEAU : Hauts-Pavés, Saint-Félix, Saint-Donatien, Malakoff.
ANNEAU = [(-1, 5), (-1, 6), (0, 4), (0, 5), (0, 6), (1, 5), (1, 6), (2, 6), (2, 7), (2, 8), (3, 6), (3, 7), (3, 8), (3, 9), (4, 5), (4, 6), (4, 7), (4, 8), (4, 9), (5, 5), (5, 6), (5, 7), (6, 3), (6, 4), (6, 5), (6, 6), (6, 7), (7, 3), (7, 4), (7, 5), (7, 6), (8, 3), (8, 4), (8, 5)]
ILES = list(CADRES); CADRES.update({f"{q}{i + 2 * (q == 'b')}{j + 2 * (q == 'p')}": (353750 + 500 * i, 6687600 + 500 * j, 354250 + 500 * i, 6688100 + 500 * j) for q, l in VILLE.items() for i, j in l}); NANTES = list(CADRES)
CADRES.update({f"r{i + 2}{j + 4}": (353750 + 500 * i, 6687600 + 500 * j, 354250 + 500 * i, 6688100 + 500 * j) for i, j in REZE})
CADRES.update({f"n{i + 10:02d}{j + 10:02d}": (353750 + 500 * i, 6687600 + 500 * j, 354250 + 500 * i, 6688100 + 500 * j) for i, j in ANNEAU})
# s = sud de Rezé, en version allégée : ni photos de rue, ni images les plus fines ; nom : colonne et rang sur deux chiffres, décalés de 10 et de 20
SUD = [(i, -5) for i in range(8)]
CADRES.update({f"s{i + 10:02d}{j + 20:02d}": (353750 + 500 * i, 6687600 + 500 * j, 354250 + 500 * i, 6688100 + 500 * j) for i, j in SUD})
ZONES = {"ile": ILES, "ville": NANTES[len(ILES):], "reze": [n for n in CADRES if n[0] == "r"], "anneau": [f"n{i + 10:02d}{j + 10:02d}" for i, j in ANNEAU], "sud": [n for n in CADRES if n[0] == "s"]}      # dans l'ordre où les quartiers ont été faits
zone = lambda nom: next(z for z, l in ZONES.items() if nom in l)
LEGERS = set(ZONES["sud"])
D = "data/jumeau/ile/"


def relief(nom, marge=300, dtype="f4"):
    """Relief de surface (MNS), sol (MNT) et leur repère, autour d'un cadre : la fenêtre utile des mosaïques à 50 cm de telechargement/lidar_brut.py."""
    import rasterio
    b = CADRES[nom]; o = []
    for n in ("MNS", "MNT"):
        with rasterio.open(f"{D}{n}_nantes.tif") as r:
            w = rasterio.windows.from_bounds(max(b[0] - marge, r.bounds.left), max(b[1] - marge, r.bounds.bottom), min(b[2] + marge, r.bounds.right), min(b[3] + marge, r.bounds.top), r.transform).round_offsets().round_lengths(); o.append(r.read(1, window=w).astype(dtype)); T = r.window_transform(w)
    return o[0], o[1], T


def dalles(b, m=0):                                                # nom d'une dalle : son coin nord-ouest, en kilomètres
    b = (b[0] - m, b[1] - m, b[2] + m, b[3] + m); return [f"{x:04d}_{y:04d}" for x in range(int(b[0] // 1000), int((b[2] - 1) // 1000) + 1) for y in range(int(b[1] // 1000) + 1, int((b[3] - 1) // 1000) + 2)]


def boite(q): return q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()


def batiments():                                                   # les bâtiments de la BD TOPO autour de l'île, une fois pour toutes : [propriétés, anneaux]
    f = D + "batiments_nantes.json"
    if not os.path.exists(f):
        B = np.array(list(CADRES.values())); x0, y0, x1, y1 = B[:, 0].min() - 100, B[:, 1].min() - 100, B[:, 2].max() + 100, B[:, 3].max() + 100; o = []
        for e in json.load(open("data/nm/batiments.geojson"))["features"]:
            for g in e["geometry"]["coordinates"] if e["geometry"] else []:
                if x0 < g[0][0][0] < x1 and y0 < g[0][0][1] < y1: q = e["properties"]; o.append([{k: q.get(k) for k in ("cleabs", "hauteur", "usage_1", "date_d_apparition", "nombre_d_etages", "materiaux_des_murs", "altitude_minimale_sol", "date_creation", "etat_de_l_objet")}, [[c[:2] for c in r] for r in g]])
        json.dump(o, open(f + ".tmp", "w")); os.rename(f + ".tmp", f)
    return json.load(open(f))


def plans():                                                       # les eaux plus hautes que la Loire, d'après la BD TOPO : Erdre, canal Saint-Félix, douves du château, étangs ; [niveau, contour] en Lambert 93
    import rasterio, rasterio.features, shapely
    f = D + "plans_eau.json"
    if not os.path.exists(f):
        o = []
        with rasterio.open(D + "MNT_nantes.tif") as r:
            boite_ = shapely.box(*r.bounds)
            for e in json.load(open("data/nm/surfaces_hydro.geojson"))["features"]:
                g = shapely.make_valid(shapely.force_2d(shapely.geometry.shape(e["geometry"]))); g = shapely.intersection(g, boite_)
                if g.intersects(shapely.Point(356450, 6689150)): g = g.difference(shapely.box(356300, 6688800, 356800, 6689028))      # canal Saint-Félix : au sud de l'écluse, c'est la Loire (relief : 1,6 m contre 4,5 m)
                if g.is_empty or g.area < 250 or e["properties"]["persistance"] != "Permanent": continue
                if g.distance(shapely.Point(355830, 6689470)) < 80:              # douves du château : l'eau touche la pierre, la carte s'arrête un ou deux mètres avant ; on la mène jusque sous le pied du mur
                    murs = shapely.union_all([shapely.make_valid(shapely.Polygon(a[0])) for q, a in batiments() if q["cleabs"][-10:] in ("0302931844", *(f"03029318{i}" for i in range(77, 85)))]); joint = shapely.union_all([g, murs]).buffer(3.5, join_style="mitre").buffer(-3.5, join_style="mitre")
                    g = shapely.union_all([g, shapely.intersection(joint, g.buffer(5)).difference(murs.buffer(-1.2)), shapely.intersection(murs.difference(murs.buffer(-1.2)), g.buffer(5))]).buffer(-.3).buffer(.3); g = max(shapely.get_parts(g), key=shapely.area)
                for p in shapely.get_parts(g):
                    if p.geom_type != "Polygon" or p.area < 250: continue
                    i = p.buffer(-1.5); i = p if i.is_empty else i; w = rasterio.windows.from_bounds(*i.bounds, r.transform).round_offsets().round_lengths(); a = r.read(1, window=w); m = rasterio.features.rasterize([(i, 1)], out_shape=a.shape, transform=r.window_transform(w), dtype="u1") > 0
                    z = float(np.percentile(a[m], 20)) if m.any() else 0
                    if z > 3.7: o.append([round(z, 2), shapely.to_wkt(shapely.simplify(p, .3), rounding_precision=2)])      # la Loire est à 2,23 m ; au-dessous de 3,7 m, c'est elle
        json.dump(o, open(f + ".tmp", "w")); os.rename(f + ".tmp", f)
    return [(z, shapely.from_wkt(g)) for z, g in json.load(open(f))]


def proprietaire(a):                                               # à quel carré revient un bâtiment : celui des Nefs d'abord, puis celui de son milieu, sinon un carré qu'il touche
    x0, y0, x1, y1 = boite(a); touche = lambda b: x1 > b[0] and x0 < b[2] and y1 > b[1] and y0 < b[3]
    if touche(CADRES["essai"]): return "essai"
    for q in ZONES.values():                                       # les premiers quartiers faits gardent leurs bâtiments
        m = [n for n in q if CADRES[n][0] <= (x0 + x1) / 2 < CADRES[n][2] and CADRES[n][1] <= (y0 + y1) / 2 < CADRES[n][3]] or [n for n in q if touche(CADRES[n])]
        if m: return m[0]


def nuage(f, bo, classes=None):                                    # découpe des dalles LiDAR sur une boîte
    tout = []
    for d in dalles(bo):
        if not os.path.exists(f"{D}lidar/{d}.copc.laz"): print("   dalle absente :", d); continue
        p = laspy.read(f"{D}lidar/{d}.copc.laz"); x, y = np.asarray(p.x), np.asarray(p.y); m = (x > bo[0]) & (x < bo[2]) & (y > bo[1]) & (y < bo[3])
        if classes: m &= np.isin(np.asarray(p.classification), classes)
        q = p.points[m]; tout.append([np.asarray(getattr(q, k)) for k in ("x", "y", "z", "classification", "number_of_returns")]); del p
    X, Y, Z, C, N = (np.concatenate([t[k] for t in tout]) for k in range(5)); h = laspy.LasHeader(point_format=6, version="1.4"); h.scales = [.01] * 3; h.offsets = [np.floor(bo[0]), np.floor(bo[1]), 0]; s = laspy.LasData(h)
    s.x, s.y, s.z = X, Y, Z; s.classification = np.where(C == 67, 6, C); s.number_of_returns = N; s.write(f); return len(X), sorted(collections.Counter(C.tolist()).items())      # 67 : bâti que l'IGN classe à part ; le perdre trouerait les toits


if __name__ == "__main__":
    nom = sys.argv[1]; b = CADRES[nom]; M = 15; out = []; bo = np.array([b[0] - M, b[1] - M, b[2] + M, b[3] + M], float)
    for q, g in batiments():
        a = np.array(g[0])
        if proprietaire(a) != nom: continue
        out.append({"type": "Feature", "properties": {"fid": len(out), "cleabs": q["cleabs"], "h": q["hauteur"] or 0, "usage": q["usage_1"], "date": q["date_d_apparition"] or "", "etages": q["nombre_d_etages"] or 0, "mur": q["materiaux_des_murs"] or "", "sol": q["altitude_minimale_sol"] or 0, "ztoit": (q["altitude_minimale_sol"] or 0) + (q["hauteur"] or 3)}, "geometry": {"type": "Polygon", "coordinates": g}}); x = boite(a); bo[:2] = np.minimum(bo[:2], np.array(x[:2]) - 5); bo[2:] = np.maximum(bo[2:], np.array(x[2:]) + 5)
    json.dump({"type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::2154"}}, "features": out}, open(D + nom + "_emprises.geojson", "w")); print(len(out), "emprises")
    print(*nuage(D + nom + ".las", (b[0] - M, b[1] - M, b[2] + M, b[3] + M)))
    if (bo != [b[0] - M, b[1] - M, b[2] + M, b[3] + M]).any(): print("bâtiments qui débordent :", *nuage(D + nom + "_bati.las", bo, [2, 6, 67]))
