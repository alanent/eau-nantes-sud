"""Chantier « gens » : des figurants immobiles, là où des gens se tiennent vraiment (bancs, terrasses, terrains de sport, aires de jeux, tables de pique-nique, marchés, points de vue).
Personne aux arrêts de bus ni sur les quais de tram : la circulation de la page (circulation.js, « les gens qui attendent aux arrêts ») y dessine déjà des personnes, selon l'heure et les horaires.
    .venv/bin/python -I app/scripts/ajouts/gens.py      écrit app/site/jumeau/couches/ajouts/gens.json
Ce sont des personnages IMAGINÉS : seule leur place suit un relevé. Rien n'est téléchargé ; le script lit :
  - OpenStreetMap (data/jumeau/brut/mobilier/) : aires de jeux (osm.json), marchés et points de vue (osm_lieux.json) ;
  - le mobilier DÉJÀ DESSINÉ par la page (app/site/jumeau/mobilier/<carré>_osm.bin, écrit par jumeau_mobilier.py à partir d'osm.json et d'osm_vie.json) : bancs, tables, terrasses.
    On s'assoit donc sur le banc tel qu'il est dessiné (même place, même sens : celui de l'étiquette « direction » quand elle existe, sinon face à la rue) ;
  - les terrains et les jeux déjà dessinés (couches/objets.json, écrits par jumeau_objets.py à partir d'osm_plat.json) : les joueurs se placent dans le repère du terrain, sur sa dalle ;
  - les chaussées et les rails de la BD TOPO (jumeau_circulation.py), les tabliers des ponts et l'eau de la maquette (tuiles/ile/), les arbres et les buissons dessinés (tuiles/<carré>/arbres.json) : personne n'y est posé.
Tirages au sort reproductibles : la graine de chaque lieu vient de sa place (au décimètre) ; relancer le script redonne le même fichier.
Écartés, assis ou debout : hors des carrés livrés, dans un bâtiment ou contre son mur, dans l'eau ou un bassin, sur ou sous un pont de la maquette, dans un creux (sol plus bas de 1,5 m que le sol à 2 m : place mal relevée, pied de quai),
sur la chaussée (les voitures de la page y roulent : un banc relevé sur la chaussée reste vide), sur les rails, sur un meuble dessiné plus de 30 cm au-dessus ou au-dessous du sol à cet endroit (terrasse en pente), à moins de 0,55 m d'un autre figurant.
Écartés de plus, debout : en pente raide, sur une marche ou au bord d'un mur (plus de 20 cm de dénivelé à 60 cm), à moins de 1,5 m de l'eau, dans un meuble, une voiture, un tronc ou un buisson dessinés, contre un obstacle vu au LiDAR (mur, jeu, poteau), là où le sol dessiné par la page (data/jumeau/ile/<carré>/sol.npz) s'écarte de plus de 30 cm du MNT.
Altitude des pieds : celle du meuble dessiné pour qui est assis, de la dalle du terrain pour un joueur, du sol dessiné par la page pour qui est debout.
À la fin, node dessine les autres chantiers d'ajouts (app/site/jumeau/ajouts/*.js) et retire les figurants qui traversent un de leurs objets (jeu, armoire, arceau, véhicule…).
Une ligne du fichier : [x, y, altitude des pieds, cap en degrés (0 = vers l'est, sens inverse des aiguilles), taille en cm, pose, teinte du haut, du bas, de la peau, des cheveux, genre de lieu, nom du lieu ou 0 ; pour un marché, de plus : ses jours et ses heures en français, ou 0]."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, gzip, importlib.util, math, re, struct, subprocess, zlib
import shapely
from scipy.spatial import cKDTree

LIEUX = ["banc", "terrasse", "terrain de sport", "aire de jeux", "table de pique-nique", "marché", "point de vue"]; BANC, TERRASSE, TERRAIN, JEUX, TABLE, MARCHE, VUE = range(7)
POSES = ["debout", "assis", "en mouvement", "enfant debout", "enfant assis", "enfant en mouvement"]; DEBOUT, ASSIS, BOUGE, E_DEBOUT, E_ASSIS, E_BOUGE = range(6)
PART = {BANC: .21, TABLE: .14, TERRASSE: .50, TERRAIN: .42, JEUX: .38}      # la part des lieux de chaque genre qui reçoit des figurants (marchés et points de vue : tous)
NH, NB, NP, NC = 14, 8, 6, 7                                        # nombre de teintes de haut, de bas, de peau, de cheveux : les palettes sont dans ajouts/gens.js
TRI = {DEBOUT: 51, ASSIS: 53, BOUGE: 51, E_DEBOUT: 51, E_ASSIS: 53, E_BOUGE: 51}; MAXI = 78000      # triangles par pose (voir gens.js) ; le chantier doit rester sous 80 000
SITE = "app/site/jumeau/"; cle = lambda x, y: f"{round(x * 10)}:{round(y * 10)}"; hasard = lambda *k: np.random.default_rng(zlib.crc32(":".join(str(v) for v in k).encode()))


# ------------------------------------------------------------------ ce qui est déjà dessiné, et où l'on ne se tient pas
def mobilier():
    """Le mobilier que la page dessine : (sorte, x, y, altitude, angle du long côté), dans le repère de la page."""
    out = []
    for n in LIVRES:
        c = CADRES[n]; ox, oy = (c[0] + c[2]) / 2 - O[0], (c[1] + c[3]) / 2 - O[1]
        for f in (f"{SITE}mobilier/{n}_osm.bin", f"{SITE}mobilier/{n}.bin"):
            if not os.path.exists(f): continue
            b = gzip.decompress(open(f, "rb").read()); t = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + t]); o = 4 + t; col = {}
            for k, ty, m in h["cols"]:
                if ty == "d": o += 3 * m
                else: col[k] = np.frombuffer(b, ty, m, o); o += col[k].nbytes
                o += -o % 4
            out += [(h["types"][k], x / 100 + ox, -z / 100 + oy, y / 100, a / 256 * 2 * math.pi) for k, x, y, z, a in zip(col["k"], col["x"], col["y"], col["z"], col["a"])]
    return out


MOB = mobilier(); OBJ = json.load(open(SITE + "couches/objets.json"))
de = lambda sorte: [(x, y, z, a) for k, x, y, z, a in MOB if k == sorte]
# encombrement de ce qui est dessiné : (demi-longueur, demi-largeur) d'un rectangle tourné, ou un rayon ; les dalles de quai ne gênent pas
GABARIT = {"voiture": (2.2, 1.0), "abri": (1.95, .95), "abri_velos": (2.6, 1.2), "toilettes": (1.75, 1.15), "conteneur": (.8, .75), "kiosque": (1.6, 1.6), "station_velo": (3.7, .4), "banc": (1.0, .4), "table": (1.0, .95), "terrasse": (2.3, .9), "fontaine": 2.4, "manege": 4.9, "colonne": .9, "quai": None}
GENE = [(x, y, a, GABARIT.get(k, .3)) for k, x, y, z, a in MOB if GABARIT.get(k, .3) is not None]
GENE += [(q[0], q[1], q[3], (q[4] / 2 + .1, q[5] / 2 + .1)) for q in OBJ.get("jeux", [])] + [(q["x"], q["y"], 0., 1.2) for q in OBJ.get("oeuvres", [])] + [(q[0], q[1], 0., .35) for q in OBJ.get("poteaux", [])]
ILE = json.load(open(SITE + "tuiles/ile/ile.json"))
for n in LIVRES:                                                    # les arbres dessinés : leur tronc ; les buissons et les haies : leur emprise
    f = f"{SITE}tuiles/{n}/arbres.json"
    if not os.path.exists(f): continue
    a = json.load(open(f)); o = ILE["carres"][n]["o"]; c = CADRES[n]; assert abs(o[0] - (c[0] + c[2]) / 2 + O[0]) < 1 and abs(o[1] - (c[1] + c[3]) / 2 + O[1]) < 1, n
    GENE += [(q[0] + o[0], q[1] + o[1], 0., min(max(q[4] * .8, .4), 1.5) if a["types"][q[5]] in ("buisson", "haie") else .3) for q in a["a"]]
AG = cKDTree(np.array([q[:2] for q in GENE]))


def gene(x, y, m=.3):
    """Vrai si le point est dans un meuble, une voiture, un jeu, une œuvre, un tronc ou un buisson déjà dessinés (à `m` mètres près)."""
    for i in AG.query_ball_point((x, y), 6.):
        X, Y, a, g = GENE[i]; dx, dy = x - X, y - Y
        if isinstance(g, tuple):
            if abs(dx * math.cos(a) + dy * math.sin(a)) < g[0] + m and abs(-dx * math.sin(a) + dy * math.cos(a)) < g[1] + m: return True
        elif math.hypot(dx, dy) < g + m: return True
    return False


_s = importlib.util.spec_from_file_location("jci", "app/scripts/jumeau_circulation.py"); JC = importlib.util.module_from_spec(_s); sys.dont_write_bytecode = True; _s.loader.exec_module(JC)
CH = np.array([shapely.LineString(q["p"][:, :2] - O).buffer(q["w"] / 2, quad_segs=3) for q in JC.rues(200) if q["pos"] == 0 and q["cl"] < 4 and q["v"] > 0]); ACH = shapely.STRtree(CH)      # les chaussées où roulent les voitures
RAILS = np.array([shapely.LineString(c[:, :2] - O) for c, *_ in JC.rails()]); AR = shapely.STRtree(RAILS)
pres = lambda A, L, x, y, m: any(L[i].distance(shapely.Point(x, y)) <= m for i in A.query(shapely.Point(x, y).buffer(m + .01)))
chaussee = lambda x, y, m=.25: pres(ACH, CH, x, y, m); rails = lambda x, y, m=1.7: pres(AR, RAILS, x, y, m)
_t = ILE["tabliers"]; PONT = shapely.union_all([shapely.Polygon([p[:2], p[2:4], q[2:4], q[:2]]).buffer(0) for t in _t for p, q in zip(t, t[1:])]).buffer(.6); shapely.prepare(PONT)
_e = json.load(open(SITE + "tuiles/ile/eau.json")); _b = [shapely.Polygon(np.array(q["t"]).reshape(-1, 2)).buffer(0) for q in OBJ.get("bassins", []) + [q for q in OBJ.get("terrains", []) if q["g"] == "swimming_pool"] if q.get("t")]
EAU = shapely.union_all([shapely.make_valid(shapely.Polygon(p[0], p[1:])) for g in [_e, *_e["hauts"]] for p in g["polygones"]] + _b); shapely.prepare(EAU)
CONS = np.array([shapely.Polygon(np.array(q[5]).reshape(-1, 2)).buffer(0) for q in OBJ.get("abris", [])]); ACO = shapely.STRtree(CONS)      # les constructions que le LiDAR voit hors des emprises, dessinées en volumes pleins
ROND = np.array([(0, 0)] + [(d * math.cos(k * math.pi / 4), d * math.sin(k * math.pi / 4)) for d in (2., .6) for k in range(8)])      # le point, huit points à 2 m (creux), huit à 60 cm (pente)

_SP = {}
def sol_page(x, y):
    """Le sol que la page dessine sous ce point (data/jumeau/ile/<carré>/sol.npz, celui que lit aussi jumeau_mobilier.py) : le plus haut des triangles qui le couvrent, ou None.
    Il s'écarte par endroits du MNT de quelques décimètres (maillage allégé) : un figurant debout se pose sur lui, pour ne paraître ni enterré ni en l'air."""
    n = carre(x, y)
    if n not in _SP:
        q = np.load(f"{D}{n}/sol.npz"); v = q["v"].astype(float); c = CADRES[n]; o = np.array([(c[0] + c[2]) / 2, (c[1] + c[3]) / 2])
        if abs(v[:, 0]).max() > 400: v[:, :2] -= o - O if abs(v[:, 0]).max() < 1e5 else o      # comme jumeau_mobilier.hauteurs : les sommets ramenés au centre du carré
        v[:, :2] += o - O; T = v[q["f"]].astype("f4"); _SP[n] = (T, T[:, :, 0].min(1), T[:, :, 0].max(1), T[:, :, 1].min(1), T[:, :, 1].max(1))
    T, x0, x1, y0, y1 = _SP[n]; T = T[(x0 <= x) & (x <= x1) & (y0 <= y) & (y <= y1)].astype(float)
    if not len(T): return None
    A, U, W = T[:, 0], T[:, 1], T[:, 2]; de = (U[:, 1] - W[:, 1]) * (A[:, 0] - W[:, 0]) + (W[:, 0] - U[:, 0]) * (A[:, 1] - W[:, 1]); ok = np.abs(de) > 1e-9; de = np.where(ok, de, 1.)
    a = ((U[:, 1] - W[:, 1]) * (x - W[:, 0]) + (W[:, 0] - U[:, 0]) * (y - W[:, 1])) / de; b = ((W[:, 1] - A[:, 1]) * (x - W[:, 0]) + (A[:, 0] - W[:, 0]) * (y - W[:, 1])) / de; m = ok & (a > -1e-6) & (b > -1e-6) & (a + b < 1 + 1e-6)
    return float((a * A[:, 2] + b * U[:, 2] + (1 - a - b) * W[:, 2])[m].max()) if m.any() else None


# ------------------------------------------------------------------ poser un figurant
gens = []; CASES = collections.defaultdict(list); ECART = collections.Counter(); ESSAIS = collections.Counter()


def refus(x, y, libre, lidar, sep, bord=.25, alt=None):
    """Pourquoi personne ne peut se tenir là (ou None), et l'altitude du sol (pour un figurant `libre`, celle du sol que la page dessine). `libre` : un figurant debout, qui ne tient pas à un meuble dessiné. `alt` : l'altitude du meuble qui le porte."""
    if carre(x, y) is None: return "hors des carrés livrés", None
    if dans_bati(x, y, bord) or (len(CONS) and pres(ACO, CONS, x, y, bord)): return "dans un bâtiment ou contre son mur", None
    p = shapely.Point(x, y)
    if EAU.contains(p): return "dans l'eau", None
    if PONT.contains(p): return "sur ou sous un pont", None
    s = sol(x + ROND[:, 0], y + ROND[:, 1])
    if not s[0] > -50: return "sol inconnu", None
    if np.nanmax(s[1:9]) - s[0] > 1.5: return "dans un creux (place mal relevée ou pied de quai)", None
    if chaussee(x, y, .25 if libre else 0.): return "sur la chaussée", None
    if rails(x, y, 1.7 if libre else 1.5): return "sur les rails", None
    if alt is not None and abs(alt - s[0]) > .3: return "sur un meuble dessiné trop haut ou trop bas pour le sol à cet endroit", None
    if libre:
        if np.nanmax(np.abs(s[9:] - s[0])) > .2: return "en pente raide, sur une marche ou au bord d'un mur", None
        if EAU.distance(p) < 1.5: return "au bord de l'eau", None
        if gene(x, y): return "dans un meuble, une voiture, un jeu, un arbre ou un buisson dessinés", None
        if lidar and haut(x, y, r=.4, q=90., hmin=.45, hmax=2.6, mini=4) is not None: return "contre un obstacle vu au LiDAR", None
    i, j = int(x // 2), int(y // 2)
    if any(math.hypot(x - a, y - b) < sep for u in (i - 1, i, i + 1) for v in (j - 1, j, j + 1) for a, b in CASES[u, v]): return "à moins de %s m d'un autre figurant" % str(sep).replace(".", ","), None
    if libre:
        z = sol_page(x, y)
        if z is None or abs(z - s[0]) > .3: return "sur un sol que la page dessine à plus de 30 cm de celui du LiDAR", None
        return None, z
    return None, float(s[0])


def essai_(lieu, *a):
    """Comme refus, pour sonder une place avant d'y poser un groupe : le motif est compté parmi les essais."""
    m = refus(*a)[0]
    if m: ESSAIS[LIEUX[lieu], m] += 1
    return m


def tente(lieu, x, y, cap, pose, r, alt=None, nom=0, libre=False, lidar=False, sep=.55, taille=None, compte=True, bord=.25, plus=()):
    """Pose un figurant s'il peut se tenir là ; sinon note pourquoi. `alt` : l'altitude du meuble ou du terrain qui le porte (sinon le sol du LiDAR). `plus` : ce qui s'ajoute au bout de sa ligne."""
    if TRI[pose] + sum(TRI[q[5]] for q in gens) > MAXI: ECART[LIEUX[lieu], "plafond de triangles atteint"] += 1; return False
    m, s = refus(x, y, libre, lidar, sep, bord, None if lieu == TERRAIN else alt)      # la dalle d'un terrain a son propre niveau, parfois incliné : ses joueurs la suivent
    if m: (ECART if compte else ESSAIS)[LIEUX[lieu], m] += 1; return False
    enfant = pose >= E_DEBOUT; t = taille or (r.uniform(1.0, 1.3) if enfant else float(np.clip(r.normal(1.71, .085), 1.55, 1.9)))
    gens.append([round(x, 2), round(y, 2), round(s if alt is None else alt, 2), round(math.degrees(cap)) % 360, round(t * 100), pose, int(r.integers(NH)), int(r.integers(NB)), int(r.integers(NP)), int(r.integers(NC)), lieu, nom, *plus])
    CASES[int(x // 2), int(y // 2)].append((x, y)); return True


def choix(l, genre, part, mini=0):
    """Une part des lieux, carré par carré (pour que toute la maquette en reçoive), toujours les mêmes d'un lancement à l'autre. Chaque lieu commence par x, y."""
    par = collections.defaultdict(list); out = []
    for q in l:
        n = carre(q[0], q[1])
        if n is None: ECART[genre, "lieu hors des carrés livrés"] += 1
        else: par[n].append(q)
    for n in sorted(par):
        c = sorted(par[n], key=lambda q: zlib.crc32(f"{genre}:{cle(q[0], q[1])}".encode())); k = int(len(c) * part + zlib.crc32(f"{genre}:{n}".encode()) / 2 ** 32); out += c[:max(k, min(mini, len(c)))]
    return out


BANCS, TABLES, TERRASSES = (de(k) for k in ("banc", "table", "terrasse"))

# ------------------------------------------------------------------ points de vue : une ou deux personnes, tournées vers la vue (étiquette « direction », sinon la pente, sinon l'eau)
for e in osm("osm_lieux.json", tourism="viewpoint"):
    p = place(e); t = e["tags"]
    if p is None or carre(*p) is None: ECART["point de vue", "lieu hors des carrés livrés"] += 1; continue
    if str(t.get("level", "0")) not in ("0", ""): ECART["point de vue", "belvédère en hauteur (level ≠ 0) : son plancher n'est pas le sol"] += 1; continue
    r = hasard("vue", cle(*p)); az = np.arange(16) * math.pi / 8; s0 = float(sol(*p)[0]); bas = np.mean([sol(p[0] + d * np.cos(az), p[1] + d * np.sin(az)) for d in (12., 25., 40.)], 0)
    if str(t.get("direction", "")).replace(".", "").isdigit(): cap = math.pi / 2 - math.radians(float(t["direction"]))
    elif s0 - np.nanmin(bas) > 1.: cap = float(az[int(np.nanargmin(bas))])
    elif EAU.distance(shapely.Point(p)) < 150: v = shapely.get_coordinates(shapely.shortest_line(shapely.Point(p), EAU)); cap = math.atan2(v[1, 1] - v[0, 1], v[1, 0] - v[0, 0])
    else: cap = r.uniform(0, 2 * math.pi)
    n = 1 if r.random() < .4 else 2; faits = 0
    for essai in range(14):
        x, y = (p[0] + r.normal(0, .25 + .12 * essai), p[1] + r.normal(0, .25 + .12 * essai))
        if any(essai_(VUE, x + k * .37 * -math.sin(cap), y + k * .37 * math.cos(cap), True, True, .55) for k in ((-1, 1) if n == 2 else (0,))): continue
        faits = sum(tente(VUE, x + k * .37 * -math.sin(cap), y + k * .37 * math.cos(cap), cap + r.normal(0, .15), DEBOUT, r, nom=t.get("name") or 0, libre=True, lidar=True, compte=False) for k in ((-1, 1) if n == 2 else (0,))); break
    if not faits: ECART["point de vue", "aucune place libre autour du point relevé"] += 1

# ------------------------------------------------------------------ marchés : quelques personnes par petits groupes qui se font face, là où le marché est relevé
JOURS = {"Mo": "lundi", "Tu": "mardi", "We": "mercredi", "Th": "jeudi", "Fr": "vendredi", "Sa": "samedi", "Su": "dimanche"}
def jours(h):
    """« Th,Su 08:00-13:15 » (étiquette opening_hours d'OpenStreetMap) → « le jeudi et le dimanche, de 8 h à 13 h 15 » ; 0 si l'étiquette manque ou dit autre chose."""
    m = re.fullmatch(r"((?:Mo|Tu|We|Th|Fr|Sa|Su)(?:,(?:Mo|Tu|We|Th|Fr|Sa|Su))*) (\d\d):(\d\d)-(\d\d):(\d\d)", (h or "").strip())
    if not m: return 0
    j = [JOURS[k] for k in m[1].split(",")]; hm = lambda a, b: f"{int(a)} h" + ("" if b == "00" else " " + b)
    return "le " + (", le ".join(j[:-1]) + " et le " + j[-1] if len(j) > 1 else j[0]) + f", de {hm(m[2], m[3])} à {hm(m[4], m[5])}"


for e in osm("osm_lieux.json", amenity="marketplace"):
    p = place(e)
    if p is None or carre(*p) is None: ECART["marché", "lieu hors des carrés livrés"] += 1; continue
    if dans_bati(*p): ECART["marché", "marché couvert (dans un bâtiment)"] += 1; continue
    if (e["tags"].get("name") or "").upper().startswith("AMAP"): ECART["marché", "distribution de paniers (AMAP), pas un marché"] += 1; continue
    r = hasard("marche", cle(*p)); pol = shapely.Polygon(trace(e)).buffer(0) if ferme(e) else shapely.Point(p).buffer(9.); b = pol.bounds; nom = e["tags"].get("name") or 0; quand = jours(e["tags"].get("opening_hours")); faits = 0
    for g in range(int(r.integers(2, 4))):
        for essai in range(20):
            x, y = r.uniform(b[0], b[2]), r.uniform(b[1], b[3])
            if not pol.contains(shapely.Point(x, y)) or essai_(MARCHE, x, y, True, False, 1.6, .9): continue
            k = int(r.integers(1, 4)); a0 = r.uniform(0, 2 * math.pi); d = .0 if k == 1 else .48 if k == 2 else .58
            faits += sum(tente(MARCHE, x + d * math.cos(a0 + i * 2 * math.pi / k), y + d * math.sin(a0 + i * 2 * math.pi / k), (a0 + i * 2 * math.pi / k + math.pi + r.normal(0, .15)) if k > 1 else r.uniform(0, 2 * math.pi), E_DEBOUT if k == 3 and i == 2 and r.random() < .3 else DEBOUT, r, nom=nom, libre=True, lidar=True, compte=False, plus=(quand,)) for i in range(k)); break
    if not faits: ECART["marché", "aucune place libre autour du point relevé"] += 1

# ------------------------------------------------------------------ bancs : une ou deux personnes assises, tournées comme le banc dessiné
for X, Y, Z, a in choix(BANCS, "banc", PART[BANC], 1):
    r = hasard("banc", cle(X, Y)); deux = r.random() < .36; ux, uy, fx, fy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)      # le long du banc ; devant lui
    for k, m in enumerate([-.43, .43] if deux else [float(r.choice([-.48, 0., .48]))]):
        m += r.uniform(-.05, .05); d = -.06                          # le bassin un peu en arrière du milieu de l'assise
        tente(BANC, X + ux * m + fx * d, Y + uy * m + fy * d, a + math.pi / 2 + r.normal(0, .07), E_ASSIS if deux and k and r.random() < .15 else ASSIS, r, alt=Z, bord=.05)

# ------------------------------------------------------------------ tables de pique-nique : deux ou trois personnes attablées, face à la table
for X, Y, Z, a in choix(TABLES, "table", PART[TABLE]):
    r = hasard("table", cle(X, Y)); ux, uy, wx, wy = math.cos(a), math.sin(a), math.sin(a), -math.cos(a); pl = [(m, s) for s in (-1, 1) for m in (-.6, 0., .6)]; r.shuffle(pl)
    for m, s in pl[:int(r.integers(2, 4))]: tente(TABLE, X + ux * m + wx * s * .75, Y + uy * m + wy * s * .75, math.atan2(-s * wy, -s * wx) + r.normal(0, .06), E_ASSIS if r.random() < .2 else ASSIS, r, alt=Z, bord=.05)

# ------------------------------------------------------------------ terrasses : deux à quatre personnes sur les chaises dessinées, face à leur table
for X, Y, Z, a in choix(TERRASSES, "terrasse", PART[TERRASSE]):
    r = hasard("terrasse", cle(X, Y)); ux, uy, wx, wy = math.cos(a), math.sin(a), math.sin(a), -math.cos(a); n = int(r.integers(2, 5)); t0 = float(r.choice([-1.5, 1.5])); ch = [(.62, 0), (-.62, 0), (0, .62), (0, -.62)]; r.shuffle(ch); n0 = min(n, int(r.integers(2, 4)))
    pl = [(t0, *c) for c in ch[:n0]]; r.shuffle(ch); pl += [(-t0, *c) for c in ch[:n - n0]]
    for x0, ca, cb in pl:
        mx, mz = x0 + ca * 1.05, cb * 1.05; fx, fy = -(ca * ux + cb * wx) / .62, -(ca * uy + cb * wy) / .62      # vers le milieu de la table
        tente(TERRASSE, X + mx * ux + mz * wx, Y + mx * uy + mz * wy, math.atan2(fy, fx) + r.normal(0, .06), ASSIS, r, alt=Z)

# ------------------------------------------------------------------ terrains de sport : quelques joueurs, placés dans le repère du terrain dessiné, sur sa dalle
NOMS_T = {"soccer": "Terrain de football", "tennis": "Court de tennis", "basketball": "Terrain de basket", "multi": "Terrain multisports", "handball": "Terrain de handball", "rugby_union": "Terrain de rugby", "boules": "Terrain de boules", "table_tennis": "Table de ping-pong", "american_football": "Terrain de football américain"}
def dalle(q, x, y):
    """Le dessus d'un terrain en un point : sa pente (px, py) et son bombement (pc), comme terrain() dans objets.js."""
    u, v = x - q["x"], y - q["y"]; a, b, c = q.get("pc") or (0, 0, 0); return q["z"] + .07 + q.get("px", 0) * u + q.get("py", 0) * v + a * u * u + b * u * v + c * v * v


for q in choix([(q["x"], q["y"], q) for q in OBJ.get("terrains", []) if q["g"] == "pitch" and (q.get("s") or q.get("sp")) in NOMS_T and (q.get("L") or (q.get("s") or q["sp"]) in ("soccer", "multi", "boules"))], "terrain", PART[TERRAIN]):
    q = q[2]; r = hasard("terrain", cle(q["x"], q["y"])); sp = q["s"] or q["sp"]; nom = (q.get("n") or NOMS_T[sp]); jeunes = sp in ("multi", "basketball", "table_tennis") or (sp == "soccer" and q.get("L", 0) < 60)
    def joueur(x, y, cap, bouge=.6, sep=1.2):
        j = jeunes and r.random() < .35; return tente(TERRAIN, x, y, cap, (E_BOUGE if j else BOUGE) if r.random() < bouge else (E_DEBOUT if j else DEBOUT), r, alt=dalle(q, x, y), nom=nom, sep=sep, taille=r.uniform(1.25, 1.5) if j else None, compte=False)
    if "L" not in q:                                                # un terrain qui n'est pas un rectangle : trois joueurs tournés vers le même point
        pol = shapely.Polygon(np.array(q["t"]).reshape(-1, 2)).buffer(-1.5)
        if pol.is_empty: continue
        b = pol.bounds; pts = [p for p in zip(r.uniform(b[0], b[2], 60), r.uniform(b[1], b[3], 60)) if pol.contains(shapely.Point(p))]
        if pts:
            bx, by = pts[0]
            for x, y in [p for p in pts[1:] if 2 < math.hypot(p[0] - bx, p[1] - by) < 12][:3]: joueur(x, y, math.atan2(by - y, bx - x) + r.normal(0, .2))
        continue
    L, l, a = q["L"], q["l"], q["a"]; A, Bd = L / 2, l / 2; c, s = math.cos(a), math.sin(a); P = lambda u, v: (q["x"] + u * c - v * s, q["y"] + u * s + v * c); vers = lambda u, v, u1, v1: a + math.atan2(v1 - v, u1 - u)
    if sp == "table_tennis":
        if L >= 6: continue                                           # une aire de plusieurs tables, dessinée sans ses tables
        for k in (-1, 1): u, v = k * (1.37 + r.uniform(.55, .95)), r.uniform(-.45, .45); joueur(*P(u, v), vers(u, v, 0, 0) + r.normal(0, .1), .5, .6)
    elif sp == "tennis":
        k = 1 if L >= 30 and l >= 14 else min(L / 36, l / 18)
        for e in ((-1, 1) if r.random() < .75 else (-1, -1, 1, 1)): u, v = e * 11.885 * k * r.uniform(.7, 1.03), r.uniform(-3.6, 3.6) * k; joueur(*P(u, v), vers(u, v, 0, v * .3) + r.normal(0, .12), .7)
    elif sp == "boules":
        e = float(r.choice([-1, 1]))
        for _ in range(int(r.integers(2, 5))): u, v = e * (A - r.uniform(.3, min(2.5, A))), r.uniform(-1, 1) * max(0., Bd - .4); joueur(*P(u, v), vers(u, v, -e * A * .5, 0) + r.normal(0, .25), .1, .7)
    elif sp == "basketball" and 18 <= L <= 46 and l / L < .8:     # les paniers sont dessinés : une demi-partie sous l'un d'eux
        e = float(r.choice([-1, 1])); Ap = min(A - .3, 14)
        for _ in range(int(r.integers(3, 5))): u, v = e * (Ap - r.uniform(1.6, 7.)), r.uniform(-1, 1) * min(Bd - .6, 5.); joueur(*P(u, v), vers(u, v, e * (Ap - 1.2), 0) + r.normal(0, .2))
    else:                                                           # football, rugby, handball, multisports : des joueurs épars, tournés vers le ballon (qui n'est pas dessiné)
        n = 7 if L >= 85 else 5 if L >= 40 else int(r.integers(3, 5)); bu, bv = r.uniform(-.5, .5) * A, r.uniform(-.6, .6) * Bd
        if sp in ("soccer", "handball") and L >= 18: e = float(r.choice([-1, 1])); u, v = e * (A - 1.5), r.uniform(-1, 1); joueur(*P(u, v), vers(u, v, bu, bv), .0); n -= 1      # un gardien devant son but
        for _ in range(n):
            for essai in range(8):
                u, v = r.uniform(-1, 1) * max(0., A - 2.5), r.uniform(-1, 1) * max(0., Bd - 1.5)
                if math.hypot(u - bu, v - bv) > 1.5 and joueur(*P(u, v), vers(u, v, bu, bv) + r.normal(0, .25), .65, 2. if L >= 40 else 1.2): break

# ------------------------------------------------------------------ aires de jeux : deux ou trois enfants parmi les jeux, un ou deux adultes au bord, tournés vers eux
aires = []
for e in osm("osm.json", leisure="playground"):
    t = e["tags"]; p = place(e)
    if p is None: continue
    if t.get("access") in ("private", "no") or str(t.get("level", "0")) not in ("0", "") or t.get("indoor") == "yes": ECART["aire de jeux", "lieu privé, à l'étage ou à l'intérieur"] += 1; continue
    pol = shapely.Polygon(trace(e)).buffer(0) if ferme(e) else shapely.Point(p).buffer(5.)
    if pol.is_empty or pol.geom_type != "Polygon" or pol.area < 12: continue
    c = pol.representative_point() if not pol.contains(shapely.Point(p)) else shapely.Point(p)
    if dans_bati(c.x, c.y): ECART["aire de jeux", "lieu dans un bâtiment"] += 1; continue
    aires.append((c.x, c.y, pol))
for X, Y, pol in choix(aires, "aire de jeux", PART[JEUX]):
    r = hasard("jeux", cle(X, Y)); zone = pol.buffer(-.7); zone = pol if zone.is_empty else zone; b = zone.bounds; enf = []
    for _ in range(int(r.integers(2, 4))):
        for essai in range(16):
            x, y = r.uniform(b[0], b[2]), r.uniform(b[1], b[3])
            if zone.contains(shapely.Point(x, y)) and tente(JEUX, x, y, r.uniform(0, 2 * math.pi), E_BOUGE if r.random() < .6 else E_DEBOUT, r, libre=True, lidar=True, sep=.9, compte=essai == 15): enf.append((x, y)); break
    if not enf: continue
    ex, ey = np.mean(enf, 0); tour = zone.exterior if zone.geom_type == "Polygon" else max(zone.geoms, key=lambda g: g.area).exterior
    for _ in range(int(r.integers(1, 3))):
        for essai in range(16):
            p = tour.interpolate(r.uniform(0, tour.length)); x, y = p.x + r.normal(0, .2), p.y + r.normal(0, .2)
            if math.hypot(x - ex, y - ey) > 1.5 and tente(JEUX, x, y, math.atan2(ey - y, ex - x) + r.normal(0, .2), DEBOUT, r, libre=True, lidar=True, sep=.7, compte=essai == 15): break

# ------------------------------------------------------------------ les objets des autres chantiers d'ajouts : node les dessine, et l'on retire les figurants qui en traversent un
CHOCS = r"""
import {registerHooks} from "node:module"; import {pathToFileURL} from "node:url"; import fs from "node:fs";
const J = "app/site/jumeau/", u = f => pathToFileURL(f).href, dit = console.log; console.log = console.info = console.warn = () => {};
registerHooks({resolve(s, c, n) { return s === "three" ? {url: u(J + "lib/three.module.js"), shortCircuit: true} : n(s, c); }});
const F = await import(u(J + "formes.js")), g = JSON.parse(fs.readFileSync(0, "utf8")), cases = new Map(), R = .3, out = {}, vus = [];      // g : [x est, altitude des pieds, z sud] de chaque figurant
g.forEach((q, k) => { const c = Math.floor(q[0]) + ":" + Math.floor(q[2]); cases.has(c) ? cases.get(c).push(k) : cases.set(c, [k]); });
for (const nom of fs.readdirSync(J + "ajouts").filter(f => f.endsWith(".js") && f !== "gens.js" && f !== "liste.js").map(f => f.slice(0, -3)).sort()) {
  let mod, d, t; try { mod = await import(u(J + "ajouts/" + nom + ".js")); if (mod.NAPPE !== undefined) continue; d = JSON.parse(fs.readFileSync(J + "couches/ajouts/" + nom + ".json", "utf8")); t = F.tas(); mod.dessine({...t, debut: (q, ...a) => t.debut({q}, ...a)}, d, F); } catch (e) { continue; }      // un chantier qui flotte sur l'eau, ou qui ne se dessine pas : passé
  vus.push(nom); const P = t.P;
  for (const o of t.objets) for (let i = o.a * 9; i < o.b * 9; i += 9) {
    const X = [P[i], P[i + 3], P[i + 6]], Y = [P[i + 1], P[i + 4], P[i + 7]], Z = [P[i + 2], P[i + 5], P[i + 8]], x0 = Math.min(...X) - R, x1 = Math.max(...X) + R, z0 = Math.min(...Z) - R, z1 = Math.max(...Z) + R, y0 = Math.min(...Y), y1 = Math.max(...Y); let c = [];
    if ((x1 - x0) * (z1 - z0) > 900) { for (let k = 0; k < g.length; k++) c.push(k); } else for (let a = Math.floor(x0); a <= Math.floor(x1); a++) for (let b = Math.floor(z0); b <= Math.floor(z1); b++) c.push(...(cases.get(a + ":" + b) || []));
    c = c.filter(k => !(k in out) && g[k][0] > x0 && g[k][0] < x1 && g[k][2] > z0 && g[k][2] < z1 && y1 > g[k][1] + .25 && y0 < g[k][1] + 1.6); if (!c.length) continue;      // seuls comptent les triangles entre 25 cm et 1,6 m au-dessus des pieds
    const n = Math.min(200, Math.max(1, Math.ceil(Math.max(Math.hypot(X[1] - X[0], Y[1] - Y[0], Z[1] - Z[0]), Math.hypot(X[2] - X[1], Y[2] - Y[1], Z[2] - Z[1]), Math.hypot(X[0] - X[2], Y[0] - Y[2], Z[0] - Z[2])) / .15)));
    for (let a = 0; a <= n; a++) for (let b = 0; a + b <= n; b++) { const w = n - a - b, x = (X[0] * a + X[1] * b + X[2] * w) / n, y = (Y[0] * a + Y[1] * b + Y[2] * w) / n, z = (Z[0] * a + Z[1] * b + Z[2] * w) / n;
      for (const k of c) if (!(k in out) && Math.hypot(g[k][0] - x, g[k][2] - z) < R && y > g[k][1] + .25 && y < g[k][1] + 1.6) { let f = null; try { f = mod.fiche?.(o.o.q, F)?.titre; } catch (e) {} out[k] = nom + (f ? " : " + String(f).toLowerCase() : ""); } } } }
dit("CHOCS " + JSON.stringify({vus, out}));
"""
try:
    _r = subprocess.run(["node", "--input-type=module", "-e", CHOCS], input=json.dumps([[q[0], q[2], -q[1]] for q in gens]), capture_output=True, text=True, timeout=600)
    _c = json.loads(next(l for l in _r.stdout.splitlines() if l.startswith("CHOCS "))[6:]); chocs = {int(k): v for k, v in _c["out"].items()}
    for k, v in sorted(chocs.items()): ECART[LIEUX[gens[k][10]], f"dans un objet d'un autre chantier ({v})"] += 1
    gens = [q for k, q in enumerate(gens) if k not in chocs]; print("autres chantiers d'ajouts dessinés pour chercher les chocs :", ", ".join(_c["vus"]), f"· {len(chocs)} figurants retirés")
except Exception as e: print("ATTENTION : les chocs avec les autres chantiers n'ont pas pu être cherchés (node) :", type(e).__name__, str(e)[:200])

# ------------------------------------------------------------------ le fichier et le bilan
tri = sum(TRI[q[5]] for q in gens); par = collections.Counter(q[10] for q in gens); carres = collections.Counter(carre(q[0], q[1]) for q in gens)
print("figurants par genre de lieu :", " · ".join(f"{LIEUX[k]} {par[k]}" for k in range(len(LIEUX))))
print("poses :", " · ".join(f"{POSES[k]} {n}" for k, n in sorted(collections.Counter(q[5] for q in gens).items())), f"· tailles de {min(q[4] for q in gens)} à {max(q[4] for q in gens)} cm")
print(f"lieux relevés : {len(BANCS)} bancs, {len(TABLES)} tables, {len(TERRASSES)} terrasses, {len(aires)} aires de jeux · places : toutes relevées (OpenStreetMap), aucune mesurée ; personnages, tailles, teintes et postures : imaginés")
print(f"carrés : {len(carres)} sur {len(LIVRES)} ont des figurants, {max(carres.values())} au plus dans un carré ({max(carres, key=carres.get)}), médiane {int(np.median(list(carres.values())))}")
print("écartés pour de bon :"); [print(f"    {k[0]} : {k[1]} ({n})") for k, n in sorted(ECART.items())]
print("essais refusés, retirés au sort ailleurs :"); [print(f"    {g} : " + ", ".join(f"{m} ({n})" for (g_, m), n in sorted(ESSAIS.items()) if g_ == g)) for g in sorted({g for g, _ in ESSAIS})]
assert tri < 80000, tri
ecrit("gens", {"lisez_moi": "Écrit par app/scripts/ajouts/gens.py. Figurants IMAGINÉS : seule leur place suit un relevé (OpenStreetMap, © les contributeurs, ODbL). gens : [x est, y nord (m), altitude des pieds (m NGF), cap en degrés depuis l'est (sens inverse des aiguilles), taille en cm, pose, teinte du haut, du bas, de la peau, des cheveux, genre de lieu, nom du lieu ou 0 ; pour un marché, de plus : ses jours et ses heures, ou 0]. Personne aux arrêts de bus ni sur les quais de tram : la circulation de la page y dessine déjà les gens qui attendent.",
               "lieux": LIEUX, "poses": POSES, "gens": gens}, f"· {len(gens)} figurants · {tri} triangles prévus")
