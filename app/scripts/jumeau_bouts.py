"""Les bouts de ponts : plus de marche là où une rue, un bus, un tram ou un chemin monte sur un tablier ou en descend. Étape « bouts » de jumeau_circulation.py, à lancer après « sous_ponts ».

    .venv/bin/python -I app/scripts/jumeau_bouts.py        environ 4 minutes ; relancer ne change presque plus rien : cinq pistes cyclables y gagnent deux points

Le défaut : dans la page, un point de rue porte une altitude (il est sur un tablier) ou suit le sol affiché. Au bord d'un pont, un seul point oublié et la file, ou le virage au carrefour, plonge dans le vide sous le tablier.
La règle, la même partout :
  1. l'étage se transmet de proche en proche : si une rue est sur un tablier, celle qui la prolonge ou la croise au même carrefour y est aussi, tant qu'elle reste dans son emprise. Deux rues superposées n'ont pas de carrefour commun ;
  2. entre le bout du tablier et le sol, on descend tout droit jusqu'au premier endroit où le sol affiché est sain sous toutes les files, à PORTEE mètres au plus ;
  3. à un carrefour touché par 1 ou 2, toutes les rues partent de la même altitude : le virage va alors droit de l'une à l'autre ;
  4. s'il reste une marche dans le terrain tout près d'un pont, la rue la prend en pente douce (PENTE).
Seuls sont touchés les endroits où le contrôle (cartes/jumeau/controle_ponts.py) trouve une marche de plus de SEUIL. Le sol lu est celui que la page affiche (sol.bin), pas le modèle de l'IGN.

Ce qui change dans les fichiers : l'altitude des points près des ponts, et quelques points ajoutés sur le même tracé. Le nombre et l'ordre des rues ne bougent pas : la simulation des bouchons s'y réfère.
En plus, pour les bus : un arrêt accroché par erreur à une voie rapide qui passe au-dessus est remis sur la rue du bas. Pour les passants : ils quittent la chaussée des bus pour le trottoir du pont, et un raccourci ne relie plus deux étages, sauf par un escalier."""
import collections, math, sys
import numpy as np, shapely
from scipy.spatial import cKDTree
from shapely.strtree import STRtree
SEUIL, PORTEE, RAIDE, PENTE = .45, 40, .15, .15      # marche tolérée (m) ; jusqu'où chercher un sol sain (m) ; pente qui ne gêne pas ; pente donnée à une marche du terrain
MODES = {"reseau.bin": ("voiture", "vélo"), "horaires.bin": ("bus", "tram"), "marche.bin": ("à pied",)}


class Bouts:
    def __init__(self, M, K, nom):
        self.M, self.K, self.nom = M, K, nom; self.sol, self.po = K.Sol(), K.Ponts(); self.rues = nom == "reseau.bin"; self.tard = False
    def vite(self, e): return self.rues and self.C["genre"][e] & 7 == 3 and self.C["genre"][e] & 8 > 0
    def lit(self):
        self.h, self.C, P, n, k = self.K.lit(self.nom); self.n = len(n); self.L = [P[a:a + m] for a, m in zip(k, n)]; self.Z = [self.C["z"][a:a + m].astype(int) for a, m in zip(k, n)]; self.S = collections.defaultdict(list)
        if self.rues: self.A = np.stack([self.C["a"], self.C["b"]], 1).astype(int)
        elif self.nom == "horaires.bin": N = {}; self.A = np.array([[N.setdefault((round(p[c][0]), round(p[c][1])), len(N)) if len(p) else -1 for c in (0, -1)] for p in self.L])      # un arrêt : là où un tracé finit et où le suivant commence
        else: self.A = np.arange(2 * self.n).reshape(-1, 2)          # un bout de chemin est relié à d'autres par des raccourcis, pas par un carrefour
        for e, (a, b) in enumerate(self.A.tolist()): self.S[a].append((e, 0)); self.S[b].append((e, -1))
    # -------------------------------------------------------------- l'étage
    def tablier(self, e):
        """Pour chaque point du tracé e : l'altitude des tabliers routiers à moins de 60 cm."""
        i, j, d, h = self.po.pres(self.L[e], .6); r = [[] for _ in self.L[e]]; g = self.sol(self.L[e])
        for a, b, c in zip(i.tolist(), j.tolist(), h.tolist()):
            if not self.po.rail[b] and not c < g[a] - .15 < c + 5: r[a].append(c)      # le bout d'un grand pont plonge sous la route : là, on roule sur le sol
        return r
    def etages(self, ici):
        """Transmet l'étage de proche en proche. self.on[e] : altitude du tablier en chaque point, nan au sol."""
        T = {e: self.tablier(e) for e in ici}; on = {e: np.full(len(self.L[e]), np.nan) for e in ici}; pile = []
        for e in ici:
            for i, l in enumerate(T[e]):
                y = self.Z[e][i] / 10; l = [h for h in l if abs(h - y) < .6]
                if y > 0 and l: on[e][i] = min(l, key=lambda h: abs(h - y)); pile.append((e, i))
        def pose(e, i, y, l):
            c = [h for h in T[e][i] if abs(h - y) < .4 + .15 * l]
            if c and np.isnan(on[e][i]): on[e][i] = min(c, key=lambda h: abs(h - y)); pile.append((e, i))
        while pile:
            e, i = pile.pop(); y = on[e][i]; p = self.L[e]
            for j in (i - 1, i + 1):
                if 0 <= j < len(p): pose(e, j, y, math.dist(p[i], p[j]))
            for c in {0: (0,), len(p) - 1: (-1,)}.get(i, ()) if len(p) > 1 else (0, -1):
                for f, d in self.S[int(self.A[e][c])]:
                    if f in on and f != e: pose(f, d % len(self.L[f]), y, math.dist(p[i], self.L[f][d]))
        self.on = on
    # -------------------------------------------------------------- les files
    def files(self, e):
        """Écarts des files à l'axe, vers la droite dans le sens du tracé (voie() dans circulation.js)."""
        if not self.rues: return np.zeros(1)
        C = self.C; w = C["w"][e] / 10; u = bool(C["genre"][e] & 8); nf = (2 if C["w"][e] >= 62 else 1) if u else 2 if C["w"][e] >= 100 else 1; r = {0.}
        for g in ([*range(nf)] if C["v"][e] else []) + ([2] if C["velo"][e] else []):
            if g == 2: d = (0 if u else w / 4) if not C["v"][e] else max(w / 2 - .45, .6) if u else w / 2 - .4
            else: d = ((w / 4 if g else -w / 4) if nf == 2 else -.25 if w > 4.4 else 0) if u else w * (.375 if g else .125) if nf == 2 else max(w / 4 - (.12 if w > 5.4 else 0), .98)
            if w < 3.4 and not u and g < 2: d = max(w / 2 - .95, .35)
            r |= {d} if u else {d, -d}
        return np.array(sorted(r))
    def rayon(self, nd, e):                                          # ce que la page retire d'une rue au carrefour, pour laisser place au virage
        if not self.rues: return 0
        r = [self.C["w"][f] / 20 for f, _ in self.S[nd] if f != e and self.C["v"][f]]; return max(r) + 1.2 if len(r) > 1 else 1.2 if r else .1
    def long(self, e): return np.r_[0, np.cumsum(np.hypot(*np.diff(self.L[e], axis=0).T))]
    def sols(self, e, s):
        """Le sol affiché sous chaque file (lignes) à chaque distance s (colonnes)."""
        p = self.L[e]; c = self.long(e); q = np.stack([np.interp(s, c, p[:, k]) for k in (0, 1)], 1); i = np.clip(np.searchsorted(c, s, "right") - 1, 0, len(p) - 2); t = p[i + 1] - p[i]; t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; m = np.c_[t[:, 1], -t[:, 0]]; D = self.files(e); return self.sol((q[None] + m[None] * D[:, None, None]).reshape(-1, 2)).reshape(len(D), len(s))
    def descend(self, e, s0, sens, h, tmin, tmax, fin=None):
        """Depuis s0, à l'altitude h, où toucher le sol en allant vers « sens » ? Rend (distance, altitude). fin : altitude imposée au bout (tmax), sinon le sol."""
        loin, prix = (125, .004) if self.tard and self.vite(e) else (PORTEE, .02); t = np.arange(0, tmax + .5, 1.); t = np.r_[t[t < tmax - .3], tmax]; g = self.sols(e, s0 + sens * t); m = np.median(g, 0); mieux = None
        for i in range(len(t)):
            if t[i] < min(tmin, tmax) - 1e-6 or t[i] > loin: continue
            bout = i == len(t) - 1 and fin is not None; y = fin if bout else m[i]; pr = h + (y - h) * (t[:i + 1] / t[i]) if t[i] > 0 else np.array([h]); c = 1.5 * max(abs(h - y) - RAIDE * t[i], 0) + (0 if bout else np.abs(g[:, i] - y).max()) + .9 * max((m[:i + 1] - pr).max(), 0) + prix * t[i]      # trop raide ; mal posé sur le sol ; enterré en chemin ; loin
            if i < len(t) - 1: f = (t >= t[i]) & (t <= t[i] + 12); c += np.maximum(np.abs(np.diff(g[:, f], axis=1)) - .15 * np.diff(t[f]), 0).sum(1).max()      # les marches qui restent après
            if mieux is None or c < mieux[0] - 1e-9: mieux = (c, t[i], y)
        return mieux
    # -------------------------------------------------------------- réparer
    def rue(self, e, forces):
        """Refait l'altitude du tracé e. forces : {bout (0 ou -1) : altitude imposée au carrefour}. Rend les bouts qui portent maintenant une altitude."""
        p, z = self.L[e], self.Z[e]; s = self.long(e); L = s[-1]; on = self.on.pop(e, np.full(len(p), np.nan)); z = np.where(np.isnan(on), z, np.maximum(np.round(np.nan_to_num(on) * 10), 1)).astype(int); X = {float(a): int(b) for a, b in zip(s, z)}; d = {float(a): b / 10 for a, b in zip(s, z) if b > 0}      # d : les appuis, y compris sur un pont que la maquette n'a pas, franchi tout droit
        for c, y in forces.items():
            a = 0. if c == 0 else float(L)
            if a not in d: d[a] = y; X[a] = max(round(y * 10), 1)
        if not d or L < .5: return {}
        for a, b in zip(s[:-1], s[1:]):                              # le tablier est bombé : entre deux points trop éloignés, la ligne droite passerait dans la dalle
            if X[float(a)] <= 0 or X[float(b)] <= 0 or b - a < 6: continue
            t = np.linspace(a, b, int(np.ceil((b - a) / 5)) + 1)[1:-1]; i, j, _, h = self.po.pres(np.stack([np.interp(t, s, p[:, k]) for k in (0, 1)], 1), .1); y = np.interp(t, [a, b], [X[float(a)] / 10, X[float(b)] / 10]); T = {q: [w for q_, w, v in zip(i, h, j) if q_ == q and not self.po.rail[v] and abs(w - y[q]) < 1.2] for q in range(len(t))}
            if all(T.values()) and max(abs(min(T[q], key=lambda w: abs(w - y[q])) - y[q]) for q in T) > .15:
                for q in T: w = min(T[q], key=lambda w: abs(w - y[q])); X[float(t[q])] = max(round(w * 10), 1); d[float(t[q])] = w
        cherche, faits = [], set()
        for a in sorted(d):                                          # de chaque appui dont le voisin est au sol : vers l'arrière, vers l'avant
            for sens in (-1, 1):
                if a <= 0 and sens < 0 or a >= L and sens > 0: continue
                v = min((q for q in d if (q - a) * sens > 0), key=lambda q: abs(q - a), default=None)
                if v is None or any((q - a) * sens > 1e-6 and (v - q) * sens > 1e-6 for q in s) or a in (0, L) and a not in s: cherche.append((a, sens, v))
        for a, sens, v in cherche:
            if (v, a) in faits: continue
            y = d[a]; tmax = float(abs(v - a) if v is not None else a if sens < 0 else L - a); tmin = min(self.rayon(int(self.A[e][0 if a <= 0 else 1]), e), L * .33) + .6 if a <= 0 or a >= L else 0; r = self.descend(e, a, sens, y, tmin, tmax, d.get(v))
            if r is None: continue
            _, t, yy = r
            if v is not None and tmax - t < 1.5: t, yy = tmax, d[v]; faits.add((a, v))
            for q in list(X):
                if 0 < (q - a) * sens < t - 1e-6: X[q] = max(round((y + (yy - y) * abs(q - a) / t) * 10), 1)
            if t > 0: X[float(np.clip(a + sens * t, 0, L))] = max(round(yy * 10), 1)
        self.range(e, X); return {c: self.Z[e][c] / 10 for c in (0, -1) if self.Z[e][c] > 0}
    def range(self, e, X):                                           # {distance : altitude} → points du tracé ; les anciens restent, un nouveau à moins de 25 cm d'un autre est inutile
        s = self.long(e); q = np.array(sorted(X)); p = self.L[e]; g = np.isin(q, s); v = np.abs(q[:, None] - s).min(1); g |= v > .25
        if self.vite(e): c = np.array([a for a in q[g] if X[a] > 0]); g &= ~((q > 0) & (q < s[-1]) & np.array([X[a] <= 0 and len(c) > 0 and np.abs(c - a).min() < 2.5 for a in q]))      # la page saute un point à moins de 2,5 m du précédent : que ce ne soit pas celui qui porte l'altitude
        for a in q[~g]: b = float(s[np.abs(s - a).argmin()]); X[b] = max(X[b], X[float(a)])
        q = q[g]; self.L[e] = np.round(np.stack([np.interp(q, s, p[:, k]) for k in (0, 1)], 1) * 10) / 10; self.Z[e] = np.array([X[float(a)] for a in q])
    def calme(self, nd, y):
        """Le sol autour du carrefour est-il déjà à la bonne hauteur sous toutes les files ? Alors rien à imposer."""
        for f, c in self.S[nd]:
            L = self.long(f)[-1]; t = np.arange(0, min(self.rayon(nd, f) + 1, L * .4) + .01, .5); g = self.sols(f, t if c == 0 else L - t) if len(self.L[f]) > 1 else np.zeros((1, 1)) + y
            if np.nanmax(np.abs(g - y)) > .3: return False
        return True
    def passe(self, mal, noeuds, force=None):
        l = [e for e in range(self.n) if len(self.L[e]) > 1]; q = np.array([shapely.LineString(self.L[e]) for e in l]); self.etages({l[i] for i in np.unique(self.po.af.query(q, predicate="dwithin", distance=3)[0]).tolist()}); faits, force, pile, vus = set(), dict(force or {}), sorted(mal), collections.Counter()
        while pile:
            e = pile.pop(0); vus[e] += 1
            if vus[e] > 4 or len(self.L[e]) < 2: continue
            b = self.rue(e, {c: force[int(self.A[e][c])] for c in (0, -1) if int(self.A[e][c]) in force}); faits.add(e)
            for c, y in b.items():
                nd = int(self.A[e][c])
                if nd in force or nd not in noeuds and self.calme(nd, y): continue
                force[nd] = y; pile += [g for g, _ in self.S[nd] if g != e]
        return faits
    def carrefour(self, nd):
        """L'altitude commune d'un carrefour où il reste un saut : celle que porte la rue du pont, sinon le milieu du sol sous les files."""
        z = [self.Z[f][c] / 10 for f, c in self.S[nd] if self.Z[f][c] > 0]
        return max(z) if z else float(np.median(np.concatenate([self.sols(f, np.array([min(1.5, self.long(f)[-1] / 2) if c == 0 else max(self.long(f)[-1] - 1.5, self.long(f)[-1] / 2)])).ravel() for f, c in self.S[nd] if len(self.L[f]) > 1])))
    def adoucit(self, e, ou, k=PENTE):
        """Une marche du terrain, près des points « ou » : la rue la prend à la pente k, à mi-hauteur entre le haut et le bas, sans s'écarter du sol de plus de 80 cm."""
        s0 = self.long(e); s = np.unique(np.r_[s0, np.arange(0, s0[-1], 1.5)]); p = self.L[e]; q = np.stack([np.interp(s, s0, p[:, i]) for i in (0, 1)], 1); m = np.median(self.sols(e, s), 0); zz = np.interp(s, s0, self.Z[e]); porte = np.array([self.Z[e][max(np.searchsorted(s0, a + 1e-9, "right") - 1, 0)] > 0 and self.Z[e][min(np.searchsorted(s0, a - 1e-9), len(s0) - 1)] > 0 for a in s]); g = np.where(porte, zz / 10, m); d = k * np.abs(s[:, None] - s); y = ((g - d).max(1) + (g + d).min(1)) / 2; f = (np.abs(y - g) > .06) & ~porte & (np.hypot(*(q[:, None] - np.array(ou)[None]).transpose(2, 0, 1)).min(1) < 15)
        if not f.any() or np.abs(y - g)[f].max() > .8: return False
        f |= (np.r_[f[1:], False] | np.r_[False, f[:-1]]) & ~porte; X = {float(a): int(b) for a, b in zip(s0, self.Z[e])}; X.update({float(a): max(round(b * 10), 1) for a, b in zip(s[f], y[f])}); self.range(e, X); return True
    def ecrit(self, **autres):
        X = {c: a for c, a, _ in self.M.ecarts([p + self.M.O for p in self.L])}; X["z"] = np.concatenate(self.Z); X.update(autres); self.M.ecrit(self.nom, {c: a for c, a in self.h.items() if c != "cols"}, [(c, X.get(c, self.C[c]), t) for c, t, _ in self.h["cols"]])


def sans_velos(B, L):
    """Un chemin sans voitures qui garde une marche de plus de 1,5 m, ou qui passe 5 m en l'air à côté du pont, est pris pour un escalier ou un talus (supposé) : aucun vélo n'y roule. Il garde sa place dans le fichier. Au-delà de 250 m, on n'y touche pas : ce serait vider un quai entier pour un seul mauvais endroit."""
    C = B.C; velo = C["velo"].copy(); lg = 0; mal = {q["id"] for q in L if q["mode"] == "vélo" and abs(q["h"]) > 1.5 and q["cause"] != "terrain, sans pont"}
    for e in np.flatnonzero((C["v"] == 0) & (velo > 0)):
        p, z = B.L[e], B.Z[e]
        if len(p) < 2 or not (z > 0).any(): continue
        s = B.long(e); t = np.arange(0, s[-1], 1.); i = np.clip(np.searchsorted(s, t, "right") - 1, 0, len(s) - 2); f = (z[i] > 0) & (z[i + 1] > 0); q = np.stack([np.interp(t, s, p[:, k]) for k in (0, 1)], 1); f &= np.interp(t, s, z) / 10 - B.sol(q) > 1.5
        if f.any() and (shapely.distance(shapely.points(q[f])[:, None], B.po.forme[None]).min(1) > 1.2).sum() > 5 and B.po.af.query(shapely.LineString(p), predicate="dwithin", distance=3).size: mal.add(int(e))
    n = [int(e) for e in mal if C["v"][e] == 0 and velo[e] > 0 and B.long(e)[-1] < 250]
    for e in n: velo[e] = 0; lg += B.long(e)[-1]
    if n: B.ecrit(velo=velo)
    print("  escaliers et talus fermés aux vélos : %d chemins, %.0f m" % (len(n), lg), [(e, *np.round(B.L[e][len(B.L[e]) // 2]).astype(int).tolist(), round(B.long(e)[-1]), int(C["velo"][e])) for e in n])


# ------------------------------------------------------------------ les bus accrochés à une voie rapide en l'air
def fosse(p, z, sol):
    """Un creux de moins de 35 m, à bords raides et de même niveau, que la rue franchit sans que le pont soit dessiné : on passe tout droit au-dessus, comme sur les autres ponts absents."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.arange(0, s[-1], 1.); x = lambda u: np.stack([np.interp(u, s, p[:, k]) for k in (0, 1)], 1); g = sol(x(t)); R = np.flatnonzero(np.abs(np.diff(g)) > .3); i = 0; ajout = []
    while i < len(R):
        j = i
        while j + 1 < len(R) and t[R[j + 1]] - t[R[i]] < 35: j += 1
        a, b = max(R[i] - 1, 0), min(R[j] + 2, len(t) - 1)
        if abs(g[a] - g[b]) < 1.5 and g[a:b + 1].min() < min(g[a], g[b]) - 1.5: ajout.append((t[a], t[b], g[a], g[b]))
        i = j + 1
    for a, b, u, v in ajout:
        if (z[(s >= a) & (s <= b)] > 0).any(): continue
        k = (s > a + .3) & (s < b - .3); q = np.r_[s[~k], a, b, s[k]]; h = np.r_[z[~k], np.round(np.r_[u, v, np.interp(s[k], [a, b], [u, v])] * 10)].astype(int); o = np.argsort(q, kind="stable"); p, s, z = np.round(np.stack([np.interp(q[o], s, p[:, c]) for c in (0, 1)], 1) * 10) / 10, q[o], h[o]
    return p, z


def bus_en_bas(M):
    """Un arrêt dont le point de rue le plus proche est sur une voie rapide en l'air, alors qu'une autre rue passe à côté : les trajets qui y vont ou en partent sont refaits par la rue du bas, s'ils y gagnent un quart de longueur ou s'ils allaient tout droit faute de chemin."""
    from scipy.sparse.csgraph import dijkstra
    B = Bouts(M, sys.modules["controle_ponts"], "horaires.bin"); B.lit(); C = B.C; xa = np.c_[C["ax"], C["ay"]] / 10 + M.O; prs = {}; suite = set(); c = 0
    for l, m, a in zip(C["pl"].tolist(), C["pn"].tolist(), (np.cumsum(C["pn"].astype(int)) - C["pn"]).tolist()):
        q, s = C["pp"][c:c + m - 1].tolist(), C["pa"][a:a + m].tolist(); c += m - 1
        if B.h["lignes"][l][3] not in (0, 4): [prs.setdefault(x, (u, v)) for x, u, v in zip(q, s, s[1:])]; suite.update(zip(q, q[1:]))
    ar = sorted({a for p in prs.values() for a in p}); pts, GG, at, ua = M.reseau_bus({a: xa[a] for a in ar}); d = cKDTree(pts[:, :2]).query(xa[ar])[0]; haut = {a for a, x in zip(ar, d) if ua[a][0] > x + .01}; TB = M.Tabliers(); n = []; lg = lambda p: np.hypot(*np.diff(p, axis=0).T).sum()
    def refait(a, b):
        """Le trajet de l'arrêt a à l'arrêt b par les rues, sans voie rapide aux deux bouts ; None s'il n'existe pas."""
        s, f = ua[a][1], ua[b][1]
        if s == f: return None
        w, pre = dijkstra(GG, indices=s, return_predecessors=True, limit=60000); ch = []
        if not np.isfinite(w[f]): return None
        while f != s: ch.append(f); f = pre[f]
        ch = (ch + [s])[::-1]; p, z = M.trace(TB, "b", pts[ch], [at[x, y] for x, y in zip(ch, ch[1:])]); return fosse(np.round((p - M.O) * 10) / 10, z, B.sol)
    def met(i, a, b, q): n.append((i, B.h["noms"][C["anom"][a]], B.h["noms"][C["anom"][b]], round(lg(B.L[i])), round(lg(q[0])))); B.L[i], B.Z[i] = q
    for i, (a, b) in sorted(prs.items()):
        if not {a, b} & haut: continue
        q = refait(a, b)
        if q is None: continue
        vol = math.dist(xa[a], xa[b])
        if lg(q[0]) < .75 * lg(B.L[i]) or len(B.L[i]) == 2 and vol > 150 and lg(q[0]) < 1.6 * vol: met(i, a, b, q)
    alt = lambda i, c: B.Z[i][c] / 10 if B.Z[i][c] > 0 else float(B.sol(B.L[i][[c]])[0])
    for _ in range(3):                                              # à un même arrêt, le bus arrive et repart à la même hauteur : si un trajet descend, celui qui le suit descend aussi (ligne 40 à Koenig)
        fait = {q[0] for q in n}; mal = {(j if i in fait else i) for i, j in suite if (i in fait) != (j in fait) and abs(alt(i, -1) - alt(j, 0)) > 1}
        for i in sorted(mal):
            a, b = prs[i]; q = refait(a, b)
            if q is None or lg(q[0]) > 1.3 * lg(B.L[i]) + 300: raise SystemExit("bus_en_bas : le trajet %d ne peut pas suivre, à reprendre à la main (%s)" % (i, q and lg(q[0])))
            met(i, a, b, q)
        if not mal: break
    print("  bus remis sur la rue du bas (numéro, de, à, longueur avant, après) :", n)
    if n: B.ecrit()


# ------------------------------------------------------------------ à pied
def passants(M, K):
    """Sur un pont, une rue réservée aux bus passait pour une rue piétonne : ceux qui la longent vont sur le trottoir du même côté. S'il n'y a pas la place, le chemin est fermé. Puis les raccourcis entre deux étages sont ôtés."""
    B = Bouts(M, K, "marche.bin"); B.lit(); C = B.C; po = B.po; monde, genre = C["monde"].copy(), C["genre"].copy(); K.SAUT = .8; L, S, *_ = K.controle(); mal = {q["id"] for q in L if q["genre"] == "chaussée des bus"}; h, R, P, n, k = K.lit("reseau.bin"); G = np.array([shapely.LineString(P[a:a + m]) if m > 1 else shapely.Point(P[a]) for a, m in zip(k, n)]); W = R["w"] / 10; bus = np.flatnonzero((R["v"] == 0) & (R["genre"] & 7 < 4) & (n > 1)); auto = np.flatnonzero((R["v"] > 0) & (n > 1)); AB, AA = STRtree(G[bus]), STRtree(G[auto]); vus = collections.Counter()
    ht, T, PT, nt, kt = K.lit("horaires.bin"); l = {i for a, b, m in zip(T["pl"].tolist(), (np.cumsum(T["pn"].astype(int) - 1) - T["pn"] + 1).tolist(), T["pn"].tolist()) if ht["lignes"][a][3] == 0 for i in T["pp"][b:b + m - 1].tolist()}; rail = shapely.union_all([shapely.LineString(PT[kt[i]:kt[i] + nt[i]]) for i in l if nt[i] > 1]).buffer(1.6); shapely.prepare(rail)      # personne ne marche sur les voies du tram
    # une voie de voitures à moins de 2,2 m : ce n'est pas un trottoir, mais le séparateur entre les bus et les voitures
    route = lambda q, y, sauf: shapely.contains_xy(rail, q) | np.array([any(e != sauf and shapely.distance(G[e], shapely.Point(a)) < W[e] / 2 + (2.2 if R["v"][e] else -.1) for e in [*auto[AA.query(shapely.Point(a), predicate="dwithin", distance=8)], *bus[AB.query(shapely.Point(a), predicate="dwithin", distance=8)]] if np.abs(alt[e] - b).min() < 2) for a, b in zip(q, y)]); alt = {e: np.where(R["z"][k[e]:k[e] + n[e]] > 0, R["z"][k[e]:k[e] + n[e]] / 10, B.sol(P[k[e]:k[e] + n[e]])) for e in set(auto.tolist()) | set(bus.tolist()) if po.af.query(G[e], predicate="dwithin", distance=20).size}; alt = collections.defaultdict(lambda: np.array([1e9]), alt)
    for i in sorted(mal):
        p, z = B.L[i], B.Z[i]; q = shapely.points(p); e = min(bus[AB.query(shapely.LineString(p), predicate="dwithin", distance=4)], key=lambda e: shapely.distance(q, G[e]).mean(), default=None)
        if e is None: continue
        g = G[e]; s = shapely.line_locate_point(g, q); a, b, c = (shapely.get_coordinates(shapely.line_interpolate_point(g, np.clip(s + x, 0, g.length))) for x in (-1, 1, 0)); u = (b - a) / np.maximum(np.hypot(*(b - a).T), 1e-6)[:, None]; m = np.c_[-u[:, 1], u[:, 0]]; v = ((p - c) * m).sum(1); cote = np.sign(np.median(v)) or 1; dans = np.abs(v) < W[e] / 2 + 1.2; y = np.where(z > 0, z / 10, B.sol(p)); bon = None
        for loin in (W[e] / 2 + 1.3, W[e] / 2 + .8, W[e] / 2 + 2.2, W[e] / 2 + 3.2):
            r = np.where(dans[:, None], c + m * cote * loin, p); t = z > 0; j, _, d, _ = po.pres(r, .01); sur = np.zeros(len(r), bool); sur[j] = True; perdu = (t & dans & ~sur) | dans & route(r, y, e)
            if perdu.mean() < .12: bon = r; break
        if bon is None: monde[i] = 0; vus["fermés, faute de place"] += 1; continue
        B.L[i] = np.round(bon * 10) / 10; genre[i] = 0; vus["de la chaussée des bus au trottoir"] += 1
    import sous_ponts; Z = shapely.union_all([z for z, *_ in sous_ponts.couloirs()[0]]).buffer(3); shapely.prepare(Z)      # un bout de chemin qui tombait du haut de la tranchée dans le passage creusé
    for i in {q["id"] for q in L if q["mode"] == "à pied" and q["genre"] == "marche" and abs(q["h"]) > 1 and "liaison" not in q["cause"] and shapely.contains_xy(Z, *q["p"])}:
        if i < len(B.L) and monde[i] and genre[i] != 2 and len(B.L[i]) > 1 and shapely.LineString(B.L[i]).length < 60: monde[i] = 0; vus["fermés, au bord d'un passage creusé"] += 1
    # les raccourcis entre deux étages, d'après le sol affiché
    bt = np.array([p[c] for p in B.L for c in (0, -1)]); zb = np.array([z[c] for z in B.Z for c in (0, -1)]); y = np.where(zb > 0, zb / 10, B.sol(bt)); src = np.repeat(np.arange(len(bt)), C["nl"]); v = (C["lien"] + 2 * src) >> 1; F = [shapely.LineString(r["p"][:, :2] - M.O) for r in M.rues(boite=M.METRO) if r["cl"] == 6]; AE = STRtree(F); l = np.hypot(*(bt[src] - bt[v]).T); dy = np.abs(y[src] - y[v]); ote = dy > np.maximum(1.5, .3 * l); ote &= shapely.distance(shapely.points((bt[src] + bt[v]) / 2), po.forme[:, None]).min(0) < 30; k = np.flatnonzero(ote)
    if len(k): esc = np.zeros(len(k), bool); esc[AE.query(shapely.linestrings(np.stack([bt[src[k]], bt[v[k]] + (.01, 0)], 1)), predicate="dwithin", distance=3)[0]] = True; ote[k[esc]] = False; paire = np.minimum(src, v) * len(bt) + np.maximum(src, v); ote &= ~np.isin(paire, paire[~ote])      # une liaison est écrite deux fois : ôtée dans les deux sens, ou pas du tout
    vus["raccourcis entre deux étages ôtés"] = int(ote.sum()) // 2; ferme = monde == 0; ote |= ferme[src >> 1] | ferme[v >> 1]; print("  à pied :", dict(vus)); B.ecrit(monde=monde, genre=genre, nl=np.bincount(src[~ote], minlength=len(bt)), lien=C["lien"][~ote])


def bouts(M):
    "cartes/jumeau" in sys.path or sys.path.insert(0, "cartes/jumeau"); import controle_ponts as K
    sys.modules["controle_ponts"] = K; bus_en_bas(M); passants(M, K)
    for nom, modes in MODES.items():
        B = Bouts(M, K, nom); avant = None; tout = set(); K.SAUT = SEUIL; DERNIER = []
        def marches():
            B.lit(); L, S, po, *_ = K.controle(); DERNIER[:] = L; return [q for q in L if q["genre"] in ("marche", "chute") and q["mode"] in modes and q["cause"] not in ("escalier réel", "bord de quai", "liaison entre deux niveaux") and not (q["pont"] >= 0 and po.rail[q["pont"]])]
        for tour in range(5):
            L = [q for q in marches() if q["cause"] != "terrain, sans pont" and (nom != "marche.bin" or not q["cause"].startswith("terrain"))]; mal, noeuds = set(), set()
            if tour == 0: mal |= {q["id"] for q in DERNIER if q["mode"] in modes and (q["genre"] == "enfoncé" or q["genre"] == "écart" and q["pont"] >= 0) and abs(q["h"]) > .3}      # sans marche, mais dans la dalle ou au-dessus du vide : à reposer sur la chaussée
            for q in L:
                mal.add(q["id"])
                if q["quoi"] in ("virage", "arrêt"): mal.add(q["vers"]); noeuds |= set(B.A[q["id"]].tolist()) & set(B.A[q["vers"]].tolist())
            t = sum(abs(q["h"]) for q in L); print("  %s, tour %d : %d marches de plus de %.2f m, la pire de %.1f m, sur %d tracés" % (nom, tour, len(L), SEUIL, max([abs(q["h"]) for q in L], default=0), len(mal)), flush=True)
            if not mal or avant is not None and t > avant - .2: break
            avant = t; tout |= B.passe(mal, noeuds); B.ecrit()
        if nom == "marche.bin":                                      # un bout de chemin posé au bord du tablier, là où le sol vient d'être creusé : il se pose sur le tablier, comme la suite du chemin
            n = 0
            for q in marches():
                e = q["id"]
                if q["cause"] != "trajet mal posé : bout de rue" or len(B.L[e]) < 2: continue
                T = B.tablier(e); g = B.sol(B.L[e])
                for c, v in ((0, 1), (-1, -2)):
                    y = B.Z[e][v] / 10 if B.Z[e][v] else g[v]; h = [a for a in T[c] if abs(a - y) < .5]
                    if not B.Z[e][c] and h and math.dist(B.L[e][c], q["p"]) < 3 and abs(g[c] - y) > .5: B.Z[e][c] = round(h[0] * 10); n += 1; tout.add(e)
            if n: B.ecrit(); print("  bouts de chemin posés sur le tablier :", n)
        if nom == "reseau.bin":                                      # un virage qui saute encore au ras d'un pont : tout le carrefour prend la même altitude
            L = [q for q in marches() if q["quoi"] == "virage" and abs(q["h"]) > .8 and (q["cause"] == "près d'un pont" or q["pont"] >= 0 and "terrain" not in q["cause"])]; nd = {n for q in L for n in set(B.A[q["id"]].tolist()) & set(B.A[q["vers"]].tolist())}; F = {n: B.carrefour(n) for n in nd}
            B.tard = True      # une autoroute dont les deux files n'ont pas le même sol au bout du pont : on va jusqu'à 125 m chercher un sol plat (A11, rive ouest)
            if F: tout |= B.passe({e for n in nd for e, _ in B.S[n]}, nd, F); B.ecrit(); print("  carrefours mis à une seule altitude :", {n: (B.L[B.S[n][0][0]][B.S[n][0][1]].tolist(), round(y, 1)) for n, y in F.items()})
        if nom != "marche.bin":                                      # ce qui reste est une marche du terrain, pas un pont mal suivi
            D = collections.defaultdict(list); [D[q["id"]].append(q["p"]) for q in marches() if q["cause"].startswith("terrain") and q["quoi"] == "tracé" and .6 < abs(q["h"]) < (2.2 if q["mode"] != "vélo" else 1.6)]; r = [e for e, ou in D.items() if B.adoucit(e, ou)]
            if r: B.ecrit(); print("  marches du terrain prises en pente :", len(r), "tracés")
            tout |= set(r)
        if nom == "reseau.bin": sans_velos(B, marches())
        print("  %s : %d tracés repris" % (nom, len(tout)), flush=True)


if __name__ == "__main__":
    import importlib.util, os
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jumeau_circulation.py"); s = importlib.util.spec_from_file_location("jumeau_circulation", f); M = importlib.util.module_from_spec(s); s.loader.exec_module(M); bouts(M)
