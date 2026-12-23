"""Les positions du mobilier de rue autour de la maquette, dans data/jumeau/brut/mobilier/ : Nantes Métropole (Licence Ouverte) et OpenStreetMap (ODbL, osm.json, à garder à part).
    .venv/bin/python -I telechargement/mobilier.py        ce qui manque ; effacer un fichier pour le mettre à jour"""
import concurrent.futures as cf, json, os, sys, time, urllib.parse, urllib.request
from pyproj import Transformer
sys.path.insert(0, "cartes/jumeau"); from preparer import CADRES
D = "data/jumeau/brut/mobilier/"; PLAFOND = 12e6                   # par fichier ; 40 Mo en tout
B = [min(c[k] for c in CADRES.values()) - 150 if k < 2 else max(c[k] for c in CADRES.values()) + 150 for k in range(4)]
T = Transformer.from_crs(2154, 4326, always_xy=True); P = [T.transform(x, y) for x in B[::2] for y in B[1::2]]; O, E = min(p[0] for p in P), max(p[0] for p in P); S, N = min(p[1] for p in P), max(p[1] for p in P)
NM = {"traversees": "traversees-pietones-nantes-metropole", "stationnement": "stationnement-nantes-emplacements", "arceaux": "appuis-velos-nantes-metropole", "abris_velos": "abris-velos-nantes-metropole", "toilettes": "toilettes-publiques-nantes-metropole"}
OSM = ["amenity=bench", "amenity=waste_basket", "barrier=bollard", "amenity=shelter", "highway=bus_stop", "amenity=drinking_water", "amenity=fountain", "leisure=playground", "leisure=picnic_table", "highway=traffic_signals", "amenity=post_box", "amenity=recycling", "amenity=bicycle_rental", "advertising=column", "advertising=billboard", "man_made=planter", "tourism=artwork", "historic=memorial"]
HAUT = ["man_made=chimney", "man_made=crane", "man_made=water_tower", "man_made=mast", "man_made=tower", "man_made=bollard", "man_made=mooring"]      # ce qui dépasse des toits et le mobilier des quais : osm_haut.json
PARCS = ["natural=water", "highway=steps", "landuse=flowerbed", "leisure=garden", "leisure=park", "amenity=parking"]      # bassins, escaliers, massifs, jardins, parkings (nœuds et tracés, sans les relations : la Loire entière n'a rien à faire ici) : osm_parcs.json


def lit(u, d=None):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, data=d, headers={"User-Agent": "python"}), timeout=90) as r: b = r.read(int(PLAFOND) + 1)
            assert len(b) <= PLAFOND, "trop gros"; return json.loads(b)
        except (OSError, ValueError) as e: err = e; time.sleep(4 * (k + 1))
    raise RuntimeError(str(err))


def garde(n, f):
    if os.path.exists(D + n): return n + " : déjà là"
    j = f(); json.dump(j, open(D + n + ".tmp", "w"), ensure_ascii=False); os.replace(D + n + ".tmp", D + n); return f"{n} : {len(j.get('features') or j.get('elements'))} objets, {os.path.getsize(D + n) / 1e6:.1f} Mo"


def nm(k):
    b = "https://data.nantesmetropole.fr/api/explore/v2.1/catalog/datasets/244400404_" + k; t = {f["type"]: f["name"] for f in lit(b)["fields"]}; g = t.get("geo_point_2d") or t["geo_shape"]
    return lit(b + "/exports/geojson?where=" + urllib.parse.quote(f"in_bbox({g}, {S:.5f}, {O:.5f}, {N:.5f}, {E:.5f})"))


LIEUX = ["historic=monument", "tourism=attraction", "tourism=viewpoint", "man_made=obelisk", "waterway=waterfall", "historic=ship", "historic=city_gate", "amenity=townhall", "amenity=marketplace"]      # lieux connus que les œuvres d'art ne couvrent pas : osm_lieux.json
VIE = ["outdoor_seating=yes", "leisure=outdoor_seating", "railway=platform", "attraction=carousel", "shop=kiosk", "man_made=flagpole"]      # terrasses, quais de tram, manèges, kiosques : osm_vie.json
PLAT = ["leisure=pitch", "leisure=track", "leisure=stadium", "leisure=bleachers", "leisure=swimming_pool", "leisure=slipway", "man_made=pier", "leisure=skatepark"]      # ce qui n'est qu'une surface plane dans la maquette : terrains, pistes, bassins, pontons, cales : osm_plat.json
CLOS = ["barrier=wall", "barrier=fence", "barrier=hedge", "barrier=retaining_wall", "barrier=city_wall"]      # murs, grilles, clôtures et haies : ce qui borde les jardins, les cimetières et les cours : osm_clos.json


def osm(tags=OSM, quoi="nwr"):
    q = f"[out:json][timeout:80][bbox:{S:.5f},{O:.5f},{N:.5f},{E:.5f}];(" + "".join(quoi + "[%s=%s];" % tuple(json.dumps(v) for v in k.split("=")) for k in tags) + ");out geom;"
    for h in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
        try: j = lit(h, urllib.parse.urlencode({"data": q}).encode()); assert j["elements"]; return j
        except (RuntimeError, AssertionError) as e: print(h, e)
    raise RuntimeError("OpenStreetMap ne répond pas")


if __name__ == "__main__":
    os.makedirs(D, exist_ok=True)
    with cf.ThreadPoolExecutor(4) as x:
        for r in [x.submit(garde, n + ".geojson", lambda k=k: nm(k)) for n, k in NM.items()] + [x.submit(garde, "osm.json", osm), x.submit(garde, "osm_vie.json", lambda: osm(VIE)), x.submit(garde, "osm_lieux.json", lambda: osm(LIEUX)), x.submit(garde, "osm_plat.json", lambda: osm(PLAT)), x.submit(garde, "osm_clos.json", lambda: osm(CLOS)), x.submit(garde, "osm_haut.json", lambda: osm(HAUT)), x.submit(garde, "osm_parcs.json", lambda: osm(PARCS, "nw"))]:
            try: print(r.result(), flush=True)
            except Exception as e: print("ÉCHEC", repr(e))
