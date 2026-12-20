"""Les cours d'eau nommés d'OpenStreetMap sur l'emprise de Nantes Métropole, qui contient les cadres de cartes/lieux/zone.py :

    python telechargement/osm_cours_d_eau.py      ->  data/france/osm/waterways_nm.json (réponse brute d'Overpass)

La BD TOPO ne nomme pas tout : de petits ruisseaux, souvent temporaires (le Ruisseau du Jaunais, la Jaunaie, l'Hocmard…),
ou les bras de la Loire à Nantes (Bras de la Madeleine, Bras de Pirmil) ne sont nommés que dans OpenStreetMap.
Données © les contributeurs d'OpenStreetMap, licence ODbL.
"""
import os, sys, time
import requests
from pyproj import Transformer
XA, YA, XB, YB = 328000, 6676200, 371200, 6705000                 # data/nm, en Lambert-93
t = Transformer.from_crs(2154, 4326, always_xy=True)
pts = [t.transform(x, y) for x in (XA, XB) for y in (YA, YB)]
s, w, n, e = min(p[1] for p in pts), min(p[0] for p in pts), max(p[1] for p in pts), max(p[0] for p in pts)
BB = f"{s:.4f},{w:.4f},{n:.4f},{e:.4f}"
Q = f'[out:json][timeout:180];(way["waterway"]["name"]({BB});relation["type"="waterway"]["name"]({BB}););out tags geom;'
os.makedirs("data/france/osm", exist_ok=True)
for url in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter") * 3:
    try:
        r = requests.post(url, data={"data": Q}, timeout=240, headers={"User-Agent": "carte-hydro/0.1"}); r.raise_for_status()
        k = len(r.json()["elements"]); open("data/france/osm/waterways_nm.json", "w").write(r.text); print(f"{k} cours d'eau nommés d'OSM"); sys.exit(0)
    except Exception as ex:
        print("nouvel essai :", url, str(ex)[:80]); time.sleep(5)
sys.exit("Overpass ne répond pas")
