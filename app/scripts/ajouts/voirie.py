"""Chantier « voirie » : les équipements de voirie d'OpenStreetMap que ni jumeau_mobilier.py ni le chantier « rue » ne dessinent.
    .venv/bin/python -I app/scripts/ajouts/voirie.py      écrit app/site/jumeau/couches/ajouts/voirie.json (dessin : app/site/jumeau/ajouts/voirie.js)

Relevés lus (aucun téléchargement) : data/jumeau/brut/mobilier/osm_ajouts.json (tout), osm.json (conteneurs de tri déjà dessinés), osm_parcs.json (contours des parkings),
stationnement.geojson (places de Nantes Métropole). La BD TOPO de l'IGN (data/jumeau/brut/routes.geojson) ne sert qu'à tourner les objets et à écarter les ponts.

Genres :
  gl  glissières de sécurité (barrier=guard_rail, tracés) : une lisse sur des poteaux tous les 4 m, posés un à un sur le sol du LiDAR.
  pk  entrées de parking (amenity=parking_entrance) : un portique bas, plaqué à la façade quand il y en a une à moins de 2 m. Les accès piétons (foot=yes, access=no) ne sont pas des rampes : écartés.
  ap  stations d'autopartage (amenity=car_sharing) : un totem. Un seul par nom de station (le relevé le plus récent), aucun pour un relevé qu'OpenStreetMap dit introuvable sur place.
  bn  bennes et points d'apport (amenity=waste_disposal) : un conteneur type, à plus de 4 m d'un conteneur de tri déjà dessiné.
  st  stations de mesure (man_made=monitoring_station) : boucle de comptage, borne, mât, armoire, cabine, abri météo, pieu ou repère de crue, selon monitoring:*.
Non dessinés : les valideurs de titres (amenity=ticket_validator : tous portent barrier=gate, que le chantier « rue » dessine, et sont dans la gare),
les falaises (natural=cliff : le relief du LiDAR les porte), les bornes escamotables (aucune dans le relevé).

Écartés : hors des carrés livrés, à l'intérieur (indoor, level ou layer ≠ 0, souterrain), dans un bâtiment, sur ou sous un pont (BD TOPO hors sol et tablier vu au LiDAR : le sol du LiDAR y est celui
du dessous), en double, et ce que le chantier « rue » dessine déjà au même point (barrier=* sur une entrée de parking, amenity=clock sur un compteur).

Fichier : {"gl": [[x, y, altitude, hauteur, source de la hauteur (0 supposée, 1 LiDAR), matière (0 acier, 1 bois), longueur, [dx, dy, dz, …]]],   un point tous les 4 m, depuis le premier
           "pk": [[x, y, altitude, cap, sens (0 rue la plus proche : supposé, 1 contour du parking, 2 façade, 3 voie d'accès, 4 rampe vue au LiDAR), hauteur libre, source (0 supposée, 1 OSM), genre (0 ?, 1 souterrain, 2 à étages), accès (0 ?, 1 privé, 2 clients, 3 public, 4 fermé, 5 taxis), nom, déplacement]],
           "ap": [[x, y, altitude, cap, places (0 : non précisé), réseau, nom, déplacement, genre du déplacement (1 bord d'une place de Nantes Métropole, 2 bord de la chaussée, 3 bord du contour d'OpenStreetMap), place incertaine d'après OpenStreetMap (1)]],
           "bn": [[x, y, altitude, cap, genre (0 non précisé, 1 ordures, 2 biodéchets, 3 tri), hauteur vue au LiDAR (0 : rien vu), sens (0 rue : supposé, 1 tracé OSM)]],
           "st": [[x, y, altitude, cap, forme, mesure, hauteur, source (0 supposée, 1 LiDAR), nom, sens compté (0 ?, 1 un sens, 2 deux sens), largeur, longueur, pied sous une cabine en bord de quai, support (1 lampadaire : un mât type est dessiné ; 2 poteau de caténaire relevé à moins de 2 m, que le chantier « rail » dessine : le boîtier seul, à la place du poteau ; 3 poteau de caténaire non retrouvé : mât type)]],
           "t": [textes]}
cap en degrés (0 = l'est, 90 = le nord) ; nom et réseau : numéro dans "t" plus un (0 : aucun).
Une hauteur n'est dite « mesurée au LiDAR » que pour un objet isolé (voir isole()) : un mur, une clôture, une haie, une voiture ou le mât d'un autre objet ne comptent pas."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, math
import shapely

# ---------------------------------------------------------------- rues et ponts de la BD TOPO, parkings, places
def _arbre(L): a = np.array(L); return shapely.STRtree(a), a
_b = np.array([CADRES[n] for n in LIVRES]); _cadre = (_b[:, 0].min() - 60, _b[:, 1].min() - 60, _b[:, 2].max() + 60, _b[:, 3].max() + 60); _r, _rl, _p, _pl = [], [], [], []
for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"]:
    if f["geometry"]["type"] != "LineString": continue
    c = np.array(f["geometry"]["coordinates"], float)[:, :2]; q = f["properties"]
    if c[:, 0].max() < _cadre[0] or c[:, 0].min() > _cadre[2] or c[:, 1].max() < _cadre[1] or c[:, 1].min() > _cadre[3] or len(c) < 2: continue
    l = shapely.LineString(c - O); pos = str(q.get("position_par_rapport_au_sol") or "0")
    if pos == "0" and q.get("nature") != "Bac ou liaison maritime": _r.append(l); _rl.append(float(q.get("largeur_de_chaussee") or 0))
    elif pos not in ("0", "-1", "-2", "-3"): _p.append(l); _pl.append(float(q.get("largeur_de_chaussee") or 6))
RUES = _arbre(_r); PONTS = _arbre(_p) if _p else None
PARCS = [shapely.Polygon(trace(e)) for e in osm("osm_parcs.json", amenity="parking") if e["type"] == "way" and ferme(e)]; PARCS = _arbre([g for g in PARCS if g.is_valid and g.area > 20])
VOIES = [(e["tags"], trace(e)) for e in osm("osm_ajouts.json") if e["type"] == "way" and e["tags"].get("highway") in ("service", "residential", "unclassified", "living_street")]
TXT = []; ECART = collections.defaultdict(collections.Counter)


def pres(T, x, y, R):
    """La ligne la plus proche à moins de R mètres : (distance, angle de la ligne à cet endroit, point le plus proche), ou None."""
    p = shapely.Point(x, y); i = T[0].query_nearest(p, max_distance=R)
    if not len(i): return None
    l = T[1][i[0]]; s = l.project(p); a, b, q = l.interpolate(max(0., s - .6)), l.interpolate(min(l.length, s + .6)), l.interpolate(s)
    return float(l.distance(p)), math.atan2(b.y - a.y, b.x - a.x), (q.x, q.y)


def pont(x, y):
    """Vrai sur ou sous un pont : un tronçon de la BD TOPO hors sol passe là, et le LiDAR voit un dessus à plus de 1 m au-dessus de son sol à moins de 1,5 m
    (le tablier). Là, le sol du LiDAR est celui du dessous : on n'y pose rien. Aux abords d'un pont, où dessus et sol se confondent, on est sur la terre ferme."""
    if PONTS is None: return False
    p = shapely.Point(x, y)
    if not any(PONTS[1][i].distance(p) <= _pl[i] / 2 + 2.5 for i in PONTS[0].query(p.buffer(12))): return False
    g = np.array([[dx, dy] for dx in (-1.5, 0, 1.5) for dy in (-1.5, 0, 1.5)]) + (x, y); return bool((dessus(g[:, 0], g[:, 1]) - sol(g[:, 0], g[:, 1])).max() > 1.)


def interieur(t):
    """Vrai si les étiquettes disent : dedans, à un autre niveau que le sol, ou sous terre."""
    niv = lambda v: str(v).replace(",", ".").strip() not in ("", "0", "0.0")
    return t.get("indoor") in ("yes", "room", "area", "corridor") or t.get("location") in ("underground", "indoor") or ("level" in t and niv(t["level"])) or ("layer" in t and niv(t["layer"]))


def refus(g, e, p, libre=True):
    """Écarte ce qui est hors carrés, dedans, sur un pont, ou (libre=True) dans un bâtiment. Rend True si l'objet est écarté."""
    r = "hors des carrés livrés" if p is None or carre(*p) is None else "à l'intérieur ou sous terre (étiquettes)" if interieur(e["tags"]) else "sur ou sous un pont" if pont(*p) else "dans un bâtiment" if libre and dans_bati(*p) else None
    if r: ECART[g][r] += 1
    return r is not None


def texte(s):
    s = " ".join(str(s or "").split())[:60]
    if not s: return 0
    if s not in TXT: TXT.append(s)
    return TXT.index(s) + 1


def nombre(t, *cles, mini=0., maxi=1e9):
    for k in cles:
        try: v = float(str(t[k]).replace(",", ".").split()[0])
        except (KeyError, ValueError, IndexError): continue
        if mini <= v <= maxi: return v
    return None


def cap_rue(x, y, R=20.):
    """Cap de la rue la plus proche de la BD TOPO, en degrés, ou None."""
    r = pres(RUES, x, y, R); return None if r is None else math.degrees(r[1])


def chaussee(x, y):
    """Si le point est dans une chaussée de la BD TOPO (à moins d'une demi-largeur de son axe) : le point du bord le plus proche, 0,6 m au-delà. None sinon, ou si le point est sur l'axe (on ne sait pas de quel côté aller)."""
    p = shapely.Point(x, y); m = None
    for i in RUES[0].query(p.buffer(12)):
        d = float(RUES[1][i].distance(p))
        if _rl[i] > 0 and d < _rl[i] / 2 - .3 and (m is None or d < m[0]): m = (d, int(i))
    if m is None or m[0] < .2: return None
    l = RUES[1][m[1]]; q = l.interpolate(l.project(p)); v = np.array([x - q.x, y - q.y]); return np.array([q.x, q.y]) + v / np.hypot(*v) * (_rl[m[1]] / 2 + .6)


def isole(x, y, r, hmin, hmax, q=95., mini=4, large=1.6):
    """Hauteur (centile q) d'un objet ISOLÉ que le LiDAR voit à moins de r mètres du point, entre hmin et hmax au-dessus du sol : ses points tiennent dans `large` mètres, et presque rien d'aussi haut
    ne les prolonge dans les 2,5 m autour. Sinon None : c'est un mur, une clôture, une haie, une voiture, un bord de bâtiment, et la hauteur de l'objet reste supposée."""
    n = carre(x, y)
    if n is None: return None
    N = nuage(n); R = r + 2.5; m = (np.abs(N["x"] - x) < R) & (np.abs(N["y"] - y) < R) & (N["h"] > hmin) & (N["k"] != 9); X, Y, H = N["x"][m], N["y"][m], N["h"][m]; d = np.hypot(X - x, Y - y); a = (d < r) & (H < hmax)
    if a.sum() < mini or math.hypot(float(np.ptp(X[a])), float(np.ptp(Y[a]))) > large or ((d >= r) & (d < R)).sum() > .25 * a.sum(): return None
    return float(np.percentile(H[a], q))


def rampe(x, y):
    """Le sens d'une entrée posée au bas d'une rampe à ciel ouvert que le LiDAR a relevée : à 5 m du point, le sol est plus haut de 1,2 m ou plus presque partout (les murs de la trémie, la rue),
    sauf dans un seul couloir de 120° au plus, la rampe, qu'on retrouve à 6 ou 8 m. Rend le cap qui tourne le dos à ce couloir (vers le dedans du parking), ou None si le relief ne le dit pas nettement.
    Contrôlé sur les trois entrées dont OpenStreetMap donne aussi le contour du parking : moins de 15° d'écart."""
    a = np.radians(np.arange(0, 360, 15)); z0 = float(sol(x, y)[0]); C = {}
    for r in (5, 6, 8):
        z = sol(x + r * np.cos(a), y + r * np.sin(a)) - z0; med = float(np.median(z)); bas = z < med - 1.
        if med >= 1.2 and 1 <= bas.sum() <= 8 and int((bas & ~np.roll(bas, 1)).sum()) == 1: C[r] = math.degrees(math.atan2(float(np.sin(a[bas]).mean()), float(np.cos(a[bas]).mean())))
    c = C.get(8, C.get(6))
    if 5 not in C or c is None or abs((c - C[5] + 180) % 360 - 180) > 45: return None
    return c + 180


def alt(x, y): return round(float(sol(x, y)[0]), 2)
def a1(v): return round(float(v), 1)
def deg(a): return int(round(a)) % 360
def court(l):
    """Ôte les zéros de fin de ligne."""
    l = list(l)
    while l and l[-1] == 0: l.pop()
    return l


def bord(g, p, pas=.4):
    """Le point du contour de g le plus proche de p, et la direction (vecteur unité) qui entre dans g à cet endroit."""
    b = g.boundary; s = b.project(p); q = b.interpolate(s); a, c = b.interpolate(max(0., s - .3)), b.interpolate(min(b.length, s + .3)); t = np.array([c.x - a.x, c.y - a.y]); t /= (np.hypot(*t) or 1.); n = np.array([-t[1], t[0]])
    if not g.contains(shapely.Point(q.x + n[0] * pas, q.y + n[1] * pas)): n = -n
    return np.array([q.x, q.y]), n


# ---------------------------------------------------------------- glissières de sécurité
GL = []
for e in osm(barrier="guard_rail"):
    p = trace(e); t = e["tags"]
    if len(p) < 2 or carre(*p[0]) is None or carre(*p[-1]) is None: ECART["glissière"]["hors des carrés livrés"] += 1; continue
    if interieur(t) or t.get("bridge") or t.get("tunnel"): ECART["glissière"]["sur un pont ou sous terre (étiquettes)"] += 1; continue
    l = shapely.LineString(p); n = max(1, round(l.length / 4.)); q = np.array([l.interpolate(s).coords[0] for s in np.linspace(0, l.length, n + 1)])
    if any(pont(*a) for a in q): ECART["glissière"]["sur ou sous un pont"] += 1; continue
    if any(dans_bati(*a) for a in q): ECART["glissière"]["dans un bâtiment"] += 1; continue
    vus = [h for h in (haut(*a, r=1., hmin=.3, hmax=2.5, mini=3) for a in q) if h is not None]; h, s = .7, 0
    if len(vus) >= max(2, len(q) // 4):
        m = float(np.median(vus))
        if m > 1.25: ECART["glissière"][f"le LiDAR y voit un ouvrage de {m:.1f} m de haut : plutôt une grille ou une clôture qu'une glissière".replace(".", ",")] += 1; continue
        if m >= .45: h, s = m, 1
    z = sol(q[:, 0], q[:, 1]); d = np.c_[q - q[0], z - z[0]][1:]
    GL.append([a1(q[0, 0]), a1(q[0, 1]), round(float(z[0]), 2), round(h, 2), s, int(t.get("material") == "wood"), a1(l.length), [v for a in d for v in (a1(a[0]), a1(a[1]), round(float(a[2]), 2))]])

# ---------------------------------------------------------------- entrées de parking
PK = []; A, G = batiments()
for e in osm(amenity="parking_entrance"):
    t = e["tags"]; p = place(e)
    if p is None or carre(*p) is None: ECART["entrée de parking"]["hors des carrés livrés"] += 1; continue
    if interieur(t): ECART["entrée de parking"]["à l'intérieur ou sous terre (étiquettes level, layer)"] += 1; continue
    if "barrier" in t: ECART["entrée de parking"][f"porte aussi barrier={t['barrier']} : dessinée par le chantier « rue »"] += 1; continue
    if t.get("foot") in ("yes", "designated") and (t.get("access") == "no" or t.get("motor_vehicle") == "no"): ECART["entrée de parking"]["accès des piétons (foot=yes, access=no) : un escalier ou un ascenseur, pas une rampe"] += 1; continue
    if t.get("construction") == "yes": ECART["entrée de parking"]["en chantier d'après OpenStreetMap"] += 1; continue
    if pont(*p): ECART["entrée de parking"]["sur ou sous un pont"] += 1; continue
    P = shapely.Point(*p); i = A.query_nearest(P, max_distance=2.); pos, cap, sens, dep = np.array(p), None, 0, 0.
    if len(i):                                                      # une façade à moins de 2 m : le portique y est plaqué, il s'ouvre vers le dehors
        g = G[i[0]]; q, n = bord(g, P); dehors = q - n * .7
        if np.hypot(*(q - pos)) > 2.: ECART["entrée de parking"]["dans un bâtiment, à plus de 2 m de sa façade"] += 1; continue
        if dans_bati(*dehors): ECART["entrée de parking"]["entre deux bâtiments mitoyens (dans un bâtiment)"] += 1; continue
        dep = float(np.hypot(*(q - pos))); pos, cap, sens = q - n * .05, math.degrees(math.atan2(n[1], n[0])), 2
    if cap is None:                                                 # une voie d'accès d'OpenStreetMap qui finit ou commence à l'entrée
        for tv, w in VOIES:
            k = np.flatnonzero(np.hypot(*(w - pos).T) < .5)
            if not len(k) or len(w) < 2: continue
            k = int(k[0]); sous = tv.get("tunnel") in ("yes", "building_passage") or tv.get("covered") == "yes" or str(tv.get("layer", "0")).startswith("-")
            v = (w[1] - w[0] if k == 0 else w[-2] - w[-1] if k == len(w) - 1 else None) if sous else (w[-1] - w[-2] if k == len(w) - 1 else w[0] - w[1] if k == 0 else None)
            if v is not None and np.hypot(*v) > .5:
                cap, sens = math.degrees(math.atan2(v[1], v[0])), 3
                if sous: break
    if cap is None:                                                 # le contour d'un parking d'OpenStreetMap qui passe par l'entrée
        for j in PARCS[0].query(P.buffer(1.)):
            g = PARCS[1][j]
            if g.boundary.distance(P) < .8: q, n = bord(g, P); cap, sens = math.degrees(math.atan2(n[1], n[0])), 1; break
    if cap is None:                                                 # l'entrée est au bas d'une rampe que le LiDAR a relevée : le portique tourne le dos à la rampe
        c = rampe(*pos)
        if c is not None: cap, sens = c, 4
    if cap is None:                                                 # rien ne donne le sens : le portique regarde la rue la plus proche (supposé)
        r = pres(RUES, *pos, 30.)
        if r: v = pos - np.array(r[2]); cap = math.degrees(math.atan2(v[1], v[0])) if np.hypot(*v) > .5 else math.degrees(r[1]) + 90
        else: cap = 0.
    if any(math.hypot(q[0] - pos[0], q[1] - pos[1]) < 2.5 for q in PK): ECART["entrée de parking"]["en double à moins de 2,5 m"] += 1; continue
    h = nombre(t, "maxheight", "maxheight:physical", mini=1.5, maxi=4.5)
    PK.append(court([a1(pos[0]), a1(pos[1]), alt(*pos), deg(cap), sens, a1(h or 2.1), int(h is not None), {"underground": 1, "multi-storey": 2}.get(t.get("parking"), 0),
                     5 if t.get("taxi") == "designated" else {"private": 1, "customers": 2, "yes": 3, "permissive": 3, "no": 4}.get(t.get("access"), 0), texte(t.get("name")), a1(dep)]))

# ---------------------------------------------------------------- stations d'autopartage
FAUTES = {"Machi les de l'île": "Machines de l'île"}                 # une faute de frappe du relevé, corrigée pour la fiche
AP = []; _ap = []; _v = lambda c: np.array(xy(*np.array(c, float)[:, :2].T)).T
PLACES = _arbre([shapely.Polygon(_v(f["geometry"]["coordinates"][0])) for f in json.load(open(BRUT + "stationnement.geojson"))["features"] if f["geometry"]["type"] == "Polygon"])
for e in sorted(osm(amenity="car_sharing"), key=lambda e: e["tags"].get("network") != "Citiz"):      # le relevé le plus récent (réseau renseigné) d'abord
    t = e["tags"]; p = place(e)
    if refus("autopartage", e, p): continue
    if t.get("parking") in ("underground", "multi-storey") or t.get("covered") == "yes": ECART["autopartage"]["dans un parking couvert"] += 1; continue
    if "not found" in t.get("fixme", "").lower(): ECART["autopartage"]["relevé douteux : OpenStreetMap note que la station n'a pas été retrouvée sur place"] += 1; continue
    nom = " ".join(str(t.get("name") or "").lower().replace("station ", "").split())
    if any(math.hypot(q[0] - p[0], q[1] - p[1]) < 15 for q in _ap): ECART["autopartage"]["deux relevés de la même station à moins de 15 m : un seul totem"] += 1; continue
    if nom and any(n_ == nom and math.hypot(q[0] - p[0], q[1] - p[1]) < 300 for *q, n_ in _ap): ECART["autopartage"]["relevé plus ancien d'une station de même nom à moins de 300 m (déplacée) : un seul totem, au relevé le plus récent"] += 1; continue
    _ap.append((*p, nom)); pos, dep, gd = np.array(p), 0., 0; i = PLACES[0].query(shapely.Point(*p), predicate="within"); g = None
    if e["type"] == "way" and ferme(e): g, gd = shapely.Polygon(trace(e)), 3      # OpenStreetMap trace la place de la voiture : le totem va au bord
    elif len(i): g, gd = PLACES[1][i[0]], 1                         # le point est sur une place de stationnement où la maquette gare des voitures : le totem va au bord, côté trottoir
    essais = []
    if g is not None:
        c = np.array(g.exterior.coords); m = (c[:-1] + c[1:]) / 2; r = pres(RUES, *p, 30.)
        if r: k = int(np.argmax(np.hypot(*(m - np.array(r[2])).T))); v = m[k] - np.array(g.centroid.coords[0]); essais.append((m[k] + v / (np.hypot(*v) or 1.) * .4, gd))
    essais.append((chaussee(*p), 2)); gd = 0                        # ou bien le point est dans une chaussée de la BD TOPO : le totem va au bord, du côté où il se trouve
    for q, k in essais:
        if q is not None and .05 < np.hypot(*(q - pos)) < (5. if k == 3 else 4.) and not dans_bati(*q, .2) and chaussee(*q) is None: dep = float(np.hypot(*(q - pos))); pos, gd = q, k; break
    c = cap_rue(*pos); AP.append(court([a1(pos[0]), a1(pos[1]), alt(*pos), deg(c or 0), int(nombre(t, "capacity", maxi=20) or 0), texte(t.get("network") or t.get("operator")), texte(None if t.get("name") in (t.get("network"), t.get("operator")) else FAUTES.get(t.get("name"), t.get("name"))), a1(dep), gd if a1(dep) > 0 else 0, int("localiser" in t.get("fixme", "").lower())]))

# ---------------------------------------------------------------- bennes et points d'apport
BN = []; TRI = np.array([place(e) for e in osm("osm.json", amenity="recycling") if place(e)])
for e in osm(amenity="waste_disposal"):
    t = e["tags"]; p = place(e)
    if refus("benne", e, p): continue
    if len(TRI) and np.hypot(*(TRI - np.array(p)).T).min() < 4.: ECART["benne"]["à moins de 4 m d'un conteneur de tri déjà dessiné"] += 1; continue
    if any(math.hypot(q[0] - p[0], q[1] - p[1]) < 1. for q in BN): ECART["benne"]["en double à moins de 1 m"] += 1; continue
    g = 2 if t.get("waste") == "organic" else 3 if any(k.startswith("recycling:") and v == "yes" for k, v in t.items()) else 1 if t.get("waste") in ("trash", "mixed") else 0
    w = trace(e); cap, sens = None, 0
    if e["type"] == "way" and len(w) >= 3:                          # un contour : le conteneur s'aligne sur son grand côté
        d = max(zip(w, w[1:]), key=lambda s: math.dist(*s)); cap, sens = math.degrees(math.atan2(d[1][1] - d[0][1], d[1][0] - d[0][0])) + 90, 1
    if cap is None: c = cap_rue(*p); cap = 0. if c is None else c + 90
    r = pres(RUES, *p, 20.)
    if r and sens == 0: v = np.array(r[2]) - np.array(p); cap = math.degrees(math.atan2(v[1], v[0])) if np.hypot(*v) > .5 else cap      # la trappe regarde la rue
    h = haut(*p, r=1.2, hmin=.6, hmax=2.2, mini=4)
    BN.append(court([a1(p[0]), a1(p[1]), alt(*p), deg(cap), g, a1(h or 0), sens]))

# ---------------------------------------------------------------- stations de mesure
# formes : 0 boucle de comptage au sol, 1 borne, 2 mât et boîtier, 3 armoire, 4 cabine, 5 abri météo, 6 pieu dans l'eau, 7 repère de crue, 8 mât à girouette
# mesures : 0 non précisée, 1 vélos, 2 piétons, 3 vélos et piétons, 4 qualité de l'air, 5 air et vent, 6 météo, 7 vent, 8 niveau d'eau, 9 plus hautes eaux, 10 trafic
ST = []; _m = [place(e) for e in osm(power="catenary_mast") if e["type"] == "node"]; MATS = np.array([q for q in _m if q and carre(*q)])
BARR = np.array([q for q in (place(e) for e in osm() if e["tags"].get("barrier") not in (None, "kerb", "guard_rail") and e["type"] == "node") if q and carre(*q)])      # chicanes, portillons, blocs : ce que le LiDAR voit près d'eux n'est pas la borne
for e in osm(man_made="monitoring_station"):
    t = e["tags"]; p = place(e); oui = lambda k: t.get("monitoring:" + k) == "yes"
    if t.get("amenity") == "clock": ECART["station de mesure"]["porte aussi amenity=clock : dessinée par le chantier « rue »"] += 1; continue
    if refus("station de mesure", e, p): continue
    velo, pieton = oui("bicycle"), oui("pedestrian"); c = cap_rue(*p) or 0.; h, s, w, l, sens = 0., 0, 0., 0., 0; zc = None; pied = 0.; sup = 1 if t.get("highway") == "street_lamp" or t.get("support") == "street_lamp" else 3 if t.get("support") == "catenary_mast" else 0
    vu = lambda r, hmin, hmax, q=95.: haut(*p, r=r, q=q, hmin=hmin, hmax=hmax, mini=4)
    seul = lambda r, hmin, hmax, q=95.: isole(*p, r, hmin, hmax, q)
    if velo or pieton:
        m = 3 if velo and pieton else 1 if velo else 2; f = 0 if m == 1 else 1; sens = {"forward": 1, "backward": 1, "both": 2}.get(t.get("direction"), 0)
        if f == 1: v = seul(1.2, .5, 1.8); h, s = (v, 1) if v and dans_bati(*p, 2.) is False and not (len(BARR) and np.hypot(*(BARR - np.array(p)).T).min() < 2.5) else (1.1, 0)
        d = next((q for q in ST if q[4] == f and math.hypot(q[0] - p[0], q[1] - p[1]) < 1.), None)
        if d:                                                       # deux boucles relevées au même point, une par sens : un seul dessin, compté dans les deux sens
            d[9] = 2; ECART["station de mesure"]["deux compteurs au même point (un par sens) : un seul dessin"] += 1; continue
    elif e["type"] == "way" and ferme(e):                           # une cabine dont OpenStreetMap donne le contour
        if dans_bati(*p, 4.): ECART["station de mesure"]["cabine déjà portée par la carte des bâtiments (une construction à moins de 4 m)"] += 1; continue
        m = 4 if oui("air_quality") else 0; f = 4; r = shapely.Polygon(trace(e)).minimum_rotated_rectangle; k = np.array(r.exterior.coords); a, b = k[1] - k[0], k[2] - k[1]
        if np.hypot(*a) < np.hypot(*b): a, b = b, a
        w, l, c = float(np.hypot(*b)), float(np.hypot(*a)), math.degrees(math.atan2(b[1], b[0])); p = tuple(r.centroid.coords[0]); zc = sol(np.r_[k[:4, 0], p[0]], np.r_[k[:4, 1], p[1]]); pied = float(zc.max() - zc.min());
        if pied > 1.5:                                              # au bord d'un quai : la porte regarde le côté le plus haut, la terre ferme
            d = [(float(sol(p[0] + math.cos(math.radians(c + 90 * i)) * ((l if i % 2 else w) / 2 + .6), p[1] + math.sin(math.radians(c + 90 * i)) * ((l if i % 2 else w) / 2 + .6))[0]), i) for i in range(4)]; i = max(d)[1]; c += 90 * i
            if i % 2: w, l = l, w
        v = vu(max(w, l) / 2, 1.5, 4.5, 90.); h, s = (v, 1) if v and v < 3.6 else (2.6, 0)
    elif t.get("historic") == "highwater_mark": m, f, h = 9, 7, 1.2
    elif oui("water_level"):
        m = 8
        if float(sol(*p)[0]) < 3.:                                  # le point est dans le lit de la Loire : un pieu, que le LiDAR a vu dépasser de l'eau
            f = 6; v = vu(2.5, 1., 8., 99.); h, s = (v, 1) if v else (3., 0)
        else: f = 3; v = seul(1.2, .8, 2.4); h, s = (v, 1) if v else (1.3, 0)
    elif oui("weather"): m, f, h = 6, 5, 1.8
    elif t.get("weather:wind_vane") == "yes": m, f = 7, 8; v = seul(1.2, 1.5, 12.); h, s = (v, 1) if v else (4., 0)
    elif oui("air_quality") or oui("traffic"):
        m = 10 if oui("traffic") else 5 if oui("wind_speed") else 4; f = 2; v = seul(1.2, 2.2, 9.); b = seul(1.2, .8, 2.2)
        if sup == 3 and len(MATS) and np.hypot(*(MATS - np.array(p)).T).min() < 2.:      # fixé à un poteau de la ligne aérienne qu'OpenStreetMap relève et que le chantier « rail » dessine : le boîtier seul, à la place du poteau
            p = tuple(float(v_) for v_ in MATS[int(np.hypot(*(MATS - np.array(p)).T).argmin())]); sup, h = 2, 3.
        elif sup: h = 4.                                            # sur un lampadaire ou un poteau que personne ne dessine : un mât type
        elif v: h, s = v, 1
        elif b and "support" not in t and "highway" not in t: f, h, s = 3, b, 1      # le LiDAR voit un objet bas : une armoire
        elif t.get("operator") or t.get("name"): f, h = 3, 1.6     # une station nommée, que le LiDAR ne voit pas (sous les arbres) : armoire type
        else: h = 4.
    else:                                                           # OpenStreetMap ne dit rien de la station : une armoire type, sauf au pied d'un grand mât (c'est lui qui la porte, et il a son dessin ailleurs)
        m = 0; v = vu(1.5, 4., 30., 99.)
        if v: ECART["station de mesure"][f"sans aucune précision dans OpenStreetMap, au pied d'un mât de {v:.0f} m que le LiDAR voit (un mât d'éclairage, dessiné par un autre chantier) : rien à dessiner de sûr"] += 1; continue
        f, h = 3, 1.3
    if f != 6 and float(sol(*p)[0]) < 3.2 and m != 8: ECART["station de mesure"]["dans l'eau"] += 1; continue
    ST.append([a1(p[0]), a1(p[1]), alt(*p) if zc is None else round(float(zc.max()), 2), deg(c), f, m, a1(h), s, texte(t.get("name")), sens, a1(w), a1(l), a1(pied) if pied > 1.5 else 0, sup])      # une cabine au bord d'un quai : posée au niveau du quai, un pied descend jusqu'au sol le plus bas
ST = [court(q) for q in ST]

# ---------------------------------------------------------------- bilan
for g, v in (("valideur de titres", osm(amenity="ticket_validator")), ("falaise", osm(natural="cliff"))):
    for e in v:
        p = place(e)
        if p is None or carre(*p) is None: ECART[g]["hors des carrés livrés"] += 1
        elif g == "falaise": ECART[g]["non dessinée : le relief du LiDAR la porte déjà (ce sont des voies d'escalade)"] += 1
        elif e["tags"].get("barrier"): ECART[g][f"porte barrier={e['tags']['barrier']} (portillon de la gare) : laissé au chantier « rue »" + (", et dans un bâtiment ou à l'étage" if dans_bati(*p) or interieur(e["tags"]) else "")] += 1
        else: ECART[g]["non dessiné"] += 1
print(f"glissières : {len(GL)} tracés, {sum(q[6] for q in GL):.0f} m, {sum(len(q[7]) // 3 + 1 for q in GL)} poteaux · hauteur : {sum(q[4] == 1 for q in GL)} au LiDAR, {sum(q[4] == 0 for q in GL)} supposées · bois : {sum(q[5] for q in GL)}")
_s = lambda q, i: q[i] if len(q) > i else 0
print(f"entrées de parking : {len(PK)} · sens : {dict(sorted(collections.Counter(['rue la plus proche (supposé)', 'contour du parking', 'façade', 'voie d’accès', 'rampe vue au LiDAR'][_s(q, 4)] for q in PK).items()))} · hauteur libre : {sum(_s(q, 6) for q in PK)} d'OpenStreetMap, {sum(not _s(q, 6) for q in PK)} supposées · ramenées à la façade de plus de 1 m : {sum(_s(q, 10) > 1 for q in PK)}")
print(f"autopartage : {len(AP)} totems · places précisées : {sum(_s(q, 4) > 0 for q in AP)} · ramenés au bord : {dict(sorted(collections.Counter(['', 'd’une place de Nantes Métropole', 'de la chaussée', 'du contour d’OpenStreetMap'][_s(q, 8)] for q in AP if _s(q, 7) > 0).items()))} · place incertaine : {sum(_s(q, 9) for q in AP)}")
print(f"bennes : {len(BN)} · genres : {dict(sorted(collections.Counter(['non précisé', 'ordures', 'biodéchets', 'tri'][_s(q, 4)] for q in BN).items()))} · un objet vu au LiDAR : {sum(_s(q, 5) > 0 for q in BN)}")
print(f"stations de mesure : {len(ST)} · formes : {dict(sorted(collections.Counter(['boucle', 'borne', 'mât', 'armoire', 'cabine', 'abri météo', 'pieu', 'repère de crue', 'girouette'][q[4]] for q in ST).items()))} · hauteur au LiDAR (objet isolé) : {sum(_s(q, 7) for q in ST)} · boîtier seul sur un poteau de caténaire : {sum(_s(q, 13) == 2 for q in ST)}")
for g, c in ECART.items(): print(f"  écartés, {g} : " + " ; ".join(f"{n} {r}" for r, n in c.most_common()))
ecrit("voirie", {"gl": GL, "pk": PK, "ap": AP, "bn": BN, "st": ST, "t": TXT}, f"· {len(GL) + len(PK) + len(AP) + len(BN) + len(ST)} objets")
