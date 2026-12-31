"""Chantier « rue » : le mobilier de rue d'OpenStreetMap que jumeau_mobilier.py ne dessine pas encore.
    .venv/bin/python -I app/scripts/ajouts/rue.py      écrit app/site/jumeau/couches/ajouts/rue.json (dessin : app/site/jumeau/ajouts/rue.js)

Relevés lus (aucun téléchargement) : data/jumeau/brut/mobilier/osm.json (panneaux d'affichage) et osm_ajouts.json (tout le reste) ; tant que ce dernier
n'est pas réuni, ses paquets osm_ajouts_<i>.json. La BD TOPO de l'IGN (data/jumeau/brut/routes.geojson) ne sert qu'à tourner les objets et à écarter les ponts.

Genres : panneau d'affichage, borne et bouche d'incendie, horloge, borne de recharge, borne d'appel, horodateur, distributeurs (sacs, billets, autres),
boîte à livres, consigne à colis, station de réparation de vélos, stationnement motos, station de taxis, barbecue, transat, armoire de rue, panneau,
plan et poteau indicateur, borne interactive et stèle, défibrillateur extérieur, toilettes, portail, barrière levante ou pivotante, chicane, bloc, chaîne, portique.
Les robinets (man_made=water_tap) portent tous amenity=drinking_water : jumeau_mobilier.py les dessine déjà en bornes-fontaines, ils ne sont pas repris ici.
Les armoires qui portent aussi power=substation, transformer ou generator sont dessinées par le chantier « signaux » : elles ne sont pas reprises ici.

Place : celle d'OpenStreetMap, sur le sol du LiDAR. Formes et dimensions : un modèle type par genre (supposé), sauf quand une étiquette donne une taille.
Sens (5e nombre de chaque objet) : 0 inconnu, 1 étiquette `direction`, 2 mur de bâtiment le plus proche de la carte (les objets fixés à un mur y sont plaqués),
3 rue ou chemin le plus proche de la BD TOPO (supposé), 4 mur ou clôture d'OpenStreetMap, 5 tracé de l'objet dans OpenStreetMap, 6 tranche du panneau vue d'en haut par le LiDAR.
Écartés : hors des carrés livrés, à l'intérieur (indoor, level ou layer ≠ 0, souterrain), dans un bâtiment, sur ou sous un pont (le sol du LiDAR y est
celui du dessous), sur un ponton (man_made=pier de osm_plat.json, à moins de 1 m : le sol y est l'eau ou la berge), en double à moins de 1 m (0,5 m pour les armoires et les panneaux, souvent posés côte à côte), et les toilettes à moins de 15 m de
celles de Nantes Métropole, déjà dessinées. Un objet dit « au mur » dont le mur n'est pas sur la carte est dessiné sur pied, et sa fiche le dit.
Écartés aussi (contre-vérification) : ce qui tombe sur l'eau (nappes de la maquette : Loire, Sèvre, douves, bassins ; un objet plaqué sur un mur du château se retrouvait au-dessus des douves),
sur la surface d'un ponton tracé, dans une construction que le LiDAR a relevée hors de la carte (data/jumeau/objets/abris.json : déjà dessinée en volume plein), les barrières dont rien ne donne
le sens (portail, barrière, chaîne, chicane, portique sans clôture, sans mur et sans rue à moins de 10 m : on ne sait pas dans quel sens les poser), les enseignes de commerce relevées comme
panneaux, les cabines de toilettes collées à un bâtiment de la carte (elles sont dedans, ou sous son toit), les portillons de validation de la gare relevés comme portails,
le point d'une barrière posé sur le tracé de cette même barrière. Les portails sont dessinés en grille à barreaux (rue.js), plus en panneau plein.

Fichier : {"g": {genre: [[x, y, altitude, cap en degrés (0 = l'est, 90 = le nord), sens, …]]}, "t": [textes]} ; les zéros de fin de ligne sont ôtés.
Les champs de chaque genre sont décrits là où il est rempli, plus bas."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, glob, math
import shapely, shapely.ops

# ---------------------------------------------------------------- les relevés
def releve():
    """Les éléments de osm_ajouts.json, ou de ses paquets tant qu'il n'est pas réuni (sans double)."""
    f = [BRUT + "osm_ajouts.json"] if os.path.exists(BRUT + "osm_ajouts.json") else sorted(glob.glob(BRUT + "osm_ajouts_[0-9]*.json")); E = {}
    for n in f:
        try: j = json.load(open(n))["elements"]
        except (OSError, ValueError, KeyError) as e: print("illisible :", n, e); continue
        for e in j:
            if e.get("tags"): E[e["type"], e["id"]] = e
    print("relevé :", ", ".join(os.path.basename(n) for n in f) or "aucun fichier osm_ajouts", "·", len(E), "éléments"); return list(E.values()), [os.path.basename(n) for n in f]


AJ, FICHIERS = releve(); OSM1 = osm("osm.json")
def tous(L, **k): return [e for e in L if all(e["tags"].get(a) == v for a, v in k.items())]

# ---------------------------------------------------------------- les rues, les ponts, les clôtures, les murs
def _arbre(L): a = np.array(L); return shapely.STRtree(a), a
_b = np.array([CADRES[n] for n in LIVRES]); _cadre = (_b[:, 0].min() - 60, _b[:, 1].min() - 60, _b[:, 2].max() + 60, _b[:, 3].max() + 60)
_r, _larg, _nat, _p, _pl = [], [], [], [], []
for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"]:
    if f["geometry"]["type"] != "LineString": continue
    c = np.array(f["geometry"]["coordinates"], float)[:, :2]; q = f["properties"]
    if c[:, 0].max() < _cadre[0] or c[:, 0].min() > _cadre[2] or c[:, 1].max() < _cadre[1] or c[:, 1].min() > _cadre[3] or len(c) < 2: continue
    l = shapely.LineString(c - O); pos = str(q.get("position_par_rapport_au_sol") or "0")
    if pos == "0" and q.get("nature") != "Bac ou liaison maritime": _r.append(l); _larg.append(float(q.get("largeur_de_chaussee") or 0)); _nat.append(q.get("nature") or "")
    elif pos not in ("0", "-1", "-2", "-3"): _p.append(l); _pl.append(float(q.get("largeur_de_chaussee") or 6))
RUES = _arbre(_r); PONTS = _arbre(_p) if _p else None
_clos = [(e["tags"].get("barrier"), shapely.LineString(trace(e))) for e in osm("osm_clos.json") if e["type"] == "way" and len(e.get("geometry") or []) >= 2]
PONTONS = shapely.unary_union([shapely.make_valid(shapely.Polygon(trace(e))) if ferme(e) else shapely.LineString(trace(e)) for e in osm("osm_plat.json", man_made="pier") if e["type"] == "way" and len(e.get("geometry") or []) >= 2]) if os.path.exists(BRUT + "osm_plat.json") else shapely.Point(1e9, 1e9)      # un ponton tracé en surface compte tout entier, pas seulement son bord
def _nappes():
    """Les nappes d'eau de la maquette (les mêmes que eaux() de jumeau_objets.py : Loire, Sèvre, douves et bassins), dans le repère de la page."""
    pol = lambda L: [shapely.make_valid(shapely.Polygon(p[0], [t for t in p[1:] if shapely.Polygon(t).area > 500])) for p in L]; G = []
    try: q = json.load(open("app/site/jumeau/couches/sevre.json")); G += pol(q["loire"]) + pol(q["sevre"])
    except (OSError, ValueError, KeyError) as e: print("nappes de la Loire et de la Sèvre illisibles :", e)
    try: G += [g for h in json.load(open("app/site/jumeau/tuiles/ile/eau.json"))["hauts"] for g in pol(h["polygones"])]
    except (OSError, ValueError, KeyError) as e: print("douves et bassins illisibles :", e)
    return shapely.union_all(G) if G else shapely.Polygon()
EAU = _nappes(); shapely.prepare(EAU)
try: VUS = _arbre([shapely.Polygon(np.array(q[5]).reshape(-1, 2)) for q in json.load(open(W + "abris.json"))])      # les constructions absentes de la carte, que jumeau_objets.py (étape abris) dessine déjà en volumes pleins
except (OSError, ValueError) as e: VUS = None; print("abris.json illisible :", e)
CLOS = _arbre([l for k, l in _clos if k in ("wall", "fence", "retaining_wall", "city_wall", "hedge")]); MURS = _arbre([l for k, l in _clos if k in ("wall", "retaining_wall", "city_wall")])


def pres(T, x, y, R):
    """La ligne la plus proche à moins de R mètres : (distance, angle de la ligne à cet endroit, numéro, point le plus proche), ou None."""
    p = shapely.Point(x, y); i = T[0].query_nearest(p, max_distance=R)
    if not len(i): return None
    l = T[1][i[0]]; s = l.project(p); a, b, q = l.interpolate(max(0., s - .6)), l.interpolate(min(l.length, s + .6)), l.interpolate(s)
    return float(l.distance(p)), math.atan2(b.y - a.y, b.x - a.x), int(i[0]), (q.x, q.y)


def pont(x, y):
    """Vrai sur ou sous un pont de la BD TOPO : le sol du LiDAR y est celui du dessous, on n'y pose rien."""
    if PONTS is None: return False
    p = shapely.Point(x, y); return any(PONTS[1][i].distance(p) <= _pl[i] / 2 + 2.5 for i in PONTS[0].query(p.buffer(12)))


def mur(x, y, R=2.5, recul=.06):
    """Le mur de bâtiment le plus proche à moins de R mètres : (x, y) plaqué juste devant, et le cap qui regarde vers le dehors ; None s'il n'y en a pas ou si le devant est un autre bâtiment.
    Recul de 6 cm : la place est arrondie à 10 cm dans le fichier, et à 4 cm un objet sur deux se retrouvait de 1 à 2 cm dans le mur."""
    A, G = batiments(); p = shapely.Point(x, y); m = None
    for i in A.query(p.buffer(R)):
        d = G[i].boundary.distance(p)
        if d <= R and (m is None or d < m[0]): m = (d, G[i])
    if m is None: return None
    q = shapely.ops.nearest_points(m[1].boundary, p)[0]; v = np.zeros(2)
    for k in range(24):                                            # le dehors : la moyenne des directions qui sortent du bâtiment
        u = np.array([math.cos(k * math.pi / 12), math.sin(k * math.pi / 12)])
        if not m[1].contains(shapely.Point(q.x + .35 * u[0], q.y + .35 * u[1])): v += u
    if np.hypot(*v) < 1e-6: return None
    v /= np.hypot(*v); x1, y1 = q.x + recul * v[0], q.y + recul * v[1]
    if dans_bati(x1 + .3 * v[0], y1 + .3 * v[1]): return None      # mur mitoyen : le devant est dans le bâtiment voisin
    return x1, y1, math.degrees(math.atan2(v[1], v[0]))


CARD = {k: i * 22.5 for i, k in enumerate("N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split())}
def sens(t):
    """Le cap (degrés, 0 = l'est, sens direct) donné par l'étiquette direction (degrés depuis le nord, ou point cardinal), ou None."""
    v = str(t.get("direction", "")).replace(",", ";").split(";")[0].strip().upper()
    try: return (90 - float(v)) % 360
    except ValueError: return (90 - CARD[v]) % 360 if v in CARD else None


def nombre(t, *cles, mini=0., maxi=1e9):
    """Le premier nombre lisible parmi ces étiquettes, entre mini et maxi, ou None."""
    for k in cles:
        try: v = float(str(t[k]).replace(",", ".").split()[0].replace("m", ""))
        except (KeyError, ValueError, IndexError): continue
        if mini <= v <= maxi: return v
    return None


def interieur(t):
    return str(t.get("indoor", "no")) not in ("no", "") or t.get("location") in ("indoor", "underground") or str(t.get("level", "0")).strip() not in ("0", "0.0", "") or str(t.get("layer", "0")).strip() not in ("0", "")


# ---------------------------------------------------------------- la pose
OUT = collections.defaultdict(list); ECART = collections.defaultdict(collections.Counter); TXT = []; _vu = collections.defaultdict(dict); SENS = collections.Counter(); SANS_MUR = collections.Counter()
RAYON = {"armoire": .5, "info": .5}                                # distance sous laquelle deux objets du même genre sont un double
def texte(s):
    s = " ".join(str(s or "").replace(";", ", ").split())
    if len(s) > 70: s = s[:69].rsplit(" ", 1)[0].rstrip(" ,;:.-–") + "…"      # coupé au mot, et la fiche le montre
    if not s: return 0
    if s not in TXT: TXT.append(s)
    return TXT.index(s) + 1


def refus(g, e, p, libre=True):
    """Écarte ce qui est hors carrés, dedans, sur un pont, ou (libre=True) dans un bâtiment. Rend True si l'objet est écarté."""
    r = "hors des carrés livrés" if p is None or carre(*p) is None else "à l'intérieur" if interieur(e["tags"]) else "sur ou sous un pont" if pont(*p) else "sur un ponton" if PONTONS.distance(shapely.Point(*p)) < 1. else "dans un bâtiment" if libre and dans_bati(*p) else None
    if r: ECART[g][r] += 1
    return r is not None


def met(g, x, y, cap=0., m=0, *reste):
    """Pose un objet : [x, y, altitude, cap, sens, …]. Écarte les doubles dans le même genre et ce qui n'a pas de sol."""
    if carre(x, y) is None: ECART[g]["hors des carrés livrés"] += 1; return False
    P = shapely.Point(x, y)
    if EAU.contains(P): ECART[g]["sur l'eau"] += 1; return False
    if VUS is not None and len(VUS[0].query(P, predicate="within")): ECART[g]["dans une construction vue au LiDAR, déjà dessinée"] += 1; return False
    c = (round(x), round(y)); r = RAYON.get(g, 1.)
    if any((c[0] + i, c[1] + j) in _vu[g] and math.hypot(_vu[g][c[0] + i, c[1] + j][0] - x, _vu[g][c[0] + i, c[1] + j][1] - y) < r for i in (-1, 0, 1) for j in (-1, 0, 1)): ECART[g]["doubles"] += 1; return False
    z = float(sol(x, y)[0])
    if not math.isfinite(z) or z < -20 or z > 200: ECART[g]["sans sol au LiDAR"] += 1; return False
    _vu[g][c] = (x, y); q = [round(x, 1), round(y, 1), round(z, 2), int(round(cap or 0)) % 360, m] + [round(v, 2) if isinstance(v, float) else v for v in reste]
    while q and q[-1] == 0: q.pop()
    OUT[g].append(q); SENS[m] += 1; return True


def cap_rue(x, y, R=14., vers=-1):
    """Cap supposé d'après la rue la plus proche : dos à la rue (vers = -1), face à elle (1) ou le long d'elle (0). Rend (cap, 3), ou (0, 0) sans rue proche."""
    r = pres(RUES, x, y, R)
    if r is None: return 0., 0
    if vers == 0: return math.degrees(r[1]) % 360, 3
    a = math.atan2(y - r[3][1], x - r[3][0]) if r[0] > .4 else r[1] + math.pi / 2
    return math.degrees(a + (math.pi if vers > 0 else 0)) % 360, 3


def adosse(g, e, p, R=2., prof=.4):
    """Un objet qui tient d'ordinaire contre un mur : (x, y, cap, sens). Dans un bâtiment, il est plaqué dehors sur le mur le plus proche (à moins de 2,5 m), sinon écarté ;
    dehors, il garde sa place et tourne le dos au mur s'il y en a un à moins de R mètres, sinon à la rue.
    `prof` est sa profondeur : plaqué, ou relevé à moins d'une demi-profondeur du mur, il est posé le dos au ras de la façade (son centre à prof / 2), pour ne pas la traverser."""
    if dans_bati(*p) or dans_bati(*p, prof / 2):
        w = mur(*p, 2.5, prof / 2 + .02)
        if w is None and not dans_bati(*p): w = mur(*p, 2.5)        # tout près d'un mur mitoyen : il reste à sa place
        if w is None: ECART[g]["dans un bâtiment"] += 1; return None
        return (w[0], w[1], w[2], 2) if dans_bati(*p) or mur(*p, 2.5, prof / 2 + .02) else (p[0], p[1], w[2], 2)
    d = sens(e["tags"])
    if d is not None: return p[0], p[1], d, 1
    w = mur(*p, R)
    if w is not None: return p[0], p[1], w[2], 2
    return (p[0], p[1], *cap_rue(*p))


def au_mur(g, e, p, R=2.5, sinon=None):
    """Un objet fixé à un mur : (x, y, cap, sens), plaqué sur le mur de bâtiment le plus proche (sens 2), sinon sur un mur d'OpenStreetMap à moins de 1,5 m (sens 4).
    Sans mur : None, et l'objet est écarté s'il est dans un bâtiment ou si `sinon` n'est pas donné ; sinon il sera dessiné sur pied (compté dans SANS_MUR)."""
    w = mur(*p, R)
    if w is not None: return (*w, 2)
    if dans_bati(*p): ECART[g]["dans un bâtiment"] += 1; return None
    c = pres(MURS, p[0], p[1], 1.5)
    if c is not None:
        n = np.array([-math.sin(c[1]), math.cos(c[1])]); d = np.array(p) - np.array(c[3])
        if abs(d @ n) < .15: r = pres(RUES, p[0], p[1], 30.); d = np.array(r[3]) - np.array(c[3]) if r else n      # posé sur la ligne du mur : le côté de la rue la plus proche
        n = n if d @ n >= 0 else -n; return c[3][0] + .25 * n[0], c[3][1] + .25 * n[1], math.degrees(math.atan2(n[1], n[0])), 4
    if sinon is None: ECART[g]["mur introuvable sur la carte"] += 1
    else: SANS_MUR[g] += 1
    return None


def tranche(x, y, h):
    """Le haut d'un panneau sur mât vu d'en haut par le LiDAR : (hauteur du haut, axe du panneau en degrés, de 0 à 180), ou None.
    Il faut au moins 15 points non classés entre 2,5 et 10 m à moins de 1,6 m, presque aucun point d'une autre classe (toit d'un abri, d'un kiosque), rien de nettement plus haut à 2,2 m
    (lampadaire, branche), et que les points des 50 cm du haut dessinent une tranche mince (1,2 m au plus) et longue (1,5 à 5,5 m) : c'est ce qu'un panneau montre au LiDAR.
    Les anciens critères (20 points, centile 97) prenaient aussi le toit d'un abri ou un fouillis de points : 3 hauteurs « mesurées » sur 13 étaient fausses."""
    n = carre(x, y)
    if n is None: return None
    N = nuage(n); m = (np.abs(N["x"] - x) < 2.2) & (np.abs(N["y"] - y) < 2.2) & (N["h"] > 2.5) & (N["h"] < 10.) & (N["k"] != 9)
    if m.sum() < 15: return None
    X = np.c_[N["x"][m] - x, N["y"][m] - y]; hh = N["h"][m]; k = N["k"][m]; pr = np.hypot(*X.T) < 1.6
    if pr.sum() < 15 or (k[pr] != 1).mean() > .2: return None
    top = float(np.percentile(hh[pr], 97))
    if not max(3., h + .3) <= top <= 7.5 or (hh > top + .5).sum() > 2: return None
    P = X[(hh > top - .5) & (hh < top + .3)]
    if len(P) < 12: return None
    w, v = np.linalg.eigh(np.cov(P.T)); L, ep = float(np.ptp(P @ v[:, 1])), float(np.ptp(P @ v[:, 0]))
    if not (1.5 <= L <= 5.5 and ep <= 1.2): return None
    return top, math.degrees(math.atan2(v[1, 1], v[0, 1])) % 180


# ---------------------------------------------------------------- panneaux d'affichage : [.., type (0 sur mât, 1 sur pied, 2 au mur ; +4 écran ; +8 deux faces ; +16 dit « au mur », mur absent de la carte), largeur, hauteur du panneau, hauteur du haut, source (1 taille d'OSM, 2 haut d'OSM, 4 haut au LiDAR)]
for e in tous(OSM1, advertising="billboard"):
    t = e["tags"]; p = place(e); sup = t.get("support", ""); mural = sup in ("wall", "wall_mounted")
    if refus("panneau", e, p, libre=not mural): continue
    if "enseigne" in t.get("legal_type:FR", ""): ECART["panneau"]["enseigne ou préenseigne d'un commerce : la maquette ne porte pas d'enseigne"] += 1; continue
    if sup in ("ceiling", "showcase", "gate"): ECART["panneau"]["sous un plafond, en vitrine ou sur un portail"] += 1; continue
    k = au_mur("panneau", e, p, sinon=1) if mural else None
    if mural and k is None and dans_bati(*p): continue
    petit = "mobilier_urbain" in t.get("legal_type:FR", "") or t.get("advertising") == "poster_box"; v = 2 if k else 1 if petit else 0
    w, h, s = (1.2, 1.75, 0) if petit else (3.2, 2.4, 0)
    try:
        a, b = [float(u) for u in str(t["size"]).upper().replace("X", "*").replace(",", ".").split("*")]; a, b = (a / 100, b / 100) if a > 30 else (a, b)
        if .4 <= a <= 12 and .4 <= b <= 6: w, h, s = a, b, 1
    except (KeyError, ValueError): pass
    haut_ = nombre(t, "height", mini=1.5, maxi=25); vu = tranche(*p, h) if v == 0 and not mural else None
    if haut_ is not None: s |= 2
    elif vu: haut_, s = vu[0], s | 4                                 # sinon la hauteur reste supposée
    if haut_ is None: haut_ = [h + 2.4, h + .9, h + 3.][v]
    if v == 2 and not s & 2 and k[3] == 2:                            # au mur : pas plus haut que la façade vue au LiDAR
        hf = float(dessus(k[0] - 1.2 * math.cos(math.radians(k[2])), k[1] - 1.2 * math.sin(math.radians(k[2])))[0] - sol(k[0], k[1])[0])
        if math.isfinite(hf) and hf > 2.: haut_ = min(haut_, hf - .1)
    haut_ = max(haut_, h + .3); v |= (4 if t.get("animated") in ("screen", "digital_messages") else 0) | (8 if str(t.get("sides", "1")) not in ("1", "") and v != 2 else 0) | (16 if mural and k is None else 0)
    if k: x, y, cap, m = k
    else:
        x, y = p; cap = sens(t); m = 1
        if cap is None: cap, m = cap_rue(x, y, vers=0)
        if vu and m != 1:                                           # sans étiquette direction : la tranche vue au LiDAR donne le plan du panneau ; des deux faces possibles, celle qui regarde du côté déjà supposé
            a = vu[1] + 90; cap, m = (a if m == 0 or math.cos(math.radians(a - cap)) >= 0 else a + 180) % 360, 6
    met("panneau", x, y, cap, m, v, w, h, round(haut_, 1), s)

# ---------------------------------------------------------------- incendie : bornes [.., type (0 poteau, 1 simple tuyau, 2 type non précisé, 3 prise au mur), teinte (0 rouge, 1 grise)] ; bouches [x, y, z]
for e in tous(AJ, emergency="fire_hydrant"):
    t = e["tags"]; p = place(e); k = t.get("fire_hydrant:type", "")
    if k == "underground":
        if not refus("bouche", e, p): met("bouche", *p)
        continue
    if refus("borne", e, p, libre=k != "wall"): continue
    gris = int(any(c in str(t.get("colour", "")) + str(t.get("bonnet:colour", "")) for c in ("grey", "gray", "silver")))
    if k == "wall":
        w = au_mur("borne", e, p)
        if w: met("borne", *w, 3, gris)
    else: met("borne", p[0], p[1], 0, 0, {"pillar": 0, "pipe": 1}.get(k, 2), gris)

# ---------------------------------------------------------------- horloges : [.., type (0 à aiguilles au mur, 1 cadran solaire au mur, 2 à chiffres au mur, 3 à aiguilles sur mât, 4 à chiffres sur mât ; +8 deux faces ; +16 dite « au mur », mur absent de la carte ; +32 c'est aussi un compteur de vélos), diamètre, hauteur du centre, nom]
# Une horloge relevée dans un bâtiment est plaquée sur sa façade la plus proche (à 4 m au plus ; 8 m pour une grande horloge de façade, souvent relevée à quelques mètres du mur).
# Relevée dehors, elle n'est ramenée à une façade que si elle la touche presque (1,2 m) : les horloges des abris de tram, à 3 ou 4 m d'un immeuble, restent à leur place, sur pied.
for e in tous(AJ, amenity="clock"):
    t = e["tags"]; p = place(e); sup = t.get("support", ""); aff = t.get("display", "analog")
    if sup in ("ceiling", "roof", "ornamental"): ECART["horloge"]["au plafond ou sur un toit"] += 1; continue
    if refus("horloge", e, p, libre=False): continue
    d = {"house": .4, "street": .7, "area": 1.1}.get(t.get("visibility"), .6); R = 8. if t.get("visibility") == "area" else 4. if dans_bati(*p) else 1.2
    mural = sup in ("wall", "wall_mounted") or (sup == "" and (dans_bati(*p) or mur(*p, R) is not None)); velos = 32 if t.get("monitoring:bicycle") == "yes" else 0
    w = au_mur("horloge", e, p, R, sinon=1) if mural else None
    if w is None:
        if dans_bati(*p):
            if not mural: ECART["horloge"]["dans un bâtiment"] += 1
            continue
        cap = sens(t); m = 1
        if cap is None: cap, m = cap_rue(*p, vers=0)
        met("horloge", p[0], p[1], cap, m, (4 if aff == "digital" else 3) | (0 if str(t.get("faces")) == "1" or mural else 8) | (16 if mural else 0) | velos, d, 2.6 if mural and t.get("visibility") == "house" else 3.2 if mural else 3.8, texte(t.get("name")))
    else:
        hf = float(dessus(w[0] - 1.2 * math.cos(math.radians(w[2])), w[1] - 1.2 * math.sin(math.radians(w[2])))[0] - sol(w[0], w[1])[0]) if w[3] == 2 else float("nan")      # hauteur de la façade derrière, au LiDAR
        hc = 2.6 if t.get("visibility") == "house" or w[3] == 4 else 3.5 if t.get("visibility") != "area" else min(22., max(4., .7 * hf)) if math.isfinite(hf) else 5.
        if math.isfinite(hf) and hf > 2.2: hc = min(hc, hf - d / 2 - .2)
        met("horloge", *w, {"sundial": 1, "digital": 2}.get(aff, 0), d, round(max(1.8, hc), 1), texte(t.get("name")))

# ---------------------------------------------------------------- bornes de recharge [.., place (0 point relevé, 1 centre de la zone relevée), nombre de places] et bornes d'appel [.., 1 pour un téléphone public]
for e in tous(AJ, amenity="charging_station"):
    p = place(e)
    if refus("recharge", e, p): continue
    cap = sens(e["tags"]); m = 1
    if cap is None: cap, m = cap_rue(*p)
    met("recharge", p[0], p[1], cap, m, int(e["type"] != "node"), int(nombre(e["tags"], "capacity", mini=1, maxi=99) or 0))
for e in tous(AJ, emergency="phone") + tous(AJ, amenity="telephone"):
    p = place(e)
    if refus("appel", e, p): continue
    met("appel", p[0], p[1], *cap_rue(*p), int(e["tags"].get("amenity") == "telephone"))

# ---------------------------------------------------------------- distributeurs : horodateurs et billets [x, y, z, cap, sens], sacs [x, y, z], autres [.., gabarit (0 armoire, 1 grand, 2 petit boîtier au mur), ce qu'il distribue (rang dans VEND, 0 : non précisé)]
VEND = ["condoms", "sweets", "coffee", "drinks", "food", "bread", "pizza", "feminine_hygiene", "syringes", "hot_drinks", "toys", "cards", "cosmetics", "flowers", "milk", "eggs", "ice_cream", "newspapers", "cigarettes", "stamps", "bicycle_tube", "water"]
for e in tous(AJ, amenity="vending_machine"):
    t = e["tags"]; p = place(e); v = str(t.get("vending", "")).split(";")[0].strip()
    g = {"parking_tickets": "horodateur", "excrement_bags": "sacs", "public_transport_tickets": "billets"}.get(v, "automate")
    if g == "automate" and v == "condoms":
        if refus(g, e, p, libre=False): continue
        w = au_mur(g, e, p)
        if w: met(g, *w, 2, 1)
        continue
    if refus(g, e, p): continue
    if g == "sacs": met(g, *p); continue
    cap = sens(t); m = 1
    if cap is None: cap, m = cap_rue(*p)
    if g == "automate": met(g, p[0], p[1], cap, m, int(v in ("bread", "pizza")), VEND.index(v) + 1 if v in VEND else 0)
    else: met(g, p[0], p[1], cap, m)

# ---------------------------------------------------------------- boîtes à livres et à dons [.., type (0 armoire sur pied, 1 ancienne cabine, 2 boîte à dons), nom] ; consignes à colis [x, y, z, cap, sens]
for e in tous(AJ, amenity="public_bookcase") + tous(AJ, amenity="give_box"):
    t = e["tags"]; p = place(e)
    if refus("livres", e, p): continue
    cap = sens(t); m = 1
    if cap is None: cap, m = cap_rue(*p, vers=1)
    met("livres", p[0], p[1], cap, m, 2 if t.get("amenity") == "give_box" else 1 if t.get("public_bookcase:type") == "phone_box" else 0, texte(t.get("name")))
for e in tous(AJ, amenity="parcel_locker"):
    p = place(e)
    if refus("colis", e, p, libre=False): continue
    k = adosse("colis", e, p, prof=.6)
    if k: met("colis", *k)
for q in OUT["colis"]:                                              # [.., largeur (0 : 2,4 m, supposée ; sinon l'écart avec la consigne voisine, relevée à moins de 2,4 m : dessinées à 2,4 m, elles se chevaucheraient)]
    d = min((math.hypot(q[0] - r[0], q[1] - r[1]) for r in OUT["colis"] if r is not q), default=9.)
    if d < 2.45: q += [0] * (5 - len(q)) + [round(max(.8, d - .05), 1)]

# ---------------------------------------------------------------- vélos, motos, taxis, barbecues, transats
for e in tous(AJ, amenity="bicycle_repair_station"):      # [.., outils (1 pompe, 2 outils, 4 pied d'atelier)]
    t = e["tags"]; p = place(e)
    if refus("reparation", e, p): continue
    met("reparation", p[0], p[1], *cap_rue(*p), sum(b for b, k in ((1, "pump"), (2, "tools"), (4, "stand")) if t.get("service:bicycle:" + k) == "yes"))
for e in tous(AJ, amenity="motorcycle_parking"):          # [.., longueur de la barre, places, source de la longueur (0 supposée d'après le nombre de places, 1 tracé d'OSM)]
    t = e["tags"]; p = place(e)
    if refus("motos", e, p): continue
    if t.get("covered") == "yes": ECART["motos"]["couvert"] += 1; continue
    n = int(nombre(t, "capacity", mini=1, maxi=200) or 0); q = trace(e)
    if e["type"] != "node" and len(q) >= 3:
        r = np.array(shapely.MultiPoint(q).minimum_rotated_rectangle.exterior.coords)[:4]; a, b = (r[0], r[1]) if math.dist(r[0], r[1]) >= math.dist(r[1], r[2]) else (r[1], r[2])
        met("motos", p[0], p[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 90, 5, round(min(20., max(1., math.dist(a, b))), 1), n, 1)
    else:
        cap, m = cap_rue(*p, vers=0); met("motos", p[0], p[1], cap + 90, m, round(min(8., max(2., .9 * (n or 4))), 1), n, 0)
for e in tous(AJ, amenity="taxi"):                        # [.., place (0 point, 1 centre de la zone), nom]
    p = place(e)
    if refus("taxi", e, p): continue
    met("taxi", p[0], p[1], *cap_rue(*p, vers=0), int(e["type"] != "node"), texte(e["tags"].get("name")))
for e in tous(AJ, amenity="bbq"):                         # [.., combustible (0 non précisé, 1 charbon de bois, 2 bois, 3 électrique)]
    p = place(e)
    if refus("barbecue", e, p): continue
    met("barbecue", p[0], p[1], 0, 0, {"charcoal": 1, "wood": 2, "electric": 3}.get(str(e["tags"].get("fuel", "")).split(";")[0], 0))
for e in tous(AJ, amenity="lounger"):                     # [.., matière (0 non précisée, 1 bois, 2 métal)]
    p = place(e)
    if e["type"] != "node": ECART["transat"]["tracé sans place précise"] += 1; continue
    if refus("transat", e, p): continue
    cap = sens(e["tags"]); met("transat", p[0], p[1], cap or 0, int(cap is not None), {"wood": 1, "metal": 2}.get(e["tags"].get("material"), 0))

# ---------------------------------------------------------------- armoires de rue : [.., usage (0 non précisé, 1 télécommunications, 2 électricité, 3 courrier, 4 éclairage, 5 gaz, 6 circulation, 7 eau), teinte (0 non précisée, puis rang dans TEINTES)]
USAGE = {"telecom": 1, "power": 2, "postal_service": 3, "street_lighting": 4, "gas": 5, "transport_management": 6, "traffic_control": 6, "traffic_monitoring": 6, "water": 7, "sewerage": 7}
TEINTES = ["brown", "green", "white", "blue", "gray", "grey", "darkgreen", "beige", "black", "red", "yellow", "silver"]
for e in tous(AJ, man_made="street_cabinet"):
    t = e["tags"]; p = place(e); u = USAGE.get(t.get("street_cabinet")) or USAGE.get(t.get("utility")) or (1 if "telecom" in t else 2 if t.get("power") else 0)
    if refus("armoire", e, p, libre=False): continue
    if t.get("power") in ("substation", "transformer", "generator"): ECART["armoire"]["poste électrique : déjà dessiné par le chantier « signaux »"] += 1; continue
    if dans_bati(*p) and (t.get("telecom") == "connection_point" or mur(*p, 1.2) is None): ECART["armoire"]["dans un bâtiment"] += 1; continue      # les points de branchement de la fibre posés dans les immeubles
    k = adosse("armoire", e, p, 1.5)
    if k and k[3] == 3:
        c = pres(CLOS, k[0], k[1], 1.2)                            # devant une clôture ou un mur d'OpenStreetMap : elle lui tourne le dos
        if c and c[0] > .1: k = (k[0], k[1], math.degrees(math.atan2(k[1] - c[3][1], k[0] - c[3][0])), 4)
    if k: met("armoire", *k, u, TEINTES.index(t["colour"]) + 1 if t.get("colour") in TEINTES else 0)

# ---------------------------------------------------------------- information : panneaux [.., forme (0 sur deux pieds, 1 pupitre, 2 au mur ; +4 en hauteur ; +8 dit « au mur », mur absent de la carte), sujet (rang dans SUJETS), nom], plans [.., forme (0 sur pieds, 2 au mur, +8 de même), nom], poteaux indicateurs [.., nom], bornes et stèles [.., type (0 borne interactive, 1 stèle), nom]
SUJETS = ["history", "nature", "notice", "plants", "wildlife", "art", "geology", "public_transport", "sport", "astronomy", "map"]
for e in tous(AJ, tourism="information"):
    t = e["tags"]; p = place(e); k = t.get("information", ""); sup = t.get("support", "")
    g = {"board": "info", "map": "plan", "guidepost": "fleche", "terminal": "bornei", "stele": "bornei"}.get(k)
    if g is None: ECART["info"]["autre genre d'information (bureau, plaque, balise…)"] += 1; continue
    if e["type"] != "node" and ferme(e) and shapely.Polygon(trace(e)).area > 6: ECART[g]["tracé d'une surface, sans place précise"] += 1; continue
    mural = g in ("info", "plan") and sup in ("wall_mounted", "wall", "mural")
    if refus(g, e, p, libre=not mural): continue
    if g == "fleche": met(g, p[0], p[1], 0, 0, texte(t.get("name"))); continue
    w = au_mur(g, e, p, sinon=1) if mural else None
    if w: x, y, cap, m = w
    elif mural and dans_bati(*p): continue
    else:
        x, y = p; cap = sens(t); m = 1
        if cap is None: cap, m = cap_rue(x, y, vers=1)
    f = (2 if w else 0) | (8 if mural and not w else 0)
    if g == "bornei": met(g, x, y, cap, m, int(k == "stele"), texte(t.get("name")))
    elif g == "plan": met(g, x, y, cap, m, f, texte(t.get("name")))
    else: met(g, x, y, cap, m, (f or (1 if sup == "pedestal" or (sup == "" and "enameled_lava" in t.get("material", "")) else 0)) | (4 if t.get("orientation") == "portrait" else 0), SUJETS.index(t["board_type"]) + 1 if t.get("board_type") in SUJETS else 0, texte(t.get("name")))

# ---------------------------------------------------------------- défibrillateurs extérieurs : [.., pose (0 boîtier au mur, 1 borne sur pied)]
for e in tous(AJ, emergency="defibrillator"):
    t = e["tags"]; p = place(e)
    if refus("defib", e, p, libre="indoor" not in t): continue
    w = mur(*p, 3. if dans_bati(*p) else 1.5)
    if w: met("defib", *w, 2, 0)
    elif dans_bati(*p): ECART["defib"]["dans un bâtiment"] += 1
    else: met("defib", p[0], p[1], *cap_rue(*p), 1)

# ---------------------------------------------------------------- toilettes d'OpenStreetMap, loin de celles de Nantes Métropole : [.., type (0 cabine, 1 toilettes sèches, 2 urinoir, 3 petit bâtiment tracé), longueur, largeur (type 3), nom]
_nm = [xy(*f["geometry"]["coordinates"][:2]) for f in json.load(open(BRUT + "toilettes.geojson"))["features"] if f["properties"].get("etat") == "En service"]
for e in tous(AJ, amenity="toilets"):
    t = e["tags"]; p = place(e)
    if t.get("access") in ("customers", "private", "no"): ECART["toilettes"]["réservées (clients, privé)"] += 1; continue
    if refus("toilettes", e, p): continue
    if any(math.hypot(p[0] - a, p[1] - b) < 15 for a, b in _nm): ECART["toilettes"]["déjà dessinées (Nantes Métropole, à moins de 15 m)"] += 1; continue
    q = trace(e)
    if e["type"] != "node" and len(q) >= 4:
        r = np.array(shapely.MultiPoint(q).minimum_rotated_rectangle.exterior.coords)[:4]; a, b = math.dist(r[0], r[1]), math.dist(r[1], r[2])
        if max(a, b) > 12: ECART["toilettes"]["bâtiment trop grand pour un modèle type"] += 1; continue
        met("toilettes", p[0], p[1], math.degrees(math.atan2(r[1][1] - r[0][1], r[1][0] - r[0][0])), 5, 3, round(a, 1), round(b, 1), texte(t.get("name")))
    else:
        ty = 2 if t.get("toilets:position") == "urinal" else 1 if t.get("toilets:disposal") in ("dry_toilet", "pitlatrine", "bucket") else 0; cap = sens(t); m = 1
        if cap is None: cap, m = cap_rue(*p, vers=1)
        if ty == 2 and dans_bati(*p, .5):                           # un urinoir relevé contre une façade : il s'y adosse, sans la traverser
            w = mur(*p, .6, .5)
            if w is None: ECART["toilettes"]["collées à un bâtiment de la carte : sans doute dedans ou sous son toit"] += 1; continue
            p = w[:2]; cap, m = w[2], 2
        elif ty != 2 and dans_bati(*p, 1.):                         # une cabine de 1,7 m sur 1,9 m relevée à moins de 1 m d'un mur traverserait la façade : ce sont des toilettes du bâtiment
            ECART["toilettes"]["collées à un bâtiment de la carte : sans doute dedans ou sous son toit"] += 1; continue
        met("toilettes", p[0], p[1], cap, m, ty, 0, 0, texte(t.get("name")))

# ---------------------------------------------------------------- barrières : [.., largeur ou longueur, source (0 supposée, 1 étiquette d'OSM, 2 chaussée de la BD TOPO, 3 tracé d'OSM), …]
ACCES = {"private": 1, "no": 1, "yes": 2, "permissive": 2, "customers": 3, "delivery": 3, "destination": 3}
def travers(g, e, defaut, pieton=None, mini=.8, maxi=9.):
    """Une barrière en travers d'un passage : (x, y, cap, sens, largeur, source). Un tracé donne lui-même sa place et sa longueur. Un point : le long du mur ou de la clôture
    d'OSM qu'il coupe ; sinon en travers de la voie de la BD TOPO sur laquelle il est (à moins de 1,5 m de son axe), ou le long de la rue qu'il borde (à moins de 10 m)."""
    t = e["tags"]; q = trace(e)
    if e["type"] != "node" and len(q) >= 2 and math.dist(q[0], q[-1]) >= .5:
        a, b = q[0], q[-1]; return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) - 90, 5, min(maxi * 2, math.dist(a, b)), 3
    p = place(e); w = nombre(t, "maxwidth:physical", "width", "maxwidth", mini=mini, maxi=maxi); s = 1; r = pres(RUES, p[0], p[1], 10.); sur = r is not None and r[0] <= 1.5
    if w is None:
        w, s = (pieton or defaut, 0) if not sur or _nat[r[2]] in ("Sentier", "Escalier", "Chemin") and pieton else (_larg[r[2]], 2) if _larg[r[2]] > 0 else (defaut, 0)
    w = min(maxi, max(mini, w)); c = pres(CLOS, p[0], p[1], 1.) if g in ("portail", "chaine") else None
    if c: return p[0], p[1], math.degrees(c[1]) + 90, 4, w, s
    return p[0], p[1], (math.degrees(r[1]) + (0 if sur else 90)) if r else 0., 3 if r else 0, w, s


SANS_SENS = "ni clôture, ni mur, ni rue à proximité : sens inconnu"      # une barrière posée au hasard barrerait ce qu'elle ne barre pas : on ne la dessine pas
_tr = {v: [shapely.LineString(trace(e)) for e in tous(AJ, barrier=v) if e["type"] != "node" and len(trace(e)) >= 2] for v in ("gate", "lift_gate", "swing_gate", "chain")}
def retrace(g, v, e, p):
    """Vrai (et compté) pour un point posé sur le tracé d'une barrière du même genre : le tracé suffit, le point la dessinerait une seconde fois, en travers."""
    r = e["type"] == "node" and any(l.distance(shapely.Point(*p)) < 1. for l in _tr[v])
    if r: ECART[g]["point posé sur le tracé du même objet : dessiné une seule fois"] += 1
    return r
CAMBRONNE = {577577216, 3542815438, 3542815447, 1219168026, 3542815415, 3542815417}      # portails des deux entrées du cours Cambronne : dessinés avec leurs grilles par places_ouest.py
for e in tous(AJ, barrier="gate"):                        # portails : [.., largeur, source, accès (0 non précisé, 1 privé ou fermé, 2 ouvert au public, 3 réservé), hauteur d'OpenStreetMap (0 : supposée, 1,5 m)]
    t = e["tags"]; p = place(e)
    if e["id"] in CAMBRONNE: continue
    if refus("portail", e, p): continue
    if "entrance" in t and dans_bati(*p, .5): ECART["portail"]["porte d'un bâtiment"] += 1; continue
    if t.get("amenity") == "ticket_validator": ECART["portail"]["portillons de validation de la gare : pas un portail"] += 1; continue
    if retrace("portail", "gate", e, p): continue
    k = travers("portail", e, 3., 1.2)
    if k[3] == 0: ECART["portail"][SANS_SENS] += 1; continue
    met("portail", *k, ACCES.get(t.get("access") or t.get("foot"), 0), nombre(t, "height", mini=.8, maxi=4.) or 0)
for g, v in (("levante", "lift_gate"), ("pivotante", "swing_gate"), ("chaine", "chain")):      # [.., longueur, source]
    for e in tous(AJ, barrier=v):
        if refus(g, e, place(e)) or retrace(g, v, e, place(e)): continue
        k = travers(g, e, 3.5 if g != "chaine" else 3., mini=1.5)
        if k[3] == 0: ECART[g][SANS_SENS] += 1; continue
        met(g, *k)
for e in tous(AJ, barrier="cycle_barrier"):               # chicanes : [.., nombre de barres (0 : non précisé, deux sont dessinées)]
    p = place(e)
    if e["type"] != "node" or refus("chicane", e, p): continue
    r = pres(RUES, p[0], p[1], 8.)
    if r is None: ECART["chicane"]["ni rue ni chemin à moins de 8 m : sens inconnu"] += 1; continue
    met("chicane", p[0], p[1], math.degrees(r[1]), 3, {"single": 1, "double": 2, "triple": 3}.get(e["tags"].get("cycle_barrier"), 0))
for e in tous(AJ, barrier="block"):                       # blocs : [.., matière (0 non précisée, 1 granit ou pierre, 2 béton)]
    p = place(e)
    if e["type"] != "node" or refus("bloc", e, p): continue
    k = {"granite": 1, "stone": 1, "concrete": 2}.get(e["tags"].get("material"), 0); cap, m = cap_rue(*p, 8., vers=0) if k == 2 else (0., 0); met("bloc", p[0], p[1], cap, m, k)
for e in tous(AJ, barrier="height_restrictor"):           # portiques : [.., largeur, source de la largeur, hauteur libre, source de la hauteur (0 supposée, 1 étiquette d'OSM)]
    t = e["tags"]; p = place(e)
    if e["type"] != "node" or refus("portique", e, p): continue
    x, y, cap, m, w, s = travers("portique", e, 4., mini=2.5, maxi=12.); h = nombre(t, "maxheight", "maxheight:physical", "height", mini=1.5, maxi=6.)
    if m == 0: ECART["portique"][SANS_SENS] += 1; continue
    met("portique", x, y, cap, m, w, s, h or 2.2, int(h is not None))

# ---------------------------------------------------------------- le fichier et le bilan
ORDRE = ["panneau", "borne", "bouche", "horloge", "recharge", "appel", "horodateur", "sacs", "billets", "automate", "livres", "colis", "reparation", "motos", "taxi", "barbecue", "transat", "armoire", "info", "plan", "fleche", "bornei", "defib", "toilettes", "portail", "levante", "pivotante", "chicane", "bloc", "chaine", "portique"]
n = sum(len(OUT[g]) for g in ORDRE); assert set(OUT) <= set(ORDRE)
print("robinets (man_made=water_tap) :", len(tous(OSM1, man_made="water_tap")), "dont", sum(e["tags"].get("amenity") == "drinking_water" for e in tous(OSM1, man_made="water_tap")), "déjà dessinés en bornes-fontaines (amenity=drinking_water) : aucun n'est repris")
for g in ORDRE: print(f"  {g:11s} {len(OUT[g]):5d} posés · écartés : " + (", ".join(f"{k} {v}" for k, v in ECART[g].most_common()) or "aucun") + (f" · {SANS_MUR[g]} dits « au mur » sans mur sur la carte, dessinés sur pied" if SANS_MUR[g] else ""))
tot = collections.Counter(); [tot.update(c) for c in ECART.values()]
print("sens :", {["inconnu ou sans objet", "étiquette direction", "mur de la carte", "rue de la BD TOPO (supposé)", "mur ou clôture d'OSM", "tracé d'OSM", "tranche du panneau au LiDAR"][k]: v for k, v in sorted(SENS.items())})
ecrit("rue", {"src": FICHIERS, "g": {g: OUT[g] for g in ORDRE if OUT[g]}, "t": TXT}, f"· {n} objets, {len([g for g in ORDRE if OUT[g]])} genres · écartés : {dict(tot.most_common())}")
