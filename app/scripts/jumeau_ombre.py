"""Les bâtiments témoins du scénario « poser un immeuble » (tests/simulation/immeuble.json) : tirage au sort, relief avec et sans chacun.

    .venv/bin/python -I app/scripts/jumeau_ombre.py            écrit data/jumeau/simulation/ombre/<n>.bin et temoins.json, lus par tests/simulation/immeuble.mjs
    .venv/bin/python -I app/scripts/jumeau_ombre.py dessus     écrit app/site/jumeau/couches/dessus/<colonne>_<rang>.bin, le relief que lit la page

Un fichier « dessus » couvre 500 m × 500 m, compressé (gzip) : 126 × 126 altitudes du sol tous les 4 m (int16, cm, en écarts le long d'une ligne), puis 500 × 500 hauteurs au-dessus du sol
tous les 1 m (un octet : quarts de mètre jusqu'à 40 m, puis mètres). La colonne 0 commence à x = -2500, le rang 0 à z = -4650, repère de la maquette (x à l'est, z au sud).
"""
import gzip, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, rasterio, shapely

D = "data/jumeau/simulation/ombre/"; O = (354500, 6688350); N = 1024


def main():
    os.makedirs(D, exist_ok=True); mns, mnt = (rasterio.open(f"data/jumeau/ile/{n}_nantes.tif") for n in ("MNS", "MNT")); b = mns.bounds; L = json.load(open("data/jumeau/ile/batiments_nantes.json"))
    P = [shapely.make_valid(shapely.Polygon(g[0], g[1:])) for _, g in L]; T = shapely.STRtree(P); ok = []
    for i, (q, _) in enumerate(L):
        p, c = P[i], P[i].centroid; h = q.get("hauteur") or 0
        if q.get("usage_1") not in ("Résidentiel", "Commercial et services") or q.get("etat_de_l_objet") != "En service" or not 200 <= p.area <= 2000 or not 8 <= h <= 40 or not (q.get("date_d_apparition") or "9999")[:4] < "2023": continue
        if not (b.left + 600 < c.x < b.right - 600 and b.bottom + 600 < c.y < b.top - 600) or p.area < .85 * p.minimum_rotated_rectangle.area or len(T.query(p, predicate="dwithin", distance=3)) > 1: continue
        ok.append(i)
    choix = sorted(ok, key=lambda i: L[i][0]["cleabs"]); choix = [choix[k] for k in np.random.default_rng(44).permutation(len(choix))[:12]]; print(len(ok), "bâtiments possibles, 12 tirés"); R = []
    soleil = {s: np.load(f"data/jumeau/soleil_{s}_1m.npy", mmap_mode="r") for s in ("hiver", "ete")}
    for k, i in enumerate(choix):
        p = P[i]; c = p.centroid; x0, y1 = round(c.x) - N // 2, round(c.y) + N // 2; w = ((round((b.top - y1) * 2), round((b.top - y1) * 2) + 2 * N), (round((x0 - b.left) * 2), round((x0 - b.left) * 2) + 2 * N))
        S = mns.read(1, window=w).astype("f4"); G = mnt.read(1, window=w).astype("f4"); S[~np.isfinite(S) | (S < -50) | (S > 500)] = -50; G[~np.isfinite(G) | (G < -50) | (G > 500)] = np.nan; S = S.reshape(N, 2, N, 2).max((1, 3)); G = np.nanmean(G.reshape(N, 2, N, 2), (1, 3))
        x, y = np.meshgrid(x0 + np.arange(N) + .5, y1 - np.arange(N) - .5); m = shapely.contains_xy(p.buffer(2), x, y); pied = float(np.nanmedian(G[shapely.contains_xy(p, x, y)])) if np.isfinite(G[m]).any() else float(np.percentile(S[m], 2)); V = S.copy(); V[m] = np.where(np.isfinite(G[m]), G[m], pied)
        q = shapely.get_coordinates(p.minimum_rotated_rectangle)[:4]; u, v = q[1] - q[0], q[2] - q[1]; lu, lv = np.hypot(*u), np.hypot(*v); g = u if lu >= lv else v; r = shapely.Polygon(q).centroid; r0, c0 = round(b.top - y1), round(x0 - b.left)
        with open(D + f"{k}.bin", "wb") as f:
            for a in (S, V): f.write(a.astype("<f4").tobytes())
            for s in ("hiver", "ete"): f.write(np.asarray(soleil[s][r0:r0 + N, c0:c0 + N]).tobytes())
        h = L[i][0]["hauteur"]; R.append({"id": L[i][0]["cleabs"], "x0": x0 - O[0], "z0": O[1] - y1, "x": r.x - x0, "z": y1 - r.y, "long": float(max(lu, lv)), "large": float(min(lu, lv)), "cap": float(np.degrees(np.arctan2(g[0], g[1])) % 180), "haut": max(1, round(h / 3)) * 3, "bdtopo": h, "pied": pied, "emprise": p.area}); print("  %2d %s  %.0f × %.0f m, %.1f m, %.0f m² en (%d, %d)" % (k, R[-1]["id"][-10:], R[-1]["long"], R[-1]["large"], h, p.area, c.x - O[0], c.y - O[1]))
    json.dump(R, open(D + "temoins.json", "w"), indent=1)



def dessus(q):
    """Le fichier (colonne i, rang j). Sans sol mesuré (l'eau), l'altitude la plus proche connue ; 0,5 m et moins au-dessus du sol compte pour le sol."""
    from scipy.ndimage import distance_transform_edt
    i, j = q; w = ((j * 1000 - 8, j * 1000 + 1012), (i * 1000 - 8, i * 1000 + 1012)); A = []
    for n in ("MNS", "MNT"):
        with rasterio.open(f"data/jumeau/ile/{n}_nantes.tif") as f: a = f.read(1, window=w, boundless=True, fill_value=-9999).astype("f4")
        a[~np.isfinite(a) | (a < -50) | (a > 500)] = np.nan; A.append(a)
    S, G = A; vide = np.isnan(G); G = G[tuple(distance_transform_edt(vide, return_distances=False, return_indices=True))] if not vide.all() else np.zeros_like(G); S = np.where(np.isnan(S), G, S)
    m = lambda a, k, f: f(a[:a.shape[0] // k * k, :a.shape[1] // k * k].reshape(a.shape[0] // k, k, -1, k), (1, 3)); c = m(G[4:, 4:], 8, np.mean)[:126, :126]; g = np.round(c * 100).astype("i2")      # moyenne de 4 m centrée sur chaque nœud
    r = np.arange(500) / 4 + .125; k = r.astype(int); t = r - k; Z = g / 100; L = Z[:, k] * (1 - t) + Z[:, k + 1] * t; L = L[k] * (1 - t[:, None]) + L[k + 1] * t[:, None]
    h = np.clip(m(S[8:1008, 8:1008], 2, np.max) - L, 0, 135); h[h <= .5] = 0; o = np.where(h <= 40, np.round(h * 4), 160 + np.round(np.minimum(h - 40, 95))).astype("u1"); e = np.diff(g, axis=1, prepend=0).astype("<i2")
    with open(f"app/site/jumeau/couches/dessus/{i}_{j}.bin", "wb") as f: f.write(gzip.compress(e.tobytes() + o.tobytes(), 9, mtime=0))
    return os.path.getsize(f.name)


if __name__ == "__main__":
    if sys.argv[1:] == ["dessus"]:
        os.makedirs("app/site/jumeau/couches/dessus", exist_ok=True)
        with ProcessPoolExecutor(6) as ex: t = list(ex.map(dessus, [(i, j) for i in range(14) for j in range(16)]))
        print(len(t), "fichiers, %.1f Mo, le plus gros %d ko" % (sum(t) / 1e6, max(t) / 1000))
    else: main()
