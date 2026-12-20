"""Rues nommées d'OpenStreetMap posées sur la grille de l'application (cases de 30 m), pour lister les rues
des quartiers bâtis touchés et ouvrir Street View au bon endroit.

    .venv/bin/python app/scripts/app_rues.py          -> data/osm/rues.json (brut Overpass) et app/site/rues.json
    .venv/bin/python app/scripts/app_rues.py local    (retraiter sans retélécharger)

app/site/rues.json : {"c": [communes], "n": [[nom, commune], …], "k": [Δcase, rue, Δcase, rue, …]}
  les couples (case, rue) sont triés par case, la case codée en écart avec la précédente ; case = ligne × W + colonne,
  ligne 0 au nord, comme la grille de l'application.
Données © les contributeurs d'OpenStreetMap, licence ODbL.
"""
import json, os, sys, time, requests
import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon, MultiPolygon
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree

M = json.load(open("app/site/meta.json")); X0, Y0, X1, Y1 = M["bbox"]; W, H, DX = M["W"], M["H"], M["dx"]
to84 = Transformer.from_crs(2154, 4326, always_xy=True); to93 = Transformer.from_crs(4326, 2154, always_xy=True)
w, s = to84.transform(X0, Y0); e, n = to84.transform(X1, Y1); BB = f"{s:.5f},{w:.5f},{n:.5f},{e:.5f}"
TYPES = "primary|secondary|tertiary|unclassified|residential|living_street|pedestrian|service|track|road|primary_link|secondary_link|tertiary_link|trunk"
Q = f"""[out:json][timeout:240];
(
  way["highway"~"^({TYPES})$"]["name"]({BB});
  relation["boundary"="administrative"]["admin_level"="8"]({BB});
);
out body geom;"""
os.makedirs("data/osm", exist_ok=True)
if "local" in sys.argv: d = json.load(open("data/osm/rues.json"))
else:
    d, pause = None, 10      # serveurs souvent saturés : on alterne, en doublant l'attente
    for essai in range(8):
        url = ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter")[essai % 3]
        try:
            r = requests.post(url, data={"data": Q}, timeout=300, headers={"User-Agent": "etude-hydrologie-opendata"}); r.raise_for_status(); d = r.json(); break
        except Exception as ex: print("essai suivant", url, type(ex).__name__, flush=True); time.sleep(pause); pause = min(pause * 2, 120)
    if d is None: sys.exit("Overpass indisponible, réessayer plus tard")
    json.dump(d, open("data/osm/rues.json", "w"))

def xy(g): return [to93.transform(p["lon"], p["lat"]) for p in g]
# communes : anneaux extérieurs des relations, recollés
COM, CP = [], []
for el in d["elements"]:
    if el["type"] != "relation": continue
    segs = [LineString(xy(m["geometry"])) for m in el.get("members", []) if m.get("role") == "outer" and m.get("geometry") and len(m["geometry"]) > 1]
    pg = unary_union(list(polygonize(unary_union(segs))))
    if pg.is_empty: continue
    COM.append(el["tags"].get("name", "")); CP.append(pg)
tree = STRtree(CP)
def commune(x, y):
    p = Point(x, y)
    for i in tree.query(p):
        if CP[i].contains(p): return int(i)
    return -1

# rues : un nom par commune ; cases touchées en échantillonnant la ligne tous les 5 m
noms, pairs = {}, set()
for el in d["elements"]:
    if el["type"] != "way": continue
    g = xy(el.get("geometry", []))
    if len(g) < 2: continue
    ln = LineString(g); mx, my = ln.interpolate(0.5, normalized=True).coords[0]
    if not (X0 <= mx <= X1 and Y0 <= my <= Y1): continue
    key = (el["tags"]["name"].strip(), commune(mx, my))
    sid = noms.setdefault(key, len(noms))
    for t in np.arange(0, ln.length + 5, 5.0):
        px, py = ln.interpolate(min(t, ln.length)).coords[0]
        c, r = int((px - X0) // DX), int((Y1 - py) // DX)
        if 0 <= c < W and 0 <= r < H: pairs.add((r * W + c, sid))

# un même nom dans deux communes reste deux rues ; on renumérote par ordre alphabétique
ordre = sorted(noms, key=lambda k: (k[0].lower(), k[1])); new = {noms[k]: i for i, k in enumerate(ordre)}
N = [[k[0], k[1]] for k in ordre]
K, prev = [], 0
for cell, sid in sorted((c, new[s]) for c, s in pairs): K += [cell - prev, sid]; prev = cell
json.dump({"c": COM, "n": N, "k": K}, open("app/site/rues.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(COM), "communes ·", len(N), "rues ·", len(pairs), "couples case-rue ·", os.path.getsize("app/site/rues.json") // 1024, "Ko")
