"""Cherche ce qui saute ou s'enfonce près des ponts : compare chaque trajet (voitures, bus, trams, vélos, passants) au pont qu'il croise, comme la page le ferait rouler. Ne modifie rien dans la maquette.

    .venv/bin/python -I cartes/jumeau/controle_ponts.py [liste.json]              autour des ponts dessinés : les marches, rangées par lieu et par cause (sans nom : data/jumeau/controle_ponts/liste.json)
    .venv/bin/python -I cartes/jumeau/controle_ponts.py [liste.json] ville        toute la ville : pour vérifier qu'une réparation n'a rien cassé ailleurs
    .venv/bin/python -I cartes/jumeau/controle_ponts.py compare avant.json après.json      ce qui a disparu, ce qui est apparu, ce qui a grandi
    .venv/bin/python -I cartes/jumeau/controle_ponts.py profil 1629 1075 [rayon]  le détail des trajets autour d'un point : distance, altitude suivie, sol, tablier

L'altitude est celle de la page (Trace dans circulation.js) : l'altitude du tracé quand il en porte une, sinon le tablier des grands ponts de la métropole, sinon le sol du maillage affiché (sol.bin, un point par mètre), pas le modèle de l'IGN.
Une voiture suit sa file, décalée de l'axe, puis un virage jusqu'à la rue suivante : on refait les deux, voies rapides comprises, et le virage part de la hauteur vraie du bout de la rue.
chute : plus d'un mètre de haut en 5 m parcourus, raccords compris ; c'est la mesure de l'œil, et celle du critère. écart : le trajet est à plus de 50 cm de toute surface dessinée, en l'air (+) ou enterré (-). marche : une montée ou une descente de plus de 20 %, d'un seul tenant, haute de plus de 80 cm. butte : sous un pont, le sol affiché monte de plus de 50 cm au-dessus de la droite entre ses deux bords. enfoncé : le trajet suit le pont mais roule 30 cm à 2,5 m sous sa chaussée. gabarit : en passant dessous, il reste moins de 2,5 m (2 m à pied) entre le trajet et le dessous supposé du pont, 60 cm sous la chaussée. chaussée des bus : des passants au milieu d'une rue sans voitures, sur un pont.
Repère : mètres depuis (354500, 6688350), x vers l'est, y vers le nord ; dans l'adresse de la page, la deuxième valeur est -y."""
import collections, glob, gzip, json, math, os, struct, sys, time
import numpy as np, shapely
from shapely.strtree import STRtree
RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(RACINE); O = np.array([354500., 6688350.])
C_, T_, SORTIE = "app/site/jumeau/circulation/", "app/site/jumeau/tuiles/", "data/jumeau/controle_ponts/"; MODES = ("voiture", "bus", "tram", "vélo", "à pied"); QUOI = ("tracé", "virage", "arrêt", "liaison"); SAUT, PENTE = .8, .2


# ------------------------------------------------------------------ lire
def lit(nom):
    b = gzip.decompress(open(C_ + nom, "rb").read()); n = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + n]); o = 4 + n; C = {}
    for k, t, m in h["cols"]: C[k] = np.frombuffer(b, t, m, o); o += C[k].nbytes; o += -o % 4
    n = C["n"].astype(int); k = np.cumsum(n) - n; q = np.stack([C["x"], C["y"]], 1).astype(int); q[k] = np.cumsum(np.stack([C["x0"], C["y0"]], 1).astype(int), axis=0); P = np.cumsum(q, axis=0); P -= np.repeat(P[k] - q[k], n, axis=0); return h, C, P / 10., n, k


class Sol:
    """Le sol affiché : la même grille d'un mètre que hauteurs() dans carres.js, gardée d'un passage à l'autre tant que sol.bin ne change pas ; hors des carrés détaillés, le relief que la page y dessine (relief() dans circulation.js)."""
    def __init__(self):
        self.c = {(round(q["o"][0] / 500), round(q["o"][1] / 500)): n for n, q in json.load(open(T_ + "ile/ile.json"))["carres"].items()}; self.g = {}
    def grille(self, nom):
        f = f"{T_}{nom}/sol.bin"; s = os.stat(f); g = f"{SORTIE}sol/{nom}_{s.st_size}_{int(s.st_mtime)}.npy"
        if os.path.exists(g): return np.load(g)
        b = gzip.decompress(open(f, "rb").read()); t = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + t]); n, o = h["n"], 4 + t; assert "s" not in h; v = np.stack([np.cumsum(np.frombuffer(b, "<i2", n, o + 2 * k * n).astype("i8")) for k in range(3)], 1); v = ((v + 32768) % 65536 - 32768) * [h["pas"], h["pas"], h["pasz"]]; o += 2 * n * 6 + 4 * n; o += -o % 4
        e = np.frombuffer(b, "<u4", h["ni"], o).astype("i8"); i = np.r_[0, np.cumsum(e == 0)[:-1]] - e; T = v[i.reshape(-1, 3)] + [250, 250, 0]; lo, hi = T[:, :, :2].min(1), T[:, :, :2].max(1); a = np.clip(np.ceil(lo - 1e-4), 0, 501).astype(int); z = np.clip(np.floor(hi + 1e-4), -1, 500).astype(int); w = np.maximum(z - a + 1, 0); m = w.prod(1); k = np.repeat(np.arange(len(T)), m); r = np.arange(len(k)) - np.repeat(np.cumsum(m) - m, m)
        x, y = a[k, 0] + r % w[k, 0], a[k, 1] + r // w[k, 0]; A, B, C = T[k, 0], T[k, 1], T[k, 2]; D = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1])
        with np.errstate(all="ignore"): p = ((B[:, 1] - C[:, 1]) * (x - C[:, 0]) + (C[:, 0] - B[:, 0]) * (y - C[:, 1])) / D; q = ((C[:, 1] - A[:, 1]) * (x - C[:, 0]) + (A[:, 0] - C[:, 0]) * (y - C[:, 1])) / D
        ok = (np.abs(D) >= 1e-6) & (p >= -1e-4) & (q >= -1e-4) & (p + q <= 1.0002); d = np.full(501 * 501, -np.inf); p, q = p[ok], q[ok]; np.maximum.at(d, (y * 501 + x)[ok], p * A[ok, 2] + q * B[ok, 2] + (1 - p - q) * C[ok, 2]); d = d.reshape(501, 501)
        for j in range(501):                                       # un trou prend la valeur d'à côté
            if not np.isfinite(d[j]).all(): k = np.where(np.isfinite(d[j]), np.arange(501), -1); k = np.maximum.accumulate(k); d[j] = np.where(k >= 0, d[j][np.maximum(k, 0)], d[j - 1, 500] if j else 5)
        os.makedirs(SORTIE + "sol", exist_ok=True); [os.remove(q) for q in glob.glob(f"{SORTIE}sol/{nom}_*.npy")]; d = d.astype("f4"); np.save(g, d); return d
    def pave(self, i, j):
        """Un pavé du relief de la métropole (deplie() dans metropole.js) : 513 × 513 altitudes ; le relief fin s'il existe, sinon celui de loin."""
        if (i, j) in self.g: return self.g[i, j]
        I = self.I; q = I["paves"].get(f"{i}_{j}"); f = f"{T_}metropole/sol_{i}_{j}.bin"
        if q is None: self.g[i, j] = None; return None
        b = gzip.decompress(open(f, "rb").read()) if os.path.exists(f) else self.loin[q["loin"][0]:q["loin"][0] + q["loin"][1]]; N, L = 512, 513; nb, nr = struct.unpack("<II", b[:8]); Q = np.zeros(L * L); Q[[0, N, N * L, N * L + N]] = struct.unpack("<4h", b[8:16]); k = 16 + (nb + 7 >> 3); bits = np.unpackbits(np.frombuffer(b, "u1", k - 16, 16), bitorder="little").tolist(); u = np.frombuffer(b, "u1", 2 * nr, k).astype(int); u = (u[:nr] | u[nr:] << 8).tolist(); VU = {}; kb = kr = 0; q_ = {a: int(Q[a]) for a in (0, N, N * L, N * L + N)}; pile = [(N, N, 0, 0, 0, N), (0, 0, N, N, N, 0)]
        while pile:
            ax, ay, bx, by, cx, cy = pile.pop()
            if abs(ax - cx) + abs(ay - cy) <= 1: continue
            mx, my = ax + bx >> 1, ay + by >> 1; m = my * L + mx
            if m not in VU:
                VU[m] = bits[kb]; kb += 1
                if VU[m]: q_[m] = (q_[ay * L + ax] + q_[by * L + bx] >> 1) + (u[kr] >> 1 ^ -(u[kr] & 1)); kr += 1
            if VU[m]: pile += [(bx, by, cx, cy, mx, my), (cx, cy, ax, ay, mx, my)]
        fait = np.zeros(L * L, bool); a = np.fromiter(q_, int); Q[a] = [q_[x] for x in a]; fait[a] = True; T = np.array([(0, 0, N, N, N, 0), (N, N, 0, 0, 0, N)])
        while abs(T[0, 0] - T[0, 4]) + abs(T[0, 1] - T[0, 5]) > 1:   # le reste : au milieu, tout droit
            m = (T[:, :2] + T[:, 2:4]) // 2; k = m[:, 1] * L + m[:, 0]; v = (Q[T[:, 1] * L + T[:, 0]] + Q[T[:, 3] * L + T[:, 2]]) / 2; w = ~fait[k]; Q[k[w]] = v[w]; T = np.concatenate([np.c_[T[:, 4:], T[:, :2], m], np.c_[T[:, 2:4], T[:, 4:], m]])
        self.g[i, j] = (Q / 20).reshape(L, L); return self.g[i, j]
    def large(self, P):
        """Hors des carrés détaillés : le relief à 8 m autour de Nantes, celui de la métropole au-delà."""
        if not hasattr(self, "I"): self.I = json.load(open(T_ + "metropole/metropole.json")); self.loin = gzip.decompress(open(T_ + "metropole/sol_loin.bin", "rb").read()); q = json.load(open(T_ + "ile/ile.json"))["relief"]; self.r = q, np.frombuffer(gzip.decompress(open(T_ + "ile/relief.bin", "rb").read()), "u1").reshape(q["h"], q["l"]) * q["dz"] + q["z"]
        def lis(d, u, v): u, v = np.clip(u, 0, d.shape[1] - 1.001), np.clip(v, 0, d.shape[0] - 1.001); i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; return (d[j, i] * (1 - a) + d[j, i + 1] * a) * (1 - b) + (d[j + 1, i] * (1 - a) + d[j + 1, i + 1] * a) * b
        q, d = self.r; x, z = P[:, 0], -P[:, 1]; h = lis(d, (x - q["x0"]) / q["pas"] - .5, (z - q["z0"]) / q["pas"] - .5); I = self.I; t = I["t"]; m = np.flatnonzero((x < q["x0"]) | (z < q["z0"]) | (x > q["x0"] + q["l"] * q["pas"]) | (z > q["z0"] + q["h"] * q["pas"])); X = np.clip(x[m], I["boite"][0], I["boite"][2] - 1); Y = np.clip(P[m, 1], I["boite"][1] + 1, I["boite"][3]); c = np.stack([np.floor((X - I["x0"]) / t), np.ceil((Y - I["y0"]) / t) - 1], 1).astype(int)
        for i, j in np.unique(c, axis=0).tolist():
            g = self.pave(i, j); k = np.flatnonzero((c == (i, j)).all(1))
            if g is not None: h[m[k]] = lis(g, (X[k] - I["x0"] - t * i) / t * 512, (I["y0"] + t * (j + 1) - Y[k]) / t * 512)
        return h
    def ign(self, P):
        """Le modèle de terrain de l'IGN, celui que lit jumeau_circulation.py pour poser les trajets."""
        import rasterio
        self.mnt = getattr(self, "mnt", None) or rasterio.open("data/jumeau/ile/MNT_metropole.vrt"); v = np.array([q[0] for q in self.mnt.sample(np.asarray(P, float) + O)], float); return np.where((v == 0) | (v < -50) | (v > 500), np.nan, v)
    def __call__(self, P):
        P = np.asarray(P, float); r = np.full(len(P), np.nan); c = np.floor(P / 500 + .5).astype(int); u, i = np.unique(c, axis=0, return_inverse=True); i = i.ravel()
        for j, k in enumerate(map(tuple, u.tolist())):
            m = np.flatnonzero(i == j)
            if k in self.c:
                n = self.c[k]; self.g[n] = self.g[n] if n in self.g else self.grille(n); d = self.g[n]; q = np.clip(P[m] - np.array(k) * 500 + 250, 0, 499.999); a = q.astype(int); f = q - a; X, Y = a.T; s, t = f.T; r[m] = (d[Y, X] * (1 - s) + d[Y, X + 1] * s) * (1 - t) + (d[Y + 1, X] * (1 - s) + d[Y + 1, X + 1] * s) * t
            else: r[m] = self.large(P[m])
        return r


class Ponts:
    """Tous les tabliers dessinés, un par un : ceux que suit la circulation, et les ponts de chemin de fer, qu'elle ignore mais qui passent au-dessus des rues."""
    def __init__(self):
        self.nom, self.rail, self.quad = [], [], []; J = json.load(open("data/jumeau/ile/ile/ponts.json"))["tabliers"]; M = json.load(open(T_ + "metropole/ponts.json"))
        for t in J:
            A = np.array(t["axe"]); d = np.diff(A, axis=0); l = np.hypot(*d.T); u = d / l[:, None]; sa = t["s_axe"] + np.r_[0, np.cumsum(l)]; K = np.array(t["coupes"]); i = np.clip(np.searchsorted(sa, K[:, 0], "right") - 1, 0, len(u) - 1); c = A[i] + u[i] * (K[:, 0] - sa[i])[:, None]; n = np.c_[-u[i][:, 1], u[i][:, 0]]; self.nom.append(t["nom"] + (" (" + t["tablier"] + ")" if t["tablier"] not in ("route", "passerelle", "rail") else "")); self.rail.append("rail" in t["nom"].lower() or "ferroviaire" in t["nom"].lower()); self.quad.append(np.c_[c + n * K[:, 1:2], c + n * K[:, 2:3], K[:, 3]])
        self.metro = len(self.nom)                                   # à partir d'ici, ceux de la métropole : la page y pose elle-même ce qui roule dans leur sens
        for k, t in enumerate(M["tabliers"]): t = np.array(t); c = (t[:, :2] + t[:, 2:4]) / 2; self.nom.append(min(M["ponts"], key=lambda p: min(math.dist(c[len(c) // 2], q) for q in points(p)))["nom"] if any(len(points(p)) for p in M["ponts"]) else f"grand pont {k}"); self.rail.append(False); self.quad.append(t)
        base = len(self.quad)
        for j in range(self.metro, base):                            # au-delà des culées, la chaussée dessinée continue entre deux murs jusqu'au talus : ponts.json ne le dit pas, la page n'y suit rien
            for fin in (0, -1):
                q = prolonge(self.quad[j], fin, self.dessus())
                if len(q) > 1: self.nom.append(self.nom[j]); self.rail.append(False); self.quad.append(q)
        G, Z, D, B, S = [], [], [], [], []
        for j, t in enumerate(self.quad):
            for p, q in zip(t, t[1:]):
                a, b, c, d = (*p[:2], p[4]), (*p[2:4], p[4]), (*q[2:4], q[4]), (*q[:2], q[4])
                for w in ((a, b, c), (a, c, d)):
                    w = np.array(w); g = shapely.Polygon(w[:, :2])
                    if g.area > .05: M_ = np.c_[w[:, :2], np.ones(3)]; G.append(g); Z.append(np.linalg.solve(M_, w[:, 2])); D.append(j)
        self.g, self.pl, self.d = np.array(G), np.array(Z), np.array(D); self.a = STRtree(self.g); self.rail = np.array(self.rail); self.forme = np.array([shapely.union_all(self.g[self.d == j]) for j in range(len(self.nom))]); self.af = STRtree(self.forme)
        self.suivi = np.array([self.metro <= j < base and any(-3300 < p[0] < 5700 and -3350 < p[1] < 5650 for p in t) for j, t in enumerate(self.quad)])      # porte() dans metropole_ponts.js : seuls ceux qui touchent l'emprise détaillée ; sur Cheviré ou l'A11, on ne suit que l'altitude du tracé
        self.bouts = [shapely.MultiLineString([t[0, :4].reshape(2, 2), t[-1, :4].reshape(2, 2)]) for t in self.quad]
    def dessus(self):
        """Les triangles du dessus des grands ponts de la métropole, tels que dessinés (geometrie() dans metropole_ponts.js)."""
        if hasattr(self, "_d"): return self._d
        b = gzip.decompress(open(T_ + "metropole/ponts.bin", "rb").read()); t = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + t]); o = 4 + t; R = []
        for l in h["lots"]:
            n, m = l["n"], l["nt"]; X = np.stack([np.cumsum(np.frombuffer(b, "<i2", n, o + 2 * k * n).astype("i8")) for k in range(3)], 1); X = (X + 32768) % 65536 - 32768; o += 6 * n; I = np.cumsum(np.frombuffer(b, "<u2", 3 * m, o).astype("i8")) % 65536; o += 6 * m + m + (m & 1)
            if l["fin"]: continue
            T = (np.array(l["o"]) + X * l["pas"])[I.reshape(-1, 3)]; v = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); R.append(T[np.abs(v[:, 2]) > .97 * np.linalg.norm(v, axis=1)])
        self._d = np.concatenate(R); return self._d
    def axe(self, j, p):                                             # direction du tablier j près du point p
        q = self.quad[j]; c = (q[:, :2] + q[:, 2:4]) / 2; b = int(np.argmin(np.hypot(*((c[1:] + c[:-1]) / 2 - p).T))); u = c[b + 1] - c[b]; return u / max(np.hypot(*u), 1e-6)
    def pres(self, P, r):
        """Couples (point, tablier) à moins de r mètres : indice du point, tablier, distance, altitude de la chaussée au point le plus proche."""
        q = shapely.points(P); i, k = self.a.query(q, predicate="dwithin", distance=r); d = shapely.distance(q[i], self.g[k]); o = np.lexsort((d, self.d[k], i)); i, k, d = i[o], k[o], d[o]; m = np.r_[True, (np.diff(i) != 0) | (np.diff(self.d[k]) != 0)] if len(i) else np.zeros(0, bool); i, k, d = i[m], k[m], d[m]; c = np.array(P)[i].reshape(-1, 2).copy(); l = d > 0
        if l.any(): c[l] = shapely.get_coordinates(shapely.shortest_line(self.g[k[l]], q[i[l]]))[::2]
        return i, self.d[k], d, (self.pl[k] * np.c_[c, np.ones(len(c))]).sum(1)


def prolonge(q, fin, T):
    """La suite de la chaussée au-delà du bout d'un tablier, rang par rang : [(gauche, droite, altitude)]."""
    q = q if fin else q[::-1]; a, b = q[-1], q[-2]; G, D, z = a[:2], a[2:4], a[4]; u = (a[:2] + a[2:4] - b[:2] - b[2:4]) / 2; u = u / np.hypot(*u); R = [a.copy()]; V = T.reshape(-1, 3); V = V[np.hypot(*(V[:, :2] - (G + D) / 2).T) < 110]
    for _ in range(40):
        def suite(P): d = V[:, :2] - P; l = d @ u; return (l > .4) & (l < 9.5) & (np.abs(d[:, 0] * u[1] - d[:, 1] * u[0]) < .1 + .06 * l) & (np.abs(V[:, 2] - z) < .15 + .2 * l), l
        (g, lg), (d, ld) = suite(G), suite(D)
        if not g.any() or not d.any(): break
        i, j = np.flatnonzero(g)[lg[g].argmin()], np.flatnonzero(d)[ld[d].argmin()]; w = (V[i, :2] + V[j, :2] - G - D) / 2; G, D, z = V[i, :2], V[j, :2], (V[i, 2] + V[j, 2]) / 2; u = w / np.hypot(*w); R.append(np.r_[G, D, z])
    return np.array(R)


def points(p):                                                      # les points d'un grand pont dans ponts.json de la métropole, quel que soit le nom du champ
    for v in p.values():
        if isinstance(v, list) and v and isinstance(v[0], list) and len(v[0]) >= 2 and isinstance(v[0][0], (int, float)): return [q[:2] for q in v]
    return [(p["x"], p["y"])] if "x" in p else [p["o"][:2]] if isinstance(p.get("o"), list) else []


# ------------------------------------------------------------------ les trajets, comme la page
def serre(P, H, n, pas):
    """Comme le constructeur de Trace : un point au plus tous les « pas » mètres ; entre deux points qui portent une altitude, elle va tout droit, sinon 0. Rend (points, altitudes en dm, nombre par tracé)."""
    t = np.repeat(np.arange(len(n)), n); l = np.r_[0, np.hypot(*np.diff(P, axis=0).T)]; prem = np.r_[True, np.diff(t) != 0]; g = prem | (l >= .02); P, H, t, prem = P[g], H[g].astype(float), t[g], prem[g]; l = np.r_[0, np.hypot(*np.diff(P, axis=0).T)]; m = np.where(prem, 1, np.maximum(np.ceil(l / pas), 1)).astype(int); k = np.repeat(np.arange(len(P)), m); f = (np.arange(len(k)) - np.repeat(np.cumsum(m) - m, m) + 1) / m[k]; a = np.maximum(k - 1, 0); a = np.where(prem[k], k, a)
    X = P[a] + (P[k] - P[a]) * f[:, None]; h = np.where(f == 1, H[k], np.where((H[a] > 0) & (H[k] > 0), H[a] + (H[k] - H[a]) * f, 0)); return X, h, np.bincount(t[k], minlength=len(n))


def assouplit(P, Y, v):
    """L'axe d'une voie rapide, adouci comme dans la page : un point tous les six mètres."""
    fois, mx = (16, 2.) if v >= 70 else (6, .45); x, y, m = [P[0]], [Y[0]], len(P)
    for i in range(1, m):
        l = math.dist(P[i], x[-1])
        if l < 2.5:
            if i < m - 1: continue
            if len(x) > 1: x.pop(); y.pop(); l = math.dist(P[i], x[-1])
        c = max(1, math.ceil(l / 6 - .05)); a, b = x[-1], y[-1]
        for q in range(1, c + 1): t = q / c; x.append(a + (P[i] - a) * t); y.append(Y[i] if q == c else b + (Y[i] - b) * t if b and Y[i] else 0)
    x = np.array(x); a = x.copy()
    for _ in range(fois): a[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
    u = a - x; l = np.hypot(*u.T); return x + u * np.where(l > mx, mx / np.maximum(l, 1e-9), 1)[:, None], np.array(y, float)


def voies(h, C, P, n, k, ici):
    """Les files de chaque rue de « ici » : voitures et vélos, dans chaque sens (voie() de circulation.js). Rend {(rue, sens, file): (points, altitudes)}, raccourcies aux carrefours."""
    S = collections.defaultdict(list); [(S[a].append(2 * e), S[b].append(2 * e + 1)) for e, (a, b) in enumerate(zip(C["a"].tolist(), C["b"].tolist()))]; V = {}; W = C["w"]
    def rayon(nd, e): r = [W[s >> 1] / 20 for s in S[nd] if s >> 1 != e and C["v"][s >> 1]]; return max(r) + 1.2 if len(r) > 1 else 1.2 if r else .1
    rapide = (C["genre"] & 7 == 3) & (C["genre"] & 8 > 0) & (C["v"] > 0); etroit = lambda nd: min((W[s >> 1] / 10 for s in S[nd] if rapide[s >> 1] and W[s >> 1] >= 62), default=None)
    def noeud(nd, g, nf, dec): w = etroit(nd); return dec if w is None else -w / 4 if nf > 1 and not g else w / 4      # auNoeud()
    for e in ici:
        w = W[e] / 10; u = bool(C["genre"][e] & 8); nf = (2 if W[e] >= 62 else 1) if u else 2 if W[e] >= 100 else 1; p0, y0 = P[k[e]:k[e] + n[e]], C["z"][k[e]:k[e] + n[e]].astype(float)
        if n[e] < 2: continue
        for g in ([*range(nf)] if C["v"][e] else []) + ([2] if C["velo"][e] else []):
            if g == 2: dec = (0 if u else w / 4) if not C["v"][e] else max(w / 2 - .45, .6) if u else w / 2 - .4
            else: dec = ((w / 4 if g else -w / 4) if nf == 2 else -.25 if w > 4.4 else 0) if u else w * (.375 if g else .125) if nf == 2 else max(w / 4 - (.12 if w > 5.4 else 0), .98)
            if w < 3.4 and not u and g < 2: dec = max(w / 2 - .95, .35)
            for d in (0,) if u else (0, 1):
                p, y = (p0[::-1], y0[::-1]) if d else (p0, y0); na, nb = (C["b"][e], C["a"][e]) if d else (C["a"][e], C["b"][e]); vite = g < 2 and rapide[e]; de = dec
                if vite: p, y = assouplit(p, y, C["v"][e]); c = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; zo = min(70, c[-1] * .5) or 1; fo = lambda q: (lambda t: t * t * (3 - 2 * t))(np.clip(1 - q / zo, 0, 1)); de = (dec + (noeud(na, g, nf, dec) - dec) * fo(c) + (noeud(nb, g, nf, dec) - dec) * fo(c[-1] - c))[:, None]
                t = np.diff(p, axis=0); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; a, b = np.r_[t[:1], t], np.r_[t, t[-1:]]; m = a + b; nn = np.c_[m[:, 1], -m[:, 0]]; q = p + nn / np.maximum((nn ** 2).sum(1) / 2, .5)[:, None] * de      # à droite : y monte vers le nord
                X, H, _ = serre(q, y, np.array([len(q)]), 4); s = np.r_[0, np.cumsum(np.hypot(*np.diff(X, axis=0).T))]; L = s[-1]; l = np.hypot(*np.diff(p0, axis=0).T).sum()
                s0, s1 = min(rayon(na, e), l * .33, L * .4), L - min(rayon(nb, e), l * .33, L * .4); v = [s0, *s[(s > s0 + .3) & (s < s1 - .3)], s1]; i = np.clip(np.searchsorted(s, v, "right") - 1, 0, len(s) - 2); f = (np.array(v) - s[i]) / np.maximum(s[i + 1] - s[i], 1e-6); V[e, d, g] = (X[i] + (X[i + 1] - X[i]) * f[:, None], np.where((f < 1e-9), H[i], np.where((H[i] > 0) & (H[i + 1] > 0), H[i] + (H[i + 1] - H[i]) * f, 0)), nb)
    return V, S


def virages(V, S, C):
    """D'une file à la suivante (virage() de circulation.js) : la courbe garde l'altitude des deux bouts si tous deux en portent une, sinon elle suit le sol."""
    R = []; nf = lambda e: (2 if C["w"][e] >= 62 else 1) if C["genre"][e] & 8 else 2 if C["w"][e] >= 100 else 1
    for (e, d, g), (p, y, nd) in V.items():
        for s, g_ in [(s, w) for s in S[nd] for w in ((2,) if g == 2 else (min(g, nf(s >> 1) - 1),) if nf(e) > 1 else range(nf(s >> 1)))]:
            f, c = s >> 1, s & 1
            if f == e or c and C["genre"][f] & 8 or not (C["velo"][f] if g == 2 else C["v"][f]): continue
            b = V.get((f, c, g_))
            if not b: continue
            q, z, _ = b; A, B = p[-1], q[0]; u, v = A - p[-2], q[1] - B; u, v = u / max(np.hypot(*u), 1e-6), v / max(np.hypot(*v), 1e-6)
            if u @ v < -.8: continue                                # demi-tour : presque jamais tiré au sort
            l = math.dist(A, B); m = 1 if l < 1 else max(3, min(9, math.ceil(l / 2))); t = np.arange(m + 1)[:, None] / m; w = 1 - t; X = w ** 3 * A + 3 * w * w * t * (A + u * l * .38) + 3 * w * t * t * (B - v * l * .38) + t ** 3 * B; h = y[-1] + (z[0] - y[-1]) * t[:, 0] if y[-1] > 0 and z[0] > 0 else np.zeros(m + 1); R.append((e, d, g, f, c, X, h, g_))
    return R


class Suivi:
    """Des trajets prêts à mesurer : points, altitude suivie, sol, pont."""
    def __init__(self, sol, po): self.sol, self.po = sol, po; self.L = []; self.nb = 0; self.cle = {}; self.lies = []      # cle : (rue, sens, file) ou numéro d'un trajet de bus → rang ; lies : (rang d'un raccord, trajet d'avant, trajet d'après, tout droit)
    def ajoute(self, mode, ids, P, H, n, doux=None, quoi=0, autre=None): self.nb += len(n); self.L.append((np.full(len(n), MODES.index(mode)), np.asarray(ids), P, H, n, np.zeros(len(n), bool) if doux is None else doux, np.full(len(n), quoi), np.full(len(n), -1) if autre is None else np.asarray(autre)))
    def pret(self):
        self.mode, self.id, self.P, self.H, self.n, self.doux, self.quoi, self.autre = (np.concatenate([q[j] for q in self.L]) for j in range(8)); n = self.n; self.k = np.cumsum(n) - n; self.t = np.repeat(np.arange(len(n)), n); P = self.P; self.zs = self.sol(P); self.y = np.where(self.H > 0, self.H / 10, self.zs); i, d, e, z = self.po.pres(P, 12); self.prs = (i, d, e, z)
        t = np.empty_like(P); t[1:-1] = P[2:] - P[:-2]; t[0], t[-1] = P[1] - P[0], P[-1] - P[-2]; prem = np.zeros(len(P), bool); prem[self.k] = True; fin = np.zeros(len(P), bool); fin[self.k + n - 1] = True; t[prem[:]] = np.roll(P, -1, 0)[prem] - P[prem]; t[fin] = P[fin] - np.roll(P, 1, 0)[fin]; self.dir = t / np.maximum(np.hypot(*t.T), 1e-6)[:, None]
        for a, j, h in zip(*(q[self.po.suivi[d] & (e < .01)] for q in (i, d, z))):      # porte() : les grands ponts de la métropole, dans leur sens
            if self.H[a] > 0: continue
            if abs(self.po.axe(j, P[a]) @ self.dir[a]) > .8: self.y[a] = self.zs[a] if h < self.zs[a] < h + 5 else h      # appui() dans circulation.js : le bout du pont plonge sous la route
        self.s = np.r_[0, np.cumsum(np.where(prem[1:], 0, np.hypot(*np.diff(P, axis=0).T)))]; y = self.y.copy()
        for i in np.flatnonzero(self.doux):                          # haut() : sur une voie rapide, la moyenne des trois points de part et d'autre
            a, m = self.k[i], n[i]; q = self.y[a:a + m]
            for j in range(m): r = min(3, j, m - 1 - j); y[a + j] = q[j - r:j + r + 1].mean()
        for t, a, b, droit in self.lies:                            # un raccord part de la hauteur vraie du bout d'un trajet et arrive à celle du début du suivant : c'est là que la page saute
            a, b, i, j = self.k[a] + n[a] - 1, self.k[b], self.k[t], self.k[t] + n[t] - 1; y[i], y[j] = y[a], y[b]
            if droit: l = self.s[i:j + 1] - self.s[i]; y[i:j + 1] = y[a] + (y[b] - y[a]) * (l / max(l[-1], 1e-6))      # « lie » : entre deux voies rapides
        self.y = y; self.prem = prem; r = np.full(len(P), -1); m = e < .5; o = np.flatnonzero(m)[np.argsort(-np.abs(z[m] - y[i_ := self.prs[0][m]]), kind="stable")]; r[self.prs[0][o]] = o; self.dessus = r      # pour chaque point sur ou sous un tablier : le couple dont l'altitude est la plus proche de la sienne
        return self
    def chutes(self, long=5., mini=1.):
        """Ce que voit l'œil : la plus forte différence de hauteur sur 5 m parcourus, raccords compris (6 m du trajet d'avant et 6 m de celui d'après). Une ligne par trajet ou raccord qui dépasse « mini » : (rang, point le plus proche, hauteur signée)."""
        I = [np.arange(len(self.P))]; T = [self.t]
        for t, a, b, _ in self.lies:
            i = np.arange(self.k[a], self.k[a] + self.n[a]); j = np.arange(self.k[b], self.k[b] + self.n[b]); i, j = i[self.s[i[-1]] - self.s[i] < 11][:-1], j[self.s[j] - self.s[j[0]] < 11][1:]; q = np.r_[i, np.arange(self.k[t], self.k[t] + self.n[t]), j]; I.append(q); T.append(np.full(len(q), len(self.n) + t))
        I, T = np.concatenate(I), np.concatenate(T); m = np.r_[False, T[1:] == T[:-1]]; s = np.r_[0, np.cumsum(np.where(m[1:], np.hypot(*np.diff(self.P[I], axis=0).T), 100))]; y = self.y[I]; p = np.flatnonzero(~m); f = np.r_[p[1:], len(I)] - 1; w = np.repeat(np.arange(len(p)), f - p + 1); ok = np.isfinite(y); y = np.where(ok, y, np.interp(s, s[ok], y[ok])); d = np.stack([np.interp(np.minimum(s + long, s[f][w]), s, y) - y, y - np.interp(np.maximum(s - long, s[p][w]), s, y)]); c = np.abs(d).argmax(0); d = d[c, np.arange(len(y))]; R = []
        for a in np.unique(w[np.abs(d) > mini]): q = np.arange(p[a], f[a] + 1); g = q[np.abs(d[q]).argmax()]; R.append((int(T[g] % len(self.n)), int(I[g]), float(d[g])))
        M = {}; [M.__setitem__(t, (t, i, h)) for t, i, h in sorted(R, key=lambda x: abs(x[2]))]; return list(M.values())
    def ecarts(self, mini=.5):
        """Ce qui roule loin de toute surface affichée, sol ou chaussée de pont : (point, écart), positif quand il flotte, négatif quand il est enterré. À moins de 15 m d'un pont : plus loin, ce sont les ponts absents."""
        i, d, e, z = self.prs; g = self.y - self.zs; k = (e < .05) & ~self.po.rail[d]
        for a, h in zip(i[k], z[k]):
            if abs(self.y[a] - h) < abs(g[a]): g[a] = self.y[a] - h
        return [(int(q), float(g[q])) for q in np.unique(i) if abs(g[q]) > mini]
    def marches(self):
        """Une ligne par marche : (trajet, premier point, dernier point, hauteur signée)."""
        dy, ds = np.diff(self.y), np.diff(self.s); m = ~self.prem[1:]; r = m & np.isfinite(dy) & (np.abs(dy) > PENTE * np.maximum(ds, .05)) & (np.abs(dy) > .05); R = []; i = 0; k = np.flatnonzero(r); s = np.sign(dy)
        while i < len(k):
            j = i
            while j + 1 < len(k) and k[j + 1] == k[j] + 1 and s[k[j + 1]] == s[k[i]]: j += 1
            a, b = k[i], k[j] + 1; h = self.y[b] - self.y[a]; i = j + 1
            if abs(h) > SAUT: R.append((int(self.t[a]), int(a), int(b), float(h)))
        return R


# ------------------------------------------------------------------ pourquoi
CAUSES = {"trajet mal posé : bout de rue": "au bord du tablier, le dernier point de la rue est marqué « au sol » : jusqu'au point suivant, ou dans le virage, la page reprend le terrain, donc le vide sous le pont", "trajet mal posé : rue entière": "la rue passe sur le pont, mais tous ses points y sont marqués « au sol » : elle suit le terrain dessous", "raccord du tablier": "le bout du tablier n'est pas à la hauteur du sol : il plonge dessous ou s'arrête au-dessus", "terrain interpolé sous le pont": "il passe dessous, et le terrain y fait une butte ou un trou", "deux ponts confondus": "il change de tablier en route", "sort par le côté": "il quitte le tablier par son bord",
          "liaison entre deux niveaux": "à pied, un raccourci relie un chemin d'en haut à un chemin d'en bas", "bord de quai": "il passe au-dessus du lit du fleuve ou frôle un mur de quai", "pont absent": "il est tenu en l'air, mais aucun tablier dessiné n'est là", "terrain, près d'un pont": "la marche est dans le terrain, à moins de 12 m d'un pont", "terrain, sans pont": "la marche est dans le terrain, plus loin", "escalier réel": "ce n'est pas un défaut"}


def cause(S, a, b, esc, basses):
    """La cause la plus probable d'une marche entre les points a et b d'un trajet (voir CAUSES), et le pont en jeu."""
    po = S.po; i, d, e, z = S.prs; pa, pb = (slice(*np.searchsorted(i, [q, q + 1])) for q in (a, b)); A, B = ([(int(j), float(f), float(h)) for j, f, h in zip(d[q], e[q], z[q])] for q in (pa, pb)); tous = A + B; t = S.t[a]
    if S.mode[t] == 4 and esc(S.P[a], S.P[b]): return "escalier réel", tous[0][0] if tous else -1
    bas = min(S.zs[a], S.zs[b]) < 1.5; j = min(tous, key=lambda q: q[1])[0] if tous else -1; f = min((q[1] for q in tous), default=99)
    if S.quoi[t] == 3: return "liaison entre deux niveaux", j
    if not tous: return "pont absent" if S.H[a] > 0 or S.H[b] > 0 else "bord de quai" if bas else "terrain, sans pont", -1
    porte = lambda q, l: min(((abs(S.y[q] - h) + f, j) for j, f, h in l if f < 1.5 and abs(S.y[q] - h) < .6 and S.H[q] > 0 and not po.rail[j]), default=(9, -1))[1]; ja, jb = porte(a, A), porte(b, B); u = S.P[b] - S.P[a]; u = u / np.hypot(*u) if np.hypot(*u) > .3 else S.dir[a]
    long = lambda j: abs(po.axe(j, S.P[a]) @ u) > .75; mal = "trajet mal posé : " + ("rue entière" if (S.mode[t], S.id[t]) in basses or (S.mode[t], S.autre[t]) in basses else "bout de rue")
    for q, l in ((a, A), (b, B)):                                    # la chaussée du modèle est sous le sol affiché
        if any(f_ < .3 and abs(S.y[q] - h) < .3 and S.zs[q] > h + .3 and not po.rail[i_] for i_, f_, h in l): return "raccord du tablier", next(i_ for i_, f_, h in l if abs(S.y[q] - h) < .3)
    if ja >= 0 and jb >= 0 and ja != jb: return "deux ponts confondus", ja
    if ja >= 0 or jb >= 0:
        j, q, l = (ja, b, B) if ja >= 0 else (jb, a, A); f = next((f for i_, f, _ in l if i_ == j), 99)
        if f < .5: return mal if long(j) or S.mode[t] < 3 else "sort par le côté", j
        g = shapely.LineString([S.P[a], S.P[b]]).intersection(po.forme[j].boundary); g = g if not g.is_empty else shapely.Point(S.P[q]); return "raccord du tablier" if po.bouts[j].distance(g) < 1.2 else "sort par le côté", j
    if S.H[a] > 0 and S.H[b] > 0 or (S.H[a] > 0 or S.H[b] > 0) and f > 1.5: return "pont absent", j
    if f < 1.5 and long(j) and not po.rail[j] and any(abs(S.y[q] - h) < 1 for q, l in ((a, A), (b, B)) for i_, f_, h in l if i_ == j): return mal, j      # un bout au niveau de la chaussée, l'autre dans le trou sous le tablier
    return "bord de quai" if bas else "terrain, près d'un pont" if f > 4 else "terrain interpolé sous le pont", j


def controle(ville=False, autour=30.):
    t0 = time.time(); sol, po = Sol(), Ponts(); S = Suivi(sol, po); vus = {}; basses = set()
    def au_sol(modes, P, z, n, k, ids):                             # les tracés dont au moins deux points sont au sol sous un tablier qu'ils devraient suivre
        l = np.concatenate([np.arange(k[i], k[i] + n[i]) for i in ids]); e = np.repeat(ids, n[ids]); l, e = l[z[l] == 0], e[z[l] == 0]; i, j, d, h = po.pres(P[l], .5); m = ~po.rail[j] & (h - sol(P[l[i]]) > .6); c = collections.Counter()
        for a, b in zip(i[m], j[m]):
            q = l[a]; t = P[min(q + 1, k[e[a]] + n[e[a]] - 1)] - P[max(q - 1, k[e[a]])]
            if abs(po.axe(b, P[q]) @ t) > .75 * np.hypot(*t): c[e[a]] += 1
        for x, y in c.items():
            if y > 1: basses.update((MODES.index(m), x) for m in modes)
    def pres(P, n):                                                 # les tracés à moins de « autour » mètres d'un tablier
        i = np.repeat(np.arange(len(n)), n); L = shapely.linestrings(P, indices=i) if (n > 1).all() else np.array([shapely.LineString(P[a:a + m]) if m > 1 else shapely.Point(P[a]) for a, m in zip(np.cumsum(n) - n, n)]); return np.arange(len(n)) if ville else np.unique(po.af.query(L, predicate="dwithin", distance=autour)[0])
    h, C, P, n, k = lit("reseau.bin"); R = (h, C); ici = [e for e in pres(P, n).tolist() if C["v"][e] or C["velo"][e]]; au_sol(("voiture", "vélo"), P, C["z"], n, k, ici); V, SO = voies(h, C, P, n, k, ici); vi = virages({q: v for q, v in V.items()}, SO, C) if not ville else []
    if ville: near = set(np.unique(po.af.query(np.array([shapely.LineString(P[k[e]:k[e] + n[e]]) for e in ici if n[e] > 1]), predicate="dwithin", distance=autour)[0]).tolist()); l = [e for e in ici if n[e] > 1]; near = {l[q] for q in near}; vi = virages({q: v for q, v in V.items() if q[0] in near}, SO, C)
    for m, test in (("voiture", lambda g: g < 2), ("vélo", lambda g: g == 2)):
        l = [q for q in V if test(q[2])]; S.cle.update({q: S.nb + a for a, q in enumerate(l)}); X, H, nn = serre(np.concatenate([V[q][0] for q in l]), np.concatenate([V[q][1] for q in l]), np.array([len(V[q][0]) for q in l]), 5); S.ajoute(m, [q[0] for q in l], X, H, nn, np.array([q[2] < 2 and C["genre"][q[0]] & 7 == 3 and bool(C["genre"][q[0]] & 8) for q in l]))
        l = [q for q in vi if test(q[2])]; rap = lambda e: C["genre"][e] & 7 == 3 and C["genre"][e] & 8 > 0
        def bout(q): a, b = V[q[0], q[1], q[2]], V[q[3], q[4], q[7]]; return np.concatenate([a[0][-1:] , q[5], b[0][:1]]), np.concatenate([a[1][-1:], q[6], b[1][:1]])
        if l:                                                       # le virage, précédé du bout de la file et suivi du début de l'autre : une marche sèche y a une longueur nulle
            S.lies += [(S.nb + a, S.cle[q[:3]], S.cle[q[3], q[4], q[7]], q[2] < 2 and rap(q[0]) and rap(q[3])) for a, q in enumerate(l)]; B = [bout(q) for q in l]; X, H = np.concatenate([b[0] for b in B]), np.concatenate([b[1] for b in B]); S.ajoute(m, [q[0] for q in l], X, H, np.array([len(b[0]) for b in B]), quoi=1, autre=[q[3] for q in l])
    h, C, P, n, k = lit("horaires.bin"); c = 0; quoi = {}; passe = collections.Counter(); suite = set(); par = [0] * len(C["pl"])
    for l, m in zip(C["pl"].tolist(), C["pn"].tolist()):
        ty = h["lignes"][l][3]; q = C["pp"][c:c + m - 1].tolist(); c += m - 1
        for i in q: quoi[i] = "tram" if ty == 0 else "bateau" if ty == 4 else "bus"; passe[i] += 1; vus.setdefault(i, set()).add(h["lignes"][l][0])
        if ty != 4: suite.update(zip(q, q[1:]))
    ici = set(pres(P, n).tolist()); au_sol(("bus", "tram"), P, C["z"], n, k, sorted(ici))
    for m in ("bus", "tram"):
        l = [i for i in sorted(ici) if quoi.get(i) == m]; X, H, nn = serre(np.concatenate([P[k[i]:k[i] + n[i]] for i in l]), np.concatenate([C["z"][k[i]:k[i] + n[i]] for i in l]), n[l], 6); S.cle.update({i: S.nb + a for a, i in enumerate(l)}); S.ajoute(m, l, X, H, nn)
        l = [(a, b) for a, b in sorted(suite) if a in ici and b in ici and quoi[a] == m and n[a] and n[b]]
        S.lies += [(S.nb + i, S.cle[a], S.cle[b], False) for i, (a, b) in enumerate(l)]
        if l: S.ajoute(m, [a for a, _ in l], np.concatenate([[P[k[a] + n[a] - 1], P[k[b]]] for a, b in l]), np.array([[C["z"][k[a] + n[a] - 1], C["z"][k[b]]] for a, b in l], float).ravel(), np.full(len(l), 2), quoi=2, autre=[b for _, b in l])
    h, C, P, n, k = lit("marche.bin"); ici = [i for i in pres(P, n).tolist() if C["monde"][i] and n[i] > 1]; au_sol(("à pied",), P, C["z"], n, k, ici); X, H, nn = serre(np.concatenate([P[k[i]:k[i] + n[i]] for i in ici]), np.concatenate([C["z"][k[i]:k[i] + n[i]] for i in ici]), n[ici], 3); S.ajoute("à pied", ici, X, H, nn); g = set(ici)
    e = np.stack([k, k + n - 1], 1).ravel(); src = np.repeat(np.arange(len(e)), C["nl"]); v = (C["lien"] + 2 * src) >> 1; m = (src < v) & np.isin(src >> 1, ici) & np.isin(v >> 1, ici); a, b = e[src[m]], e[v[m]]; S.ajoute("à pied", src[m] >> 1, np.stack([P[a], P[b]], 1).reshape(-1, 2), np.stack([C["z"][a], C["z"][b]], 1).ravel(), np.full(len(a), 2), quoi=3, autre=v[m] >> 1)
    S.pret(); print("  trajets lus :", dict(zip(MODES, np.bincount(S.mode, minlength=5).tolist())), "· %.0f s" % (time.time() - t0), flush=True)
    F = [f for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"] if f["geometry"]]; ES = [shapely.LineString(np.array(f["geometry"]["coordinates"])[:, :2] - O) for f in F if f["properties"]["nature"] == "Escalier"]
    AE = STRtree(ES); ge = C["genre"]; esc = lambda a, b: len(AE.query(shapely.LineString([a, b]) if math.dist(a, b) > .01 else shapely.Point(a), predicate="dwithin", distance=3)) > 0
    L = []
    SM = S.marches(); loin = shapely.distance(shapely.points([(S.P[a] + S.P[b]) / 2 for _, a, b, _ in SM]), po.forme[:, None]).min(0) if SM else []; SM = [q for q, d in zip(SM, loin) if ville or d < autour]; zi = sol.ign(np.array([S.P[q] for _, a, b, _ in SM for q in (a, b)])).reshape(-1, 2) if SM else []
    for (t, a, b, hh), (ia, ib) in zip(SM, zi):
        c, j = cause(S, a, b, esc, basses); ya, yb = (S.y[q] if S.H[q] > 0 or abs(S.y[q] - S.zs[q]) > .3 else i_ for q, i_ in ((a, ia), (b, ib))); c = "escalier réel" if S.mode[t] == 4 and ge[S.id[t]] == 2 else c; m = (S.P[a] + S.P[b]) / 2; q = b if hh < 0 else a; l = min((a, b), key=lambda i: S.y[i]); L.append({"mode": MODES[S.mode[t]], "id": int(S.id[t]), "quoi": QUOI[S.quoi[t]], "vers": int(S.autre[t]), "p": m.round(1).tolist(), "h": round(hh, 2), "sens": np.round(S.P[l] - S.P[a + b - l], 1).tolist(), "cause": c, "ign": bool(abs(yb - ya) < .5 * abs(hh)), "pont": int(j), "y": [round(float(S.y[a]), 2), round(float(S.y[b]), 2)], "porte": [bool(S.H[a] > 0), bool(S.H[b] > 0)], "sol": [round(float(S.zs[a]), 2), round(float(S.zs[b]), 2)], "genre": "marche"})
    mal = [(q["mode"], q["id"], q["p"], q["cause"]) for q in L if q["cause"].startswith("trajet mal posé")]      # la chute d'un bout de rue se fait parfois en deux ou trois marches : elles ont la même cause
    for q in L:
        if q["cause"].startswith("terrain"): q["cause"] = next((c for md, i, p, c in mal if md == q["mode"] and i in (q["id"], q["vers"]) and math.dist(p, q["p"]) < 15), q["cause"])
    CH = [q for q in S.chutes() if S.mode[q[0]] < 4]; loin = shapely.distance(shapely.points([S.P[i] for _, i, _ in CH]), po.forme[:, None]) if CH else np.zeros((1, 0)); j = loin.argmin(0)
    for (t, i, h_), a, l in zip(CH, j, loin.min(0)):
        if ville or l < autour: L.append({"mode": MODES[S.mode[t]], "id": int(S.id[t]), "quoi": QUOI[S.quoi[t]], "vers": int(S.autre[t]), "p": S.P[i].round(1).tolist(), "h": round(h_, 2), "pont": int(a), "loin": round(float(l), 1), "cause": "près d'un pont" if l < 12 else "terrain, sans pont", "genre": "chute", "y": [round(float(S.y[i]), 2)], "sol": [round(float(S.zs[i]), 2)], "porte": [bool(S.H[i] > 0)]})
    P_ = {}                                                         # par trajet, le pire écart seulement
    for i, h_ in S.ecarts():
        q = (S.mode[S.t[i]], S.id[S.t[i]])
        if S.quoi[S.t[i]] < 2 and (q not in P_ or abs(P_[q][1]) < abs(h_)): P_[q] = i, h_
    ij, dj, ej, _ = S.prs; pj = dict(zip(ij[np.argsort(-ej)].tolist(), dj[np.argsort(-ej)].tolist()))
    for (m, a), (i, h_) in P_.items(): L.append({"mode": MODES[m], "id": int(a), "p": S.P[i].round(1).tolist(), "h": round(h_, 2), "pont": pj.get(i, -1), "genre": "écart", "y": [round(float(S.y[i]), 2)], "sol": [round(float(S.zs[i]), 2)], "porte": [bool(S.H[i] > 0)]})
    # sous un pont : dans la butte, ou sans la place de passer
    i, d, e, z = S.prs; o = (e < .01) & (z - S.y[i] > .3) & (z - S.y[i] < 3.1); note = lambda q, g, h_, j: L.append({"mode": MODES[S.mode[S.t[q]]], "id": int(S.id[S.t[q]]), "p": S.P[q].round(1).tolist(), "h": round(float(h_), 2), "pont": int(j), "genre": g, "y": [round(float(S.y[q]), 2)], "sol": [round(float(S.zs[q]), 2)], "porte": [bool(S.H[q] > 0)]})
    for q, j, h_ in zip(i[o].tolist(), d[o].tolist(), z[o].tolist()):
        long = abs(po.axe(j, S.P[q]) @ S.dir[q]) > .8 and not po.rail[j]
        if long and h_ - S.y[q] < 2.5: note(q, "enfoncé", h_ - S.y[q], j)      # il suit le pont, mais dessous : dans la dalle
        elif not long and h_ - .6 - S.y[q] < (2 if S.mode[S.t[q]] == 4 else 2.5): note(q, "gabarit", h_ - .6 - S.y[q], j)
    # la fausse butte : le sol sous le tablier, comparé à la droite entre les deux bords, trois mètres dehors
    dans = np.full(len(S.P), -1); o = (e < 1) & (d < len(po.nom)); dans[i[o]] = d[o]; q = 0; D = np.flatnonzero(dans >= 0)
    while q < len(D):
        r = q
        while r + 1 < len(D) and D[r + 1] == D[r] + 1 and S.t[D[r + 1]] == S.t[D[q]]: r += 1
        a, b, t, j = D[q], D[r], S.t[D[q]], dans[D[(q + r) // 2]]; q = r + 1; k0, k1 = S.k[t], S.k[t] + S.n[t] - 1
        while a > k0 and dans[a] >= 0: a -= 1
        while b < k1 and dans[b] >= 0: b += 1
        if dans[a] >= 0 or dans[b] >= 0 or S.s[b] - S.s[a] > 90 or S.H[a] > 0 or S.H[b] > 0: continue
        m = np.arange(a, b + 1); y = np.interp(S.s[m], S.s[[a, b]], S.zs[[a, b]]); w = S.zs[m] - y; g = int(np.argmax(w))
        if S.H[m[g]] > 0 and S.y[m[g]] > S.zs[m[g]] + .3: continue      # il passe dessus
        if w[g] > .5 and abs(S.zs[b] - S.zs[a]) < .1 * (S.s[b] - S.s[a]) + .5: note(int(m[g]), "butte", w[g], j)
    # passants sur la chaussée d'un pont réservée aux bus
    rh, RC = R; _, _, RP, rn, rk = lit("reseau.bin"); r = [e for e in pres(RP, rn).tolist() if not RC["v"][e] and RC["genre"][e] & 7 < 4 and rn[e] > 1]; RL = np.array([shapely.LineString(RP[rk[e]:rk[e] + rn[e]]) for e in r]); hb, HC, HP, hn, hk = lit("horaires.bin"); BL = STRtree([shapely.LineString(HP[hk[i]:hk[i] + hn[i]]) for i in quoi if quoi[i] == "bus" and hn[i] > 1])
    pi = (S.mode[S.t] == 4) & (S.H > 0) & (S.dessus >= 0); q = np.flatnonzero(pi); q = q[np.abs(S.prs[3][S.dessus[q]] - S.y[q]) < .6]
    if len(q) and len(r):
        A = STRtree(RL); x, y = A.query(shapely.points(S.P[q]), predicate="dwithin", distance=4); dd = shapely.distance(shapely.points(S.P[q[x]]), RL[y]); w = RC["w"][np.array(r)[y]] / 10; ok = dd < w / 2 - .3; ok &= np.array([len(BL.query(shapely.points(*S.P[q[a]]), predicate="dwithin", distance=3)) > 0 for a in x], bool)
        ok &= np.array([abs(np.dot(S.dir[q[a]], (lambda l, t: (lambda v: v / max(np.hypot(*v), 1e-6))(np.diff(shapely.get_coordinates(shapely.line_interpolate_point(l, [max(t - 1, 0), min(t + 1, l.length)])), axis=0)[0]))(RL[b], shapely.line_locate_point(RL[b], shapely.points(*S.P[q[a]]))))) > .85 for a, b in zip(x, y)], bool)      # il la longe ; la traverser est permis
        for a in np.unique(q[x[ok]]): L.append({"mode": "à pied", "id": int(S.id[S.t[a]]), "p": S.P[a].round(1).tolist(), "h": 0, "pont": int(S.prs[1][S.dessus[a]]), "genre": "chaussée des bus", "y": [round(float(S.y[a]), 2)], "sol": [round(float(S.zs[a]), 2)], "porte": [True]})
    noms = [(f["properties"]["nom_voie_ban_gauche"], f["geometry"]["coordinates"]) for f in F if f["properties"]["nom_voie_ban_gauche"]]; G = STRtree([shapely.LineString(np.array(c)[:, :2] - O) for _, c in noms]); return L, S, po, vus, passe, lambda p: noms[int(G.nearest(shapely.Point(p)))][0]


def range_(L, po, vus, passe, rue, rayon=28.):
    """Regroupe par genre et par lieu. Un trajet ne compte qu'une fois par lieu."""
    R = []
    for g in ("chute", "marche", "écart", "enfoncé", "butte", "gabarit", "chaussée des bus"):
        l = [q for q in L if q["genre"] == g]
        if not l: continue
        P = np.array([q["p"] for q in l]); poids = np.array([{"voiture": 3, "bus": 3, "tram": 3, "vélo": 1.5, "à pied": 1}[q["mode"]] * (abs(q["h"]) if g != "gabarit" else 1) for q in l]); libre = np.ones(len(l), bool)
        while libre.any():
            i = int(np.argmax(np.where(libre, poids, -1))); m = libre & (np.array([q["pont"] == l[i]["pont"] for q in l]) if g == "chaussée des bus" else np.hypot(*(P - P[i]).T) < rayon); libre &= ~m; q = [l[k] for k in np.flatnonzero(m)]; o = {}
            for md in MODES:
                w = [x for x in q if x["mode"] == md]
                if w: h = [abs(x["h"]) for x in w]; o[md] = {"trajets": len({x["id"] for x in w}), "pire": max(h) if g != "gabarit" else min(x["h"] for x in w), "plus d'un mètre": len({x["id"] for x in w if abs(x["h"]) > 1}) if g in ("marche", "chute") else None}
            li = sorted({n for x in q if x["mode"] in ("bus", "tram") for n in vus.get(x["id"], ())}); j = collections.Counter(x["pont"] for x in q if x["pont"] >= 0).most_common(1); r = {"genre": g, "x": round(float(P[i][0])), "y": round(float(P[i][1])), "vue": "%d,%d" % (round(P[i][0]), -round(P[i][1])), "rue": rue(P[i]), "pont": po.nom[j[0][0]] if j else "", "modes": o, "lignes": li, "pire": l[i]}
            if g == "marche": c = collections.Counter(); [c.update({x["cause"]: abs(x["h"]) * (3 if x["mode"] != "à pied" else 1) * (x["cause"] != "escalier réel")}) for x in q]; r["causes"] = {a: round(b, 1) for a, b in c.most_common()}; r["cause"] = next(iter(r["causes"])); r["sol affiché différent de l'IGN"] = round(float(np.mean([x["ign"] for x in q])), 2); r["sens"] = sens(l[i])
            r["note"] = round(sum((3 if md in ("voiture", "bus", "tram") else 1) * v["trajets"] * (v["pire"] if g != "gabarit" else 1) for md, v in o.items()), 1); r["tout"] = [{k: x[k] for k in ("mode", "quoi", "id", "vers", "p", "h", "y", "sol", "porte", "cause", "ign", "loin") if k in x} for x in q]; R.append(r)
    return sorted(R, key=lambda r: -r["note"])


def sens(m):                                                        # de quel côté l'on tombe
    x, y = m["sens"]; c = ("est", "nord-est", "nord", "nord-ouest", "ouest", "sud-ouest", "sud", "sud-est")[round(math.atan2(y, x) / (math.pi / 4)) % 8] if math.hypot(x, y) > .05 else "sur place"
    return "le côté bas est vers " + c if c != "sur place" else "chute sur place"


def compte(R, L):
    c = collections.defaultdict(lambda: [set(), set()])
    for q in L:
        if q["genre"] == "marche" and q["cause"] != "escalier réel": k = (q["cause"], q["mode"]); c[k][0].add(q["id"]); abs(q["h"]) > 1 and c[k][1].add(q["id"])
    return {ca: {m: [len(c[ca, m][0]), len(c[ca, m][1])] for m in MODES if (ca, m) in c} for ca in sorted({k[0] for k in c})}


def compare(a, b):
    A, B = (json.load(open(f))["lieux"] for f in (a, b))
    for g in ("chute", "marche", "écart", "enfoncé"):               # trajet par trajet : un saut nouveau ne se cache pas derrière un ancien du même endroit
        U, V = ({}, {}); [W.__setitem__(k, max(W.get(k, (0,)), (abs(q["h"]), q["p"], q["h"]))) for W, X in ((U, A), (V, B)) for r in X if r["genre"] == g for q in r["tout"] for k in [(q["mode"], q["id"], q.get("quoi"), q.get("vers"))]]
        for m in MODES: u, v = ([q for k, q in W.items() if k[0] == m] for W in (U, V)); n = [(k[1], k[3], *q[1:], "avant", round(U.get(k, (0,))[0], 2)) for k, q in V.items() if k[0] == m and q[0] > U.get(k, (0,))[0] + .25 and q[0] > (1 if g in ("chute", "marche") else .5)]; print("%-8s %-8s trajets %4d → %4d · pire %.2f → %.2f · nouveaux ou plus hauts %d" % (g, m, len(u), len(v), max([q[0] for q in u], default=0), max([q[0] for q in v], default=0), len(n)), sorted(n, key=lambda q: -abs(q[3]))[:12])
    f = lambda q, l: next((r for r in l if r["genre"] == q["genre"] and math.hypot(r["x"] - q["x"], r["y"] - q["y"]) < 32), None); pire = lambda r: max([v["pire"] for v in r["modes"].values()], key=abs)
    for t, l, m in (("disparus", A, B), ("nouveaux", B, A)): q = [r for r in l if not f(r, m)]; print(t, len(q)); [print("  ", r["genre"], r["vue"], r["rue"], r["pont"], {k: (v["trajets"], v["pire"]) for k, v in r["modes"].items()}) for r in q[:60]]
    for r in B:
        q = f(r, A)
        if q and r["genre"] == "marche":
            for m, v in r["modes"].items():
                if v["pire"] > q["modes"].get(m, {"pire": 0})["pire"] + .2: print("  plus haut", r["vue"], r["rue"], m, q["modes"].get(m, {}).get("pire"), "→", v["pire"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["compare"]: compare(*a[1:3]); sys.exit()
    if a[:1] == ["profil"]:
        x, y, r = float(a[1]), float(a[2]), float(a[3]) if len(a) > 3 else 12; L, S, po, *_ = controle(); D = np.hypot(*(S.P - (x, y)).T) < r; i, d, e, z = S.prs
        for t in np.unique(S.t[D]):
            m = np.flatnonzero((S.t == t) & (np.hypot(*(S.P - (x, y)).T) < r + 25)); print(MODES[S.mode[t]], S.id[t], "·", [(*S.P[q].round(0).astype(int).tolist(), "suit", round(float(S.y[q]), 1), "sol", round(float(S.zs[q]), 1), "porté" if S.H[q] else "", [(po.nom[j][:22], round(float(f), 1), round(float(h), 1)) for j, f, h in zip(*(w[slice(*np.searchsorted(i, [q, q + 1]))] for w in (d, e, z))) if f < 4]) for q in m][:16])
        sys.exit()
    ville = "ville" in a; f = next((q for q in a if q.endswith(".json")), SORTIE + "liste.json"); t = time.time(); L, S, po, vus, passe, rue = controle(ville); R = range_(L, po, vus, passe, rue); os.makedirs(os.path.dirname(f) or ".", exist_ok=True); c = compte(R, L); json.dump({"date": time.strftime("%Y-%m-%d %H:%M"), "ville": ville, "causes": CAUSES, "tracés avec une marche [plus de 0,8 m, plus de 1 m]": c, "lieux": R}, open(f, "w"), ensure_ascii=False, indent=1)
    for k, v in c.items(): print("  %-34s" % k, v)
    print("  lieux :", dict(collections.Counter(r["genre"] for r in R)), "→", f, "· %.0f s" % (time.time() - t))
