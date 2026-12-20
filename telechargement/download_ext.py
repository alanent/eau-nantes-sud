"""Zone étendue (bassins versants complets autour de Rezé) : MNT LiDAR HD, hydro et bâti BD TOPO, noms OSM."""
import json, sys
sys.path.insert(0, "telechargement")
import numpy as np, requests
import download as D
D.X0, D.Y0, D.X1, D.Y1 = 346000, 6677000, 362000, 6691000
OUT = "data/ext"
json.dump({"bbox_l93": [D.X0, D.Y0, D.X1, D.Y1]}, open(f"{OUT}/meta.json", "w"))
what = sys.argv[1:] or ["mnt", "wfs", "osm"]
if "mnt" in what:
    m = D.tiled("IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", 2.0, 2000, D.bil)
    np.save(f"{OUT}/mnt_2m.npy", m.astype("f4")); print("MNT", m.shape, m.min(), m.max())
if "wfs" in what:
    D.wfs("BDTOPO_V3:troncon_hydrographique", f"{OUT}/troncons_hydro.geojson")
    D.wfs("BDTOPO_V3:surface_hydrographique", f"{OUT}/surfaces_hydro.geojson")
    D.wfs("BDTOPO_V3:batiment", f"{OUT}/batiments.geojson")
if "osm" in what:
    q = '[out:json][timeout:120];(way["waterway"]["name"](47.10,-1.70,47.245,-1.44););out geom tags;'
    r = requests.post("https://overpass.kumi.systems/api/interpreter", data={"data": q}, timeout=180, headers={"User-Agent": "hydro-demo/0.1"})
    open(f"{OUT}/osm_waterways.json", "w").write(r.text); print("OSM", len(r.json()["elements"]))
if "ortho" in what:
    from PIL import Image
    o = D.tiled("ORTHOIMAGERY.ORTHOPHOTOS", "image/jpeg", 1.0, 2000, D.jpg)
    Image.fromarray(o).save(f"{OUT}/ortho_1m.jpg", quality=88); print("ORTHO", o.shape)
