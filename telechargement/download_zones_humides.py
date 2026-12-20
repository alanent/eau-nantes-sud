"""Zones humides sur l'emprise de Nantes Métropole : OpenStreetMap (marais, prairies humides, roselières) et occupation du sol 2022
de Nantes Métropole (marais, marécages, tourbières, roselières ; 24 communes, data.nantesmetropole.fr).

    python telechargement/download_zones_humides.py      -> data/nm/zones_humides.geojson (Lambert-93)

Données © les contributeurs d'OpenStreetMap, licence ODbL (natural=wetland). C'est un relevé de contributeurs, pas
l'inventaire réglementaire des zones humides : il montre les grands marais (Goulaine, Grand-Lieu, Erdre, estuaire),
il est incomplet pour les petites zones humides de fond de vallon.
"""
import json, time, requests
from pyproj import Transformer
from shapely.geometry import LineString, Polygon, mapping, box
from shapely.ops import polygonize, unary_union
X0, Y0, X1, Y1 = json.load(open("data/nm/meta.json"))["bbox_l93"]
to84 = Transformer.from_crs(2154, 4326, always_xy=True); to93 = Transformer.from_crs(4326, 2154, always_xy=True)
w, s = to84.transform(X0, Y0); e, n = to84.transform(X1, Y1); BB = f"{s - .01:.5f},{w - .01:.5f},{n + .01:.5f},{e + .01:.5f}"
Q = f'[out:json][timeout:240];(way["natural"="wetland"]({BB});relation["natural"="wetland"]({BB}););out tags geom;'
for url in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
    try:
        r = requests.post(url, data={"data": Q}, timeout=300, headers={"User-Agent": "etude-hydrologie-opendata"}); r.raise_for_status(); d = r.json(); break
    except Exception as ex: print("essai suivant", type(ex).__name__, flush=True); time.sleep(10)
else: d = dict(elements=[]); print("Overpass indisponible : zones OpenStreetMap reprises du fichier existant", flush=True)
xy = lambda g: [to93.transform(p["lon"], p["lat"]) for p in g]
F, CADRE = [], box(X0, Y0, X1, Y1)
def ajoute(g, t):
    g = g.buffer(0).intersection(CADRE)
    if not g.is_empty and g.area > 500: F.append(dict(type="Feature", properties=dict(nature=t.get("wetland", ""), nom=t.get("name", "")), geometry=mapping(g)))
if not d["elements"]: F += [f for f in json.load(open("data/nm/zones_humides.geojson"))["features"] if not f["properties"]["nature"].startswith("ocs")]
for el in d["elements"]:
    t = el.get("tags", {})
    if el["type"] == "way":
        c = xy(el.get("geometry", []))
        if len(c) >= 4: ajoute(Polygon(c), t)
    else:                                       # relation multipolygone : contours extérieurs moins les trous
        ext = [LineString(xy(m["geometry"])) for m in el.get("members", []) if m.get("role") != "inner" and len(m.get("geometry", [])) >= 2]
        inn = [LineString(xy(m["geometry"])) for m in el.get("members", []) if m.get("role") == "inner" and len(m.get("geometry", [])) >= 2]
        if ext:
            g = unary_union(list(polygonize(unary_union(ext))))
            if inn: g = g.difference(unary_union(list(polygonize(unary_union(inn)))))
            ajoute(g, t)
# occupation du sol 2022 de Nantes Métropole (open data, licence ouverte) : marais, marécages, tourbières et roselières des 24 communes
from shapely.geometry import shape
from shapely.ops import transform
N_OSM = len(F)
try:
    r = requests.get("https://data.nantesmetropole.fr/api/explore/v2.1/catalog/datasets/244400404_occupation-sol-2022-niveau-3-nantes-metropole/exports/geojson",
                     params={"where": 'l_niveau like "Marais" or l_niveau like "Roselières"'}, timeout=300, headers={"User-Agent": "etude-hydrologie-opendata"}); r.raise_for_status()
    for f in r.json()["features"]:
        if f["geometry"]: ajoute(transform(to93.transform, shape(f["geometry"])), dict(wetland="ocs " + (f["properties"].get("l_niveau") or "")))
except Exception as ex: print("occupation du sol indisponible", type(ex).__name__, ex, flush=True)
print("OpenStreetMap", N_OSM, "· occupation du sol Nantes Métropole", len(F) - N_OSM, flush=True)
json.dump(dict(type="FeatureCollection", features=F), open("data/nm/zones_humides.geojson", "w"))
import collections
print(len(F), "zones humides,", round(sum(__import__("shapely.geometry", fromlist=["shape"]).shape(f["geometry"]).area for f in F) / 1e6, 1), "km²",
      collections.Counter(f["properties"]["nature"] for f in F).most_common(8))
