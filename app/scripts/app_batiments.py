"""Bâtiments de la vue 3D de l'application : emprises et hauteurs BD TOPO, en binaire compact.

    python app/scripts/app_batiments.py    -> app/site/bati.bin

Format : uint32 nombre de bâtiments, puis pour chacun : uint8 n (sommets), uint8 hauteur (pas de 0,5 m),
n × (uint16 x, uint16 y) en pas de 0,5 m depuis le coin bas gauche de la vue (meta.json, « view »).
Les emprises sont simplifiées à 0,8 m ; les bâtiments de moins de 20 m² sont écartés.
"""
import json, struct, os
from shapely.geometry import shape, box
M = json.load(open("app/site/meta.json")); x0, y0, x1, y1 = M["view"]; V = box(x0, y0, x1, y1)
out = []; n_b = 0
for f in json.load(open("data/ext/batiments.geojson"))["features"]:
    if not f["geometry"]: continue
    g = shape(f["geometry"])
    if not V.contains(g.centroid): continue
    h = f["properties"].get("hauteur") or 4.0
    for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
        p = p.simplify(0.8)
        if p.geom_type != "Polygon" or p.area < 20: continue
        xy = list(p.exterior.coords)[:-1]
        if not 3 <= len(xy) <= 60: continue
        q = [(min(max(round((x - x0) * 2), 0), 65535), min(max(round((y - y0) * 2), 0), 65535)) for x, y, *_ in xy]
        out.append(struct.pack("<BB", len(q), min(max(round(h * 2), 4), 255)) + b"".join(struct.pack("<HH", *c) for c in q)); n_b += 1
open("app/site/bati.bin", "wb").write(struct.pack("<I", n_b) + b"".join(out))
print(n_b, "bâtiments", os.path.getsize("app/site/bati.bin") // 1024, "Ko")
