"""Ce que le LiDAR voit et que la maquette ne dessinait pas : bateaux et pontons, trains, poteaux des voies, statues et œuvres d'art.
    .venv/bin/python -I app/scripts/jumeau_objets.py extrait      data/jumeau/objets/<carré>.npz : les points du nuage qui ne sont ni sol, ni arbre, ni bâtiment connu (un quart d'heure)
    .venv/bin/python -I app/scripts/jumeau_objets.py bateaux      bateaux et pontons, sur l'eau de la maquette
    .venv/bin/python -I app/scripts/jumeau_objets.py trains       trains présents le jour du vol, poteaux des caténaires
    .venv/bin/python -I app/scripts/jumeau_objets.py oeuvres      statues et œuvres d'art d'OpenStreetMap, avec leur hauteur au LiDAR
    .venv/bin/python -I app/scripts/jumeau_objets.py abris        constructions que le LiDAR classe « bâtiment » et qu'aucune emprise de la carte ne couvre : abris, auvents, hangars, tribunes
    .venv/bin/python -I app/scripts/jumeau_objets.py cimetieres   télécharge le contour des cimetières (BD TOPO de l'IGN, 44 Ko) dans data/jumeau/brut/cimetieres.geojson
    .venv/bin/python -I app/scripts/jumeau_objets.py tombes       app/site/jumeau/couches/tombes.bin : chapelles, stèles et tombes hautes des cimetières (contours : BD TOPO, data/jumeau/brut/cimetieres.geojson)
    .venv/bin/python -I app/scripts/jumeau_objets.py terrains     terrains de sport, pistes, gradins et bassins de plein air d'OpenStreetMap (data/jumeau/brut/mobilier/osm_plat.json), posés sur le sol du LiDAR
    .venv/bin/python -I app/scripts/jumeau_objets.py ecrit        app/site/jumeau/couches/objets.json, lu par objets.js
Repère des sorties : celui de la page, x vers l'est, y vers le nord, en mètres depuis le centre du cadre ; altitudes en mètres NGF.
Tout est réel par sa place et ses dimensions (vols LiDAR de mars et avril 2024) ; la forme est un modèle type, et la fiche de chaque objet le dit."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D
O = np.array([354500., 6688350.]); W = "data/jumeau/objets/"; C = "app/site/jumeau/couches/"; CARRES = [n for n in CADRES if n != "essai" or True]


def extrait_un(n):
    import laspy, rasterio, shapely
    f = f"{W}{n}.npz"
    if os.path.exists(f): return n, 0
    b = CADRES[n]; L = laspy.read(f"{D}{n}.las"); X, Y, Z, K = np.asarray(L.x), np.asarray(L.y), np.asarray(L.z), np.asarray(L.classification); k = (X >= b[0]) & (X < b[2]) & (Y >= b[1]) & (Y < b[3]) & np.isin(K, (1, 6, 9, 64, 67)); X, Y, Z, K = X[k], Y[k], Z[k], K[k]
    E = json.load(open(f"{D}{n}_emprises.geojson"))["features"]; G = shapely.union_all([shapely.geometry.shape(q["geometry"]) for q in E]).buffer(1.) if E else shapely.Polygon(); shapely.prepare(G); k = (K != 6) | ~shapely.contains(G, shapely.points(X, Y)); X, Y, Z, K = X[k], Y[k], Z[k], K[k]      # un bâtiment connu a déjà son modèle
    with rasterio.open(D + "MNT_nantes.tif") as r: a = r.read(1, window=rasterio.windows.from_bounds(*b, r.transform)); t = r.window_transform(rasterio.windows.from_bounds(*b, r.transform))
    i = np.clip(((X - t.c) / t.a).astype(int), 0, a.shape[1] - 1); j = np.clip(((Y - t.f) / t.e).astype(int), 0, a.shape[0] - 1); h = Z - a[j, i]; eau = K == 9; k = eau | (h > .25); k &= ~eau | (np.arange(len(X)) % 8 == 0)      # de l'eau, un point sur huit suffit à lire son niveau
    np.savez_compressed(f, x=(X[k] - O[0]).astype("f4"), y=(Y[k] - O[1]).astype("f4"), z=Z[k].astype("f4"), h=h[k].astype("f4"), k=K[k].astype("u1")); return n, int(k.sum())


def extrait():
    import concurrent.futures as cf
    os.makedirs(W, exist_ok=True); t = time.time()
    with cf.ProcessPoolExecutor(4) as ex:
        for q, (n, m) in enumerate(ex.map(extrait_un, CARRES)): print(f"  {q + 1}/{len(CARRES)} {n} {m} points · {time.time() - t:.0f} s", flush=True)


# ------------------------------------------------------------------ sur l'eau
DEJA = [(-130, 150, 45), (-209, 114, 55), (-361, 162, 75)]         # barge, bateau à roues, Maillé-Brézé : déjà modelés (x, y, rayon)
LONG, LARGE = 42., 9.5                                             # au-delà, on cherche plusieurs bateaux bout à bout ou à couple


def eaux():
    """Les nappes de la maquette : (genre, niveau fixe ou None, polygone). La Loire suit la marée, la Sèvre son barrage, les autres gardent leur niveau."""
    import shapely
    q = json.load(open(C + "sevre.json")); e = json.load(open("app/site/jumeau/tuiles/ile/eau.json")); pol = lambda L: shapely.union_all([shapely.make_valid(shapely.Polygon(p[0], [t for t in p[1:] if shapely.Polygon(t).area > 500])) for p in L])      # sans les trous des piles et des bateaux
    return [("loire", None, pol(q["loire"])), ("sevre", None, pol(q["sevre"]))] + [("calme", h["niveau"], pol(h["polygones"])) for h in e["hauts"]]


def franchissements():
    import shapely
    L = [shapely.geometry.shape(f["geometry"]).buffer((f["properties"].get("largeur_de_chaussee") or 6) / 2 + 4) for f in json.load(open("data/jumeau/brut/ponts.geojson"))["features"]]
    L += [shapely.geometry.shape(f["geometry"]).buffer(6) for f in json.load(open("data/jumeau/brut/voie_ferree.geojson"))["features"] if f["properties"].get("position_par_rapport_au_sol") not in ("0", 0, None)]
    return shapely.transform(shapely.union_all(L), lambda p: p - O)


def photo(n, x, y):
    """Couleur de la photo aérienne brute (20 cm, 50 m de marge) aux points donnés, dans le repère de la page."""
    from PIL import Image
    b = CADRES[n]; a = np.asarray(Image.open(f"{D}{n}_sol/rvb.png").convert("RGB")); i = np.clip(((x + O[0] - b[0] + 50) * 5).astype(int), 0, a.shape[1] - 1); j = np.clip(((b[3] + 50 - y - O[1]) * 5).astype(int), 0, a.shape[0] - 1); return a[j, i]


def cases(x, y, h, pas=.5, lien=2):
    """Regroupe des points en cases de `pas` mètres puis en amas de cases voisines : (x, y, hauteur max de chaque case, numéro d'amas)."""
    from scipy import sparse
    from scipy.sparse import csgraph
    ix = np.floor(x / pas).astype("i8") + 100000; iy = np.floor(y / pas).astype("i8") + 100000; cle = ix * 1000000 + iy; u, inv = np.unique(cle, return_inverse=True); hm = np.zeros(len(u), "f4"); np.maximum.at(hm, inv, h); nb = np.bincount(inv)
    A = []; B = []
    for dx in range(0, lien + 1):
        for dy in range(-lien, lien + 1):
            if dx == 0 and dy <= 0: continue
            v = u + dx * 1000000 + dy; k = np.searchsorted(u, v); k[k == len(u)] = 0; ok = u[k] == v; A.append(np.nonzero(ok)[0]); B.append(k[ok])
    A = np.concatenate(A); B = np.concatenate(B); _, lab = csgraph.connected_components(sparse.coo_matrix((np.ones(len(A), "u1"), (A, B)), shape=(len(u), len(u))), directed=False)
    return ((u // 1000000) - 100000 + .5) * pas, ((u % 1000000) - 100000 + .5) * pas, hm, nb, lab


def cadre(P):
    """Le plus petit rectangle autour des cases : centre, axe long (unitaire), longueur, largeur."""
    import shapely
    r = shapely.MultiPoint(P).minimum_rotated_rectangle
    if r.geom_type != "Polygon": return None
    c = np.array(r.exterior.coords); e = c[1:3] - c[0:2]; l = np.hypot(*e.T); i = int(l[1] > l[0]); return np.array(r.centroid.coords[0]), e[i] / max(l[i], 1e-6), float(l[i]) + .5, float(l[1 - i]) + .5


def decoupe(P, tour=0):
    """Sépare les bateaux amarrés bout à bout ou à couple : coupe là où l'amas se resserre. Rend une liste d'indices."""
    q = cadre(P)
    if q is None or tour > 3: return [np.arange(len(P))]
    c, u, L, l = q; v = np.array([-u[1], u[0]]); pu = (P - c) @ u; pv = (P - c) @ v
    for t, autre, lim in ((pu, pv, LONG), (pv, pu, LARGE)):
        ext = t.max() - t.min() + .5
        if ext <= lim: continue
        k = np.floor((t - t.min()) / .5).astype(int); nb = np.bincount(k); lisse = np.convolve(nb, np.ones(3) / 3, "same"); med = np.median(nb[nb > 0]); bas = np.nonzero(lisse[6:-6] <= .34 * med)[0] + 6      # jamais à moins de 3 m d'un bout
        if len(bas):
            m = bas[np.argmin(lisse[bas])]; g = k <= m; a, b = np.nonzero(g)[0], np.nonzero(~g)[0]
            if len(a) > 8 and len(b) > 8: return [a[i] for i in decoupe(P[a], tour + 1)] + [b[i] for i in decoupe(P[b], tour + 1)]
    return [np.arange(len(P))]


def bateaux():
    import shapely
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy import ndimage as ndi
    EAUX = eaux(); ponts = franchissements(); T = []; t0 = time.time()
    for n in CARRES:
        b = np.array(CADRES[n], float) - [*O, *O]; bx = shapely.box(*b); tr = from_origin(b[0], b[3], .5, .5); M = np.zeros((1000, 1000), "u1")
        for i, (_, _, g) in enumerate(EAUX):
            gi = g.intersection(bx)
            if gi.area > 50: M[rasterize([(gi, 1)], out_shape=M.shape, transform=tr).astype(bool)] = i + 1
        if not M.any(): continue
        pi = ponts.intersection(bx)
        if pi.area > 1: M[rasterize([(pi, 1)], out_shape=M.shape, transform=tr).astype(bool)] = 0
        d = ndi.distance_transform_edt(np.pad(M > 0, 1, constant_values=True))[1:-1, 1:-1] * .5; q = np.load(f"{W}{n}.npz"); i = np.clip(((q["x"] - b[0]) * 2).astype(int), 0, 999); j = np.clip(((b[3] - q["y"]) * 2).astype(int), 0, 999); k = (M[j, i] > 0) & (q["k"] != 9) & (q["h"] > .3) & (q["h"] < 30)
        if k.sum(): T.append(np.c_[q["x"][k], q["y"][k], q["h"][k], M[j, i][k], d[j, i][k], np.full(k.sum(), CARRES.index(n))])
    T = np.concatenate(T); print("  %d points au-dessus de l'eau · %.0f s" % (len(T), time.time() - t0), flush=True)
    x, y, hm, nb, lab = cases(T[:, 0], T[:, 1], T[:, 2]); P = np.c_[x, y]; o = np.argsort(lab, kind="stable"); bornes = np.r_[0, np.cumsum(np.bincount(lab))]
    import scipy.spatial as sp
    arbre = sp.cKDTree(T[:, :2]); out = []; refus = {"petit": 0, "rive": 0, "mince": 0, "fil": 0, "creux": 0, "deja": 0}

    def morceaux(I):                                                 # un amas trop large : un port, ses pontons et ses bateaux à couple. On sépare le haut (les bateaux) du bas (les pontons), en ne liant que les cases qui se touchent
        for J in decoupe(P[I]):
            K = I[J]; q = cadre(P[K])
            if q is None or q[3] <= LARGE: yield K; continue
            for m in (hm[K] > .8, hm[K] <= .8):
                if m.sum() < 8: continue
                _, _, _, _, l2 = cases(P[K][m][:, 0], P[K][m][:, 1], hm[K][m], lien=1)
                for e in range(l2.max() + 1): yield K[m][l2 == e]

    for a in range(len(bornes) - 1):
        I = o[bornes[a]:bornes[a + 1]]
        if len(I) < 16: refus["petit"] += 1; continue
        for K in morceaux(I):
            q = cadre(P[K])
            if q is None or len(K) < 16: refus["petit"] += 1; continue
            c, u, L, l = q; _, pres = arbre.query(P[K][::max(1, len(K) // 60)]); dr = T[pres, 4]; genre = int(np.bincount(T[pres, 3].astype(int)).argmax()) - 1; h = hm[K]; h95 = float(np.percentile(h, 95))
            if dr.max() < 2.2 or np.percentile(dr, 60) < 1.: refus["rive"] += 1; continue        # collé à la rive : un bord de quai, pas un bateau
            if l < 1.5 or L < 3.5: refus["mince"] += 1; continue
            if L / l > 9 or (l < 3.6 and h95 > 4.5 and L > 15): refus["fil"] += 1; continue      # un câble, une passerelle, une flèche de grue
            if len(K) * .25 / (L * l) < .33: refus["creux"] += 1; continue
            if any(np.hypot(c[0] - X, c[1] - Y) < R for X, Y, R in DEJA): refus["deja"] += 1; continue
            v = np.array([-u[1], u[0]]); pu = (P[K] - c) @ u; pv = (P[K] - c) @ v; n = int(np.clip(round(L / 1.25), 4, 28)); s = np.clip(((pu + L / 2) / L * n).astype(int), 0, n - 1); carre_ = CARRES[int(np.bincount(T[pres, 5].astype(int)).argmax())]; rvb = photo(carre_, P[K][:, 0], P[K][:, 1]); tr_ = []
            for e in range(n):
                m = s == e
                if not m.any(): tr_.append([0, 0, 0, 0, 0, 0]); continue
                tr_.append([round(float(pv[m].max() + pv[m].min()) / 2 * 10), round(float(pv[m].max() - pv[m].min() + .5) / 2 * 10), round(float(np.percentile(h[m], 90)) * 10), *np.median(rvb[m], 0).astype(int).tolist()])
            if np.mean([t[2] for t in tr_[:n // 3]]) < np.mean([t[2] for t in tr_[-(n // 3):]]): u = -u; tr_ = [[-t[0], *t[1:]] for t in tr_[::-1]]      # la timonerie à l'arrière : le haut du côté des u négatifs
            sorte = "ponton" if h95 < 1. else "bateau"; out.append({"s": sorte, "x": round(float(c[0]), 1), "y": round(float(c[1]), 1), "a": round(float(np.arctan2(u[1], u[0])), 3), "L": round(L, 1), "l": round(l, 1), "h": round(h95, 1), "e": EAUX[genre][0], "n": EAUX[genre][1], "t": tr_})
    json.dump(out, open(W + "bateaux.json", "w")); B = [q for q in out if q["s"] == "bateau"]
    print("  %d bateaux (dont %d de plus de 15 m, le plus long %.0f m) et %d pontons · refusés : %s" % (len(B), sum(q["L"] >= 15 for q in B), max(q["L"] for q in B), len(out) - len(B), refus)); import collections; print("  par nappe :", dict(collections.Counter(q["e"] for q in B)), "· %.0f s" % (time.time() - t0))


# ------------------------------------------------------------------ sur les voies ferrées
def trains():
    """Les trains vus par le LiDAR le long des voies (hors tramway), et les poteaux et portiques des caténaires (classe « sursol pérenne » près des voies)."""
    import shapely
    from shapely.ops import linemerge, substring
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    V = [shapely.transform(shapely.geometry.shape(f["geometry"]), lambda p: p[:, :2] - O) for f in json.load(open("data/jumeau/brut/voie_ferree.geojson"))["features"] if f["properties"].get("nature") in ("Voie ferrée principale", "Voie de service") and f["properties"].get("position_par_rapport_au_sol") in ("0", 0)]
    Lg = [g for g in shapely.get_parts(linemerge(shapely.union_all(V))) if g.length > 20]; A = shapely.STRtree(Lg); pres = shapely.union_all(V).buffer(1.9); large = shapely.union_all(V).buffer(9); T = []; Q = []; t0 = time.time()
    for n in CARRES:
        b = np.array(CADRES[n], float) - [*O, *O]; bx = shapely.box(*b); g = pres.intersection(bx)
        if g.area < 50: continue
        tr = from_origin(b[0], b[3], .5, .5); M = rasterize([(g, 1), ], out_shape=(1000, 1000), transform=tr).astype(bool); M9 = rasterize([(large.intersection(bx), 1)], out_shape=(1000, 1000), transform=tr).astype(bool); q = np.load(f"{W}{n}.npz"); i = np.clip(((q["x"] - b[0]) * 2).astype(int), 0, 999); j = np.clip(((b[3] - q["y"]) * 2).astype(int), 0, 999)
        k = M[j, i] & np.isin(q["k"], (1, 67)) & (q["h"] > 1.8) & (q["h"] < 5.2); T.append(np.c_[q["x"][k], q["y"][k], q["h"][k], q["z"][k] - q["h"][k], np.full(k.sum(), CARRES.index(n))])
        k = M9[j, i] & (q["k"] == 64) & (q["h"] > 3.5) & (q["h"] < 14); Q.append(np.c_[q["x"][k], q["y"][k], q["h"][k], q["z"][k] - q["h"][k]])
    T = np.concatenate(T); Q = np.concatenate(Q); x, y, hm, nb, lab = cases(T[:, 0], T[:, 1], T[:, 2], lien=4); P = np.c_[x, y]; import scipy.spatial as sp; arbre = sp.cKDTree(T[:, :2]); R = []; refus = {"court": 0, "bas": 0, "troue": 0}
    for a in range(lab.max() + 1):
        K = np.nonzero(lab == a)[0]
        if len(K) < 60: continue
        c = shapely.Point(P[K].mean(0)); l = Lg[A.nearest(c)]; s_ = shapely.line_locate_point(l, shapely.points(P[K])); d = shapely.distance(l, shapely.points(P[K])); ok = d < 1.9; s_ = s_[ok]; h = hm[K][ok]
        if len(s_) < 60 or s_.max() - s_.min() < 12: refus["court"] += 1; continue
        s0, s1 = float(s_.min()), float(s_.max()); plein = len(np.unique((s_ - s0).astype(int))) / (s1 - s0 + 1); h90 = float(np.percentile(h, 90))
        if h90 < 3.1: refus["bas"] += 1; continue                   # un wagon plat, une voiture sur un passage, un quai
        if plein < .8: refus["troue"] += 1; continue
        ligne = shapely.simplify(substring(l, s0, s1), .15); pts = np.array(ligne.coords); _, pr = arbre.query(P[K][ok][::max(1, ok.sum() // 80)]); sol = float(np.median(T[pr, 3])); carre_ = CARRES[int(np.bincount(T[pr, 4].astype(int)).argmax())]
        m = max(1, int(round((s1 - s0) / 6))); mil = [substring(l, s0 + (e + .5) * (s1 - s0) / m, s0 + (e + .5) * (s1 - s0) / m).coords[0] for e in range(m)]; rvb = photo(carre_, *np.array(mil).T)
        R.append({"p": [[round(float(u), 1), round(float(v), 1)] for u, v in pts], "L": round(s1 - s0, 1), "h": round(h90, 1), "z": round(sol, 2), "c": rvb.astype(int).tolist()})
    x, y, hm, nb, lab = cases(Q[:, 0], Q[:, 1], Q[:, 2], lien=2); P = np.c_[x, y]; arbre = sp.cKDTree(Q[:, :2]); po = []; pq = []; voies = shapely.union_all(V)
    for a in range(lab.max() + 1):
        K = np.nonzero(lab == a)[0]
        if len(K) < 3: continue
        q = cadre(P[K]) if len(K) > 3 else None; h = float(np.percentile(hm[K], 95)); _, pr = arbre.query(P[K].mean(0)); sol = round(float(Q[pr, 3]), 2)
        if h < 5 or h > 12: continue
        if q is None or q[2] < 4: c = P[K].mean(0); pv = shapely.ops.nearest_points(voies, shapely.Point(c))[0]; d = np.hypot(pv.x - c[0], pv.y - c[1]); po.append([round(float(c[0]), 1), round(float(c[1]), 1), sol, round(h, 1), round(float(np.arctan2(pv.y - c[1], pv.x - c[0])), 2), round(float(min(d, 4.5)), 1)]) if .8 < d < 7 else None      # le bras va vers la voie la plus proche
        elif q[3] < 2.5 and q[2] < 60: c, u, L, l = q; pq.append([round(float(c[0] - u[0] * L / 2), 1), round(float(c[1] - u[1] * L / 2), 1), round(float(c[0] + u[0] * L / 2), 1), round(float(c[1] + u[1] * L / 2), 1), sol, round(h, 1)])
    json.dump({"trains": R, "poteaux": po, "portiques": pq}, open(W + "trains.json", "w"))
    print("  %d trains, %.0f m en tout (de %.0f à %.0f m) · refusés : %s · %d poteaux, %d portiques · %.0f s" % (len(R), sum(q["L"] for q in R), min(q["L"] for q in R), max(q["L"] for q in R), refus, len(po), len(pq), time.time() - t0))


# ------------------------------------------------------------------ statues et œuvres d'art
SANS = {"mural", "graffiti", "street_art", "mosaic", "painting", "photo", "tilework", "relief", "azulejo", "stained_glass"}; PLAQUES = {"plaque", "stolperstein", "blue_plaque", "ghost_bike", "bench"}


def oeuvres():
    """Statues, sculptures, installations et monuments commémoratifs d'OpenStreetMap, avec leur hauteur relevée au LiDAR quand il les voit."""
    import rasterio, shapely
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 2154, always_xy=True); E = json.load(open("data/jumeau/brut/mobilier/osm.json"))["elements"]; out = []; vus = set()
    if os.path.exists("data/jumeau/brut/mobilier/osm_lieux.json"): E = E + [e for e in json.load(open("data/jumeau/brut/mobilier/osm_lieux.json"))["elements"] if e.get("tags", {}).get("historic") == "monument" or e.get("tags", {}).get("name") in LIEUX]      # monuments et lieux connus (telechargement/mobilier.py)
    mnt = rasterio.open(D + "MNT_nantes.tif"); mns = rasterio.open(D + "MNS_nantes.tif"); cache = {}; bilan = {"mesurée": 0, "type": 0, "sur un bâtiment": 0}
    for e in E:
        t = e.get("tags", {}); art = t.get("tourism") == "artwork"; mem = t.get("historic") == "memorial"; lieu = t.get("historic") == "monument" or t.get("name") in LIEUX
        if not (art or mem or lieu) or not t.get("name"): continue
        sorte = t.get("artwork_type") or (t.get("memorial") if mem else None) or ("memorial" if mem else "monument" if t.get("historic") == "monument" else "fountain" if t.get("amenity") == "fountain" else "attraction" if lieu else "sculpture")
        if sorte in SANS or sorte in PLAQUES: continue
        b = e.get("bounds"); lo, la = (e["lon"], e["lat"]) if "lon" in e else ((b["minlon"] + b["maxlon"]) / 2, (b["minlat"] + b["maxlat"]) / 2) if b else (e.get("center", {}).get("lon"), e.get("center", {}).get("lat"))      # un objet dessiné en surface : le milieu de son cadre
        if lo is None or e["type"] == "relation": continue          # une œuvre en plusieurs morceaux : son milieu ne dit rien
        tour = None
        if b and e.get("geometry"):
            g = np.array([tr.transform(c["lon"], c["lat"]) for c in e["geometry"]]) - O; l = float(np.hypot(*(g.max(0) - g.min(0))))
            if l > 60 and t.get("name") not in LIEUX: continue                                    # une emprise de plus de 60 m n'est pas un objet : son milieu ne dit rien
            if l > 6: tour = [round(float(v), 1) for v in g.ravel()]
        X, Y = tr.transform(lo, la); n = next((k for k in CARRES if CADRES[k][0] <= X < CADRES[k][2] and CADRES[k][1] <= Y < CADRES[k][3]), None)
        if n is None or (t["name"], round(X / 3), round(Y / 3)) in vus: continue
        vus.add((t["name"], round(X / 3), round(Y / 3)))
        if n not in cache: q = np.load(f"{W}{n}.npz"); G = [shapely.geometry.shape(f["geometry"]) for f in json.load(open(f"{D}{n}_emprises.geojson"))["features"]]; cache[n] = (q["x"], q["y"], q["h"], q["k"], shapely.union_all(G) if G else shapely.Polygon())
        x, y, h, k, bati = cache[n]; sol = float(next(mnt.sample([(X, Y)]))[0]); px, py = X - O[0], Y - O[1]; m = (np.hypot(x - px, y - py) < 2.2) & np.isin(k, (1, 64, 67)) & (h > .6) & (h < 16); dessus = bati.distance(shapely.Point(X, Y)) < .8; haut = None
        if t.get("name") in LIEUX or sorte == "monument": dessus = False      # un lieu choisi : on le dessine, même si la carte en a fait une emprise
        connue = None
        try: connue = float(str(t.get("height", "")).replace(",", ".").replace("m", "")) if sorte == "monument" else None
        except ValueError: pass
        if dessus: sol = float(max(v[0] for v in mns.sample([(X + a, Y + b) for a in (-.5, 0, .5) for b in (-.5, 0, .5)]))) - 2.4; bilan["sur un bâtiment"] += 1      # une statue de façade ou d'attique : son sommet est celui que voit le LiDAR
        elif connue: haut = connue; bilan["type"] += 1
        elif m.sum() >= 6: haut = round(float(np.percentile(h[m], 97)), 1); bilan["mesurée"] += 1
        else: bilan["type"] += 1
        out.append({"n": t["name"], "s": sorte, "x": round(px, 1), "y": round(py, 1), "z": round(sol, 2), "h": haut, "b": dessus, "de": t.get("artist_name", "").replace(";", ", ") or None, "an": (t.get("start_date") or "")[:4] or None, "m": t.get("material") or None, "w": t.get("wikidata") or None, "o": f"{e['type']}/{e['id']}", "hs": bool(connue and haut == connue) or None, "c": tour})
    json.dump(out, open(W + "oeuvres.json", "w"), ensure_ascii=False); import collections
    print("  %d œuvres et monuments · hauteur %s · %s" % (len(out), bilan, dict(collections.Counter(q["s"] for q in out).most_common(8))))


# ------------------------------------------------------------------ les constructions absentes de la carte
def abris():
    """Ce que le LiDAR classe « bâtiment » hors de toutes les emprises (à 1 m près) : on garde les parties larges d'au moins 2 m et de 10 m² ou plus, en prismes à toit plat.
    Ni les débords de toit (trop minces), ni ce qui flotte (déjà pris par « bateaux »)."""
    import shapely, rasterio.features as rf
    from scipy import ndimage as ndi
    G = []; t0 = time.time()
    for n in CARRES: G += [shapely.geometry.shape(f["geometry"]) for f in json.load(open(f"{D}{n}_emprises.geojson"))["features"]]
    A = shapely.STRtree(shapely.buffer(shapely.transform(np.array(G), lambda p: p[:, :2] - O), 1.)); eau = shapely.union_all([g for _, _, g in eaux()]); shapely.prepare(eau); T = []
    for n in CARRES:
        q = np.load(f"{W}{n}.npz"); k = (q["k"] == 6) & (q["h"] > 1.8) & (q["h"] < 45)
        if k.sum() < 50: continue
        P = shapely.points(q["x"][k], q["y"][k]); m = np.ones(k.sum(), bool); m[A.query(P, predicate="within")[0]] = False; m[m] = ~shapely.contains(eau, P[m]); T.append(np.c_[q["x"][k][m], q["y"][k][m], q["h"][k][m], (q["z"][k] - q["h"][k])[m], np.full(m.sum(), CARRES.index(n))])
    T = np.concatenate(T); x, y, hm, nb, lab = cases(T[:, 0], T[:, 1], T[:, 2], lien=1); o = np.argsort(lab, kind="stable"); bornes = np.r_[0, np.cumsum(np.bincount(lab))]; import scipy.spatial as sp; arbre = sp.cKDTree(T[:, :2]); R = []; refus = {"petit": 0, "mince": 0}
    for a in range(len(bornes) - 1):
        K = o[bornes[a]:bornes[a + 1]]
        if len(K) < 40: refus["petit"] += 1; continue
        i = np.round((x[K] - x[K].min()) * 2).astype(int) + 3; j = np.round((y[K].max() - y[K]) * 2).astype(int) + 3; M = np.zeros((j.max() + 4, i.max() + 4), bool); M[j, i] = True; H = np.zeros(M.shape, "f4"); H[j, i] = hm[K]
        M2 = ndi.binary_opening(ndi.binary_closing(M, iterations=1), structure=np.ones((3, 3)), iterations=2)      # ne garde que ce qui fait 2 m de large
        if M2.sum() < 40: refus["mince"] += 1; continue
        L2, nl = ndi.label(M2)
        for e in range(1, nl + 1):
            m = L2 == e
            if m.sum() < 40: continue
            g = max((shapely.geometry.shape(sh) for sh, v in rf.shapes(m.astype("u1"), mask=m) if v == 1), key=lambda g: g.area); g = shapely.simplify(shapely.Polygon(g.exterior), 1.2)
            if g.is_empty or g.area < 40 or not g.is_valid: continue
            c = np.array(g.exterior.coords[:-1]); X = x[K].min() + (c[:, 0] - 3) / 2 - .25; Y = y[K].max() - (c[:, 1] - 3) / 2 + .25; hh = H[m & M]; ct = (float(X.mean()), float(Y.mean())); _, pr = arbre.query(ct); jj, ii = np.nonzero(m & M)
            px = x[K].min() + (ii - 3) / 2; py = y[K].max() - (jj - 3) / 2; rvb = np.median(photo(CARRES[int(T[pr, 4])], px[::3], py[::3]), 0).astype(int).tolist()
            R.append([round(float(T[pr, 3]), 1), round(float(np.percentile(hh, 80)), 1), *rvb, [round(float(v), 1) for p_ in zip(X, Y) for v in p_]])
    json.dump(R, open(W + "abris.json", "w")); S = np.array([shapely.Polygon(np.array(q[5]).reshape(-1, 2)).area for q in R])
    print("  %d constructions absentes de la carte, %.1f ha (de %.0f à %.0f m², médiane %.0f m² ; hauteur médiane %.1f m) · refusées : %s · %.0f s" % (len(R), S.sum() / 1e4, S.min(), S.max(), np.median(S), np.median([q[1] for q in R]), refus, time.time() - t0))


# ------------------------------------------------------------------ dans les cimetières
def cimetieres():
    import urllib.request
    u = "https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=BDTOPO_V3:cimetiere&SRSNAME=EPSG:2154&BBOX=351200,6685000,360200,6694000,EPSG:2154&OUTPUTFORMAT=application/json&COUNT=500"
    b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python"}), timeout=90).read(); n = len(json.loads(b)["features"]); assert 10 < n < 500, n; open("data/jumeau/brut/cimetieres.geojson", "wb").write(b); print("  %d cimetières, %d Ko" % (n, len(b) / 1024))


def tombes():
    """tombes.bin : ce qui dépasse du sol dans les cimetières, en petits volumes de 2,4 m au plus, chacun à sa place, avec sa hauteur et la teinte de la photo aérienne.
    Les dalles plates sont comptées comme du sol par le LiDAR : seuls les monuments hauts d'au moins 30 cm ressortent.
    Fichier (gzip) : « TOM1 », nombre ; puis par colonnes : x, y (Int16, pas de 20 cm, depuis le centre), sol (Int16, cm), cap (Uint8, 256 pour un demi-tour), longueur, largeur, hauteur (Uint8, dm), rouge, vert, bleu."""
    import gzip, shapely, struct
    G = [(f["properties"].get("toponyme"), shapely.transform(shapely.geometry.shape(f["geometry"]), lambda p: p[:, :2] - O)) for f in json.load(open("data/jumeau/brut/cimetieres.geojson"))["features"]]; R = []; t0 = time.time(); bilan = []
    for nom, g in G:
        shapely.prepare(g); T = []
        for n in CARRES:
            b = np.array(CADRES[n], float) - [*O, *O]
            if not g.intersects(shapely.box(*b)): continue
            q = np.load(f"{W}{n}.npz"); k = np.isin(q["k"], (1, 6, 64, 67)) & (q["h"] > .3) & (q["h"] < 7); k[k] = shapely.contains(g, shapely.points(q["x"][k], q["y"][k])); T.append(np.c_[q["x"][k], q["y"][k], q["h"][k], q["z"][k] - q["h"][k], np.full(k.sum(), CARRES.index(n))])
        if not T or sum(len(t) for t in T) < 200: continue
        T = np.concatenate(T); x, y, hm, nb, lab = cases(T[:, 0], T[:, 1], T[:, 2], lien=1); P = np.c_[x, y]; import scipy.spatial as sp; arbre = sp.cKDTree(T[:, :2]); o = np.argsort(lab, kind="stable"); bornes = np.r_[0, np.cumsum(np.bincount(lab))]; n0 = len(R)
        for a in range(len(bornes) - 1):
            K = o[bornes[a]:bornes[a + 1]]
            if len(K) < 3: continue
            q = cadre(P[K]) if len(K) > 3 else None
            if q is None: continue
            c, u, L, l = q; v = np.array([-u[1], u[0]]); pu = (P[K] - c) @ u; pv = (P[K] - c) @ v; nu = max(1, int(np.ceil(L / 2.4))); nv = max(1, int(np.ceil(l / 2.4))); cu = np.clip(((pu + L / 2) / L * nu).astype(int), 0, nu - 1); cv = np.clip(((pv + l / 2) / l * nv).astype(int), 0, nv - 1)
            for e in np.unique(cu * nv + cv):
                m = cu * nv + cv == e
                if m.sum() < 3: continue
                a0, a1, b0, b1 = pu[m].min() - .25, pu[m].max() + .25, pv[m].min() - .25, pv[m].max() + .25; ct = c + u * (a0 + a1) / 2 + v * (b0 + b1) / 2; h = float(np.percentile(hm[K][m], 90)); _, pr = arbre.query(ct); R.append((ct[0], ct[1], T[pr, 3], np.arctan2(u[1], u[0]) % np.pi, a1 - a0, b1 - b0, h, int(T[pr, 4])))
        bilan.append((nom or "sans nom", len(R) - n0))
    R = np.array(R); rvb = np.zeros((len(R), 3), "u1")
    for i in np.unique(R[:, 7].astype(int)): m = R[:, 7] == i; rvb[m] = photo(CARRES[i], R[m, 0], R[m, 1])
    cols = [np.round(R[:, 0] * 5).astype("<i2"), np.round(R[:, 1] * 5).astype("<i2"), np.round(R[:, 2] * 100).astype("<i2"), np.round(R[:, 3] / np.pi * 256).astype(int).astype("u1"), *(np.clip(np.round(R[:, k] * 10), 1, 255).astype("u1") for k in (4, 5, 6)), rvb[:, 0], rvb[:, 1], rvb[:, 2]]
    b = struct.pack("<2I", 0x314D4F54, len(R)) + b"".join(c.tobytes() for c in cols); open(C + "tombes.bin", "wb").write(gzip.compress(b, 9, mtime=0))
    print("  tombes.bin %d Ko · %d volumes dans %d cimetières (hauteur médiane %.1f m, au plus %.1f m) · %s · %.0f s" % (os.path.getsize(C + "tombes.bin") / 1024, len(R), len(bilan), np.median(R[:, 6]), R[:, 6].max(), sorted(bilan, key=lambda q: -q[1])[:6], time.time() - t0))


# ------------------------------------------------------------------ les terrains de sport, les pistes, les gradins, les bassins
SPORTS = ["", "soccer", "tennis", "basketball", "multi", "handball", "rugby_union", "boules", "table_tennis", "skateboard", "american_football", "athletics", "gymnastics"]
SOLS = {"grass": (78, 112, 56), "artificial_turf": (52, 118, 62), "asphalt": (98, 98, 100), "concrete": (150, 148, 142), "tartan": (160, 72, 58), "clay": (188, 98, 58), "acrylic": (62, 110, 92), "compacted": (196, 178, 140), "gravel": (176, 168, 150), "fine_gravel": (196, 178, 140), "sand": (214, 196, 150), "dirt": (150, 120, 88), "paving_stones": (150, 148, 142), "wood": (150, 112, 76), "metal": (120, 122, 124)}
DEJA_TERRAINS = {107666536}                                        # le terrain du stade Marcel-Saupin, modelé à part (cartes/jumeau/blender_ville.py)


def terrains():
    """Chaque terrain de plein air : son emprise d'OpenStreetMap, le rectangle qui l'entoure quand il en est un, le niveau du sol au LiDAR, sa teinte (celle de son revêtement, sinon celle de la photo aérienne).
    Écartés : ce qui est sous un toit (gymnases, piscines couvertes), les bassins des jardins privés, ce qui est en pente de plus de 1,5 m."""
    import rasterio, shapely
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 2154, always_xy=True); E = json.load(open("data/jumeau/brut/mobilier/osm_plat.json"))["elements"]; mnt = rasterio.open(D + "MNT_nantes.tif"); mns = rasterio.open(D + "MNS_nantes.tif"); G = []; out = []; bilan = {}
    for n in CARRES: G += [shapely.geometry.shape(f["geometry"]) for f in json.load(open(f"{D}{n}_emprises.geojson"))["features"]]
    A = shapely.STRtree(shapely.transform(np.array(G), lambda p: p[:, :2] - O)); xy = lambda g: np.array([tr.transform(q["lon"], q["lat"]) for q in g]) - O
    def note(k): bilan[k] = bilan.get(k, 0) + 1
    pris = []
    for e in sorted(E, key=lambda e: e["type"] != "relation"):
        t = e.get("tags", {}); genre = t.get("leisure") or t.get("man_made"); sp = (t.get("sport") or "").split(";")
        if genre not in ("pitch", "track", "bleachers", "swimming_pool") or e["id"] in DEJA_TERRAINS or t.get("indoor") == "yes" or t.get("covered") == "yes" or t.get("location") == "indoor": continue
        if genre == "swimming_pool" and (t.get("access") in ("private", "customers", "no") or not (t.get("name") or t.get("access") == "yes")): continue      # les bassins des jardins : on ne garde que les bassins publics, nommés
        sport = "multi" if "multi" in sp or (len(sp) > 1 and {"basketball", "handball"} & set(sp)) else sp[0] if sp[0] in SPORTS else ""; pol = None; trous = []
        if e["type"] == "node":
            if sport != "table_tennis": continue
            c = xy([e])[0]; pol = shapely.box(c[0] - 1.37, c[1] - .76, c[0] + 1.37, c[1] + .76)      # une table de ping-pong : sa place seule est connue, pas son sens
        elif e["type"] == "way":
            P = xy(e["geometry"]); ferme = len(P) > 3 and np.allclose(P[0], P[-1])
            if genre == "track" and (not ferme or t.get("area") != "yes"): pol = shapely.LineString(P).buffer(float(t.get("width", 0) or (3.7 if "running" in sp or not ferme else 6.1)) / 2, cap_style="flat")      # une piste dessinée par son axe : largeur écrite, sinon supposée
            elif ferme: pol = shapely.Polygon(P)
        else:
            R = [shapely.Polygon(xy(m["geometry"])) for m in e.get("members", []) if m.get("role") in ("outer", "inner") and len(m.get("geometry", [])) > 3 and m["geometry"][0] == m["geometry"][-1]]; ro = [m.get("role") for m in e.get("members", []) if m.get("role") in ("outer", "inner") and len(m.get("geometry", [])) > 3 and m["geometry"][0] == m["geometry"][-1]]
            ext = [r for r, k in zip(R, ro) if k == "outer"]; pol = shapely.difference(shapely.union_all(ext), shapely.union_all([r for r, k in zip(R, ro) if k == "inner"])) if ext else None
        if pol is None or pol.is_empty: note("sans contour"); continue
        pol = shapely.make_valid(pol); pol = max(pol.geoms, key=lambda g: g.area) if hasattr(pol, "geoms") else pol
        if pol.geom_type != "Polygon" or pol.area < 2: note("sans contour"); continue
        c = pol.centroid; n = next((k for k in CARRES if CADRES[k][0] <= c.x + O[0] < CADRES[k][2] and CADRES[k][1] <= c.y + O[1] < CADRES[k][3]), None)
        if n is None: continue
        if sum(pol.intersection(A.geometries[i]).area for i in A.query(pol)) > .4 * pol.area: note("sous un toit"); continue
        if any(g == genre and pol.intersection(p_).area > .6 * min(pol.area, p_.area) for g, p_ in pris): note("en double"); continue      # la même piste dessinée deux fois dans OpenStreetMap
        pris.append((genre, pol))
        x0, y0, x1, y1 = pol.bounds; pas = max(.5, min(3., (x1 - x0) / 12)); gx, gy = np.meshgrid(np.arange(x0, x1 + pas, pas), np.arange(y0, y1 + pas, pas)); m = shapely.contains_xy(pol, gx, gy); px, py = (gx[m], gy[m]) if m.sum() > 2 else (np.array([c.x]), np.array([c.y]))
        zs = np.array([v[0] for v in mnt.sample(list(zip(px + O[0], py + O[1])))]); zh = np.array([v[0] for v in mns.sample(list(zip(px + O[0], py + O[1])))]); bon = zs > -50
        if not bon.any(): continue
        pente = float(np.percentile(zs[bon], 95) - np.percentile(zs[bon], 5))
        if pente > (4. if genre == "bleachers" or sport == "skateboard" else 1.5): note("en pente"); print("    en pente :", genre, sport, t.get("name", ""), round(c.x), round(c.y), "%.1f m" % pente); continue
        z = float(np.percentile(zs[bon], 20 if genre == "bleachers" else 98)); couvert = float(np.mean(zh[bon] - zs[bon] > 2.5)); s = t.get("surface") or ("grass" if sport in ("soccer", "rugby_union", "american_football") else "compacted" if sport == "boules" else "tartan" if genre == "track" else "concrete" if sport == "skateboard" else "")
        if genre == "swimming_pool": col = (74, 150, 170)
        elif s in SOLS and (s in ("grass", "artificial_turf", "clay", "compacted", "gravel", "fine_gravel", "sand", "dirt") or couvert > .3): col = SOLS[s]      # un revêtement à la teinte sûre, ou un terrain sous les arbres dont la photo ne montre que le feuillage
        elif couvert > .3: col = (120, 118, 112)
        else: col = tuple(int(v) for v in np.median(photo(n, px, py), 0))      # un sol peint : sa teinte est celle de la photo aérienne
        r = pol.minimum_rotated_rectangle; q = np.array(r.exterior.coords)[:4]; a, b = q[1] - q[0], q[2] - q[1]; a, b = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a); L, l = float(np.hypot(*a)), float(np.hypot(*b)); droit = pol.area / max(r.area, .1) > .86 and genre in ("pitch", "bleachers") and not pol.interiors
        tour = [round(float(v), 1) for v in np.array(shapely.simplify(pol, .15).exterior.coords)[:-1].ravel()]; tr_ = [[round(float(v), 1) for v in np.array(i.coords)[:-1].ravel()] for i in shapely.simplify(pol, .15).interiors]
        d = {"g": genre, "s": sport, "x": round(float(q.mean(0)[0]), 1), "y": round(float(q.mean(0)[1]), 1), "z": round(z, 2), "c": list(col), "sol": s or None, "n": t.get("name"), "o": f"{e['type']}/{e['id']}", "pt": e["type"] == "node" or None}
        if sport == "multi" and L > 70: d["s"] = "soccer"
        if droit: d.update(a=round(float(np.arctan2(a[1], a[0])), 3), L=round(L, 1), l=round(l, 1))
        else: d.update(t=tour, tr=tr_ or None)
        if genre == "bleachers":                                     # la hauteur des gradins est celle que voit le LiDAR, et leur côté haut aussi
            d["h"] = round(float(max(.8, min(8., np.percentile((zh - zs)[bon], 90)))), 1)
            if droit: nb = b / l; m_ = q.mean(0); cote = [float(np.mean([v[0] for v in mns.sample([tuple(m_ + s_ * nb * l * .35 + a / L * u_ + O) for u_ in np.linspace(-L * .4, L * .4, 9)])])) for s_ in (-1, 1)]; d["d"] = 1 if cote[1] >= cote[0] else -1; d["nb"] = [round(float(v), 3) for v in nb]
        out.append({k: v for k, v in d.items() if v is not None}); note(genre + (" " + sport if sport else ""))
    json.dump(out, open(W + "terrains.json", "w"), ensure_ascii=False); print("  %d terrains, pistes, gradins et bassins · %s" % (len(out), dict(sorted(bilan.items(), key=lambda q: -q[1]))))


# ------------------------------------------------------------------ le fichier de la page
PLAFOND = {"bust": 4.5, "stele": 4., "stone": 3., "inscription": 3., "statue": 12.}; DEJA_OEUVRES = {"Les Anneaux"}
LIEUX = {"Miroir d'eau", "Le Dragon"}                             # lieux connus qui ne sont ni une œuvre ni un monument dans OpenStreetMap, et que la page dessine


def ecrit():
    """objets.json : tout ce qui précède, allégé. Les œuvres posées sur un bâtiment (plaques, bustes de façade, statues d'attique) n'y sont pas : rien ne dit à quelle hauteur du mur elles se trouvent."""
    B = json.load(open(W + "bateaux.json")); T = json.load(open(W + "trains.json")); Œ = json.load(open(W + "oeuvres.json")); G = {"loire": 0, "sevre": 1, "calme": 2}
    bat = [[int(q["s"] == "ponton"), q["x"], q["y"], q["a"], q["L"], q["l"], q["h"], G[q["e"]], q["n"] or 0, [v for t in q["t"] for v in t]] for q in B]
    oe = [{k: v for k, v in q.items() if v not in (None, False) and k != "b"} for q in Œ if not q["b"] and not q["n"].startswith("Plaque") and q["n"] not in DEJA_OEUVRES]
    for q in oe:
        if q.get("h") and not q.get("hs") and q["h"] > PLAFOND.get(q["s"], 16): del q["h"]      # le LiDAR a pris un arbre ou un mât voisin
    out = {"lisez_moi": "Écrit par app/scripts/jumeau_objets.py. Repère : x est, y nord, mètres depuis le centre ; altitudes NGF. bateaux : [ponton, x, y, cap, longueur, largeur, hauteur, nappe (0 Loire, 1 Sèvre, 2 niveau fixe), niveau, tranches de l'arrière à l'avant (écart, demi-largeur, hauteur en dm ; rouge, vert, bleu)]. abris : [sol, hauteur, rouge, vert, bleu, contour x, y…]. terrains : g genre, s sport, x y z centre et sol, c teinte, puis soit a L l (cap, longueur, largeur d'un rectangle), soit t (contour x, y…) et tr (trous).", "vol": "mars et avril 2024", "bateaux": bat, "trains": T["trains"], "poteaux": T["poteaux"], "portiques": T["portiques"], "oeuvres": oe, "abris": json.load(open(W + "abris.json")), "terrains": json.load(open(W + "terrains.json")) if os.path.exists(W + "terrains.json") else []}
    json.dump(out, open(C + "objets.json", "w"), ensure_ascii=False, separators=(",", ":")); print("  objets.json %d Ko · %d bateaux, %d pontons, %d trains, %d poteaux, %d portiques, %d œuvres (dont %d à la hauteur mesurée), %d constructions absentes de la carte" % (os.path.getsize(C + "objets.json") / 1024, sum(1 for b in bat if not b[0]), sum(b[0] for b in bat), len(T["trains"]), len(T["poteaux"]), len(T["portiques"]), len(oe), sum(1 for q in oe if q.get("h")), len(out["abris"])))


ETAPES = {"extrait": extrait, "bateaux": bateaux, "trains": trains, "oeuvres": oeuvres, "abris": abris, "cimetieres": cimetieres, "tombes": tombes, "terrains": terrains, "ecrit": ecrit}
if __name__ == "__main__":
    for e in sys.argv[1:] or ["extrait"]: print(e, flush=True); ETAPES[e]()
