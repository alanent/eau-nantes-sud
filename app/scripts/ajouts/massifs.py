"""Chantier « massifs » : les jardins et le végétal bas qu'OpenStreetMap a relevés, posés sur le sol du LiDAR.
    .venv/bin/python -I app/scripts/ajouts/massifs.py      écrit app/site/jumeau/couches/ajouts/massifs.json
Lit osm_parcs.json, osm.json, osm_clos.json et osm_ajouts.json (ou ses paquets osm_ajouts_<i>.json s'il n'est pas encore réuni), sans rien télécharger.
  m  massifs fleuris (landuse=flowerbed) : contour relevé, sol du LiDAR à chaque sommet, et par morceaux de 4 m (2 m sur les bosses) quand le sol d'un grand massif n'est pas plan ; plantes tirées au sort par le dessin
  b  jardinières et bacs (man_made=planter, barrier=planter) : place relevée, bac type tourné vers la façade la plus proche
  j  jardins potagers et familiaux (landuse=allotments) : contour relevé ; planches de culture SUPPOSÉES (4,5 m sur 1,5 m, en rangs dans le sens de la longueur du jardin), là où le LiDAR ne voit ni arbre ni cabanon
  v  vergers (landuse=orchard) : contour relevé ; les arbres vus au LiDAR sont déjà dans la maquette, de jeunes fruitiers SUPPOSÉS comblent les vides
  g  vignes (landuse=vineyard) : contour relevé, rangs supposés tous les 1,4 m
  a  arbustes isolés (natural=shrub) : place et espèce relevées, hauteur du LiDAR quand il la voit (s = 1), sinon 1,2 m supposé (s = 0)
  k  kiosques de jardin (leisure=bandstand) : place relevée, hauteur du LiDAR (s = 1) ou 5 m supposés
Écartés : hors des carrés livrés, à l'intérieur ou sur un ouvrage, sous un toit, en double, déjà dessinés ailleurs (œuvre d'art, houppier du LiDAR, bâtiment). Un contour que des bâtiments mordent est rogné.
Avec « essai-kiosque », garde aussi les kiosques hors des carrés livrés (pour regarder le dessin ; ne pas livrer ce fichier-là)."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, glob, math, shapely, shapely.ops
from shapely.geometry.polygon import orient

PAS = 4.                              # côté des morceaux d'un grand massif (m) : le sol est relevé à chaque coin
PL, PW, PU, PV = 4.5, 1.5, 5.3, 2.4   # planche de culture type : longueur, largeur, pas en long et en travers (m)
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


def morceaux(P, z0):
    """Le contour découpé par un quadrillage de PAS mètres, recoupé en cases de 2 m là où le sol se bombe ou se creuse de plus de 15 cm : des polygones simples dont chaque sommet aura son altitude."""
    b = P.bounds; out = []
    def case(x, y, s):
        q = P.intersection(shapely.box(x, y, x + s, y + s)); G = [orient(g, 1.) for g in getattr(q, "geoms", [q]) if g.geom_type == "Polygon" and g.area > .02]
        if s > 2.5 and any(abs(zsol(g.centroid.x, g.centroid.y, z0)[0] - zsol(*np.array(g.exterior.coords)[:-1].T, z0).mean()) > .15 for g in G):
            for i in (0, 1):
                for j in (0, 1): case(x + i * s / 2, y + j * s / 2, s / 2)
        else: out.extend(np.array(g.exterior.coords)[:-1] for g in G)
    for i in range(math.floor(b[0] / PAS), math.ceil(b[2] / PAS)):
        for j in range(math.floor(b[1] / PAS), math.ceil(b[3] / PAS)): case(i * PAS, j * PAS, PAS)
    return out


def surface(P, coupe=True):
    """(x, y, z du point de repère, contour à plat [dx, dy, dz…], morceaux ou 0) : tout est compté depuis le repère, au centimètre.
    Un contour de plus de 6 m n'est découpé en morceaux que si son sol s'écarte de plus de 10 cm d'un plan : sinon ses seuls sommets suffisent."""
    m = P.representative_point(); x0, y0 = round(m.x, 1), round(m.y, 1); z0 = round(float(zsol(x0, y0, 0.)[0]), 2); b = P.bounds
    grand = coupe and max(b[2] - b[0], b[3] - b[1]) > 6.
    if grand:
        g = np.mgrid[b[0]:b[2]:1., b[1]:b[3]:1.].reshape(2, -1).T; g = np.r_[g[shapely.contains_xy(P, g[:, 0], g[:, 1])], np.array(shapely.segmentize(P, 2.).exterior.coords)]; z = zsol(g[:, 0], g[:, 1], z0)
        A = np.c_[g - [x0, y0], np.ones(len(g))]; grand = bool(np.abs(A @ np.linalg.lstsq(A, z, rcond=None)[0] - z).max() > .1)
    if grand: P = shapely.segmentize(P, PAS)
    def plat(c):
        c = np.round(c - [x0, y0], 2); c = c[np.r_[True, np.any(c[1:] != c[:-1], axis=1)]]; c = c[:-1] if len(c) > 1 and (c[0] == c[-1]).all() else c
        if len(c) < 3: return None
        z = zsol(c[:, 0] + x0, c[:, 1] + y0, z0); return [n2(v) for q in zip(c[:, 0], c[:, 1], z - z0) for v in q]
    M = [q for q in (plat(c) for c in morceaux(P, z0)) if q] if grand else 0
    return x0, y0, z0, plat(np.array(P.exterior.coords)[:-1]), M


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


def cap_facade(x, y, portee=12.):
    """Le cap (radians, depuis l'est vers le nord) qui tourne un objet vers la façade la plus proche à moins de `portee` mètres, sinon 0."""
    A, G = batiments(); p = shapely.Point(x, y); k = [i for i in A.query(p.buffer(portee)) if G[i].distance(p) < portee]
    if not k: return 0.
    g = min((G[i] for i in k), key=lambda g: g.distance(p)); q = shapely.ops.nearest_points(p, g)[1]; return round(math.atan2(q.y - y, q.x - x), 2)


# ───────── massifs fleuris
M = []; B = bilan["massifs"]; ecart = []
for e in tous(landuse="flowerbed"):
    t = e["tags"]; P = polygone(e)
    if P is None: B["contour ouvert ou vide"] += 1; continue
    m = P.representative_point(); r = refus(e, (m.x, m.y))
    if r: B[r] += 1; continue
    if t.get("tourism") == "artwork": B["déjà dessiné comme œuvre d'art"] += 1; continue
    if dans_bati(m.x, m.y) or part_bati(P) > .5: B["sous un toit"] += 1; continue
    P = degage(P); x0, y0, z0, c, mo = surface(P)
    if c is None: B["contour ouvert ou vide"] += 1; continue
    for q in mo or []:      # contrôle : le sol au milieu d'un morceau, comparé à la moyenne de ses coins
        a = np.array(q).reshape(-1, 3); ecart.append(float(zsol(x0 + a[:, 0].mean(), y0 + a[:, 1].mean(), z0)[0] - z0 - a[:, 2].mean()))
    M.append([x0, y0, z0, n1(P.area), t.get("name", ""), c, mo]); B["gardés"] += 1; B["dont découpés en morceaux"] += bool(mo)

# ───────── jardinières et bacs
BACS = []; B = bilan["bacs"]
for e in {(e["type"], e["id"]): e for e in tous(man_made="planter") + tous(barrier="planter")}.values():
    p = place(e); r = refus(e, p)
    if r: B[r] += 1; continue
    if dans_bati(*p): B["sous un toit"] += 1; continue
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
    x0, y0 = round(m.x, 1), round(m.y, 1); z0 = round(float(zsol(x0, y0, 0.)[0]), 2); u, v, L, l = axe(P); Pi = P.buffer(-.8); o = np.array(P.centroid.coords[0]); s = (np.array(P.exterior.coords) - o); pl = []; libre = 0
    for i in range(math.floor((s @ u).min() / PU), math.ceil((s @ u).max() / PU) + 1):
        for j in range(math.floor((s @ v).min() / PV), math.ceil((s @ v).max() / PV) + 1):
            c = o + i * PU * u + j * PV * v; R = shapely.Polygon([c + a * PL / 2 * u + b * PW / 2 * v for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            if not Pi.contains(R): continue
            g = np.array([c + a * u + b * v for a in np.linspace(-PL / 2, PL / 2, 7) for b in np.linspace(-PW / 2, PW / 2, 4)]); zs = zsol(g[:, 0], g[:, 1], z0); h = dessus(g[:, 0], g[:, 1]) - zs
            if (h > .8).mean() > .1: B["planches écartées : arbre, haie ou cabanon vu au LiDAR"] += 1; continue
            if any(G_[k].intersects(R) for k in A_.query(R)): B["planches écartées : bâtiment"] += 1; continue
            za, zb = zsol(*(c - PL / 2 * u), z0)[0], zsol(*(c + PL / 2 * u), z0)[0]
            if abs(za - zb) > 1. or np.ptp(zs) > 1.2: B["planches écartées : talus"] += 1; continue
            pl += [n1(c[0] - x0), n1(c[1] - y0), n2(za - z0), n2(zb - z0)]; libre += 1
    if not libre: B["sans place libre pour une planche (tout est sous les arbres)"] += 1; continue
    J.append([x0, y0, z0, round(P.area), t.get("name", ""), round(math.atan2(u[1], u[0]), 3), pl]); B["gardés"] += 1; B["planches supposées"] += libre

# ───────── vergers : les houppiers du LiDAR sont déjà là ; de jeunes fruitiers supposés dans les vides
V = []; B = bilan["vergers"]
for e in tous(landuse="orchard"):
    t = e["tags"]; P = polygone(e)
    if P is None: B["contour ouvert ou vide"] += 1; continue
    m = P.representative_point(); r = refus(e, (m.x, m.y))
    if r: B[r] += 1; continue
    if part_bati(P) > .5: B["sous un toit"] += 1; continue
    P = degage(P); x0, y0, z0, c, mo = surface(P); u, v, L, l = axe(P); o = np.array(P.centroid.coords[0]); a = houppiers(carre(m.x, m.y)); deja = int(sum(P.buffer(.5).contains(shapely.Point(q[0], q[1])) for q in a[(np.abs(a[:, 0] - m.x) < L + 5) & (np.abs(a[:, 1] - m.y) < L + 5)]))
    if l < 3.5: n = max(1, round(L / 3.)); cand = [o + (k - (n - 1) / 2) * (L / n) * u for k in range(n)]; Pi = P
    else: Pi = P.buffer(-1.2); cand = [o + i * 4.5 * u + j * 4.5 * v for i in range(-int(L / 9) - 1, int(L / 9) + 2) for j in range(-int(l / 9) - 1, int(l / 9) + 2)]
    fr = []
    for q in cand:
        if not Pi.contains(shapely.Point(*q)): continue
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
    P = degage(P); x0, y0, z0, c, mo = surface(P); u, v, L, l = axe(P); o = np.array(P.centroid.coords[0]); Pi = P.buffer(-.35); rg = []
    for j in range(-int(l / 1.4) - 1, int(l / 1.4) + 2):
        q = Pi.intersection(shapely.LineString([o + j * 1.4 * v - L * u, o + j * 1.4 * v + L * u]))
        for g in getattr(q, "geoms", [q]):
            if g.geom_type == "LineString" and g.length > 1.: (xa, ya), (xb, yb) = g.coords[0], g.coords[-1]; rg += [n1(xa - x0), n1(ya - y0), n2(zsol(xa, ya, z0)[0] - z0), n1(xb - x0), n1(yb - y0), n2(zsol(xb, yb, z0)[0] - z0)]
    VG.append([x0, y0, z0, n1(P.area), t.get("name", ""), c, mo, rg]); B["gardés"] += 1; B["rangs supposés"] += len(rg) // 6

# ───────── arbustes isolés
AR = []; B = bilan["arbustes"]
for e in tous(natural="shrub"):
    t = e["tags"]; p = place(e); r = refus(e, p)
    if r: B[r] += 1; continue
    if dans_bati(*p): B["sous un toit"] += 1; continue
    d, ha, ra = arbre_pres(*p)
    if d < 1.5 or (ha <= 5. and d < ra + 1.): B["déjà dans la maquette (houppier vu au LiDAR à moins de 1,5 m, ou petit houppier voisin)"] += 1; continue
    if any(math.hypot(q[0] - p[0], q[1] - p[1]) < .8 for q in AR): B["doubles"] += 1; continue
    z = float(zsol(*p)[0]); h = float(dessus(*p)[0]) - z; s = int(.4 <= h <= 4. and d > ra)      # sous un grand houppier, le LiDAR mesure l'arbre, pas l'arbuste
    AR.append([n1(p[0]), n1(p[1]), n2(z), n1(h) if s else 1.2, s, t.get("species:fr") or t.get("species") or t.get("taxon") or t.get("genus") or ""]); B["gardés"] += 1; B["hauteur mesurée au LiDAR" if s else "hauteur supposée"] += 1

# ───────── kiosques de jardin
K = []; B = bilan["kiosques"]
for e in tous(leisure="bandstand"):
    t = e["tags"]; p = place(e); r = refus(e, p)
    if r and not (r.startswith("hors") and "essai-kiosque" in sys.argv): B[r] += 1; continue
    if dans_bati(*p, .5): B["déjà un bâtiment de la maquette"] += 1; continue
    P = polygone(e) if e["type"] == "way" else None; z = float(zsol(*p)[0]); h = float(dessus(*p)[0]) - z; s = int(3. <= h <= 9.)
    K.append([n1(p[0]), n1(p[1]), n2(z), n1(math.sqrt(P.area / math.pi)) if P is not None else 3.5, int(P is not None), n1(h) if s else 5, s, t.get("name", "")]); B["gardés"] += 1

for k, b in bilan.items(): print(f"{k} : " + " · ".join(f"{a} {n}" for a, n in b.items()))
if ecart: e = np.abs(np.array(ecart)); print(f"sol des grands massifs : {len(e)} morceaux, écart au milieu médian {np.median(e):.2f} m, 95 % sous {np.percentile(e, 95):.2f} m, le pire {e.max():.2f} m")
ecrit("massifs", {"pl": [PL, PW], "m": M, "b": BACS, "j": J, "v": V, "g": VG, "a": AR, "k": K},
      f"· {len(M)} massifs ({sum(q[3] for q in M):.0f} m²) · {len(BACS)} bacs · {len(J)} jardins ({sum(len(q[6]) // 4 for q in J)} planches supposées) · {len(V)} vergers · {len(VG)} vignes · {len(AR)} arbustes · {len(K)} kiosques")
