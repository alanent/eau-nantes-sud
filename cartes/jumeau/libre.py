"""Revoit la part « à l'air libre » des façades d'un carré : .venv/bin/python -I cartes/jumeau/libre.py v32 v33
toits.py la mesure à 1,2 m devant le mur, sur le relief de surface du LiDAR. Là où l'emprise de la BD TOPO est en retrait du vrai bâtiment (île Feydeau,
parcelles en lanière du centre), le relief y montre encore le toit : la façade sur rue passait pour un mur caché et restait nue.
Ici le mur est aussi regardé à 2,5 m, 4 m et 6 m, à condition qu'aucune autre emprise ne se trouve entre lui et le point : un mur mitoyen reste caché.
Écrit facades.json (l'ancienne valeur reste dans « libre0 ») et met à jour la signature du dossier des façades, pour que les photos déjà choisies et relues
soient gardées : les murs dégagés sont dessinés ou composés à partir de photos déjà relues, aucune nouvelle photo n'entre. Puis : facades_ile.py (habille, atlas), assembler.py."""
import hashlib, json, os, sys
import numpy as np, rasterio, shapely
from shapely.strtree import STRtree
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D

for nom in sys.argv[1:]:
    c = CADRES[nom]; O = np.array([(c[0] + c[2]) / 2, (c[1] + c[3]) / 2]); p = f"{D}{nom}/facades.json"; F = json.load(open(p)); B = json.load(open(f"{D}{nom}/batiments.json"))
    with rasterio.open(D + "MNS_nantes.tif") as d: w = rasterio.windows.from_bounds(c[0] - 20, c[1] - 20, c[2] + 20, c[3] + 20, d.transform); M = d.read(1, window=w, boundless=True, fill_value=-99); T = d.window_transform(w)
    lit = lambda x, y: M[np.clip(((y - T.f) / T.e).astype(int), 0, M.shape[0] - 1), np.clip(((x - T.c) / T.a).astype(int), 0, M.shape[1] - 1)]
    G = [(q["cleabs"], g) for q, g in ((q, shapely.make_valid(shapely.Polygon(np.array(g[0])[:, :2]))) for q, g in json.load(open(D + "batiments_nantes.json"))) if g.intersects(shapely.box(*c).buffer(30))]; TG = STRtree([g.buffer(-.3) for _, g in G]); ids = [k for k, _ in G]; n0 = n1 = 0
    for f in F:
        v0 = f.get("libre0", f["libre"]); a, b = np.array(f["a"]) + O, np.array(f["b"]) + O; L = np.hypot(*(b - a)); H = f["z1"] - f["z0"]; v = v0
        if L >= .5 and H >= .5 and v0 < .98:
            u = (b - a) / L; n = np.array([u[1], -u[0]]); s = np.linspace(0, 1, max(3, int(L / 2))); moi = B[f["bat"]]["id"]
            for dd in (2.5, 4., 6.):
                pt = a[None] + (b - a)[None] * s[:, None] + n * dd; fr = np.clip((f["z1"] - np.maximum(lit(pt[:, 0], pt[:, 1]), f["z0"])) / max(H, .1), 0, 1)
                ok = np.array([not any(ids[k] != moi for k in TG.query(shapely.LineString([q - n * (dd - .4), q]), "intersects")) for q in pt]); v = max(v, float((fr * ok).mean()))
        n0 += v0 > .3 and f["aire"] > 8; n1 += v > .3 and f["aire"] > 8; f["libre0"] = v0; f["libre"] = round(v, 2)
    json.dump(F, open(p + ".tmp", "w")); os.replace(p + ".tmp", p); W = f"{D}{nom}_facades/"
    if os.path.exists(W + "signature.txt"): open(W + "signature.txt", "w").write(hashlib.md5(open(p, "rb").read()).hexdigest())
    for e in ("habille", "atlas"):
        if os.path.exists(W + e + ".fait"): os.remove(W + e + ".fait")
    print(nom, ":", len(F), "murs · visibles :", int(n0), "→", int(n1), flush=True)
