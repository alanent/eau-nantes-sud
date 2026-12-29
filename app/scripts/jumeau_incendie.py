"""Le quartier autour de Saint-Donatien pour « Et si… ? » (app/site/jumeau/simulation/incendie.json) : façades voisines, points d'eau, trajet depuis la caserne, vent du 15 juin 2015.
    .venv/bin/python -I app/scripts/jumeau_incendie.py
Bâtiments : BD TOPO (IGN). Points d'eau : OpenStreetMap, déjà lus par ajouts/rue.py. Le trajet est ajouté par : node tests/simulation/incendie.mjs trajet."""
import glob, json, math, pathlib
from shapely.affinity import translate
from shapely.geometry import Point, shape
from shapely.ops import unary_union
R = pathlib.Path(__file__).resolve().parents[2]; J = R / "app/site/jumeau"; S = J / "simulation/incendie.json"; LUI = {"303969722", "303969723", "303969724"}; B = {}
for f in sorted(glob.glob(str(R / "data/jumeau/ile/*_emprises.geojson"))):
    for t in json.load(open(f))["features"]:
        g = shape(t["geometry"]); g = translate(g, -354500, -6688350) if g.bounds[0] > 1e5 else g
        if g.distance(Point(1992, 2527)) < 220 and g.area > 25: B.setdefault(t["properties"]["cleabs"][-9:], (g, t["properties"]))
lui = unary_union([B[k][0] for k in LUI]); V = []
for k, (g, p) in B.items():
    if k in LUI or g.distance(lui) > 150 or p.get("sol") is None or not p.get("h"): continue
    for a in (g.geoms if g.geom_type == "MultiPolygon" else [g]): V.append(dict(d=round(a.distance(lui), 1), z=round(p["sol"], 1), h=round(p["h"], 1), p=[[round(x, 1), round(y, 1)] for x, y, *_ in a.simplify(.5).exterior.coords[:-1]]))
V.sort(key=lambda v: v["d"]); G = json.load(open(J / "couches/ajouts/rue.json"))["g"]
eau = [dict(x=q[0], y=q[1], d=round(Point(q[:2]).distance(lui), 1), quoi=n) for n in ("borne", "bouche") for q in G[n] if Point(q[:2]).distance(lui) < 250]; eau.sort(key=lambda e: e["d"])
vent = [["9:30", None, 3], ["10:00", 40, 4], ["10:30", 40, 4], ["11:00", 40, 4], ["11:30", 20, 3], ["12:00", 20, 4], ["12:30", 40, 3], ["13:00", 30, 4], ["13:30", 20, 5], ["14:00", 10, 4], ["14:30", 10, 5], ["15:00", 20, 3], ["15:30", 360, 5]]
S.write_text(json.dumps(dict(source="Bâtiments : BD TOPO (IGN), Licence Ouverte 2.0. Points d'eau : © les contributeurs d'OpenStreetMap, ODbL. Vent : bulletins de l'aéroport de Nantes du 15 juin 2015 (archive Iowa State University), degrés et nœuds. Mètres, x vers l'est et y vers le nord, origine Lambert 93 (354500, 6688350).", voisins=V, eau=eau, vent=vent), ensure_ascii=False, separators=(",", ":")))
print(len(V), "voisins,", len(eau), "points d'eau ; à moins de 100 m :", [(e["quoi"], e["d"]) for e in eau if e["d"] < 100], S.stat().st_size, "octets")
