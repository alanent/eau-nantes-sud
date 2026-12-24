"""Chantier « massifs » : les jardins et le végétal bas qu'OpenStreetMap a relevés, posés sur le sol du LiDAR.
    .venv/bin/python -I app/scripts/ajouts/massifs.py      écrit app/site/jumeau/couches/ajouts/massifs.json
Lit osm_parcs.json, osm.json, osm_clos.json et osm_ajouts.json (ou ses paquets osm_ajouts_<i>.json s'il n'est pas encore réuni), sans rien télécharger.
  m  massifs fleuris (landuse=flowerbed) : contour relevé, sol du LiDAR à chaque sommet, et par morceaux de 4 m (2 m puis 1 m sur les bosses et les marches) quand le sol n'est pas plan ;
     un morceau de 1 m que le sol traverse encore de plus de 35 cm (mur de soutènement, bord de bassin) n'est pas dessiné, et le massif entier est écarté si plus de 40 % de sa surface est dans ce cas ;
     plantes tirées au sort par le dessin
  b  jardinières et bacs (man_made=planter, barrier=planter) : place relevée, bac type tourné vers la façade la plus proche
  j  jardins potagers et familiaux (landuse=allotments) : contour relevé ; planches de culture SUPPOSÉES (4,5 m sur 1,5 m, en rangs dans le sens de la longueur du jardin), là où le LiDAR ne voit ni arbre ni cabanon,
     où la photo aérienne ne montre pas un revêtement clair (allée, dalle) et où d'autres planches tiennent à côté (pas de planche seule dans une trouée)
  v  vergers (landuse=orchard) : contour relevé ; les arbres vus au LiDAR sont déjà dans la maquette, de jeunes fruitiers SUPPOSÉS comblent les vides
  g  vignes (landuse=vineyard) : contour relevé, rangs supposés tous les 1,4 m
  a  arbustes isolés (natural=shrub) : place et espèce relevées ; hauteur : s = 1 mesurée (bosse isolée du MNS du LiDAR à moins de 1 m), s = 2 le LiDAR ne voit rien de plus de 50 cm sous un ciel dégagé (dessiné bas, 0,5 m supposé),
     s = 3 sous le houppier d'un arbre (1,2 m supposé), s = 0 végétation voisine que le LiDAR ne sépare pas (1,2 m supposé)
  k  kiosques de jardin (leisure=bandstand) : place relevée, hauteur du LiDAR (s = 1) ou 5 m supposés
Écartés : hors des carrés livrés, à l'intérieur ou sur un ouvrage, sur un pont de la maquette, dans l'eau, sous un toit, en double, déjà dessinés ailleurs (œuvre d'art, houppier du LiDAR, bâtiment).
Un contour que des bâtiments ou une nappe d'eau mordent est rogné.
Avec « essai-kiosque », garde aussi les kiosques hors des carrés livrés (pour regarder le dessin ; ne pas livrer ce fichier-là)."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, glob, importlib.util, math, shapely, shapely.ops
from shapely.geometry.polygon import orient
sys.dont_write_bytecode = True; _s = importlib.util.spec_from_file_location("jci", "app/scripts/jumeau_circulation.py"); JC = importlib.util.module_from_spec(_s); _s.loader.exec_module(JC)      # les ponts et les rues, comme velos.py
sys.path.insert(0, "app/scripts"); import jumeau_objets as JO      # les nappes d'eau, comme quais.py
TAB = JC.Tabliers(); EAUX = [(niv, pol) for _, niv, pol in JO.eaux()]      # les nappes de la maquette : (niveau fixe ou None pour la Loire et la Sèvre, polygone dans le repère de la page)
CHA = np.array([shapely.LineString(q["p"][:, :2] - O).buffer(q["w"] / 2, quad_segs=3) for q in JC.rues(200) if q["pos"] == 0 and q["cl"] < 4 and q["v"] > 0]); ACH = shapely.STRtree(CHA)      # les chaussées où roulent les voitures

PAS = 4.                              # côté des morceaux d'un grand massif (m) : le sol est relevé à chaque coin
PL, PW, PU, PV = 4.5, 1.5, 5.3, 2.4   # planche de culture type : longueur, largeur, pas en long et en travers (m)
CLAIR = 150                           # au-dessus de cette clarté (0 à 255), et sans couleur, la photo aérienne montre un revêtement et non de la terre
VOISINES = [(0, -2), (0, -1), (0, 1), (0, 2), (-1, 0), (1, 0), (-1, -1), (-1, 1), (1, -1), (1, 1)]      # les planches d'à côté, en travers et bout à bout
FICHIERS = ["osm_parcs.json", "osm.json", "osm_clos.json"] + (["osm_ajouts.json"] if os.path.exists(BRUT + "osm_ajouts.json") else sorted(os.path.basename(f) for f in glob.glob(BRUT + "osm_ajouts_*.json")))
n1 = lambda v: (lambda r: int(r) if r == int(r) else r)(round(float(v), 1) + 0.)
n2 = lambda v: (lambda r: int(r) if r == int(r) else r)(round(float(v), 2) + 0.)
bilan = collections.defaultdict(collections.Counter)


def tous(**tags):
    """Les éléments qui portent ces étiquettes, dans tous les relevés, sans double."""
    vus, out = set(), []
    for f in FICHIERS:
        for e in osm(f, **tags):
            if (e["type"], e["id"]) not in vus: vus.add((e["type"], e["id"])); out.append(e)
    return out


def refus(e, p):
    """La raison d'écarter un élément d'après sa place et ses étiquettes, ou None."""
    t = e["tags"]
    if p is None or carre(*p) is None: return "hors des carrés livrés"
    if t.get("indoor") in ("yes", "room") or t.get("location") in ("underground", "indoor", "roof") or str(t.get("level", "0")) != "0" or str(t.get("layer", "0")) != "0" or "bridge" in t or "tunnel" in t: return "à l'intérieur, en sous-sol ou sur un ouvrage"
    return None


def zsol(x, y, z0=None):
    """Le sol, sans trou : là où le relevé manque, l'altitude z0 (ou la médiane des autres points)."""
    z = sol(x, y); bon = np.isfinite(z) & (z > -100) & (z < 500)
    return np.where(bon, z, z0 if z0 is not None else (np.median(z[bon]) if bon.any() else 0.))


def a_l_eau(x, y):
    """Vrai si le point est dans une nappe de la maquette. Même si le sol du LiDAR y dépasse l'eau (une berge que le contour de la nappe recouvre) : la maquette creuse son terrain
    sous toute la nappe (cartes/jumeau/sol.py, « un fond un mètre sous leur propre niveau »), et l'objet posé à l'altitude du LiDAR y flotterait au-dessus de l'eau."""
    p = shapely.Point(x, y); return any(pol.contains(p) for niv, pol in EAUX)


def hors_eau(P):
    """(le contour moins les nappes de la maquette qui le mouillent : son plus grand morceau, sans trou ; vrai s'il a été rogné)."""
    rogne = False
    for niv, pol in EAUX:
        I = pol.intersection(P) if pol.intersects(P) else None
        if I is None or I.area < .3: continue
        Q = P.difference(pol.buffer(.3)); Q = max((g for g in getattr(Q, "geoms", [Q]) if g.geom_type == "Polygon"), key=lambda g: g.area, default=None)
        if Q is None or Q.area < .05: return None, True
        P = orient(shapely.Polygon(Q.exterior), 1.); rogne = True
    return P, rogne


def sur_pont(g):
    """Vrai si la forme (repère de la page) touche un tablier de pont de la maquette : sol() donne le sol SOUS le pont."""
    return bool(TAB.a.query(shapely.transform(g, lambda p: p + O), predicate="intersects").size)


def sur_chaussee(x, y, marge=.5):
    """Vrai si le point est sur une chaussée de la maquette, à plus de `marge` mètres de son bord."""
    p = shapely.Point(x, y); return any(CHA[i].contains(p) and CHA[i].exterior.distance(p) > marge for i in ACH.query(p))


def polygone(e):
    """Le contour fermé d'un élément (sens direct, sans croisement), ou None."""
    if not ferme(e): return None
    P = shapely.Polygon(trace(e))
    if not P.is_valid: P = max((g for g in getattr(shapely.make_valid(P), "geoms", [shapely.make_valid(P)]) if g.geom_type == "Polygon"), key=lambda g: g.area, default=None)
    if P is None or P.area < .05: return None
    P = P.simplify(.03); return orient(shapely.Polygon(P.exterior), 1.)


def part_bati(P):
    """Part de la surface du contour couverte par les bâtiments de la carte."""
    A, G = batiments(); return sum(G[i].intersection(P).area for i in A.query(P) if G[i].intersects(P)) / P.area


def degage(P):
    """Le contour moins les bâtiments qui mordent dessus : son plus grand morceau, sans trou."""
    A, G = batiments(); k = [G[i] for i in A.query(P) if G[i].intersects(P)]
    if not k: return P
    Q = P.difference(shapely.union_all(k).buffer(.05)); Q = max((g for g in getattr(Q, "geoms", [Q]) if g.geom_type == "Polygon"), key=lambda g: g.area, default=None)
    return orient(shapely.Polygon(Q.exterior), 1.) if Q is not None and Q.area > .05 else P


def ecart_plan(g, z0):
    """De combien le sol s'écarte (m) du plan qui passe au mieux par les coins du polygone : aux coins eux-mêmes, au centre et à mi-chemin de chaque coin."""
    c = np.array(g.exterior.coords)[:-1]; m = np.array([g.centroid.x, g.centroid.y]); t = np.r_[c, [m], (c + m) / 2]; z = zsol(t[:, 0], t[:, 1], z0); n = len(c)
    k = np.linalg.lstsq(np.c_[c - m, np.ones(n)], z[:n], rcond=None)[0]; return float(np.abs(np.c_[t - m, np.ones(len(t))] @ k - z).max())


def morceaux(P, z0):
    """(morceaux, surface non dessinée) : le contour découpé par un quadrillage de PAS mètres, recoupé en cases de 2 m puis de 1 m là où le sol s'écarte de plus de 15 cm du plan des coins.
    Une case de 1 m que le sol traverse encore de plus de 35 cm est un mur de soutènement, un bord de bassin ou une marche : elle n'est pas dessinée (la terre n'y grimperait qu'en rampe)."""
    b = P.bounds; out = []; perdu = [0.]
    def case(x, y, s):
        q = P.intersection(shapely.box(x, y, x + s, y + s)); G = [orient(g, 1.) for g in getattr(q, "geoms", [q]) if g.geom_type == "Polygon" and g.area > .02]; E = [ecart_plan(g, z0) for g in G]
        if s > 1.2 and any(e > .15 for e in E):
            for i in (0, 1):
                for j in (0, 1): case(x + i * s / 2, y + j * s / 2, s / 2)
            return
        for g, e in zip(G, E):
            if e > .35: perdu[0] += g.area
            else: out.append(np.array(g.exterior.coords)[:-1])
    for i in range(math.floor(b[0] / PAS), math.ceil(b[2] / PAS)):
        for j in range(math.floor(b[1] / PAS), math.ceil(b[3] / PAS)): case(i * PAS, j * PAS, PAS)
    return out, perdu[0]


def suit(c, z0, fin=1.):
    """Le contour avec un sommet de plus au milieu de chaque côté dont le sol s'écarte de plus de 12 cm de la ligne droite, jusqu'à des côtés de `fin` mètre : la bordure suit le terrain."""
    c = [np.array(p, float) for p in c]; i = 0
    while i < len(c):
        a, b = c[i], c[(i + 1) % len(c)]
        if np.hypot(*(b - a)) > fin:
            t = np.array([0., .25, .5, .75, 1.]); p = a + t[:, None] * (b - a); z = zsol(p[:, 0], p[:, 1], z0)
            if np.abs(z - (z[0] + t * (z[-1] - z[0]))).max() > .12: c.insert(i + 1, (a + b) / 2); continue
        i += 1
    return np.array(c)


def surface(P, coupe=True):
    """(x, y, z du point de repère, contour à plat [dx, dy, dz…], morceaux ou 0, surface non dessinée) : tout est compté depuis le repère, au centimètre.
    Un contour de plus de 2 m n'est découpé en morceaux que si son sol s'écarte de plus de 10 cm d'un plan : sinon ses seuls sommets suffisent."""
    m = P.representative_point(); x0, y0 = round(m.x, 1), round(m.y, 1); z0 = round(float(zsol(x0, y0, 0.)[0]), 2); b = P.bounds
    grand = coupe and max(b[2] - b[0], b[3] - b[1]) > 2.
    if grand:
        g = np.mgrid[b[0]:b[2]:.5, b[1]:b[3]:.5].reshape(2, -1).T; g = np.r_[g[shapely.contains_xy(P, g[:, 0], g[:, 1])], np.array(shapely.segmentize(P, 2.).exterior.coords)]; z = zsol(g[:, 0], g[:, 1], z0)
        A = np.c_[g - [x0, y0], np.ones(len(g))]; grand = bool(np.abs(A @ np.linalg.lstsq(A, z, rcond=None)[0] - z).max() > .1)
    perdu = 0.
    def plat(c):
        c = np.round(c - [x0, y0], 2); c = c[np.r_[True, np.any(c[1:] != c[:-1], axis=1)]]; c = c[:-1] if len(c) > 1 and (c[0] == c[-1]).all() else c
        if len(c) < 3: return None
        z = zsol(c[:, 0] + x0, c[:, 1] + y0, z0); return [n2(v) for q in zip(c[:, 0], c[:, 1], z - z0) for v in q]
    if grand: mo, perdu = morceaux(P, z0); M = [q for q in (plat(c) for c in mo) if q]
    else: M = 0
    return x0, y0, z0, plat(suit(np.array(shapely.segmentize(P, PAS).exterior.coords)[:-1], z0) if grand else np.array(P.exterior.coords)[:-1]), M, n1(perdu)


def axe(P):
    """Le grand axe du contour (vecteur unité u, son travers v), sa longueur et sa largeur."""
    c = np.array(P.minimum_rotated_rectangle.exterior.coords); a, b = c[1] - c[0], c[2] - c[1]
    if np.linalg.norm(b) > np.linalg.norm(a): a, b = b, a
    u = a / (np.linalg.norm(a) or 1.); return u, np.array([-u[1], u[0]]), float(np.linalg.norm(a)), float(np.linalg.norm(b))


_arb = {}
def houppiers(n):
    """Les arbres déjà dans la maquette (un par houppier du LiDAR, tuiles/<carré>/arbres.json) : x, y, hauteur, rayon, dans le repère de la page."""
    if n not in _arb:
        f = f"app/site/jumeau/tuiles/{n}/arbres.json"; b = CADRES[n]; a = np.array([q[:5] for q in json.load(open(f))["a"]], float).reshape(-1, 5) if os.path.exists(f) else np.zeros((0, 5))
        _arb[n] = np.c_[a[:, 0] + (b[0] + b[2]) / 2 - O[0], a[:, 1] + (b[1] + b[3]) / 2 - O[1], a[:, 3], a[:, 4]]
    return _arb[n]


def arbre_pres(x, y):
    """(distance, hauteur, rayon) de l'arbre de la maquette le plus proche dans le même carré, ou (1e9, 0, 0)."""
    a = houppiers(carre(x, y))
    if not len(a): return 1e9, 0., 0.
    d = np.hypot(a[:, 0] - x, a[:, 1] - y); i = int(d.argmin()); return float(d[i]), float(a[i, 2]), float(a[i, 3])


def sous_houppier(x, y):
    """Vrai si le houppier d'un arbre de la maquette (même carré) couvre le point."""
    a = houppiers(carre(x, y)); return bool(len(a) and (np.hypot(a[:, 0] - x, a[:, 1] - y) < a[:, 3]).any())


DISQUE = np.array([(a, b) for a in np.arange(-1., 1.01, .25) for b in np.arange(-1., 1.01, .25) if a * a + b * b <= 1.01]); TOUR = np.array([(math.cos(k * math.pi / 8), math.sin(k * math.pi / 8)) for k in range(16)])
def vu(x, y):
    """Ce que le MNS du LiDAR (0,5 m) montre autour d'un point, au-dessus du sol : la hauteur au point, la plus grande à moins de 1 m, la plus grande sur le cercle de 1,75 m, et la part du cercle de 3 m où rien ne dépasse 50 cm.
    Une bosse à moins de 1 m, plus haute que tout le cercle de 1,75 m et entourée de sol nu à 3 m, est l'arbuste lui-même ; sinon on ne peut pas le séparer de ses voisins."""
    h = lambda g: dessus(x + g[:, 0], y + g[:, 1]) - zsol(x + g[:, 0], y + g[:, 1])
    return float(h(np.zeros((1, 2)))[0]), float(h(DISQUE).max()), float(h(1.75 * TOUR).max()), float((h(3. * TOUR) < .5).mean())


def cap_facade(x, y, portee=12.):
    """Le cap (radians, depuis l'est vers le nord) qui tourne un objet vers la façade la plus proche à moins de `portee` mètres, sinon 0."""
    A, G = batiments(); p = shapely.Point(x, y); k = [i for i in A.query(p.buffer(portee)) if G[i].distance(p) < portee]
    if not k: return 0.
    g = min((G[i] for i in k), key=lambda g: g.distance(p)); q = shapely.ops.nearest_points(p, g)[1]; return round(math.atan2(q.y - y, q.x - x), 2)


# ───────── massifs fleuris
M = []; B = bilan["massifs"]; ecart = []; perdus = 0.
for e in tous(landuse="flowerbed"):
    t = e["tags"]; P = polygone(e)
    if P is None: B["contour ouvert ou vide"] += 1; continue
    m = P.representative_point(); r = refus(e, (m.x, m.y))
    if r: B[r] += 1; continue
    if t.get("tourism") == "artwork": B["déjà dessiné comme œuvre d'art"] += 1; continue
    if dans_bati(m.x, m.y) or part_bati(P) > .5: B["sous un toit"] += 1; continue
    P, rogne = hors_eau(degage(P))
    if P is None: B["dans l'eau"] += 1; continue
    if sur_pont(P): B["sur un pont de la maquette"] += 1; continue
    x0, y0, z0, c, mo, perdu = surface(P)
    if c is None: B["contour ouvert ou vide"] += 1; continue
    if perdu > .4 * P.area or (mo != 0 and not mo): B["à cheval sur un mur, une fosse ou un talus raide pour plus de 40 % de leur surface : le sol n'y tient pas"] += 1; continue
    for q in mo or []:      # contrôle : le sol au milieu d'un morceau, comparé à la moyenne de ses coins
        a = np.array(q).reshape(-1, 3); ecart.append(float(zsol(x0 + a[:, 0].mean(), y0 + a[:, 1].mean(), z0)[0] - z0 - a[:, 2].mean()))
    M.append([x0, y0, z0, n1(P.area), t.get("name", ""), c, mo, perdu]); B["gardés"] += 1; B["dont découpés en morceaux"] += bool(mo); B["dont rognés par une nappe d'eau"] += rogne; B["dont une part sur un mur ou une marche, non dessinée"] += perdu > 0; perdus += perdu

# ───────── jardinières et bacs
BACS = []; B = bilan["bacs"]
for e in {(e["type"], e["id"]): e for e in tous(man_made="planter") + tous(barrier="planter")}.values():
    p = place(e); r = refus(e, p)
    if r: B[r] += 1; continue
    if dans_bati(*p): B["sous un toit"] += 1; continue
    if a_l_eau(*p) or sur_pont(shapely.Point(*p).buffer(.8)): B["sur un pont de la maquette ou dans l'eau"] += 1; continue
    if any(math.hypot(q[0] - p[0], q[1] - p[1]) < .8 for q in BACS): B["doubles"] += 1; continue
    P = polygone(e) if e["type"] == "way" else None; u, v, L, l = axe(P) if P is not None else (None, None, 1., 1.)
    BACS.append([n1(p[0]), n1(p[1]), n2(zsol(*p)[0]), round(math.atan2(u[1], u[0]), 2) if P is not None else cap_facade(*p), n1(min(L, 12.)), n1(min(l, 4.)), int(P is not None)]); B["gardés"] += 1

# ───────── jardins potagers et familiaux : planches supposées, là où rien ne dépasse au LiDAR
J = []; B = bilan["jardins"]; A_, G_ = batiments()
for e in tous(landuse="allotments"):
    t = e["tags"]; P = polygone(e)
    if P is None: B["contour ouvert ou vide"] += 1; continue
    m = P.representative_point(); r = refus(e, (m.x, m.y))
    if r: B[r] += 1; continue
    if part_bati(P) > .5: B["sous un toit"] += 1; continue
    x0, y0 = round(m.x, 1), round(m.y, 1); z0 = round(float(zsol(x0, y0, 0.)[0]), 2); u, v, L, l = axe(P); Pi = P.buffer(-.8); o = np.array(P.centroid.coords[0]); s = (np.array(P.exterior.coords) - o); cand = {}
    for i in range(math.floor((s @ u).min() / PU), math.ceil((s @ u).max() / PU) + 1):
        for j in range(math.floor((s @ v).min() / PV), math.ceil((s @ v).max() / PV) + 1):
            c = o + i * PU * u + j * PV * v; R = shapely.Polygon([c + a * PL / 2 * u + b * PW / 2 * v for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            if not Pi.contains(R) or carre(*c) is None: continue
            g = np.array([c + a * u + b * v for a in np.linspace(-PL / 2, PL / 2, 7) for b in np.linspace(-PW / 2, PW / 2, 4)]); zs = zsol(g[:, 0], g[:, 1], z0); h = dessus(g[:, 0], g[:, 1]) - zs
            if (h > .8).mean() > .1: B["planches écartées : arbre, haie ou cabanon vu au LiDAR"] += 1; continue
            if any(G_[k].intersects(R) for k in A_.query(R)): B["planches écartées : bâtiment"] += 1; continue
            if a_l_eau(*c) or sur_pont(R): B["planches écartées : eau ou pont"] += 1; continue
            za, zb = zsol(*(c - PL / 2 * u), z0)[0], zsol(*(c + PL / 2 * u), z0)[0]
            if abs(za - zb) > 1. or np.ptp(zs) > 1.2: B["planches écartées : talus"] += 1; continue
            k = photo(carre(*c), g[:, 0], g[:, 1]).astype(float)      # une allée, une dalle ou un toit bas : clair et sans couleur sur la photo aérienne (la terre sèche est plus sombre, l'herbe plus verte)
            if ((k.max(1) > CLAIR) & (np.ptp(k, axis=1) < 40)).mean() > .25: B["planches écartées : revêtement clair sur la photo aérienne (allée, dalle)"] += 1; continue
            cand[i, j] = [n1(c[0] - x0), n1(c[1] - y0), n2(za - z0), n2(zb - z0)]
    if len(cand) > 6:      # un potager est un groupe de planches : une planche seule dans une trouée entre les arbres n'en dit rien
        seules = [k for k in cand if sum((k[0] + a, k[1] + b) in cand for a, b in VOISINES) < 2]; B["planches écartées : seules dans une trouée"] += len(seules); [cand.pop(k) for k in seules]
    pl = [w for k in sorted(cand) for w in cand[k]]; libre = len(cand)
    if not libre: B["sans place libre pour une planche (tout est sous les arbres ou revêtu)"] += 1; continue
    J.append([x0, y0, z0, round(P.area), t.get("name", ""), round(math.atan2(u[1], u[0]), 3), pl]); B["gardés"] += 1; B["planches supposées"] += libre

# ───────── vergers : les houppiers du LiDAR sont déjà là ; de jeunes fruitiers supposés dans les vides
V = []; B = bilan["vergers"]
for e in tous(landuse="orchard"):
    t = e["tags"]; P = polygone(e)
    if P is None: B["contour ouvert ou vide"] += 1; continue
    m = P.representative_point(); r = refus(e, (m.x, m.y))
    if r: B[r] += 1; continue
    if part_bati(P) > .5: B["sous un toit"] += 1; continue
    P, rogne = hors_eau(degage(P))
    if P is None or sur_pont(P): B["sur un pont de la maquette ou dans l'eau"] += 1; continue
    x0, y0, z0, c, mo, perdu = surface(P); u, v, L, l = axe(P); o = np.array(P.centroid.coords[0]); a = houppiers(carre(m.x, m.y)); deja = int(sum(P.buffer(.5).contains(shapely.Point(q[0], q[1])) for q in a[(np.abs(a[:, 0] - m.x) < L + 5) & (np.abs(a[:, 1] - m.y) < L + 5)]))
    if l < 3.5: n = max(1, round(L / 3.)); cand = [o + (k - (n - 1) / 2) * (L / n) * u for k in range(n)]; Pi = P
    else: Pi = P.buffer(-1.2); cand = [o + i * 4.5 * u + j * 4.5 * v for i in range(-int(L / 9) - 1, int(L / 9) + 2) for j in range(-int(l / 9) - 1, int(l / 9) + 2)]
    fr = []
    for q in cand:
        if not Pi.contains(shapely.Point(*q)) or carre(*q) is None: continue
        d, ha, ra = arbre_pres(*q); zs = float(zsol(*q, z0)[0])
        if d < max(2.2, ra + .8) or dessus(*q)[0] - zs > 2.: continue      # un arbre de la maquette est déjà là
        fr += [n1(q[0] - x0), n1(q[1] - y0), n2(zs - z0)]
    V.append([x0, y0, z0, n1(P.area), t.get("produce", ""), c, mo, fr, deja, int(l < 3.5)]); B["gardés"] += 1; B["fruitiers supposés"] += len(fr) // 3; B["arbres de la maquette dans les vergers (non redessinés)"] += deja

# ───────── vignes : rangs supposés
VG = []; B = bilan["vignes"]
for e in tous(landuse="vineyard"):
    t = e["tags"]; P = polygone(e)
    if P is None: B["contour ouvert ou vide"] += 1; continue
    m = P.representative_point(); r = refus(e, (m.x, m.y))
    if r: B[r] += 1; continue
    if part_bati(P) > .5: B["sous un toit"] += 1; continue
    P, rogne = hors_eau(degage(P))
    if P is None or sur_pont(P): B["sur un pont de la maquette ou dans l'eau"] += 1; continue
    x0, y0, z0, c, mo, perdu = surface(P); u, v, L, l = axe(P); o = np.array(P.centroid.coords[0]); Pi = P.buffer(-.35); rg = []
    for j in range(-int(l / 1.4) - 1, int(l / 1.4) + 2):
        q = Pi.intersection(shapely.LineString([o + j * 1.4 * v - L * u, o + j * 1.4 * v + L * u]))
        for g in getattr(q, "geoms", [q]):
            if g.geom_type == "LineString" and g.length > 1.: (xa, ya), (xb, yb) = g.coords[0], g.coords[-1]; rg += [n1(xa - x0), n1(ya - y0), n2(zsol(xa, ya, z0)[0] - z0), n1(xb - x0), n1(yb - y0), n2(zsol(xb, yb, z0)[0] - z0)]
    if not rg: B["sans place pour un rang"] += 1; continue
    VG.append([x0, y0, z0, n1(P.area), t.get("name", ""), c, mo, rg]); B["gardés"] += 1; B["rangs supposés"] += len(rg) // 6

# ───────── arbustes isolés
AR = []; B = bilan["arbustes"]
for e in tous(natural="shrub"):
    t = e["tags"]; p = place(e); r = refus(e, p)
    if r: B[r] += 1; continue
    if dans_bati(*p): B["sous un toit"] += 1; continue
    d, ha, ra = arbre_pres(*p)
    if d < 1.5 or (ha <= 5. and d < ra + 1.) or (ha <= 8. and d < ra): B["déjà dans la maquette (houppier vu au LiDAR à moins de 1,5 m, petit houppier voisin, ou petit arbre dont le houppier couvre le point)"] += 1; continue
    if any(math.hypot(q[0] - p[0], q[1] - p[1]) < .8 for q in AR): B["doubles"] += 1; continue
    if a_l_eau(*p) or sur_pont(shapely.Point(*p).buffer(.8)): B["sur un pont de la maquette ou dans l'eau"] += 1; continue
    hp, hv, h2, libre = vu(*p)
    if hv < .5 and sur_chaussee(*p): B["sur la chaussée, où le LiDAR ne voit aucune plante"] += 1; continue
    if hp > 4.5 or sous_houppier(*p): s, h = 3, 1.2      # sous un houppier, le LiDAR mesure l'arbre, pas l'arbuste
    elif .5 <= hv <= 4.5 and hv >= h2 and libre >= .75: s, h = 1, hv      # une bosse isolée : c'est l'arbuste
    elif hv < .5 and haut(p[0], p[1], 1.25, q=95, hmin=.4, hmax=4.5, mini=4) is None: s, h = 2, .5      # rien ne dépasse : un arbuste bas, ou planté depuis le vol
    else: s, h = 0, 1.2      # de la végétation tout autour, ou des points épars (voiture, passant) : on ne sait pas
    AR.append([n1(p[0]), n1(p[1]), n2(zsol(*p)[0]), n1(h), s, t.get("species:fr") or t.get("species") or t.get("taxon") or t.get("genus") or ""]); B["gardés"] += 1
    B[("hauteur supposée (1,2 m) : végétation voisine", "hauteur mesurée au LiDAR", "hauteur supposée (0,5 m) : le LiDAR ne voit rien de plus de 50 cm", "hauteur supposée (1,2 m) : sous un houppier")[s]] += 1

# ───────── kiosques de jardin
K = []; B = bilan["kiosques"]
for e in tous(leisure="bandstand"):
    t = e["tags"]; p = place(e); r = refus(e, p)
    if r and not (r.startswith("hors") and "essai-kiosque" in sys.argv): B[r] += 1; continue
    if dans_bati(*p, .5): B["déjà un bâtiment de la maquette"] += 1; continue
    P = polygone(e) if e["type"] == "way" else None; z = float(zsol(*p)[0]); h = float(dessus(*p)[0]) - z; s = int(3. <= h <= 9.)
    K.append([n1(p[0]), n1(p[1]), n2(z), n1(math.sqrt(P.area / math.pi)) if P is not None else 3.5, int(P is not None), n1(h) if s else 5, s, t.get("name", "")]); B["gardés"] += 1

for k, b in bilan.items(): print(f"{k} : " + " · ".join(f"{a} {n}" for a, n in b.items()))
if ecart: e = np.abs(np.array(ecart)); print(f"sol des massifs découpés : {len(e)} morceaux, écart au milieu médian {np.median(e):.2f} m, 95 % sous {np.percentile(e, 95):.2f} m, le pire {e.max():.2f} m ; {perdus:.0f} m² sur un mur ou une marche, non dessinés")
ecrit("massifs", {"pl": [PL, PW], "m": M, "b": BACS, "j": J, "v": V, "g": VG, "a": AR, "k": K},
      f"· {len(M)} massifs ({sum(q[3] for q in M):.0f} m²) · {len(BACS)} bacs · {len(J)} jardins ({sum(len(q[6]) // 4 for q in J)} planches supposées) · {len(V)} vergers · {len(VG)} vignes · {len(AR)} arbustes · {len(K)} kiosques")
