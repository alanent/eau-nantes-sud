"""Prépare les trains de la maquette (app/site/jumeau/circulation/trains.bin) : chaque train du fichier d'horaires de la SNCF qui dessert Nantes, sur la voie qu'il suit.

    .venv/bin/python -I app/scripts/jumeau_trains.py telecharge     horaires de la SNCF (GTFS) et voies ferrées d'OpenStreetMap → data/jumeau/brut/sncf/
    .venv/bin/python -I app/scripts/jumeau_trains.py calcule        trains.bin
    .venv/bin/python -I app/scripts/jumeau_trains.py verifier       relit le fichier et mesure

Ce qui est relevé : les heures aux gares (SNCF), l'axe de chaque voie, sa vitesse limite, les quais (OpenStreetMap), le sol (LiDAR HD de l'IGN).
Ce qui est supposé : la voie à quai en gare de Nantes (aucun fichier ouvert ne la publie : on prend la plus directe qui soit libre), le côté gauche sur les lignes à deux voies (la règle en France), la longueur des rames, le temps passé à quai
avant un départ et après une arrivée, et l'heure d'entrée dans la carte des trains qui viennent de plus loin (répartie selon les vitesses limites).
Repère et format du fichier : ceux de jumeau_circulation.py (décimètres depuis le Lambert 93 (354500, 6688350), y vers le nord). Un voyage = une rame qui garde le même sens ; un train qui repart de Nantes dans l'autre sens en fait deux.
"""
import collections, datetime, heapq, importlib.util, json, math, os, sys, urllib.parse, urllib.request, zipfile
import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree

sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); _s = importlib.util.spec_from_file_location("circulation", os.path.join(ICI, "jumeau_circulation.py")); C_ = importlib.util.module_from_spec(_s); _s.loader.exec_module(C_)
J, O = C_.J, C_.O; BRUT = J.B + "sncf/"; NANTES = "87481002"
GTFS = "https://eu.ftp.opendatasoft.com/sncf/plandata/Export_OpenData_SNCF_GTFS_NewTripId.zip"
OVERPASS = ["https://lz4.overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
REQUETE = '[out:json][timeout:80];(way["railway"~"^(rail|light_rail)$"](46.98,-1.95,47.39,-1.25);way["route"="ferry"](47.10,-1.75,47.33,-1.40);node["railway"~"^(station|halt|stop)$"](46.98,-1.95,47.39,-1.25););out body geom;'
# genre du train d'après l'arrêt du GTFS : nom, longueur de la rame (m), vitesse au plus (km/h). Les longueurs sont celles d'une rame courante du genre ; le fichier d'horaires ne dit pas laquelle circule
GENRES = {"TGV INOUI": ("TGV INOUI", 200, 220), "OUIGO": ("OUIGO", 200, 220), "INTERCITES": ("Intercités", 110, 200), "Train": ("OUIGO Train Classique", 230, 160), "Train TER": ("TER", 81, 160), "TramTrain": ("Tram-train", 42, 100)}
AVANT, APRES = 720, 360                                            # secondes à quai avant un départ et après un terminus : supposé


def telecharge():
    os.makedirs(BRUT, exist_ok=True); H = {"User-Agent": "python"}
    b = urllib.request.urlopen(urllib.request.Request(GTFS, headers=H), timeout=90).read(); assert b[:2] == b"PK"; open(BRUT + "gtfs.zip", "wb").write(b); print("  horaires : %.1f Mo" % (len(b) / 1e6), flush=True)
    for u in OVERPASS:
        try: b = urllib.request.urlopen(urllib.request.Request(u, data=urllib.parse.urlencode({"data": REQUETE}).encode(), headers=H), timeout=90).read(); n = len(json.loads(b)["elements"]); assert n > 800, n
        except Exception as e: print("  ", u.split("/")[2], ":", e, flush=True); continue
        open(BRUT + "osm_rail.json", "wb").write(b); print("  voies :", n, "objets", flush=True); return
    raise SystemExit("aucun serveur d'OpenStreetMap n'a répondu")


class Voies:
    """Le graphe des voies d'OpenStreetMap. Un état est un pas orienté (u → v) : un train ne rebrousse pas chemin et ne prend une aiguille que dans son angle."""
    def __init__(self):
        D = json.load(open(BRUT + "osm_rail.json"))["elements"]; self.xy = {}; self.at = {}; self.suite = collections.defaultdict(list); vmax = {"main": 120, "branch": 80}
        for e in D:
            t = e.get("tags") or {}
            if e["type"] != "way" or t.get("railway") not in ("rail", "light_rail"): continue
            p = np.array(J.L93.transform([q["lon"] for q in e["geometry"]], [q["lat"] for q in e["geometry"]])).T; s = t.get("service"); v = int(t["maxspeed"]) if t.get("maxspeed", "").isdigit() else vmax.get(t.get("usage"), 60) if not s else 40
            k = {None: 1, "crossover": 1.3, "siding": 3, "yard": 4}.get(s, 12) * (6 if t.get("usage") in ("industrial", "military", "tourism") else 1); pont = "p" if t.get("bridge") not in (None, "no") else "t" if t.get("tunnel") not in (None, "no") else ""
            for i, q in zip(e["nodes"], p): self.xy[i] = np.round((q - O) * 10) / 10 + O      # au décimètre, comme dans le fichier : les abscisses restent justes
            for a, b in zip(e["nodes"], e["nodes"][1:]):
                if a != b: self.at[a, b] = self.at[b, a] = (v, k, pont, not s, t.get("railway:track_ref"), t.get("electrified") not in (None, "no"))
        for a, b in self.at: self.suite[a].append(b)
        P = [(a, b) for (a, b), t in self.at.items() if t[3]]; A, B = np.array([self.xy[a] for a, _ in P]), np.array([self.xy[b] for _, b in P]); L = np.maximum(np.hypot(*(B - A).T), 1e-3); U = (B - A) / L[:, None]
        # voie de droite d'une ligne à deux voies : une autre voie parallèle à gauche, aucune à droite. On compare des points tous les 10 m : les pas des deux voies ne se font pas face
        S, W = [], []
        for i, l in enumerate(L):
            for x in np.arange(min(5, l / 2), l, 10): S.append(A[i] + U[i] * x); W.append(i)
        S, W = np.array(S), np.array(W); T = cKDTree(S); g, d = np.zeros(len(P), bool), np.zeros(len(P), bool)
        for s, v in enumerate(T.query_ball_point(S, 9)):
            i = W[s]
            for q in v:
                j = W[q]
                if abs(U[i] @ U[j]) < .97 or U[i] @ U[j] < 0: continue
                e = S[q] - S[s]; c = U[i][0] * e[1] - U[i][1] * e[0]
                if abs(U[i] @ e) < 7 and 2.8 < abs(c) < 7.5: g[i] |= c > 0; d[i] |= c < 0
        self.droite = {p for p, x, y in zip(P, g, d) if x and not y}; self.arrets = collections.defaultdict(list)
        for e in D:
            t = e.get("tags") or {}
            if e["type"] == "node" and t.get("railway") == "stop" and e["id"] in self.suite: self.arrets[t.get("name")].append((e["id"], t.get("local_ref") or t.get("ref") or ""))
        self.bouts = [n for n, l in self.suite.items() if len(l) == 1 and all(self.at[n, x][3] for x in l) and not (-27000 < self.xy[n][0] - O[0] < 24000 and -12500 < self.xy[n][1] - O[1] < 15200)]
        print("  voies : %d nœuds, %d pas orientés, dont %d sur la voie de droite · quais : %d · sorties : %s" % (len(self.xy), len(self.at), len(self.droite), sum(map(len, self.arrets.values())), [tuple(np.round((self.xy[n] - O) / 1000).astype(int).tolist()) for n in self.bouts]), flush=True)
    def long(self, a, b): return max(math.dist(self.xy[a], self.xy[b]), .01)
    def prix(self, a, b): v, k, _, voie, *_ = self.at[a, b]; return self.long(a, b) * k * (3 if (a, b) in self.droite else 1) * (1.5 if v < 50 else 1)
    def tourne(self, a, b, c):
        if c == a: return False
        p, q, r = self.xy[a], self.xy[b], self.xy[c]; u, w = q - p, r - q; return (u @ w) > .86 * np.hypot(*u) * np.hypot(*w)
    def part(self, sources):
        """Dijkstra depuis des états {(u, v): prix} → prix et origine de chaque état."""
        D = dict(sources); pre = {}; H = [(p, e) for e, p in D.items()]; heapq.heapify(H); fait = set()
        while H:
            p, (a, b) = heapq.heappop(H)
            if (a, b) in fait: continue
            fait.add((a, b))
            for c in self.suite[b]:
                if self.tourne(a, b, c):
                    q = p + self.prix(b, c)
                    if q < D.get((b, c), 1e18): D[b, c] = q; pre[b, c] = (a, b); heapq.heappush(H, (q, (b, c)))
        return D, pre
    def etats(self, n): return [(a, n) for a in self.suite[n]]
    def prolonge(self, l, m):
        """Continue une suite de nœuds de m mètres au-delà de son dernier, tout droit, sur la voie."""
        l = list(l); s = 0
        while s < m:
            q = [c for c in self.suite[l[-1]] if self.tourne(l[-2], l[-1], c)]
            if not q: break
            u = self.xy[l[-1]] - self.xy[l[-2]]; c = max(q, key=lambda c: (self.xy[c] - self.xy[l[-1]]) @ u / self.long(l[-1], c)); s += self.long(l[-1], c); l.append(c)
        return l


def allure(s, v, vmax, a=.45):
    """Temps pour parcourir la voie (abscisses s, vitesse limite de chaque pas en km/h) entre deux arrêts, en accélérant et en freinant à a m/s²."""
    lim = np.minimum(v, vmax) / 3.6; n = np.concatenate([[0], np.minimum(lim[:-1], lim[1:]), [0]]); d = np.diff(s)
    for i in range(1, len(n)): n[i] = min(n[i], math.sqrt(n[i - 1] ** 2 + 2 * a * d[i - 1]))
    for i in range(len(n) - 2, -1, -1): n[i] = min(n[i], math.sqrt(n[i + 1] ** 2 + 2 * a * d[i]))
    t = np.zeros(len(s))
    for i, l in enumerate(d): h = min(lim[i], math.sqrt((n[i] ** 2 + n[i + 1] ** 2) / 2 + a * l)); t[i + 1] = t[i] + (2 * h - n[i] - n[i + 1]) / a + max(0, l - (2 * h * h - n[i] ** 2 - n[i + 1] ** 2) / 2 / a) / max(h, .1)
    return t


def altitudes(V, chemins, TB):
    """Altitude (décimètres) des nœuds portés par un pont ou dans un tunnel, 0 ailleurs (la page lit le sol). Sur un pont dessiné, celle du tablier ; sinon, une pente régulière d'un appui à l'autre : le sol relevé est celui de la rue, dessous ou dessus."""
    b = json.load(open("data/nm/meta.json"))["bbox_l93"]; M = np.load("data/nm/mnt_2m.npy", mmap_mode="r"); Z = {}; bilan = collections.Counter()
    def sol(p): i, j = int((b[3] - p[1]) / 2), int((p[0] - b[0]) / 2); z = float(M[i, j]) if 0 <= i < M.shape[0] and 0 <= j < M.shape[1] else math.nan; return z if -20 < z < 200 else math.nan
    for c in chemins:
        s = np.concatenate([[0], np.cumsum([V.long(x, y) for x, y in zip(c, c[1:])])]); P = np.array([V.xy[n] for n in c]); g = [V.at[x, y][2] for x, y in zip(c, c[1:])]; i = 0
        while i < len(g):
            if not g[i]: i += 1; continue
            j = i
            while j < len(g) and (g[j] or s[min(j + 1, len(g))] - s[j] < 12 and any(g[j:j + 3])): j += 1
            if all(c[k] in Z for k in range(i, j + 1)): i = j; continue
            def appui(x, sens): z = [sol((np.interp(x + sens * q, s, P[:, 0]), np.interp(x + sens * q, s, P[:, 1]))) for q in range(8, 41, 4) if 0 <= x + sens * q <= s[-1]]; return float(np.nanmedian(z)) if len(z) and np.isfinite(z).any() else math.nan
            za, zb = appui(s[i], -1), appui(s[j], 1); za = zb if math.isnan(za) else za; zb = za if math.isnan(zb) else zb
            if math.isnan(za): bilan["hors du relief"] += 1; i = j; continue
            if s[j] - s[i] < 60: m, h = (za + zb) / 2, float(np.clip((zb - za) / 2, -.01 * (s[j] - s[i]) - .05, .01 * (s[j] - s[i]) + .05)); za, zb = m - h, m + h      # un pont court est presque plat : l'écart vient du ballast et des talus
            d = za + (zb - za) * (s[i:j + 1] - s[i]) / max(s[j] - s[i], .1); q = P[i:j + 1]; genre = "tunnel" if "t" in g[i:j] else "pont"
            if genre == "pont": zt, dt = TB.z(q, 3); ok = np.isfinite(zt) & (np.abs(zt - d) < 2.5); bilan["ponts sur un tablier dessiné"] += bool(ok.any()); d = np.where(ok, zt, d)
            for k, h in zip(c[i:j + 1], d): Z.setdefault(k, max(1, round(h * 10)))
            bilan[genre + "s"] += 1; bilan["mètres de " + genre] += round(s[j] - s[i]); i = j
    print("  altitudes :", dict(bilan), flush=True); return Z


def lit_gtfs():
    """Les trains (pas les cars) qui passent à Nantes : [{num, genre, arrets: [(code, arrivée, départ)], jours}], les gares, la période."""
    z = zipfile.ZipFile(BRUT + "gtfs.zip"); lit = lambda n, **k: pd.read_csv(z.open(n + ".txt"), dtype=str, keep_default_na=False, **k); st = lit("stops").set_index("stop_id")
    t = lit("stop_times", usecols=["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"]); g = t[t.stop_id.str.endswith("-" + NANTES) & ~t.stop_id.str.contains("Car ")]; t = t[t.trip_id.isin(set(g.trip_id))].copy(); t["o"] = t.stop_sequence.astype(int); t = t.sort_values(["trip_id", "o"], kind="stable")
    sec = lambda c: c.str[:-6].astype(int) * 3600 + c.str[-5:-3].astype(int) * 60 + c.str[-2:].astype(int); t["a"], t["d"] = sec(t.arrival_time), sec(t.departure_time); t["c"] = t.stop_id.str[-8:]; t["k"] = t.stop_id.str.split(":OCE").str[1].str.rsplit("-", n=1).str[0]
    tr = lit("trips").set_index("trip_id"); cd = lit("calendar_dates"); cd = cd[(cd.exception_type == "1") & cd.service_id.isin(set(tr.loc[list(set(t.trip_id))].service_id))]; D = pd.to_datetime(cd.date); D0, D1 = D.min().date(), D.max().date(); jo = collections.defaultdict(set)
    for s, d in zip(cd.service_id, D): jo[s].add((d.date() - D0).days)
    X = st[~st.index.duplicated()]; gare = {}
    for i, n, lo, la in zip(X.index, X.stop_name, X.stop_lon, X.stop_lat): gare[i[-8:]] = (n, np.array(J.L93.transform(float(lo), float(la))))
    V = collections.defaultdict(set)
    for k, g in t.groupby("trip_id", sort=False): V[tr.trip_headsign[k], collections.Counter(g.k).most_common(1)[0][0], tuple(zip(g.c, g.a, g.d))] |= jo[tr.service_id[k]]
    print("  horaires : du %s au %s · trains différents : %d · passages datés : %d" % (D0, D1, len(V), sum(map(len, V.values()))), flush=True); return [dict(num=int(n), dec=0, genre=k, arrets=a, jours=frozenset(j)) for (n, k, a), j in sorted(V.items()) if j], gare, D0, D1, max(i.date_time for i in z.infolist())[:3]


class Chemins:
    """Les chemins d'un quai de Nantes aux gares d'un côté. Sens 1 : le train s'éloigne ; sens −1 : il arrive, et on cherche à rebours, sur un graphe où la voie de droite devient celle de gauche."""
    def __init__(self, V, quais, gare): self.V, self.quais, self.gare, self.memo, self.fait, self.envers = V, quais, gare, {1: {}, -1: {}}, {}, {(b, a) for a, b in V.droite}
    def depuis(self, e, sens):
        if e not in self.memo[sens]:
            d = self.V.droite; self.V.droite = d if sens > 0 else self.envers; self.memo[sens][e] = self.V.part({e: 0.}); self.V.droite = d
        return self.memo[sens][e]
    def cote(self, suite, quai, sens, sauf=()):
        """suite : les gares en s'éloignant de Nantes ; la dernière peut être hors de la carte des voies ; sauf : points d'arrêt interdits (gare, nœud). → {état au quai: (prix, nœuds, rang du nœud de chaque gare)}"""
        cle = (suite, quai, sens, tuple(sorted(x for x in sauf if x[0] in suite)))
        if cle in self.fait: return self.fait[cle]
        V, R = self.V, {}
        for e0 in V.etats(quai):
            F = {e0: (0., [e0])}
            for c in suite:
                N = {}; but = [(e, 0) for i, _ in self.quais[c] if (c, i) not in sauf for e in V.etats(i)] if c in self.quais else [(e, 1.1 * math.dist(V.xy[n], self.gare[c][1])) for n in V.bouts for e in V.etats(n)]
                for e, (p, l) in F.items():
                    D = self.depuis(e, sens)[0]
                    for f, x in but:
                        if f in D and f != e and p + D[f] + x < N.get(f, (1e18,))[0]: N[f] = (p + D[f] + x, l + [f])
                F = N
            if not F: continue
            p, l = min(F.values(), key=lambda q: q[0]); n, r = [*e0], [1]
            for e, f in zip(l, l[1:]):
                pre = self.depuis(e, sens)[1]; q = [f]
                while q[-1] != e: q.append(pre[q[-1]])
                n += [x[1] for x in q[-2::-1]]; r.append(len(n) - 1)
            R[e0] = (p, n, r)
        self.fait[cle] = R; return R


def croise(K, W, gare):
    """Hors de Nantes, deux trains à l'arrêt en même temps au même point : l'un des deux passe par l'autre voie de la gare. Une rame en deux moitiés change de voie tout entière."""
    def passe(w):                                                   # les arrêts d'un train : (gare, nœud) → heures
        t, k, ga, de, e, f, q, _ = w; A = t["arrets"]; sauf = t.get("sauf", ()); r = {}
        for suite, x, sens in ((ga, e, -1), (de, f, 1)):
            if not suite: continue
            c = K.cote(suite, q, sens, sauf).get(x)
            if not c: return None
            for i, g in enumerate(suite, 1):
                if g in K.quais: a = A[k + sens * i]; r[g, c[1][c[2][i]]] = (a[1] - (AVANT if k + sens * i == 0 else 40), a[2] + (APRES if k + sens * i == len(A) - 1 else 40))
        return r
    m = [sum(1 << d for d in w[0]["jours"]) for w in W]; ici = [passe(w) for w in W]; par = collections.defaultdict(set)
    for i, r in enumerate(ici): [par[x].add(i) for x in r]
    def heurts(i, r): return [(x, j) for x, (a, b) in r.items() for j in par[x] if j != i and m[i] & m[j] and not (W[i][0].get("paire") and W[i][0].get("paire") == W[j][0].get("paire")) and ici[j][x][0] < b and a < ici[j][x][1]]
    unis = collections.defaultdict(list); prix = lambda w: sum(K.cote(s, w[6], d, w[0].get("sauf", ()))[x][0] for s, x, d in ((w[2], w[4], -1), (w[3], w[5], 1)) if s)
    for j, w in enumerate(W):
        if w[0].get("paire"): unis[w[0]["paire"]].append(j)
    def meme(bande):                                                # les deux moitiés d'une rame à la même voie dans chaque gare commune
        for g in sorted({x[0] for x in ici[bande[0]]} & {x[0] for x in ici[bande[1]]}):
            if len({x for j in bande for x in ici[j] if x[0] == g}) == 1: continue
            avant = {j: (W[j][0].get("sauf", ()), ici[j]) for j in bande}; mieux = None
            for n, _ in K.quais[g]:
                for j in bande: W[j][0]["sauf"] = tuple(sorted({*avant[j][0], *((g, q) for q, _ in K.quais[g] if q != n)}))
                r = {j: passe(W[j]) for j in bande}
                if all(q is not None for q in r.values()): q = ((sum(len(heurts(j, q)) for j, q in r.items()), sum(prix(W[j]) for j in bande)), n, r, {j: W[j][0]["sauf"] for j in bande}); mieux = q if mieux is None or q[0] < mieux[0] else mieux
            for j in bande:
                W[j][0]["sauf"] = mieux[3][j] if mieux else avant[j][0]
                if mieux: [par[x].discard(j) for x in ici[j]]; ici[j] = mieux[2][j]; [par[x].add(j) for x in ici[j]]
    for b in unis.values(): meme(b)
    n0 = sum(len(heurts(i, r)) for i, r in enumerate(ici)) // 2; deplaces = 0
    for _ in range(6):
        bouge = False
        for i in range(len(W)):
            h = heurts(i, ici[i])
            if not h: continue
            bande = [j for j in range(len(W)) if j == i or W[i][0].get("paire") and W[j][0].get("paire") == W[i][0]["paire"]]; avant = sum(len(heurts(j, ici[j])) for j in bande); garde = {j: (W[j][0].get("sauf", ()), ici[j]) for j in bande}
            for j in bande: W[j][0]["sauf"] = tuple(sorted({*W[j][0].get("sauf", ()), h[0][0]}))
            neuf = {j: passe(W[j]) for j in bande}
            if all(r is not None for r in neuf.values()) and sum(len(heurts(j, r)) for j, r in neuf.items()) < avant:
                for j in bande:
                    for x in ici[j]: par[x].discard(j)
                    ici[j] = neuf[j]; [par[x].add(j) for x in neuf[j]]
                bouge = True; deplaces += len(bande)
                if len(bande) == 2: meme(bande)
            else:
                for j in bande: W[j][0]["sauf"] = garde[j][0]
        if not bouge: break
    r = collections.Counter(gare[x[0]][0] for i, q in enumerate(ici) for x, j in heurts(i, q) if j > i); print("  croisements en gare au même point : %d au départ, %d trains changés de voie, restent %s" % (n0, deplaces, dict(r)), flush=True)


def calcule():
    V = Voies(); T, gare, D0, D1, version = lit_gtfs(); quais = {}
    for c in {x[0] for t in T for x in t["arrets"]}:
        l = [(i, r) for v in V.arrets.values() for i, r in v if math.dist(V.xy[i], gare[c][1]) < (450 if c == NANTES else 300)]
        if not l and c != NANTES:                                  # une gare sans point d'arrêt sur ses voies (Cordemais) : le nœud le plus proche de chaque voie principale
            v = {}
            for (a, b), at in V.at.items():
                d = math.dist(V.xy[a], gare[c][1])
                if at[3] and d < 120 and d < v.get(at[4], (1e9,))[0]: v[at[4]] = (d, a)
            l = [(a, "") for _, a in v.values()]
        if l: quais[c] = l
    print("  gares sur la carte des voies :", {gare[c][0]: len(l) for c, l in quais.items()}, flush=True); assert len(quais[NANTES]) > 12
    K = Chemins(V, quais, gare); occ = collections.defaultdict(list); W, sans, forces, unies = [], collections.Counter(), [], collections.defaultdict(list)
    masque = lambda js: sum(1 << d for d in js); pile = collections.deque(sorted(T, key=lambda t: (-GENRES[t["genre"]][1], t["arrets"][0][1], t["num"]))); paires = 0      # les plus longs choisissent leur quai d'abord
    def scinde(t, m):                                               # les jours de « m » d'un côté, les autres de l'autre
        r = dict(t, jours={d for d in t["jours"] if not m >> d & 1}); t["jours"] = t["jours"] - r["jours"]; return r
    while pile:
        t = pile.popleft(); A = t["arrets"]; k = next(i for i, a in enumerate(A) if a[0] == NANTES); coupe = lambda s: s[:next((i + 1 for i, c in enumerate(s) if c not in quais), len(s))]; ga, de = coupe(tuple(a[0] for a in A[:k][::-1])), coupe(tuple(a[0] for a in A[k + 1:]))
        m = masque(t["jours"]); a0, a1 = A[k][1] - (0 if ga else AVANT), A[k][2] + (0 if de else APRES); C = []
        for q, voie in quais[NANTES]:
            if t["genre"] not in ("Train TER", "TramTrain") and int(voie or 0) > 50: continue      # les voies 52 à 55 sont en impasse, du côté sud
            I, U = K.cote(ga, q, -1), K.cote(de, q, 1); o = [(I[e][0] + U[f][0] + (1500 if e == f else 0), e, f) for e in I for f in U] if ga and de else [(x[0], e, None) for e, x in I.items()] if ga else [(x[0], None, e) for e, x in U.items()]      # même état des deux côtés : le train repart d'où il vient
            if o: C.append((*min(o, key=lambda x: x[0]), q, voie))
        if not C: sans[gare[A[0][0]][0] + " → " + gare[A[-1][0]][0]] += 1; continue
        # deux trains du même genre à la même minute à Nantes, vers la même gare ou venant de la même : une seule rame en deux moitiés (Pornic et Saint-Gilles jusqu'à Sainte-Pazanne), au même quai, l'une derrière l'autre ; seulement les jours où les deux roulent
        vers_ = lambda c: gare[c][1][0] > gare[NANTES][1][0] if t["genre"] == "TGV INOUI" else c; cles = ([("part", t["genre"], A[k][2], vers_(A[k + 1][0]))] if de else []) + ([("vient", t["genre"], A[k][1], vers_(A[k - 1][0]))] if ga else [])      # deux TGV : du même côté suffit, ils ne desservent pas les mêmes gares
        jum = [(bin(masque(W[i][0]["jours"]) & m).count("1"), i, c) for c in cles for i in unies[c] if not W[i][0]["dec"] and masque(W[i][0]["jours"]) & m]
        for _, i, cle in sorted(jum, key=lambda u: (-u[0], u[1])):
            c = next((c for c in C if c[3] == W[i][6]), None)
            if not c: continue
            p = W[i][0]; com = masque(p["jours"]) & m
            if any(b0 < a1 + 60 and a0 - 60 < b1 and com & n and x is not p for b0, b1, n, x in occ[c[3]]): continue      # la seconde moitié arrive plus tôt ou part plus tard : le quai doit être libre
            if masque(p["jours"]) & ~com:                           # les autres jours, l'autre moitié roule seule
                r = scinde(p, com); W.append((r, *W[i][1:])); [unies[x].append(len(W) - 1) for x in r["cles"]]; o0, o1 = next((y[0], y[1]) for y in occ[c[3]] if y[3] is p); occ[c[3]] = [y for y in occ[c[3]] if y[3] is not p] + [(o0, o1, com, p), (o0, o1, masque(r["jours"]), r)]
            if m & ~com: pile.appendleft(scinde(t, com))
            devant = [(a[2 if cle[0] == "part" else 1], x["num"]) for x in (t, p) for a in x["arrets"] if a[0] == "87481226"]; premier = 1 if len(devant) == 2 and devant[0] < devant[1] else -1; paires += 1
            # à Nantes, la rame qui attend à quai est devant celle qui arrive, et celle qui repart devant celle qui reste ; c'est l'inverse quand l'autre repart d'où elle vient. Sinon l'une traverserait l'autre
            ti, pi = bool(ga and de), bool(W[i][2] and W[i][3])
            if len(devant) < 2 and ti != pi: file = (c[1] != c[2]) if ti else (W[i][4] != W[i][5]); y = 1 if (cle[0] == "part") == file else -1; premier = -y if ti else y
            t["dec"] = premier * (GENRES[t["genre"]][1] / 2 + .4); p["dec"] = -t["dec"]; t["cote"] = p["cote"] = cle[0]; t["paire"] = p["paire"] = paires; t["cles"] = cles; occ[c[3]].append((a0, a1, com, t)); W.append((t, k, ga, de, c[1], c[2], c[3], c[4])); break
        if t["dec"]: continue
        C.sort(key=lambda x: x[0]); libre = [c for c in C if not any(b0 < a1 + 60 and a0 - 60 < b1 and m & n for b0, b1, n, _ in occ[c[3]])]
        if not libre: forces.append((t["num"], t["genre"], a0 // 60, a1 // 60))
        _, e, f, q, voie = (libre or C)[0]; occ[q].append((a0, a1, m, t)); t["cles"] = cles; W.append((t, k, ga, de, e, f, q, voie)); [unies[c].append(len(W) - 1) for c in cles]
    croise(K, W, gare)
    print("  rames accouplées :", sum(1 for w in W if w[0]["dec"] > 0)); print("  trains placés : %d · sans chemin : %s · sans quai libre : %d %s · voies de Nantes : %s" % (len(W), dict(sans), len(forces), forces[:5], dict(sorted(collections.Counter(w[7] for w in W).items(), key=lambda x: int(x[0] or 0)))), flush=True)
    # sections : une suite de nœuds, les gares en chemin [(rang du nœud, code, arrivée, départ)], ce qui prolonge hors de la carte
    S = []
    for t, k, ga, de, e, f, q, voie in W:
        A, g = t["arrets"], GENRES[t["genre"]]; dem = g[1] * (1.5 if t["dec"] else .5) + 25; I = K.cote(ga, q, -1, t.get("sauf", ()))[e] if ga else None; U = K.cote(de, q, 1, t.get("sauf", ()))[f] if de else None
        av = [(len(I[1]) - 1 - r, A[k - i]) for i, r in enumerate(I[2])][::-1] if ga else []; ap = [(r, A[k + i]) for i, r in enumerate(U[2])] if de else []
        if ga and de and e != f: n = I[1][::-1][:-1] + U[1][2:]; d = len(I[1]) - 1 - 1 - 1; P = [(n, av + [(r + d, a) for r, a in ap[1:]], ga[-1] not in quais, de[-1] not in quais, None, None)]
        else:
            mi = (A[k][1] + A[k][2]) // 2; P = ([(I[1][::-1], av, ga[-1] not in quais, False, None, mi if de else None)] if ga else []) + ([(U[1], ap, False, de[-1] not in quais, mi if ga else None, None)] if de else [])
        for n, l, b0, b1, v0, v1 in P:
            dec = -t["dec"] if t["dec"] and (v1 if t["cote"] == "part" else v0) is not None else t["dec"]      # la rame de tête devient celle de queue quand le train repart dans l'autre sens
            if not b0: x = V.prolonge([n[1], n[0]], dem)[::-1]; l = [(r + len(x) - 2, a) for r, a in l]; n = x + n[2:]
            if not b1: n = V.prolonge(n, dem)
            S.append(dict(t=t, n=n, l=l, b0=b0, b1=b1, v0=v0, v1=v1, voie=voie, g=g, dec=dec))
    ecrit_tout(V, S, gare, quais, D0, D1, version)


def horaire(V, s, gare, quais):
    """Les abscisses et les heures d'une section : gares, puis bords de la carte. Entre deux gares, le temps est réparti selon les vitesses limites, en accélérant et en freinant."""
    n, g = s["n"], s["g"]; x = np.concatenate([[0], np.cumsum([V.long(a, b) for a, b in zip(n, n[1:])])]); v = np.minimum([V.at[a, b][0] for a, b in zip(n, n[1:])], g[2]).astype(float); h = np.full(len(n), np.nan); l = s["l"]; tendu = []; G = []
    for (i, a), (j, b) in zip(l, l[1:]):
        X, U = x[i:j + 1], v[i:j]; dehors = 0
        if a[0] not in quais: r = 1.08 * math.dist(V.xy[n[i]], gare[a[0]][1]); X, U, dehors = np.concatenate([[X[0] - r], X]), np.concatenate([[160 if r < 2e5 else 260], U]), -1
        elif b[0] not in quais: r = 1.08 * math.dist(V.xy[n[j]], gare[b[0]][1]); X, U, dehors = np.concatenate([X, [X[-1] + r]]), np.concatenate([U, [160 if r < 2e5 else 260]]), 1
        G.append((i, j, dehors, allure(X, U, 999)))
    # les heures publiées sont arrondies à la minute : le départ d'une petite gare glisse dans sa minute (45 s au plus) pour que les deux trajets voisins aient la même allure, avec 20 s d'arrêt au moins
    ar, dp = [float(a[1]) for _, a in l], [float(a[2]) for _, a in l]
    for _ in range(12):
        for k in range(1, len(l) - 1):
            if l[k][1][0] == NANTES or l[k][1][2] - l[k][1][1] > 120: continue
            u, w = G[k - 1][3][-1], G[k][3][-1]; dp[k] = float(np.clip((u * ar[k + 1] + w * (dp[k - 1] + 20)) / (u + w), max(l[k][1][2], l[k][1][1] + 20), l[k][1][2] + 45)); ar[k] = dp[k] - 20 if (l[k][1][1] - dp[k - 1]) / u < 1.12 else min(l[k][1][1], dp[k] - 20); ar[k] = min(max(ar[k], l[k][1][1]), l[k][1][1] + 55)      # l'arrivée reste dans sa minute publiée, celle que la fiche affiche
    s["l"] = [(i, (a[0], u, w)) for (i, a), u, w in zip(l, ar, dp)]
    for k, (i, j, dehors, t) in enumerate(G): T = ar[k + 1] - dp[k]; tendu.append(T / t[-1]); t = dp[k] + t * T / t[-1]; h[i:j + 1] = t[1:] if dehors < 0 else t[:-1] if dehors > 0 else t
    return x, h, tendu


def ecrit_tout(V, S, gare, quais, D0, D1, version):
    b = json.load(open("app/site/jumeau/tuiles/metropole/metropole.json"))["boite"]; dans = lambda q: b[0] < q[0] - O[0] < b[2] and b[1] < q[1] - O[1] < b[3]; R, tendus = [], []
    for s in S:
        x, h, te = horaire(V, s, gare, quais); tendus += [(k, s["t"]["num"], s["t"]["genre"], gare[a[1][0]][0], gare[c[1][0]][0]) for k, a, c in zip(te, s["l"], s["l"][1:])]; d = [i for i, q in enumerate(s["n"]) if dans(V.xy[q])]
        if len(d) < 3: continue
        i, j = d[0], d[-1]; l = [(r, a) for r, a in s["l"] if i <= r <= j and a[0] in quais]; bord0, bord1 = i > 0 or s["b0"], j < len(s["n"]) - 1 or s["b1"]; besoin = s["g"][1] * (1 if s["dec"] else .5) + 1.5; recul = {}      # au départ ou au terminus, une rame trop près du butoir se décale pour tenir tout entière sur la voie, ses deux moitiés ensemble
        if l and not bord0 and l[0][0] - i >= 0: recul[l[0][0]] = max(0., besoin - (x[l[0][0]] - x[i]))
        if l and not bord1: recul[l[-1][0]] = recul.get(l[-1][0], 0.) - max(0., besoin - (x[j] - x[l[-1][0]]))
        F = [(x[r] - x[i] + recul.get(r, 0.), a[0], a[1], a[2]) for r, a in l]
        if not l and not (np.isfinite(h[i]) and np.isfinite(h[j])): continue
        if bord0 and np.isfinite(h[i]) and (not l or l[0][0] > i): F.insert(0, (0., None, h[i], h[i]))
        if bord1 and np.isfinite(h[j]) and (not l or l[-1][0] < j): F.append((x[j] - x[i], None, h[j], h[j]))
        if len(F) < 2: continue
        t0 = F[0][3] if F[0][1] is None else s["v0"] if s["v0"] is not None else F[0][3] - AVANT; t1 = F[-1][2] if F[-1][1] is None else s["v1"] if s["v1"] is not None else F[-1][2] + APRES; R.append((s, tuple(s["n"][i:j + 1]), F, t0, t1))
    q = np.array([x[0] for x in tendus]); print("  sections : %d · temps prévu / temps au plus vite d'après les vitesses limites : médiane %.2f, 1 %% %.2f · trop courts (< 0,95) : %d %s" % (len(R), np.median(q), np.quantile(q, .01), (q < .95).sum(), sorted(set(tendus))[:6]), flush=True)
    fin = collections.defaultdict(list)                            # ailleurs qu'à Nantes, une rame qui finit et une autre qui part de la même voie sont la même : la première s'efface quand la seconde paraît
    for i, r in enumerate(R):
        if r[2][-1][1] not in (None, NANTES): fin[r[0]["l"][-1][0] and r[0]["n"][r[0]["l"][-1][0]]].append(i)
    for i, r in enumerate(R):
        if r[2][0][1] in (None, NANTES): continue
        for j in fin.get(r[0]["n"][r[0]["l"][0][0]], []):
            q = R[j]
            if q[4] > r[3] and q[2][-1][2] < r[2][0][3] and q[0]["t"]["jours"] & r[0]["t"]["jours"]: x = max(q[2][-1][2] + 30, r[3]); R[j] = (*q[:4], min(q[4], x)); R[i] = r = (*r[:3], min(max(r[3], x), r[2][0][3] - 20), r[4])
    IT = sorted({r[1] for r in R}); ii = {k: i for i, k in enumerate(IT)}; vo = collections.defaultdict(set)
    for n in IT:
        for a, c in zip(n, n[1:]): vo[a].add(c); vo[c].add(a)
    coupe = {n for n, l in vo.items() if len(l) != 2} | {n[k] for n in IT for k in (0, -1)}; TR, seq = {}, []
    for n in IT:
        l, i = [], 0
        for j in range(1, len(n)):
            if n[j] in coupe: c = n[i:j + 1]; s = c[0] < c[-1] or c[0] == c[-1] and c <= c[::-1]; l.append((c if s else c[::-1], s)); i = j
        for c, _ in l: TR.setdefault(c, len(TR))
        seq.append(l)
    tr = list(TR); tr = [tr[i] for i in C_.ordre([[V.xy[k] for k in c] for c in tr])]; it = {c: i for i, c in enumerate(tr)}; Z = altitudes(V, IT, C_.Tabliers()); P = [np.array([V.xy[k] for k in c]) for c in tr]; km = sum(shapely.LineString(p).length for p in P) / 1000
    AF = sorted({c for r in R for _, c, _, _ in r[2] if c}); af = {c: i for i, c in enumerate(AF)}; NM = sorted({gare[r[0]["t"]["arrets"][k][0]][0] for r in R for k in (0, -1)}); nm = {c: i for i, c in enumerate(NM)}; GE = list(GENRES); nj = (D1 - D0).days + 1
    X = collections.defaultdict(set)
    for s, n, F, t0, t1 in R: t = s["t"]; X[round(t0), round(t1), t["num"], GE.index(t["genre"]), ii[n], nm[gare[t["arrets"][0][0]][0]], nm[gare[t["arrets"][-1][0]][0]], int(s["voie"] or 0), round(s["dec"] * 10), tuple((round(p * 10), 255 if c is None else af[c], round(a), round(d)) for p, c, a, d in F)] |= t["jours"]
    X = sorted((k, frozenset(v)) for k, v in X.items()); GR = sorted({tuple(sorted(v)) for _, v in X}); ig = {k: i for i, k in enumerate(GR)}; bits = np.zeros((len(GR), nj), "u1")
    for i, g in enumerate(GR): bits[i, list(g)] = 1
    tot = np.bincount([ig[tuple(sorted(v))] for _, v in X], minlength=len(GR)) @ bits.astype(int); types = []
    for w in range(7): js = [j for j in range(nj) if (D0 + datetime.timedelta(j)).weekday() == w]; mode = collections.Counter(int(tot[j]) // 15 for j in js).most_common(1)[0][0]; types.append(next(j for j in js if tot[j] // 15 == mode))
    lignes = [shapely.LineString(p - O) for p in P]; A = shapely.STRtree(lignes); vus = json.load(open("app/site/jumeau/couches/objets.json"))["trains"]; genes = [[round(q["p"][0][0], 1), round(q["p"][0][1], 1)] for q in vus if len(A.query(shapely.LineString([p[:2] for p in q["p"]]).buffer(1.6)))]
    print("  itinéraires : %d · tronçons : %d (%.0f km de voies) · voyages : %d · groupes de jours : %d · sections par jour : de %d à %d · rames du LiDAR sur une voie parcourue : %d sur %d" % (len(IT), len(tr), km, len(X), len(GR), tot.min(), tot.max(), len(genes), len(vus)), flush=True)
    fl = [y for k, _ in X for y in k[9]]; C_.ecrit("trains.bin", {"licence": "Horaires : SNCF, ODbL 1.0. Voies et quais : © les contributeurs d'OpenStreetMap, ODbL 1.0. Sol : LiDAR HD, IGN, Licence Ouverte 2.0.", "debut": str(D0), "jours": nj, "version": "%04d-%02d-%02d" % version, "types": types, "genres": [[k, *GENRES[k]] for k in GE],
        "gares": [[gare[c][0], int(c), *np.round(gare[c][1] - O).astype(int).tolist()] for c in AF], "noms": NM, "genes": genes, "troncons": len(tr), "groupes": len(GR)}, [
        *C_.ecarts(P), ("z", [Z.get(k, 0) for c in tr for k in c], "<i2"), ("v", [V.at[a, c_][0] if c_ is not None else 0 for c in tr for a, c_ in zip(c, (*c[1:], None))], "u1"),
        ("in", [len(l) for l in seq], "<u2"), ("it", [(it[c] + 1) * (1 if s else -1) for l in seq for c, s in l], "<i2"),
        ("el", [all(V.at[a, c][5] for a, c in zip(n, n[1:])) for n in IT], "u1"), ("t0", [k[0] for k, _ in X], "<i4"), ("t1", [k[1] for k, _ in X], "<i4"), ("num", [k[2] for k, _ in X], "<i4"), ("ge", [k[3] for k, _ in X], "u1"), ("vi", [k[4] for k, _ in X], "<u2"), ("de", [k[5] for k, _ in X], "<u2"), ("ve", [k[6] for k, _ in X], "<u2"), ("voie", [k[7] for k, _ in X], "u1"), ("dec", [k[8] for k, _ in X], "<i2"), ("vg", [ig[tuple(sorted(v))] for _, v in X], "<u2"),
        ("na", [len(k[9]) for k, _ in X], "u1"), ("ap", [y[0] for y in fl], "<i4"), ("ag", [y[1] for y in fl], "u1"), ("aa", [y[2] for y in fl], "<i4"), ("ad", [y[3] for y in fl], "<i4"), ("g", np.packbits(bits, axis=1, bitorder="little").ravel(), "u1")])


def relit():
    h, C = C_.relit("trains.bin"); k = np.concatenate([[0], np.cumsum(C["n"].astype(int))]); xy = np.stack([C["x"], C["y"]], 1).astype(int); o = np.cumsum(np.stack([C["x0"], C["y0"]], 1), axis=0); P = [(np.cumsum(xy[a:b], axis=0) + q) / 10 for a, b, q in zip(k, k[1:], o)]; Z = [C["z"][a:b] for a, b in zip(k, k[1:])]; U = [C["v"][a:b - 1] for a, b in zip(k, k[1:])]; e = np.concatenate([[0], np.cumsum(C["in"].astype(int))]); I = []
    for a, b in zip(e, e[1:]):
        p, z, v = [], [], []
        for s in C["it"][a:b].tolist(): q = P[abs(s) - 1][::1 if s > 0 else -1]; p += list(q if not p else q[1:]); y = Z[abs(s) - 1][::1 if s > 0 else -1]; z += list(y if not z else y[1:]); v += list(U[abs(s) - 1][::1 if s > 0 else -1])
        I.append((np.array(p), np.array(z), np.array(v)))
    return h, C, I


def verifier():
    h, C, I = relit(); f = np.concatenate([[0], np.cumsum(C["na"].astype(int))]); g = C["g"].reshape(h["groupes"], -1); cum = [np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]) for p, _, _ in I]
    pas = max(np.hypot(*np.diff(p, axis=0).T).max() for p, _, _ in I); an = max(np.degrees(np.abs((np.diff(np.unwrap(np.arctan2(*np.diff(p, axis=0).T[::-1])))))).max() for p, _, _ in I); print("  itinéraires : plus long pas %.0f m · plus fort angle entre deux pas %.0f°" % (pas, an))
    e = [math.dist([np.interp(C["ap"][k] / 10, cum[C["vi"][i]], I[C["vi"][i]][0][:, q]) for q in (0, 1)], h["gares"][C["ag"][k]][2:]) for i in range(len(C["num"])) for k in range(f[i], f[i + 1]) if C["ag"][k] < 255]; print("  arrêts du train à la gare : distance médiane %.0f m, pire %.0f m" % (np.median(e), max(e)))
    dt = np.concatenate([C["aa"][a + 1:b] - C["ad"][a:b - 1] for a, b in zip(f, f[1:])]); dl = np.concatenate([np.diff(C["ap"][a:b]) for a, b in zip(f, f[1:])]) / 10; print("  vitesse moyenne entre deux points d'horaire : médiane %.0f km/h, pire %.0f km/h · temps négatifs ou nuls : %d" % (np.median(dl / np.maximum(dt, 1)) * 3.6, (dl / np.maximum(dt, 1)).max() * 3.6, (dt <= 0).sum()))
    s = []
    for p, z, v in I:
        c = np.hypot(*np.diff(p, axis=0).T); k = (z[1:] > 0) & (z[:-1] > 0) & (c > 5); s += list(np.abs(np.diff(z.astype(int)))[k] / 10 / c[k])
    print("  pente des voies sur les ponts et dans les tunnels : 99 %% %.1f %%, pire %.1f %%" % (100 * np.quantile(s, .99), 100 * max(s)))
    L = np.array([q[2] for q in h["genres"]])
    for j in (h["types"][1], h["types"][5]):                       # deux trains au même endroit ? un mardi et un samedi ordinaires, toutes les 30 s
        V = [i for i in range(len(C["num"])) if g[C["vg"][i], j >> 3] >> (j & 7) & 1]; n, qui = 0, collections.Counter()
        for t in range(4 * 3600, 25 * 3600, 30):
            l = [(i, *[np.interp(np.interp(t, np.stack([C["aa"][f[i]:f[i + 1]], C["ad"][f[i]:f[i + 1]]], 1).ravel(), np.repeat(C["ap"][f[i]:f[i + 1]], 2) / 10) + C["dec"][i] / 10, cum[C["vi"][i]], I[C["vi"][i]][0][:, q]) for q in (0, 1)], np.interp(t, np.stack([C["aa"][f[i]:f[i + 1]], C["ad"][f[i]:f[i + 1]]], 1).ravel(), np.repeat(C["ap"][f[i]:f[i + 1]], 2) / 10) + C["dec"][i] / 10) for i in V if C["t0"][i] <= t <= C["t1"][i]]; n += len(l)
            if len(l) > 1:
                p = np.array([x[1:3] for x in l]); d = np.hypot(*(p[:, None] - p[None]).T)
                for a, b in zip(*np.nonzero(np.triu(d < 230, 1))):
                    (ia, _, _, sa), (ib, _, _, sb) = l[a], l[b]
                    if C["num"][ia] == C["num"][ib]: continue
                    la, lb = L[C["ge"][ia]] / 2 - 3, L[C["ge"][ib]] / 2 - 3; Pa, Pb = [np.stack([np.interp(s + np.arange(-e, e + 1, 8), cum[C["vi"][i]], I[C["vi"][i]][0][:, q]) for q in (0, 1)], 1) for i, s, e in ((ia, sa, la), (ib, sb, lb))]
                    if (np.hypot(*(Pa[:, None] - Pb[None]).T) < 4.4).sum() and shapely.LineString(Pa).distance(shapely.LineString(Pb)) < .8 and shapely.LineString(Pa).buffer(1).intersection(shapely.LineString(Pb).buffer(1)).area > 20: qui[int(C["num"][ia]), int(C["num"][ib])] += 1
        print("  jour type %s : %d trains, %.0f à la fois en moyenne · paires de rames l'une dans l'autre, en demi-minutes : %d %s" % (datetime.date.fromisoformat(h["debut"]) + datetime.timedelta(j), len(V), n / 2520, len(qui), qui.most_common(6)), flush=True)


if __name__ == "__main__":
    ETAPES = {"telecharge": telecharge, "calcule": calcule, "verifier": verifier}
    for a in sys.argv[1:] or list(ETAPES): print(a, flush=True); ETAPES[a]()
