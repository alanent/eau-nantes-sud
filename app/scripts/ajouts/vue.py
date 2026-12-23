"""Une image de contrôle d'un chantier d'ajouts, sans navigateur : les triangles dessinés autour d'un point, vus de biais, sur le sol du LiDAR et les emprises des bâtiments.
    .venv/bin/python -I app/scripts/ajouts/vue.py <nom> x y rayon [azimut_degrés=30] [hauteur_degrés=35]
Écrit data/jumeau/objets/ajouts/<nom>_vue.png (à regarder). Les teintes sont celles du fichier, sans ombre portée ; les bâtiments sont de simples boîtes grises à leur hauteur."""
import json, math, subprocess, sys
import numpy as np
sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
nom, cx, cy, R = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]); az = math.radians(float(sys.argv[5]) if len(sys.argv) > 5 else 30); el = math.radians(float(sys.argv[6]) if len(sys.argv) > 6 else 35)
r = subprocess.run(["node", "app/scripts/ajouts/essai.mjs", nom, str(cx), str(cy), str(R)], capture_output=True, text=True); print(r.stdout.strip(), r.stderr.strip()[-600:])
T = np.array(json.load(open(f"data/jumeau/objets/ajouts/{nom}_tri.json")), float).reshape(-1, 12)
z0 = float(np.nanmedian(sol(cx + np.array([0, R / 2, -R / 2, 0, 0]), cy + np.array([0, 0, 0, R / 2, -R / 2]))))
def proj(x, y, z):          # x est, y nord, z altitude -> écran (u, v) et profondeur
    a = (x - cx) * math.cos(az) - (y - cy) * math.sin(az); b = (x - cx) * math.sin(az) + (y - cy) * math.cos(az); return a, (z - z0) * math.cos(el) + b * math.sin(el), b * math.cos(el) - (z - z0) * math.sin(el)
polys, cols, prof = [], [], []
def ajoute(pts, c):
    u, v, d = proj(pts[:, 0], pts[:, 1], pts[:, 2]); polys.append(np.c_[u, v]); cols.append(c); prof.append(d.mean())
import shapely
g = np.linspace(-R, R, 41); S = sol(cx + np.repeat(g, 41), cy + np.tile(g, 41)).reshape(41, 41)      # le sol, en damier clair
for i in range(40):
    for j in range(40):
        if math.hypot(g[i] + R / 40, g[j] + R / 40) > R: continue
        ajoute(np.array([[cx + g[i], cy + g[j], S[i, j]], [cx + g[i + 1], cy + g[j], S[i + 1, j]], [cx + g[i + 1], cy + g[j + 1], S[i + 1, j + 1]], [cx + g[i], cy + g[j + 1], S[i, j + 1]]]), (.80, .80, .76) if (i + j) % 2 else (.78, .78, .74)); prof[-1] += 1e4
A, G = batiments()
for k in A.query(shapely.Point(cx, cy).buffer(R)):
    for p in (G[k].geoms if hasattr(G[k], "geoms") else [G[k]]):
        c = np.array(p.exterior.coords)[:, :2]; m = p.representative_point(); b = float(sol(m.x, m.y)[0]); h = max(3., float(dessus(m.x, m.y)[0]) - b)
        for a, e in zip(c[:-1], c[1:]): ajoute(np.array([[*a, b], [*e, b], [*e, b + h], [*a, b + h]]), (.62, .62, .64))
        ajoute(np.c_[c, np.full(len(c), b + h)], (.70, .70, .72))
for t in T:
    p = np.array([[t[0], -t[2], t[1]], [t[3], -t[5], t[4]], [t[6], -t[8], t[7]]]); n = np.cross(p[1] - p[0], p[2] - p[0]); n = n / (np.linalg.norm(n) or 1); k = .55 + .45 * abs(n @ np.array([.4, .3, .86]))
    ajoute(p, tuple(np.clip(np.array(t[9:12]) ** (1 / 2.2) * k, 0, 1)))
o = np.argsort(prof)[::-1]; fig, ax = plt.subplots(figsize=(11, 8), dpi=110); ax.add_collection(PolyCollection([polys[i] for i in o], facecolors=[cols[i] for i in o], edgecolors="none")); ax.set_xlim(-R, R); ax.set_ylim(-R * .75, R * .9); ax.set_aspect("equal"); ax.axis("off")
ax.set_title(f"{nom} : {len(T)} triangles autour de ({cx:.0f}, {cy:.0f}), rayon {R:.0f} m", fontsize=10); f = f"data/jumeau/objets/ajouts/{nom}_vue.png"; fig.savefig(f, bbox_inches="tight"); print(f)
