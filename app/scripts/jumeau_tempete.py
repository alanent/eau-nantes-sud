"""La tempête de « Et si… ? » : ce qui est exposé au vent, selon sa direction (critères : tests/simulation/tempete.json, écrits avant le calcul).

    .venv/bin/python -I app/scripts/jumeau_tempete.py relief     le relevé LiDAR à 2 m, gardé hors du dépôt
    .venv/bin/python -I app/scripts/jumeau_tempete.py reel       géométrie et station → controles_reel.json
    .venv/bin/python -I app/scripts/jumeau_tempete.py controles  hauteurs, stabilité → data/jumeau/simulation/tempete/controles.json
    .venv/bin/python -I app/scripts/jumeau_tempete.py ecrire     → app/site/jumeau/simulation/tempete.bin et tempete.json

L'angle Sx : depuis un sommet, le plus grand angle vers ce qui le dépasse en remontant le vent sur 300 m, moyenne de 5 rayons sur 30 degrés. 6 degrés et plus : abrité ; 0 et moins : exposé ; entre les deux : à moitié.
C'est de la géométrie, pas une vitesse de vent : ni coin d'immeuble, ni tourbillon, ni accélération dans une rue. Lambert 93 dans les calculs, repère de la maquette (354500, 6688350) dans les fichiers.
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


def arbres(I):
    """L'inventaire public dans l'emprise des couches : place, pied, hauteur LiDAR (plus haut point à moins de 3 m, hors bâtiment), classe de hauteur relevée sur place."""
    import rasterio
    from pyproj import Transformer
    C = module("jumeau_couches"); A = json.load(open(C.J.B + "arbres.json")); x, y = Transformer.from_crs(4326, 2154, always_xy=True).transform([a["geo_point_2d"]["lon"] for a in A], [a["geo_point_2d"]["lat"] for a in A]); x, y = np.array(x), np.array(y); E = C.E; q = np.flatnonzero((x > E[0]) & (x < E[2]) & (y > E[1]) & (y < E[3])); x, y = x[q], y[q]
    cl = [(A[i]["lib_hauteur_totale"] or "") for i in q]; bas = np.array([float(c.split("-")[0]) if "-" in c else np.nan for c in cl]); haut = np.array([float(c.split("-")[1].split()[0]) if "-" in c else np.nan for c in cl])
    f, g = (rasterio.open(f"data/jumeau/ile/{n}_metropole.vrt") for n in ("MNS", "MNT")); w = ((int((Y1 - E[3]) * 2), int((Y1 - E[1]) * 2)), (int((E[0] - X0) * 2), int((E[2] - X0) * 2))); m = f.read(1, window=w); t = g.read(1, window=w); r = 6; h = np.full(len(x), -np.inf, "f4"); i, j = np.floor((E[3] - y) * 2).astype(int), np.floor((x - E[0]) * 2).astype(int)
    for a in range(-r, r + 1):
        for b in range(-r, r + 1):
            if a * a + b * b > r * r: continue
            u, v = np.clip(i + a, 0, m.shape[0] - 1), np.clip(j + b, 0, m.shape[1] - 1); bat = I[np.clip(((Y1 - E[3]) + u / 2) / PAS, 0, I.shape[0] - 1).astype(int), np.clip((E[0] - X0 + v / 2) / PAS, 0, I.shape[1] - 1).astype(int)] > 0; h = np.maximum(h, np.where(bat | (m[u, v] == 0), -np.inf, m[u, v]))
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
    x, y, z, I, ids, _ = batiments(M); ax, ay, pied, h, bas, haut = arbres(I); q = np.isfinite(h) & np.isfinite(bas); dans = (h[q] >= bas[q] - 3) & (h[q] <= haut[q] + 3); r = rang(h[q], (bas[q] + haut[q]) / 2); R["hauteurs"] = {"arbres_emprise": len(ax), "compares": int(q.sum()), "dans_la_classe_a_3m": float(dans.mean()), "rang": r, "par_classe": {f"{int(b)}": [int((bas[q] == b).sum()), float(dans[bas[q] == b].mean()), float(np.median(h[q][bas[q] == b]))] for b in np.unique(bas[q])}, "passe": bool(dans.mean() >= .6 and r >= .6)}; print(json.dumps(R["hauteurs"]), flush=True)
    deb = np.full(len(x), 6.); f = lambda **k: classe(sx(M, x, y, z, DIRS, deb, nuls=I, ids=ids, **k)); base = f(); np.save(D + "classes_bati.npy", base); E = {}
    for nom, k in (("200 m", {"dmax": 200.}), ("500 m", {"dmax": 500.}), ("20 degrés", {"fen": 20.}), ("40 degrés", {"fen": 40.})): c = f(**k); v = (base > 0) & (c > 0); E[nom] = float((base[v] == c[v]).mean()); print(nom, E[nom], flush=True)
    R["stabilite"] = {"meme_classe": E, "hors_calcul": float((base == 0).mean()), "parts": [float((base == k).mean()) for k in range(4)], "passe": min(E.values()) >= .85}
    json.dump(R, open(D + "controles.json", "w"), ensure_ascii=False, indent=1); print({k: v["passe"] for k, v in R.items()})


if __name__ == "__main__": {"relief": relief, "reel": reel, "controles": controles}[sys.argv[1]]()
