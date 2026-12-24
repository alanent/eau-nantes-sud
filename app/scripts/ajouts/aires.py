"""Chantier « aires » : les jeux des aires de jeux que le LiDAR n'a pas vus, les sols de sable, de copeaux ou de caoutchouc, les aires de pique-nique.
    .venv/bin/python -I app/scripts/ajouts/aires.py [voir]     écrit app/site/jumeau/couches/ajouts/aires.json (dessin : app/site/jumeau/ajouts/aires.js)

Relevés lus (aucun téléchargement) : osm_ajouts.json d'abord (le plus récent), puis osm.json et osm_lieux.json pour ce qu'il n'a pas ; data/jumeau/objets/jeux.json
(les volumes que jumeau_objets.py, étape jeux, dessine déjà d'après le LiDAR) ; oeuvres.json ; la BD TOPO de l'IGN (data/jumeau/brut/routes.geojson), pour écarter
ce qui tombe sur une chaussée.

1. Les jeux (étiquette `playground`) : un dessin type par genre, à la place d'OpenStreetMap, sur le sol du LiDAR. Dimensions courantes, supposées, sauf :
   longueur d'un tracé (toboggan, tyrolienne, poutre, plots, mur), emprise d'un petit contour (cabane, cage, mur, pont), hauteur `height`, hauteur vue au LiDAR.
   Sens : le tracé ou le grand côté du contour (un tracé donne l'axe ; le côté du départ d'un toboggan ou d'une tyrolienne vient de l'étiquette `incline`, sinon du
   dénivelé du sol, sinon il est supposé) ; sinon, pour un toboggan, la pente du sol (il la descend, si le sol tombe d'au moins 50 cm sous lui) ; sinon, pour un
   toboggan ou une passerelle, le jeu voisin (supposé) ; sinon, pour un jeu long posé dans une aire de jeux nettement allongée, le grand côté de cette aire
   (supposé) ; sinon inconnu (dessiné face à l'est). L'étiquette `direction` n'est portée par aucun jeu du relevé.
   Un mur d'escalade posé sur un talus (le sol tombe d'au moins 60 cm et de 25 % sous lui) est dessiné en rampe couchée sur la pente, comme un toboggan de talus.
   Le LiDAR ne donne que la hauteur, là où il voit au moins 15 points non classés autour du jeu et moins serrés autour (sinon c'est un objet voisin plus grand :
   auvent, mur, haie) ; il en voit trop peu pour en tirer un sens.
2. Les sols en contour : bacs à sable (playground=sandpit) et aires dont `surface` vaut sable, copeaux, caoutchouc ou bois ; une nappe posée sur le sol du LiDAR,
   à la teinte de la photo aérienne quand le sol s'y voit au soleil, sinon à une teinte type.
3. Les aires de pique-nique (tourism=picnic_site) sans table déjà dessinée à moins de 10 m : une table type. Les planchers de bois en contour : une nappe.
Les barbecues et les transats sont dessinés par le chantier « rue » ; les tables de pique-nique (leisure=picnic_table) par jumeau_mobilier.py ; les tables de
ping-pong et les terrains de boules par jumeau_objets.py (terrains) : rien de tout cela n'est repris ici.

Écartés : hors des carrés livrés ; à l'intérieur (indoor, level ou layer ≠ 0, souterrain) ; privé ; dans un bâtiment ; sous un toit que le LiDAR voit hors des
emprises (data/jumeau/objets/abris.json : jumeau_objets.py y dessine déjà un volume plein) ; plusieurs genres ou genre sans dessin
(yes, steps…) ; contour de plus de 12 m (c'est l'aire entière : la place du jeu y est inconnue) ; volume du LiDAR déjà dessiné à moins de 2,5 m ; œuvre
déjà dessinée ; sur une chaussée de la BD TOPO ou à moins de 2,5 m de son bord (aménagement plus récent que le sol de la maquette : quai Malakoff) ;
tyrolienne sans tracé ; double à moins de 0,7 m.

Fichier : {"j": jeux, "p": pique-niques, "s": sols}.
  j : [genre (rang dans GENRES), x, y, altitude, cap (radians, 0 = l'est, sens direct), sens (0 inconnu, 1 tracé, 2 axe du tracé mais côté du départ supposé,
       3 jeu voisin, 4 tracé et pente du sol, 5 grand côté du contour, 6 pente du sol, 7 grand côté de l'aire de jeux, 8 inconnu, le long d'un côté d'un contour
       presque carré, 9 contour et pente du sol), longueur, largeur, hauteur, sources (1 longueur du tracé ou emprise du contour, 2 hauteur au LiDAR, 4 hauteur d'OpenStreetMap),
       dénivelé du bout (toboggan, tyrolienne, rampe d'escalade) ou nombre de sièges (balançoire, ressort), matière (0 inconnue, 1 bois, 2 métal), âges « 2-6 », thème ou nom,
       tracé [dx, dy, dz…] depuis (x, y, altitude) pour les poutres et les plots, profil du sol pour un toboggan de talus ou une rampe d'escalade (un mur couché sur un talus)]
  p : [20, x, y, altitude, cap, sens]
  s : [30 + nature (0 bac à sable, 1 sable, 2 copeaux, 3 caoutchouc, 4 bois), x, y, altitude, surface en m², r, v, b, teinte (1 photo aérienne, 0 type),
       sommets [dx, dy, dz…] depuis (x, y, altitude), triangles [i, j, k…]]"""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, math
import shapely
VOIR = "voir" in sys.argv
A1 = lambda v: round(float(v), 1); A2 = lambda v: round(float(v), 2)
GENRES = ["slide", "swing", "basketswing", "springy", "structure", "playhouse", "climbingframe", "seesaw", "zipwire", "balancebeam", "climbingwall", "activitypanel", "stepping_stone", "spring_board", "trampoline", "table", "wobble_bridge", "bridge"]
PAREIL = {"multi_play": "structure", "stepper_stones": "stepping_stone", "stepping_stones": "stepping_stone", "balance_beam": "balancebeam", "climbing_frame": "climbingframe", "rope_bridge": "wobble_bridge"}
# dimensions types (supposées) : longueur, largeur, hauteur ; puis les hauteurs qu'on accepte du LiDAR pour ce genre (None : on ne la lui demande pas)
TYPE = {"slide": (3.2, .6, 1.3, (1.4, 3.6)), "swing": (3.6, 1.8, 2.3, (1.8, 3.2)), "basketswing": (2.8, 2., 2.4, (1.8, 3.4)), "springy": (.9, .35, .85, None), "structure": (4.4, 1.4, 3., (1.8, 5.)), "playhouse": (1.6, 1.4, 1.9, (1.2, 3.)),
        "climbingframe": (2.4, 2.4, 2.2, (1.2, 4.)), "seesaw": (3., .4, .9, None), "zipwire": (20., 1.8, 3.4, None), "balancebeam": (3., .14, .3, None), "climbingwall": (2.4, .1, 2., (1.4, 3.2)), "activitypanel": (1., .1, 1.3, None),
        "stepping_stone": (2.8, .35, .4, None), "spring_board": (1., .4, .35, None), "trampoline": (1.7, 1.7, .1, None), "table": (.9, .6, .5, None), "wobble_bridge": (4., 1., 1.3, None), "bridge": (3., .9, 2.1, None)}
EMPRISE = {"structure", "playhouse", "climbingframe", "climbingwall", "wobble_bridge", "bridge"}      # genres dont un petit contour donne l'emprise ; pour les autres, le contour est l'aire de sécurité
THEMES = {"horse": "cheval", "dolphin": "dauphin", "truck": "camion", "train": "train", "whale": "baleine", "ship": "bateau", "boat": "bateau", "car": "voiture", "animal": "animal", "castle": "château", "pirate": "pirates"}
SOLS = {"sand": 1, "woodchips": 2, "bark": 2, "mulch": 2, "wood_chips": 2, "rubber": 3, "tartan": 3, "rubbercrumb": 3, "wood": 4}
TEINTES = [(196, 172, 128), (196, 172, 128), (136, 104, 72), (128, 92, 78), (150, 116, 82)]      # teintes types des sols, quand la photo ne les montre pas


# ---------------------------------------------------------------- les relevés
def releve():
    """Les éléments étiquetés des trois relevés, le plus récent d'abord, sans double."""
    E = {}
    for f in ("osm_ajouts.json", "osm.json", "osm_lieux.json"):
        if os.path.exists(BRUT + f):
            for e in osm(f): E.setdefault((e["type"], e["id"]), e)
    return list(E.values())


def dedans(t): return t.get("indoor") == "yes" or t.get("location") in ("indoor", "underground") or str(t.get("level", "0")) not in ("0", "0.0", "") or str(t.get("layer", "0")) not in ("0", "")
def rectangle(q):
    x, y, z, a, L, l = q[:6]; c, s = math.cos(a), math.sin(a); return shapely.Polygon([(x + c * u * L / 2 - s * v * l / 2, y + s * u * L / 2 + c * v * l / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
def cadre(pol):
    """Le rectangle le plus serré autour d'un contour : centre, grand côté, petit côté, cap du grand côté."""
    q = np.array(shapely.oriented_envelope(pol).exterior.coords)[:4]; a, b = q[1] - q[0], q[2] - q[1]; a, b = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a); return q.mean(0), float(np.hypot(*a)), float(np.hypot(*b)), float(np.arctan2(a[1], a[0]))


E = releve(); BATI_A, BATI = batiments()
VOL = [rectangle(q) for q in json.load(open(W + "jeux.json"))] if os.path.exists(W + "jeux.json") else []                     # les volumes déjà dessinés d'après le LiDAR
OEUVRES = [(q["x"], q["y"], max(4., max(np.ptp(q["c"][::2]), np.ptp(q["c"][1::2])) * .6 if q.get("c") else 0)) for q in json.load(open(W + "oeuvres.json"))] if os.path.exists(W + "oeuvres.json") else []
ABRIS = [shapely.Polygon(np.array(q[5]).reshape(-1, 2)).buffer(0) for q in json.load(open(W + "abris.json"))] if os.path.exists(W + "abris.json") else []; ABRIS_A = shapely.STRtree(ABRIS) if ABRIS else None      # les toits que le LiDAR voit hors des emprises : un volume plein y est déjà dessiné
def sous_abri(x, y): p = shapely.Point(x, y); return ABRIS_A is not None and any(ABRIS[i].contains(p) for i in ABRIS_A.query(p))
TABLES = np.array([p for p in (place(e) for e in E if e["tags"].get("leisure") == "picnic_table") if p] or [(1e9, 1e9)])
def pres_volume(g): return min((r.distance(g) for r in VOL), default=99.)
def pres_oeuvre(x, y): return any(math.hypot(x - a, y - b) < d for a, b, d in OEUVRES)


def chaussees():
    """Les chaussées de la BD TOPO au sol, autour des carrés livrés : (arbre, axes, demi-largeur plus 2,5 m de bord)."""
    b = np.array([CADRES[n] for n in LIVRES]); x0, y0, x1, y1 = b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max(); G = []; R = []
    for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"]:
        p = f["properties"]; c = f["geometry"]["coordinates"]
        if p.get("nature") not in ("Route à 1 chaussée", "Route à 2 chaussées", "Rond-point", "Bretelle", "Type autoroutier") or str(p.get("position_par_rapport_au_sol")) != "0" or f["geometry"]["type"] != "LineString": continue
        if not (x0 < c[0][0] < x1 and y0 < c[0][1] < y1): continue
        G.append(shapely.LineString(np.array(c)[:, :2] - O)); R.append(float(p.get("largeur_de_chaussee") or 4.) / 2 + 2.5)
    return shapely.STRtree(G), G, R
ROUTES_A, ROUTES, DEMI = chaussees()
def sur_chaussee(x, y): p = shapely.Point(x, y); return any(ROUTES[i].distance(p) < DEMI[i] for i in ROUTES_A.query(p.buffer(12)))


refus_lidar = collections.Counter()
def lidar(x, y, r, hmin=.3, hmax=5.):
    """Ce que le LiDAR voit hors sol à moins de r mètres, parmi les points non classés (ni sol, ni arbre, ni toit) : (nombre de points, hauteur au 95e centile).
    None en dessous de 15 points, ou si l'anneau de r à 2 r est aussi serré que le disque : les points sont alors ceux d'un objet voisin plus grand (auvent, mur, haie), pas ceux du jeu."""
    n = carre(x, y)
    if n is None: return None
    N = nuage(n); m = (np.abs(N["x"] - x) < 2 * r) & (np.abs(N["y"] - y) < 2 * r) & (N["h"] > hmin) & (N["h"] < hmax) & np.isin(N["k"], (1, 64, 67)); d = np.hypot(N["x"][m] - x, N["y"][m] - y); h = N["h"][m][d < r]; autour = int(((d >= r) & (d < 2 * r)).sum())
    if len(h) < 15: return None
    if autour >= 3 * len(h): refus_lidar["points d'un objet voisin plus grand"] += 1; return None      # l'anneau a trois fois la surface du disque
    return len(h), float(np.percentile(h, 95))


# ---------------------------------------------------------------- 1. les jeux
JEUX = [e for e in E if "playground" in e["tags"]]; ecart = collections.Counter(); sans_dessin = collections.Counter(); jeux = []; vus = []
CORPS = [(r.centroid.x, r.centroid.y, r) for r in VOL]                                # ce à quoi un toboggan ou une passerelle peut être accroché : volumes du LiDAR, structures, cabanes
for e in JEUX:
    if e["tags"]["playground"].split(";")[0] in ("structure", "multi_play", "playhouse", "teenshelter", "climbingframe") and len(trace(e)):
        P = trace(e); g = shapely.Polygon(P) if ferme(e) else shapely.Point(P.mean(0)); CORPS.append((P[:, 0].mean(), P[:, 1].mean(), g))
AIRES = [shapely.Polygon(trace(e)).buffer(0) for e in E if e["tags"].get("leisure") == "playground" and e["type"] == "way" and ferme(e)]      # les aires de jeux en contour
def le_long(x, y, L):
    """Le cap du grand côté de l'aire de jeux qui contient ce point, quand elle est nettement allongée (une fois et demie plus longue que large) ; des deux sens, celui qui garde le jeu dans l'aire. Sinon None."""
    for pol in AIRES:
        if pol.geom_type == "Polygon" and pol.contains(shapely.Point(x, y)):
            c, Lc, lc, ac = cadre(pol)
            if Lc < 1.5 * lc: return None
            d = [pol.exterior.distance(shapely.Point(x + s * math.cos(ac) * L / 2, y + s * math.sin(ac) * L / 2)) for s in (1, -1)]
            return ac if d[0] >= d[1] else ac + math.pi
    return None
def voisin(x, y, moi=None, d=6.):
    """Le corps de jeu le plus proche à moins de d mètres (autre que moi) : son centre, ou None."""
    p = shapely.Point(x, y); c = [(q[2].distance(p), q) for q in CORPS if q[2] is not moi and math.hypot(q[0] - x, q[1] - y) > .3]; c = [q for q in c if q[0] < d]
    return min(c, key=lambda q: q[0])[1][:2] if c else None

def profil_sol(a, b, za):
    """Le sol entre le haut a et le bas b d'un jeu couché sur un talus, un point tous les 1,2 m au plus (quatre au moins), compté depuis l'altitude za du haut."""
    k = max(4, int(math.ceil(float(np.hypot(*(b - a))) / 1.2)) - 1); return [A2(float(v) - za) for v in sol(*(a[:, None] + (b - a)[:, None] * np.linspace(0, 1, k + 2)[None, 1:-1]))]
def rampe(forme, P, geo, p):
    """Un mur d'escalade posé sur un talus : (haut de la rampe, cap vers le bas, longueur dans la pente, largeur, dénivelé, profil du sol, source, sens), ou None quand le sol
    ne tombe pas d'au moins 60 cm et de 25 % sous lui (c'est alors un mur debout). Un contour donne l'emprise, la rampe descend le long de celui de ses côtés où le sol tombe le plus."""
    if forme == "c":
        c, Lc, lc, ac = cadre(geo); m = None
        for ang, lon, lar in ((ac, Lc, lc), (ac + math.pi / 2, lc, Lc)):
            u = np.array([math.cos(ang), math.sin(ang)]); a, b = c - u * lon / 2, c + u * lon / 2; za, zb = (float(v) for v in sol([a[0], b[0]], [a[1], b[1]]))
            if zb > za: a, b, za, zb = b, a, zb, za
            if m is None or za - zb > m[4] - m[5]: m = (a, b, lon, lar, za, zb)
        a, b, lon, lar, za, zb = m; src, sens = 1, 9
    elif forme == "l":
        a, b = P[0], P[-1]; za, zb = (float(v) for v in sol([a[0], b[0]], [a[1], b[1]])); lon, lar, src, sens = float(np.hypot(*(b - a))), 1.2, 1, 4
        if zb > za: a, b, za, zb = b, a, zb, za
    else:
        x, y = p; gz = sol([x + 2, x - 2, x, x], [y, y, y + 2, y - 2]); g = math.hypot(gz[0] - gz[1], gz[2] - gz[3]) / 4
        if g < .25: return None
        u = np.array([gz[1] - gz[0], gz[3] - gz[2]]) / (4 * g); lon, lar, src, sens = 2.4, 1.2, 0, 6; a, b = np.array(p) - u * lon / 2, np.array(p) + u * lon / 2; za, zb = (float(v) for v in sol([a[0], b[0]], [a[1], b[1]]))
    if za - zb < max(.6, .25 * lon): return None
    return a, math.atan2(b[1] - a[1], b[0] - a[0]), lon, lar, zb - za, profil_sol(a, b, za), src, sens

for e in sorted(JEUX, key=lambda e: (e["type"] != "node", e["id"])):
    t = e["tags"]; P = trace(e); p = place(e); vals = [PAREIL.get(s.strip(), s.strip()) for s in t["playground"].split(";") if s.strip()]
    if p is None or carre(*p) is None: ecart["hors des carrés livrés"] += 1; continue
    if vals == ["sandpit"]: continue                                                  # compté avec les sols
    if dedans(t): ecart["à l'intérieur, en étage ou enterré"] += 1; continue
    if t.get("access") == "private": ecart["privé"] += 1; continue
    if len(vals) != 1: ecart["plusieurs genres dans un même contour"] += 1; continue
    g = vals[0]
    if g == "climbingframe" and "climbing wall" in t.get("description", "").lower(): g = "climbingwall"      # « cage à grimper », mais la description du relevé dit : mur d'escalade
    if g not in TYPE: ecart["genre sans dessin type"] += 1; sans_dessin[g] += 1; continue
    forme = "n" if len(P) == 1 else "c" if ferme(e) and len(P) >= 4 else "l"; geo = shapely.Point(p) if forme == "n" else shapely.Polygon(P).buffer(0) if forme == "c" else shapely.LineString(P)
    L, l, h, hl = TYPE[g]; src = 0; sens = 0; cap = 0.; x, y = p; dz = 0.; trace_loc = None; profil = None
    if forme == "c":
        (x, y), Lc, lc, ac = cadre(geo)
        if Lc > 12: ecart["contour de plus de 12 m : la place du jeu y est inconnue"] += 1; continue
    if dans_bati(x, y, 0): ecart["dans un bâtiment"] += 1; continue
    if sous_abri(x, y): ecart["sous un toit que le LiDAR voit hors des emprises (volume déjà dessiné)"] += 1; continue
    if pres_volume(geo) < 2.5: ecart["déjà dessiné d'après le LiDAR (volume à moins de 2,5 m)"] += 1; continue
    if pres_oeuvre(x, y): ecart["œuvre déjà dessinée"] += 1; continue
    if sur_chaussee(x, y): ecart["sur une chaussée de la BD TOPO ou à moins de 2,5 m de son bord"] += 1; print(f"   sur une chaussée : {g} {e['type']}/{e['id']} ({x:.0f}, {y:.0f})"); continue
    if any(q[0] == g and math.hypot(q[1] - x, q[2] - y) < .7 for q in vus): ecart["doubles"] += 1; continue
    if forme == "n" and g == "zipwire": ecart["tyrolienne sans tracé : ni longueur ni sens"] += 1; continue
    if forme == "c" and g in ("zipwire", "balancebeam", "stepping_stone", "seesaw", "trampoline", "table", "activitypanel", "spring_board"): ecart["contour fermé dont la forme ne dit pas où est le jeu"] += 1; continue
    vus.append((g, x, y)); moi = next((q[2] for q in CORPS if abs(q[0] - P[:, 0].mean()) < .01 and abs(q[1] - P[:, 1].mean()) < .01), None)
    try: h_osm = float(str(t["height"]).replace(",", ".").split()[0])
    except (KeyError, ValueError): h_osm = None
    if g == "slide" and forme == "n" and h_osm: L = float(np.clip(h_osm / .55 + .8, 2., 4.5))      # la hauteur d'OpenStreetMap donne une longueur plus juste que la longueur type (toujours supposée)
    # --- la forme d'après le relevé
    R = rampe(forme, P, geo, p) if g == "climbingwall" else None
    if R is not None: (x, y), cap, L, l, dz, profil, src, sens = R; h = .1
    elif forme == "l" and g in ("balancebeam", "stepping_stone"):                       # on suit le tracé, posé sur le sol point par point
        z0 = float(sol(x, y)[0]); zs = sol(P[:, 0], P[:, 1]); trace_loc = [v for (a, b), c in zip(P, zs) for v in (A2(a - x), A2(b - y), A2(c - z0))]; L = float(shapely.LineString(P).length); src |= 1; sens = 1
    elif forme == "l":                                                                # un tracé droit : toboggan, tyrolienne, mur, pont
        a, b = P[0], P[-1]; za, zb = (float(v) for v in sol([a[0], b[0]], [a[1], b[1]])); L = float(np.hypot(*(b - a))); src |= 1; sens = 1
        if g in ("slide", "zipwire"):                                                 # le départ est en haut : étiquette incline, sinon le bout le plus élevé, sinon le bout tourné vers le jeu voisin
            v = voisin(*((a + b) / 2), moi) if g == "slide" else None
            if t.get("incline") == "up": a, b, za, zb = b, a, zb, za
            elif t.get("incline") == "down": pass
            elif abs(za - zb) > .3:
                sens = 4
                if zb > za: a, b, za, zb = b, a, zb, za
            else:                                                                     # sol plat, pas d'étiquette : le tracé ne dit que l'axe ; le départ est du côté du jeu voisin, sinon au premier point (supposé)
                sens = 2
                if v is not None and math.hypot(b[0] - v[0], b[1] - v[1]) < math.hypot(a[0] - v[0], a[1] - v[1]): a, b, za, zb = b, a, zb, za
            x, y = a; dz = zb - za
            if g == "slide":
                if za - zb >= .3 * L or (L > 5 and za - zb > .08 * L): h = .25; profil = profil_sol(a, b, za)      # toboggan de talus, couché sur la pente
                else: h = float(np.clip(.55 * (L - .8) - (za - zb), .6, 2.6))
        else: x, y = (a + b) / 2
        cap = math.atan2(b[1] - a[1], b[0] - a[0])
    elif forme == "c":
        cap, sens = ac, (5 if g in EMPRISE or Lc >= 1.25 * lc else 8)                 # l'aire de sécurité d'un jeu, presque carrée, ne dit pas son sens
        if g in EMPRISE: L, l = Lc, max(lc, .3); src |= 1
        elif g == "slide":                                                            # le contour est la glissière : le haut est du côté du jeu voisin (supposé)
            L, l = Lc, min(lc, 1.); src |= 1; v = voisin(x, y, moi); u = np.array([math.cos(cap), math.sin(cap)])
            if v is not None and (np.array(v) - (x, y)) @ u > 0: cap += math.pi; u = -u
            h = float(np.clip(.55 * (L - .8), .6, 2.6)); x, y = np.array([x, y]) - u * L / 2
        elif g in ("swing", "basketswing"): cap += math.pi / 2                         # le portique le long du grand côté
    # --- le sens d'un nœud : un toboggan descend la pente du sol, ou s'écarte du jeu voisin ; une passerelle y mène
    if forme == "n" and g in ("slide", "bridge"):
        gz = sol([x + 2, x - 2, x, x], [y, y, y + 2, y - 2]); v = voisin(x, y, moi)
        if g == "slide" and math.hypot(gz[0] - gz[1], gz[2] - gz[3]) / 4 >= .08:      # un toboggan descend la pente, si le sol tombe vraiment sous lui (50 cm au moins)
            c6 = math.atan2(gz[3] - gz[2], gz[1] - gz[0]); zz = sol([x - math.cos(c6) * L / 2, x + math.cos(c6) * L / 2], [y - math.sin(c6) * L / 2, y + math.sin(c6) * L / 2])
            if zz[0] - zz[1] >= .5: sens = 6; cap = c6
        if sens == 6: pass
        elif v is not None: sens = 3; cap = math.atan2(y - v[1], x - v[0]) + (math.pi if g == "bridge" else 0)
    if forme == "n" and sens == 0 and g in ("slide", "structure", "seesaw", "balancebeam", "climbingwall", "stepping_stone"):      # à défaut : le long de l'aire de jeux, si elle est allongée
        a = le_long(x, y, L)
        if a is not None: sens = 7; cap = a
    if forme == "n" and g == "slide":                                                 # l'origine d'un toboggan est son départ ; sur un talus, il est couché sur la pente
        a = np.array([x - math.cos(cap) * L / 2, y - math.sin(cap) * L / 2]); b = np.array([x + math.cos(cap) * L / 2, y + math.sin(cap) * L / 2]); za, zb = (float(v) for v in sol([a[0], b[0]], [a[1], b[1]])); x, y = a; dz = zb - za
        if za - zb >= .3 * L: h = .25; profil = profil_sol(a, b, za)
        else: h = float(np.clip(h - max(0., za - zb), .6, 2.6))
    # --- la hauteur que le LiDAR voit autour du point, quand elle est plausible pour ce genre
    m = lidar(*((x, y) if forme == "c" else p), min(2.5, max(1.6, L / 2 + .3)), hmax=hl[1] + .5) if hl and profil is None and not (g == "slide" and forme != "n") else None
    if m and VOIR: print(f"   LiDAR {g} {e['type']}/{e['id']} ({p[0]:.0f}, {p[1]:.0f}) : {m[0]} points, h {m[1]:.1f}")
    if m and hl[0] <= m[1] <= hl[1]: src |= 2; h = float(np.clip(m[1] - .9, .7, 2.4)) if g == "slide" else m[1]
    if h_osm and profil is None: h, src = h_osm, (src & ~2) | 4
    sieges = 0
    if g in ("swing", "springy"):
        try: sieges = int(t.get("seats", 0)) or (int(t.get("seats:baby", 0)) if g == "swing" else 0)      # `seats` est le nombre total de sièges ; `seats:baby` en est une part
        except ValueError: pass
        if g == "swing" and sieges: L = max(2.4, 1.2 * sieges + .8)
        if g == "springy" and sieges > 1: L = 1.6
    try: ages = "-".join(str(int(float(t[k]))) if k in t else "" for k in ("min_age", "max_age")); ages = "" if ages == "-" else ages
    except ValueError: ages = ""
    q = [GENRES.index(g), A1(x), A1(y), A2(sol(x, y)[0]), A2((cap + math.pi) % (2 * math.pi) - math.pi), sens, A1(L), A1(l), A1(h), src, sieges if g in ("swing", "springy") else A2(dz), {"wood": 1, "metal": 2}.get(t.get("material"), 0), ages, THEMES.get(t.get("playground:theme"), "") or t.get("name", "")]
    if trace_loc or profil: q.append(trace_loc or profil)
    else:
        while q and q[-1] in (0, "", 0.): q.pop()                                      # les zéros de fin de ligne sont ôtés
    jeux.append(q)

# ---------------------------------------------------------------- 2. les sols en contour
def nappe(pol, x, y, z, pas=3.):
    """Le contour découpé en triangles d'un pas de côté au plus, chaque sommet à l'altitude du sol : (sommets [dx, dy, dz…], triangles [i, j, k…])."""
    x0, y0, x1, y1 = pol.bounds; S = {}; T = []
    for cx in np.arange(math.floor(x0 / pas) * pas, x1, pas):
        for cy in np.arange(math.floor(y0 / pas) * pas, y1, pas):
            c = pol.intersection(shapely.box(cx, cy, cx + pas, cy + pas))
            for part in (c.geoms if hasattr(c, "geoms") else [c]):
                if part.geom_type != "Polygon" or part.area < .02: continue
                for tr in shapely.constrained_delaunay_triangles(part).geoms:
                    k = np.array(tr.exterior.coords)[:3]
                    if (k[1, 0] - k[0, 0]) * (k[2, 1] - k[0, 1]) - (k[1, 1] - k[0, 1]) * (k[2, 0] - k[0, 0]) < 0: k = k[::-1]      # tournés dans le sens direct : la face en haut
                    T += [S.setdefault((round(a, 2), round(b, 2)), len(S)) for a, b in k]
    V = np.array(list(S)); zs = sol(V[:, 0], V[:, 1]); return [v for (a, b), c in zip(V, zs) for v in (A2(a - x), A2(b - y), A2(c - z))], T


sols = []; ecart_s = collections.Counter(); deja = []
for e in E:
    t = e["tags"]
    if not (t.get("playground") == "sandpit" or ((t.get("leisure") == "playground" or "playground" in t or t.get("tourism") == "picnic_site") and t.get("surface"))) or e["type"] != "way": continue
    k = 0 if t.get("playground") == "sandpit" else SOLS.get(t["surface"]); p = place(e)
    if p is None or carre(*p) is None: ecart_s["hors des carrés livrés"] += 1; continue
    if k is None: ecart_s[f"revêtement « {t['surface']} » : le sol de la maquette le montre déjà"] += 1; continue
    if k == 4 and t.get("tourism") != "picnic_site" and t.get("leisure") != "playground": ecart_s["tracé de bois qui n'est pas une aire (passerelle, plots)"] += 1; continue
    if not ferme(e): ecart_s["tracé ouvert"] += 1; continue
    if dedans(t): ecart_s["à l'intérieur ou en étage"] += 1; continue
    pol = shapely.Polygon(trace(e)).buffer(0)
    if pol.geom_type != "Polygon" or pol.area < 2: ecart_s["contour invalide"] += 1; continue
    if sum(pol.intersection(BATI[i]).area for i in BATI_A.query(pol)) + sum(pol.intersection(ABRIS[i]).area for i in (ABRIS_A.query(pol) if ABRIS_A is not None else [])) > .4 * pol.area: ecart_s["sous un toit"] += 1; continue
    for d in deja: pol = pol.difference(d)                                            # un bac à sable dans une aire : pas deux nappes l'une sur l'autre
    if pol.geom_type != "Polygon" or pol.area < 2: ecart_s["recouvert par un autre sol"] += 1; continue
    deja.append(pol); c = pol.representative_point(); x, y = A1(c.x), A1(c.y); z = A2(sol(x, y)[0]); V, T = nappe(pol, x, y, z)
    if max(V[2::3]) - min(V[2::3]) > .4: V, T = nappe(pol, x, y, z, 1.5)              # sur un sol bosselé, des triangles deux fois plus petits pour le suivre
    gx, gy = np.meshgrid(np.arange(pol.bounds[0], pol.bounds[2], .8), np.arange(pol.bounds[1], pol.bounds[3], .8)); gx, gy = gx.ravel(), gy.ravel(); m = shapely.contains_xy(pol.buffer(-.5), gx, gy); gx, gy = gx[m], gy[m]
    nu = (dessus(gx, gy) - sol(gx, gy) < .6) if len(gx) else np.zeros(0, bool)        # là où la photo montre le sol, et non un arbre ou un jeu
    col = [int(v) for v in np.median(photo(carre(*p), gx[nu], gy[nu]), 0)] if nu.sum() >= 15 and nu.mean() >= .35 else None; ph = 1
    if col is None or sum(col) < 240: col = list(TEINTES[k]); ph = 0                  # sous les arbres ou dans leur ombre, la photo ne dit pas la teinte du sol
    sols.append([30 + k, x, y, z, round(pol.area), *col, ph, V, T])
    if VOIR: print(f"   sol {['bac à sable', 'sable', 'copeaux', 'caoutchouc', 'bois'][k]} {e['type']}/{e['id']} ({x:.0f}, {y:.0f}) {pol.area:.0f} m², sol de {min(V[2::3]) + z:.2f} à {max(V[2::3]) + z:.2f} m, teinte {col} ({'photo' if ph else 'type'}, {nu.mean() if len(nu) else 0:.0%} à découvert), {len(T) // 3} triangles")

# ---------------------------------------------------------------- 3. les aires de pique-nique
piques = []; ecart_p = collections.Counter()
for e in E:
    t = e["tags"]
    if t.get("tourism") != "picnic_site": continue
    p = place(e)
    if p is None or carre(*p) is None: ecart_p["hors des carrés livrés"] += 1; continue
    if dedans(t) or t.get("access") == "private": ecart_p["à l'intérieur ou privé"] += 1; continue
    if e["type"] != "node":
        pol = shapely.Polygon(trace(e)).buffer(2) if ferme(e) else None; n = int(sum(shapely.contains_xy(pol, TABLES[:, 0], TABLES[:, 1]))) if pol is not None else 0
        ecart_p["contour dont les tables sont déjà dessinées" if n else "contour sans table relevée : rien de sûr à y poser"] += 1; continue
    if t.get("leisure") == "picnic_table" or np.hypot(TABLES[:, 0] - p[0], TABLES[:, 1] - p[1]).min() < 10: ecart_p["table déjà dessinée à moins de 10 m"] += 1; continue
    if dans_bati(*p, 0) or sous_abri(*p): ecart_p["dans un bâtiment ou sous un toit vu au LiDAR"] += 1; continue
    if sur_chaussee(*p): ecart_p["sur une chaussée de la BD TOPO ou à moins de 2,5 m de son bord"] += 1; continue
    if any(math.hypot(q[1] - p[0], q[2] - p[1]) < 2 for q in piques): ecart_p["doubles"] += 1; continue
    piques.append([20, A1(p[0]), A1(p[1]), A2(sol(*p)[0]), 0, 0])

# ---------------------------------------------------------------- le bilan et l'écriture
par = collections.Counter(GENRES[q[0]] for q in jeux)
print(f"jeux : {len(JEUX)} dans le relevé, {len(jeux)} dessinés · " + ", ".join(f"{k} {v}" for k, v in par.most_common()))
print("   écartés :", dict(ecart)); print("   genres sans dessin type :", dict(sans_dessin))
S = collections.Counter(q[5] for q in jeux); talus = sum(len(q) > 14 and q[0] in (0, 10) for q in jeux)
print(f"   sens : {S[1] + S[4] + S[5] + S[9]} d'après le tracé ou le contour ({S[4] + S[9]} avec la pente du sol), {S[2]} dont le tracé donne l'axe mais pas le côté du départ, {S[6]} d'après la pente du sol, {S[3]} d'après le jeu voisin, {S[7]} le long de l'aire, {S[0] + S[8]} inconnus ({S[8]} le long d'un contour presque carré)")
print(f"   dimensions : {sum(len(q) > 9 and q[9] & 1 for q in jeux)} longueurs ou emprises d'OpenStreetMap, {sum(len(q) > 9 and q[9] & 2 > 0 for q in jeux)} hauteurs au LiDAR ({sum(refus_lidar.values())} refusées : {dict(refus_lidar)}), {sum(len(q) > 9 and q[9] & 4 > 0 for q in jeux)} hauteurs d'OpenStreetMap, le reste supposé · {talus} jeux couchés sur un talus ({sum(len(q) > 14 and q[0] == 10 for q in jeux)} rampes d'escalade)")
print(f"sols : {len(sols)} · " + ", ".join(f"{['bac à sable', 'sable', 'copeaux', 'caoutchouc', 'bois'][k]} {v}" for k, v in collections.Counter(q[0] - 30 for q in sols).items()) + f" · {sum(q[4] for q in sols)} m² · teinte : {sum(q[8] for q in sols)} de la photo, {sum(1 - q[8] for q in sols)} types · écartés : {dict(ecart_s)}")
print(f"pique-nique : {len(piques)} tables types · écartés : {dict(ecart_p)}")
if VOIR:
    for q in jeux: print("  ", GENRES[q[0]], q[1:14])
ecrit("aires", {"j": jeux, "p": piques, "s": sols}, f"· {len(jeux)} jeux, {len(sols)} sols, {len(piques)} aires de pique-nique")
