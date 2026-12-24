"""Chantier `velos` : les stationnements pour vélos d'OpenStreetMap que les relevés de Nantes Métropole n'ont pas (amenity=bicycle_parking, osm_ajouts.json).
    .venv/bin/python -I app/scripts/ajouts/velos.py      écrit app/site/jumeau/couches/ajouts/velos.json

Déjà dessinés ailleurs (mobilier.js) : les arceaux et les abris de Nantes Métropole (arceaux.geojson, abris_velos.geojson). On écarte donc tout stationnement
d'OpenStreetMap à moins de 6 m d'un de ces points, et aussi le double probable : à moins de 10 m d'un point de Nantes Métropole qu'aucun autre stationnement
d'OpenStreetMap ne touche, ou à moins de 15 m quand en plus le nombre de places concorde (Nantes Métropole compte les arceaux, OpenStreetMap les places : deux par arceau).
Écartés encore : hors des carrés livrés, à l'intérieur (indoor, level ≠ 0, location, bicycle_parking=building, parking=underground), sans mobilier (informal, floor),
ceux dont le relevé lui-même doute qu'ils existent (fixme), sur un pont ou sur l'eau, dans un bâtiment de la carte, collés à une station de vélos en libre-service déjà dessinée, en double.
Les stations de réparation (amenity=bicycle_repair_station) sont dessinées par le chantier `rue` : pas ici.

Place : celle d'OpenStreetMap, sur le sol du LiDAR ; un point à moins de 35 cm d'une façade est ramené à 35 cm du mur.
Sens d'une rangée : le grand côté du tracé quand OpenStreetMap en donne un ; sinon supposé, le long de la façade toute proche ou de la rue la plus proche (BD TOPO).
Deux rangées supposées qui se recouvriraient sont deux stationnements côte à côte : on les met en travers de la ligne qui les joint (sens 6).
Abris : contour d'OpenStreetMap, sinon tache de points du LiDAR (toit entre 1,9 et 3,8 m), sinon lu sur la photo aérienne (PHOTO : abris vitrés que le LiDAR traverse), sinon taille supposée.
Un toit n'est dessiné au-dessus d'arceaux « couverts » que si la tache du LiDAR est nette (voir nette()) : pleine, plate, isolée, hors de tout bâtiment. Sinon ce peut être un auvent, un porche, un camion.
Une hauteur n'est dite mesurée que si les points sont dans l'emprise dessinée.

Un objet = un stationnement : [x, y, z, genre, n, places, cap, sens, pente, couvert, accès, L, l, h, mesures, nom, contour]
  genre   0 arceaux · 1 potelets · 2 râtelier · 3 abri fermé · 4 boxes · 5 points d'attache · 6 toit sur arceaux
  n       pièces dessinées (arceaux, potelets, boxes) ; places : celles d'OpenStreetMap, 0 si le relevé ne le dit pas
  cap     direction de la rangée, en degrés depuis l'est, vers le nord ; sens : d'où elle vient (0 inconnue, 1 la rue, 2 la façade, 3 le tracé d'OpenStreetMap, 4 le LiDAR, 5 la photo aérienne, 6 en travers de la ligne vers le stationnement voisin)
  pente   du sol le long de la rangée, en cm par mètre
  couvert 0 non, 1 oui, 2 pas dit ; accès : rang dans ACCES (le même ordre que dans velos.js)
  L, l, h longueur, largeur, hauteur en mètres ; mesures : 1 si L et l viennent du tracé d'OpenStreetMap, 2 du LiDAR, 8 de la photo aérienne ; + 4 si h vient du LiDAR ; sinon supposées ; + 16 si OpenStreetMap ne dit pas le genre (des arceaux sont alors supposés) ; + 32 si la tache du LiDAR n'est pas nette (dimensions approximatives)
  nom     celui d'OpenStreetMap, ou 0 ; contour : [[est, nord]…] autour du centre, pour un abri dont OpenStreetMap donne le tracé"""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, importlib.util, math, shapely
from scipy import ndimage
from scipy.spatial import cKDTree
_s = importlib.util.spec_from_file_location("jci", "app/scripts/jumeau_circulation.py"); JC = importlib.util.module_from_spec(_s); _s.loader.exec_module(JC)      # les rues et les ponts, comme jumeau_mobilier.py
PAS, PAS_POT, LARG_BOX = .9, 1.5, .85; ACCES = ["", "yes", "permissive", "customers", "private", "members", "permit", "visitors", "students;staff"]
GENRE = {"stands": 0, "wide_stands": 0, "safe_loops": 0, None: 0, "bollard": 1, "bollards": 1, "rack": 2, "wall_loops": 2, "ground_slots": 2, "handlebar_holder": 2, "two-tier": 2, "shed": 3, "lockers": 4, "anchors": 5}
DEMI = {0: .42, 6: .42, 1: .2, 5: .15}      # demi-largeur d'une pièce, en travers de la rangée : rien de cela n'entre dans un mur
DOUTE = ("not found", "existe vraiment", "should be deleted")      # un fixme qui doute de l'existence même de l'objet
PHOTO = {14178279619: (-.2, 1., 8.5, 2.4, 41), 294732925: (-2., 1., 9.4, 2., 36)}      # nœud d'OpenStreetMap : décalage du centre (est, nord), longueur, largeur, direction, lus sur la photo aérienne de l'IGN (20 cm)
bilan = collections.Counter(); P = lambda p: shapely.Point(p[0] + O[0], p[1] + O[1])

# ------------------------------------------------------------------ ce qui est déjà dessiné, les rues, les ponts
NM, NB = [], []
for f in ("arceaux.geojson", "abris_velos.geojson"):
    for q in json.load(open(BRUT + f))["features"]: NM.append(xy(*q["geometry"]["coordinates"][:2])); NB.append(int(q["properties"].get("cyc_nb_place") or 0))
NM = np.array(NM); ANM = cKDTree(NM)
RUES = [shapely.LineString(q["p"][:, :2] - O) for q in JC.rues(200) if q["pos"] == 0]; AR = shapely.STRtree(RUES); TAB = JC.Tabliers(); AB, BAT = batiments()
ABRIS = np.array([place(e) for e in osm("osm.json", amenity="shelter") if place(e)] or [(1e9, 1e9)]); GARES = cKDTree(np.array([place(e) for e in osm("osm.json", amenity="bicycle_rental") if place(e)] or [(1e9, 1e9)]))      # abris et stations de vélos déjà dessinés par mobilier.js


def entier(v):
    try: return max(0, int(float(str(v).replace(",", ".").split()[0])))
    except (ValueError, IndexError): return 0


def dedans(t):
    """Vrai si le relevé dit que c'est à l'intérieur, en étage, en sous-sol ou sur un ouvrage."""
    return (t.get("indoor", "no") != "no" or str(t.get("level", "0")).strip() not in ("0", "0.0", "") or t.get("location") in ("underground", "indoor") or "building" in t.get("bicycle_parking", "") or t.get("parking") in ("underground", "multi-storey")
            or str(t.get("layer", "0")) not in ("0", "") or "bridge" in t or "tunnel" in t)


def tangente(l, p):
    """Direction (radians depuis l'est) d'une ligne au point le plus proche de p."""
    s = l.project(shapely.Point(p)); a, b = l.interpolate(max(0, s - .7)), l.interpolate(min(l.length, s + .7)); return math.atan2(b.y - a.y, b.x - a.x)


def sens(p, mur=4.):
    """La direction supposée d'une rangée : le long de la façade toute proche, sinon de la rue la plus proche, sinon de la façade à moins de 15 m, sinon inconnue."""
    pt = shapely.Point(p); k = AB.query_nearest(pt, max_distance=15.); f = None
    if len(k):
        b = BAT[k[0]].boundary; d = b.distance(pt)
        if d > .05: q = shapely.shortest_line(pt, b).coords[-1]; f = (d, math.atan2(q[1] - p[1], q[0] - p[0]) + math.pi / 2)
    if f and f[0] <= mur: return f[1], 2
    r = RUES[AR.nearest(pt)]
    if r.distance(pt) <= 30: return tangente(r, p), 1
    return (f[1], 2) if f else (0., 0)


def ecarte(p, m):
    """Un point collé à une façade est ramené à m mètres du mur, dehors."""
    pt = shapely.Point(p); k = AB.query_nearest(pt, max_distance=m)
    if not len(k): return p
    q = shapely.shortest_line(pt, BAT[k[0]].boundary).coords[-1]; d = math.dist(p, q); return p if d < 1e-3 or d >= m else (q[0] + (p[0] - q[0]) / d * m, q[1] + (p[1] - q[1]) / d * m)


def rangee(p, a, n, pas, dem=.05):
    """La plus longue rangée (au plus n pièces, larges de 2 × dem) qui passe par p sans entrer dans un bâtiment ni enjamber une marche du terrain (mur de quai, escalier, talus :
    chaque pièce à moins de 12 cm de la pente moyenne) : (nombre, centre, pente du sol le long de la rangée)."""
    u = np.array([math.cos(a), math.sin(a)]); p = np.array(p, float)
    for m in range(n, 1, -1):
        t = (np.arange(m) - (m - 1) / 2) * pas
        for s in sorted(np.arange(-(m - 1) / 2, (m - 1) / 2 + .01, .5), key=abs):      # on la fait glisser, le point relevé restant dedans
            c = p + u * s * pas; Q = c + t[:, None] * u
            if any(dans_bati(*q, dem) for q in Q): continue
            z = sol(*Q.T); z0 = float(sol(*c)[0])
            if not (np.isfinite(z).all() and np.isfinite(z0)): continue
            k = float(np.clip(np.polyfit(t, z, 1)[0], -.15, .15))
            if np.abs(z - z0 - k * t).max() <= .12: return m, (float(c[0]), float(c[1])), k
    return 1, (float(p[0]), float(p[1])), 0.


def autour(p, r):
    """Les points du LiDAR hors sol (eau exceptée) dans le carré de côté 2 r autour de p : positions (n, 2) et hauteurs au-dessus du sol."""
    N = nuage(carre(*p)); m = (np.abs(N["x"] - p[0]) < r) & (np.abs(N["y"] - p[1]) < r) & (N["k"] != 9); return np.c_[N["x"][m], N["y"][m]], N["h"][m]


def cadre(p, a, L, l):
    """Le rectangle de longueur L (dans la direction a) et de largeur l, centré sur p."""
    u = np.array([math.cos(a), math.sin(a)]); w = np.array([-u[1], u[0]]); c = np.array(p, float); return shapely.Polygon([c + u * L / 2 + w * l / 2, c - u * L / 2 + w * l / 2, c - u * L / 2 - w * l / 2, c + u * L / 2 - w * l / 2])


def nette(g, lo, hi):
    """Vrai si les points du LiDAR entre lo et hi mètres de haut dessinent bien l'emprise g : ils en remplissent 70 % (cases de 50 cm), tiennent dans 50 cm de hauteur,
    rien de haut ne la borde (moins de 15 points autour, à 1,2 m, pour 100 dedans : sinon c'est le bord d'un bâtiment, un auvent, une voiture plus longue…) et aucun bâtiment de la carte n'est dessous."""
    c = g.centroid; X, H = autour((c.x, c.y), math.sqrt(g.area) + 12); d = shapely.contains_xy(g, X[:, 0], X[:, 1]); b = d & (H > lo) & (H < hi)
    if b.sum() < 6: return False
    plein = len(np.unique(np.floor(X[b] / .5), axis=0)) * .25 / g.area; plat = np.percentile(H[b], 90) - np.percentile(H[b], 10)
    bord = (shapely.contains_xy(g.buffer(1.2, join_style="mitre"), X[:, 0], X[:, 1]) & ~d & (H > min(lo, 1.5)) & (H < 12)).sum() / b.sum(); bati = sum(BAT[j].intersection(g).area for j in AB.query(g)) / g.area
    return bool(plein >= .7 and plat <= .5 and bord <= .15 and bati <= .05)


def toit(p, r=2.5):
    """Le toit bas que le LiDAR voit au-dessus du point : (hauteur, longueur, largeur, direction, centre, nette ou non), ou (hauteur, None…) si aucune tache de points ne s'en détache, ou None."""
    n = carre(*p); h = haut(*p, r=r, q=90, hmin=1.7, hmax=4.2, mini=10)
    if h is None or not 1.9 <= h <= 3.8: return None
    N = nuage(n); m = (np.abs(N["x"] - p[0]) < 9) & (np.abs(N["y"] - p[1]) < 9) & (N["h"] > h - .7) & (N["h"] < h + .35) & (N["k"] != 9); X = np.c_[N["x"][m], N["y"][m]] - p
    g = np.zeros((36, 36), bool); ij = np.clip(((X + 9) / .5).astype(int), 0, 35); g[ij[:, 0], ij[:, 1]] = True; e, _ = ndimage.label(g, structure=np.ones((3, 3))); c = e[14:22, 14:22]; c = c[c > 0]; rien = (h, None, None, None, None, False)
    if not len(c): return rien
    k = np.bincount(c).argmax(); t = e == k; Q = X[e[ij[:, 0], ij[:, 1]] == k]
    if t[0].any() or t[-1].any() or t[:, 0].any() or t[:, -1].any() or len(Q) < 25: return rien      # la tache sort du cadre : un mur, un auvent, un camion… pas un abri isolé
    R = np.array(shapely.MultiPoint(Q).minimum_rotated_rectangle.exterior.coords)[:4]; a, b = math.dist(R[0], R[1]), math.dist(R[1], R[2]); L, l = max(a, b), min(a, b); d = R[1] - R[0] if a >= b else R[2] - R[1]
    if not (1.8 <= L <= 16 and 1.2 <= l <= 9 and math.hypot(*R.mean(0)) <= 3.5): return rien
    return h, L, l, math.atan2(d[1], d[0]), R.mean(0), nette(shapely.Polygon(R + p), h - .7, h + .35)


# ------------------------------------------------------------------ le tri
E = osm("osm_ajouts.json", amenity="bicycle_parking"); cand = []
for e in E:
    p = place(e); t = e["tags"]
    if p is None or carre(*p) is None: bilan["hors des carrés livrés"] += 1; continue
    if dedans(t): bilan["à l'intérieur, en étage ou dans un bâtiment d'après le relevé"] += 1; continue
    bp = t.get("bicycle_parking")
    if bp in ("informal", "floor"): bilan["sans mobilier (informal, floor)"] += 1; continue
    if bp not in GENRE: bilan[f"genre non dessiné ({bp})"] += 1; continue
    if any(m in t.get("fixme", "").lower() for m in DOUTE): bilan["existence mise en doute par le relevé lui-même (fixme)"] += 1; continue
    q = trace(e); g = None
    if e["type"] != "node" and len(q) >= 2: g = shapely.Polygon(q) if ferme(e) else shapely.LineString(q)
    cand.append((e, p, g))
Q = np.array([p for _, p, _ in cand]); d, i = ANM.query(Q)
for k, (e, p, g) in enumerate(cand):                              # la distance d'un contour à Nantes Métropole se compte depuis son bord
    if g is not None: j = ANM.query_ball_point(p, 60.); dd = [g.distance(shapely.Point(NM[a])) for a in j]; d[k], i[k] = (min(dd), j[int(np.argmin(dd))]) if dd else (99., 0)
pris = set(i[d < 6].tolist()); garde = []
for k, (e, p, g) in enumerate(cand):
    c = entier(e["tags"].get("capacity")); meme = c and NB[i[k]] and c in (NB[i[k]], 2 * NB[i[k]])
    if d[k] < 6: bilan["à moins de 6 m d'un relevé de Nantes Métropole (déjà dessiné)"] += 1; continue
    if i[k] not in pris and (d[k] < 10 or d[k] < 15 and meme): bilan["double probable d'un relevé de Nantes Métropole (6 à 15 m)"] += 1; continue
    if GARES.query(p)[0] < 3.5: bilan["collé à une station de vélos en libre-service déjà dessinée"] += 1; continue
    if TAB.a.query(P(p), predicate="intersects").size or TAB.eau.contains(P(p)): bilan["sur un pont ou sur l'eau"] += 1; continue
    if g is not None and g.geom_type == "Polygon":
        b = sum(BAT[j].intersection(g).area for j in AB.query(g) if BAT[j].intersects(g))
        if b > .3 * g.area or dans_bati(*p): bilan["dans un bâtiment de la carte"] += 1; continue
    elif dans_bati(*p): bilan["dans un bâtiment de la carte"] += 1; continue
    garde.append((e, p, g))
polys = [g for _, _, g in garde if g is not None and g.geom_type == "Polygon"]; reste = []
for e, p, g in sorted(garde, key=lambda v: (v[2] is None, -len(v[0]["tags"]), v[0]["id"])):      # les contours d'abord, puis les mieux renseignés
    if g is None and any(q.distance(shapely.Point(p)) < 1. for q in polys): bilan["double d'un contour"] += 1; continue
    if any(math.dist(p, q[1]) < 1. for q in reste): bilan["double à moins de 1 m"] += 1; continue
    reste.append((e, p, g))

# ------------------------------------------------------------------ le dessin de chacun
out = []; VOIS = {}; arr = lambda v, n=1: round(float(v), n)
for e, p, g in sorted(reste, key=lambda v: v[0]["id"]):
    t = e["tags"]; bp = t.get("bicycle_parking"); G = GENRE[bp]; places = entier(t.get("capacity")); couv = {"no": 0, "yes": 1}.get(t.get("covered"), 2); acc = ACCES.index(t["access"]) if t.get("access") in ACCES else 0
    L = l = h = pente = 0.; mes = 0; cont = None; flou = 16 * (bp is None); construit = g is not None and g.geom_type == "Polygon" and t.get("building", "no") != "no"      # un contour étiqueté building : un abri bâti
    if construit and couv == 2: couv = 1
    if g is not None and g.geom_type == "Polygon":               # un contour : ses dimensions et son grand côté
        R = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]; s1, s2 = math.dist(R[0], R[1]), math.dist(R[1], R[2]); L, l = max(s1, s2), min(s1, s2); v = R[1] - R[0] if s1 >= s2 else R[2] - R[1]; a, o, mes = math.atan2(v[1], v[0]), 3, 1; p = tuple(R.mean(0))
        if G in (3, 4) or couv == 1: cont = [[arr(x - p[0]), arr(y - p[1])] for x, y in np.array(g.exterior.coords)[:-1]]
    elif g is not None:                                           # une ligne : sa longueur et son sens
        c = np.array(g.coords); L = g.length; a, o, mes = math.atan2(c[-1][1] - c[0][1], c[-1][0] - c[0][0]), 3, 1; m = g.interpolate(.5, normalized=True); p = (m.x, m.y)
    else: p = ecarte(p, .5 if G == 0 else .35); a, o = sens(p, 6. if bp == "wall_loops" else 4.)
    T = toit(p, max(2.5, l / 2) if mes else 3.5 if G == 3 else 2.5) if couv == 1 or G == 3 else None
    if e["id"] in PHOTO and e["type"] == "node" and G == 3: dx, dy, L, l, a = PHOTO[e["id"]]; p = (p[0] + dx, p[1] + dy); a = math.radians(a); o = 5; mes |= 8      # l'abri vitré, lu sur la photo
    elif T and T[1] and not mes and (G == 3 or G == 0 and T[5]):      # l'abri vu d'en haut par le LiDAR : sa taille. Au-dessus d'arceaux, seulement si la tache est nette ; un abri fermé existe de toute façon, une tache floue donne sa taille approchée
        L, l, a, o = T[1], T[2], T[3], 4; mes |= 2 if T[5] else 34; p = (p[0] + T[4][0], p[1] + T[4][1])
    if G == 0 and couv == 1 and (mes & 2 or cont) or G == 3 and cont and t.get("wall") == "no": G = 6      # des arceaux sous un toit que le LiDAR voit nettement, ou dont OpenStreetMap donne le contour ; un abri relevé sans murs
    if G in (3, 6) and not cont and float(np.hypot(*(ABRIS - p).T).min()) < 4: bilan["abri d'OpenStreetMap déjà dessiné au même endroit"] += 1; continue
    if G in (3, 6) and T and (T[1] or cont): h = T[0]; mes |= 4   # la hauteur n'est mesurée que sur la tache elle-même, ou dans le contour d'OpenStreetMap
    if G in (0, 1, 5, 6):
        pas, par = PAS_POT if G == 1 else PAS, 1 if G == 5 else 2; nv = min(12, max(1, math.ceil(places / par))) if places else (min(12, max(2, int(L / pas))) if mes & 1 else 2)
        if mes & 11 and L: nv = max(1, min(nv, int((L - .2) / pas) + 1))
        n, c, pente = rangee(p, a, nv, pas, DEMI[G])
        if G == 6: h = h or 2.4
        else:
            if o in (1, 2): VOIS[len(out)] = (p, nv, pas)
            p = c
    elif G == 2:
        if not mes:                                               # les deux bouts de la barre restent hors des murs
            L = min(10., max(1.2, places * .35)) if places else 2.; k = max(1, round(L / PAS))
            if o in (1, 2): VOIS[len(out)] = (p, k + 1, L / k)
            n, p, pente = rangee(p, a, k + 1, L / k); L = (n - 1) * L / k if n > 1 else 1.
        else: u = np.array([math.cos(a), math.sin(a)]) * L / 2; pente = float(np.clip(np.diff(sol(*np.array([np.array(p) - u, np.array(p) + u]).T))[0] / max(1., L), -.15, .15))
        n = 1; h = 1.05 if bp == "handlebar_holder" else .35
    elif G == 4:
        n = min(12, max(1, places)) if places else 2
        if mes & 1: n = max(1, min(n, int(L / LARG_BOX)))
        else: n, p, _ = rangee(p, a, n, LARG_BOX); L, l = n * LARG_BOX, 1.95
        pente = 0.; h = haut(*p, r=1.2, q=90, hmin=.9, hmax=2.6, mini=6) or 0.      # la hauteur des boxes : seulement si la tache du LiDAR est la leur, pas celle d'une voiture ou d'une haie
        if 1. <= h <= 2.5 and nette(cadre(p, a, L, l), .9, 2.6): mes |= 4
        else: h = 1.3
    else:                                                         # abri fermé
        if not mes & 11: L, l = min(12., max(3., places * .35 + .6)) if places else 4., 2.2; k = max(1, round(L / PAS)); n, p, _ = rangee(p, a, k, PAS); L = L if n == k else max(2., n * PAS)
        n = 1; h = h or 2.3
    if G in (3, 4, 6) and cont is None and dans_bati(*p, .2): bilan["dans un bâtiment de la carte"] += 1; continue
    z = float(sol(*p)[0])
    if G in (3, 4, 6): u = np.array([math.cos(a), math.sin(a)]); w = np.array([-u[1], u[0]]); z = float(np.nanmedian(sol(*np.array([np.array(p) + u * i_ * L / 2.2 + w * j_ * l / 2.2 for i_ in (-1, 0, 1) for j_ in (-1, 0, 1)]).T)))
    if not np.isfinite(z) or z < -50: bilan["sol inconnu"] += 1; VOIS.pop(len(out), None); continue
    q = [arr(p[0]), arr(p[1]), arr(z, 2), G, n, places, round(math.degrees(a)) % 360, o, round(pente * 100), couv, acc, arr(L), arr(l), arr(h), mes | flou, t.get("name") or 0]
    out.append(q + ([cont] if cont else []))

# ------------------------------------------------------------------ deux rangées supposées qui se recouvrent : deux stationnements côte à côte, pas bout à bout
emp = lambda q: cadre(q[:2], math.radians(q[6]), (q[11] if q[3] == 2 else (q[4] - 1) * (PAS_POT if q[3] == 1 else PAS)) + .3, 2 * DEMI.get(q[3], .2)); cles = sorted(VOIS); F = [emp(out[k]) for k in cles]; AF = shapely.STRtree(F) if F else None
for i_, k in enumerate(cles):
    for j_ in (AF.query(F[i_], predicate="intersects") if AF else []):
        m = cles[j_]
        if m <= k or out[k][7] == 6 or out[m][7] == 6: continue
        a = math.atan2(VOIS[m][0][1] - VOIS[k][0][1], VOIS[m][0][0] - VOIS[k][0][0]) + math.pi / 2; neuf = []      # en travers de la ligne qui joint les deux points relevés
        for kk in (k, m):
            pp, nv, pas = VOIS[kk]; q = list(out[kk]); n, c, pente = rangee(pp, a, nv, pas, DEMI.get(q[3], .05)); q[:3] = [arr(c[0]), arr(c[1]), arr(float(sol(*c)[0]), 2)]; q[6:9] = [round(math.degrees(a)) % 360, 6, round(pente * 100)]
            if q[3] == 2: q[11] = arr((n - 1) * pas if n > 1 else 1.)
            else: q[4] = n
            neuf.append(q)
        if not emp(neuf[0]).intersects(emp(neuf[1])) and all(np.isfinite(q[2]) for q in neuf): out[k], out[m] = neuf

NOMS = ["arceaux", "potelets", "râteliers", "abris fermés", "boxes", "points d'attache", "toits sur arceaux"]; cpt = collections.Counter(q[3] for q in out); pieces = collections.Counter()
for q in out: pieces[q[3]] += q[4]
print("écartés :"); [print(f"  {v:5d}  {k}") for k, v in bilan.most_common()]
print("gardés :", ", ".join(f"{cpt[k]} {NOMS[k]}" + (f" ({pieces[k]} pièces)" if pieces[k] > cpt[k] else "") for k in range(7)))
print(f"places : {sum(q[5] > 0 for q in out)} d'après OpenStreetMap, {sum(q[5] == 0 for q in out)} non renseignées (nombre supposé) · couverts : {sum(q[9] == 1 for q in out)} · sens de la rangée : "
      + ", ".join(f"{sum(q[7] == k for q in out)} {n}" for k, n in enumerate(["inconnu", "le long de la rue (supposé)", "le long de la façade (supposé)", "d'après le tracé", "d'après le LiDAR", "d'après la photo aérienne", "en travers de la ligne vers le voisin (supposé)"]))
      + f" · dimensions : {sum(q[14] & 1 for q in out)} d'après le tracé, {sum(q[14] & 2 > 0 for q in out)} au LiDAR (dont {sum(q[14] & 32 > 0 for q in out)} sur une tache floue), {sum(q[14] & 8 > 0 for q in out)} sur la photo · hauteurs au LiDAR : {sum(q[14] & 4 > 0 for q in out)} · genre non précisé (arceaux supposés) : {sum(q[14] & 16 > 0 for q in out)}")
ecrit("velos", {"v": out}, f"· {len(out)} objets")
