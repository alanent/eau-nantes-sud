"""Chantier rail : ce que le tramway et le chemin de fer ont au sol et que la maquette ne dessinait pas (travaux n° 169 et 170).
    .venv/bin/python -I app/scripts/ajouts/rail.py      écrit app/site/jumeau/couches/ajouts/rail.json

Tramway (OpenStreetMap, osm_ajouts.json) :
  rails    les voies railway=tram, hors pont, tunnel et dépôt couvert. L'étiquette « layer » ou « bridge » ne suffit pas à écarter une voie : OpenStreetMap la met aussi sur des rues entières posées au sol.
           Une telle voie est dessinée partout où elle ne passe pas sur un pont de la maquette (tabliers de tuiles/ile/ile.json) ; étiquetée « bridge », il faut en plus que le LiDAR ne voie aucun vide dessous
           (le sol y est le dessus de tout : petit ouvrage dont le sol du LiDAR est déjà la chaussée). Sur les tabliers, rien n'est dessiné. Deux rubans posés 4 cm au-dessus du sol du LiDAR, en tronçons de 10 m au plus,
           coupés à moins de 0,9 m d'un bâtiment (un rail ne rentre pas dans un mur) et au bord des carrés livrés, au mètre près.
  poteaux  les power=catenary_mast à moins de 9 m d'une voie de tram. Le LiDAR ne voit qu'un poteau de tram sur dix et, parmi les amas étroits de 6 à 10 m qu'il voit
           le long des voies, un sur huit seulement est un poteau (essai sur les tronçons qu'OpenStreetMap a relevés) : aucun poteau n'est donc tiré du seul LiDAR.
           La hauteur est celle du LiDAR quand il voit un objet fin et seul (au moins deux points à moins de 1 m, sommet entre 7 et 10,5 m, rien de plus haut au même
           endroit, rien d'aussi haut à moins de 3,5 m : sinon c'est une passerelle, un auvent ou un fil ; sous 7 m, c'est le plus souvent la console), sinon la médiane des hauteurs mesurées.
           Un poteau qu'OpenStreetMap place à moins de 1,3 m d'un axe (un tram, large de 2,4 m, le toucherait) est remis au milieu de deux voies, ou écarté à 2 m de l'axe, ou retiré s'il n'a de place nulle part.
  fils     au-dessus de l'axe de chaque voie, entre deux poteaux distants de moins de 70 m le long de la même voie ; hauteur supposée : 6 m.
           Pas de fil là où le LiDAR voit un ouvrage en travers de la voie entre 4,3 et 6,6 m (passerelle) : le fil le traverserait.
  signaux  railway=signal sur une voie de tram, posés à 2,2 m de l'axe, à droite dans le sens de marche, sinon à gauche, jamais entre deux voies (côté supposé).
Chemin de fer :
  poteaux  les power=catenary_mast des voies ferrées que jumeau_objets.py trains() n'a pas déjà relevés (à plus de 4,5 m d'un poteau, de 2,5 m d'un portique :
           OpenStreetMap place le même poteau jusqu'à 4 m de celui du LiDAR).
  signaux, heurtoirs (railway=buffer_stop) : formes types. Un heurtoir dont le tracé ne dit pas le sens prend celui de son voisin.
  barrières des passages à niveau routiers (railway=level_crossing sur une voie ferrée, route de la BD TOPO) : la BD TOPO ne donne pas le bord de la chaussée à mieux
           que 3 m, une barrière posée d'après elle tombe sur la route. Une barrière n'est donc dessinée que là où le LiDAR la voit, près de la place attendue :
           un bras levé (amas étroit qui monte de 3,3 à 7,5 m) ou, à défaut, un pied de barrière (amas de moins de 1,2 m de large, haut de 0,9 à 1,45 m).
  Bornes kilométriques (railway=milestone) : aucune dans le relevé.
Écartés : hors des carrés livrés, dans un bâtiment de la carte ou sous un toit que seul le LiDAR voit (classe 6), sur un pont (sol() y donne le sol sous le tablier), en double."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, importlib.util, math
import shapely, shapely.ops
import scipy.ndimage as ndi
from shapely.ops import linemerge, substring
import scipy.spatial as sp

HF, ECART, PAS, LONG, PENTE, MUR, SERRE = 6., 1.435, 10., 120., .09, .9, 1.3      # hauteur supposée du fil, écartement des rails, tronçon le plus long, plus long morceau cliquable, pente d'un ressaut, marge entre l'axe d'une voie et un mur, entre un axe et un poteau
E = osm(); B = collections.Counter(); out = {"e": ECART}
r1, r2 = lambda v: round(float(v), 1), lambda v: round(float(v), 2)
oui = lambda t, k: t.get(k, "no") != "no"
unie = lambda t: not (oui(t, "bridge") or oui(t, "tunnel") or t.get("layer", "0") not in ("0", "") or t.get("covered") == "yes")      # aucune étiquette de hauteur : au sol
unit = lambda v: np.asarray(v, float) / (np.hypot(*v) or 1.)


def livre(P):
    """Vrai pour chaque point (n, 2) qui tombe dans un carré livré."""
    P = np.atleast_2d(P); return np.array([carre(x, y) is not None for x, y in P])


def bati(P, marge=0.):
    """Vrai pour chaque point (n, 2) qui tombe dans un bâtiment de la carte, ou à moins de `marge`."""
    A, G = batiments(); P = np.atleast_2d(P); m = np.zeros(len(P), bool); q = shapely.points(P); i = A.query(q, predicate="dwithin", distance=marge) if marge else A.query(q, predicate="within"); m[i[0]] = True; return m


def tangente(l, s):
    """Direction (unitaire) d'une ligne à l'abscisse s."""
    a, b = l.interpolate(max(0., s - .5)), l.interpolate(min(l.length, s + .5)); return unit((b.x - a.x, b.y - a.y))


def lidar(x, y, lo, hi, r=1., mini=2):
    """Sommet d'un objet fin et seul que le LiDAR voit à moins de r mètres : au moins `mini` points au-dessus de 4 m (ou de lo), sommet entre lo et hi, aucun point plus haut que hi au même endroit
    (une passerelle, un auvent), au plus un point aussi haut (à 60 cm près) entre r + 0,3 et 3,5 m (un fil, un toit, un train). Sinon None : la hauteur reste supposée."""
    n = carre(x, y)
    if n is None: return None
    N = nuage(n); m = (np.abs(N["x"] - x) < 3.5) & (np.abs(N["y"] - y) < 3.5) & (N["h"] > min(4., lo)) & (N["k"] != 9) & (N["k"] != 6); d = np.hypot(N["x"][m] - x, N["y"][m] - y); h = N["h"][m]; c = d < r
    if c.sum() < mini or (h[c] >= hi).any() or h[c].max() < lo: return None
    s = float(h[c].max()); return s if ((d >= r + .3) & (d < 3.5) & (np.abs(h - s) < .6)).sum() <= 1 else None


def toit(x, y):
    """Vrai si le LiDAR voit un toit au-dessus du point (dix points de la classe « bâtiment » à plus de 1,8 m, à moins de 1 m) : un bâtiment absent de la carte."""
    n = carre(x, y)
    if n is None: return False
    N = nuage(n); m = (np.abs(N["x"] - x) < 1.) & (np.abs(N["y"] - y) < 1.) & (N["k"] == 6) & (N["h"] > 1.8); return int((np.hypot(N["x"][m] - x, N["y"][m] - y) < 1.).sum()) >= 10


def amas(x, y, R):
    """Les amas de points du LiDAR hauts de 0,8 à 9 m (hors eau, hors bâtiment) à moins de R mètres, par cases de 50 cm qui se touchent : (x et y du pied, nombre de points, bas, haut, étendue, part des points au sommet)."""
    n = carre(x, y)
    if n is None: return []
    N = nuage(n); m = (np.abs(N["x"] - x) < R) & (np.abs(N["y"] - y) < R) & (N["h"] > .8) & (N["h"] < 9.) & (N["k"] != 9) & (N["k"] != 6); X, Y, H = N["x"][m], N["y"][m], N["h"][m]
    if not len(X): return []
    i, j = ((X - x + R) * 2).astype(int), ((Y - y + R) * 2).astype(int); G = np.zeros((int(4 * R) + 2,) * 2, bool); G[j, i] = True; lab, nb = ndi.label(G, structure=np.ones((3, 3))); out = []
    for a in range(1, nb + 1):
        k = lab[j, i] == a; h = H[k]; b = h < h.min() + .6; out.append((float(X[k][b].mean()), float(Y[k][b].mean()), int(k.sum()), float(h.min()), float(h.max()), float(max(np.ptp(X[k]), np.ptp(Y[k]))), float((h > h.max() - .25).mean())))
    return out


def code(P, z):
    """Une suite de points en centimètres entiers : le premier en clair, les suivants en écarts."""
    q = np.round(np.c_[P, z] * 100).astype(int); return q[0].tolist() + np.diff(q, axis=0).ravel().tolist()


# ------------------------------------------------------------------ les voies du tramway
TAB = shapely.union_all([shapely.Polygon([a[:2], a[2:4], b[2:4], b[:2]]).buffer(.01) for t in json.load(open("app/site/jumeau/tuiles/ile/ile.json"))["tabliers"] for a, b in zip(t, t[1:])]); shapely.prepare(TAB)      # les ponts de la maquette, vus d'en haut


def morceaux(e):
    """Une voie d'OpenStreetMap en (morceau, au sol ?), dans son sens : entière si aucune étiquette ne la dit en hauteur ou en tunnel, sinon coupée aux bords des ponts de la maquette."""
    t = e["tags"]; g = shapely.LineString(trace(e))
    if unie(t): return [(g, True)]
    if oui(t, "tunnel") or t.get("covered") == "yes" or t.get("layer", "0").startswith("-"): return [(g, False)]
    S = np.linspace(0, g.length, max(2, int(g.length * 4))); q = shapely.line_interpolate_point(g, S); d = shapely.contains(TAB, q); c = shapely.get_coordinates(q[~d]); v = np.nan_to_num(dessus(*c.T) - sol(*c.T), nan=9.) if len(c) else np.array([9.])
    if oui(t, "bridge") and (d.any() or np.median(v) > .3): return [(g, False)]      # un vrai pont : la voie est au-dessus du sol du LiDAR
    k = np.r_[0, np.nonzero(np.diff(d))[0] + 1, len(S) - 1]; M = [(substring(g, S[a], S[b]), not d[a]) for a, b in zip(k[:-1], k[1:]) if b > a]; return [m for m in M if m[0].length > .01]


TW = [e for e in E if e["tags"].get("railway") == "tram" and e["type"] == "way" and len(e.get("geometry") or []) > 1]; TM = [(g, s, e["tags"]) for e in TW for g, s in morceaux(e)]; TG = [g for g, _, _ in TM]; TS = np.array([s for _, s, _ in TM]); AW = shapely.STRtree(TG)
B["voies de tram : m étiquetés « bridge » ou « layer » et pourtant au sol, dessinés"] = int(sum(g.length for g, s, t in TM if s and not unie(t)))
U0 = shapely.union_all([g for g, s in zip(TG, TS) if s]); U1 = shapely.union_all([g for g, s in zip(TG, TS) if not s]); UT = shapely.union_all(TG)
LIT = lambda t: {"grass": 1, "ground": 1, "gravel": 2, "unpaved": 2, "ballast": 2}.get(t.get("surface"), 0)      # le lit : 0 rail noyé dans la rue, 1 herbe, 2 ballast
_s = importlib.util.spec_from_file_location("jci", "app/scripts/jumeau_circulation.py"); JC = importlib.util.module_from_spec(_s); sys.dont_write_bytecode = True; _s.loader.exec_module(JC)
RT = [q for q in JC.rues(300) if q["pos"] == 0 and q["cl"] < 4]; RT = shapely.union_all([shapely.buffer(shapely.LineString(q["p"][:, :2] - O), q["w"] / 2 + .5) for q in RT]); shapely.prepare(RT)      # là où une rue la croise, la voie est noyée dans la chaussée, quel que soit son lit
UL = [shapely.union_all([a for a, s, t in TM if s and LIT(t) == k]) for k in range(3)]; UL = [shapely.union_all([UL[0], UL[1].intersection(RT), UL[2].intersection(RT)]), UL[1].difference(RT), UL[2].difference(RT)]
LN = [(g, k) for k in range(3) for g in shapely.get_parts(linemerge(UL[k]) if UL[k].geom_type != "LineString" else UL[k]) if g.length > 1]; L = [g for g, _ in LN]; AL = shapely.STRtree(L)                  # les voies au sol, recousues d'un aiguillage au suivant
B["voies de tram : m sur pont, en tunnel ou sous couvert, non dessinés"] = int(U1.length)


def suit(l, pas, tol, marge=0.):
    """Les points d'une ligne, resserrés à `pas` mètres au plus, avec le sol et ce qui est dessinable (carré livré, à plus de `marge` d'un bâtiment, sol connu)."""
    P = shapely.get_coordinates(shapely.segmentize(shapely.simplify(l, tol), pas)); z = sol(P[:, 0], P[:, 1]); ok = livre(P) & ~bati(P, marge) & np.isfinite(z) & (z > -50); return P, z, ok


def longe(P, marge):
    """Vrai pour chaque segment d'une suite de points qui passe à moins de `marge` d'un bâtiment de la carte (ou le traverse)."""
    A, G = batiments(); m = np.zeros(len(P) - 1, bool); m[A.query(shapely.linestrings(np.stack([P[:-1], P[1:]], 1)), predicate="dwithin", distance=max(marge, .01))[0]] = True; return m


def creux(z, ds):
    """Les sommets d'un creux ou d'une bosse du sol : entre un ressaut de plus de 9 % et le ressaut de sens contraire qui ramène au niveau d'avant, à moins de 200 m. C'est le sol pris sous un pont qu'OpenStreetMap n'étiquette pas, ou un mur."""
    m = np.zeros(len(z), bool); dz = np.diff(z); J = np.nonzero(np.abs(dz) > PENTE * ds + .12)[0]; s = np.r_[0, np.cumsum(ds)]; i = 0
    while i < len(J):
        k = next((k for k in range(i + 1, len(J)) if dz[J[k]] * dz[J[i]] < 0 and s[J[k]] - s[J[i]] < 200 and abs(z[J[k] + 1] - z[J[i]]) < .05 * (s[J[k] + 1] - s[J[i]]) + .5), None)      # le ressaut qui ramène au niveau d'avant
        if k is not None: m[J[i] + 1:J[k] + 1] = True; i = k + 1
        else: i += 1
    return m


def affine(P, z, ok, saut, fin):
    """Reprend au mètre les tronçons marqués `fin`, ceux qu'un mur ou le bord des carrés arrête : le rail va jusqu'à l'obstacle, au lieu de manquer sur tout un tronçon de 10 m. Rend (points, altitudes, dessinable ?, coupé avant ce point ?)."""
    R = [(P[:1], z[:1], ok[:1], saut[:1])]
    for i, f in enumerate(fin):
        if not f: R.append((P[i + 1:i + 2], z[i + 1:i + 2], ok[i + 1:i + 2], saut[i + 1:i + 2])); continue
        u = P[i + 1] - P[i]; q = P[i] + u * np.linspace(0, 1, int(np.ceil(np.hypot(*u))) + 1)[:, None]; m = np.array([-u[1], u[0]]) / np.hypot(*u) * ECART / 2; w = np.maximum.reduce([sol(*(q + m * k).T) for k in (-1, 0, 1)]) + .04; w[0], w[-1] = z[i], z[i + 1]
        b = livre(q) & ~bati(q, MUR) & np.isfinite(w) & (w > -50); b[0], b[-1] = ok[i], ok[i + 1]; c = longe(q, MUR) | (np.abs(np.diff(w)) > PENTE * np.hypot(*np.diff(q, axis=0).T) + .12)
        g = np.r_[~(b[1:-1] & b[:-2] & b[2:] & ~c[:-1] & ~c[1:]), True]; R.append((q[1:][g], w[1:][g], b[1:][g], (c & b[1:] & b[:-1])[g]))      # au milieu d'un bout libre, les points au mètre ne servent à rien
    return [np.concatenate(k) for k in zip(*R)]


HAUT = shapely.union_all([shapely.transform(shapely.geometry.shape(f["geometry"]), lambda p: p[:, :2] - O) for f in json.load(open("data/jumeau/brut/voie_ferree.geojson"))["features"] if f["properties"]["nature"] == "Tramway" and str(f["properties"]["position_par_rapport_au_sol"]) != "0"])      # les voies de tram que la BD TOPO place en hauteur
voies = []; lits = []; vl = 0.; TROU = []
for l, lit in LN:
    P, z, ok = suit(l, PAS, .03, MUR); d = np.diff(P, axis=0); ds = np.hypot(*d.T); t = np.r_[d[:1], d] + np.r_[d, d[-1:]]; n = np.c_[-t[:, 1], t[:, 0]] / np.maximum(np.hypot(*t.T), 1e-9)[:, None]
    z = np.maximum.reduce([z, *(sol(*(P + n * k * ECART / 2).T) for k in (-1, 1))]) + .04                       # le plus haut des deux rails et de l'axe : le ruban ne s'enterre pas dans un dévers
    libre = ok[1:] & ok[:-1]
    pont = creux(z, ds) | ((shapely.distance(HAUT, shapely.points(P)) < 5) & (dessus(P[:, 0], P[:, 1]) - z > 1.5)); B["voies de tram : m sur un pont sans étiquette (sol pris sous le tablier)"] += int(ds[pont[1:] | pont[:-1]].sum())
    TROU += [shapely.LineString(P[max(0, i - 1):i + 2]) for i in np.nonzero(pont & ok)[0]]; ok &= ~pont
    saut = np.r_[False, np.abs(np.diff(z)) > PENTE * ds + .12] & ok & np.r_[False, ok[:-1]]; B["voies de tram : ressauts du sol de plus de 9 % (coupés : abord de pont, mur)"] += int(saut.sum())
    mur = np.r_[False, longe(P, MUR)] & ok & np.r_[False, ok[:-1]]; B["voies de tram : segments à moins de 0,9 m d'un bâtiment (coupés)"] += int(mur.sum()); fin = (~libre | mur[1:]) & ~(pont[1:] | pont[:-1] | saut[1:]); saut |= mur
    if fin.any(): P, z, ok, saut = affine(P, z, ok, saut, fin); ds = np.hypot(*np.diff(P, axis=0).T); pont = np.zeros(len(P), bool)
    B["voies de tram : m hors des carrés, dans un bâtiment ou à moins de 0,9 m"] += int(ds[~(ok[1:] & ok[:-1]) | saut[1:]].sum())
    i = 0
    while i < len(P) - 1:                                          # des morceaux continus de LONG mètres au plus
        if not (ok[i] and ok[i + 1]) or saut[i + 1]: i += 1; continue
        j = i + 1; s = ds[i]
        while j < len(P) - 1 and ok[j + 1] and not saut[j + 1] and s + ds[j] <= LONG: s += ds[j]; j += 1
        if s < 2 and (i == 0 or not ok[i - 1] or saut[i]) and (j == len(P) - 1 or not ok[j + 1] or saut[j + 1]): i = j; continue      # un bout de rail de moins de 2 m, seul entre deux coupures
        voies.append(code(P[i:j + 1], z[i:j + 1])); lits.append(lit); vl += s; i = j
out["v"] = voies; out["l"] = lits; TROU = shapely.union_all(TROU).buffer(1.) if TROU else shapely.Polygon()
sur_pont = lambda g: TROU.distance(shapely.ops.nearest_points(U0, g)[0]) < .5      # la voie la plus proche passe ici sur un pont sans étiquette

# ------------------------------------------------------------------ les poteaux
F = json.load(open("data/jumeau/brut/voie_ferree.geojson"))["features"]; FE = [(f["properties"], shapely.transform(shapely.geometry.shape(f["geometry"]), lambda p: p[:, :2] - O)) for f in F if f["properties"]["nature"] != "Tramway"]
FG = [g for _, g in FE]; FP = np.array([str(p.get("position_par_rapport_au_sol")) == "0" for p, _ in FE]); AF = shapely.STRtree(FG); UF = shapely.union_all(FG)
TJ = json.load(open(W + "trains.json")); kpo = sp.cKDTree(np.array(TJ["poteaux"])[:, :2]); PQ = shapely.union_all([shapely.LineString([q[:2], q[2:4]]) for q in TJ["portiques"]]); H9 = float(np.median(np.array(TJ["poteaux"])[:, 3]))
mats = []; autres = []; att = collections.defaultdict(list)
for e in [e for e in E if e["tags"].get("power") == "catenary_mast" and e["type"] == "node"]:
    p = np.array(place(e)); g = shapely.Point(p)
    if carre(*p) is None: B["poteaux : hors des carrés"] += 1; continue
    if any(abs(q[0] - p[0]) < 1.2 and abs(q[1] - p[1]) < 1.2 for q in mats): B["poteaux : en double à moins de 1,2 m"] += 1; continue
    d0, d1, df = U0.distance(g), U1.distance(g), UF.distance(g)
    tram = min(d0, d1) < 9 and min(d0, d1) <= df
    if tram and (d1 < d0 or sur_pont(g)): B["poteaux de tram : sur un pont ou sous couvert"] += 1; continue
    if tram and abs(float(sol(*shapely.ops.nearest_points(U0, g)[0].coords[0])[0] - sol(*p)[0])) > 1.2:      # pas au niveau de la voie du tram : un poteau du chemin de fer voisin, ou rien
        tram = False
        if df >= 9: B["poteaux : pas au niveau de la voie du tram"] += 1; continue
    if tram:                                                       # un poteau du tramway
        if kpo.query(p)[0] < 2: B["poteaux de tram : déjà relevés au LiDAR (trains.json)"] += 1; continue
        if bati(p)[0] or toit(*p): B["poteaux : dans un bâtiment"] += 1; continue
        pres = [(int(j), L[j].distance(g), L[j].project(g)) for j in AL.query(g, predicate="dwithin", distance=7.)]; j0 = min(pres, key=lambda q: q[1]) if pres else None; cap = d_ = 0.; cote = []
        if j0:
            a = L[j0[0]].interpolate(j0[2]); v = unit((a.x - p[0], a.y - p[1])); cap = math.atan2(v[1], v[0]); d_ = j0[1]
            for j, d, s in pres:
                a = L[j].interpolate(s); c = float(unit((a.x - p[0], a.y - p[1])) @ v); att[j].append((s, len(mats), d))
                if (j, d, s) != j0 and (c > .5 or (c < -.5 and d < 4.5)): cote.append((j, d, s, c > 0))      # une autre voie du même côté, ou de l'autre côté d'un poteau planté entre deux voies
        h = lidar(*p, 7., 10.5); autres.append(cote); mats.append([r1(p[0]), r1(p[1]), r2(sol(*p)[0]), h, r2(cap), d_, 0., 0, e["tags"].get("ref", "")])      # sous 7 m, ce que le LiDAR voit au poteau est le plus souvent sa console, pas son sommet
    elif df < 9:                                                   # un poteau du chemin de fer que trains() n'a pas relevé
        j = AF.nearest(g)
        if not FP[j]: B["poteaux du chemin de fer : sur un pont"] += 1; continue
        if kpo.query(p)[0] < 4.5 or PQ.distance(g) < 2.5: B["poteaux du chemin de fer : déjà relevés au LiDAR (trains.json)"] += 1; continue      # OpenStreetMap place le même poteau jusqu'à 4 m de celui du LiDAR ; deux poteaux de part et d'autre d'une voie sont à 5 m au moins
        if bati(p)[0] or toit(*p): B["poteaux : dans un bâtiment"] += 1; continue
        a = shapely.ops.nearest_points(UF, g)[0]; v = unit((a.x - p[0], a.y - p[1])); h = lidar(*p, 5., 13., mini=3)
        autres.append([]); mats.append([r1(p[0]), r1(p[1]), r2(sol(*p)[0]), h, r2(math.atan2(v[1], v[0])), min(df, 4.5) if df > .8 else 0, 0, 1, e["tags"].get("ref", "")])
    else: B["poteaux : loin de toute voie"] += 1
recentres, ecartes, otes = set(), set(), set()
for i, (q, cote) in enumerate(zip(mats, autres)):                # la console ne va jusqu'à une autre voie que si aucun poteau plus proche ne la tient déjà à cet endroit
    for j, d, s, meme in cote:
        if any(k != i and abs(s2 - s) < 15 and d2 < d - .5 for s2, k, d2 in att[j]): continue
        q[5 if meme else 6] = max(q[5 if meme else 6], d)
    if q[7] == 0 and 0 < q[5] < 1.3 and q[6] > 0:                 # OpenStreetMap le place sur la voie, entre deux voies : il est remis au milieu
        m = (q[5] + q[6]) / 2; x, y = q[0] - math.cos(q[4]) * (m - q[5]), q[1] - math.sin(q[4]) * (m - q[5]); q[0], q[1], q[2], q[5], q[6] = r1(x), r1(y), r2(sol(x, y)[0]), m, m; recentres.add(i)
    d = UT.distance(shapely.Point(q[:2])) if q[7] == 0 else 9.
    if d < SERRE and i in recentres: otes.add(i); B["poteaux de tram : entre deux voies distantes de moins de 2,6 m, ou sur une troisième (retirés)"] += 1
    elif d < SERRE:                                                # d'un seul côté des voies et pourtant à moins de 1,3 m d'un axe (un tram le traverserait) : écarté à 2 m de cet axe, du même côté, s'il y a la place
        p = np.array(q[:2]); a = np.array(shapely.ops.nearest_points(UT, shapely.Point(p))[0].coords[0]); v = unit(p - a) if d > .05 else -np.array((math.cos(q[4]), math.sin(q[4]))); n = a + v * 2.
        if UT.distance(shapely.Point(n)) > 1.7 and not bati(n, .3)[0] and carre(*n) is not None and not any(k != i and abs(o[0] - n[0]) < 1.2 and abs(o[1] - n[1]) < 1.2 for k, o in enumerate(mats)):
            q[0], q[1], q[2] = r1(n[0]), r1(n[1]), r2(sol(*n)[0]); q[5], q[6] = (q[5] + 2. - d if q[5] else 0.), max(q[6] - 2. + d, 0.); ecartes.add(i)
        else:                                                      # pas de place à 2 m : une autre voie passe de ce côté. Il est mis là où il est le plus loin des deux axes, s'il y tient
            X = np.arange(.1, 3.01, .1); D_ = np.array([UT.distance(shapely.Point(p + v * x)) for x in X]); k = int(D_.argmax()); n = p + v * X[k]
            if D_[k] >= SERRE and not bati(n, .3)[0] and carre(*n) is not None: q[0], q[1], q[2] = r1(n[0]), r1(n[1]), r2(sol(*n)[0]); q[5], q[6] = (q[5] + float(X[k]) if q[5] else 0.), float(D_[k]); recentres.add(i)
            else: otes.add(i); B["poteaux de tram : sur une voie, sans place à côté (retirés)"] += 1
    if (i in recentres or i in ecartes) and any(k not in otes and k != i and math.hypot(o[0] - q[0], o[1] - q[1]) < 1.5 for k, o in enumerate(mats)): otes.add(i); B["poteaux de tram : déplacés tout contre un autre (retirés)"] += 1
    q[5], q[6] = r1(q[5]), r1(q[6])
hm = [q[3] for i, q in enumerate(mats) if q[7] == 0 and q[3] and i not in otes]; H0 = round(float(np.median(hm)), 1)
for i, q in enumerate(mats): s = q[3] is not None; q[3] = r1(q[3]) if s else (H0 if q[7] == 0 else r1(H9)); q.insert(8, int(s) + 2 * (i in recentres) + 4 * (i in ecartes)); q[-1] or q.pop()      # 1 : hauteur mesurée ; 2 : remis au milieu des voies ; 4 : écarté à 2 m de l'axe
mats = [q for i, q in enumerate(mats) if i not in otes]; out["p"] = mats; out["h0"] = H0      # att garde les anciens rangs : le fil ne s'en sert que pour écarter les poteaux retirés

# ------------------------------------------------------------------ le fil de contact
_h = {}


def ouvrage(l):
    """Vrai si le LiDAR voit un ouvrage en travers de la ligne, là où passerait le fil (une passerelle : le fil à 6 m la traverserait) : à deux endroits au moins, quatre points ou plus à moins de 70 cm de l'axe,
    entre 4,3 et 6,6 m au-dessus du sol, qui montent au-dessus de 5,2 m et s'étagent sur 80 cm au moins. Un tram est plus bas ; un fil ou une console sont à une seule hauteur."""
    vus = 0
    for s in np.arange(.5, l.length, 1.):
        a = l.interpolate(s); c = carre(a.x, a.y)
        if c is None: continue
        if c not in _h: N = nuage(c); m = (N["h"] > 4.3) & (N["h"] < 6.6) & (N["k"] != 9); Q = np.c_[N["x"][m], N["y"][m]]; _h[c] = (sp.cKDTree(Q) if len(Q) else None, N["h"][m])
        T, H = _h[c]; h = H[T.query_ball_point((a.x, a.y), .7)] if T is not None else []
        vus += int(len(h) >= 4 and h.max() > 5.2 and np.ptp(h) >= .8)
    return vus >= 2


fils = []; fl = 0.; OUV = []
for j, a in att.items():
    a = sorted(q for q in a if q[1] not in otes)
    if len(a) < 2: continue
    S = [a[0][0]]
    for s, *_ in a[1:]:                                             # deux poteaux face à face ne font qu'un appui
        if s - S[-1] > 4: S.append(s)
    for s0, s1 in zip(S[:-1], S[1:]):
        if s1 - s0 >= 70: B["fil : m de voie sans fil (poteaux distants de 70 m ou plus)"] += int(s1 - s0); continue
        l = substring(L[j], s0, s1); P, z, ok = suit(l, 20., .1); ds = np.hypot(*np.diff(P, axis=0).T)
        if not ok.all() or longe(P, .3).any() or (np.abs(np.diff(z)) > PENTE * ds + .12).any() or TROU.intersects(shapely.LineString(P)): B["fil : portées écartées (hors carrés, bâtiment, ressaut du sol)"] += 1; continue
        if ouvrage(l): B["fil : portées écartées (le LiDAR voit un ouvrage en travers de la voie, entre 4,3 et 6,6 m)"] += 1; OUV.append([round(float(v), 1) for v in l.interpolate(.5, normalized=True).coords[0]]); continue
        fils.append(code(P, z + HF)); fl += s1 - s0
out["f"] = fils; out["hf"] = HF

# ------------------------------------------------------------------ les signaux
sig = []; SN = [e for e in E if e["tags"].get("railway") == "signal" and e["type"] == "node"]; anciens = [np.array(place(e)) for e in SN if e["tags"].get("historic")]
for e in SN:
    p = np.array(place(e)); g = shapely.Point(p); t = e["tags"]
    if carre(*p) is None: B["signaux : hors des carrés"] += 1; continue
    j = int(AW.nearest(g))
    if t.get("historic"):                                          # un ancien signal gardé sur place : tourné le long de la ligne qui le joint à son voisin
        v = unit(max((q - p for q in anciens), key=lambda q: np.hypot(*q))) if len(anciens) > 1 else (1., 0.); h = lidar(*p, 3., 12., r=1.5, mini=3)
        if bati(p)[0] or toit(*p): B["signaux : dans un bâtiment"] += 1; continue
        sig.append([r1(p[0]), r1(p[1]), r2(sol(*p)[0]), r2(math.atan2(v[1], v[0])), 2, r1(h or 5.), int(h is not None)]); continue
    if TG[j].distance(g) < 1.5:                                    # un signal du tramway
        if not TS[j] or sur_pont(g): B["signaux de tram : sur un pont ou sous couvert"] += 1; continue
        u = tangente(TG[j], TG[j].project(g)) * (-1 if t.get("railway:signal:direction") == "backward" else 1); dr = np.array((u[1], -u[0]))
        q = next((q for q in (p + dr * 2.2, p - dr * 2.2) if UT.distance(shapely.Point(q)) > 2.15 and not bati(q, .3)[0] and carre(*q) and not toit(*q) and not any(abs(m[0] - q[0]) < .8 and abs(m[1] - q[1]) < .8 for m in mats)), None)      # à droite du sens de marche, sinon à gauche : jamais entre deux voies ni contre un poteau
        if q is None: B["signaux de tram : pas de place à côté de la voie"] += 1; continue
        sig.append([r1(q[0]), r1(q[1]), r2(sol(*q)[0]), r2(math.atan2(-u[1], -u[0])), 0, 2.6, 0]); continue
    j = int(AF.nearest(g)); d = FG[j].distance(g)
    if d > 6: B["signaux : loin de toute voie connue"] += 1; continue
    if not FP[j]: B["signaux : sur un pont"] += 1; continue
    s = FG[j].project(g); a = FG[j].interpolate(s); tg = tangente(FG[j], s); v = unit(p - (a.x, a.y)) if d > .8 else np.array((-tg[1], tg[0])); q = p + v * 2.3      # du côté opposé à l'axe de la BD TOPO, qui passe entre les voies
    if bati(q, .3)[0] or carre(*q) is None or toit(*q): B["signaux : dans un bâtiment"] += 1; continue
    h = lidar(*q, 3., 7., r=1.5, mini=3); sig.append([r1(q[0]), r1(q[1]), r2(sol(*q)[0]), r2(math.atan2(-v[0], v[1])), 1, r1(h or 5.), int(h is not None)])      # les trains roulent à gauche : le signal est à gauche de la voie et regarde le train qui arrive
out["s"] = sig

# ------------------------------------------------------------------ les heurtoirs
heu = []; AIG = np.array([place(e) for e in E if e["tags"].get("railway") == "switch" and e["type"] == "node" and UT.distance(shapely.Point(place(e))) > 1.5])
for e in [e for e in E if e["tags"].get("railway") == "buffer_stop" and e["type"] == "node"]:
    p = np.array(place(e)); g = shapely.Point(p)
    if carre(*p) is None: B["heurtoirs : hors des carrés"] += 1; continue
    if bati(p)[0] or toit(*p): B["heurtoirs : dans un bâtiment"] += 1; continue
    j = int(AW.nearest(g))
    if TG[j].distance(g) < 1.5:
        if not TS[j] or sur_pont(g): B["heurtoirs : sur un pont ou sous couvert"] += 1; continue
        s = TG[j].project(g); u = tangente(TG[j], s) * (1 if s < TG[j].length / 2 else -1); heu.append([r1(p[0]), r1(p[1]), r2(sol(*p)[0]), r2(math.atan2(u[1], u[0])), 0, 1]); continue
    j = int(AF.nearest(g)); d = FG[j].distance(g)
    if d > 40: B["heurtoirs : aucune voie à moins de 40 m, sens inconnu"] += 1; continue
    if not FP[j]: B["heurtoirs : sur un pont"] += 1; continue
    s = FG[j].project(g); u = tangente(FG[j], s); o = 0
    if d < 3 and min(s, FG[j].length - s) < 5: u = u * (1 if s < 5 else -1); o = 1          # au bout d'une voie de la BD TOPO : la voie part de l'autre côté
    else:                                                          # sinon vers l'aiguillage le plus proche dans le couloir de la voie
        w = AIG - p; al = w @ u; la = np.abs(w @ np.array((-u[1], u[0]))); m = (la < 12) & (np.abs(al) > 5) & (np.abs(al) < 600)
        if m.any(): u = u * np.sign(al[m][np.abs(al[m]).argmin()]); o = 1
    heu.append([r1(p[0]), r1(p[1]), r2(sol(*p)[0]), r2(math.atan2(u[1], u[0])), 1, o])
for q in heu:                                                      # sens inconnu : celui du heurtoir le plus proche du même réseau dont le tracé dit le sens, à moins de 25 m (les voies d'un faisceau finissent du même côté) ; code 2
    v = None if q[5] else min((o for o in heu if o[5] == 1 and o[4] == q[4] and math.hypot(o[0] - q[0], o[1] - q[1]) < 25), key=lambda o: math.hypot(o[0] - q[0], o[1] - q[1]), default=None)
    if v: q[3], q[5] = v[3], 2
out["h"] = heu

# ------------------------------------------------------------------ les passages à niveau routiers
FORCE = {"no": 0, "half": 1, "full": 2, "double_half": 3}; PN = []


def barriere(q, m, nt, rg, w, pris):
    """La barrière que le LiDAR voit près de la place attendue q (au bord de la route rg, large de w, du même côté de la voie que q ; m : le milieu du passage, nt : la normale à la voie) :
    (rang, distance à q, x et y du pied, sommet, bras levé ?) ou None. D'abord un bras levé : un amas de moins de 2,6 m d'étendue qui part de moins de 2,6 m du sol et monte entre 3,3 et 7,5 m, sans tête plate
    (un lampadaire), à 5,5 m au plus de q. À défaut un pied de barrière : un amas de moins de 1,2 m, haut de 0,9 à 1,45 m, à 3,5 m au plus. Toujours à plus de 2 m de l'axe de la voie et hors de la chaussée."""
    C = []
    for x, y, nb, bas, top, ext, plat in amas(q[0], q[1], 7.):
        c = np.array((x, y)); g = shapely.Point(c); dq = float(np.hypot(*(c - q)))
        if ((c - m) @ nt) * ((q - m) @ nt) <= 0 or not 2. <= UF.distance(g) <= 9. or not w / 2 - .3 <= rg.distance(g) <= w / 2 + 5.5 or any(np.hypot(*(c - o)) < 1.5 for o in pris): continue
        if 3.3 <= top <= 7.5 and ext <= 2.6 and nb >= 4 and bas < 2.6 and not (plat >= .5 and nb >= 10) and dq <= 5.5: C.append((0, dq, x, y, top, True))
        elif .9 <= top <= 1.45 and ext <= 1.2 and nb >= 6 and dq <= 3.5: C.append((1, dq, x, y, top, False))
    return min(C) if C else None
for e in E:
    t = e["tags"]; p = place(e) if e["type"] == "node" and t.get("railway") in ("level_crossing", "crossing") else None
    if p is None: continue
    g = shapely.Point(p); vrai = t["railway"] == "level_crossing"
    if carre(*p) is None: B["passages à niveau : nœuds hors des carrés"] += 1; continue
    if UT.distance(g) < 1.5: B["passages à niveau : traversées du tramway (sans barrière)"] += 1; continue
    if UF.distance(g) > 3: B["passages à niveau : nœuds sur une voie de service absente de la BD TOPO"] += 1; continue
    if not vrai and FORCE.get(t.get("crossing:barrier"), 0) == 0: B["passages à niveau : traversées à pied ou de service, sans barrière"] += 1; continue
    PN.append((np.array(p), vrai, FORCE.get(t.get("crossing:barrier"), 0), t.get("ref", "")))
pn = []
if PN:
    X = np.array([q[0] for q in PN]); bx = shapely.box(*(X.min(0) - 200), *(X.max(0) + 200)); RT = []
    for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"]:
        q = f["properties"]; c = f["geometry"]["coordinates"]
        if q["nature"] not in ("Route à 1 chaussée", "Route à 2 chaussées", "Route empierrée") or str(q["position_par_rapport_au_sol"]) != "0" or q["etat_de_l_objet"] != "En service" or f["geometry"]["type"] != "LineString": continue
        if not bx.contains(shapely.Point(c[0][0] - O[0], c[0][1] - O[1])): continue
        RT.append((shapely.LineString(np.array(c)[:, :2] - O), float(q["largeur_de_chaussee"] or 0) or 4.))
    AR = shapely.STRtree([g for g, _ in RT]); faits = []
    for i, (p, vrai, f, ref) in enumerate(PN):
        if not vrai: continue
        for j in AR.query(shapely.Point(p), predicate="dwithin", distance=3.):
            rg, w = RT[j]; s = rg.project(shapely.Point(p)); r = tangente(rg, s); K = [k for k, q in enumerate(PN) if rg.distance(shapely.Point(q[0])) < (3 if q[1] else 8) and np.hypot(*(q[0] - p)) < 40]      # toutes les voies que cette route traverse ici
            m = np.mean([PN[k][0] for k in K if PN[k][1]], axis=0); m = np.array(rg.interpolate(rg.project(shapely.Point(m))).coords[0])
            if any(np.hypot(*(m - q)) < 10 for q in faits): continue
            jf = int(AF.nearest(shapely.Point(m))); tg = tangente(FG[jf], FG[jf].project(shapely.Point(m)))
            if abs(float(r @ tg)) > .92: B["passages à niveau : route le long de la voie"] += 1; continue
            faits.append(m); nt = np.array((-tg[1], tg[0])); al = [float((PN[k][0] - m) @ nt) for k in K if PN[k][1]]; f = max(PN[k][2] for k in K); ref = next((PN[k][3] for k in K if PN[k][3]), ""); un = []; pris = []
            sm = rg.project(shapely.Point(m)); S = np.arange(max(0., sm - 45), min(rg.length, sm + 45), .25); val = (shapely.get_coordinates(shapely.line_interpolate_point(rg, S)) - m) @ nt      # la route, pas à pas : à quelle distance de la voie ?
            for cible in (min(al) - 3.6, max(al) + 3.6):                                      # une ligne d'arrêt de chaque côté, à 3,6 m de l'axe de la dernière voie
                c = np.nonzero(np.diff(np.sign(val - cible)))[0]
                if not len(c): B["passages à niveau : barrières sans place"] += 1; continue
                sb = S[c[np.abs(S[c] - sm).argmin()]]; b = np.array(rg.interpolate(sb).coords[0]); a = tangente(rg, sb); a = a * (-1 if (a @ nt) * cible > 0 else 1); dr = np.array((a[1], -a[0]))      # a : le sens de la voiture qui arrive ; dr : sa droite
                for main in ((1,) if f < 3 else (1, -1)):                                     # quatre demi-barrières : une de plus à gauche
                    q = b + dr * main * (w / 2 + .7)
                    if bati(q, .2)[0] or carre(*q) is None or UF.distance(shapely.Point(q)) < 1.8: B["passages à niveau : barrières sans place"] += 1; continue
                    if f == 0: un.append([r1(q[0]), r1(q[1]), r2(sol(*q)[0]), r2(math.atan2(-a[1], -a[0])), 0, 0, 0, ref]); continue      # sans barrière : une croix de Saint-André, face à la voiture
                    v = barriere(q, m, nt, rg, w, pris)             # la place attendue (bord de chaussée de la BD TOPO) est fausse de 2 à 4 m : seule une barrière que le LiDAR voit est dessinée, là où il la voit
                    if v is None: B["passages à niveau : barrières que le LiDAR ne voit pas (place inconnue, non dessinées)"] += 1; continue
                    _, _, x, y, top, bras = v; c = np.array((x, y)); pris.append(c); k = np.array(rg.interpolate(rg.project(shapely.Point(c))).coords[0]); dk = float(np.hypot(*(k - c))); u = unit(k - c)      # le bras part vers l'axe de la route
                    un.append([r1(x), r1(y), r2(sol(x, y)[0]), r2(math.atan2(u[1], u[0])), 1 if main > 0 else 2, r1(min(max(top - 1., 2.5), 8.) if bras else min(dk + .2, 6.)), 1 if bras else 0, ref])      # bras levé vu au LiDAR : sa longueur est son plus haut point moins le pivot (1 m) ; sinon de quoi atteindre l'axe de la route
            if not un: B["passages à niveau : aucune barrière vue au LiDAR"] += 1; continue
            pn += un; B["passages à niveau dessinés"] += 1
out["n"] = pn

t = sum(q[7] == 0 for q in mats); note = (f"\n· rails : {len(voies)} morceaux, {vl / 1000:.1f} km de voie · fil : {len(fils)} portées, {fl / 1000:.1f} km (hauteur supposée {HF:.0f} m)"
    f"\n· poteaux : {t} du tramway (hauteur mesurée au LiDAR pour {sum(q[7] == 0 and q[8] & 1 for q in mats)}, supposée {H0} m pour les autres ; {len(recentres)} remis au milieu de deux voies, {len(ecartes)} écartés à 2 m d'un axe ; {sum(q[7] == 0 and q[5] > 0 for q in mats)} avec console, {sum(q[7] == 0 and q[6] > 0 for q in mats)} à deux consoles), {len(mats) - t} du chemin de fer (hauteur mesurée pour {sum(q[7] == 1 and q[8] & 1 for q in mats)}, supposée {H9:.1f} m)"
    f"\n· signaux : {sum(q[4] == 0 for q in sig)} du tramway, {sum(q[4] == 1 for q in sig)} du chemin de fer, {sum(q[4] == 2 for q in sig)} anciens (hauteur mesurée pour {sum(q[6] for q in sig)}) · heurtoirs : {len(heu)} ({sum(q[4] == 0 for q in heu)} du tramway ; sens supposé pour {sum(q[5] != 1 for q in heu)}, dont {sum(q[5] == 2 for q in heu)} d'après le heurtoir voisin)"
    f"\n· passages à niveau : {sum(q[4] > 0 for q in pn)} barrières, toutes à la place où le LiDAR les voit ({sum(q[4] > 0 and q[6] for q in pn)} par leur bras levé, {sum(q[4] > 0 and not q[6] for q in pn)} par leur pied), {sum(q[4] == 0 for q in pn)} croix de Saint-André · bornes kilométriques : {len(osm(railway='milestone'))} dans le relevé"
    "\n· écartés : " + " ; ".join(f"{k} {v}" for k, v in sorted(B.items()) if v))
ecrit("rail", out, note)
