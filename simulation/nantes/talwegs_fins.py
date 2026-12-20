"""Axes d'écoulement fins (LiDAR HD 2 m), seuil 0,5 ha drainé par défaut (SEUIL_HA), bâtiments en obstacles avec BATI=1.
Chaque ligne porte km2 (surface drainée) et, si l'occupation du sol CoSIA est là, eff (surface pondérée par le
coefficient de ruissellement : 0,10 arbres, 0,15 herbe, 0,25 cultures, 0,30 sol nu, 0,90 imperméable, 0,95 bâti)."""
import json, sys
import numpy as np, rasterio
if not hasattr(np, "in1d"): np.in1d = np.isin
from rasterio.transform import from_origin
from rasterio.features import rasterize
from shapely.geometry import shape
from pysheds.grid import Grid

EX = json.load(open("data/ext/meta.json"))["bbox_l93"]
# python simulation/nantes/talwegs_fins.py [zone]  (blordiere par défaut ; reze = toute la commune)
ZONE = sys.argv[1] if len(sys.argv) > 1 else "blordiere"
X0, Y0, X1, Y1 = {"blordiere": json.load(open("data/blordiere/meta.json"))["bbox_l93"],
                  "reze": (351600, 6679900, 358600, 6689700),
                  "app": tuple(EX)}[ZONE]
DIR = "data/blordiere" if ZONE == "blordiere" else f"data/{ZONE}_fin"
import os; os.makedirs(DIR, exist_ok=True)
M = 0 if ZONE == "app" else 600                                                     # marge pour les bassins amont (m)
x0, y0, x1, y1 = X0 - M, Y0 - M, X1 + M, Y1 + M
m2 = np.load("data/ext/mnt_2m.npy")
r0, c0 = int((EX[3] - y1) / 2), int((x0 - EX[0]) / 2)
mnt = m2[r0:r0 + int((y1 - y0) / 2), c0:c0 + int((x1 - x0) / 2)].astype("f4")
tr = from_origin(x0, y1, 2, 2)
feats = [f for f in json.load(open("data/ext/troncons_hydro.geojson"))["features"] if f["geometry"]]
st = rasterize([(shape(f["geometry"]), 1) for f in feats], out_shape=mnt.shape, transform=tr, all_touched=True)
with rasterio.open(f"{DIR}/mnt_burn_2m.tif", "w", driver="GTiff", width=mnt.shape[1], height=mnt.shape[0],
                   count=1, dtype="float32", crs="EPSG:2154", transform=tr, nodata=-9999) as d:
    z = mnt - 2.0 * st
    if os.environ.get("BATI"):                                 # bâtiments BD TOPO = obstacles de 4 m
        bt = rasterize(((shape(f["geometry"]), 1) for f in json.load(open("data/ext/batiments.geojson"))["features"] if f["geometry"]),
                       out_shape=mnt.shape, transform=tr)
        z = z + 4.0 * (bt > 0) * (st == 0)
    d.write(z, 1)
g = Grid.from_raster(f"{DIR}/mnt_burn_2m.tif")
dem = g.resolve_flats(g.fill_depressions(g.fill_pits(g.read_raster(f"{DIR}/mnt_burn_2m.tif"))))
fd = g.flowdir(dem); acc = g.accumulation(fd)
A = np.asarray(acc) * 4 / 1e6
# Ruissellement pondéré par l'occupation du sol (CoSIA, telechargement/download_cosia_classes.py) : chaque cellule compte pour son
# coefficient de ruissellement au lieu de 1. « eff » = surface qui ruisselle réellement vers ce point (km²).
COEF = np.array([0.30, 0.90, 0.95, 1.00, 0.10, 0.15, 0.25], "f4")   # sol nu, imperméable, bâti, eau, arbres, herbe, cultures
AE = None
if os.path.exists("data/cosia/ext_classes_2m.npy"):
    cl = np.load("data/cosia/ext_classes_2m.npy", mmap_mode="r")[r0:r0 + mnt.shape[0], c0:c0 + mnt.shape[1]]
    if r0 >= 0 and c0 >= 0 and cl.shape == mnt.shape:
        from pysheds.sview import Raster
        AE = np.asarray(g.accumulation(fd, weights=Raster(COEF[np.asarray(cl)].astype("f8"), viewfinder=fd.viewfinder))) * 4 / 1e6
SEUIL = float(os.environ.get("SEUIL_HA", 0.5))
net = g.extract_river_network(fd, acc > SEUIL * 1e4 / 4)       # seuil en ha drainés
for f in net["features"]:
    xe, ye = f["geometry"]["coordinates"][-1]
    r = min(int((y1 - ye) / 2), A.shape[0] - 1); c = min(int((xe - x0) / 2), A.shape[1] - 1)
    f["properties"] = {"km2": float(A[r, c])}
    if AE is not None: f["properties"]["eff"] = float(AE[r, c])
json.dump(net, open(f"{DIR}/talwegs_2m" + ("" if SEUIL == 0.5 else f"_{SEUIL:g}ha") + ("_bati" if os.environ.get("BATI") else "") + ".geojson", "w"))
print("axes fins :", len(net["features"]))
