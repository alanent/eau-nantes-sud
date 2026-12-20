"""Axes de ruissellement de Nantes Métropole entière (LiDAR HD moyenné à 4 m, D8 pysheds).

    python simulation/nantes/nm_talwegs.py           -> data/nm/talwegs_4m.geojson, data/nm/acc_4m.npy
    BATI=1 python simulation/nantes/nm_talwegs.py    -> data/nm/talwegs_4m_bati.geojson (bâtiments BD TOPO = obstacles de 4 m)

Même méthode que talwegs_fins.py (cours d'eau BD TOPO creusés de 2 m, seuil SEUIL_HA drainé, 1 ha par défaut),
au pas de 4 m au lieu de 2 m : l'emprise fait 43 × 29 km, soit 78 millions de cellules.
Chaque ligne porte km2 (surface drainée) et eff (surface pondérée par le coefficient de ruissellement CoSIA).
"""
import json, os
import numpy as np, rasterio
if not hasattr(np, "in1d"): np.in1d = np.isin
from rasterio.transform import from_origin
from rasterio.features import rasterize
from shapely.geometry import shape
from pysheds.grid import Grid
from pysheds.sview import Raster

D = "data/nm"; X0, Y0, X1, Y1 = json.load(open(f"{D}/meta.json"))["bbox_l93"]; R = 4
BATI = bool(os.environ.get("BATI")); SEUIL = float(os.environ.get("SEUIL_HA", 1.0))
H, W = int((Y1 - Y0) / R), int((X1 - X0) / R); tr = from_origin(X0, Y1, R, R)
m2 = np.load(f"{D}/mnt_2m.npy", mmap_mode="r"); mnt = np.empty((H, W), "f4")
for i in range(0, H, 600):                                    # moyenne 2 × 2 par bandes (mémoire)
    b = np.array(m2[2 * i:2 * min(i + 600, H)], "f4"); b[b < -100] = np.nan
    with np.errstate(all="ignore"): mnt[i:i + 600] = np.nanmean(b.reshape(b.shape[0] // 2, 2, W, 2), (1, 3))
mnt = np.nan_to_num(mnt, nan=float(np.nanmedian(mnt)))
st = rasterize([(shape(f["geometry"]), 1) for f in json.load(open(f"{D}/troncons_hydro.geojson"))["features"] if f["geometry"]],
               out_shape=mnt.shape, transform=tr, all_touched=True)
z = mnt - 2.0 * st; del mnt
if BATI:
    bt = rasterize(((shape(f["geometry"]), 1) for f in json.load(open(f"{D}/batiments.geojson"))["features"] if f["geometry"]),
                   out_shape=z.shape, transform=tr)
    z = z + 4.0 * (bt > 0) * (st == 0); del bt
tif = f"{D}/mnt_burn_4m.tif"
with rasterio.open(tif, "w", driver="GTiff", width=W, height=H, count=1, dtype="float32", crs="EPSG:2154", transform=tr, nodata=-9999) as d:
    d.write(z.astype("f4"), 1)
del z, st
g = Grid.from_raster(tif)
dem = g.resolve_flats(g.fill_depressions(g.fill_pits(g.read_raster(tif))))
fd = g.flowdir(dem); del dem
acc = g.accumulation(fd); A = (np.asarray(acc) * R * R / 1e6).astype("f4")
if not BATI: np.save(f"{D}/acc_4m.npy", A)                    # km² drainés, sert aussi à repérer les lits (app/scripts/nm_app.py)
COEF = np.array([0.30, 0.90, 0.95, 1.00, 0.10, 0.15, 0.25], "f8")   # sol nu, imperméable, bâti, eau, arbres, herbe, cultures
cl = np.load(f"{D}/cosia_4m.npy")
AE = (np.asarray(g.accumulation(fd, weights=Raster(COEF[cl], viewfinder=fd.viewfinder))) * R * R / 1e6).astype("f4"); del cl
net = g.extract_river_network(fd, acc > SEUIL * 1e4 / (R * R))
for f in net["features"]:
    xe, ye = f["geometry"]["coordinates"][-1]
    r = min(int((Y1 - ye) / R), H - 1); c = min(int((xe - X0) / R), W - 1)
    f["properties"] = {"km2": float(A[r, c]), "eff": float(AE[r, c])}
json.dump(net, open(f"{D}/talwegs_4m" + ("_bati" if BATI else "") + ".geojson", "w"))
os.remove(tif)
print("axes :", len(net["features"]), "seuil", SEUIL, "ha", "bâti" if BATI else "", flush=True)
