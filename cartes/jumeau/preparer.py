"""Découpe, pour un cadre, le nuage LiDAR et les emprises de bâtiments (BD TOPO) que « roofer » attend.
    .venv/bin/python -I cartes/jumeau/preparer.py essai"""
import collections, json, os, sys
import laspy, numpy as np, shapely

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
# Les communes, une à une, au même niveau allégé : communes.json, {commune: [[colonne, rang], …]}, écrit par communes.py ; nom : m, puis colonne et rang décalés de 60
COMMUNES = json.load(open(os.path.join("cartes", "jumeau", "communes.json"))); nomme = lambda i, j: f"m{i + 60:02d}{j + 60:02d}"
for _c, _l in COMMUNES.items():
    CADRES.update({nomme(i, j): (353750 + 500 * i, 6687600 + 500 * j, 354250 + 500 * i, 6688100 + 500 * j) for i, j in _l}); ZONES["commune_" + _c] = [nomme(i, j) for i, j in _l]
zone = lambda nom: next(z for z, l in ZONES.items() if nom in l)
LEGERS = {n for n in CADRES if n[0] in "sm"}
HORS = [n for n in CADRES if n[0] == "m"]                            # les carrés des communes se posent sur la version légère (alentour_ile.py au centre, metropole.py ailleurs), que la page efface sous eux ; elle n'est donc pas à refaire
D = "data/jumeau/ile/"
releve = lambda p: p if os.path.exists(p) or not os.path.exists(p[:-4] + ".laz") else p[:-4] + ".laz"      # le nuage d'un carré, tel quel (.las) ou rangé sans perte (.laz, trois fois plus petit)


def relief(nom, marge=300, dtype="f4"):
    """Relief de surface (MNS), sol (MNT) et leur repère, autour d'un cadre : la fenêtre utile des mosaïques à 50 cm de telechargement/lidar_brut.py."""
    import rasterio
    b = CADRES[nom]; o = []
    for n in ("MNS", "MNT"):
        with rasterio.open(f"{D}{n}_metropole.vrt") as r:
            w = rasterio.windows.from_bounds(max(b[0] - marge, r.bounds.left), max(b[1] - marge, r.bounds.bottom), min(b[2] + marge, r.bounds.right), min(b[3] + marge, r.bounds.top), r.transform).round_offsets().round_lengths(); o.append(r.read(1, window=w).astype(dtype)); T = r.window_transform(w)
    return o[0], o[1], T


def dalles(b, m=0):                                                # nom d'une dalle : son coin nord-ouest, en kilomètres
    b = (b[0] - m, b[1] - m, b[2] + m, b[3] + m); return [f"{x:04d}_{y:04d}" for x in range(int(b[0] // 1000), int((b[2] - 1) // 1000) + 1) for y in range(int(b[1] // 1000) + 1, int((b[3] - 1) // 1000) + 2)]


def boite(q): return q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()


CLES = ("cleabs", "hauteur", "usage_1", "date_d_apparition", "nombre_d_etages", "materiaux_des_murs", "altitude_minimale_sol", "date_creation", "etat_de_l_objet")
BOITE = (351100, 6684900, 360300, 6694100)                          # l'emprise centrale, 100 m de marge


def cases_bati():                                                  # tous les bâtiments de la métropole (BD TOPO), une fois pour toutes, par cases de 1 km : [propriétés, anneaux]
    d = D + "bati_km/"
    if not os.path.exists(d + "fait"):
        os.makedirs(d, exist_ok=True); K = collections.defaultdict(list)
        for e in json.load(open("data/nm/batiments.geojson"))["features"]:
            for g in e["geometry"]["coordinates"] if e["geometry"] else []: a = np.array([c[:2] for c in g[0]]); q = e["properties"]; K[tuple((a.min(0) // 1000).astype(int).tolist())].append([{k: q.get(k) for k in CLES}, [[c[:2] for c in r] for r in g]])
        for (x, y), l in K.items(): json.dump(l, open(f"{d}{x}_{y}.json", "w"))
        open(d + "fait", "w").write(str(sum(map(len, K.values()))))
    return d


def autour(b, m=0):                                                # les bâtiments qui touchent une boîte, m mètres autour
    d = cases_bati(); x0, y0, x1, y1 = b[0] - m, b[1] - m, b[2] + m, b[3] + m; o = []
    for x in range(int((x0 - 1000) // 1000), int(x1 // 1000) + 1):      # rangés d'après leur coin sud-ouest ; aucun ne dépasse 1 km
        for y in range(int((y0 - 1000) // 1000), int(y1 // 1000) + 1):
            if not os.path.exists(f"{d}{x}_{y}.json"): continue
            for q in json.load(open(f"{d}{x}_{y}.json")): a = np.array(q[1][0]); u, v = a.min(0), a.max(0); o += [q] if v[0] > x0 and u[0] < x1 and v[1] > y0 and u[1] < y1 else []
    return o


def batiments():                                                   # ceux de l'emprise centrale, d'un seul fichier : batiments_nantes.json
    f = D + "batiments_nantes.json"; pour = str(BOITE)
    if not os.path.exists(f) or not os.path.exists(f + ".boite") or open(f + ".boite").read() != pour:
        json.dump(autour(BOITE), open(f"{f}.{os.getpid()}", "w")); os.rename(f"{f}.{os.getpid()}", f); open(f + ".boite", "w").write(pour)
    return json.load(open(f))


def plans():                                                       # les eaux plus hautes que la Loire, d'après la BD TOPO : Erdre, canal Saint-Félix, douves du château, étangs ; [niveau, contour] en Lambert 93
    import rasterio, rasterio.features, shapely
    f = D + "plans_eau.json"; vrt = D + "MNT_metropole.vrt"
    if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(vrt):      # le relief s'est étendu
        o = []
        with rasterio.open(D + "MNT_metropole.vrt") as r:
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
                    v = a[m]; v = v[v != 0]; z = float(np.percentile(v, 20)) if len(v) > 4 else 0      # 0 : le relief n'est pas téléchargé là
                    if z > 3.7: o.append([round(z, 2), shapely.to_wkt(shapely.simplify(p, .3), rounding_precision=2)])      # la Loire est à 2,23 m ; au-dessous de 3,7 m, c'est elle
        json.dump(o, open(f"{f}.{os.getpid()}", "w")); os.rename(f"{f}.{os.getpid()}", f)
    return [(z, shapely.from_wkt(g)) for z, g in json.load(open(f))]


def proprietaire(a):                                               # à quel carré revient un bâtiment : celui des Nefs d'abord, puis celui de son milieu, sinon un carré qu'il touche
    x0, y0, x1, y1 = boite(a); touche = lambda b: x1 > b[0] and x0 < b[2] and y1 > b[1] and y0 < b[3]
    if touche(CADRES["essai"]): return "essai"
    for q in ZONES.values():                                       # les premiers quartiers faits gardent leurs bâtiments
        m = [n for n in q if CADRES[n][0] <= (x0 + x1) / 2 < CADRES[n][2] and CADRES[n][1] <= (y0 + y1) / 2 < CADRES[n][3]] or [n for n in q if touche(CADRES[n])]
        if m: return m[0]


def dalles_de(nom):                                                # les dalles LiDAR d'un carré, 60 m autour, et celles des bâtiments qu'il possède et qui débordent plus loin (le marché de Rezé)
    b = CADRES[nom]; G = [boite(a) for a in (np.array(g[0]) for _, g in autour(b)) if proprietaire(a) == nom]
    return sorted(set(dalles(b, 60)).union(*(dalles(q, 5) for q in G)))


def nuage(f, bo, classes=None, vastes=()):                                    # découpe des dalles LiDAR sur une boîte
    tout = []
    for d in dalles(bo):
        if not os.path.exists(f"{D}lidar/{d}.copc.laz"): print("   dalle absente :", d); continue
        p = laspy.read(f"{D}lidar/{d}.copc.laz"); x, y = np.asarray(p.x), np.asarray(p.y); m = (x > bo[0]) & (x < bo[2]) & (y > bo[1]) & (y < bo[3])
        if classes: m &= np.isin(np.asarray(p.classification), classes)
        q = p.points[m]; tout.append([np.asarray(getattr(q, k)) for k in ("x", "y", "z", "classification", "number_of_returns")]); del p
    X, Y, Z, C, N = (np.concatenate([t[k] for t in tout]) for k in range(5))
    for g in vastes: k = np.ones(len(X), bool); k[np.flatnonzero(shapely.contains_xy(g, X, Y))] = False; k[::6] = True; X, Y, Z, C, N = X[k], Y[k], Z[k], C[k], N[k]
    h = laspy.LasHeader(point_format=6, version="1.4"); h.scales = [.01] * 3; h.offsets = [np.floor(bo[0]), np.floor(bo[1]), 0]; s = laspy.LasData(h)
    s.x, s.y, s.z = X, Y, Z; s.classification = np.where(C == 67, 6, C); s.number_of_returns = N; s.write(f); return len(X), sorted(collections.Counter(C.tolist()).items())      # 67 : bâti que l'IGN classe à part ; le perdre trouerait les toits


if __name__ == "__main__":
    nom = sys.argv[1]; b = CADRES[nom]; M = 15; out = []; bo = np.array([b[0] - M, b[1] - M, b[2] + M, b[3] + M], float)
    for q, g in autour(b):
        a = np.array(g[0])
        if proprietaire(a) != nom: continue
        out.append({"type": "Feature", "properties": {"fid": len(out), "cleabs": q["cleabs"], "h": q["hauteur"] or 0, "usage": q["usage_1"], "date": q["date_d_apparition"] or "", "etages": q["nombre_d_etages"] or 0, "mur": q["materiaux_des_murs"] or "", "sol": q["altitude_minimale_sol"] or 0, "ztoit": (q["altitude_minimale_sol"] or 0) + (q["hauteur"] or 3)}, "geometry": {"type": "Polygon", "coordinates": g}}); x = boite(a); bo[:2] = np.minimum(bo[:2], np.array(x[:2]) - 5); bo[2:] = np.maximum(bo[2:], np.array(x[2:]) + 5)
    json.dump({"type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::2154"}}, "features": out}, open(D + nom + "_emprises.geojson", "w")); print(len(out), "emprises")
    print(*nuage(D + nom + ".las", (b[0] - M, b[1] - M, b[2] + M, b[3] + M)))
    vastes = [g for g in (shapely.make_valid(shapely.Polygon(f["geometry"]["coordinates"][0])) for f in out) if g.area > 8000]      # halles, hypermarchés : un écho sur six suffit, « roofer » y passerait des heures
    if vastes or (bo != [b[0] - M, b[1] - M, b[2] + M, b[3] + M]).any(): print("bâtiments qui débordent :", *nuage(D + nom + "_bati.las", bo, [2, 6, 67], vastes))
