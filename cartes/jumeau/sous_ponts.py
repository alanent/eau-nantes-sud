"""Le terrain sous un pont suivi d'un remblai : .venv/bin/python -I cartes/jumeau/sous_ponts.py [carré...]      (sans argument : les carrés concernés)
Sous un tablier, le modèle de terrain de l'IGN est interpolé d'un bord à l'autre : au pont de la Rotonde, devant la tour LU, il montait en butte jusque sous la chaussée et bouchait la rue du bas. Au-delà, les murs de la rampe y étaient des talus déchirés.
Ici, dans l'emprise des tabliers de ponts.json qui ont un remblai (et 2 m autour), le sol redescend au niveau de la rue, mesuré au pied des murs (champ « rue », voir rue_dessous() dans ponts.py). La rampe et ses murs sont des modèles (remblai() dans blender_ponts.py).
On ne fait que baisser : relancer ne change plus rien. revetement.py appelle abaisse() quand il refait un carré. Réécrit data/jumeau/ile/<carré>/sol.npz et app/site/jumeau/tuiles/<carré>/sol.bin."""
import collections, json, math, os, sys
import numpy as np, shapely
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fichiers
from preparer import CADRES, D
O = np.array([354500, 6688350]); PONTS = D + "ile/ponts.json"; AUTOUR = 2.; COULOIRS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "couloirs.json"); BORD, TALUS = 1., 1.      # de part et d'autre d'un passage creusé ; pente du talus au-delà, sous le tablier : plus raide, la page l'habille en mur de pierre


def ouvrages():                                                      # [(tabliers du pont, niveau de la rue)], repère île
    T = json.load(open(PONTS))["tabliers"]; L = []
    for r in (t for t in T if t.get("rue")): L.append(([t for t in T if t.get("remblai") and r["nom"].lower().split("pont ")[-1] in t["nom"].lower()], np.array(r["rue"])))      # la rampe et la bretelle du même pont
    return L


def le_long(t, p):                                                   # (s, v, bord gauche, bord droit, altitude) de points le long d'un tablier
    A = np.array(t["axe"]); K = np.array(t["coupes"]); d = np.diff(A, axis=0); l = np.hypot(*d.T); u = d / l[:, None]; sa = t["s_axe"] + np.r_[0, np.cumsum(l)]; e = np.full(len(p), np.inf); s, v = np.zeros(len(p)), np.zeros(len(p))
    for i in range(len(u)):
        w = p - A[i]; q = np.clip(w @ u[i], 0, l[i]); r = np.hypot(*(w - q[:, None] * u[i]).T); k = r < e; e[k] = r[k]; s[k] = sa[i] + q[k]; v[k] = (w @ np.array([-u[i][1], u[i][0]]))[k]
    return (s, v, *(np.interp(s, K[:, 0], K[:, k]) for k in (1, 2, 3)))


def emprise(t):
    A = np.array(t["axe"]); K = np.array(t["coupes"]); d = np.diff(A, axis=0); l = np.hypot(*d.T); u = d / l[:, None]; sa = t["s_axe"] + np.r_[0, np.cumsum(l)]; i = np.clip(np.searchsorted(sa, K[:, 0], "right") - 1, 0, len(u) - 1); c = A[i] + u[i] * (K[:, 0] - sa[i])[:, None]; n = np.c_[-u[i][:, 1], u[i][:, 0]]
    return shapely.make_valid(shapely.Polygon(np.r_[c + n * K[:, 1:2], (c + n * K[:, 2:3])[::-1]]))


def bouts(t):                                                        # les deux bouts d'un tablier, d'un bord à l'autre
    K = np.array(t["coupes"])[[0, -1]]; return shapely.MultiLineString([sur(t, np.full(2, k[0]), k[1:3]) for k in K])


_C = {}
def couloirs():                                                      # [(emprise, points (n, 3) le long des trajets, où le talus peut s'étendre, tabliers)] de couloirs.json : un groupe par pont ; et les ponts de chemin de fer dont la butte perce les rails
    if not _C:
        J = json.load(open(COULOIRS)) if os.path.exists(COULOIRS) else {"couloirs": [], "rails": [], "gardes": []}; G = collections.defaultdict(list); [G[c["pont"]].append(c) for c in J["couloirs"]]; T = {t["nom"]: t for t in json.load(open(PONTS))["tabliers"]}; L = []
        for nom, l in G.items():
            Z = shapely.union_all([shapely.LineString(np.array(c["p"])[:, :2]).buffer(c["w"] / 2 + BORD * (2 if c["quoi"] == "rue" else 1), cap_style="flat") for c in l]); D = [emprise(t) for t in json.load(open(PONTS))["tabliers"] if t["nom"] == nom.split(" (")[0]]
            if D: Z = Z.union(Z.buffer(3).buffer(-3).intersection(shapely.union_all(D).buffer(AUTOUR)))      # entre deux couloirs voisins, pas de crête
            M = shapely.union_all(D).difference(shapely.union_all([bouts(t).buffer(3) for t in json.load(open(PONTS))["tabliers"] if t["nom"] == nom.split(" (")[0]])) if D else Z.buffer(6)      # un grand pont de la métropole (Cheviré) passe bien plus haut : le talus peut sortir de son ombre
            L.append((Z, np.concatenate([np.array(c["p"]) for c in l]), M.intersection(Z.buffer(8)), [t for t in json.load(open(PONTS))["tabliers"] if t["nom"] == nom.split(" (")[0]]))
        _C["c"], _C["r"] = L, [T[n] for n in J["rails"]]; _C["g"] = cKDTree(np.array(J["gardes"] or [[1e9, 1e9]], float))
    return _C["c"], _C["r"]


def niveau(p, z=None):
    """Altitude du sol sous ces ponts, en des points (n, 2) du repère île ; nan ailleurs. z : le sol d'aujourd'hui, pour le talus."""
    n = np.full(len(p), np.nan); L, R = couloirs()
    for Z, q, M, T_ in L:                                                # les couloirs de couloirs.py : le niveau du trajet le plus proche, puis un talus sous le tablier
        x0, y0, x1, y1 = shapely.union(Z, M).bounds; k = np.flatnonzero((p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1))
        if not len(k): continue
        e = shapely.distance(shapely.points(p[k]), Z); m = e < 1e-9
        if z is not None: m |= shapely.contains_xy(M, p[k]) & (z[k] < (np.min([le_long(t, p[k])[4] for t in T_], 0) - 1.5 if T_ else 1e9))      # ce qui touche presque le tablier est la culée : son mur reste droit
        k, e = k[m], e[m]
        if len(k): d, i = cKDTree(q[:, :2]).query(p[k], k=3); w = 1 / (d + .2) ** 2; n[k] = np.fmin(n[k], (q[i, 2] * w).sum(1) / w.sum(1) + TALUS * e)
    k = np.flatnonzero(np.isfinite(n)); n[k[_C["g"].query(p[k])[0] < .75]] = np.nan      # la chaussée du dessus, au ras du pont : on n'y ouvre pas de trou
    for t in R:                                                      # sous les rails, le ballast du modèle cache tout : le sol reste 30 cm plus bas
        g = emprise(t).buffer(-.3); k = np.flatnonzero(shapely.contains_xy(g, p))
        if len(k): n[k] = np.fmin(n[k], le_long(t, p[k])[4] - .3)
    for T, rue in ouvrages():
        k = np.flatnonzero((np.abs(p - rue[:, :2].mean(0)) < 200).all(1))
        if not len(k): continue
        G = shapely.union_all([emprise(t) for t in T]); k = k[shapely.contains_xy(G.buffer(AUTOUR, join_style="mitre", cap_style="flat"), p[k])]
        if not len(k): continue
        q = p[k]; h = LinearNDInterpolator(rue[:, :2], rue[:, 2])(q) + .1      # nan hors du polygone des mesures : on n'y touche à rien
        for t in T:                                                  # sous la chaussée du remblai, toujours sous le modèle
            s, w, g, d, z = le_long(t, q); b = t["coupes"][-2][0] - .2; m = (w < g + .1) & (w > d - .1) & (s > t["s0"] + 1) & (s < b); h[m] = np.minimum(h[m], z[m] - .45)
        n[k] = np.fmin(n[k], h)
    return n


def remblai(p):
    """Vrai là où des points (n, 2) du repère île sont sur un remblai : rien n'y passe dessous, on est forcément sur la chaussée."""
    r = np.zeros(len(p), bool)
    for T, _ in ouvrages():
        for t in T:
            k = np.flatnonzero(shapely.contains_xy(emprise(t), p))
            if len(k): l = le_long(t, p[k]); r[k] |= (l[0] > t["remblai"] + 1.5) & (l[1] < l[2] - .5) & (l[1] > l[3] + .5)      # au ras de la culée et des murs, on est peut-être sur le trottoir du bas
    return r


def bretelles(): return [t for T, _ in ouvrages() for t in T if "bretelle" in t["nom"].lower()]


def sur(t, s, v):                                                    # l'inverse de le_long : à s mètres le long du tablier et v à sa gauche → point du repère île
    A = np.array(t["axe"]); d = np.diff(A, axis=0); l = np.hypot(*d.T); u = d / l[:, None]; sa = t["s_axe"] + np.r_[0, np.cumsum(l)]; s = np.asarray(s, float); i = np.clip(np.searchsorted(sa, s, "right") - 1, 0, len(u) - 1); return A[i] + u[i] * (s - sa[i])[:, None] + np.c_[-u[i][:, 1], u[i][:, 0]] * np.broadcast_to(v, s.shape)[:, None]


def coupe_chaussee(a, b):
    """Vrai pour les liaisons a → b (points du repère île) qui passent d'un trottoir de la Rotonde à l'autre : il n'y a pas de passage piéton sur le pont ni sur la rampe."""
    T = {t["tablier"]: t for t in json.load(open(PONTS))["tabliers"] if t["nom"] == "Pont de la Rotonde"}; pont = shapely.union_all([emprise(T["rampe"]), emprise(T["route"])]).buffer(1)
    r = np.zeros(len(a), bool); k = np.flatnonzero(shapely.contains(pont, shapely.points(a)) & shapely.contains(pont, shapely.points(b)))
    if len(k): L = shapely.union_all([shapely.LineString(np.array(T[n]["axe"])) for n in ("route", "rampe")]); r[k] = shapely.intersects(shapely.linestrings(np.stack([a[k], b[k]], 1)), L)
    return r


def a_pied(L, Y, monde, genre, rues, TB):
    """Les chemins des piétons autour de la Rotonde, d'après les photos de rue : deux trottoirs sur le pont et sa rampe, l'un à l'est, l'autre à l'ouest derrière son muret ; aucun sur la bretelle ; la rue du milieu est aux bus, pas aux piétons. Modifie L (tracés, Lambert 93), Y (altitudes en décimètres), monde (0 : chemin fermé) et genre ; rues : (ligne, largeur, sans voiture ?), repère île. Rend le compte de ce qui a changé."""
    T = {t["tablier"]: t for t in json.load(open(PONTS))["tabliers"] if t["nom"] == "Pont de la Rotonde"}; R, A, B = T["rampe"], T["route"], bretelles()[0]; pont = shapely.union_all([emprise(R), emprise(A)]); tout = pont.union(emprise(B)); n = dict.fromkeys(("remontés sur l'escalier", "fermés", "de la rue des bus au trottoir", "remis sur leur trottoir", "sortis du remblai"), 0)
    tr = lambda r, a, b: shapely.distance(shapely.points(b), r[0]) < r[1] / 2 + a; bus = [r for r in rues if r[2] and r[0].distance(pont) < 3]; e = np.array(R["axe"][-1]) - R["axe"][0]; e /= np.hypot(*e); sens = lambda g: np.abs(np.diff(shapely.get_coordinates(g)[[0, -1]], axis=0)[0] @ e) > .7 * math.dist(*shapely.get_coordinates(g)[[0, -1]]); autos = [r for r in rues if not r[2] and r[0].distance(pont) < 3 and sens(r[0])]      # celles qui suivent le pont, pas celles qui passent dessous
    def ferme(i): n["fermés"] += int(monde[i] > 0); monde[i] = 0
    def bande(p):                                                    # (tablier, s, v, et les deux trottoirs [bas, haut] en v) de chaque point : la rampe après la file de poteaux, le tablier avant
        r, a = le_long(R, p), le_long(A, p); k = a[0] < 15.9; s, v = np.where(k, a[0], r[0]), np.where(k, a[1], r[1]); m = np.interp(s, [2, 10, 16], [-7.4, -6.6, -5.95]); return k, s, v, np.where(k, np.stack([np.full(len(p), 3.8), a[2] - .7]), np.stack([np.full(len(p), 4.8), r[2] - .6])), np.where(k, np.stack([np.full(len(p), -8.), m - .55]), np.stack([r[3] + .5, np.full(len(p), -5.4)]))
    for i, l in enumerate(L):
        if abs(l[0][0] - O[0] - 1590) > 200 or abs(l[0][1] - O[1] - 1010) > 200 or not monde[i] or len(l) < 2: continue
        p = l[:, :2] - O; y = Y[i]
        if genre[i] == 1:                                            # une rue interdite aux voitures passait pour piétonne : celle des bus. On marche au bord, pas dessus
            for g, w, _ in bus:
                q = shapely.points(p); e = shapely.distance(q, g)
                if (e < 2.3).mean() < .7: continue
                s = shapely.line_locate_point(g, q); a, b = (shapely.get_coordinates(shapely.line_interpolate_point(g, x)) for x in (np.clip(s - 1, 0, None), np.clip(s + 1, None, g.length))); u = (b - a) / np.hypot(*(b - a).T)[:, None]; c = shapely.get_coordinates(shapely.line_interpolate_point(g, s)); m = np.c_[-u[:, 1], u[:, 0]]; cote = np.sign(np.median(((p - c) * m).sum(1))); q = c + m * cote * (w / 2 + 1.3)
                if any(tr(r, .2, q).mean() > .4 for r in autos): ferme(i)
                else: p = q; genre[i] = 0; n["de la rue des bus au trottoir"] += 1
                break
            if not monde[i]: continue
        if shapely.LineString(p).distance(tout) > 3: L[i] = np.round(p * 10) / 10 + O; continue
        z, d = TB.z(p + O)
        if genre[i] == 2 and (d < .6).all() and np.ptp(z) > 3: h = np.round(z * 10).astype(int); n["remontés sur l'escalier"] += int((h != y).any()); Y[i] = h; continue
        for t in (R, B):                                             # au sol, mais dans l'épaisseur du remblai : au pied du mur
            s, v, g, b_, h = le_long(t, p); k = (y == 0) & (s > t["remblai"] + 1) & (s < t["s1"] - 3) & (v < g + .3) & (v > b_ - .3) & (h - TB.sol(p + O) > .3); k &= np.minimum(g - v, v - b_) < 1.5
            if k.any(): p = p.copy(); p[k] = sur(t, s[k], np.where(g - v < v - b_, g + .4, b_ - .4)[k]); n["sortis du remblai"] += 1
        s, v, g, b_, h = le_long(B, p); k = (y > 0) & (le_long(R, p)[0] > R["s1"] - .1) & (v < g + 1.5) & (v > g - 1.5) & (s < B["s1"] - .1)      # au bas de la rampe, entre elle et la bretelle : le trottoir est au sol
        if k.any(): p = p.copy(); y = y.copy(); p[k] = sur(B, s[k], g[k] + .5); y[k] = 0
        m = (y > 0) & (shapely.distance(shapely.points(p), tout) < 2.5)
        if m.mean() >= .5:
            loin = shapely.distance(shapely.points(p), pont) > 1.5
            if (loin & m).sum() > .5 * m.sum():
                if shapely.distance(shapely.points(p), emprise(B))[m].mean() < 2: ferme(i); continue
            else:
                k, s, v, E, W = bande(p); route = (v < np.where(k, 3.3, 4.35)) & (v > np.where(k, -5.9, -4.82))
                if route[m].mean() > .5: ferme(i); continue
                est = np.median(v[m]) > 0; q = np.clip(v, *(E if est else W)); q = np.where(m & ~loin, q, v); p = p.copy(); y = y.copy(); j = m & ~loin
                for t, x in ((A, k & j), (R, ~k & j)):
                    if x.any(): p[x] = sur(t, s[x], q[x]); y[x] = np.round(np.interp(s[x], np.array(t["coupes"])[:, 0], np.array(t["coupes"])[:, 3]) * 10 + 1)
                n["remis sur leur trottoir"] += int(np.abs(p + O - l[:, :2]).max() > .06)
        L[i] = np.round(p * 10) / 10 + O; Y[i] = y
    return n


def abaisse(v, o):
    """v : sommets (x, y, z) d'un carré de centre o (Lambert 93). Rend une copie corrigée et le nombre de sommets descendus."""
    v = np.array(v, "f8"); n = niveau(v[:, :2] + o - O, v[:, 2]); avant = v[:, 2].copy(); v[:, 2] = np.fmin(avant, n); return v, int((avant - v[:, 2] > .01).sum())


def resserre(v, f, o):
    """Le sol a de grands triangles sous les ponts : un sommet descendu dans le passage, l'autre resté en haut, et la pente entre les deux traverse encore la rue. Les arêtes qui dépassent de plus de 20 cm le niveau voulu sont coupées en leur milieu, des deux côtés à la fois ; de même celles qui font pencher la chaussée du dessus, au bout du pont, vers le passage. Le terrain ne change pas de forme ici, il gagne seulement des sommets."""
    v, f = np.array(v, "f8"), np.array(f, "i8"); Z = shapely.union_all([shapely.union(z, m) for z, _, m, _ in couloirs()[0]]); shapely.prepare(Z); vus = 0
    for _ in range(60):
        w = abaisse(v, o)[0]; T = np.flatnonzero((np.ptp(w[f][:, :, 2], axis=1) > .2)); T = T[shapely.intersects(Z, shapely.polygons(v[f[T]][:, :, :2] + o - O))] if len(T) else T
        if not len(T): break
        E = np.sort(np.concatenate([f[T][:, [a, b]] for a, b in ((0, 1), (1, 2), (2, 0))]), 1); E = np.unique(E, axis=0); m = (v[E[:, 0]] + v[E[:, 1]]) / 2; l = np.hypot(*(v[E[:, 0], :2] - v[E[:, 1], :2]).T); n = niveau(m[:, :2] + o - O, m[:, 2]); z = (w[E[:, 0], 2] + w[E[:, 1], 2]) / 2; k = np.flatnonzero((l > .8) & (np.isfinite(n) & (z > np.fmin(n, m[:, 2]) + .2) | (_C["g"].query(m[:, :2] + o - O)[0] < .75) & (z < m[:, 2] - .2))); k = k[np.argsort(-l[k])]
        if not len(k): break
        D_ = collections.defaultdict(list); [D_[min(a, b), max(a, b)].append((t, c)) for t in np.unique(np.flatnonzero(np.isin(f, E[k]).any(1))).tolist() for c, (a, b) in enumerate(zip(f[t].tolist(), np.roll(f[t], -1).tolist()))]; pris, plus, sommets = set(), [], []
        for i in k.tolist():
            h = D_[tuple(E[i].tolist())]
            if any(t in pris for t, _ in h): continue
            j = len(v) + len(sommets); sommets.append(m[i])
            for t, c in h: a, b, d = np.roll(f[t], -c).tolist(); f[t] = (a, j, d); plus.append((j, b, d)); pris.add(t)
        v = np.r_[v, np.array(sommets)]; f = np.r_[f, np.array(plus)]; vus += len(sommets)
    return v, f, vus


def carres():
    Z = [shapely.union_all([emprise(t) for t in T]).buffer(AUTOUR) for T, _ in ouvrages()] + [shapely.union(z, m) for z, _, m, _ in couloirs()[0]] + [emprise(t) for t in couloirs()[1]]
    return [n for n, c in CADRES.items() if os.path.exists(f"{D}{n}/sol.npz") and any(shapely.box(*(np.array(c) - np.tile(O, 2))).intersects(z) for z in Z)]


if __name__ == "__main__":
    for n in sys.argv[1:] or carres():
        c = CADRES[n]; f = f"{D}{n}/sol.npz"; q = dict(np.load(f)); o = np.array([(c[0] + c[2]) / 2, (c[1] + c[3]) / 2]); q["v"], q["f"], plus = resserre(q["v"], q["f"], o); v, m = abaisse(q["v"], o); print(f"{n} : {m} sommets descendus, au plus de {(q['v'][:, 2] - v[:, 2]).max():.2f} m, {plus} sommets ajoutés")
        if m: np.savez_compressed(f, v=v.astype("f4"), f=q["f"].astype("u4")); fichiers.sol(f"app/site/jumeau/tuiles/{n}/sol.bin", v, q["f"].astype("i8"), c[2] - c[0])
