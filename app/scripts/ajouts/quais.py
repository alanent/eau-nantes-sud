"""Chantier « quais » : ce qui est posé au bord de l'eau et que la maquette ne dessinait pas.
    .venv/bin/python -I app/scripts/ajouts/quais.py      écrit app/site/jumeau/couches/ajouts/quais.json
Relevés : OpenStreetMap (osm_ajouts.json, osm_plat.json). Sol : MNT du LiDAR. Ponts : les tabliers de la maquette (tuiles/ile/ile.json). Pontons et bateaux : ceux que la page dessine (couches/objets.json). Chaussées : BD TOPO de l'IGN.
Dessinés : bouées de sauvetage (emergency=life_ring), cales de mise à l'eau (leisure=slipway), feux de rive (seamark:type=light_minor), panneaux de navigation (seamark:type=notice),
portes d'écluse (waterway=lock_gate), bouées d'un bief à niveau fixe (seamark:type=buoy_*), totems d'embarcadère à terre (amenity=ferry_terminal), canons (historic=cannon).
Ce qui est sur un ponton flottant de la Loire ou sur la Loire elle-même monte avec la marée : c'est le chantier « balises » (balises.py), qui se sert des fonctions d'ici.
Absents des relevés dans les carrés livrés, donc non dessinés : bittes et bollards d'amarrage, ancres, épis, postes de pêche.
Écartés : ce qui tombe dans un bateau que la page dessine déjà (souvent un amas du LiDAR pris pour un bateau : le bout d'une passerelle, un buisson sur la berge, le portique amont de l'écluse Saint-Félix) ;
le jour où jumeau_objets.py ne les dessinera plus, relancer ce script les fera revenir. Le carré « essai » (les Nefs) est en ligne mais carre() de commun.py l'écarte : rien n'y est posé, deux cales y manquent.
Où un objet est posé (code « m » de chaque objet) : 0 sur le sol du LiDAR ; 1 sur le quai voisin (le point tombait à plus d'un mètre sous le sol le plus haut à 1,5 m : on prend ce sol-là) ;
2 sur un pont (altitude du tablier de la maquette, point ramené au bord du tablier) ; 3 sur un ponton à niveau fixe ; 6 sur un pieu supposé, dans l'eau."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import glob, importlib.util, math
import shapely
_k = {}


def releve():
    """Les éléments d'osm_ajouts.json ; s'il manque encore, ceux des paquets osm_ajouts_<i>.json, sans doublon."""
    if "r" not in _k:
        if os.path.exists(BRUT + "osm_ajouts.json"): _k["r"] = osm("osm_ajouts.json")
        else: vus = set(); _k["r"] = [e for f in sorted(glob.glob(BRUT + "osm_ajouts_*.json")) for e in osm(os.path.basename(f)) if (e["type"], e["id"]) not in vus and not vus.add((e["type"], e["id"]))]
    return _k["r"]


def avec(**tags):
    return [e for e in releve() if all((a.replace("__", ":") in e["tags"]) if v is None else e["tags"].get(a.replace("__", ":")) == v for a, v in tags.items())]


def en_ligne(x, y):
    """Vrai si le point est dans un carré dont les tuiles sont en ligne, y compris le carré « essai » (les Nefs) que carre() laisse de côté : une cale dont le pied est dans un carré livré peut s'y prolonger."""
    return any(b[0] <= x + O[0] < b[2] and b[1] <= y + O[1] < b[3] and os.path.isdir("app/site/jumeau/tuiles/" + n) for n, b in CADRES.items())


def nappes():
    """Les nappes de la maquette : (genre, niveau fixe ou None, polygone), comme app/scripts/jumeau_objets.py."""
    if "e" not in _k: sys.path.insert(0, "app/scripts"); import jumeau_objets as JO; _k["e"] = JO.eaux()
    return _k["e"]


def nappe(x, y):
    p = shapely.Point(x, y); return next(((g, n) for g, n, pol in nappes() if pol.contains(p)), None)


def vers_eau(x, y, loin=40.):
    """Cap (angle depuis l'est, sens direct) vers la nappe la plus proche, ou None au-delà de `loin`."""
    p = shapely.Point(x, y); d, q = min(((pol.distance(p), shapely.shortest_line(p, pol)) for _, _, pol in nappes()), key=lambda t: t[0])
    if d > loin: return None
    if d > .3: c = np.array(q.coords); return float(np.arctan2(c[1, 1] - y, c[1, 0] - x))
    a = np.arange(0, 2 * np.pi, np.pi / 12); z = np.mean([sol(x + r * np.cos(a), y + r * np.sin(a)) for r in (3., 5., 7.)], 0)      # le contour de la nappe passe sur le quai : on suit la pente du sol
    return float(a[np.nanargmin(z)]) if np.nanmax(z) - np.nanmin(z) > .5 else None


def pontons():
    """Les pontons que la page dessine : [1, x, y, cap, longueur, largeur, hauteur, nappe (0 Loire, 1 Sèvre, 2 fixe), niveau…]."""
    if "p" not in _k: _k["p"] = [b for b in json.load(open("app/site/jumeau/couches/objets.json"))["bateaux"] if b[0]]
    return _k["p"]


def ponton(x, y, marge=.5):
    for b in pontons():
        c, s = math.cos(b[3]), math.sin(b[3]); u = (x - b[1]) * c + (y - b[2]) * s; v = -(x - b[1]) * s + (y - b[2]) * c
        if abs(u) <= b[4] / 2 + marge and abs(v) <= b[5] / 2 + marge: return b
    return None


def bateau(x, y, z):
    """Le bateau que la page dessine à cet endroit (couches/objets.json : souvent un amas du LiDAR pris pour un bateau) et dont le dessus dépasse l'altitude z, ou None.
    Un objet fixe planté dedans percerait une coque qui monte et descend avec l'eau : on ne le dessine pas."""
    if "b" not in _k: _k["b"] = [b for b in json.load(open("app/site/jumeau/couches/objets.json"))["bateaux"] if not b[0]]
    for b in _k["b"]:
        if abs(x - b[1]) > b[4] or abs(y - b[2]) > b[4]: continue
        c, s = math.cos(b[3]), math.sin(b[3]); u = (x - b[1]) * c + (y - b[2]) * s; v = -(x - b[1]) * s + (y - b[2]) * c
        if abs(u) > b[4] / 2 or abs(v) > b[5] / 2: continue
        Z = sol(x + _gx.ravel(), y + _gy.ravel()); eau = b[8] if b[7] == 2 else float(np.nanmin(np.where(Z < -50, np.nan, Z)))      # le niveau de l'eau le jour du vol : le sol le plus bas à 8 m
        if z < eau + b[6] + .3: return b
    return None


def mat(x, y, r=1.5, hmin=1.5, hmax=6.):
    """Hauteur d'un poteau vu au LiDAR : le plus haut point à moins de r, si tout ce qui dépasse du sol à moins de 3 m tient dans 1,6 m de côté et sous hmax
    (un poteau et son panneau ; pas un buisson, un arbre ni une passerelle, que l'on mesurait à tort). Sinon None."""
    n = carre(x, y)
    if n is None: return None
    N = nuage(n); m = (np.abs(N["x"] - x) < 3) & (np.abs(N["y"] - y) < 3) & (N["h"] > .5) & (N["k"] != 9); m[m] = np.hypot(N["x"][m] - x, N["y"][m] - y) < 3
    X, Y, H = N["x"][m], N["y"][m], N["h"][m]; k = (np.hypot(X - x, Y - y) < r) & (H > hmin) & (H < hmax)
    if k.sum() < 3 or H.max() >= hmax or np.ptp(X) > 1.6 or np.ptp(Y) > 1.6: return None
    return float(np.percentile(H[k], 99.5))


def tabliers():
    if "t" not in _k:
        s = importlib.util.spec_from_file_location("jci", "app/scripts/jumeau_circulation.py"); JC = importlib.util.module_from_spec(s); s.loader.exec_module(JC); T = JC.Tabliers()
        U = shapely.unary_union(shapely.buffer(T.g, .05)); shapely.prepare(U); _k["t"] = (T, U)
    return _k["t"]


def chaussees(axe):
    """L'emprise des chaussées ouvertes aux voitures (BD TOPO de l'IGN, lues par rues() de jumeau_circulation.py, élargies de 0,5 m) autour d'un axe de cale, dans le repère de la page, ou None.
    La rue qui longe l'axe sur plus de la moitié de sa longueur est laissée de côté : c'est la rampe elle-même, que la BD TOPO compte comme une voie."""
    if "c" not in _k:
        s = importlib.util.spec_from_file_location("jci", "app/scripts/jumeau_circulation.py"); JC = importlib.util.module_from_spec(s); s.loader.exec_module(JC)
        R = [q for q in JC.rues(200) if q["pos"] == 0 and q["cl"] < 4 and q["v"] > 0]; L = np.array([shapely.LineString(q["p"][:, :2] - O) for q in R]); _k["c"] = (L, [q["w"] for q in R], shapely.STRtree(L))
    L, W, A = _k["c"]; pres = axe.buffer(3); G = [L[i].buffer(W[i] / 2 + .5, quad_segs=3) for i in A.query(axe.buffer(30)) if L[i].intersection(pres).length <= .5 * axe.length]
    return shapely.unary_union(G) if G else None


def pont(x, y, loin=2.5):
    """Le bord du tablier le plus proche, à moins de `loin` : (x, y du bord, altitude du tablier, cap de la normale vers le vide, écart, True). Plus loin du bord, sur le tablier : le point lui-même, et False. None s'il n'y a pas de pont."""
    T, U = tabliers(); p = shapely.Point(x + O[0], y + O[1]); d = U.boundary.distance(p)
    if U.contains(p) and d > loin: z, e = T.z(np.array([[x + O[0], y + O[1]]]), loin=1); q = np.array(shapely.shortest_line(p, U.boundary).coords)[1]; return (x, y, float(z[0]), float(np.arctan2(q[1] - p.y, q[0] - p.x)), float(d), False) if np.isfinite(z[0]) else None      # loin du bord d'un tablier large : le point reste où il est, tourné vers le bord le plus proche
    if d > loin: return None
    q = np.array(shapely.shortest_line(p, U.boundary).coords)[1]; n = np.zeros(2)
    for a in np.arange(0, 2 * np.pi, np.pi / 12):
        v = np.array([np.cos(a), np.sin(a)])
        if not U.contains(shapely.Point(*(q + .7 * v))): n += v
    if np.hypot(*n) < 1e-6: return None
    n /= np.hypot(*n); z, e = T.z(np.array([q - .2 * n]), loin=3)
    if not np.isfinite(z[0]): return None
    return float(q[0] - O[0]), float(q[1] - O[1]), float(z[0]), float(np.arctan2(n[1], n[0])), float(d), True


_gx, _gy = np.meshgrid(np.arange(-8, 8.01, .5), np.arange(-8, 8.01, .5)); _gr = np.hypot(_gx, _gy)


def assise(x, y, pont_loin=2.5):
    """Où le point est posé : dict(m, x, y, z, cap) ; m comme dans l'en-tête, plus 4 (ponton flottant de la Loire : chantier « balises ») et 5 (ponton de la Sèvre : écarté). cap : vers l'eau, ou None."""
    z0 = float(sol(x, y)[0]); Z = sol(x + _gx.ravel(), y + _gy.ravel()).reshape(_gx.shape); Z = np.where(Z < -50, np.nan, Z); na = nappe(x, y); b = ponton(x, y)
    bas4 = float(np.nanmin(Z[_gr <= 4])); bas8 = float(np.nanmin(Z)); t = pont(x, y, pont_loin)
    if t and t[2] > z0 + 2.5: return dict(m=2, x=t[0], y=t[1], z=t[2], cap=t[3], d=t[4], bord=t[5])
    if b is not None and bas4 <= (b[8] if b[7] == 2 else bas8) + .3:                      # l'eau est à moins de 4 m : le point est bien sur le ponton, pas sur la berge où il s'accroche
        c, s = math.cos(b[3]), math.sin(b[3]); v = -(x - b[1]) * s + (y - b[2]) * c; cap = b[3] + (math.pi / 2 if v >= 0 else -math.pi / 2)
        return dict(m=[4, 5, 3][b[7]], x=x, y=y, z=(b[8] + b[6]) if b[7] == 2 else b[6], cap=cap, h=b[6])
    haut_ = float(np.nanmax(Z[_gr <= 1.5]))
    if haut_ - z0 > 1. and z0 - bas8 < 1.:                                                               # au ras du quai, le point tombe dans le fleuve : le sol le plus haut à 1,5 m
        k = np.nanargmax(np.where(_gr <= 1.5, Z, -99)); x, y, z0, m = x + float(_gx.ravel()[k]), y + float(_gy.ravel()[k]), haut_, 1
    elif na and z0 - bas8 < .25 and float(dessus(x, y)[0]) - z0 < .5: return dict(m=6, x=x, y=y, z=z0, cap=None, nappe=na[0])
    else: m = 0
    return dict(m=m, x=x, y=y, z=z0, cap=vers_eau(x, y))


def rampe(p, pas=1., loin=40.):
    """La rampe que le LiDAR voit autour d'un point : un tronçon de sol qui monte d'une pente à peu près constante (2,5 à 26 %, chaque mètre entre la moitié et le double de la pente médiane du tronçon)
    sur au moins 8 m et 0,8 m, qui passe à moins de 5 m du point, et que l'axe suit dans le sens de la plus grande pente (pente en travers, lue à 1 m de part et d'autre, inférieure à 0,4 fois la pente en long ; écart à la droite de 15 cm au plus).
    Sans ces deux conditions, l'axe filait le long de la plus longue montée : la rampe puis son chemin d'accès, de biais. Rend (cap vers le haut, début et fin le long de l'axe, dénivelé, longueur, écart à la droite) ou None."""
    r = np.arange(-loin, loin + .01, pas); best = None
    for th in np.arange(0, np.pi, np.pi / 36):
        u = np.array([np.cos(th), np.sin(th)]); v = np.array([-u[1], u[0]]); z = sol(p[0] + u[0] * r, p[1] + u[1] * r); z = np.where(z < -50, np.nan, z)
        zl = np.convolve(np.pad(z, 1, mode="edge"), [1 / 3] * 3, mode="valid"); d = np.diff(zl) / pas
        tr = np.abs(sol(p[0] + u[0] * r + v[0], p[1] + u[1] * r + v[1]) - sol(p[0] + u[0] * r - v[0], p[1] + u[1] * r - v[1])) / 2; tr = np.where(tr > 20, np.nan, tr)
        for sg in (1, -1):
            ok = (sg * d > .025) & (sg * d < .26); i = 0
            while i < len(ok):
                if not ok[i]: i += 1; continue
                j = i + 1
                while j < len(ok) and ok[j] and (j - i < 3 or .5 <= sg * d[j] / np.median(sg * d[i:j]) <= 2.): j += 1
                a, b = r[i], r[j]; dz = abs(zl[j] - zl[i]); L = b - a
                if L >= 8 and dz >= .8 and a <= 5 and b >= -5:
                    lin = float(np.abs(zl[i:j + 1] - np.linspace(zl[i], zl[j], j - i + 1)).max()); X = float(np.nanmedian(tr[i:j + 1])); A = dz / L
                    if X <= .4 * A and lin <= .15:
                        sc = dz * (1 - X / A) - 2 * lin - .03 * max(0, -b, a)
                        if best is None or sc > best[0]: best = (sc, th if sg > 0 else th + np.pi, (a, b) if sg > 0 else (-b, -a), float(dz), float(L), lin)
                i = j
    return best and best[1:]


def largeur(c0, u, L, loin=10.):
    """Largeur de la rampe de part et d'autre de son axe : jusqu'où le sol reste à moins de 30 cm de celui de l'axe (médiane le long de la rampe, `loin` au plus de chaque côté)."""
    v = np.array([-u[1], u[0]]); W = []; t = np.arange(.5, loin + .1, .5)
    for s in np.arange(1, L - .5, 1.):
        c = c0 + u * s; z0 = sol(*c)[0]; w = []
        for sg in (1, -1):
            z = sol(c[0] + sg * v[0] * t, c[1] + sg * v[1] * t); k = np.flatnonzero(np.abs(z - z0) > .3); w.append(t[k[0]] - .5 if len(k) else loin)
        W.append(w)
    return np.median(np.array(W), 0) if W else np.array([2., 2.])


def profil(c0, u, L, pas=2.):
    n = max(2, int(round(L / pas))); s = np.linspace(0, L, n + 1); z = sol(c0[0] + u[0] * s, c0[1] + u[1] * s); return s, z


def cales():
    """Chaque cale : [x, y du bas, cap vers le haut, demi-largeur gauche, demi-largeur droite, profil (distance, altitude…), teinte, source de la largeur (1 LiDAR, 2 contour d'OpenStreetMap), nom, revêtement, 1 si la teinte est supposée, 1 si la cale est coupée au bord des carrés en ligne].
    Le bas de la rampe est celui que le LiDAR a vu hors de l'eau le jour du vol ; ce qui est sous l'eau n'est pas connu."""
    E = [e for e in osm("osm_plat.json", leisure="slipway") if place(e) and carre(*place(e))]; docks = [e for e in avec(waterway="dock") if ferme(e)]; out = []; bilan = {}; faits = []
    def note(k): bilan[k] = bilan.get(k, 0) + 1
    def pose(c0, u, L, wg, wd, src, nom, e):
        s, z = profil(c0, u, L); j = int(np.nanargmax(z)); bas = float(np.nanmin(z[:j + 1])); i = int(np.flatnonzero(z[:j + 1] <= bas + .12)[-1])          # du dernier point au ras de l'eau (le jour du vol) jusqu'au plus haut
        if j - i < 2 or z[j] - z[i] < .6: note("sous l'eau ou sans pente le jour du vol"); return
        s, z = s[i:j + 1], z[i:j + 1]; k = next((q for q in range(len(s)) if not en_ligne(*(c0 + u * s[q]))), len(s)); coupe = int(k < len(s)); s, z = s[:k], z[:k]      # rien hors des carrés en ligne : la cale s'arrête à leur bord
        if len(s) < 3 or z[-1] - z[0] < .6: note("hors des carrés en ligne"); return
        c = c0 + u * s[0]; s = s - s[0]; n = carre(*c); v = np.array([-u[1], u[0]]); k = len(s); C = chaussees(shapely.LineString([c, c + u * s[-1]]))
        while C is not None and k > 3 and C.intersects(shapely.Point(*(c + u * s[k - 1]))): k -= 1       # le haut de l'axe est sur une chaussée : la cale s'arrête au bord de la rue
        if k < len(s) and s[k - 1] >= .6 * s[-1] and z[k - 1] - z[0] >= .6: note("raccourcies au bord d'une chaussée (%.0f m de moins)" % (s[-1] - s[k - 1])); s, z = s[:k], z[:k]
        if C is not None and src == 1 and not C.intersects(shapely.LineString([c, c + u * s[-1]])):      # la bande de sol de même niveau déborde de côté sur une chaussée : on la rétrécit jusqu'au bord de la rue
            w0 = wg + wd; bande = lambda g, w: shapely.Polygon([c, c + u * s[-1], c + u * s[-1] + g * v * w, c + g * v * w])
            while wg > 1 and C.intersects(bande(1, wg)): wg -= .5
            while wd > 1 and C.intersects(bande(-1, wd)): wd -= .5
            if wg + wd < w0: note("rétrécies au bord d'une chaussée (%.1f m de moins)" % (w0 - wg - wd))
        if any(np.hypot(*(c + u * s[-1] / 2 - f)) < 8 for f in faits): note("en double (nœud et tracé de la même cale)"); return
        g = np.array([c + u * a + v * b for a in np.linspace(1, s[-1] - 1, 8) for b in np.linspace(-wd * .7, wg * .7, 5)]); col = [int(q) for q in np.median(photo(n, g[:, 0], g[:, 1]), 0)]; vert = int(col[1] > col[0] + 6 and col[1] > col[2] + 6)
        if vert: col = [128, 126, 120]                                           # la photo ne montre que des feuillages au-dessus de la cale : un gris de béton, supposé
        faits.append(c + u * s[-1] / 2); note("dessinées"); out.append([round(float(c[0]), 1), round(float(c[1]), 1), round(float(np.arctan2(u[1], u[0])), 3), round(float(wg), 1), round(float(wd), 1), [round(float(q), 2) for ab in zip(s, z) for q in ab], col, src, e["tags"].get("name") or "", e["tags"].get("surface") or "", vert, coupe])
    for e in sorted(E, key=lambda e: e["type"] == "node"):                       # les tracés d'abord : un nœud de la même cale est alors un doublon
        P = trace(e); p = np.array(place(e))
        dk = next((d for d in docks if shapely.Polygon(trace(d)).distance(shapely.Point(*p)) < 10), None)
        if dk is not None:                                                       # la cale a son contour dans OpenStreetMap (waterway=dock) : axe et largeur en viennent
            r = shapely.Polygon(trace(dk)).minimum_rotated_rectangle; q = np.array(r.exterior.coords)[:4]; a, b = q[1] - q[0], q[2] - q[1]; a, b = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a); L = float(np.hypot(*a)); u = a / L; m = q.mean(0); c0 = m - u * L / 2
            if sol(*c0)[0] > sol(*(c0 + u * L))[0]: c0, u = c0 + u * L, -u
            e2 = dict(e, tags={**e["tags"], **{k: w for k, w in dk["tags"].items() if k in ("name", "surface")}}); pose(c0, u, L, float(np.hypot(*b)) / 2, float(np.hypot(*b)) / 2, 2, None, e2); continue
        if len(P) > 1:                                                           # un tracé : son axe, du bas vers le haut
            a, b = P[0], P[-1]
            if sol(*a)[0] > sol(*b)[0]: a, b = b, a
            L = float(np.hypot(*(b - a))); u = (b - a) / L; s, z = profil(a, u, L)
            if np.nanmax(z) - np.nanmin(z) < .6: note("sous l'eau ou sans pente le jour du vol"); continue
            j = int(np.nanargmax(z)); i = int(np.flatnonzero(z[:j + 1] <= np.nanmin(z[:j + 1]) + .12)[-1]); w = largeur(a + u * s[i], u, s[j] - s[i]); pose(a, u, L, w[0], w[1], 1, None, e); continue
        if any(shapely.LineString(trace(w)).distance(shapely.Point(*p)) < 5 for w in E if w["type"] == "way"): note("en double (nœud et tracé de la même cale)"); continue
        r = rampe(p)
        if r is None: note("aucune rampe nette au LiDAR près du point"); continue
        th, (s0, s1), dz, L, lin = r; u = np.array([np.cos(th), np.sin(th)]); c0 = p + u * s0; w = largeur(c0, u, L)
        if w.sum() > 1.2 * L: note("une berge en pente plutôt qu'une rampe (plus large que longue)"); continue
        pose(c0, u, L, w[0], w[1], 1, None, e)
    return out, bilan


def sauvetage():
    """Bouées de sauvetage : (objets à terre [x, y, z, cap, m], objets sur ponton flottant de la Loire [x, y, hauteur du ponton, cap], bilan)."""
    T, F, bilan = [], [], {}
    for e in avec(emergency="life_ring"):
        p = place(e)
        if e["type"] != "node" or carre(*p) is None: bilan["hors carrés"] = bilan.get("hors carrés", 0) + 1; continue
        t = e["tags"]
        if t.get("indoor") == "yes" or t.get("level") not in (None, "0") or dans_bati(*p, 0): bilan["à l'intérieur"] = bilan.get("à l'intérieur", 0) + 1; continue
        a = assise(*p); k = ["au sol", "sur le quai voisin", "sur un pont", "sur un ponton à niveau fixe", "sur un ponton flottant de la Loire", "sur un ponton de la Sèvre : écartées", "dans l'eau sans ponton ni pont : écartées"][a["m"]]; bilan[k] = bilan.get(k, 0) + 1
        if a["m"] in (5, 6): continue
        if a["m"] in (0, 1) and bateau(a["x"], a["y"], a["z"]): bilan["dans un bateau que la page dessine : écartées"] = bilan.get("dans un bateau que la page dessine : écartées", 0) + 1; continue
        if any(np.hypot(q[0] - a["x"], q[1] - a["y"]) < 1 for q in T + F): bilan["doubles"] = bilan.get("doubles", 0) + 1; continue
        cap = a["cap"] if a["cap"] is not None else 0.
        if a["m"] == 2 and a["bord"]: a["x"] -= .35 * math.cos(cap); a["y"] -= .35 * math.sin(cap)      # sur le tablier, contre le garde-corps
        if a["m"] == 4: F.append([round(a["x"], 1), round(a["y"], 1), round(a["h"], 2), round(cap, 2)])
        else: T.append([round(a["x"], 1), round(a["y"], 1), round(a["z"], 2), round(cap, 2), a["m"] + (10 if a["cap"] is None else 0) + (20 if a["m"] == 2 and not a["bord"] else 0)])
    return T, F, bilan


def embarcaderes():
    """Totems d'embarcadère : (à terre [x, y, z, cap, m, nom, réseau], sur ponton flottant de la Loire [x, y, hauteur, cap, nom, réseau], bilan)."""
    T, F, bilan = [], [], {}
    for e in avec(amenity="ferry_terminal"):
        p = place(e)
        if p is None or carre(*p) is None: bilan["hors carrés"] = bilan.get("hors carrés", 0) + 1; continue
        a = assise(*p); t = e["tags"]; dep = 0.
        if a["m"] == 6:                                                                  # sa plate-forme flottante n'est pas dessinée : on le ramène au bout du ponton dessiné le plus proche, s'il est à moins de 6 m
            for b in pontons():
                c, s = math.cos(b[3]), math.sin(b[3]); u = (p[0] - b[1]) * c + (p[1] - b[2]) * s; v = -(p[0] - b[1]) * s + (p[1] - b[2]) * c; u2 = float(np.clip(u, -b[4] / 2 + .4, b[4] / 2 - .4)); v2 = float(np.clip(v, -b[5] / 2 + .3, b[5] / 2 - .3)); d = math.hypot(u - u2, v - v2)
                if d <= 6 and b[7] == 0: a = dict(m=4, x=b[1] + u2 * c - v2 * s, y=b[2] + u2 * s + v2 * c, h=b[6], cap=math.atan2(p[1] - b[2], p[0] - b[1])); dep = d; break
        k = ["au sol", "sur le quai voisin", "sur un pont", "sur un ponton à niveau fixe", "sur un ponton flottant de la Loire", "sur un ponton de la Sèvre : écartés", "dans l'eau sans ponton : écartés"][a["m"]] + (" (ramené de %.0f m sur le ponton dessiné)" % dep if dep else ""); bilan[k] = bilan.get(k, 0) + 1
        if a["m"] in (2, 5, 6): continue
        if a["m"] in (0, 1) and bateau(a["x"], a["y"], a["z"]): bilan["dans un bateau que la page dessine : écartés"] = bilan.get("dans un bateau que la page dessine : écartés", 0) + 1; continue
        cap = a["cap"] if a["cap"] is not None else 0.; nom = t.get("name") or ""; res = t.get("network") or ("Naolib" if any(q.startswith("ref:Naolib") or "Naolib" in q for q in t) else "")
        if a["m"] == 4: F.append([round(a["x"], 1), round(a["y"], 1), round(a["h"], 2), round(cap, 2), nom, res, round(dep, 1)])
        else: T.append([round(a["x"], 1), round(a["y"], 1), round(a["z"], 2), round(cap, 2), a["m"] + (10 if a["cap"] is None else 0), nom, res])
    return T, F, bilan


FEU = {"green": 0, "red": 1, "orange": 2, "yellow": 3, "white": 4}
RYTHME = {"Fl": "à éclats", "F": "fixe", "VQ": "scintillant très rapide", "Q": "scintillant", "Oc": "à occultations", "Iso": "isophase"}


def rythme(t):
    c = RYTHME.get(t.get("seamark:light:character"), ""); p = t.get("seamark:light:period"); return c + (f", toutes les {p.replace('.', ',')} s" if c and p else "")


def feux():
    """Feux de rive : [x, y, z, hauteur, source de la hauteur (1 LiDAR, 0 supposée), couleur, rythme, directionnel, élévation du feu au-dessus de l'eau et portée en milles écrites dans OpenStreetMap (0 : non écrites)].
    La hauteur au LiDAR est celle de ce qui dépasse du sol à moins de 1,5 m du point : le support du feu, sans certitude (ce peut être un mât voisin)."""
    def nombre(v):
        try: return round(float(str(v).replace(",", ".")), 1)
        except (TypeError, ValueError): return 0
    out, bilan = [], {}
    for e in avec(seamark__type="light_minor"):
        p = place(e)
        if e["type"] != "node" or carre(*p) is None: continue
        if dans_bati(*p, .5): bilan["contre un bâtiment"] = bilan.get("contre un bâtiment", 0) + 1; continue
        t = e["tags"]; h = haut(*p, r=1.5, hmin=.8, hmax=25., mini=4); s = 1 if h else 0
        out.append([round(p[0], 1), round(p[1], 1), round(float(sol(*p)[0]), 2), round(h or 1.5, 1), s, FEU.get(t.get("seamark:light:colour"), 4), rythme(t), int(t.get("seamark:light:category") == "directional"), nombre(t.get("seamark:light:height")), nombre(t.get("seamark:light:range"))])
    return out, bilan


PANNEAU = {"channel_two_way": 0, "channel_one_way": 1, "no_entry": 2, "no_passage_left": 3, "no_passage_right": 4, "opening_to_left": 5, "opening_to_right": 6}      # les autres : 7 interdiction, 8 obligation ou restriction, 9 indication
SENS = {"channel_two_way": "Passage recommandé, dans les deux sens", "channel_one_way": "Passage recommandé, dans ce sens seulement", "no_entry": "Passage interdit", "no_passage_left": "Interdit de passer hors de la passe (limite gauche)", "no_passage_right": "Interdit de passer hors de la passe (limite droite)",
        "opening_to_left": "Passe conseillée : rester à gauche du panneau", "opening_to_right": "Passe conseillée : rester à droite du panneau", "no_wash": "Interdit de faire des vagues", "no_berthing": "Stationnement interdit", "no_turning": "Demi-tour interdit", "no_unpowered_craft": "Interdit aux bateaux sans moteur",
        "proceed_to_left": "Obligation de prendre à gauche", "stop": "Arrêt obligatoire dans certains cas", "turning_area": "Aire de virement", "weir": "Barrage", "limited_headroom": "Hauteur libre limitée"}


def panneaux():
    """Panneaux de navigation (signalisation fluviale CEVNI) : [x, y, z, cap, forme, m, hauteur du support, sens, vitesse, source de la hauteur].
    Sur un pont : accroché à la face du tablier, le milieu 0,7 m sous le dessus (supposé). Ailleurs : en haut d'un poteau, à la hauteur vue au LiDAR (mat() : un amas étroit, pas un buisson), sinon 3 m (supposés) ; dans l'eau, sur un pieu supposé.
    Le côté rouge ou vert d'un losange à deux couleurs n'est écrit nulle part : le dessin suit la règle générale, et la fiche le dit supposé."""
    out, bilan, orig, ecartes = [], {}, [], []
    for e in avec(seamark__type="notice"):
        p = place(e)
        if e["type"] != "node" or carre(*p) is None: bilan["hors carrés"] = bilan.get("hors carrés", 0) + 1; continue
        if any(np.hypot(o[0] - p[0], o[1] - p[1]) < 2.2 for o in ecartes): bilan["dans un bateau que la page dessine : écartés"] += 1; continue      # le second panneau du même support
        t = e["tags"]; cat = t.get("seamark:notice:category", ""); fn = t.get("seamark:notice:function", ""); f = PANNEAU.get(cat, 7 if fn == "prohibition" else 9 if fn == "information" else 8)
        if fn == "regulation" and cat == "no_wash": f = 8
        a = assise(*p); h = 0; s = 0; na = nappe(a["x"], a["y"])
        if a["m"] == 0 and na and na[1] is not None and a["z"] < na[1] + .15: a.update(m=6, nappe=na[0], cap=None)      # le pied est au niveau de l'eau d'un bief : un pieu dans l'eau, pas un poteau à terre
        v = next((q for q, o in zip(out, orig) if np.hypot(o[0] - p[0], o[1] - p[1]) < 2.2 and q[5] != 2), None)
        if v and a["m"] != 2:                                                            # à moins de 2,2 m d'un panneau déjà posé : le même poteau, l'un sous l'autre
            sens = SENS.get(cat, cat.replace("_", " ")); out.append([*v[:4], f, v[5], v[6], sens, t.get("maxspeed", "").replace("knots", "nœuds"), v[9], sum(1 for q in out if q[:2] == v[:2]), v[11]]); orig.append(p); bilan["sur le poteau d'un autre panneau"] = bilan.get("sur le poteau d'un autre panneau", 0) + 1; continue
        if a["m"] in (4, 5): bilan["sur un ponton flottant : écartés"] = bilan.get("sur un ponton flottant : écartés", 0) + 1; continue
        if a["m"] == 2 and not a["bord"]: bilan["au milieu d'un pont : écartés"] = bilan.get("au milieu d'un pont : écartés", 0) + 1; continue
        if a["m"] != 2 and bateau(a["x"], a["y"], a["z"]): bilan["dans un bateau que la page dessine : écartés"] = bilan.get("dans un bateau que la page dessine : écartés", 0) + 1; ecartes.append(p); continue
        if a["m"] != 2:
            h = mat(a["x"], a["y"]); s = 1 if h else 0; h = h or 3.
            if a["cap"] is None: a["cap"] = vers_eau(a["x"], a["y"]) or 0.
        else: a["x"] += .1 * math.cos(a["cap"]); a["y"] += .1 * math.sin(a["cap"])
        k = ["sur un poteau, au sol", "sur un poteau, sur le quai voisin", "sur la face d'un pont", "sur un ponton à niveau fixe", "", "", "sur un pieu dans l'eau"][a["m"]]; bilan[k] = bilan.get(k, 0) + 1
        sens = SENS.get(cat, cat.replace("_", " ")); v = t.get("maxspeed", "").replace("knots", "nœuds")
        out.append([round(a["x"], 1), round(a["y"], 1), round(a["z"], 2), round(a["cap"], 2), f, a["m"], round(h, 1), sens, v, s, 0, 1 if a.get("nappe") in ("loire", "sevre") else 0]); orig.append(p)
    return out, bilan


def ecluses():
    """Portes d'écluse : [x, y, cap du sas vers l'aval, largeur du sas, altitude du haut des murs, nom, 1 si amont, puis le portique vu au LiDAR au-dessus de la porte :
    son milieu le long du sas (vers l'aval), sa profondeur, ses deux bords en travers (vers la droite en regardant l'aval), l'altitude de son sommet ; cinq zéros s'il n'y en a pas].
    Largeur du sas : entre les murs vus au LiDAR (médiane le long du sas) ; haut des murs : leur dessus. Portique : les points du LiDAR à plus de 8 m au-dessus des murs, à moins de 8 m de la porte le long du sas et de 10 m en travers
    (au moins 100 points) ; son emprise va du 2e au 98e centile, son sommet est la médiane. C'est le portique d'une porte levante : la porte elle-même n'est pas vue, elle est supposée.
    Écartée : la porte dont la page dessine déjà le portique, pris pour un bateau par jumeau_objets.py (un amas de plus de 8 m de haut sur l'eau)."""
    out, bilan = [], {}; G = [e for e in avec(waterway="lock_gate") if e["type"] == "node" and carre(*place(e))]
    S = [trace(e) for e in avec(seamark__type="lock_basin") + avec(lock="yes") if e["type"] == "way" and len(trace(e)) >= 2]
    for e in G:
        p = np.array(place(e)); L = next((P for P in S if min(np.hypot(*(P - p).T)) < 3), None)
        if L is None: bilan["sans sas connu"] = bilan.get("sans sas connu", 0) + 1; continue
        u = (L[-1] - L[0]) / np.hypot(*(L[-1] - L[0])); v = np.array([-u[1], u[0]]); W = []; Hm = []; lg = float(np.hypot(*(L[-1] - L[0]))); t = np.arange(-12, 12.01, .25)
        for s in np.arange(6, lg - 5, 2.):
            c = L[0] + u * s; z = sol(c[0] + v[0] * t, c[1] + v[1] * t); zc = np.nanmin(z[np.abs(t) < 2]); k = np.flatnonzero(z > zc + 1.5); g = t[k[t[k] < 0]]; d = t[k[t[k] > 0]]
            if len(g) and len(d): W.append(d.min() - g.max()); Hm.append(np.nanmedian(z[(np.abs(t) > W[-1] / 2 + 1) & (np.abs(t) < W[-1] / 2 + 3)]))
        if len(W) < 3: bilan["sas non vu au LiDAR"] = bilan.get("sas non vu au LiDAR", 0) + 1; continue
        zh = float(np.median(Hm)); N = nuage(carre(*p)); al = (N["x"] - p[0]) * u[0] + (N["y"] - p[1]) * u[1]; tv = (N["x"] - p[0]) * v[0] + (N["y"] - p[1]) * v[1]; m = (np.abs(al) < 8) & (np.abs(tv) < 10) & (N["z"] > zh + 8) & (N["k"] != 9); portique = [0, 0, 0, 0, 0]
        if m.sum() >= 100:
            a0, a1 = np.percentile(al[m], [2, 98]); b0, b1 = np.percentile(tv[m], [2, 98]); c = p + u * (a0 + a1) / 2 + v * (b0 + b1) / 2; portique = [round(float((a0 + a1) / 2), 1), round(float(a1 - a0), 1), round(float(-b1), 1), round(float(-b0), 1), round(float(np.median(N["z"][m])), 1)]
            if next((1 for b in json.load(open("app/site/jumeau/couches/objets.json"))["bateaux"] if not b[0] and b[6] >= 8 and np.hypot(b[1] - c[0], b[2] - c[1]) < 4), 0):
                k = "portique déjà dessiné par la page, pris pour un bateau : écartée"; bilan[k] = bilan.get(k, 0) + 1; continue
            bilan["sous un portique vu au LiDAR"] = bilan.get("sous un portique vu au LiDAR", 0) + 1
        else: bilan["sans portique : portes busquées supposées"] = bilan.get("sans portique : portes busquées supposées", 0) + 1
        amont = np.hypot(*(p - L[0])) < np.hypot(*(p - L[-1])); out.append([round(float(p[0]), 1), round(float(p[1]), 1), round(float(np.arctan2(u[1], u[0])), 3), round(float(np.median(W)), 1), round(zh, 2), e["tags"].get("name") or next((q["tags"].get("lock_name") for q in avec(lock="yes") if q["tags"].get("lock_name")), ""), int(amont), *portique])
    return out, bilan


def bouees_fixes():
    """Bouées posées sur une nappe à niveau fixe (un bief de canal) : [x, y, niveau, genre] ; genre comme dans balises.py."""
    from balises import genre
    out = []
    for e in avec(seamark__type=None):
        t = e["tags"]; p = place(e)
        if e["type"] != "node" or not t["seamark:type"].startswith("buoy") or carre(*p) is None: continue
        na = nappe(*p)
        if na and na[0] == "calme": out.append([round(p[0], 1), round(p[1], 1), round(na[1], 2), genre(t)])
    return out


def canons():
    """Canons exposés : [x, y, z, cap, longueur, source (1 : cap et longueur vus au LiDAR, 0 : supposés)]."""
    out = []
    for e in avec(historic="cannon"):
        p = place(e)
        if e["type"] != "node" or carre(*p) is None or dans_bati(*p, 0): continue
        gx, gy = np.meshgrid(np.arange(-3, 3.01, .25), np.arange(-3, 3.01, .25)); h = (dessus(p[0] + gx.ravel(), p[1] + gy.ravel()) - sol(p[0] + gx.ravel(), p[1] + gy.ravel())); m = (h > .3) & (h < 2.) & (np.hypot(gx.ravel(), gy.ravel()) < 3); cap, L, s, x, y = 0., 2.2, 0, *p
        if m.sum() >= 8:                                                                 # ce qui dépasse du sol autour du point : son grand axe donne le cap et la longueur
            Q = np.c_[gx.ravel()[m], gy.ravel()[m]]; c = Q.mean(0); w, V = np.linalg.eigh(np.cov((Q - c).T)); u = V[:, 1]; a = (Q - c) @ u; l = float(a.max() - a.min()) + .25
            if w[1] > 2.5 * w[0] and 1.2 < l < 4.5: cap, L, s, x, y = float(np.arctan2(u[1], u[0])), l, 1, p[0] + c[0], p[1] + c[1]
        out.append([round(x, 1), round(y, 1), round(float(sol(x, y)[0]), 2), round(cap, 2), round(L, 1), s, round(float(np.percentile(h[m], 90)), 1) if s else .8])
    return out


if __name__ == "__main__":
    C, bc = cales(); S, _, bs = sauvetage(); E, _, be = embarcaderes(); Fx, bf = feux(); P, bp = panneaux(); G, bg = ecluses(); Y = bouees_fixes(); K = canons()
    absents = {k: len(avec(**v)) for k, v in {"man_made=bollard": dict(man_made="bollard"), "man_made=mooring": dict(man_made="mooring"), "historic=anchor": dict(historic="anchor"), "man_made=groyne": dict(man_made="groyne"), "leisure=fishing": dict(leisure="fishing")}.items()}
    print("cales :", len(C), bc); print("bouées de sauvetage à terre ou sur un pont :", len(S), bs); print("embarcadères à terre :", len(E), be); print("feux de rive :", len(Fx), bf, "· hauteur au LiDAR :", sum(q[4] for q in Fx))
    print("panneaux de navigation :", len(P), bp, "· support mesuré au LiDAR :", sum(q[9] for q in P)); print("portes d'écluse :", len(G), bg); print("bouées d'un bief à niveau fixe :", len(Y)); print("canons :", len(K), "· vus au LiDAR :", sum(q[5] for q in K))
    print("absents des relevés (aucun dessiné) :", absents, "· amarrages mooring=* : ce sont des pontons et des quais entiers, déjà dessinés ou sans bitte relevée")
    ecrit("quais", {"lisez_moi": "Écrit par app/scripts/ajouts/quais.py. c cales [x, y du bas, cap vers le haut, demi-largeurs gauche et droite, profil (distance, altitude…), teinte, source de la largeur (1 LiDAR, 2 OpenStreetMap), nom, revêtement, 1 si teinte supposée, 1 si coupée au bord des carrés en ligne] ; s bouées de sauvetage [x, y, z, cap, m (+10 : cap inconnu ; +20 : sur un pont, loin du bord)] ; e embarcadères [x, y, z, cap, m (+10 : cap supposé), nom, réseau] ; f feux [x, y, z, hauteur, 1 si LiDAR, couleur, rythme, directionnel, élévation et portée écrites dans OpenStreetMap ou 0] ; p panneaux [x, y, z, cap, forme, m, hauteur du support, sens, vitesse, 1 si LiDAR, rang, 1 si l'eau est à marée] ; g portes d'écluse [x, y, cap, largeur du sas, haut des murs, nom, 1 si amont, portique vu au LiDAR : milieu le long du sas, profondeur, bords en travers (vers la droite), sommet ; zéros s'il n'y en a pas] ; y bouées à niveau fixe [x, y, niveau, genre] ; k canons [x, y, z, cap, longueur, 1 si LiDAR, hauteur]. m : 0 sol, 1 quai voisin, 2 pont, 3 ponton à niveau fixe, 6 pieu dans l'eau.",
                    "c": C, "s": S, "e": E, "f": Fx, "p": P, "g": G, "y": Y, "k": K}, f"· {len(C) + len(S) + len(E) + len(Fx) + len(P) + len(G) + len(Y) + len(K)} objets")
