"""Ce que le LiDAR voit et que la maquette ne dessinait pas : bateaux et pontons, trains, poteaux des voies, statues et œuvres d'art.
    .venv/bin/python -I app/scripts/jumeau_objets.py extrait      data/jumeau/objets/<carré>.npz : les points du nuage qui ne sont ni sol, ni arbre, ni bâtiment connu (un quart d'heure)
    .venv/bin/python -I app/scripts/jumeau_objets.py bateaux      bateaux et pontons, sur l'eau de la maquette
    .venv/bin/python -I app/scripts/jumeau_objets.py trains       trains présents le jour du vol, poteaux des caténaires
    .venv/bin/python -I app/scripts/jumeau_objets.py oeuvres      statues et œuvres d'art d'OpenStreetMap, avec leur hauteur au LiDAR
    .venv/bin/python -I app/scripts/jumeau_objets.py tri          après « abris » : retire les faux volumes (auvents pleins jusqu'au sol, débords de toit)
    .venv/bin/python -I app/scripts/jumeau_objets.py abris        constructions que le LiDAR classe « bâtiment » et qu'aucune emprise de la carte ne couvre : abris, auvents, hangars, tribunes
    .venv/bin/python -I app/scripts/jumeau_objets.py cimetieres   télécharge le contour des cimetières (BD TOPO de l'IGN, 44 Ko) dans data/jumeau/brut/cimetieres.geojson
    .venv/bin/python -I app/scripts/jumeau_objets.py tombes       app/site/jumeau/couches/tombes.bin : chapelles, stèles et tombes hautes des cimetières (contours : BD TOPO, data/jumeau/brut/cimetieres.geojson)
    .venv/bin/python -I app/scripts/jumeau_objets.py terrains     terrains de sport, pistes, gradins et bassins de plein air d'OpenStreetMap (data/jumeau/brut/mobilier/osm_plat.json), posés sur le sol du LiDAR
    .venv/bin/python -I app/scripts/jumeau_objets.py repose       deux terrains de football qui s'enfonçaient, sans refaire les autres (« terrains » le fait aussi) ; puis « ecrit »
    .venv/bin/python -I app/scripts/jumeau_objets.py pontons      pontons et passerelles d'OpenStreetMap que « bateaux » a écartés parce qu'ils sont minces ou collés à la rive
    .venv/bin/python -I app/scripts/jumeau_objets.py clos         app/site/jumeau/couches/clos.bin : murs, grilles, clôtures et haies d'OpenStreetMap (data/jumeau/brut/mobilier/osm_clos.json), à la hauteur du LiDAR quand il les voit
    .venv/bin/python -I app/scripts/jumeau_objets.py clos_ponts   à la suite : ôte de clos.bin ce qui ressort d'un pont
    .venv/bin/python -I app/scripts/jumeau_objets.py clos_places  ôte de clos.bin les clôtures que les chantiers des places dessinent eux-mêmes (« clos » les écarte aussi)
    .venv/bin/python -I app/scripts/jumeau_objets.py jeux         jeux d'enfants : ce que le LiDAR voit dépasser du sol dans les aires de jeux d'OpenStreetMap
    .venv/bin/python -I app/scripts/jumeau_objets.py ecrit        app/site/jumeau/couches/objets.json, lu par objets.js
Repère des sorties : celui de la page, x vers l'est, y vers le nord, en mètres depuis le centre du cadre ; altitudes en mètres NGF.
Tout est réel par sa place et ses dimensions (vols LiDAR de mars et avril 2024) ; la forme est un modèle type, et la fiche de chaque objet le dit."""
import json, math, os, sys, time
import numpy as np
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D, releve
O = np.array([354500., 6688350.]); W = "data/jumeau/objets/"; C = "app/site/jumeau/couches/"; CARRES = [n for n in CADRES if os.path.exists(f"{W}{n}.npz") or os.path.exists(f"{D}{n}/arbres.json")]      # les carrés calculés


def extrait_un(n):
    import laspy, rasterio, shapely
    f = f"{W}{n}.npz"
    if os.path.exists(f): return n, 0
    b = CADRES[n]; L = laspy.read(releve(f"{D}{n}.las")); X, Y, Z, K = np.asarray(L.x), np.asarray(L.y), np.asarray(L.z), np.asarray(L.classification); k = (X >= b[0]) & (X < b[2]) & (Y >= b[1]) & (Y < b[3]) & np.isin(K, (1, 6, 9, 64, 67)); X, Y, Z, K = X[k], Y[k], Z[k], K[k]
    E = json.load(open(f"{D}{n}_emprises.geojson"))["features"]; G = shapely.union_all([shapely.geometry.shape(q["geometry"]) for q in E]).buffer(1.) if E else shapely.Polygon(); shapely.prepare(G); k = (K != 6) | ~shapely.contains(G, shapely.points(X, Y)); X, Y, Z, K = X[k], Y[k], Z[k], K[k]      # un bâtiment connu a déjà son modèle
    with rasterio.open(D + "MNT_metropole.vrt") as r: a = r.read(1, window=rasterio.windows.from_bounds(*b, r.transform)); t = r.window_transform(rasterio.windows.from_bounds(*b, r.transform))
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
# Ce que la règle de faux_bateau() ne peut pas voir, reconnu un par un sur la photo aérienne et la coupe du nuage (x, y, rayon, ce que c'est)
PAS_BATEAUX = [(-1673, -962, 6, "terre-plein sur pieux d'un chantier naval"), (-1657, -965, 4, "rampe inclinée d'un chantier naval"), (-1080, -1078, 4, "talus de la rive à Trentemoult"), (-332, -57, 4, "bout d'un appontement sur pieux"),
               (150, 271, 26, "ouvrage sur pieux le long de la rive nord de l'île"), (887, -762, 6, "ponton de service, sa cabane et sa passerelle"), (1063, -1015, 3, "passerelle d'accès à un bateau"), (1846, 856, 4, "bout de quai en béton"),
               (1956, 742, 6, "mur guide amont de l'écluse Saint-Félix"), (1646, 1065, 4, "bord du pont ferroviaire"), (-1111, -1071, 4, "abri d'une terrasse, à terre, à Trentemoult"), (4164, 672, 5, "branchages échoués contre un îlot"),
               (1540, 3117, 4, "buisson du bord de quai, sur l'Erdre"), (1542, 3089, 4, "buisson du bord de quai et garde-corps, sur l'Erdre")]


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


def faux_bateau(top, bas, L, l, lisse, sec, terre, mur, quai):
    """Ce qui trahit un objet fixe pris pour un bateau, ou None. Seuils réglés sur les 321 amas du premier relevé, regardés un par un sur la photo et la coupe du nuage.
    top : hauteur du dessus de chaque case au-dessus de l'eau voisine ; bas : part des points à moins de 1,8 m de l'eau ; lisse : part des cases à 20 cm du niveau médian ; sec : hauteur du sol au-dessus de l'eau la plus proche vue au LiDAR ;
    terre, mur : part des cases de niveau (35 cm près) avec un sol voisin, sur la terre ferme (à 4 m) ou au milieu de l'eau (à 2 m) ; quai : part de la longueur que suit en son milieu un ponton d'OpenStreetMap."""
    h20, h50, h95 = np.percentile(top, [20, 50, 95])
    if sec > 1.6: return "à sec"                                      # une cour, une ruelle, un toit que la nappe dessinée recouvre
    if h95 > 14 or (h50 > 4.5 and L < 40): return "trop haut"        # plus de la moitié de l'objet à plus de 4,5 m de l'eau : un quai, un portique, un tablier, un arbre, une tour
    if h20 > 3.4 + .05 * L and bas < .2: return "en l'air"             # presque tout est haut pour cette longueur, et rien ne descend à l'eau : une passerelle, un bout de treillis, un buisson de berge
    if (terre > .5 and h50 > 1.5) or (terre > .3 and h50 > 3.5): return "de niveau avec la rive"
    if mur > .55 and h50 > 2.1 and lisse > .7: return "dessus de mur"  # plat, et de niveau avec un sol relevé au milieu de l'eau : un mur guide, une estacade
    if quai > .85 and l < 4: return "passerelle d'OpenStreetMap"     # l'étape « pontons » la dessine
    return None


def bateaux():
    """Les amas du LiDAR au-dessus de l'eau : bateaux, et pontons (ce qui dépasse l'eau de moins d'un mètre, ou un pont plat le long d'un ponton d'OpenStreetMap). Ce qui touche la terre ou un ouvrage est écarté : voir faux_bateau()."""
    import rasterio, shapely
    from pyproj import Transformer
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy import ndimage as ndi
    EAUX = eaux(); ponts = franchissements(); T = []; E9 = []; t0 = time.time(); mnt = rasterio.open(D + "MNT_metropole.vrt"); toute = shapely.union_all([g for _, _, g in EAUX]); shapely.prepare(toute); tl = Transformer.from_crs(4326, 2154, always_xy=True)
    jetees = [shapely.LineString(np.array([tl.transform(g["lon"], g["lat"]) for g in e["geometry"]]) - O) for e in json.load(open("data/jumeau/brut/mobilier/osm_plat.json"))["elements"] if e.get("tags", {}).get("man_made") == "pier" and e["type"] == "way" and e["geometry"][0] != e["geometry"][-1]]
    for n in CARRES:
        b = np.array(CADRES[n], float) - [*O, *O]; bx = shapely.box(*b); tr = from_origin(b[0], b[3], .5, .5); M = np.zeros((1000, 1000), "u1")
        for i, (_, _, g) in enumerate(EAUX):
            gi = g.intersection(bx)
            if gi.area > 50: M[rasterize([(gi, 1)], out_shape=M.shape, transform=tr).astype(bool)] = i + 1
        if not M.any(): continue
        pi = ponts.intersection(bx)
        if pi.area > 1: M[rasterize([(pi, 1)], out_shape=M.shape, transform=tr).astype(bool)] = 0
        d = ndi.distance_transform_edt(np.pad(M > 0, 1, constant_values=True))[1:-1, 1:-1] * .5; q = np.load(f"{W}{n}.npz"); i = np.clip(((q["x"] - b[0]) * 2).astype(int), 0, 999); j = np.clip(((b[3] - q["y"]) * 2).astype(int), 0, 999); k = (M[j, i] > 0) & (q["k"] != 9) & (q["h"] > .3) & (q["h"] < 30)
        if k.sum(): T.append(np.c_[q["x"][k], q["y"][k], q["h"][k], M[j, i][k], d[j, i][k], np.full(k.sum(), CARRES.index(n)), q["z"][k]])
        k = q["k"] == 9; E9.append(np.c_[q["x"][k], q["y"][k], q["z"][k]][::5])
    T = np.concatenate(T); E9 = np.concatenate(E9); print("  %d points au-dessus de l'eau · %.0f s" % (len(T), time.time() - t0), flush=True)
    x, y, hm, nb, lab = cases(T[:, 0], T[:, 1], T[:, 2]); P = np.c_[x, y]; o = np.argsort(lab, kind="stable"); bornes = np.r_[0, np.cumsum(np.bincount(lab))]
    import scipy.spatial as sp
    arbre = sp.cKDTree(T[:, :2]); out = []; refus = {"petit": 0, "rive": 0, "mince": 0, "fil": 0, "creux": 0, "deja": 0}; faux = []; arbre9 = sp.cKDTree(E9[:, :2])
    cle = lambda x, y: (np.floor(x / .5).astype("i8") + 100000) * 1000000 + np.floor(y / .5).astype("i8") + 100000; case_ = np.searchsorted(cle(x, y), cle(T[:, 0], T[:, 1])); oc = np.argsort(case_, kind="stable"); bc = np.r_[0, np.cumsum(np.bincount(case_, minlength=len(x)))]      # les points de chaque case

    def indices(K, c, u, L, l):
        """Ce que faux_bateau() regarde, pour les cases K d'un amas de cadre (centre c, axe u, longueur L, largeur l)."""
        v = np.array([-u[1], u[0]]); z = [T[oc[bc[k]:bc[k + 1]], 6] for k in K]; top = np.array([q.max() for q in z]); z = np.concatenate(z)
        g = np.arange(-L / 2 - l - 5, L / 2 + l + 5, .5); X, Y = np.meshgrid(c[0] + g, c[1] + g); G = np.c_[X.ravel(), Y.ravel()]; m = (np.abs((G - c) @ u) < L / 2 + 5) & (np.abs((G - c) @ v) < l / 2 + 5); G = G[m]; zg = np.array([q[0] for q in mnt.sample(G + O)]); G, zg = G[zg > -50], zg[zg > -50]
        pres_ = (np.abs((G - c) @ u) < L / 2 + 3) & (np.abs((G - c) @ v) < l / 2 + 3); eau = float(np.percentile(zg[pres_], 5)); ferme = ~shapely.contains_xy(toute, *G.T)
        def niveau(qui, r):                                          # la part des cases dont le dessus, à plus d'un mètre de l'eau, est de niveau avec un sol de ce genre à moins de r mètres
            if not qui.any(): return 0.
            w = zg[qui]; return float(np.mean([t > eau + 1 and bool((np.abs(w[J] - t) < .35).any()) for t, J in zip(top, sp.cKDTree(G[qui]).query_ball_point(P[K], r))]))
        d9, i9 = arbre9.query(c, 40); i9 = i9[d9 < 80]; sec = eau - float(np.median(E9[i9, 2])) if len(i9) >= 10 else 0.
        ax = shapely.affinity.rotate(shapely.box(c[0] - L / 2, c[1] - l / 4, c[0] + L / 2, c[1] + l / 4), float(np.arctan2(u[1], u[0])), origin=tuple(c), use_radians=True); quai = sum(float(np.ptp((np.array(g.coords) - c) @ u)) for j in jetees for g in shapely.get_parts(j.intersection(ax)) if g.geom_type == "LineString" and not g.is_empty) / L
        return {"top": top - eau, "bas": float(np.mean(z < eau + 1.8)), "L": L, "l": l, "lisse": float(np.mean(np.abs(top - np.median(top)) < .2)), "sec": sec, "terre": niveau(ferme, 4.), "mur": niveau(pres_, 2.), "quai": quai}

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
            plat = False
            if h95 >= 1.:                                            # un ponton très bas n'a pas à prouver qu'il flotte
                I_ = indices(K, c, u, L, l); ou = next((q for X, Y, R, q in PAS_BATEAUX if np.hypot(c[0] - X, c[1] - Y) < R), None); quoi = f"reconnu : {ou}" if ou else faux_bateau(**I_)
                faux.append({"x": round(float(c[0]), 1), "y": round(float(c[1]), 1), "L": round(L, 1), "l": round(l, 1), "h": round(h95, 1), "faux": quoi, **{k: round(float(q), 2) for k, q in {"h20": np.percentile(I_["top"], 20), "h50": np.median(I_["top"]), **{k: q for k, q in I_.items() if k not in ("L", "l", "top")}}.items()}})
                if quoi: k = "reconnu à la main" if ou else quoi; refus[k] = refus.get(k, 0) + 1; continue
                plat = I_["quai"] > .85 and np.median(I_["top"]) < 1.5 and I_["lisse"] > .6      # un pont plat et bas tout le long d'un ponton d'OpenStreetMap : un ponton, dont les pieux ou les garde-corps ont dépassé
            v = np.array([-u[1], u[0]]); pu = (P[K] - c) @ u; pv = (P[K] - c) @ v; n = int(np.clip(round(L / 1.25), 4, 28)); s = np.clip(((pu + L / 2) / L * n).astype(int), 0, n - 1); carre_ = CARRES[int(np.bincount(T[pres, 5].astype(int)).argmax())]; rvb = photo(carre_, P[K][:, 0], P[K][:, 1]); tr_ = []
            for e in range(n):
                m = s == e
                if not m.any(): tr_.append([0, 0, 0, 0, 0, 0]); continue
                tr_.append([round(float(pv[m].max() + pv[m].min()) / 2 * 10), round(float(pv[m].max() - pv[m].min() + .5) / 2 * 10), round(float(np.percentile(h[m], 50 if plat else 90)) * 10), *np.median(rvb[m], 0).astype(int).tolist()])
            if np.mean([t[2] for t in tr_[:n // 3]]) < np.mean([t[2] for t in tr_[-(n // 3):]]): u = -u; tr_ = [[-t[0], *t[1:]] for t in tr_[::-1]]      # la timonerie à l'arrière : le haut du côté des u négatifs
            sorte = "ponton" if h95 < 1. or plat else "bateau"; h95 = float(np.median(h)) if plat else h95; out.append({"s": sorte, "x": round(float(c[0]), 1), "y": round(float(c[1]), 1), "a": round(float(np.arctan2(u[1], u[0])), 3), "L": round(L, 1), "l": round(l, 1), "h": round(h95, 1), "e": EAUX[genre][0], "n": EAUX[genre][1], "t": tr_})
    json.dump(out, open(W + "bateaux.json", "w")); json.dump(faux, open(W + "bateaux_tri.json", "w"), ensure_ascii=False); B = [q for q in out if q["s"] == "bateau"]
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
    mnt = rasterio.open(D + "MNT_metropole.vrt"); mns = rasterio.open(D + "MNS_metropole.vrt"); cache = {}; bilan = {"mesurée": 0, "type": 0, "sur un bâtiment": 0}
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
def tri():
    """Retire de abris.json ce qui n'est pas une construction pleine : un volume où le laser voit des échos à toutes les hauteurs (auvent, passerelle, rampe, feuillage), ou un volume haut et étroit ou collé à un immeuble (un débord de toit, qui ferait une colonne jusqu'au sol).
    abris_tous.json garde le relevé entier : relancer « tri » repart de lui."""
    import shapely
    if not os.path.exists(W + "abris_tous.json"): os.replace(W + "abris.json", W + "abris_tous.json")
    R = json.load(open(W + "abris_tous.json")); P = np.array([shapely.make_valid(shapely.Polygon(np.array(q[5]).reshape(-1, 2))) for q in R]); S = shapely.area(P); H = np.array([q[1] for q in R]); G = []
    for n in CARRES: G += [shapely.force_2d(shapely.geometry.shape(f["geometry"])) for f in json.load(open(f"{D}{n}_emprises.geojson"))["features"]]
    G = shapely.transform(np.array(G), lambda p: p - O); A = shapely.STRtree(G); touche = np.array([shapely.length(shapely.intersection(shapely.boundary(p), shapely.buffer(shapely.union_all(G[A.query(p, predicate="dwithin", distance=2.5)]), 2.2))) / shapely.length(shapely.boundary(p)) for p in P])
    T = shapely.STRtree(shapely.buffer(P, -.6)); bas, haut = np.zeros(len(P)), np.zeros(len(P))
    for n in CARRES:
        q = np.load(f"{W}{n}.npz"); b = CADRES[n]; I = T.query(shapely.box(b[0] - O[0], b[1] - O[1], b[2] - O[0], b[3] - O[1]), predicate="intersects")
        if not len(I): continue
        p, j = shapely.STRtree(T.geometries[I]).query(shapely.points(q["x"], q["y"]), predicate="within"); j = I[j]; h = q["h"][p]; np.add.at(bas, j, (h > .4) & (h < .6 * H[j])); np.add.at(haut, j, h > .6 * H[j])
    # 2 S / périmètre : la largeur d'une bande longue
    etages = (bas > .7 * haut) & (S < 250); debord = (H > 6) & (((touche > .35) & (S < 60)) | (H > 1.8 * np.sqrt(S)) | ((touche > .2) & (2 * S / shapely.length(P) < 2.6))); garde = ~(etages | debord); json.dump([q for q, k in zip(R, garde) if k], open(W + "abris.json", "w")); print("  %d constructions gardées sur %d · retirées : %d à plusieurs hauteurs, %d débords de toit" % (garde.sum(), len(R), etages.sum(), (debord & ~etages).sum()))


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
    json.dump(R, open(W + "abris.json", "w")); os.path.exists(W + "abris_tous.json") and os.remove(W + "abris_tous.json"); S = np.array([shapely.Polygon(np.array(q[5]).reshape(-1, 2)).area for q in R])
    print("  %d constructions absentes de la carte, %.1f ha (de %.0f à %.0f m², médiane %.0f m² ; hauteur médiane %.1f m) · refusées : %s · %.0f s" % (len(R), S.sum() / 1e4, S.min(), S.max(), np.median(S), np.median([q[1] for q in R]), refus, time.time() - t0))


# ------------------------------------------------------------------ dans les cimetières
def cimetieres():
    import urllib.request
    u = "https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=BDTOPO_V3:cimetiere&SRSNAME=EPSG:2154&BBOX=334000,6676000,371500,6705500,EPSG:2154&OUTPUTFORMAT=application/json&COUNT=500"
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
BATIS = {143360664}                                                 # un terrain que trois bâtiments de la BD TOPO, créés en septembre 2025, occupent maintenant (vus aussi sur la photo aérienne) : le relevé laser de mars 2024 montre encore un sol nu, et OpenStreetMap garde le terrain
AU_DESSUS = {1022872599: 2.}                                        # {terrain: mètres retirés à son bout sud} : posé au-dessus de tout le sol de la page, voir reposes()


NOMS_TERRAIN = {"soccer": "Terrain de football", "tennis": "Court de tennis", "basketball": "Terrain de basket", "multi": "Terrain multisports", "handball": "Terrain de handball", "rugby_union": "Terrain de rugby", "american_football": "Terrain de football américain", "boules": "Terrain de boules", "table_tennis": "Aire de ping-pong"}
MARCHE, PAROI = .2, .4                                              # un sol en terrasses : hauteur visée d'une marche, en mètres ; pente (m par m) au-delà de laquelle un skatepark ne porte plus de dalle
PROCHE, SIMPLE, TROU = .2, .06, 1.5                                 # écart visé entre la dalle et le sol, en mètres ; ce qu'une forme plus compliquée doit gagner pour être préférée (part de la surface) ; ce que coûte un sol qui perce au milieu (fois la racine de sa part)
ASSEZ, ASSEZ_TRACE = .8, .6                                         # part de la surface à moins de PROCHE du sol en dessous de laquelle un terrain est découpé en terrasses ; plus tolérant pour un terrain tracé, que des marches couperaient avec ses lignes et ses buts


def sans_trou(p, grille):
    """Le même polygone en morceaux simples, sans trou, sur une grille de `grille` mètres : la page remplit mal un contour dont un trou touche le bord."""
    import shapely
    out = []; pile = list(shapely.get_parts(shapely.set_precision(p, grille)))
    while pile:
        q = pile.pop()
        if q.geom_type != "Polygon" or q.area < grille: continue
        if not q.interiors: out.append(q); continue
        x0, y0, x1, y1 = q.bounds; a, b = shapely.Polygon(q.interiors[0]).centroid.coords[0]; A, B_ = ((x0, y0, a, y1), (a, y0, x1, y1)) if x1 - x0 > y1 - y0 else ((x0, y0, x1, b), (x0, b, x1, y1)); pile += [g for c in (A, B_) for g in shapely.get_parts(q.intersection(shapely.box(*c)))]
    return out


def terrasses(pol, mnt, fin=False):
    """Découpe une emprise en pente en morceaux plats qui suivent les courbes de niveau du LiDAR, un par marche d'environ 20 cm : [(morceau, niveau du dessus)]. Rien n'est nivelé : c'est la dalle qui se plie au sol.
    fin : pour un skatepark ; ses parois raides restent sans dalle. Sinon, le sol est un peu lissé et les morceaux de moins de 4 m² sont fondus dans leurs voisins."""
    import rasterio, shapely
    from rasterio.features import shapes, sieve
    from scipy import ndimage as ndi
    x0, y0, x1, y1 = pol.bounds; w = rasterio.windows.from_bounds(x0 + O[0] - 4, y0 + O[1] - 4, x1 + O[0] + 4, y1 + O[1] + 4, mnt.transform).round_offsets().round_lengths(); a = mnt.read(1, window=w, boundless=True, fill_value=-99).astype("f4"); tr = mnt.window_transform(w)
    gx = tr.c + tr.a * (np.arange(a.shape[1]) + .5) - O[0]; gy = tr.f + tr.e * (np.arange(a.shape[0]) + .5) - O[1]; X, Y = np.meshgrid(gx, gy); dans = shapely.contains_xy(pol, X, Y) & (a > -50)
    if dans.sum() < 8: return []
    a = a[tuple(ndi.distance_transform_edt(~dans, return_distances=False, return_indices=True))]; doux = ndi.gaussian_filter(a, .5 if fin else 1.); v = doux[dans]      # hors de l'emprise, le sol du bord : ni talus ni quai voisin
    bas, haut = np.percentile(v, [.5, 99.5]); n = max(1, int(np.ceil((haut - bas) / MARCHE))); k = np.clip(np.floor((doux - bas) / max(haut - bas, .01) * n), 0, n - 1).astype("u1") + 1
    if n > 1: k = sieve(k, 4 if fin else 16, connectivity=4)
    if fin: k[np.hypot(*np.gradient(a, .5)) > PAROI] = 0             # la paroi d'un bowl ou d'une rampe : pas de dalle, le relief de la page s'y voit
    out = []
    for g, _ in shapes(k, mask=k > 0, connectivity=4, transform=tr):
        p = shapely.transform(shapely.geometry.shape(g), lambda q: q - O).simplify(.3 if fin else .4).buffer(.05 if fin else .15, join_style="mitre").intersection(pol)      # un peu de recouvrement : pas de jour entre deux marches
        for p in shapely.get_parts(p):
            if p.geom_type != "Polygon" or p.area < (.4 if fin else 1): continue
            m = shapely.contains_xy(p, X, Y) & dans
            if m.any(): out += [(q, float(np.percentile(a[m], 90 if fin else 98)) + .03) for q in sans_trou(p, .1)]
    return out


_SOL = {}
def sol_page(P):
    """Le sol que la page dessine sous des points (x, y) : le plus haut des triangles de data/jumeau/ile/<carré>/sol.npz ; -99 où il n'y en a pas."""
    h = np.full(len(P), -99.); lo, hi = P.min(0), P.max(0)
    for n in CARRES:
        c = np.array(CADRES[n], float) - np.tile(O, 2)
        if n == "essai" or c[2] < lo[0] or c[0] > hi[0] or c[3] < lo[1] or c[1] > hi[1] or not os.path.exists(f"{D}{n}/sol.npz"): continue
        if n not in _SOL:
            q = np.load(f"{D}{n}/sol.npz"); v = q["v"].astype(float); m = (c[:2] + c[2:]) / 2
            if abs(v[:, 0]).max() > 400: v[:, :2] -= m if abs(v[:, 0]).max() < 1e5 else m + O      # comme jumeau_mobilier.hauteurs : les sommets ramenés au centre du carré
            v[:, :2] += m; t = v[q["f"]]; _SOL[n] = (t, t[:, :, :2].min(1), t[:, :, :2].max(1))
        T, a, b = _SOL[n]
        for A, U, V in T[(b >= lo).all(1) & (a <= hi).all(1)]:
            de = (U[1] - V[1]) * (A[0] - V[0]) + (V[0] - U[0]) * (A[1] - V[1])
            if abs(de) < 1e-9: continue
            i = np.flatnonzero((P >= np.minimum(np.minimum(A, U), V)[:2]).all(1) & (P <= np.maximum(np.maximum(A, U), V)[:2]).all(1)); x, y = P[i].T; p = ((U[1] - V[1]) * (x - V[0]) + (V[0] - U[0]) * (y - V[1])) / de; q = ((V[1] - A[1]) * (x - V[0]) + (A[0] - V[0]) * (y - V[1])) / de; k = (p > -1e-6) & (q > -1e-6) & (p + q < 1 + 1e-6)
            h[i[k]] = np.maximum(h[i[k]], (p * A[2] + q * U[2] + (1 - p - q) * V[2])[k])
    return h


def penche(pol, c, z, mnt, trace_):
    """La forme la plus simple qui suit le sol d'un terrain : {} s'il reste à plat au niveau z, sinon {z, px, py} pour un plan incliné ou {z, px, py, pc} pour un plan bombé ; None si aucune ne convient (le terrain est alors découpé en terrasses).
    px, py : mètres de dénivelé par mètre vers l'est et vers le nord ; pc : les trois termes du bombement (x², xy, y²), en m par m², car un grand terrain est bombé pour s'égoutter. Tout part du point c, où le sol du terrain vaut z.
    La forme est ajustée au LiDAR, sans se laisser tirer par un talus ou un muret du bord ; sa hauteur, elle, est réglée sur le sol que la page dessine, pour qu'il ne perce pas la dalle."""
    import shapely
    x0, y0, x1, y1 = pol.bounds; pas = max(.4, min(1.5, pol.area ** .5 / 25)); gx, gy = np.meshgrid(np.arange(x0 + pas / 2, x1, pas), np.arange(y0 + pas / 2, y1, pas)); m = shapely.contains_xy(pol, gx, gy); P = np.c_[gx[m], gy[m]]
    if len(P) < 12: return {}
    zl = np.array([v[0] for v in mnt.sample(P + O)], float); zp = sol_page(P); k = (zl > -50) & (zp > -50) & (abs(zl - zp) < .4)      # là où la page s'écarte beaucoup du LiDAR (son maillage est allégé), elle ne règle rien
    if k.sum() < 12: return {}
    dedans = shapely.contains_xy(pol.buffer(-1.5), *P[k].T); P, zl, zp = P[k] - c, zl[k], zp[k]; proche = lambda e: float(np.mean(abs(e) <= PROCHE)); note = lambda e: proche(e) - 2 * float(np.mean(e < 0)) - TROU * float(np.mean((e < 0) & dedans)) ** .5      # un talus qui mord sur le bord se comprend ; une plaque de sol au milieu du terrain saute aux yeux, même petite
    seuil = ASSEZ_TRACE if trace_ else ASSEZ; e0 = z + .06 - zp; F = [(note(e0), e0, {})]
    for bombe in (False, True) if pol.area > 200 else (False,):      # un petit terrain n'est pas bombé : ce serait prendre un talus du bord pour sa forme
        U = P / 30; A = np.c_[np.ones(len(P)), U, *([U[:, 0] ** 2, U[:, 0] * U[:, 1], U[:, 1] ** 2] if bombe else [])]; w = np.ones(len(P))
        for _ in range(30): t = np.linalg.lstsq(A * w[:, None] ** .5, zl * w ** .5, rcond=None)[0]; w = 1 / np.maximum(1, abs(zl - A @ t) / .04) ** 2      # moindres carrés, où ce qui s'écarte de plus de 4 cm pèse de moins en moins
        f = A @ t; mieux = None
        for l, p in [(zp - f, p) for p in (98.5, 98, 97, 96, 95, 94, 92, 90)] + [((zp - f)[dedans], p) for p in (98, 99, 99.5, 100) if dedans.any()]:      # le dessus passe 3 cm au-dessus du sol, à 1,5 % de la surface près, ou un peu plus quand un talus mord sur le bord ; plus haut si cela bouche un trou au milieu
            d = float(np.percentile(l, p)) + .03; e = f + d - zp
            if mieux is None or (proche(e) >= seuil, note(e)) > (proche(mieux[1]) >= seuil, mieux[0] + .02): mieux = (note(e), e, {"z": round(float(t[0]) + d - .06, 2), "px": round(float(t[1]) / 30, 5), "py": round(float(t[2]) / 30, 5), **({"pc": [round(float(v) / 900, 7) for v in t[3:]]} if bombe else {})})
        F.append(mieux)
    F = [q for q in F if proche(q[1]) >= seuil]; return next(q[2] for q in F if q[0] >= max(q[0] for q in F) - SIMPLE) if F else None


def reposes(T):
    """Deux terrains de football qui s'enfonçaient dans le sol. L'un n'existe plus (BATIS) : il est retiré. L'autre (AU_DESSUS) garde ses mesures, sauf les deux mètres de son bout sud, où le relevé laser montre un talus au pied d'un mur ;
    sa dalle est le plan incliné le plus bas qui passe partout 2 cm au moins au-dessus du sol que la page dessine. Les autres terrains ne changent pas. Relancer ne change plus rien."""
    from scipy.optimize import linprog
    out = []
    for q in T:
        o = int(q["o"].split("/")[1])
        if o in BATIS: print("    retiré, bâti depuis :", q["o"]); continue
        if o in AU_DESSUS and not q.get("pose"):
            r = AU_DESSUS[o]; u = np.array([np.cos(q["a"]), np.sin(q["a"])]); s_ = 1 if u[1] > 0 else -1; c = np.round(np.array([q["x"], q["y"]]) + u * s_ * r / 2, 1); L = round(q["L"] - r, 1); v = np.array([-u[1], u[0]])
            a, b = np.meshgrid(np.r_[np.arange(-L / 2, L / 2, .5), L / 2], np.r_[np.arange(-q["l"] / 2, q["l"] / 2, .5), q["l"] / 2]); P = np.c_[a.ravel(), b.ravel()] @ np.array([u, v]); z = sol_page(P + c); k = z > -50; P, z = P[k], z[k]
            A = np.c_[np.ones(len(P)), P]; t = linprog(A.mean(0), A_ub=-A, b_ub=-(z + .025), bounds=[(None, None)] * 3).x; e = A @ t - z      # le dessus de la dalle est 6 cm au-dessus du niveau écrit (objets.js)
            q = {**{k_: w for k_, w in q.items() if k_ != "pc"}, "x": float(c[0]), "y": float(c[1]), "z": round(float(t[0]) - .06, 2), "px": round(float(t[1]), 5), "py": round(float(t[2]), 5), "L": L, "pose": 1}; print("    reposé :", q["o"], "au-dessus du sol de %.2f m en moyenne, %.2f au plus bas, %.2f au plus haut" % (e.mean(), e.min(), e.max()))
        out.append(q)
    return out


def repose():                                                       # terrains.json, sans refaire les autres terrains ; puis « ecrit »
    T = json.load(open(W + "terrains.json")); json.dump(reposes(T), open(W + "terrains.json", "w"), ensure_ascii=False)


def pistes_sous_terrains(T):
    """Une piste et le terrain qu'elle entoure se recouvrent souvent sur la carte. Chacun ayant sa pente, leurs dalles se croiseraient : la piste cacherait des lignes du terrain, ou n'apparaîtrait que par plaques.
    Le terrain passe donc devant : ce que la piste a sous lui, ou sous une piste déjà écrite, est retiré de son contour. Une piste presque entièrement cachée ainsi n'est pas écrite."""
    import shapely
    def forme(q):
        if "t" in q: return shapely.make_valid(shapely.Polygon(np.array(q["t"]).reshape(-1, 2), [np.array(i).reshape(-1, 2) for i in q.get("tr") or []]))
        u, v = np.array([np.cos(q["a"]), np.sin(q["a"])]) * q["L"] / 2, np.array([-np.sin(q["a"]), np.cos(q["a"])]) * q["l"] / 2; return shapely.Polygon([np.array([q["x"], q["y"]]) + i * u + j * v for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    F = [forme(q) for q in T]; devant = [(q["o"], f) for q, f in zip(T, F) if q["g"] == "pitch"]; reste = {}; tout = {}; coupe = {}
    for i, (q, f) in enumerate(zip(T, F)):
        if q["g"] != "track": continue
        g = [d for o, d in devant if o != q["o"] and d.intersection(f).area > .5]; devant.append((q["o"], f)); r = f
        if g: r = shapely.union_all([p for p in shapely.get_parts(shapely.set_precision(f.difference(shapely.union_all(g)), .1)) if p.geom_type == "Polygon" and p.area > 2]); coupe[i] = r
        reste[q["o"]] = reste.get(q["o"], 0) + r.area; tout[q["o"]] = tout.get(q["o"], 0) + f.area
    caches = {o for o in tout if reste[o] < .1 * tout[o]}; out = []
    for i, q in enumerate(T):
        if q["o"] in caches and q["g"] == "track": continue
        if i not in coupe: out.append(q); continue
        for p in shapely.get_parts(coupe[i]): c = lambda r: [round(float(v), 1) for v in np.array(r.coords)[:-1].ravel()]; out.append({**{k: v for k, v in q.items() if k != "tr"}, "t": c(p.exterior), **({"tr": [c(r) for r in p.interiors]} if p.interiors else {})})
    print("    pistes coupées au bord d'un terrain ou d'une autre piste :", sorted({T[i]["o"] for i in coupe} - caches), "· cachées sous un terrain, non écrites :", sorted(caches)); return out


def terrains():
    """Chaque terrain de plein air : son emprise d'OpenStreetMap, le rectangle qui l'entoure quand il en est un, le niveau du sol au LiDAR, sa teinte (celle de son revêtement, sinon celle de la photo aérienne).
    La dalle cache le sol de la page ; plus basse que lui, elle disparaît avec ses lignes. Un terrain presque de niveau est posé à plat, au niveau haut de son sol. Un terrain en pente, ou bombé pour s'égoutter, est écrit d'un seul tenant avec sa pente (voir penche), que la page donne aussi à ses lignes, à ses buts et à ses filets.
    Seul un sol qu'aucun plan ne suit (les skateparks, une butte ou un talus au milieu du terrain) est découpé en terrasses. Une piste s'arrête au bord du terrain qu'elle entoure (voir pistes_sous_terrains).
    Écartés : ce qui est sous un toit (gymnases, piscines couvertes), les bassins des jardins privés, ce qui est en pente de plus de 1,5 m."""
    import rasterio, shapely
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 2154, always_xy=True); E = json.load(open("data/jumeau/brut/mobilier/osm_plat.json"))["elements"]; mnt = rasterio.open(D + "MNT_metropole.vrt"); mns = rasterio.open(D + "MNS_metropole.vrt"); G = []; out = []; bilan = {}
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
        incl = {}; pieces = []
        if genre in ("pitch", "track") and e["type"] != "node":      # un bassin est de niveau, des gradins ont leurs marches, une table se pose : seuls les sols suivent la pente
            niveaux = np.percentile(zs[bon], [2, 98]); z -= min(.04, max(0., float(niveaux[1] - niveaux[0]) - .15)); centre = np.round(q.mean(0), 1); incl = penche(r if droit else pol, centre, round(z, 2), mnt, droit and sport in NOMS_TERRAIN)
            if incl is None and droit: incl = penche(pol, centre, round(z, 2), mnt, False); droit = incl is None      # le rectangle déborde sur un talus voisin : le terrain garde son contour relevé
            if incl is None: incl = {}; pieces = terrasses(pol, mnt, sport == "skateboard")
        d = {"g": genre, "s": sport, "x": round(float(q.mean(0)[0]), 1), "y": round(float(q.mean(0)[1]), 1), "z": round(z, 2), "c": list(col), "sol": s or None, "n": t.get("name"), "o": f"{e['type']}/{e['id']}", "pt": e["type"] == "node" or None, **incl}
        if sport == "multi" and L > 70: d["s"] = "soccer"
        if droit: d.update(a=round(float(np.arctan2(a[1], a[0])), 3), L=round(L, 1), l=round(l, 1))
        else:
            d.update(t=tour, tr=tr_ or None)
            if genre == "pitch" and d["s"] in NOMS_TERRAIN: d.update(n=t.get("name") or NOMS_TERRAIN[d["s"]], sp=d["s"], s="")      # un contour irrégulier est dessiné sans lignes ni buts : sa fiche ne doit pas en parler ; son sport est écrit à part (sp, lu par ajouts/gens.py)
        if genre == "bleachers":                                     # la hauteur des gradins est celle que voit le LiDAR, et leur côté haut aussi
            d["h"] = round(float(max(.8, min(8., np.percentile((zh - zs)[bon], 90)))), 1)
            if droit: nb = b / l; m_ = q.mean(0); cote = [float(np.mean([v[0] for v in mns.sample([tuple(m_ + s_ * nb * l * .35 + a / L * u_ + O) for u_ in np.linspace(-L * .4, L * .4, 9)])])) for s_ in (-1, 1)]; d["d"] = 1 if cote[1] >= cote[0] else -1; d["nb"] = [round(float(v), 3) for v in nb]
        if len(pieces) > 1:
            grand = max(range(len(pieces)), key=lambda i: pieces[i][0].area); sp_ = d.pop("sp", None) or (d["s"] if d["s"] in NOMS_TERRAIN else None); nom = d["n"] or (None if genre != "pitch" or sport == "skateboard" else NOMS_TERRAIN.get(sp_, "Terrain de sport")); d.update(n=nom, a=None, L=None, l=None, tr=None, s="" if sp_ else d["s"])
            for i, (p, h) in enumerate(pieces): c_ = p.representative_point(); out.append({k: v for k, v in {**d, "x": round(c_.x, 1), "y": round(c_.y, 1), "z": round(h - .06, 2), "t": [round(float(v), 2) for v in np.array(p.exterior.coords)[:-1].ravel()], "sp": sp_ if i == grand else None}.items() if v is not None})
            note("découpés en terrasses"); bilan["morceaux"] = bilan.get("morceaux", 0) + len(pieces)
        else: out.append({k: v for k, v in d.items() if v is not None}); note("bombés" if "pc" in d else "en plan incliné" if "px" in d else "à plat")
        note(genre + (" " + sport if sport else ""))
    out = reposes(pistes_sous_terrains(out))
    json.dump(out, open(W + "terrains.json", "w"), ensure_ascii=False); print("  %d terrains, pistes, gradins et bassins · %s" % (len(out), dict(sorted(bilan.items(), key=lambda q: -q[1]))))


# ------------------------------------------------------------------ les pontons d'OpenStreetMap
def pontons():
    """Chaque ponton d'OpenStreetMap (man_made=pier) posé sur une nappe de la maquette, tronçon par tronçon, sauf là où « bateaux » en a déjà relevé un.
    Tracé : OpenStreetMap. Largeur : celle qui est écrite, sinon 2 m (supposée). Hauteur au-dessus de l'eau : MNS − MNT du LiDAR le long du tronçon.
    Un tronçon à moins de 1,5 m de l'eau flotte et suit sa nappe ; plus haut, c'est une estacade, fixe, au niveau du jour du vol."""
    import rasterio, shapely
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 2154, always_xy=True); mnt = rasterio.open(D + "MNT_metropole.vrt"); mns = rasterio.open(D + "MNS_metropole.vrt"); EAUX = eaux(); out = []; bilan = {"tronçons": 0, "à terre": 0, "déjà relevés": 0, "surfaces sans axe": 0, "trop courts": 0, "déjà modelés ou bâtis": 0, "flottants": 0, "fixes": 0}
    for _, _, g in EAUX: shapely.prepare(g)
    B = json.load(open(W + "bateaux.json")); deja = shapely.union_all([shapely.affinity.rotate(shapely.box(q["x"] - q["L"] / 2 - 1, q["y"] - q["l"] / 2 - 1, q["x"] + q["L"] / 2 + 1, q["y"] + q["l"] / 2 + 1), q["a"], origin=(q["x"], q["y"]), use_radians=True) for q in B if q["s"] == "ponton"]); shapely.prepare(deja)
    TEINTES = {"wood": (150, 112, 76), "metal": (128, 130, 132), "concrete": (160, 158, 152)}
    for e in json.load(open("data/jumeau/brut/mobilier/osm_plat.json"))["elements"]:
        t = e.get("tags", {})
        if t.get("man_made") != "pier" or e["type"] != "way": continue
        P = np.array([tr.transform(q["lon"], q["lat"]) for q in e["geometry"]]) - O; ferme = len(P) > 3 and np.allclose(P[0], P[-1]); large = None
        try: large = float(str(t.get("width", "")).replace(",", "."))
        except ValueError: pass
        if ferme:                                                    # un ponton dessiné en surface : son rectangle, s'il en est un
            pol = shapely.Polygon(P).buffer(0); r = pol.minimum_rotated_rectangle
            if pol.area < 2 or r.geom_type != "Polygon" or pol.area / r.area < .7: bilan["surfaces sans axe"] += 1; continue
            q = np.array(r.exterior.coords)[:4]; a, b = q[1] - q[0], q[2] - q[1]; a, b = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a); m_ = q.mean(0); S = [(m_ - a / 2, m_ + a / 2, float(np.hypot(*b)), True)]
        else: S = [(P[i], P[i + 1], large or 2., large is not None) for i in range(len(P) - 1)]
        S = [(p0 + (p1 - p0) * k / m, p0 + (p1 - p0) * (k + 1) / m, l, sure) for p0, p1, l, sure in S for m in [int(np.ceil(np.hypot(*(p1 - p0)) / 40.))] for k in range(m)]      # pas de tronçon de plus de 40 m : la page les veut de 3 à 50 m
        for i, (p0, p1, l, sure) in enumerate(S):
            L = float(np.hypot(*(p1 - p0)))
            if L < 3.2: bilan["trop courts"] += 1; continue
            bilan["tronçons"] += 1; c = (p0 + p1) / 2; u = (p1 - p0) / L; K = [p0 + u * s for s in np.linspace(.15 * L, .85 * L, max(3, int(L / 1.5)))]
            ou = [next((j for j, (_, _, g) in enumerate(EAUX) if shapely.contains_xy(g, *k)), None) for k in K]; sur = [j for j in ou if j is not None]
            if len(sur) < .5 * len(K): bilan["à terre"] += 1; continue
            if np.mean([shapely.contains_xy(deja, *k) for k in K]) > .5: bilan["déjà relevés"] += 1; continue
            n = next(k for k in CARRES if CADRES[k][0] <= c[0] + O[0] < CADRES[k][2] and CADRES[k][1] <= c[1] + O[1] < CADRES[k][3]) if any(CADRES[k][0] <= c[0] + O[0] < CADRES[k][2] and CADRES[k][1] <= c[1] + O[1] < CADRES[k][3] for k in CARRES) else None
            if n is None: continue
            Kw = [k for k, j in zip(K, ou) if j is not None]; zs = np.array([v[0] for v in mnt.sample([tuple(k + O) for k in Kw])]); zh = np.array([v[0] for v in mns.sample([tuple(k + O) for k in Kw])]); h = float(np.clip(np.percentile(zh - zs, 25), .3, 5.)); j = max(set(sur), key=sur.count); genre, niveau, _ = EAUX[j]      # le quart bas : un arbre qui déborde ne compte pas
            if any(np.hypot(c[0] - X, c[1] - Y) < R for X, Y, R in DEJA) or (l > 6 and h > 2): bilan["déjà modelés ou bâtis"] += 1; continue
            col = TEINTES.get(t.get("surface")) or tuple(int(v) for v in np.median(photo(n, np.array([k[0] for k in Kw]), np.array([k[1] for k in Kw])), 0)); fixe = h > 1.5
            if fixe: genre, niveau = "calme", float(np.median(zs))    # une estacade : elle ne monte pas avec la marée
            bilan["fixes" if fixe else "flottants"] += 1; Lc = L + (l if not ferme and len(S) > 1 else 0)
            out.append({"s": "ponton", "x": round(float(c[0]), 1), "y": round(float(c[1]), 1), "a": round(float(np.arctan2(u[1], u[0])), 3), "L": round(Lc, 1), "l": round(l, 1), "h": round(h, 1), "e": genre, "n": None if niveau is None else round(niveau, 2), "t": [[0, round(l * 5), round(h * 10), *col]] * int(np.clip(round(Lc / 1.25), 4, 28)), "osm": 2 if sure else 1, "nom": t.get("name") or ""})
    json.dump(out, open(W + "pontons_osm.json", "w"), ensure_ascii=False); print("  %d tronçons de ponton ajoutés (%.0f m en tout) · %s" % (len(out), sum(q["L"] for q in out), bilan))


# ------------------------------------------------------------------ les murs, les grilles, les clôtures, les haies
# bassins dessinés ailleurs (ajouts/places_ouest.js) : la fontaine de la place Royale et les huit miroirs d'eau de la place du Commerce
BASSINS_AILLEURS = {32463882, *range(1172832933, 1172832941)}
# clôtures dessinées ailleurs : Foch (grille de la colonne) et Briand (garde-corps de l'ouverture) dans ajouts/places_est.js ; et celles du tour des pelouses de Briand, que les photos de rue de 2025 ne montrent plus
# cours Cambronne (grilles, murets et massifs des deux entrées) et péristyle de la Bourse : ajouts/places_ouest.js
CLOS_AILLEURS = {348049765, 348049759, 348049763, 348049758, 348049761, 348049744, 348049752, 348049764, 348049756, 348049757, 1108351486, 364264254, 98602355, 540788215, 540788217, 540788219, 540788221, 540788223, 540788225, 540788228, 540788229}


def clos():
    """clos.bin : chaque mur, clôture ou haie d'OpenStreetMap en tronçons de 12 m au plus, posés sur le sol du LiDAR.
    Hauteur : celle qui est écrite dans OpenStreetMap (source 2), sinon celle du LiDAR (source 1 : points hors sol à moins de 45 cm du tracé pour un mur ou une clôture, MNS − MNT pour une haie), sinon une hauteur type (source 0 : mur 1,8 m, clôture 1,4 m, haie 1,3 m).
    Les remparts hors du château (enceinte gallo-romaine, muraille du 17e siècle) sont des murs épais de 1,8 m, à la hauteur écrite ou relevée (MNS − MNT). Écartés : les murs de soutènement (déjà dans le relief), les remparts du château (ils ont leur modèle), ce qui longe ou traverse un bâtiment de la carte, ce qui est sur l'eau, sous terre ou à l'intérieur."""
    import gzip, struct, rasterio, shapely
    import scipy.spatial as sp
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 2154, always_xy=True); mnt = rasterio.open(D + "MNT_metropole.vrt"); mns = rasterio.open(D + "MNS_metropole.vrt"); t0 = time.time(); GENRE = {"wall": 0, "fence": 1, "hedge": 2, "city_wall": 3}; TYPE_ = (1.8, 1.4, 1.3, 5.); S = []; bilan = {"bâti": 0, "hors maquette": 0}
    for e in json.load(open("data/jumeau/brut/mobilier/osm_clos.json"))["elements"]:
        t = e.get("tags", {}); g = GENRE.get(t.get("barrier"), 3 if t.get("historic") == "citywalls" else None)
        if e["id"] in CLOS_AILLEURS: continue
        if e["id"] == 157853594: continue                              # le contour du verre du mémorial de l'abolition de l'esclavage, modelé dans blender_ville.py
        if g is None or e["type"] != "way" or not e.get("geometry") or t.get("location") in ("underground", "indoor") or t.get("indoor") == "yes" or str(t.get("layer", "0")).startswith("-"): continue
        try: hh = float(str(t.get("height", "")).replace(",", ".").replace("m", "").strip())
        except ValueError: hh = None
        P = np.array([tr.transform(q["lon"], q["lat"]) for q in e["geometry"]]) - O
        if g == 3 and 1310 < P[:, 0].mean() < 1500 and 1030 < P[:, 1].mean() < 1210: continue      # les remparts du château ont leur modèle
        for a, b in zip(P[:-1], P[1:]):
            L = float(np.hypot(*(b - a))); m = max(1, int(np.ceil(L / 12.)))
            if L < .4: continue
            for k in range(m): S.append((g, *(a + (b - a) * k / m), *(a + (b - a) * (k + 1) / m), hh if hh and .3 <= hh <= (25 if g == 3 else 6) else None))
    S = np.array([[np.nan if v is None else v for v in s] for s in S]); mx, my = (S[:, 1] + S[:, 3]) / 2, (S[:, 2] + S[:, 4]) / 2; car = np.full(len(S), -1)
    for i, n in enumerate(CARRES): b = CADRES[n]; car[(mx + O[0] >= b[0]) & (mx + O[0] < b[2]) & (my + O[1] >= b[1]) & (my + O[1] < b[3]) & (car < 0)] = i
    bilan["hors maquette"] = int((car < 0).sum()); eau = shapely.union_all([g for _, _, g in eaux()]); R = []
    for i, n in enumerate(CARRES):
        I = np.where(car == i)[0]
        if not len(I): continue
        G = [shapely.geometry.shape(f["geometry"]) for f in json.load(open(f"{D}{n}_emprises.geojson"))["features"]]; bati = shapely.transform(shapely.union_all(G), lambda p: p[:, :2] - O).buffer(.4) if G else shapely.Polygon(); pts = shapely.points(mx[I], my[I]); ok = ~shapely.contains(bati, pts) & ~shapely.contains(eau, pts); bilan["bâti"] += int((~ok).sum()); I = I[ok]
        if not len(I): continue
        q = np.load(f"{W}{n}.npz"); k = np.isin(q["k"], (1, 64, 67)) & (q["h"] > .4) & (q["h"] < 4.5); arbre = sp.cKDTree(np.c_[q["x"][k], q["y"][k]]) if k.sum() else None; hp = q["h"][k]
        for j in I:
            g, x0, y0, x1, y1, hh = S[j]; g = int(g); L = float(np.hypot(x1 - x0, y1 - y0)); K = np.c_[np.linspace(x0, x1, max(2, int(L / .5) + 1)), np.linspace(y0, y1, max(2, int(L / .5) + 1))]; src = 2
            if np.isnan(hh):
                src = 0; hh = TYPE_[g]
                if g >= 2: d = np.array([v[0] for v in mns.sample([tuple(k_ + O) for k_ in K])]) - np.array([v[0] for v in mnt.sample([tuple(k_ + O) for k_ in K])]); d = d[(d > .4) & (d < (3.5 if g == 2 else 25))]; src, hh = (1, float(np.percentile(d, 60))) if len(d) >= .5 * len(K) else (0, hh)
                elif arbre is not None:
                    v = np.unique(np.concatenate([np.array(l_, int) for l_ in arbre.query_ball_point(K, .45)]))
                    if len(v) >= max(3, L / 1.2): src, hh = 1, float(np.clip(np.percentile(hp[v], 85), .5, 4.5))
            z = [float(next(mnt.sample([(x + O[0], y + O[1])]))[0]) for x, y in ((x0, y0), (x1, y1))]
            if min(z) < -50: continue
            R.append((x0, y0, x1, y1, z[0], z[1], hh, g | src << 4))
    R = np.array(R); cols = [np.round(R[:, k] * 5).astype("<i4") for k in range(4)] + [np.round(R[:, k] * 100).astype("<i2") for k in (4, 5)] + [np.clip(np.round(R[:, 6] * 10), 3, np.where(R[:, 7].astype(int) & 15 == 3, 250, 60)).astype("u1"), R[:, 7].astype("u1")]
    open(C + "clos.bin", "wb").write(gzip.compress(struct.pack("<2I", 0x324F4C43, len(R)) + b"".join(c.tobytes() for c in cols), 9, mtime=0)); L = np.hypot(R[:, 2] - R[:, 0], R[:, 3] - R[:, 1]); g = R[:, 7].astype(int) & 15; s = R[:, 7].astype(int) >> 4
    print("  clos.bin %d Ko · %d tronçons, %.1f km : murs %.1f km, clôtures %.1f km, haies %.1f km, remparts %.2f km · hauteur écrite %.0f %%, mesurée %.0f %%, type %.0f %% (en longueur) · écartés %s · %.0f s" % (os.path.getsize(C + "clos.bin") / 1024, len(R), L.sum() / 1000, *(L[g == k].sum() / 1000 for k in range(4)), *(100 * L[s == k].sum() / L.sum() for k in (2, 1, 0)), bilan, time.time() - t0))



def clos_places():
    """clos.bin : ôte les clôtures que les chantiers des places dessinent eux-mêmes (CLOS_AILLEURS), sans refaire les autres. « clos » les écarte aussi ; relancer ne change plus rien."""
    import gzip, struct
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 2154, always_xy=True); H = set()
    for e in json.load(open("data/jumeau/brut/mobilier/osm_clos.json"))["elements"]:
        if e["id"] not in CLOS_AILLEURS: continue
        P = np.array([tr.transform(q["lon"], q["lat"]) for q in e["geometry"]]) - O
        for a, b in zip(P[:-1], P[1:]):
            m = max(1, int(np.ceil(float(np.hypot(*(b - a))) / 12.)))
            for k in range(m): H.add(tuple(np.round(np.r_[a + (b - a) * k / m, a + (b - a) * (k + 1) / m] * 5).astype(int).tolist()))
    b = gzip.open(C + "clos.bin").read(); n = struct.unpack("<2I", b[:8])[1]; T = [("<i4", 4)] * 4 + [("<i2", 2)] * 2 + [("u1", 1)] * 2; o = 8; cols = []
    for t, l in T: cols.append(np.frombuffer(b, t, n, o)); o += l * n
    ok = np.array([tuple(q) not in H for q in np.stack(cols[:4], 1).tolist()])
    if not ok.all(): open(C + "clos.bin", "wb").write(gzip.compress(struct.pack("<2I", 0x324F4C43, int(ok.sum())) + b"".join(c[ok].tobytes() for c in cols), 9, mtime=0))
    print(f"  clos.bin : {int((~ok).sum())} tronçons ôtés sur {n}, {len(H)} attendus")


def clos_ponts():
    """clos.bin : un mur, une clôture ou une haie d'OpenStreetMap ne ressort jamais d'un pont de la maquette. Le tracé est souvent celui du mur d'en dessous, mais le sol du LiDAR est là celui d'en haut : à l'entrée nord du pont de la Rotonde, le mur de la trémie barrait la chaussée et les deux trottoirs.
    On ôte ce qui dépasse du tablier de plus de 5 cm, à plus de 40 cm de son bord ; ce qui reste dessous, ou au bord, est gardé. Suit « clos » ; relancer ne change plus rien."""
    import gzip, struct, shapely, importlib.util as iu
    s_ = iu.spec_from_file_location("jc", "app/scripts/jumeau_circulation.py"); JC = iu.module_from_spec(s_); s_.loader.exec_module(JC); TB = JC.Tabliers(); dalle = shapely.unary_union(shapely.buffer(TB.g, .05)).buffer(-.45); shapely.prepare(dalle)
    b = gzip.open(C + "clos.bin").read(); n = struct.unpack("<2I", b[:8])[1]; X = np.frombuffer(b, "<i4", 4 * n, 8).reshape(4, n).T / 5; Z = np.frombuffer(b, "<i2", 2 * n, 8 + 16 * n).reshape(2, n).T / 100; H, G = (np.frombuffer(b, "u1", n, 8 + k * n) for k in (20, 21)); R = []; lieux = []; ote = 0.
    touche = set(np.flatnonzero(shapely.intersects(dalle, shapely.linestrings(X.reshape(-1, 2, 2) + O))).tolist())
    for i in range(n):
        x0, y0, x1, y1 = X[i]; z0, z1 = Z[i]
        if i not in touche: R.append((*X[i], *Z[i], H[i], G[i])); continue
        L = math.hypot(x1 - x0, y1 - y0); u = np.linspace(0, 1, max(2, int(L / .2) + 1)); P = np.c_[x0 + (x1 - x0) * u, y0 + (y1 - y0) * u] + O; ok = ~(shapely.contains(dalle, shapely.points(P)) & (z0 + (z1 - z0) * u + H[i] / 10 > TB.z(P)[0] + .05))
        if ok.all(): R.append((*X[i], *Z[i], H[i], G[i])); continue
        ote += L * (~ok).mean(); lieux.append((round((x0 + x1) / 2), round((y0 + y1) / 2))); d = np.flatnonzero(np.diff(np.r_[0, ok, 0]))
        for a, e in zip(d[::2], d[1::2] - 1):
            if (u[e] - u[a]) * L >= .6: R.append((*(P[a] - O), *(P[e] - O), z0 + (z1 - z0) * u[a], z0 + (z1 - z0) * u[e], H[i], G[i]))
    R = np.array(R); cols = [np.round(R[:, k] * 5).astype("<i4") for k in range(4)] + [np.round(R[:, k] * 100).astype("<i2") for k in (4, 5)] + [R[:, k].astype("u1") for k in (6, 7)]
    if lieux: open(C + "clos.bin", "wb").write(gzip.compress(struct.pack("<2I", 0x324F4C43, len(R)) + b"".join(c.tobytes() for c in cols), 9, mtime=0))
    print("  clos.bin : %d tronçons coupés sur un pont, %.0f m ôtés, %d tronçons en tout ;" % (len(lieux), ote, len(R)), lieux)


# ------------------------------------------------------------------ les jeux d'enfants
def jeux():
    """Dans chaque aire de jeux d'OpenStreetMap, les volumes de 0,8 à 6 m que le LiDAR voit hors sol, hors arbres et hors bâtiments : un jeu par volume, avec son rectangle, sa hauteur et la teinte de la photo aérienne.
    Écartés : les mâts (moins de 1,6 m de large pour plus de 2,8 m de haut), les clôtures (plus de 8 m de long pour moins de 1,6 m de large), ce qui touche une œuvre déjà dessinée. Les jeux cachés sous les arbres échappent au LiDAR."""
    import rasterio, shapely
    from pyproj import Transformer
    from scipy import ndimage as ndi
    tr = Transformer.from_crs(4326, 2154, always_xy=True); mnt = rasterio.open(D + "MNT_metropole.vrt"); cache = {}; out = []; bilan = {"aires": 0, "aires sans rien": 0, "mâts": 0, "clôtures": 0, "près d'une œuvre": 0}
    E = [e for e in json.load(open("data/jumeau/brut/mobilier/osm.json"))["elements"] if e.get("tags", {}).get("leisure") == "playground" and e.get("geometry")]
    Œ = [(q["x"], q["y"], max(4., max(np.ptp(q["c"][::2]), np.ptp(q["c"][1::2])) * .6 if q.get("c") else 0)) for q in json.load(open(W + "oeuvres.json"))] if os.path.exists(W + "oeuvres.json") else []
    for e in E:
        P = np.array([tr.transform(q["lon"], q["lat"]) for q in e["geometry"]]) - O
        if len(P) < 4: continue
        pol = shapely.Polygon(P).buffer(0); c = pol.centroid; n = next((k for k in CARRES if CADRES[k][0] <= c.x + O[0] < CADRES[k][2] and CADRES[k][1] <= c.y + O[1] < CADRES[k][3]), None)
        if n is None or pol.is_empty or not os.path.exists(f"{W}{n}.npz"): continue
        if n not in cache: q = np.load(f"{W}{n}.npz"); cache[n] = (q["x"], q["y"], q["h"], q["k"])
        x, y, h, k = cache[n]; x0, y0, x1, y1 = pol.bounds; m = (x > x0) & (x < x1) & (y > y0) & (y < y1) & np.isin(k, (1, 64, 67)) & (h > .5) & (h < 6); m[m] = shapely.contains_xy(pol, x[m], y[m]); bilan["aires"] += 1; avant = len(out)
        if m.sum() >= 5:
            gx = ((x[m] - x0) / .5).astype(int); gy = ((y[m] - y0) / .5).astype(int); H = np.zeros((gy.max() + 2, gx.max() + 2), "f4"); np.maximum.at(H, (gy, gx), h[m]); N = np.zeros_like(H); np.add.at(N, (gy, gx), 1); lab, nb = ndi.label(N >= 2, np.ones((3, 3)))
            for i in range(1, nb + 1):
                jj, ii = np.where(lab == i)
                if len(jj) < 4 or H[jj, ii].max() < .8: continue
                px, py = ii * .5 + x0 + .25, jj * .5 + y0 + .25; r = shapely.MultiPoint(np.c_[px, py]).minimum_rotated_rectangle
                if r.geom_type != "Polygon": continue
                q = np.array(r.exterior.coords)[:4]; a, b = q[1] - q[0], q[2] - q[1]; a, b = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a); L, l = float(np.hypot(*a)) + .5, float(np.hypot(*b)) + .5; ht = float(np.percentile(H[jj, ii], 95)); cx, cy = q.mean(0)
                if L < 1.6 and ht > 2.8: bilan["mâts"] += 1; continue
                if L > 8 and l < 1.6: bilan["clôtures"] += 1; continue
                if any(np.hypot(cx - ox, cy - oy) < d for ox, oy, d in Œ): bilan["près d'une œuvre"] += 1; continue
                col = np.median(photo(n, px, py), 0); z = float(next(mnt.sample([(cx + O[0], cy + O[1])]))[0])
                out.append([round(float(cx), 1), round(float(cy), 1), round(z, 2), round(float(np.arctan2(a[1], a[0])), 2), round(L, 1), round(l, 1), round(ht, 1), int(col[0]), int(col[1]), int(col[2])])
        if len(out) == avant: bilan["aires sans rien"] += 1
    json.dump(out, open(W + "jeux.json", "w")); print("  %d jeux d'enfants · %s · hauteur médiane %.1f m" % (len(out), bilan, np.median([q[6] for q in out])))


def hauts():
    """Ce qui dépasse des toits, d'après OpenStreetMap (osm_haut.json) : cheminées d'usine, mâts et pylônes, châteaux d'eau, grues de port.
    Hauteur : celle d'OpenStreetMap (source 2), sinon le plus haut point du LiDAR autour de l'objet (source 1) ; sans l'une ni l'autre, l'objet n'est pas dessiné. Diamètre : celui du contour d'OpenStreetMap quand il y en a un.
    Pour une grue, la flèche est celle du LiDAR : sa direction, sa portée, la hauteur de sa pointe.
    Écartés : ce qui est sur un toit ou contre un bâtiment (le relevé y mesurerait le bâtiment), les deux grues Titan, la cheminée de la Manufacture et les tours du château (déjà modelées), les clochers et les tours qui sont des bâtiments."""
    import re, rasterio, shapely
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 2154, always_xy=True); mnt = rasterio.open(D + "MNT_metropole.vrt"); cache = {}; out = []; bilan = {}; G = []
    for n in CARRES: G += [shapely.geometry.shape(f["geometry"]) for f in json.load(open(f"{D}{n}_emprises.geojson"))["features"]]
    G = shapely.transform(np.array(G), lambda p: p[:, :2] - O); A = shapely.STRtree(G)
    DEJA = [(-579, -666), (-227, -32), (2393, 1459)]; GENRE = {"chimney": "cheminee", "mast": "mat", "tower": "mat", "water_tower": "eau", "crane": "grue"}
    def note(k): bilan[k] = bilan.get(k, 0) + 1
    for e in sorted(json.load(open("data/jumeau/brut/mobilier/osm_haut.json"))["elements"], key=lambda e: (e["type"] != "way", e["id"])):      # les contours d'abord : ils donnent un diamètre
        t = e.get("tags", {}); mm = t.get("man_made"); g = e.get("geometry") or [e]
        if mm not in GENRE or "lon" not in g[0]: continue
        if mm == "tower" and t.get("tower:type") != "communication": note("tours écartées"); continue
        P = np.array([tr.transform(q["lon"], q["lat"]) for q in g]) - O; P = P[:-1] if len(P) > 3 else P; x, y = P.mean(0); ge = GENRE[mm]
        if any(np.hypot(x - a, y - b) < 25 for a, b in DEJA): note("déjà modelés"); continue
        dj = next((q for q in out if q["g"] == ge and np.hypot(x - q["x"], y - q["y"]) < 25), None)
        if dj:
            if t.get("name"): dj.setdefault("n", t["name"])
            note("en double"); continue
        n = next((k for k in CARRES if CADRES[k][0] <= x + O[0] < CADRES[k][2] and CADRES[k][1] <= y + O[1] < CADRES[k][3]), None)
        if n is None or not os.path.exists(f"{W}{n}.npz"): note("hors des carrés livrés"); continue
        if ge != "grue" and len(A.query(shapely.Point(x, y).buffer(1.), predicate="intersects")): note("sur un toit ou contre un bâtiment : non dessinés"); continue      # le LiDAR y mesurerait le bâtiment
        if n not in cache: q = np.load(f"{W}{n}.npz"); cache[n] = (q["x"], q["y"], q["h"])
        X, Y, H = cache[n]; d = np.hypot(X - x, Y - y); dia = float(2 * np.sqrt(abs(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])) / 2 / np.pi)) if len(P) > 2 else None
        m = d < max(8. if ge == "grue" else 3., (dia or 0) / 2 + 1.5); hl = float(np.percentile(H[m], 99.5)) if m.sum() >= 5 else 0.; w = re.match(r"[\d.]+", t.get("height", ""))
        if w: h, s = float(w.group()), 2
        elif hl > 6: h, s = hl, 1
        else: note("sans hauteur connue"); continue
        q = dict(g=ge, x=round(float(x), 1), y=round(float(y), 1), z=round(float(next(mnt.sample([(x + O[0], y + O[1])]))[0]), 2), h=round(h, 1), s=s)
        if dia: q["d"] = round(dia, 1)
        if t.get("name"): q["n"] = t["name"]
        if t.get("material") == "brick": q["m"] = 1
        if ge == "grue":
            f = (d > 6) & (d < 60) & (H > h * .5)
            if f.sum() >= 12: q["a"] = round(float(np.arctan2(np.mean(Y[f] - y), np.mean(X[f] - x))), 2); q["L"] = round(float(np.percentile(d[f], 98)), 1); q["hf"] = round(float(np.percentile(H[f], 99)), 1)
        out.append(q); note(ge)
    json.dump(out, open(W + "hauts.json", "w"), ensure_ascii=False); print("  %d objets hauts · %s" % (len(out), bilan)); [print("   ", q) for q in out if q["g"] != "mat"]


def parcs():
    """Bassins et escaliers d'OpenStreetMap (osm_parcs.json).
    Un bassin : son contour, posé au plus bas du sol du LiDAR dans ce contour, avec une margelle quand OpenStreetMap dit que c'est un bassin maçonné. Écartés : rivières et canaux, ce qui est déjà une nappe de la maquette, ce qui est sous un toit.
    Un escalier : son tracé et le sol du LiDAR en chacun de ses points ; la largeur écrite (sinon 2 m, supposée) ; le nombre de marches écrit (sinon une marche tous les 16 cm de dénivelé). Écartés : les escaliers couverts, en étage, sur un ouvrage ou touchant un bâtiment, ceux du château (il a son modèle), et ceux où le sol du LiDAR ne monte pas de 30 cm (passerelles, ouvrages)."""
    import re, rasterio, shapely
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 2154, always_xy=True); mnt = rasterio.open(D + "MNT_metropole.vrt"); G = []; bas = []; esc = []; bilan = {}
    for n in CARRES: G += [shapely.geometry.shape(f["geometry"]) for f in json.load(open(f"{D}{n}_emprises.geojson"))["features"]]
    G = shapely.transform(np.array(G), lambda p: p[:, :2] - O); A = shapely.STRtree(G); N = shapely.union_all([p for _, _, p in eaux()]); sol = lambda P: np.array([v[0] for v in mnt.sample([(a + O[0], b + O[1]) for a, b in P])])
    carre = lambda x, y: next((k for k in CARRES if CADRES[k][0] <= x + O[0] < CADRES[k][2] and CADRES[k][1] <= y + O[1] < CADRES[k][3]), None)
    def note(k): bilan[k] = bilan.get(k, 0) + 1
    for e in json.load(open("data/jumeau/brut/mobilier/osm_parcs.json"))["elements"]:
        t = e.get("tags", {}); g = e.get("geometry")
        if not g or e["type"] != "way": continue
        P = np.array([tr.transform(q["lon"], q["lat"]) for q in g]) - O
        if t.get("natural") == "water" and len(P) >= 4 and g[0] == g[-1]:
            if e["id"] in BASSINS_AILLEURS: note("bassins : dessinés par un chantier des places"); continue
            if t.get("water") in ("river", "canal", "lock", "stream") or t.get("tunnel") or t.get("covered") == "yes": note("bassins : rivières, canaux, couverts"); continue
            pol = shapely.Polygon(P).buffer(0)
            if pol.geom_type != "Polygon" or not 6 < pol.area < 30000: note("bassins : trop petits ou trop grands"); continue
            c = pol.representative_point()
            if carre(c.x, c.y) is None: note("bassins : hors des carrés livrés"); continue
            if pol.intersection(N).area > .3 * pol.area or t.get("name") in LIEUX: note("bassins : déjà en eau dans la maquette"); continue
            if sum(pol.intersection(G[i]).area for i in A.query(pol)) > .4 * pol.area: note("bassins : sous un toit"); continue
            pas = max(.5, np.sqrt(pol.area) / 14); x0, y0, x1, y1 = pol.bounds; gx, gy = np.meshgrid(np.arange(x0, x1, pas), np.arange(y0, y1, pas)); k = shapely.contains_xy(pol, gx.ravel(), gy.ravel()); z = sol(np.c_[gx.ravel()[k], gy.ravel()[k]]) if k.sum() else sol([(c.x, c.y)]); z = z[z > -50]
            if not len(z) or np.percentile(z, 90) - np.percentile(z, 10) > 2.5: note("bassins : en pente ou sans sol"); continue
            pol = shapely.geometry.polygon.orient(pol.simplify(.15), 1.); q = dict(x=round(c.x, 1), y=round(c.y, 1), z=round(float(np.percentile(z, 10)), 2), s=round(pol.area), t=[round(float(v), 1) for v in np.array(pol.exterior.coords)[:-1].ravel()])
            if t.get("water") in ("basin", "reflecting_pool", "fountain"):
                b = pol.buffer(.35, join_style="mitre").simplify(.1); q["b"] = [round(float(v), 1) for v in np.array(shapely.geometry.polygon.orient(b, 1.).exterior.coords)[:-1].ravel()] if b.geom_type == "Polygon" else None
            if t.get("name"): q["n"] = t["name"]
            if t.get("water"): q["w"] = t["water"]
            bas.append(q); note("bassins")
        elif t.get("highway") == "steps" and len(P) >= 2:
            if t.get("tunnel") or t.get("indoor") == "yes" or t.get("covered") == "yes" or t.get("location") == "underground" or t.get("level", "0") != "0" or t.get("bridge"): note("escaliers : couverts, en étage ou sur un ouvrage"); continue
            li = shapely.LineString(P)
            if li.length < 1.5 or carre(*li.interpolate(.5, normalized=True).coords[0]) is None: note("escaliers : trop courts ou hors des carrés livrés"); continue
            if sum(li.intersection(G[i]).length for i in A.query(li)) > .15 * li.length: note("escaliers : dans un bâtiment"); continue
            if 1310 < P[:, 0].mean() < 1500 and 1030 < P[:, 1].mean() < 1210: note("escaliers : au château, qui a son modèle"); continue
            if li.intersection(N).length > .3 * li.length: note("escaliers : sur l'eau"); continue
            z = sol(P); dz = float(z.max() - z.min())
            if z.min() < -50 or dz < .3: note("escaliers : le sol ne monte pas"); continue
            w = re.match(r"[\d.]+", t.get("width", "")); nb = re.match(r"\d+$", t.get("step_count", "")); nm = int(nb.group()) if nb and 1 < int(nb.group()) < 400 else max(2, round(dz / .16)); nm = min(nm, max(2, int(li.length / .25)))
            esc.append([round(float(w.group()), 1) if w and .5 < float(w.group()) < 30 else 2., nm, int(bool(w)) + 2 * int(bool(nb)), [round(float(v), 2) for v in np.c_[P, z].ravel()]]); note("escaliers")
    json.dump({"bassins": bas, "escaliers": esc}, open(W + "parcs.json", "w"), ensure_ascii=False); print("  %d bassins (%d m²) · %d escaliers, %d marches, %d m · %s" % (len(bas), sum(q["s"] for q in bas), len(esc), sum(q[1] for q in esc), sum(shapely.LineString(np.array(q[3]).reshape(-1, 3)[:, :2]).length for q in esc), bilan))


# ------------------------------------------------------------------ le fichier de la page
PLAFOND = {"bust": 4.5, "stele": 4., "stone": 3., "inscription": 3., "statue": 12.}; DEJA_OEUVRES = {"Les Anneaux"}
LIEUX = {"Miroir d'eau", "Le Dragon"}                             # lieux connus qui ne sont ni une œuvre ni un monument dans OpenStreetMap, et que la page dessine


def ecrit():
    """objets.json : tout ce qui précède, allégé. Les œuvres posées sur un bâtiment (plaques, bustes de façade, statues d'attique) n'y sont pas : rien ne dit à quelle hauteur du mur elles se trouvent."""
    B = json.load(open(W + "bateaux.json")); T = json.load(open(W + "trains.json")); Œ = json.load(open(W + "oeuvres.json")); G = {"loire": 0, "sevre": 1, "calme": 2}
    bat = [[int(q["s"] == "ponton"), q["x"], q["y"], q["a"], q["L"], q["l"], q["h"], G[q["e"]], q["n"] or 0, [v for t in q["t"] for v in t]] for q in B]
    if os.path.exists(W + "pontons_osm.json"): bat += [[1, q["x"], q["y"], q["a"], q["L"], q["l"], q["h"], G[q["e"]], q["n"] or 0, [v for t in q["t"] for v in t], q["osm"], q["nom"]] for q in json.load(open(W + "pontons_osm.json"))]      # ceux d'OpenStreetMap : 1 largeur supposée, 2 largeur écrite ou relevée ; puis le nom
    Hs = json.load(open(W + "hauts.json")) if os.path.exists(W + "hauts.json") else []; bat = [b for b in bat if not any(q["g"] == "grue" and b[6] > 10 and np.hypot(b[1] - q["x"], b[2] - q["y"]) < 25 for q in Hs)]      # une grue de quai n'est pas un bateau
    oe = [{k: v for k, v in q.items() if v not in (None, False) and k != "b"} for q in Œ if not q["b"] and not q["n"].startswith("Plaque") and q["n"] not in DEJA_OEUVRES]
    for q in oe:
        if q.get("h") and not q.get("hs") and q["h"] > PLAFOND.get(q["s"], 16): del q["h"]      # le LiDAR a pris un arbre ou un mât voisin
    out = {"lisez_moi": "Écrit par app/scripts/jumeau_objets.py. Repère : x est, y nord, mètres depuis le centre ; altitudes NGF. bateaux : [ponton, x, y, cap, longueur, largeur, hauteur, nappe (0 Loire, 1 Sèvre, 2 niveau fixe), niveau, tranches de l'arrière à l'avant (écart, demi-largeur, hauteur en dm ; rouge, vert, bleu) ; pour un ponton d'OpenStreetMap, 1 (largeur supposée) ou 2 (largeur connue), puis son nom]. abris : [sol, hauteur, rouge, vert, bleu, contour x, y…]. terrains : g genre, s sport, x y z centre et sol, c teinte, puis soit a L l (cap, longueur, largeur d'un rectangle), soit t (contour x, y…) et tr (trous) ; en pente : px, py (mètres de dénivelé par mètre vers l'est et vers le nord, autour de x y où le sol vaut z) et, s'il est bombé, pc (termes x², xy, y², en m par m²) ; un sol qu'aucun plan ne suit (skateparks) est découpé en morceaux plats de même o, le numéro OpenStreetMap ; sp : le sport d'un terrain dessiné sans ses lignes. jeux : [x, y, sol, cap, longueur, largeur, hauteur, rouge, vert, bleu]. hauts : g genre (cheminee, mat, eau, grue), x y z, h hauteur, s source de la hauteur (2 OpenStreetMap, 1 LiDAR), d diamètre, a L hf cap, portée et pointe de la flèche d'une grue. bassins : x y z, s surface, t contour, b margelle. escaliers : [largeur, marches, 1 largeur écrite + 2 marches comptées, x y z en chaque point].", "vol": "mars et avril 2024", "bateaux": bat, "trains": T["trains"], "poteaux": T["poteaux"], "portiques": T["portiques"], "oeuvres": oe, "abris": json.load(open(W + "abris.json")), "terrains": json.load(open(W + "terrains.json")) if os.path.exists(W + "terrains.json") else [], "jeux": json.load(open(W + "jeux.json")) if os.path.exists(W + "jeux.json") else [], "hauts": Hs, **(json.load(open(W + "parcs.json")) if os.path.exists(W + "parcs.json") else {})}
    json.dump(out, open(C + "objets.json", "w"), ensure_ascii=False, separators=(",", ":")); print("  objets.json %d Ko · %d bateaux, %d pontons, %d trains, %d poteaux, %d portiques, %d œuvres (dont %d à la hauteur mesurée), %d constructions absentes de la carte" % (os.path.getsize(C + "objets.json") / 1024, sum(1 for b in bat if not b[0]), sum(b[0] for b in bat), len(T["trains"]), len(T["poteaux"]), len(T["portiques"]), len(oe), sum(1 for q in oe if q.get("h")), len(out["abris"])))


ETAPES = {"extrait": extrait, "bateaux": bateaux, "trains": trains, "oeuvres": oeuvres, "abris": abris, "tri": tri, "cimetieres": cimetieres, "tombes": tombes, "terrains": terrains, "repose": repose, "pontons": pontons, "clos": clos, "clos_ponts": clos_ponts, "clos_places": clos_places, "jeux": jeux, "hauts": hauts, "parcs": parcs, "ecrit": ecrit}
if __name__ == "__main__":
    for e in sys.argv[1:] or ["extrait"]: print(e, flush=True); ETAPES[e]()
