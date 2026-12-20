"""Drainage cartographié dans OpenStreetMap sur l'emprise de l'application : fossés, drains, buses, canalisations
d'eau pluviale ou usée, bassins de rétention, stations d'épuration.

    python app/scripts/download_osm_drainage.py      -> data/osm/drainage.json (brut Overpass) et app/site/osm.json

Données © les contributeurs d'OpenStreetMap, licence ODbL. La couverture dépend des contributeurs : elle est
incomplète, et ne remplace pas le plan du réseau d'assainissement (non publié en open data par Nantes Métropole).
"""
import json, os, time, requests
from pyproj import Transformer
from shapely.geometry import LineString, box
M = json.load(open("app/site/meta.json")); X0, Y0, X1, Y1 = M["view"]; CADRE = box(X0, Y0, X1, Y1)
to84 = Transformer.from_crs(2154, 4326, always_xy=True); to93 = Transformer.from_crs(4326, 2154, always_xy=True)
w, s = to84.transform(X0, Y0); e, n = to84.transform(X1, Y1); BB = f"{s:.5f},{w:.5f},{n:.5f},{e:.5f}"
Q = f"""[out:json][timeout:180];
(
  way["waterway"~"^(ditch|drain)$"]({BB});
  way["tunnel"="culvert"]({BB});
  way["man_made"="pipeline"]["substance"~"water|sewage|drain|rainwater|wastewater"]({BB});
  way["landuse"="basin"]({BB});
  way["man_made"="wastewater_plant"]({BB});
  node["man_made"="wastewater_plant"]({BB});
  way["man_made"="pumping_station"]({BB});
  node["man_made"="pumping_station"]({BB});
);
out tags geom;"""
os.makedirs("data/osm", exist_ok=True)
import sys
if "local" in sys.argv: d = json.load(open("data/osm/drainage.json"))          # retraiter sans retélécharger
else:
    for url in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
        try:
            r = requests.post(url, data={"data": Q}, timeout=240, headers={"User-Agent": "etude-hydrologie-opendata"}); r.raise_for_status(); d = r.json(); break
        except Exception as ex: print("essai suivant", type(ex).__name__, flush=True); time.sleep(10)
    json.dump(d, open("data/osm/drainage.json", "w"))
# classes de lignes : 0 fossé, 1 drain, 2 buse (passage enterré), 3 canalisation ; surfaces : bassins ; points : stations
L, B, P = [], [], []
def xy(g): return [[round(v) for v in to93.transform(p["lon"], p["lat"])] for p in g]
for el in d["elements"]:
    t = el.get("tags", {})
    if el["type"] == "node":
        x, y = to93.transform(el["lon"], el["lat"])
        if not (X0 <= x <= X1 and Y0 <= y <= Y1): continue
        P.append([round(x), round(y), 0 if t.get("man_made") == "wastewater_plant" else 1, t.get("name", "")]); continue
    g = xy(el.get("geometry", []));
    if len(g) < 2: continue
    if t.get("man_made") in ("wastewater_plant", "pumping_station") or t.get("landuse") == "basin":
        if not (X0 <= g[0][0] <= X1 and Y0 <= g[0][1] <= Y1): continue
    if t.get("man_made") in ("wastewater_plant", "pumping_station"):
        P.append([round(sum(p[0] for p in g) / len(g)), round(sum(p[1] for p in g) / len(g)), 0 if t["man_made"] == "wastewater_plant" else 1, t.get("name", "")])
    elif t.get("landuse") == "basin": B.append([c for p in g for c in p])
    else:
        c = 3 if t.get("man_made") == "pipeline" else 2 if t.get("tunnel") == "culvert" else 1 if t.get("waterway") == "drain" else 0
        k = LineString(g).intersection(CADRE)                     # la requête Overpass est un rectangle en longitude-latitude : on recoupe au cadre
        for l in ([k] if k.geom_type == "LineString" else getattr(k, "geoms", [])):
            if l.geom_type == "LineString" and len(l.coords) > 1: L.append([c] + [round(v) for p in l.coords for v in p[:2]])
json.dump({"l": L, "b": B, "p": P}, open("app/site/osm.json", "w"), separators=(",", ":"))
km = [0, 0, 0, 0]
for a in L:
    for i in range(1, len(a) - 2, 2): km[a[0]] += ((a[i + 2] - a[i]) ** 2 + (a[i + 3] - a[i + 1]) ** 2) ** 0.5 / 1000
print("lignes", len(L), "· fossés %.0f km · drains %.0f km · buses %.0f km · canalisations %.0f km" % tuple(km), "· bassins", len(B), "· stations", sum(p[2] == 0 for p in P), "· postes de pompage", sum(p[2] == 1 for p in P), "·", os.path.getsize("app/site/osm.json") // 1024, "Ko")
