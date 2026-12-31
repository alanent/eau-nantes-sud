"""Chantier places_est : ce qui fait reconnaître cinq places du centre, à l'est : Bouffay (terrasses), Saint-Pierre (bornes basses), Maréchal-Foch (grille de la colonne, quais des bus, blocs), Écluse (cours des 50-Otages : bordures, rosace, fontaine, bandes claires) et Aristide-Briand (ouverture centrale, ganivelles, pavillons).
    .venv/bin/python -I app/scripts/ajouts/places_est.py      écrit app/site/jumeau/couches/ajouts/places_est.json
Le motif du sol (damier, dalles, pavés, pelouses) est peint à part, dans la carte des revêtements : cartes/jumeau/places_sol.py. La statue du Bouffay et la colonne de Foch sont dans PROPRES de app/site/jumeau/objets.js.
Sources, dites dans la fiche de chaque objet : le LiDAR HD de l'IGN (2024) pour ce qui dépasse ; OpenStreetMap pour les clôtures, les bornes, l'ouverture (recalée de 1,3 m sur le LiDAR) ; la photo aérienne de l'IGN et les photos de rue Panoramax pour le reste.
Rien ne se pose sur un chemin que la page fait suivre à un passant : les tables à moins de 1,6 m d'un tracé de marche.bin sont ôtées, et le bilan les compte.
Fichier : {"nappes": [[genre, couleur, [x0, y0, z0], [dx, dy, dz en cm…], [triangles…]]…], "objets": [[genre, x, y, z, cap en degrés, …]…]}. Les nappes épousent ce que la page dessine (sol ou trottoir), quelques centimètres au-dessus."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, gzip, math, struct
import shapely
sys.path.insert(0, "cartes/jumeau"); from places_sol import CHAUSSEE_E, PELOUSE_FOCH, PELOUSES_BRIAND, PLACETTE, repere
bilan = collections.Counter(); NAPPES, OBJETS = [], []


# ------------------------------------------------------------------ le sol de la page
def maille(v, f):
    """Altitude du plus haut triangle d'un maillage au-dessus de chaque point ; nan hors du maillage. (Comme dans marquage.py.)"""
    t = v[f]; A = shapely.STRtree(shapely.box(t[:, :, 0].min(1), t[:, :, 1].min(1), t[:, :, 0].max(1), t[:, :, 1].max(1)))
    def h(x, y):
        o = np.full(len(x), -np.inf); i, k = A.query(shapely.points(x, y), predicate="intersects")
        if len(i):
            a, b, c = t[k, 0], t[k, 1], t[k, 2]; de = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); de = np.where(np.abs(de) < 1e-9, np.nan, de)
            p = ((b[:, 1] - c[:, 1]) * (x[i] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y[i] - c[:, 1])) / de; q = ((c[:, 1] - a[:, 1]) * (x[i] - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y[i] - c[:, 1])) / de
            ok = (p > -1e-6) & (q > -1e-6) & (p + q < 1 + 1e-6); z = p * a[:, 2] + q * b[:, 2] + (1 - p - q) * c[:, 2]; np.maximum.at(o, i[ok], z[ok])
        o[o == -np.inf] = np.nan; return o
    return h


def colonne(b, t, m, o):
    if t != "d": c = np.frombuffer(b, t, m, o); o += c.nbytes; return c, o + -o % 4
    q = np.frombuffer(b, "u1", 3 * m, o).reshape(3, m).astype(np.int64); q = q[0] | q[1] << 8 | q[2] << 16; o += 3 * m; return np.cumsum((q >> 1) ^ -(q & 1)), o + -o % 4


_s = {}
def surface(x, y):
    """Altitude de ce que la page dessine sous un point : son sol, ou son trottoir quand il est au-dessus."""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); z = np.full(len(x), np.nan); n = np.array([carre(a, b) or "" for a, b in zip(x, y)])
    for c in np.unique(n):
        if not c: continue
        if c not in _s:
            b = CADRES[c]; o = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]) - O; q = np.load(f"{D}{c}/sol.npz"); v = q["v"].astype(float); t = None
            if abs(v[:, 0]).max() > 400: v[:, :2] -= o if abs(v[:, 0]).max() < 1e5 else o + O
            d = gzip.decompress(open(f"app/site/jumeau/mobilier/{c}.bin", "rb").read()); k = struct.unpack("<I", d[:4])[0]; h = json.loads(d[4:4 + k]); p = 4 + k; C = {}
            for a, ty, m in h["cols"]: C[a], p = colonne(d, ty, m, p)
            if len(C.get("tf", [])): t = maille(np.c_[C["tx"], -C["tz"], C["ty"]] / 100., C["tf"].reshape(-1, 3))
            _s[c] = (o, maille(v, q["f"]), t)
        o, g, t = _s[c]; m = n == c; a = g(x[m] - o[0], y[m] - o[1])
        if t: a = np.fmax(a, t(x[m] - o[0], y[m] - o[1]))
        z[m] = a
    m = np.isnan(z)
    if m.any(): z[m] = sol(x[m], y[m])
    return z


def nappe(genre, couleur, poly, eps=.035, pas=1.5, cap=0.):
    """Un morceau plat posé sur le sol : le contour, recoupé tous les `pas` mètres, chaque sommet à eps au-dessus de ce que la page dessine ; relevé là où un triangle passerait dessous."""
    P = poly if isinstance(poly, shapely.Geometry) else shapely.Polygon(poly); P = shapely.make_valid(P); a, b, c, d = P.bounds; V, F, ou = [], [], {}
    for i in range(int(a // pas), int(c // pas) + 1):
        for j in range(int(b // pas), int(d // pas) + 1):
            q = P.intersection(shapely.box(i * pas, j * pas, (i + 1) * pas, (j + 1) * pas))
            if q.is_empty or q.area < 1e-4: continue
            for t in shapely.get_parts(shapely.constrained_delaunay_triangles(q)):
                f = []
                r = shapely.get_coordinates(t)[:3]
                if abs(shapely.area(t)) < 1e-5: continue
                if (r[1, 0] - r[0, 0]) * (r[2, 1] - r[0, 1]) - (r[1, 1] - r[0, 1]) * (r[2, 0] - r[0, 0]) < 0: r = r[::-1]
                for p in r:
                    k = (round(p[0], 2), round(p[1], 2)); ou.setdefault(k, len(V)); V.append(k) if ou[k] == len(V) else None; f.append(ou[k])
                if len(set(f)) == 3: F.append(f)
    if not F: bilan["nappe vide"] += 1; return
    V = np.array(V); F = np.array(F); z = surface(V[:, 0], V[:, 1]); leve = np.zeros(len(z)); w = np.array([[1, 1, 1], [1, 1, 0], [0, 1, 1], [1, 0, 1]], float); w /= w.sum(1, keepdims=True)
    for u in w: m = (V[F] * u[None, :, None]).sum(1); e = np.clip(surface(m[:, 0], m[:, 1]) - (z[F] * u).sum(1), 0, .12); [np.maximum.at(leve, F[:, k], e) for k in range(3)]
    z = z + leve + eps; o = [round(float(V[:, 0].min()), 2), round(float(V[:, 1].min()), 2), round(float(z.min()), 2)]
    NAPPES.append([genre, couleur, o, np.c_[np.round((V - o[:2]) * 100), np.round((z - o[2]) * 100)].astype(int).ravel().tolist(), F.ravel().tolist()]); bilan["nappes"] += 1; bilan["triangles des nappes"] += len(F)


def objet(genre, x, y, cap=0., *plus, z=None): OBJETS.append([genre, round(float(x), 2), round(float(y), 2), round(float(surface(x, y)[0] if z is None else z), 2), round(float(cap), 1), *plus]); bilan[genre] += 1
def ligne(pts, pas, bout=True):
    """Points tous les `pas` mètres environ le long d'une ligne, avec le cap."""
    l = shapely.LineString(pts); n = max(1, round(l.length / pas)); r = []
    for k in range(n + int(bout)): p = l.interpolate(k / n, True); a, b = l.interpolate(max(0, k / n - .002), True), l.interpolate(min(1, k / n + .002), True); r.append((p.x, p.y, math.degrees(math.atan2(b.y - a.y, b.x - a.x))))
    return r
def bord(genre, pts, l, h, dedans=False):
    """Une bordure de granit : un pavé par mètre et demi, large de l, qui dépasse de h ; `dedans` : décalée d'une demi-largeur vers l'intérieur d'un contour fermé."""
    if dedans: pts = list(shapely.Polygon(pts).buffer(-l / 2, join_style="mitre").exterior.coords)
    P = []
    for a, b in zip(pts[:-1], pts[1:]): n = max(1, round(math.dist(a, b) / 2.)); P += [[a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n] for k in range(n)]
    P = np.array(P + [list(pts[-1])]); m = (P[:-1] + P[1:]) / 2; z = surface(*P.T); e = np.clip(surface(*m.T) - (z[:-1] + z[1:]) / 2, 0, .1); z[:-1] = np.maximum(z[:-1], z[:-1] + e); z[1:] += e
    OBJETS.append(["bord", round(float(P[0, 0]), 2), round(float(P[0, 1]), 2), round(float(z[0]), 2), 0, genre, l, h, np.round(np.c_[P, z], 2).tolist()]); bilan["bordures"] += 1
def chemins():
    """Les tracés que suivent les passants de la page."""
    b = gzip.decompress(open("app/site/jumeau/circulation/marche.bin", "rb").read()); n = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + n]); o = 4 + n; C = {}
    for k, t, m in h["cols"]: C[k] = np.frombuffer(b, t, m, o); o += C[k].nbytes; o += -o % 4
    n = C["n"].astype(int); k = np.cumsum(n) - n; o = np.c_[np.cumsum(C["x0"]), np.cumsum(C["y0"])]; d = np.c_[C["x"], C["y"]].astype(int); s = np.cumsum(d, 0); s = s - np.repeat(s[k] - o, n, 0); return shapely.STRtree([shapely.LineString(s[a:a + m] / 10.) for a, m in zip(k, n) if m > 1])


# ------------------------------------------------------------------ place du Bouffay
def bouffay(M):
    f = repere(1084., 960., 11.5); T = []
    # les terrasses : l'étendue et le nombre de rangs se lisent sur la photo aérienne de l'IGN ; la place exacte de chaque table est supposée
    for i in range(4): T += [("parasol", *_p(1080.9 + 2.35 * i, 983.2 - 2.45 * j, i, j), 0) for j in range(5)]
    T += [("parasol", 1074.2 + .55 * j, 979.6 - 2.5 * j, 0) for j in range(4)] + [("parasol", 1061. + 2.9 * i + .5 * j, 978.2 - 3.1 * j + .6 * i, 1) for i in range(4) for j in range(4)]
    T += [("table", 1091.3 + 2.15 * i + .52 * j, 984.2 - 2.15 * j + .4 * i, 0) for i in range(5) for j in range(11)] + [("table", 1098.2 + 2.1 * i + .5 * j, 960.4 - 2.1 * j + .4 * i, 0) for i in range(4) for j in range(4)]
    for g, x, y, c in T:
        p = shapely.Point(x, y)
        if len(M.query(p, predicate="dwithin", distance=1.6)): bilan["tables ôtées d'un chemin"] += 1; continue
        if dans_bati(x, y, 1.): bilan["tables ôtées d'un mur"] += 1; continue
        objet(g, x, y, 11.5, c)
def _p(x, y, i, j): return x + .5 * j, y + .45 * i


# ------------------------------------------------------------------ place Saint-Pierre
def saint_pierre():
    L = [(1267.9, 1355.4), (1249.3, 1352.), (1246.7, 1350.7), (1243.8, 1348.2), (1241.9, 1345.2), (1240.9, 1341.6), (1240.9, 1338.1), (1241.7, 1334.2), (1243.6, 1330.5), (1246.9, 1327.6), (1251.3, 1325.8), (1256.1, 1325.8), (1272.3, 1328.6)]      # OpenStreetMap, ligne 1227598899
    for x, y, c in ligne(L, 2.): objet("borne_basse", x, y, c)


# ------------------------------------------------------------------ place Maréchal-Foch
def foch():
    G = [(1364.2, 1480.1), (1370.4, 1483.), (1373.3, 1477.), (1367.1, 1474.)]; zs = [float(v) for v in surface(*np.array(G).T)]
    objet("grille", 1368.75, 1478.5, 0, [[round(v, 2) for v in (*p, z)] for p, z in zip(G, zs)])
    P = shapely.Polygon(PELOUSE_FOCH); nappe("pelouse_foch", "granit", P.buffer(.22, join_style="mitre").difference(P), .07, 2.)
    f = repere(1330., 1463., -64.5)      # les quais : u le long (vers le sud-est), v en travers (vers la colonne)
    for v0, v1, u0, u1 in ((5.2, 8.2, -12.8, 14.5), (-2.7, 1.9, -12.8, 14.), (-9.2, -5.4, -12.8, 14.)):
        Q = shapely.Polygon([f(u0, v0), f(u1, v0), f(u1, v1), f(u0, v1)]); nappe("quai", "dalle", Q.buffer(-.25, join_style="mitre"), .05); bord("quai", list(Q.exterior.coords), .28, .07, dedans=True)
    bord("quai", [f(-12.8, -13.5), f(14., -13.5)], .25, .05)      # le trottoir de l'hôtel : la marche se lit au LiDAR
    for u, v in ((-4.55, .2), (8.6, -.1), (-4.7, -7.5), (8.4, -7.65)): objet("abri", *f(u, v), -64.5)
    objet("abri", 1314.45, 1460.9, 113.)      # le cinquième, devant l'hôtel : sa place vient du LiDAR
    objet("coffre", *f(-8.35, .03), -64.5); objet("lampe", *f(2.1, .2), -64.5, 2.7, 5.05); objet("lampe", *f(2., -7.6), -64.5, 2.9, 5.05); objet("totem", *f(13.45, -.15), -64.5); objet("totem", *f(13.3, -7.6), -64.5)
    objet("lisse", *f(6.5, -2.45), -64.5, 9.); objet("lisse", *f(-8.5, 5.5), -64.5, 7.5)
    # les blocs de béton blanc : ceux que le LiDAR isole, à leur place et à leur hauteur
    for x, y, c, h in ((1408.5, 1443.9, 65., .5), (1414.2, 1444.8, 119., .5), (1412.5, 1447., 118., .5), (1410.6, 1449.2, 122., .5), (1408.6, 1451.3, 132., .5), (1407.2, 1453.9, 138., .5), (1404.7, 1455.3, 159., .5), (1392.6, 1456.1, 15., .5), (1394.4, 1456.7, 15., .5), (1402.1, 1456.5, 169., .5), (1399.5, 1457.5, 171., .5)): objet("bloc", x, y, c, h)
    for x, y, c in ligne([(1367.5, 1445.3), (1391., 1455.6)], 2.6): objet("bloc", x, y, c, .5); bilan["blocs lus sur la photo aérienne"] += 1


# ------------------------------------------------------------------ place de l'Écluse
def ecluse(M):
    E = shapely.LineString([p for p in CHAUSSEE_E if 1086 < p[1] < 1200]); cote = lambda d: E.buffer(d, cap_style="flat", single_sided=True)      # du sud… au nord : l'est est à gauche quand on descend
    B1, B2 = cote(.9), cote(1.5); nappe("bordure", "granit_clair", B1, .06, 1.2); nappe("bordure", "granit_sombre", B2.difference(B1.buffer(.005)), .04, 1.2)
    L = shapely.LineString([p for p in CHAUSSEE_E if 1086 < p[1] < 1200]).parallel_offset(1.15, "left"); L = [p for p in shapely.get_coordinates(L) if 1104 < p[1] < 1186]
    for x, y, c in ligne(L, 2.6): objet("borne_ronde", x, y, c)
    c = shapely.Point(840.2, 1133.4); disque = lambda r: c.buffer(r, quad_segs=16)
    for r, l in ((2.7, .18), (4.4, .12), (5.2, .12)): nappe("rosace", "blanc", disque(r + l / 2).difference(disque(r - l / 2)), .03, 2.)
    nappe("rosace", "metal", disque(1.02), .03, 3.)
    for k in range(20): a = k * math.pi / 10; u = np.array([math.cos(a), math.sin(a)]); v = np.array([-u[1], u[0]]); o = np.array([840.2, 1133.4]); nappe("rosace", "metal_clair", [o + u * .2 - v * .015, o + u * .97 - v * .045, o + u * .97 + v * .045, o + u * .2 + v * .015], .045, 3.)
    Z = shapely.Polygon(PLACETTE).difference(cote(1.52)).difference(shapely.box(849.7, 1172.6, 856.9, 1179.8)); A, G = batiments(); Z = Z.difference(shapely.union_all([G[i].buffer(.3) for i in A.query(Z)])); f = repere(853., 1155., 11.5); s = math.tan(math.radians(9))
    for k in range(-18, 11):
        v = -.7 + 3.02 * k; q = shapely.Polygon([f(-20, v - .2 - 15 * s), f(35, v - .2 + 40 * s), f(35, v + .2 + 40 * s), f(-20, v + .2 - 15 * s)]).intersection(Z)
        for p in shapely.get_parts(q):
            if p.area > .4: nappe("bande", "pierre", p, .03, 2.)
    objet("fontaine", 853.2, 1176.2, 11.5)


# ------------------------------------------------------------------ place Aristide-Briand
def _panneau(x, y, cap, l): p = np.array([repere(x, y, cap)(u, 0.) for u in (-l / 2, l / 2)]); objet("ganivelle", x, y, 0, [[round(float(v), 2) for v in (*a, z)] for a, z in zip(p, surface(*p.T))])
def briand():
    H = [(370.7, 1287.1), (375., 1280.9), (381.1, 1285.1), (376.8, 1291.3)]      # OpenStreetMap, ligne 98602355, recalée sur le LiDAR ; fond 16,2 m NGF, lu au LiDAR
    x, y, c, l, p = 375.9, 1286.1, -55.3, 3.62, 3.55; f = repere(x, y, c); C = [f(-l, -p), f(l, -p), f(l, p), f(-l, p)]; zs = [float(v) for v in surface(*np.array([f(a * 1.12, b * 1.12) for a, b in ((-l, -p), (l, -p), (l, p), (-l, p))]).T)]
    objet("puits", x, y, c, l, p, 16.2, [round(v, 2) for v in zs], z=max(zs)); print("  ouverture : demi-côtés", l, p, "coins", [tuple(np.round(q, 1)) for q in C], "relevé", H, "sol", np.round(zs, 2))
    # le bord de granit de l'ouverture et les bordures des pelouses
    nappe("puits", "granit", shapely.Polygon([f(-l - .35, -p - .35), f(l + .35, -p - .35), f(l + .35, p + .35), f(-l - .35, p + .35)]).difference(shapely.Polygon(C)), .05, 1.5)
    for q in PELOUSES_BRIAND: P = shapely.Polygon(q); nappe("pelouse_briand", "granit", P.buffer(.12, join_style="mitre").difference(P.buffer(-.03, join_style="mitre")), .045, 2.)
    # les bordures hautes côté rues, d'après les photos : du bout d'une pelouse à l'autre, sauf devant les deux passages
    for a, b in ((357.9, 1294.1), (366.5, 1281.7)), ((368.6, 1278.4), (376.9, 1266.5)), ((374.4, 1305.4), (383., 1293.)), ((385.1, 1289.8), (393.4, 1277.7)): bord("pelouse_briand", [a, b], .3, .16)
    # les ganivelles : OpenStreetMap trace encore une clôture tout autour des pelouses, que les photos de 2025 ne montrent plus ; elles montrent de courts panneaux en travers des massifs, dont la photo aérienne donne l'ombre
    for L in ([(366.1, 1288.9), (367.4, 1287.), (368.6, 1285.2)], [(374.1, 1278.), (375.2, 1275.9)], [(377.7, 1297.7), (379., 1296.), (380.5, 1293.3)], [(386., 1287.), (387.3, 1284.7), (389., 1282.4)]):
        for x, y in L: _panneau(x, y, 34.7, 2.)
        a, b = L[-2:]; _panneau((a[0] + b[0]) / 2 + (.85 if a[0] < 376 else -.85), (a[1] + b[1]) / 2 + (.6 if a[0] < 376 else -.6), 124.7, 1.7)
    for x, y, s, porte in ((354.9, 1279.4, 1, 1), (363.1, 1268.2, 1, -1), (389.9, 1303.3, 0, 1), (397.7, 1293., 0, -1)): objet("pavillon", x, y, -55.3, porte, s)      # s = 1 : place et hauteur au LiDAR ; 0 : à 1 m près, par symétrie et d'après les photos de rue


M = chemins(); bouffay(M); saint_pierre(); foch(); ecluse(M); briand()
print("  ", dict(bilan)); ecrit("places_est", {"nappes": NAPPES, "objets": OBJETS}, f"· {len(NAPPES)} nappes, {len(OBJETS)} objets")
