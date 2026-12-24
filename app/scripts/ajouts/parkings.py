"""Les parkings de surface : les véhicules que le LiDAR a vus le jour du vol, et le tracé des places d'OpenStreetMap.
    .venv/bin/python -I app/scripts/ajouts/parkings.py            écrit app/site/jumeau/couches/ajouts/parkings.json
    .venv/bin/python -I app/scripts/ajouts/parkings.py x y rayon  écrit en plus data/jumeau/objets/ajouts/parkings_plan.png : les points, les amas gardés (vert) et écartés (rouge) autour de ce point

Véhicules. Dans chaque contour amenity=parking d'osm_parcs.json (hors souterrains, à étages, sur un toit, couverts, hors niveau 0), les points non classés du LiDAR entre 0,4 et 4,2 m
au-dessus du sol sont groupés de proche en proche (60 cm). Le pare-brise ne renvoie presque rien : le capot d'un fourgon ou le coffre d'une voiture fait souvent un petit amas à part, qu'on rattache à l'amas
qu'il prolonge dans l'axe (à moins d'un mètre, 1,9 m au plus, plus bas que le toit ; on y renonce si la voiture en devient trop longue).
Un amas est une voiture si son rectangle englobant orienté fait 3 à 5,5 m de long, 1,4 à 2,4 m de large, 1,1 à 1,85 m de haut, s'il est plein (cases de 50 cm occupées aux deux tiers),
si le tiers de ses points au moins est près du haut (un toit) et le dixième plus bas (un capot, un coffre) : sinon c'est un buisson, un talus, un auvent, un muret, une remorque.
C'est un fourgon ou un camion à partir de 1,85 m de haut (jusqu'à 3,6 m ; 4 à 7 m de long, jusqu'à 13 m s'il dépasse 2,2 m de haut ; 1,7 à 2,6 m de large, 2,8 m au-delà de 7 m) si son toit est à plat
et si un bout est bas (le capot, la cabine) : une boîte haute d'un bout à l'autre est un abri, un conteneur, une baraque de chantier, ou un toit de fourgon dont le capot n'a pas été retrouvé ; elle est écartée (un car aussi).
Ce qui dépasse du toit sur une petite partie (hayon levé, coffre de toit) ne compte pas dans la hauteur.
Un amas trop grand (des voitures flanc contre flanc) est découpé par ses toits (les points de plus de 1,25 m), chaque point allant au toit le plus proche le long de la carrosserie ;
les morceaux qui n'ont pas la taille d'un véhicule sont écartés ; la largeur des autres, lue dans une bande bornée, est moins sûre (le fichier le dit, bit 12 de la teinte).
Sont mesurés : la place, le cap (à un demi-tour près : l'avant est supposé du côté opposé à l'habitacle, du côté du capot), la longueur, la largeur, la hauteur. Le genre et la forme sont supposés.
La teinte est celle de la photo aérienne, prise un autre jour : elle n'est pas forcément celle du véhicule (un gris de même clarté quand la photo montre du feuillage).
Écartés encore : sous un arbre ou un auvent (le dessus du LiDAR est plus de 1,5 m au-dessus de l'amas), recouvert à 30 % par un bâtiment, à cheval sur un mur ou une clôture d'OpenStreetMap, dans un abri, un abri à vélos
ou un massif d'OpenStreetMap, mêlé à des points que le LiDAR classe « bâtiment » (abri, auvent), deux rectangles qui se recouvrent, les morceaux de travers par rapport à leurs voisins,
ce qui a plus d'un mètre de dénivelé sous lui (bord de rampe, de fosse), ce qui est dans une place de stationnement de rue ou mord dessus de plus de 15 % (stationnement.geojson : la maquette y gare déjà des voitures), sur une chaussée de la BD TOPO.

Places. Les contours amenity=parking_space d'osm_ajouts.json, hors bâtiments, hors niveaux, hors parkings couverts, hors places de rue déjà dessinées, avec l'altitude du sol en chaque sommet (le dessin ne trace que les côtés dans le sens de la longueur ; les quatre pour les places réservées aux personnes handicapées).
Fichier : p = parkings [nom, accès, capacité] ; v = véhicules, 9 entiers chacun [x dm, y dm, z cm, cap °, longueur dm, largeur dm, hauteur dm, teinte (4 bits par couleur ; plus 4096 si le véhicule sort d'une rangée découpée), parking] ;
e = places [genre (0 ordinaire, 1 handicapés, 2 livraison, 3 secours), x, y, z, dx, dy, dz…] (premier sommet en m, les suivants en écarts de dm, dm, cm)."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import math, shapely, commun
import scipy.spatial as sp
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
LIEN = .6; PLUS = .2; HMIN, HMAX = .4, 4.2; TOIT = 1.25; FOURGON = 1.85      # à partir de 1,85 m (1,9 m une fois arrondi dans le fichier), le dessin est celui d'un fourgon
ACCES = {"yes": 1, "public": 1, "permissive": 1, "private": 2, "no": 2, "permit": 2, "residents": 2, "customers": 3, "destination": 3, "delivery": 4}
VUE = [float(v) for v in sys.argv[1:4]] if len(sys.argv) >= 4 else None; trace_vue = []


def amas(P, lien=LIEN):
    """Étiquette de chaque point : les points à moins de `lien` l'un de l'autre vont ensemble."""
    if len(P) < 2: return np.zeros(len(P), int)
    pr = sp.cKDTree(P).query_pairs(lien, output_type="ndarray"); return connected_components(coo_matrix((np.ones(len(pr), "u1"), (pr[:, 0], pr[:, 1])), shape=(len(P), len(P))), directed=False)[1]


def mesure(P, h):
    """Le rectangle englobant orienté d'un amas : (centre, cap, longueur, largeur, hauteur, remplissage), ou None."""
    r = shapely.MultiPoint(P).minimum_rotated_rectangle
    if r.geom_type != "Polygon": return None
    q = np.array(r.exterior.coords)[:4]; a, b = q[1] - q[0], q[2] - q[1]; a, b = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a); L, l = float(np.hypot(*a)), float(np.hypot(*b)); c = q.mean(0); u = a / (L or 1); v = np.array([-u[1], u[0]])
    s, t = (P - c) @ u, (P - c) @ v; ns, nt = max(1, round(L / .5)), max(1, round(l / .5)); i = np.clip(((s / (L or 1) + .5) * ns).astype(int), 0, ns - 1); j = np.clip(((t / (l or 1) + .5) * nt).astype(int), 0, nt - 1); plein = len(set(zip(i.tolist(), j.tolist()))) / (ns * nt)
    H = float(np.percentile(h, 95))
    if H >= FOURGON:                                                 # ce qui dépasse sur moins de 40 % de la longueur ou ne fait pas le quart des points (un hayon levé, un coffre de toit, une échelle) n'est pas le toit : la hauteur est celle du reste
        m = h > H - .4; m2 = h > H - .3
        if np.ptp(s[m]) < .4 * L and (~m).sum() >= 15 and np.percentile(h[~m], 95) < FOURGON: H = float(np.percentile(h[~m], 95))
        elif m2.mean() < .25 and (~m2).sum() >= 15 and np.percentile(h[~m2], 95) < FOURGON: H = float(np.percentile(h[~m2], 95))
    toit = h > .82 * H; d = float(s[toit].mean()) if toit.any() else 0.      # l'habitacle est en retrait vers l'arrière : l'avant est de l'autre côté
    m = h > H - .4; pente = abs(float(np.polyfit(s[m], h[m], 1)[0])) if m.sum() >= 12 and np.ptp(s[m]) > 2 else 0.      # la pente du toit, le long du véhicule
    bas = 0.                                                         # la part d'un bout (ses 80 derniers centimètres, en cases de 40 cm) dont le dessus est au moins 45 cm sous le toit : un capot, une cabine
    for sd in (s + L / 2, L / 2 - s):
        k = sd < .8
        if k.sum() < 3: continue
        _, inv = np.unique(np.floor(sd[k] / .4).astype(int) * 100 + np.floor((t[k] + l / 2) / .4).astype(int), return_inverse=True); top = np.zeros(inv.max() + 1); np.maximum.at(top, inv, h[k])
        if len(top) >= 3: bas = max(bas, float(((top <= H - .45) & (top >= .3 * H + .15)).mean()))      # ni trop bas : sous un toit de 2,9 m, un « capot » de 80 cm est autre chose (un auvent et ce qu'il abrite)
    cap = math.atan2(u[1], u[0]) + (math.pi if d > .1 else 0); return c, cap, L + PLUS, l + PLUS, H, plein, abs(d) > .1, float((h > .6 * H).mean()), bas, pente, float((h > H - .4).mean())


def capot(I, R, ecart=.45, cote=False):
    """Le pare-brise ne renvoie presque rien au LiDAR : le capot d'un fourgon (ou le coffre d'une voiture) fait alors un petit amas à part, dans l'axe, à moins d'un mètre.
    On rattache à l'amas I ceux des points R qui prolongent son rectangle d'un bout (1,9 m au plus, sans trou de plus de 50 cm, sur 90 cm de large au moins, plus bas que le toit). D'un seul côté : le mieux fourni.
    `cote` : on renonce si ces points bas continuent sur le côté, hors de la largeur du véhicule (c'est alors une voiture garée en travers, pas un capot)."""
    q = mesure(T[I, :2], T[I, 2]) if len(R) >= 6 else None
    if q is None: return I
    c, cap, L, l, H = q[:5]; L -= PLUS; l -= PLUS
    if not (2.2 <= L <= 12 and 1.2 <= l <= 2.8 and 1.1 <= H <= 3.6): return I
    u = np.array([math.cos(cap), math.sin(cap)]); s = (T[R, :2] - c) @ u; t = (T[R, :2] - c) @ [-u[1], u[0]]; h = T[R, 2]; plus = []
    if cote: A = np.array(AT.query_ball_point(c, L / 2 + 3.), int); sA = (T[A, :2] - c) @ u; tA = (T[A, :2] - c) @ [-u[1], u[0]]; hA = T[A, 2]
    for sg in (1, -1):
        d = sg * s - L / 2; k = np.where((d > -.2) & (d <= 1.9) & (np.abs(t) <= l / 2 + .15) & (h <= H - ecart) & (h >= .5))[0]
        if len(k) < 6: continue
        k = k[np.argsort(d[k])]; saut = np.diff(np.r_[min(0., d[k[0]]), d[k]])
        if saut[0] > 1.: continue
        fin = np.where(saut[1:] > .5)[0]; k = k[: fin[0] + 1] if len(fin) else k
        if cote and max(((dA > -.2) & (dA <= d[k[-1]] + .1) & (tA * g > l / 2 + .15) & (tA * g <= l / 2 + 1.) & (hA <= H - ecart) & (hA >= .5)).sum() for g in (1, -1) for dA in [sg * sA - L / 2]) > .5 * len(k): continue
        if len(k) >= 6 and np.ptp(t[k]) >= .9: plus.append((len(k), sg, R[k]))
    return np.concatenate([I, max(plus)[2]]) if plus else I


def genre(L, l, H, plein, n):
    """None si l'amas a la taille d'un véhicule, sinon la raison de l'écarter."""
    if n < 25 or L < 3 or l < 1.4: return "trop petit"
    if H < 1.1: return "trop bas"
    if H > 3.6: return "trop haut"
    if l > (2.4 if H < FOURGON else 2.6 + (.2 if L > 7 else 0)) or L > 13 or (L > 5.5 and H < FOURGON) or (L > 7 and H < 2.2): return "trop grand"      # une voiture : 5,5 m et 2,4 m au plus, rétroviseurs compris
    if L > 7 and l < 2.: return "trop étroit pour un car"
    if plein < (.85 if L > 7 else .66): return "creux"
    return None


def decoupe(P, h):
    """Un amas trop grand (des voitures garées flanc contre flanc), coupé par ses toits : chaque groupe de points de plus de 1,25 m est un toit, et chaque point va au toit le plus proche
    en suivant la carrosserie de proche en proche (un pas qui passe par un point bas, entre deux voitures, compte quatre fois)."""
    m = np.where(h > TOIT)[0]
    if len(m) < 8 or len(P) > 60000: return []
    e = amas(P[m], .45); nb = np.bincount(e); bons = np.where(nb >= 8)[0]
    if not len(bons): return []
    pr = sp.cKDTree(P).query_pairs(LIEN, output_type="ndarray"); d = np.hypot(*(P[pr[:, 0]] - P[pr[:, 1]]).T) * np.where(np.minimum(h[pr[:, 0]], h[pr[:, 1]]) < .75, 4., 1.) + 1e-6; G = coo_matrix((d, (pr[:, 0], pr[:, 1])), shape=(len(P), len(P))).tocsr()
    src = m[np.isin(e, bons)]; dist, _, s = dijkstra(G, directed=False, indices=src, min_only=True, return_predecessors=True); lab = np.full(len(P), -1); lab[m] = e; ok = (s >= 0) & (dist < 3.5); lab = np.where(ok, lab[np.clip(s, 0, None)], -1)
    out = []
    for i in bons:                                                   # de chaque morceau, on ne garde que la bande large d'une voiture (2,3 m, ou 2,7 m pour un fourgon) qui prend le plus de points autour de l'axe du toit : les points égarés du voisin tombent
        J = np.where(lab == i)[0]
        if len(J) < 25: continue
        c = P[m[e == i]].mean(0); Q = P[J] - c; dl = 1.35 if np.percentile(h[J], 95) >= 1.9 else 1.15; mieux = None
        for a in np.radians(np.arange(0, 180, 4)):
            t = Q @ [-math.sin(a), math.cos(a)]; k = (np.abs(t) < dl) & (np.abs(Q @ [math.cos(a), math.sin(a)]) < 3.5)
            if mieux is None or k.sum() > mieux[0].sum(): mieux = (k, t)
        k, t = mieux; nb = np.bincount(np.clip(((t[k] + dl) / .2).astype(int), 0, int(2 * dl / .2)), minlength=int(2 * dl / .2) + 1); mi = len(nb) // 2; s0 = .35 * np.median(nb[mi - 3:mi + 3]); g = d = mi      # puis les bords : on s'arrête où la bande se vide (moins du tiers des points du milieu)
        while g > 0 and nb[g - 1] >= s0: g -= 1
        while d < len(nb) - 1 and nb[d + 1] >= s0: d += 1
        k &= (t >= -dl + g * .2) & (t <= -dl + (d + 1) * .2)
        if k.sum() >= 25: out.append(J[k])
    return out


# ------------------------------------------------------------------ les contours des parkings
PK = []; bilan_p = {"sans contour": 0, "hors carrés": 0, "souterrain, à étages, sur un toit ou couvert": 0}
for e in osm("osm_parcs.json", amenity="parking"):
    t = e["tags"]
    if t.get("parking") in ("underground", "multi-storey", "rooftop") or t.get("location") == "underground" or t.get("covered") in ("yes", "roof") or t.get("building") or t.get("indoor") or t.get("layer", "0") != "0" or t.get("level", "0") != "0": bilan_p["souterrain, à étages, sur un toit ou couvert"] += 1; continue
    if e["type"] != "way" or not ferme(e): bilan_p["sans contour"] += 1; continue
    g = shapely.Polygon(trace(e)).buffer(0)
    if g.is_empty or not any(carre(x, y) for x, y in [g.representative_point().coords[0], *trace(e)]): bilan_p["hors carrés"] += 1; continue
    PK.append((g, t))
GP = np.array([g for g, _ in PK]); AP = shapely.STRtree(GP); print(f"{len(PK)} parkings de surface, {sum(g.area for g in GP) / 1e4:.1f} ha · écartés : {bilan_p}", flush=True)
COUVERTS = shapely.union_all([shapely.Polygon(trace(e)).buffer(0) for e in osm("osm_parcs.json", amenity="parking") if e["type"] == "way" and ferme(e) and (e["tags"].get("parking") in ("underground", "multi-storey", "rooftop") or e["tags"].get("covered") in ("yes", "roof") or e["tags"].get("building"))]); shapely.prepare(COUVERTS)

# ------------------------------------------------------------------ ce qui est déjà dessiné ou roule : places de rue, chaussées
E = np.array([min(CADRES[n][0] for n in LIVRES), min(CADRES[n][1] for n in LIVRES), max(CADRES[n][2] for n in LIVRES), max(CADRES[n][3] for n in LIVRES)]) - [*O, *O]
RUE = []
for f in json.load(open(BRUT + "stationnement.geojson"))["features"]:
    c = np.array(f["geometry"]["coordinates"][0], float); x, y = xy(c[:, 0], c[:, 1])
    if E[0] < x[0] < E[2] and E[1] < y[0] < E[3]: RUE.append(shapely.Polygon(np.c_[x, y]))
RUE = np.array(RUE); AR = shapely.STRtree(RUE)
CH, LCH = [], []
for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"]:
    q = f["properties"]; g = f["geometry"]
    if not g or q["etat_de_l_objet"] != "En service" or q["nature"] not in ("Route à 1 chaussée", "Rond-point", "Route à 2 chaussées", "Type autoroutier", "Bretelle") or str(q["position_par_rapport_au_sol"] or "0") != "0": continue
    p = np.array(g["coordinates"], float)[:, :2] - O
    if p[:, 0].max() < E[0] or p[:, 0].min() > E[2] or p[:, 1].max() < E[1] or p[:, 1].min() > E[3]: continue
    CH.append(shapely.LineString(p)); LCH.append(float(q["largeur_de_chaussee"] or 0) or 4.)
CH = np.array(CH); LCH = np.array(LCH); AC = shapely.STRtree(CH); print(f"{len(RUE)} places de rue, {len(CH)} tronçons de chaussée", flush=True)


AUTRES = []                                                          # ce qu'OpenStreetMap relève là et qui n'est pas un véhicule : abris, abris à vélos, massifs, œuvres
for f_, tg, r in (("osm.json", {"amenity": "shelter"}, .5), ("osm_ajouts.json", {"amenity": "bicycle_parking"}, 1.5), ("osm_parcs.json", {"landuse": "flowerbed"}, .3), ("osm.json", {"tourism": "artwork"}, 2.), ("osm_ajouts.json", {"amenity": "trolley_bay"}, 1.5), ("osm_ajouts.json", {"amenity": "recycling"}, 1.5), ("osm.json", {"amenity": "recycling"}, 1.5)):
    for e in osm(f_, **tg):
        g = trace(e)
        if len(g): AUTRES.append((shapely.Polygon(g) if ferme(e) else shapely.LineString(g) if len(g) > 1 else shapely.Point(g[0])).buffer(r))
AUTRES = np.array(AUTRES); AA = shapely.STRtree(AUTRES)
MURS = np.array([shapely.LineString(trace(e)) for e in osm("osm_clos.json") if e["tags"].get("barrier") in ("wall", "fence", "retaining_wall", "city_wall") and len(trace(e)) > 1]); AM = shapely.STRtree(MURS)


def deja(x, y, r):
    """r : le rectangle du véhicule. Une place de rue qui en couvre 15 % suffit (la maquette y gare déjà des voitures) ; un bâtiment, s'il en couvre 30 % (les emprises ne sont pas justes au mètre)."""
    p = shapely.Point(x, y)
    if len(AA.query(p, predicate="intersects")): return "un abri, un massif ou un conteneur d'OpenStreetMap"
    if len(AR.query(p.buffer(.4), predicate="intersects")) or sum(RUE[k].buffer(0).intersection(r).area for k in AR.query(r, predicate="intersects")) > .15 * r.area: return "dans une place de rue déjà dessinée"
    A_, G_ = batiments()
    if sum(G_[k].intersection(r).area for k in A_.query(r, predicate="intersects")) > .3 * r.area: return "dans un bâtiment"
    i = AC.query(p.buffer(8)); i = [k for k in i if CH[k].distance(p) < max(1.2, LCH[k] / 2 - .3)]
    if i: return "sur une chaussée"
    if dans_bati(x, y, 0): return "dans un bâtiment"
    return None


# ------------------------------------------------------------------ les points du LiDAR dans les parkings, puis les véhicules
T = []; T6 = []
for n in LIVRES:
    b = np.array(CADRES[n], float) - [*O, *O]; i = AP.query(shapely.box(*b), predicate="intersects")
    if not len(i): continue
    U = shapely.union_all(shapely.buffer(GP[i], 1.)); shapely.prepare(U); N = nuage(n); x0, y0, x1, y1 = U.bounds; m = (N["k"] == 1) & (N["h"] >= HMIN) & (N["h"] <= HMAX) & (N["x"] > x0) & (N["x"] < x1) & (N["y"] > y0) & (N["y"] < y1); m[m] = shapely.contains_xy(U, N["x"][m], N["y"][m])
    if m.sum(): T.append(np.c_[N["x"][m], N["y"][m], N["h"][m], np.full(m.sum(), LIVRES.index(n))])
    m = (N["k"] == 6) & (N["h"] >= 1.) & (N["h"] <= 8.) & (N["x"] > x0) & (N["x"] < x1) & (N["y"] > y0) & (N["y"] < y1); m[m] = shapely.contains_xy(U, N["x"][m], N["y"][m]); T6.append(np.c_[N["x"][m], N["y"][m]])      # ce que le LiDAR classe « bâtiment » hors des emprises : abris, auvents, cabanons
    commun._c.pop("n:" + n, None)                                    # 107 carrés : on ne garde pas tous les nuages en mémoire
T = np.concatenate(T).astype(float); n0 = len(T)
T6 = np.concatenate(T6).astype(float); A6 = sp.cKDTree(T6)
# un mât, un tronc ou une branche basse collés à une voiture la grandiraient : au-dessus de 1,9 m, on ne garde que les points d'une surface (un toit), ceux qui ont au moins cinq voisins à la même hauteur
hauts_ = np.where(T[:, 2] > 1.9)[0]; ar = sp.cKDTree(T[hauts_, :2]); vois = ar.query_ball_point(T[hauts_, :2], .6); seul = np.array([(np.abs(T[hauts_[v], 2] - T[i, 2]) < .25).sum() < 6 for i, v in zip(hauts_, vois)], bool) if len(hauts_) else np.zeros(0, bool)
T = np.delete(T, hauts_[seul], 0); print(f"{n0} points hors sol dans les parkings, dont {seul.sum()} points hauts isolés retirés (mâts, troncs, branches)", flush=True)
lab = amas(T[:, :2]); o = np.argsort(lab, kind="stable"); bornes = np.r_[0, np.cumsum(np.bincount(lab))]; print(f"{lab.max() + 1} amas", flush=True)
_x, _y = T[o, 0], T[o, 1]; PETIT = np.hypot(np.maximum.reduceat(_x, bornes[:-1]) - np.minimum.reduceat(_x, bornes[:-1]), np.maximum.reduceat(_y, bornes[:-1]) - np.minimum.reduceat(_y, bornes[:-1])) <= 2.6; AT = sp.cKDTree(T[:, :2])
V = []; refus = {}


def garde(I, coupe=False, reste=None):
    """Mesure l'amas I : (None, véhicule) s'il a la taille d'un véhicule et rien contre lui, sinon (raison, None)."""
    n0 = len(I)
    if coupe: I = capot(I, reste, .45, True) if reste is not None else I        # un morceau d'amas découpé : son capot est parmi les points que le découpage a laissés
    else:                                                            # un amas entier : son capot ou son coffre est un petit amas voisin (2,6 m au plus)
        c0 = T[I, :2].mean(0); J = np.array(AT.query_ball_point(c0, 9.), int); J = J[(lab[J] != lab[I[0]]) & PETIT[lab[J]]]; I = capot(I, J, .3)
    P, h = T[I, :2], T[I, 2]; q = mesure(P, h)
    if len(I) > n0 and (q is None or genre(*q[2:6], len(I)) == "trop grand"): I = I[:n0]; P, h = T[I, :2], T[I, 2]; q = mesure(P, h)      # rallongé, il devient trop long : ce n'était pas son capot
    if q is None: return "trop petit", None
    c, cap, L, l, H, plein, su, egal, bas, pente, toit = q; r = genre(L, l, H, plein, len(I))
    if r: return r, None
    if toit < .32: return "sans toit net : moins du tiers des points près du haut (un buisson, un talus, une haie, un tas)", None
    if H < FOURGON and (h < H - .3).mean() < .1: return "plat d'un bout à l'autre, sans capot ni coffre (un toit seul, un auvent, un muret, une remorque)", None      # une voiture vue d'en haut : un toit, et plus bas un capot ou un coffre
    if H >= FOURGON:                                                   # un fourgon, un camion : il est haut sur toute sa longueur (sinon la hauteur lue n'est pas la sienne), son toit est à plat, et un bout au moins est bas (le capot, la cabine)
        if egal < .5: return "hauteur inégale (un mur, un mât ou une benne contre le véhicule)", None
        if pente > .07: return "toit en pente (un abri, un auvent)", None
        if bas < .6: return "haut d'un bout à l'autre, sans capot ni cabine (abri, conteneur, baraque de chantier, toit de fourgon seul)", None
        if L < 4. or l < 1.7: return "trop court ou trop étroit pour un fourgon", None
        if l > 2.35 and L < 5.5: return "trop large pour sa longueur (une baraque de chantier, un conteneur)", None
    u = np.array([math.cos(cap), math.sin(cap)]); w = np.array([-u[1], u[0]]); a_, b_ = L / 2 - .3, l / 2 - .3
    k6 = A6.query_ball_point(c, L / 2 + .5); d6 = T6[k6] - c
    if len(k6) and ((np.abs(d6 @ u) < L / 2 + .2) & (np.abs(d6 @ w) < l / 2 + .2)).sum() >= 8: return "mêlé à un abri ou un auvent que le LiDAR classe bâtiment", None
    if len(AM.query(shapely.Polygon(np.array([u * a_ + w * b_, u * a_ - w * b_, -u * a_ - w * b_, -u * a_ + w * b_]) + c), predicate="intersects")): return "à cheval sur un mur ou une clôture d'OpenStreetMap", None
    if coupe and (plein < .75 or L < 3.3 or (H < 1.9 and L > 5.5) or (H >= 2. and (plein < .85 or L < 4.2 or l < 1.7))): return "morceau douteux", None      # un morceau d'amas découpé n'est gardé que s'il a tout d'un véhicule
    r = deja(*c, shapely.Polygon(np.array([u * L / 2 + w * l / 2, u * L / 2 - w * l / 2, -u * L / 2 - w * l / 2, -u * L / 2 + w * l / 2]) + c))
    if r: return r, None
    j = I[:: max(1, len(I) // 16)]; au = float(np.median(dessus(T[j, 0], T[j, 1]) - sol(T[j, 0], T[j, 1])))
    if au > H + 1.5: return "sous un arbre ou un auvent", None
    zc = sol(*(np.array([u * L / 2 + w * l / 2, u * L / 2 - w * l / 2, -u * L / 2 - w * l / 2, -u * L / 2 + w * l / 2]) + c).T)
    if zc.max() - zc.min() > 1.: return "au bord d'une rampe, d'une fosse ou d'un mur de soutènement (plus d'un mètre de dénivelé sous le véhicule)", None      # il serait dessiné à moitié dans le vide
    k = [k for k in AP.query(shapely.Point(*c), predicate="intersects")]
    if not k: return "hors du contour", None
    if shapely.contains_xy(COUVERTS, *c): return "dans un parking couvert", None
    if carre(*c) is None: return "hors carrés", None
    col = np.median(photo(carre(*c), P[:, 0], P[:, 1]), 0)
    if col[1] > col[0] + 6 and col[1] > col[2] + 6: col = np.full(3, .3 * col[0] + .59 * col[1] + .11 * col[2])      # la photo montre du feuillage (elle est d'une autre saison) : un gris de même clarté plutôt qu'une voiture verte
    return None, (float(c[0]), float(c[1]), float(sol(*c)[0]), cap, L, l, H, col, min(k, key=lambda a: GP[a].area), coupe, plein, su, len(I) > n0)


def compte(r): refus[r] = refus.get(r, 0) + 1


for a in range(len(bornes) - 1):
    I = o[bornes[a]:bornes[a + 1]]
    if len(I) < 25: compte("trop petit"); continue
    r, q = garde(I)
    if VUE: trace_vue.append((I, r))
    if q: V.append(q); continue
    if r == "trop grand":
        Js = decoupe(T[I, :2], T[I, 2]); reste = np.setdiff1d(I, I[np.concatenate(Js)]) if Js else I[:0]; M = [garde(I[J], True, reste) for J in Js]; M = [q for r2, q in M if q]
        if len(M) >= 3:                                              # des voitures garées en rang sont parallèles (ou d'équerre) : un morceau de travers est un mélange de deux voisines
            caps = np.array([q[3] for q in M]) % (math.pi / 2); med = math.atan2(np.median(np.sin(4 * caps)), np.median(np.cos(4 * caps))) / 4; ec = np.abs((caps - med + math.pi / 4) % (math.pi / 2) - math.pi / 4); n0 = len(M); M = [q for q, e in zip(M, ec) if e < math.radians(22)]
            for _ in range(n0 - len(M)): compte("morceau de travers")
        V += M
        if M: continue
    compte(r)

# doublons : deux rectangles qui se recouvrent (plus de 8 % du plus petit) : on garde d'abord les amas entiers, puis les plus pleins
def rect(q):
    u = np.array([math.cos(q[3]), math.sin(q[3])]); w = np.array([-u[1], u[0]]); return shapely.Polygon(np.array([u * q[4] / 2 + w * q[5] / 2, u * q[4] / 2 - w * q[5] / 2, -u * q[4] / 2 - w * q[5] / 2, -u * q[4] / 2 + w * q[5] / 2]) + q[:2])


V.sort(key=lambda q: (q[9], -q[10])); R = [rect(q) for q in V]; AV = shapely.STRtree(R); pris = np.zeros(len(V), bool)
for i, q in enumerate(V):
    if any(pris[k] and R[k].intersection(R[i]).area > .08 * min(R[k].area, R[i].area) for k in AV.query(R[i]) if k != i): compte("double"); continue
    pris[i] = True
V = [q for q, p in zip(V, pris) if p]; XY = np.array([q[:2] for q in V]); CAP = np.array([q[3] for q in V]) % (math.pi / 2); ecart = lambda a, b: np.abs((a - b + math.pi / 4) % (math.pi / 2) - math.pi / 4); bon = np.ones(len(V), bool)
for i, vo in enumerate(sp.cKDTree(XY).query_ball_point(XY, 7.)):      # un morceau découpé de travers par rapport à ses voisins, eux-mêmes d'accord entre eux : un mélange de deux voitures
    vo = [k for k in vo if k != i]
    if not V[i][9] or len(vo) < 2: continue
    med = math.atan2(np.median(np.sin(4 * CAP[vo])), np.median(np.cos(4 * CAP[vo]))) / 4
    if np.median(ecart(CAP[vo], med)) < math.radians(10) and ecart(CAP[i], med) > math.radians(20): bon[i] = False; compte("morceau de travers")
V = sorted([q for q, p in zip(V, bon) if p], key=lambda q: (q[8], q[0])); decoupes = sum(q[9] for q in V); sens = sum(q[11] for q in V)
util = sum(1 for q in V if round(q[6], 1) >= 1.9 and round(q[4], 1) <= 7); gros = sum(1 for q in V if round(q[4], 1) > 7)      # comme le dessin, sur les valeurs arrondies du fichier
print(f"{len(V)} véhicules : {len(V) - util - gros} voitures, {util} utilitaires, {gros} camions · {decoupes} tirés d'un amas découpé · sens trouvé pour {sens} · capot ou coffre rattaché à {sum(q[12] for q in V)} · écartés : {refus}", flush=True)
print("  longueur médiane %.1f m, largeur %.1f m, hauteur %.1f m" % tuple(np.median([q[k] for q in V]) for k in (4, 5, 6)))

# ------------------------------------------------------------------ le tracé des places
PL = []; bilan_e = {"sans contour": 0, "hors carrés": 0, "à l'intérieur ou en étage": 0, "dans un bâtiment ou un parking couvert": 0, "place de rue déjà dessinée": 0, "sur un pont": 0, "contour démesuré": 0, "double": 0}; vus = set()
for e in osm("osm_ajouts.json", amenity="parking_space"):
    t = e["tags"]
    if e["type"] != "way" or not ferme(e): bilan_e["sans contour"] += 1; continue
    p = trace(e)[:-1]; c = p.mean(0)
    if carre(*c) is None or any(carre(*q) is None for q in p): bilan_e["hors carrés"] += 1; continue
    if t.get("indoor") or t.get("level", "0") != "0" or t.get("layer", "0") != "0" or t.get("location") == "underground" or t.get("parking") in ("underground", "multi-storey", "rooftop") or t.get("covered") == "yes": bilan_e["à l'intérieur ou en étage"] += 1; continue
    if t.get("bridge") or t.get("tunnel"): bilan_e["sur un pont"] += 1; continue
    if dans_bati(*c, 0) or shapely.contains_xy(COUVERTS, *c): bilan_e["dans un bâtiment ou un parking couvert"] += 1; continue
    g = shapely.Polygon(p).buffer(0)
    if len(p) > 12 or g.area > 80 or g.area < 4: bilan_e["contour démesuré"] += 1; continue
    if len(AR.query(shapely.Point(*c).buffer(.4), predicate="intersects")): bilan_e["place de rue déjà dessinée"] += 1; continue
    k = (round(c[0]), round(c[1]))
    if k in vus: bilan_e["double"] += 1; continue
    vus.add(k); z = sol(p[:, 0], p[:, 1]); g_ = {"disabled": 1, "delivery": 2, "emergency": 3}.get(t.get("parking_space"), 0); r = [g_, round(float(p[0, 0]), 1), round(float(p[0, 1]), 1), round(float(z[0]), 2)]
    for q, zz in zip(p[1:], z[1:]): r += [int(round((q[0] - p[0, 0]) * 10)), int(round((q[1] - p[0, 1]) * 10)), int(round((zz - z[0]) * 100))]
    PL.append(r)
print(f"{len(PL)} places tracées ({sum(q[0] == 1 for q in PL)} pour personnes handicapées, {sum(q[0] == 2 for q in PL)} de livraison) · écartées : {bilan_e}", flush=True)

# ------------------------------------------------------------------ le fichier
ip = {}; p_out = []; v_out = []
for x, y, z, cap, L, l, H, col, k, coupe, *_ in V:
    if k not in ip:
        t = PK[k][1]; c = t.get("capacity", ""); ip[k] = len(p_out); p_out.append([t.get("name", ""), ACCES.get(t.get("access"), 0), int(c) if c.isdigit() else 0])
    v_out += [int(round(x * 10)), int(round(y * 10)), int(round(z * 100)), int(round(math.degrees(cap))) % 360, int(round(L * 10)), int(round(l * 10)), int(round(H * 10)), (int(col[0]) >> 4) << 8 | (int(col[1]) >> 4) << 4 | int(col[2]) >> 4 | (4096 if coupe else 0), ip[k]]
ecrit("parkings", {"p": p_out, "v": v_out, "e": PL}, f"· {len(V)} véhicules dans {len(p_out)} parkings, {len(PL)} places tracées")

if VUE:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from PIL import Image
    cx, cy, R = VUE; n = carre(cx, cy); a = np.asarray(Image.open(f"{D}{n}_sol/rvb.png").convert("RGB")); b = CADRES[n]; fig, ax = plt.subplots(figsize=(13, 13), dpi=100); ax.imshow(a, extent=(b[0] - 50 - O[0], b[2] + 50 - O[0], b[1] - 50 - O[1], b[3] + 50 - O[1]), alpha=.4)
    m = (abs(T[:, 0] - cx) < R) & (abs(T[:, 1] - cy) < R); ax.scatter(T[m, 0], T[m, 1], c=T[m, 2], s=5, cmap="turbo", vmin=.3, vmax=3)
    for g in GP[AP.query(shapely.box(cx - R, cy - R, cx + R, cy + R))]: ax.plot(*np.array(g.exterior.coords).T, "b-", lw=1)
    for I, r in trace_vue:
        c = T[I, :2].mean(0)
        if abs(c[0] - cx) < R and abs(c[1] - cy) < R and r and r not in ("ok coupé", "trop petit"): ax.text(c[0], c[1], r, color="red", fontsize=7, ha="center")
    for x, y, z, cap, L, l, H, col, k, coupe, *_ in V:
        if abs(x - cx) < R and abs(y - cy) < R:
            u = np.array([math.cos(cap), math.sin(cap)]); w = np.array([-u[1], u[0]]); q = np.array([u * L / 2 + w * l / 2, u * L / 2 - w * l / 2, -u * L / 2 - w * l / 2, -u * L / 2 + w * l / 2, u * L / 2 + w * l / 2]) + [x, y]; ax.plot(q[:, 0], q[:, 1], "-", color="lime" if not coupe else "magenta", lw=1.5); ax.plot([x, x + u[0] * L / 2], [y, y + u[1] * L / 2], "-", color="k", lw=1); ax.text(x, y, "%.1f×%.1f×%.1f" % (L, l, H), fontsize=6, ha="center", va="bottom")
    for r in PL:
        p = np.array([[0, 0], *np.array(r[4:]).reshape(-1, 3)[:, :2] / 10]) + r[1:3]; ax.plot(*np.r_[p, p[:1]].T, "-", color="orange", lw=.8)
    ax.set_xlim(cx - R, cx + R); ax.set_ylim(cy - R, cy + R); fig.tight_layout(); fig.savefig("data/jumeau/objets/ajouts/parkings_plan.png"); print("data/jumeau/objets/ajouts/parkings_plan.png")
