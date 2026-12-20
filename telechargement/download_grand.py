"""Grande vue Sud-Loire : zone Sud-Loire agrandie de 5 km de chaque côté (26 × 21,2 km) -> data/grand
python telechargement/download_grand.py [mnt wfs osm topage ortho mns cosia]"""
import io, json, sys, time
sys.path.insert(0, "telechargement")
import numpy as np, requests
from PIL import Image
from pyproj import Transformer
import download as D
BB = (341000, 6673400, 367000, 6694600)
D.X0, D.Y0, D.X1, D.Y1 = BB
OUT = "data/grand"
json.dump({"bbox_l93": list(BB)}, open(f"{OUT}/meta.json", "w"))
what = sys.argv[1:] or ["mnt", "wfs", "osm", "topage", "ortho", "mns", "cosia"]
if "mnt" in what:
    m = D.tiled("IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", 2.0, 2000, D.bil)
    np.save(f"{OUT}/mnt_2m.npy", m.astype("f4")); print("MNT", m.shape, m.min(), m.max())
if "wfs" in what:
    D.wfs("BDTOPO_V3:troncon_hydrographique", f"{OUT}/troncons_hydro.geojson")
    D.wfs("BDTOPO_V3:surface_hydrographique", f"{OUT}/surfaces_hydro.geojson")
if "osm" in what:
    t = Transformer.from_crs(2154, 4326, always_xy=True)
    lo0, la0 = t.transform(BB[0], BB[1]); lo1, la1 = t.transform(BB[2], BB[3])
    q = f'[out:json][timeout:180];(way["waterway"]["name"]({la0:.4f},{lo0:.4f},{la1:.4f},{lo1:.4f}););out geom tags;'
    for url in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
                "https://overpass.private.coffee/api/interpreter") * 3:
        try:
            r = requests.post(url, data={"data": q}, timeout=240, headers={"User-Agent": "hydro-demo/0.1"})
            n = len(r.json()["elements"]); open(f"{OUT}/osm_waterways.json", "w").write(r.text); print("OSM", n); break
        except Exception as e:
            print("OSM retry", url, str(e)[:80]); time.sleep(5)
if "topage" in what:
    u = ("https://services.sandre.eaufrance.fr/geo/topage?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=sa:CoursEau_FXX"
         f"&SRSNAME=EPSG:2154&BBOX={BB[0]},{BB[1]},{BB[2]},{BB[3]},EPSG:2154&OUTPUTFORMAT=application/json;%20subtype=geojson")
    r = requests.get(u, timeout=240); open(f"{OUT}/topage_CoursEau_FXX.geojson", "w").write(r.text); print("TOPAGE", len(r.json()["features"]))
if "ortho" in what:
    o = D.tiled("ORTHOIMAGERY.ORTHOPHOTOS", "image/jpeg", 2.0, 2000, D.jpg)
    Image.fromarray(o).save(f"{OUT}/ortho_2m.jpg", quality=90); print("ORTHO", o.shape)
if "mns" in what:
    m = D.tiled("IGNF_LIDAR-HD_MNS_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", 2.0, 2000, D.bil).astype("f4")
    bad = m < -100
    if bad.any():
        from scipy import ndimage
        m = m[tuple(ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True))]
    np.save("data/mns/grand.npy", m); print("MNS", m.shape)
if "cosia" in what:
    EAU = np.array([51, 117, 161])
    def png_eau(b, n):
        a = np.asarray(Image.open(io.BytesIO(b)).convert("RGB")).astype("i2")
        return (np.abs(a - EAU).sum(-1) < 30).astype("u1")
    m = D.tiled("IGNF_COSIA_2024-2026", "image/png", 2.0, 2000, png_eau)
    np.save("data/cosia/grand_eau.npy", m); print("COSIA", m.shape, m.mean())
