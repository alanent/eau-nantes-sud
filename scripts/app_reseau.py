"""Couches vectorielles de l'app : axes de ruissellement (talwegs D8 LiDAR 5 m) et cours d'eau BD TOPO
(temporaires / permanents / busés). Coordonnées en pas de 2 m depuis le coin bas-gauche, delta-encodées."""
import json, os, sys
BAT = len(sys.argv) > 1 and sys.argv[1] == "bati"
from shapely.geometry import shape, box
import numpy as np
from PIL import Image
M = json.load(open("app/meta.json")); X0, Y0, X1, Y1 = M["bbox"]; B = box(*M["view"]); Q = 2.0
LO = (np.asarray(Image.open("app/grille_b.png"))[..., 1] & 1) > 0      # lit de la Loire (grille 20 m)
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
T = []
for f in json.load(open("data/app_fin/talwegs_2m_0.1ha" + ("_bati" if BAT else "") + ".geojson"))["features"]:
    if loire(shape(f["geometry"])): continue
    for a in enc(shape(f["geometry"]), 2.5): T.append([round(f["properties"]["km2"], 3)] + a)
S = []
for f in json.load(open("data/ext/troncons_hydro.geojson"))["features"]:
    p = f["properties"]; n = p["nature"]
    if n in ("Lac", "Marais", "Mare") or not f["geometry"] or loire(shape(f["geometry"])): continue
    c = 2 if n == "Conduit buse" else 1 if p["persistance"] == "Intermittent" else 0
    for a in enc(shape(f["geometry"]), 2): S.append([c] + a)
out = "app/reseau_bati.json" if BAT else "app/reseau.json"
json.dump({"q": Q, "t": T} if BAT else {"q": Q, "t": T, "s": S}, open(out, "w"), separators=(",", ":"))
import os; print(len(T), len(S), os.path.getsize(out) // 1024, "Ko")
