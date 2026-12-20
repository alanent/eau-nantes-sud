"""Points d'ancrage des noms de cours d'eau pour la vue 3D (Nantes Sud-Loire) -> data/sud_loire_ancres.json"""
import json, numpy as np
from shapely.geometry import shape, box, Point
from shapely.ops import unary_union, nearest_points
B = box(346000, 6678400, 362000, 6689600).buffer(-500)
NORM = {"L'Erdre/Canal de Nantes à Brest": "L'Erdre"}
named, votes = {}, {}
for src in ["troncons_nommes", "osm_complements"]:
    for f in json.load(open(f"data/ext/{src}.geojson"))["features"]:
        p = f["properties"]; n = NORM.get(p.get("nom"), p.get("nom"))
        if not n or not f["geometry"]: continue
        named.setdefault(n, []).append(shape(f["geometry"]))
        votes.setdefault(n, []).append(p.get("persistance") == "Permanent" if src == "troncons_nommes" else p.get("waterway") in ("river", "canal"))
out = []
for n, gs in named.items():
    if n.startswith("La Loire -"): continue
    u = unary_union(gs).intersection(B)
    if u.is_empty or u.length < 700: continue
    pts = [(352000, 6687000), (357800, 6687700)] if n == "La Loire" else [(u.centroid.x, u.centroid.y)]
    for x, y in pts:
        q = nearest_points(u, Point(x, y))[0]
        out.append(dict(nom=n, x=q.x, y=q.y, perm=bool(np.mean(votes[n]) >= 0.5), len=u.length))
json.dump(out, open("data/sud_loire_ancres.json", "w"), ensure_ascii=False)
print(len(out), sorted(o["nom"] for o in out))
