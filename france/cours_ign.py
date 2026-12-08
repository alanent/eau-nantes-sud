"""Noms et tracés des cours d'eau de France métropolitaine (BD TOPO de l'IGN, importance 1 à 4) -> france/data/cours_ign.json

Deux usages : « graver » le lit des grands cours d'eau dans le relief avant de calculer les écoulements (sans cela, le
Rhin canalisé, perché entre ses digues, part dans la plaine de l'Ill), et écrire leur nom le long de leur tracé sur la carte.
Importance 1 : fleuves ; 2 : grandes rivières ; 3 et 4 : rivières. Le niveau 5 compte 149 000 ruisseaux (93 000 nommés) :
on n'en garde que les nommés de plus de 0,1° de long (environ 10 km), assez longs pour porter leur nom sur l'affiche.
"""
import json, os, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
FILTRES = ["importance IN ('1','2','3','4')", "importance = '5' AND toponyme IS NOT NULL AND geomLength(geometrie) > 0.1"]
BASE = ("https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=BDTOPO_V3:cours_d_eau"
        "&OUTPUTFORMAT=application/json&SRSNAME=EPSG:2154&PROPERTYNAME=toponyme,importance,geometrie&SORTBY=cleabs&CQL_FILTER=")
X0, Y0, X1, Y1 = 96000, 6036000, 1248000, 7128000; N = 100; t0 = time.time()
def page(arg):
    U, k = arg
    for essai in range(6):
        try: return json.load(urllib.request.urlopen(f"{U}&COUNT={N}&STARTINDEX={k}", timeout=180))["features"]
        except Exception as e: print("  page", k, "nouvel essai", type(e).__name__, flush=True); time.sleep(5 * (essai + 1))
    raise SystemExit(f"page {k} impossible")
f = []; n = 0
for F in FILTRES:
    U = BASE + urllib.parse.quote(F); m = int(urllib.request.urlopen(U + "&RESULTTYPE=hits", timeout=120).read().decode().split('numberMatched="')[1].split('"')[0]); n += m
    with ThreadPoolExecutor(4) as ex: f += [x for p in ex.map(page, [(U, k) for k in range(0, m, N)]) for x in p]
    print(f"  {F} : {m} objets, {time.time() - t0:.0f} s", flush=True)
def dedans(g):                      # la métropole seulement (la BD TOPO couvre aussi l'outre-mer)
    c = g["coordinates"]; p = c[0][0] if g["type"] == "MultiLineString" else c[0]
    return X0 < p[0] < X1 and Y0 < p[1] < Y1
f = [x for x in f if x["geometry"] and x["properties"]["toponyme"] and dedans(x["geometry"])]
json.dump({"type": "FeatureCollection", "features": f}, open("france/data/cours_ign.json", "w"))
print(f"ok {len(f)} cours d'eau sur {n}, {time.time() - t0:.0f} s")
