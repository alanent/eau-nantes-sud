"""Les positions du mobilier de rue autour de la maquette, dans data/jumeau/brut/mobilier/ : Nantes Métropole (Licence Ouverte) et OpenStreetMap (ODbL, osm.json, à garder à part).
    .venv/bin/python -I telechargement/mobilier.py        ce qui manque ; effacer un fichier pour le mettre à jour
    .venv/bin/python -I telechargement/mobilier.py jardins       jardins familiaux, cimetières, vergers et vignes de la métropole
    .venv/bin/python -I telechargement/mobilier.py complete <carrés>     ajoute à tous les relevés ce qui touche ces carrés, quand la maquette s'agrandit"""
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

# Ce qui reste à dessiner, téléchargé en une fois pour les chantiers de app/scripts/ajouts/ : osm_ajouts.json (nœuds et tracés). Une clé seule (« seamark:type ») prend toutes ses valeurs.
AJOUTS = ["emergency=fire_hydrant", "emergency=life_ring", "emergency=defibrillator", "emergency=phone", "amenity=toilets", "amenity=clock", "amenity=charging_station", "amenity=telephone", "amenity=vending_machine", "amenity=public_bookcase", "amenity=give_box", "amenity=parcel_locker", "amenity=bicycle_repair_station", "amenity=motorcycle_parking", "amenity=taxi", "amenity=bbq", "amenity=lounger", "amenity=dog_toilet", "amenity=waste_disposal", "amenity=bicycle_parking", "amenity=parking_entrance", "amenity=car_sharing", "amenity=ferry_terminal",
          "barrier=gate", "barrier=lift_gate", "barrier=cycle_barrier", "barrier=block", "barrier=chain", "barrier=swing_gate", "barrier=height_restrictor", "barrier=planter", "barrier=guard_rail", "barrier=kerb", "man_made=street_cabinet", "man_made=surveillance", "man_made=planter", "man_made=monitoring_station", "man_made=cross", "man_made=groyne", "man_made=insect_hotel", "man_made=beehive", "man_made=gantry", "man_made=pole", "man_made=utility_pole",
          "tourism=information", "tourism=picnic_site", "highway=stop", "highway=give_way", "highway=speed_camera", "highway=street_lamp", "highway=cycleway", "highway=busway", "traffic_calming", "traffic_sign", "cycleway=lane", "cycleway:right=lane", "cycleway:left=lane", "cycleway:both=lane", "busway=lane", "bus:lanes", "amenity=parking_space", "parking:lane:both", "parking:both",
          "leisure=fitness_station", "leisure=dog_park", "leisure=bandstand", "leisure=firepit", "leisure=marina", "leisure=fishing", "leisure=bird_hide", "playground", "sport=skateboard", "sport=boules", "sport=table_tennis", "sport=climbing", "landuse=allotments", "landuse=orchard", "landuse=vineyard", "landuse=plant_nursery", "natural=shrub", "natural=tree_row", "natural=scrub", "natural=rock", "garden:type", "historic=wayside_cross", "historic=wayside_shrine", "historic=boundary_stone", "historic=cannon", "historic=anchor", "historic=aircraft", "historic=locomotive", "historic=milestone", "cemetery=sector", "cemetery=grave",
          "seamark:type", "mooring", "waterway=dock", "waterway=boatyard", "waterway=weir", "waterway=lock_gate", "waterway=fuel", "railway=signal", "railway=buffer_stop", "railway=switch", "railway=level_crossing", "railway=crossing", "railway=tram_stop", "railway=tram", "railway=milestone", "power=catenary_mast", "power=pole", "power=tower", "power=substation", "power=transformer", "power=generator"]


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

SOLS = ["highway", "area:highway", "barrier=kerb", "barrier=retaining_wall", "place"]      # rues, places et leur revêtement, pour cartes/jumeau/revetement.py : osm_sols.json


def osm(tags=OSM, quoi="nwr", vide=False):
    q = f"[out:json][timeout:80][bbox:{S:.5f},{O:.5f},{N:.5f},{E:.5f}];(" + "".join(quoi + ("[%s=%s];" % tuple(json.dumps(v) for v in k.split("=")) if "=" in k else "[%s];" % json.dumps(k)) for k in tags) + ");out geom;"
    for h in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
        try: j = lit(h, urllib.parse.urlencode({"data": q}).encode()); assert j["elements"] or vide and "remark" not in j; return j
        except (RuntimeError, AssertionError) as e: print(h, e)
    raise RuntimeError("OpenStreetMap ne répond pas")



def autour(noms):                                                  # la boîte de ces carrés, 60 m autour : toute la ville d'un coup est trop lourde pour Overpass
    global S, O, N, E
    c = [CADRES[n] for n in noms]; b = [min(q[0] for q in c) - 60, min(q[1] for q in c) - 60, max(q[2] for q in c) + 60, max(q[3] for q in c) + 60]; p = [T.transform(x, y) for x in b[::2] for y in b[1::2]]; O, E, S, N = min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p)


def rallonge(L):                                                   # {relevé: étiquettes} : une seule demande par sorte d'objets, chaque objet rangé ensuite dans les relevés qui le concernent
    for quoi, R in L.items():
        E = osm(sorted({k for q in R.values() for k in q}), quoi, vide=True)["elements"]
        for nom, tags in R.items():
            f = D + nom + ".json"; j = json.load(open(f)) if os.path.exists(f) else {"elements": []}; d = {(e["type"], e["id"]): e for e in j["elements"]}; n = len(d); va = lambda e: any(e.get("tags", {}).get(k.split("=")[0]) == k.split("=")[1] if "=" in k else k in e.get("tags", {}) for k in tags)
            d.update({(e["type"], e["id"]): e for e in E if va(e)}); j["elements"] = list(d.values()); json.dump(j, open(f + ".tmp", "w"), ensure_ascii=False); os.replace(f + ".tmp", f); print(f"{nom}.json : {len(d)} objets, dont {len(d) - n} nouveaux, {os.path.getsize(f) / 1e6:.1f} Mo", flush=True)


def rallonge_nm(nom, cle):                                         # la même chose pour les relevés de Nantes Métropole : un objet identique n'entre qu'une fois
    f = D + nom + ".geojson"; j = json.load(open(f)); c = lambda q: json.dumps([q["geometry"], q["properties"]], sort_keys=True); d = {c(q): q for q in j["features"]}; n = len(d); d.update({c(q): q for q in nm(cle)["features"]}); j["features"] = list(d.values())
    json.dump(j, open(f + ".tmp", "w"), ensure_ascii=False); os.replace(f + ".tmp", f); return f"{nom}.geojson : {len(d)} objets, dont {len(d) - n} nouveaux"


JARDINS = ["landuse=allotments", "landuse=cemetery", "amenity=grave_yard", "landuse=vineyard", "landuse=orchard", "landuse=plant_nursery"]      # cultivé ou planté de tombes : les allées y passent, mais le sol n'est pas de la rue ; toute la métropole d'un coup


def jardins():                                                     # jardins : osm_jardins.json, pour cartes/jumeau/revetement.py
    global S, O, N, E
    p = [T.transform(x, y) for x in (334000, 371500) for y in (6676000, 6705500)]; O, E, S, N = min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p); print(garde("osm_jardins.json", lambda: osm(JARDINS, "wr")))


def sols(noms): autour(noms); rallonge({"wr": {"osm_sols": SOLS}})


def complete(noms):                                                # complete <carrés> : tous les relevés pour des carrés ajoutés à la maquette, par blocs de 4 km : une grande commune d'un coup dépasse ce qu'Overpass accepte
    blocs = {}; [blocs.setdefault((CADRES[n][0] // 4000, CADRES[n][1] // 4000), []).append(n) for n in noms]; rate = 0
    for l in blocs.values(): rate += bloc(l)
    if rate: raise SystemExit(f"{rate} relevés manquent : relancer")


def bloc(noms):
    autour(noms); rate = 0; fait = json.load(open(D + "complete.json")) if os.path.exists(D + "complete.json") else {}      # {relevé: carrés déjà obtenus} : relancer ne redemande que ce qui manque
    for i, f in enumerate([lambda n=n, k=k: print(rallonge_nm(n, k), flush=True) for n, k in NM.items()] + [lambda: rallonge({"nwr": {"osm": OSM, "osm_vie": VIE, "osm_lieux": LIEUX, "osm_plat": PLAT, "osm_clos": CLOS, "osm_haut": HAUT}}), lambda: rallonge({"nw": {"osm_parcs": PARCS}}), lambda: rallonge({"wr": {"osm_sols": SOLS}})]):
        cle = [*NM, "osm", "osm_parcs", "osm_sols"][i]
        if set(noms) <= set(fait.get(cle, [])): continue
        try: f(); fait[cle] = sorted({*fait.get(cle, []), *noms}); json.dump(fait, open(D + "complete.json.tmp", "w")); os.replace(D + "complete.json.tmp", D + "complete.json")
        except Exception as e: rate += 1; print("ÉCHEC", repr(e), flush=True)
    return rate


if __name__ == "__main__":
    os.makedirs(D, exist_ok=True)
    if "ajouts" in sys.argv: print(garde("osm_ajouts.json", lambda: osm(AJOUTS, "nw"))); sys.exit()
    if "jardins" in sys.argv: jardins(); sys.exit()
    if "sols" in sys.argv: sols(sys.argv[2:]); sys.exit()
    if "complete" in sys.argv: complete(sys.argv[2:]); sys.exit()
    with cf.ThreadPoolExecutor(4) as x:
        for r in [x.submit(garde, n + ".geojson", lambda k=k: nm(k)) for n, k in NM.items()] + [x.submit(garde, "osm.json", osm), x.submit(garde, "osm_vie.json", lambda: osm(VIE)), x.submit(garde, "osm_lieux.json", lambda: osm(LIEUX)), x.submit(garde, "osm_plat.json", lambda: osm(PLAT)), x.submit(garde, "osm_clos.json", lambda: osm(CLOS)), x.submit(garde, "osm_haut.json", lambda: osm(HAUT)), x.submit(garde, "osm_parcs.json", lambda: osm(PARCS, "nw"))]:
            try: print(r.result(), flush=True)
            except Exception as e: print("ÉCHEC", repr(e))
