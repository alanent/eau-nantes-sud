"""Chemins de ruissellement très fins du quartier de la Blordière (LiDAR HD 1 m, méthode D8).

    python simulation/nantes/talwegs_blordiere.py     (après telechargement/download_blordiere.py)
      -> data/blordiere/talwegs_1m_100m2.geojson   lignes dès 100 m² drainés, propriété km2 = surface drainée à l'aval
         data/blordiere/mnt_burn_1m.tif             relief utilisé

Les cours d'eau BD TOPO sont creusés de 2 m (l'eau les rejoint), les bâtiments BD TOPO sont des obstacles de 4 m
(l'eau les contourne) : à l'échelle du quartier, on suit ainsi les rues et les fonds de jardin.
"""
import json, os
import numpy as np, rasterio
if not hasattr(np, "in1d"): np.in1d = np.isin
from rasterio.transform import from_origin
from rasterio.features import rasterize
from shapely.geometry import shape, box
from pysheds.grid import Grid

D = "data/blordiere"
x0, y0, x1, y1 = json.load(open(f"{D}/meta_1m.json"))["bbox_l93"]
mnt = np.load(f"{D}/mnt_1m.npy").astype("f4"); tr = from_origin(x0, y1, 1, 1); bb = box(x0, y0, x1, y1)
geo = lambda path: [shape(f["geometry"]) for f in json.load(open(path))["features"] if f["geometry"] and shape(f["geometry"]).intersects(bb)]
st = rasterize([(g, 1) for g in geo("data/ext/troncons_hydro.geojson")], out_shape=mnt.shape, transform=tr, all_touched=True)
eau = rasterize([(g, 1) for g in geo("data/ext/surfaces_hydro.geojson")], out_shape=mnt.shape, transform=tr)
bt = rasterize([(g, 1) for g in geo("data/ext/batiments.geojson")], out_shape=mnt.shape, transform=tr)
z = mnt - 2.0 * st - 1.0 * (eau > 0) + 4.0 * (bt > 0) * (st == 0) * (eau == 0)
with rasterio.open(f"{D}/mnt_burn_1m.tif", "w", driver="GTiff", width=z.shape[1], height=z.shape[0], count=1, dtype="float32",
                   crs="EPSG:2154", transform=tr, nodata=-9999) as d: d.write(z.astype("f4"), 1)
g = Grid.from_raster(f"{D}/mnt_burn_1m.tif")
dem = g.resolve_flats(g.fill_depressions(g.fill_pits(g.read_raster(f"{D}/mnt_burn_1m.tif"))))
fd = g.flowdir(dem); acc = g.accumulation(fd); A = np.asarray(acc) / 1e6            # km²
net = g.extract_river_network(fd, acc > 100)                                         # 100 m² drainés
for f in net["features"]:
    xe, ye = f["geometry"]["coordinates"][-1]
    r = min(int(y1 - ye), A.shape[0] - 1); c = min(int(xe - x0), A.shape[1] - 1)
    f["properties"] = {"km2": float(A[r, c])}
    f["geometry"]["coordinates"] = [[round(x, 1), round(y, 1)] for x, y in f["geometry"]["coordinates"]]
json.dump(net, open(f"{D}/talwegs_1m_100m2.geojson", "w"))
print("chemins :", len(net["features"]))
