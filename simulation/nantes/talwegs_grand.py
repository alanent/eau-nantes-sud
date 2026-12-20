"""Axes d'écoulement fins sur tout le périmètre étudié (data/grand, 26 × 21,2 km, jusqu'au lac de Grand-Lieu).

    SEUIL_HA=0.1 python simulation/nantes/talwegs_grand.py   ->  data/grand_fin/talwegs_4m_0.1ha.geojson

Même méthode que talwegs_fins.py (D8 pysheds, cours d'eau BD TOPO « brûlés » de 2 m), mais le MNT LiDAR 2 m
est moyenné à 4 m : à 2 m, les 138 millions de cellules ne tiennent pas en mémoire (17 Go). À l'échelle de
l'affiche (1 pixel ≈ 5 m à 300 dpi), 4 m reste plus fin que le trait.
"""
import json, os
import numpy as np, rasterio
if not hasattr(np, "in1d"): np.in1d = np.isin
from rasterio.transform import from_origin
from rasterio.features import rasterize
from shapely.geometry import shape
from pysheds.grid import Grid

X0, Y0, X1, Y1 = json.load(open("data/grand/meta.json"))["bbox_l93"]
R = 4; DIR = "data/grand_fin"; os.makedirs(DIR, exist_ok=True)
m2 = np.load("data/grand/mnt_2m.npy", mmap_mode="r")
H, W = m2.shape[0] // 2, m2.shape[1] // 2
mnt = np.zeros((H, W), "f4")
for i in range(0, H, 500):                                     # moyenne 2×2 par bandes (mémoire)
    b = np.asarray(m2[2 * i:2 * min(i + 500, H), :2 * W], "f4"); mnt[i:i + b.shape[0] // 2] = b.reshape(-1, 2, W, 2).mean((1, 3))
mnt = np.where(np.isfinite(mnt) & (mnt > -100), mnt, 0).astype("f4")
tr = from_origin(X0, Y1, R, R)
feats = [f for f in json.load(open("data/grand/troncons_hydro.geojson"))["features"] if f["geometry"]]
st = rasterize([(shape(f["geometry"]), 1) for f in feats], out_shape=mnt.shape, transform=tr, all_touched=True)
p = f"{DIR}/mnt_burn_4m.tif"
with rasterio.open(p, "w", driver="GTiff", width=W, height=H, count=1, dtype="float32", crs="EPSG:2154", transform=tr, nodata=-9999) as d:
    d.write(mnt - 2.0 * st, 1)
del mnt, st
g = Grid.from_raster(p)
dem = g.resolve_flats(g.fill_depressions(g.fill_pits(g.read_raster(p))))
fd = g.flowdir(dem); del dem
acc = g.accumulation(fd)
A = np.asarray(acc) * R * R / 1e6
SEUIL = float(os.environ.get("SEUIL_HA", 0.1))
net = g.extract_river_network(fd, acc > SEUIL * 1e4 / (R * R))
for f in net["features"]:
    xe, ye = f["geometry"]["coordinates"][-1]
    r = min(int((Y1 - ye) / R), H - 1); c = min(int((xe - X0) / R), W - 1)
    f["properties"] = {"km2": float(A[r, c])}
json.dump(net, open(f"{DIR}/talwegs_4m_{SEUIL:g}ha.geojson", "w"))
print("axes fins :", len(net["features"]))
