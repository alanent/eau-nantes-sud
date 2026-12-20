"""Couches vectorielles de l'app : axes de ruissellement (talwegs D8 LiDAR 5 m) et cours d'eau BD TOPO
(temporaires / permanents / busés). Coordonnées en pas de 2 m depuis le coin bas-gauche, delta-encodées."""
import json, os, sys
BAT = len(sys.argv) > 1 and sys.argv[1] == "bati"
from shapely.geometry import shape, box
import numpy as np
from PIL import Image
M = json.load(open("app/site/meta.json")); X0, Y0, X1, Y1 = M["bbox"]; B = box(*M["view"]); Q = 2.0
LO = (np.asarray(Image.open("app/site/grille_b.png"))[..., 1] & 1) > 0      # lit de la Loire (grille 20 m)
def loire(g):
    pts = [c for l in ([g] if g.geom_type == "LineString" else g.geoms) for c in l.coords]
    i = [min(max(int((Y1 - c[1]) / M["dx"]), 0), M["H"] - 1) for c in pts]; j = [min(max(int((c[0] - X0) / M["dx"]), 0), M["W"] - 1) for c in pts]
    return LO[i, j].mean() > 0.3
def enc(g, tol):
    g = g.intersection(B).simplify(tol)
    out = []
    for l in ([g] if g.geom_type == "LineString" else getattr(g, "geoms", [])):
        if l.geom_type != "LineString" or l.length < 8: continue
        px = px0 = py0 = None; a = []
        for x, y, *_ in l.coords:
            qx, qy = round((x - X0) / Q), round((y - Y0) / Q)
            if px0 is None: a += [qx, qy]
            elif (qx, qy) != (px0, py0): a += [qx - px0, qy - py0]
            px0, py0 = qx, qy
        if len(a) >= 4: out.append(a)
    return out
T = []; E = []                                   # E : surface pondérée par l'occupation du sol (km²), même ordre que T
for f in json.load(open("data/app_fin/talwegs_2m_0.1ha" + ("_bati" if BAT else "") + ".geojson"))["features"]:
    if loire(shape(f["geometry"])): continue
    for a in enc(shape(f["geometry"]), 2.5):
        T.append([round(f["properties"]["km2"], 3)] + a); E.append(round(f["properties"].get("eff", f["properties"]["km2"]), 4))
S = []
for f in json.load(open("data/ext/troncons_hydro.geojson"))["features"]:
    p = f["properties"]; n = p["nature"]
    if n in ("Lac", "Marais", "Mare") or not f["geometry"] or loire(shape(f["geometry"])): continue
    c = 2 if n == "Conduit buse" else 1 if p["persistance"] == "Intermittent" else 0
    for a in enc(shape(f["geometry"]), 2): S.append([c] + a)
out = "app/site/reseau_bati.json" if BAT else "app/site/reseau.json"
json.dump({"q": Q, "t": T, "e": E} if BAT else {"q": Q, "t": T, "e": E, "s": S}, open(out, "w"), separators=(",", ":"))
if not BAT and os.path.exists("data/cosia/ext_classes_2m.npy"):      # couche « occupation du sol » : 7 classes au pas de 4 m sur la vue
    EX = json.load(open("data/ext/meta.json"))["bbox_l93"]; vx0, vy0, vx1, vy1 = M["view"]
    cl = np.load("data/cosia/ext_classes_2m.npy", mmap_mode="r")
    cl = np.asarray(cl[int((EX[3] - vy1) / 2):int((EX[3] - vy0) / 2), int((vx0 - EX[0]) / 2):int((vx1 - EX[0]) / 2)])
    h, w = cl.shape[0] // 2, cl.shape[1] // 2; b4 = cl[:h * 2, :w * 2].reshape(h, 2, w, 2).transpose(0, 2, 1, 3).reshape(h, w, 4)
    maj = np.zeros((h, w), "u1"); best = np.zeros((h, w), "u1")
    for k in range(7):                       # classe majoritaire du bloc 2 × 2
        n = (b4 == k).sum(-1).astype("u1"); maj[n > best] = k; best = np.maximum(best, n)
    Image.fromarray(maj * 36, "L").save("app/site/sol.png", optimize=True)
    print("sol.png", maj.shape, os.path.getsize("app/site/sol.png") // 1024, "Ko")
import os; print(len(T), len(S), os.path.getsize(out) // 1024, "Ko")
