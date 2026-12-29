"""La tempête de « Et si… ? » : ce qui est exposé au vent, selon sa direction (critères : tests/simulation/tempete.json, écrits avant le calcul).

    .venv/bin/python -I app/scripts/jumeau_tempete.py relief     le relevé LiDAR à 2 m, gardé hors du dépôt
    .venv/bin/python -I app/scripts/jumeau_tempete.py reel       géométrie et station → controles_reel.json
    .venv/bin/python -I app/scripts/jumeau_tempete.py controles  hauteurs, stabilité → data/jumeau/simulation/tempete/controles.json
    .venv/bin/python -I app/scripts/jumeau_tempete.py rues       les grands arbres publics qui atteignent chaque rue → data/jumeau/simulation/tempete/rues.npy
    .venv/bin/python -I app/scripts/jumeau_tempete.py heures     les relevés des tempêtes rejouées → app/site/jumeau/simulation/tempete.json
    .venv/bin/python -I app/scripts/jumeau_tempete.py lieux      le contrôle contre 28 lieux de chutes réelles
    .venv/bin/python -I app/scripts/jumeau_tempete.py ecrire     → app/site/jumeau/simulation/tempete.bin

L'angle Sx : depuis un sommet, le plus grand angle vers ce qui le dépasse en remontant le vent sur 300 m, moyenne de 5 rayons sur 30 degrés. 6 degrés et plus : abrité ; 0 et moins : exposé ; entre les deux : à moitié.
Cet angle a raté son contrôle à la station météo : il n'est ni publié ni utilisé pour les rues. C'est de la géométrie, pas une vitesse de vent : ni coin d'immeuble, ni tourbillon, ni accélération dans une rue. Lambert 93 dans les calculs, repère de la maquette (354500, 6688350) dans les fichiers.
"""
import gzip, importlib.util, json, os, sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__)); D = "data/jumeau/simulation/tempete/"; VENT = "data/jumeau/brut/vent/"; S = "app/site/jumeau/simulation/"; O = np.array([354500., 6688350.])
X0, Y1, PAS = 349000, 6699000, 2.; ABRI, NU = 6., 0.; DIRS = np.arange(0, 360, 30); STATION = (350961.64, 6682380.79)
H_MIN = 10.      # un arbre plus petit ne barre pas une rue


def module(nom):
    s = importlib.util.spec_from_file_location(nom, os.path.join(ICI, nom + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def relief():
    """MNS et MNT à 2 m (moyenne de 16 cases). Les tuiles LiDAR absentes de la mosaïque y valent exactement 0 : elles deviennent « inconnu »."""
    import rasterio
    from rasterio.enums import Resampling
    os.makedirs(D, exist_ok=True)
    for n in ("MNS", "MNT"):
        with rasterio.open(f"data/jumeau/ile/{n}_metropole.vrt") as f: a = f.read(1, out_shape=(f.height // 4, f.width // 4), resampling=Resampling.average).astype("f4"); trou = f.read(1, out_shape=(f.height // 4, f.width // 4), resampling=Resampling.nearest) == 0
        a[trou & (np.abs(a) < 1e-6) | ~np.isfinite(a) | (a < -50) | (a > 500)] = np.nan; np.save(D + n + "_2m.npy", a); print(n, a.shape, "inconnu : %.1f %%" % (100 * np.isnan(a).mean()))


def sx(M, x, y, z, dirs, debut, dmax=300., fen=30., nuls=None, ids=None, x0=X0, y1=Y1, pas=PAS):
    """Sx en degrés, (points, directions). debut : distance où commence chaque rayon (sa propre couronne, son propre toit). nuls/ids : grille des bâtiments et numéro à ignorer. nan si plus de 10 % du rayon est inconnu."""
    n = len(x); R = np.full((n, len(dirs)), np.nan, "f4"); az = np.linspace(-fen / 2, fen / 2, 5); d = np.arange(pas * 2, dmax + pas / 4, pas / 2)      # un point tous les mètres : au pas de 2 m, le premier essai géométrique ratait de 0,006 degré
   
    def bloc(q):
        a, b = q; X, Y, Z = x[a:b, None], y[a:b, None], z[a:b, None]; loin = d[None] >= debut[a:b, None]
        for k, t in enumerate(dirs):
            s = np.zeros(b - a, "f4"); vide = np.zeros(b - a)
            for e in az:
                r = np.radians(t + e); i = np.floor((y1 - Y - d * np.cos(r)) / pas).astype(np.int32); j = np.floor((X + d * np.sin(r) - x0) / pas).astype(np.int32); dans = (i >= 0) & (i < M.shape[0]) & (j >= 0) & (j < M.shape[1]); i[~dans] = 0; j[~dans] = 0
                h = M[i, j]; h = np.where(dans, h, np.nan); bon = loin & np.isfinite(h); vide += (loin & ~np.isfinite(h)).sum(1) / np.maximum(loin.sum(1), 1) / len(az)
                if ids is not None: bon &= nuls[i, j] != ids[a:b, None]
                s += np.degrees(np.arctan(np.max(np.where(bon, (np.nan_to_num(h) - Z) / d, -10.), 1))) / len(az)
            R[a:b, k] = np.where(vide > .1, np.nan, s)
    with ThreadPoolExecutor(6) as ex: list(ex.map(bloc, [(a, min(a + 2000, n)) for a in range(0, n, 2000)]))
    return R


def classe(s): return np.where(np.isnan(s), 0, np.where(s >= ABRI, 1, np.where(s <= NU, 3, 2))).astype("u1")      # 0 hors calcul, 1 abrité, 2 à moitié, 3 exposé


def lit():
    """Le relief à 2 m, complété autour de la station de Bouguenais par deux images d'altitude de l'IGN (LiDAR HD, 1,6 km de côté)."""
    import rasterio
    R = []
    for n in ("MNS", "MNT"):
        a = np.load(D + n + "_2m.npy")
        with rasterio.open(VENT + f"station/{n}.tif") as f: t = f.read(1).astype("f4"); i, j = round((Y1 - f.bounds.top) / PAS), round((f.bounds.left - X0) / PAS)
        t[~np.isfinite(t) | (t < -50) | (t > 500)] = np.nan; v = a[i:i + t.shape[0], j:j + t.shape[1]]; k = np.isfinite(v) & np.isfinite(t); print("  ", n, "station : raccord avec la mosaïque, écart médian %.2f m sur %d cases" % (np.median(np.abs(v[k] - t[k])) if k.any() else np.nan, k.sum())); v[np.isnan(v)] = t[np.isnan(v)]; R.append(a)
    return tuple(R)


def batiments(M):
    """Les bâtiments de couches/batiments.bin, dans leur ordre : point haut du toit (90e centile du relevé), centre, et la grille de leurs numéros à 2 m."""
    import shapely
    from rasterio import features as rf
    from rasterio.transform import from_origin
    C = module("jumeau_couches"); P, _ = C.J.lit_bati(); G = np.array([shapely.Polygon(p) for p in P]); G = shapely.make_valid(G[np.flatnonzero(shapely.intersects(G, C.BOITE))]); n = len(G); assert n == json.load(open("app/site/jumeau/couches/batiments.json"))["n"]
    I = rf.rasterize(((g, k + 1) for k, g in enumerate(G)), out_shape=M.shape, transform=from_origin(X0, Y1, PAS, PAS), fill=0, dtype="int32"); xy = shapely.get_coordinates(shapely.point_on_surface(G)); q = np.flatnonzero((I > 0) & np.isfinite(M)); k = I.flat[q]; v = M.flat[q]; o = np.lexsort((v, k)); k, v = k[o], v[o]; deb = np.searchsorted(k, np.arange(1, n + 2)); m = np.diff(deb)
    z = np.where(m > 0, v[np.minimum(deb[:-1] + np.maximum(np.ceil(.9 * m).astype(int) - 1, 0), len(v) - 1)], np.nan); return xy[:, 0], xy[:, 1], z, I, np.arange(1, n + 1), C


def arbres():
    """L'inventaire public dans l'emprise des couches : place, pied, hauteur LiDAR (plus haut point à moins de 3 m, à plus d'un mètre de tout bâtiment : le bord d'un toit passait pour un arbre), classe de hauteur relevée sur place."""
    import rasterio, shapely
    from pyproj import Transformer
    from rasterio import features as rf
    from rasterio.transform import from_origin
    C = module("jumeau_couches"); A = json.load(open(C.J.B + "arbres.json")); x, y = Transformer.from_crs(4326, 2154, always_xy=True).transform([a["geo_point_2d"]["lon"] for a in A], [a["geo_point_2d"]["lat"] for a in A]); x, y = np.array(x), np.array(y); E = C.E; q = np.flatnonzero((x > E[0]) & (x < E[2]) & (y > E[1]) & (y < E[3])); x, y = x[q], y[q]
    cl = [(A[i]["lib_hauteur_totale"] or "") for i in q]; bas = np.array([float(c.split("-")[0]) if "-" in c else np.nan for c in cl]); haut = np.array([float(c.split("-")[1].split()[0]) if "-" in c else np.nan for c in cl])
    f, g = (rasterio.open(f"data/jumeau/ile/{n}_metropole.vrt") for n in ("MNS", "MNT")); w = ((int((Y1 - E[3]) * 2), int((Y1 - E[1]) * 2)), (int((E[0] - X0) * 2), int((E[2] - X0) * 2))); m = f.read(1, window=w); t = g.read(1, window=w); G = shapely.make_valid(np.array([shapely.Polygon(p) for p in C.J.lit_bati()[0]])); G = shapely.buffer(G[shapely.intersects(G, C.BOITE)], 1.); mur = rf.rasterize(((k, 1) for k in G), out_shape=m.shape, transform=from_origin(E[0], E[3], .5, .5), fill=0, dtype="uint8") > 0; r = 6; h = np.full(len(x), -np.inf, "f4"); i, j = np.floor((E[3] - y) * 2).astype(int), np.floor((x - E[0]) * 2).astype(int)
    for a in range(-r, r + 1):
        for b in range(-r, r + 1):
            if a * a + b * b > r * r: continue
            u, v = np.clip(i + a, 0, m.shape[0] - 1), np.clip(j + b, 0, m.shape[1] - 1); h = np.maximum(h, np.where(mur[u, v] | (m[u, v] == 0), -np.inf, m[u, v]))
    pied = t[np.clip(i, 0, t.shape[0] - 1), np.clip(j, 0, t.shape[1] - 1)].astype("f4"); return x, y, pied, np.where(np.isfinite(h) & (pied != 0), h - pied, np.nan), bas, haut


def rang(a, b):
    from scipy.stats import spearmanr
    return float(spearmanr(a, b)[0])


def geometrie():
    """Un terrain plat, puis un mur de 20 m au nord d'un point, à 50, 100 et 200 m : l'angle est connu. Le mur est un cercle, pour valoir dans toutes les directions."""
    n = 401; yy, xx = np.mgrid[:n, :n]; r = np.hypot(xx - 200, yy - 200) * 2; un = lambda M: sx(M, np.array([401.]), np.array([401.]), np.array([0.]), DIRS, np.array([4.]), x0=0, y1=802, pas=2.)[0]; plat = un(np.full((n, n), -5., "f4")); e = []
    for d in (50, 100, 200): e.append(np.abs(un(np.where(np.abs(r - d - 3) <= 3, 20., -5.).astype("f4")) - np.degrees(np.arctan(20 / d))).max())
    return {"plat_expose": bool((plat <= 0).all()), "ecart_max": float(max(e)), "passe": bool((plat <= 0).all() and max(e) <= .3)}


def station(M, T):
    """Turbulence mesurée (FXI/FF) et angle Sx, dans 36 directions, à l'anémomètre de Bouguenais."""
    import pandas as pd
    c = ["NUM_POSTE", "AAAAMMJJHH", "FF", "DD", "FXI", "QFF", "QFXI"]; V = pd.concat([pd.read_csv(VENT + f + ".csv.gz", sep=";", usecols=c) for f in ("H_44_previous-2020-2024", "H_44_latest-2025-2026")]); V = V[(V.NUM_POSTE == 44020001) & (V.FF >= 5) & V.FXI.notna() & V.DD.between(10, 360) & (V.QFF != 2) & (V.QFXI != 2)]
    x, y = STATION; sol = float(T[int((Y1 - y) / PAS), int((x - X0) / PAS)]); d = np.arange(10, 361, 10); g = (V.FXI / V.FF).groupby((V.DD / 10).round().astype(int) * 10); G = g.median().reindex(d); N = g.size().reindex(d).fillna(0); s = sx(M, np.array([x]), np.array([y]), np.array([sol + 10]), d, np.array([4.]))[0]; ok = np.isfinite(G.values) & np.isfinite(s) & (N.values >= 30)
    r = rang(s[ok], G.values[ok]); tours = [rang(np.roll(s, k)[ok], G.values[ok]) for k in range(1, 36)]; mieux = int(sum(r > t for t in tours)); return {"sol": sol, "heures": int(len(V)), "directions": int(ok.sum()), "rang": r, "rotations_battues": mieux, "sx": [round(float(v), 2) for v in s], "rafale_sur_vent": [round(float(v), 3) if np.isfinite(v) else None for v in G.values], "heures_par_direction": [int(v) for v in N.values], "passe": bool(r >= .5 and mieux >= 34)}


def reel():
    M, T = lit(); R = {"geometrie": geometrie(), "station": station(M, T)}; json.dump(R, open(D + "controles_reel.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(R, ensure_ascii=False))


def controles():
    M, T = lit(); R = {}
    x, y, z, I, ids, _ = batiments(M); ax, ay, pied, h, bas, haut = arbres(); q = np.isfinite(h) & np.isfinite(bas); dans = (h[q] >= bas[q] - 3) & (h[q] <= haut[q] + 3); r = rang(h[q], (bas[q] + haut[q]) / 2); R["hauteurs"] = {"arbres_emprise": len(ax), "compares": int(q.sum()), "dans_la_classe_a_3m": float(dans.mean()), "rang": r, "par_classe": {f"{int(b)}": [int((bas[q] == b).sum()), float(dans[bas[q] == b].mean()), float(np.median(h[q][bas[q] == b]))] for b in np.unique(bas[q])}, "passe": bool(dans.mean() >= .6 and r >= .6)}; print(json.dumps(R["hauteurs"]), flush=True)
    deb = np.full(len(x), 6.); f = lambda **k: classe(sx(M, x, y, z, DIRS, deb, nuls=I, ids=ids, **k)); base = f(); np.save(D + "classes_bati.npy", base); E = {}
    for nom, k in (("200 m", {"dmax": 200.}), ("500 m", {"dmax": 500.}), ("20 degrés", {"fen": 20.}), ("40 degrés", {"fen": 40.})): c = f(**k); v = (base > 0) & (c > 0); E[nom] = float((base[v] == c[v]).mean()); print(nom, E[nom], flush=True)
    R["stabilite"] = {"meme_classe": E, "hors_calcul": float((base == 0).mean()), "parts": [float((base == k).mean()) for k in range(4)], "passe": min(E.values()) >= .85}
    json.dump(R, open(D + "controles.json", "w"), ensure_ascii=False, indent=1); print({k: v["passe"] for k, v in R.items()})


def reseau():
    """Les rues de simulation/rues.bin, dans leur ordre : tracé (Lambert 93), largeur, nom ; et celles qu'un arbre au sol ne peut pas atteindre (souterrain, pont)."""
    import shapely
    M = module("jumeau_circulation"); M.T = S; h, C = M.relit("rues.bin"); t = np.load("data/jumeau/simulation/trafic.npz"); assert len(t["w"]) == h["n"]; deb = np.concatenate([[0], np.cumsum(C["n"].astype(int))]); d = np.stack([C["x"], C["y"]], 1).astype(int); d[deb[:-1]] = 0; o = np.cumsum(np.stack([C["x0"], C["y0"]], 1), 0); L, haut = [], []
    for e in range(h["n"]): a, b = deb[e], deb[e + 1]; L.append(shapely.LineString(o[e] + np.cumsum(d[a:b], 0) + O)); haut.append(C["z"][a:b].any())
    return h, C, np.array(L), np.where(t["w"] > 0, t["w"], 4.), t["sous"] | np.array(haut) | (C["genre"] & 32 > 0)


def rues():
    """Pour chaque rue et chacune des 12 directions du vent : combien d'arbres publics de 10 m et plus atteignent la chaussée en tombant dans le sens du vent, à 30 degrés près. Sans les arbres notés 0 à 5 m sur place."""
    import shapely
    x, y, _, h, bas, _ = arbres(); C = module("jumeau_couches"); q = np.flatnonzero(np.isfinite(h) & (h >= H_MIN) & (h <= 45) & (bas != 0));      # noté 0 à 5 m sur place : la hauteur lue est celle d'un voisin
    x, y, h = x[q], y[q], h[q]; _, R, L, w, exclu = reseau(); T = shapely.STRtree(L); N = np.zeros((len(L), 12), int); az = np.radians(np.arange(0, 360, 10)); tout = 0
    X, Y, H = (np.repeat(v, 36) for v in (x, y, h)); A = np.tile(az, len(x)); k = np.repeat(np.arange(len(x)), 36); rayons = shapely.linestrings(np.stack([np.stack([X, Y], 1), np.stack([X + H * np.sin(A), Y + H * np.cos(A)], 1)], 1)); i, j = T.query(rayons, predicate="dwithin", distance=6.); b = ~exclu[j]; i, j = i[b], j[b]; b = shapely.distance(rayons[i], L[j]) <= np.minimum(w[j] / 2, 6); i, j = i[b], j[b]; tree, ray = k[i], i % 36
    for t in range(12):
        c = (t * 3 + 18) % 36; dedans = np.abs((ray - c + 18) % 36 - 18) <= 3; u = np.unique(tree[dedans].astype(np.int64) * len(L) + j[dedans]); np.add.at(N[:, t], u % len(L), 1)
    np.save(D + "rues.npy", np.minimum(N, 255).astype("u1")); boite = shapely.box(*C.E); dans = shapely.within(L, boite) & ~exclu; lon = shapely.length(L); np.save(D + "rues_dans.npy", dans)
    print(len(x), "arbres de 10 m et plus ·", int(len(np.unique(tree))), "atteignent une chaussée, dans une direction au moins"); print("part des km signalés par direction :", [round(float(lon[dans & (N[:, t] > 0)].sum() / lon[dans].sum()), 3) for t in range(12)])


def ecrire():
    """simulation/tempete.bin (gzip) : nombre de rues suivies, sans arbre comprises, et leurs mètres (u4), numéros de rue dans rues.bin (i4), puis pour chacune des 12 directions le nombre d'arbres par rue (u1)."""
    import shapely
    N = np.load(D + "rues.npy"); dans = np.load(D + "rues_dans.npy"); L = shapely.length(reseau()[2]); e = np.flatnonzero(dans); b = np.array([len(e), round(L[dans].sum())], "<u4").tobytes() + e.astype("<i4").tobytes() + N[e].T.astype("u1").tobytes()
    with open(S + "tempete.bin", "wb") as f: f.write(gzip.compress(b, 9, mtime=0))
    v = N[e, 8] / np.maximum(L[e], 100) * 100; print(len(e), "rues, %.0f km suivis, %d ko" % (L[dans].sum() / 1000, os.path.getsize(S + "tempete.bin") / 1000), "· pour 100 m, vent d'ouest-sud-ouest :", [int(((v > a) & (v < b_)).sum()) for a, b_ in ((0, 2), (2, 5), (5, 1e9))])


def lieux():
    """Le contrôle « rues » : les voies où un arbre est vraiment tombé (tests/simulation/tempete_lieux.json) sont-elles parmi celles que la carte signale, pour le vent mesuré ce jour-là ?"""
    import re, unicodedata
    import pandas as pd, shapely
    h, C, L, _, exclu = reseau(); N = np.load(D + "rues.npy"); dans = np.load(D + "rues_dans.npy"); simple = lambda t: re.sub(r"[^a-z0-9]+", " ", "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))).strip(); noms = np.array([simple(n) for n in h["noms"]])[C["nom"]]
    q = pd.read_csv(VENT + "Q_44_previous-1950-2024_RR-T-Vent.csv.gz", sep=";", usecols=["NUM_POSTE", "AAAAMMJJ", "FXI", "DXI"]); q = q[q.NUM_POSTE == 44020001].set_index("AAAAMMJJ"); v = pd.read_csv(VENT + "H_44_latest-2025-2026.csv.gz", sep=";", usecols=["NUM_POSTE", "AAAAMMJJHH", "FXI", "DXI"]); v = v[(v.NUM_POSTE == 44020001) & v.FXI.notna()]
    def vent(j):
        j = int(j.replace("-", ""))
        if j in q.index and np.isfinite(q.DXI.get(j, np.nan)): return float(q.FXI[j]), float(q.DXI[j])
        t = v[v.AAAAMMJJHH // 100 == j]; r = t.loc[t.FXI.idxmax()]; return float(r.FXI), float(r.DXI)
    import shapely.geometry; from pyproj import Transformer; P = Transformer.from_crs(4326, 2154, always_xy=True); R = []
    F = {f["properties"].get("nom") or f["properties"].get("nom_officiel") or f["properties"].get("libelle"): shapely.make_valid(shapely.transform(shapely.geometry.shape(f["geometry"]), lambda c: np.stack(P.transform(c[:, 0], c[:, 1]), 1))) for f in json.load(open("data/nm_communes.geojson"))["features"]}
    for j, c, n, sur in json.load(open("tests/simulation/tempete_lieux.json"))["lieux"]:
        raf, d = vent(j); t = round(d / 30) % 12; m = noms == simple(n)
        if c in F: m &= shapely.intersects(L, F[c])
        e = np.flatnonzero(m & dans); R.append({"jour": j, "commune": c, "voie": n, "sur_la_voie": sur, "rafale_kmh": round(raf * 3.6), "part_signalee": round(float(shapely.length(L[e[N[e, t] > 0]]).sum() / shapely.length(L[e]).sum()), 2) if len(e) else None, "direction": d, "troncons": int(m.sum()), "dans_le_cadre": len(e), "arbres": int(N[e, t].sum()) if len(e) else None})
    ok = [r for r in R if r["arbres"] is not None]; k = sum(r["arbres"] > 0 for r in ok); u = {}
    for r in ok: u.setdefault(round(r["direction"] / 30) % 12, 0); u[round(r["direction"] / 30) % 12] += 1
    base = {}
    for t in u: T = pd.DataFrame({"n": noms[dans], "a": N[dans, t] > 0, "l": shapely.length(L[dans])}); T = T[T.n != ""].groupby("n").agg(a=("a", "any"), l=("l", "sum")); base[t] = (float(T.a.mean()), T)
    b = sum(base[t][0] * c for t, c in u.items()) / max(len(ok), 1); p = k / max(len(ok), 1)
    # à longueur égale : une longue avenue a plus de chances d'être signalée qu'une impasse ; pour chaque lieu, les 200 voies de longueur la plus proche
    pareil = []
    for r in ok: T = base[round(r["direction"] / 30) % 12][1]; l = T.l.get(simple(r["voie"])); pareil.append(float(T.iloc[np.argsort(np.abs(T.l.values - l))[:200]].a.mean()))
    S_ = {"exploitables": len(ok), "retrouves": k, "part": p, "rues_nommees_signalees": b, "a_longueur_egale": float(np.mean(pareil)) if pareil else None, "confirmes": [sum(r["arbres"] > 0 for r in ok if r["sur_la_voie"]), sum(r["sur_la_voie"] for r in ok)], "passe": bool(len(ok) >= 8 and p >= .65 and p - b >= .2), "lieux": R}
    json.dump(S_, open(D + "controle_lieux.json", "w"), ensure_ascii=False, indent=1)
    for r in R: print(r["jour"], r["voie"], "|", r["rafale_kmh"], "km/h", r["direction"], "| tronçons", r["troncons"], "cadre", r["dans_le_cadre"], "arbres", r["arbres"], "part", r["part_signalee"])
    print({k: v for k, v in S_.items() if k != "lieux"})


POSTES = {44020001: "Nantes-Bouguenais", 44110002: "Nort-sur-Erdre", 44181001: "Saint-Même-le-Tenu", 44103001: "Saint-Nazaire-Montoir", 44184001: "Pointe de Chemoulin"}
EPISODES = {"ciaran": (2023110119, 2023110217), "caetano": (2024112108, 2024112120)}


def heures():
    """Les relevés des deux tempêtes rejouées, heure par heure (UTC) → simulation/tempete.json. Une ligne : fin de l'heure (ms), puis à Nantes rafale et vent moyen (km/h), direction de la rafale, minute de la rafale, pluie (mm) ; puis la rafale des quatre autres postes."""
    import pandas as pd
    V = pd.read_csv(VENT + "H_44_previous-2020-2024.csv.gz", sep=";", usecols=["NUM_POSTE", "AAAAMMJJHH", "RR1", "FF", "FXI", "DXI", "HXI", "QFXI", "QFF"]); R = {}; km = lambda v: None if pd.isna(v) else round(float(v) * 3.6)
    for k, (a, b) in EPISODES.items():
        q = V[V.AAAAMMJJHH.between(a, b)]; P = {n: q[q.NUM_POSTE == n].set_index("AAAAMMJJHH") for n in POSTES}; n = P[44020001]; assert (n.QFXI == 1).all() and n.FXI.notna().all(); L = []
        for h, r in n.iterrows():
            t = pd.Timestamp(str(h)[:8] + "T" + str(h)[8:] + ":00", tz="UTC"); m = int(r.HXI); L.append([int(t.timestamp() * 1000), km(r.FXI), km(r.FF), int(r.DXI), m // 100 * 60 + m % 100, float(r.RR1) if pd.notna(r.RR1) else None, *[km(P[p].FXI.get(h)) for p in list(POSTES)[1:]]])
        R[k] = L; print(k, len(L), "heures, rafale la plus forte", max(l[1] for l in L), "km/h, pluie", sum(l[5] or 0 for l in L), "mm")
    json.dump({"source": "Météo-France, données climatologiques horaires (Licence Ouverte 2.0), vent instantané (FXI)", "postes": list(POSTES.values()), **R}, open(S + "tempete.json", "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__": {"relief": relief, "reel": reel, "controles": controles, "rues": rues, "heures": heures, "lieux": lieux, "ecrire": ecrire}[sys.argv[1]]()
