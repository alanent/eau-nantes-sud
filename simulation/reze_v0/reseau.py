"""Réseau d'écoulement : MNT conditionné (cours d'eau BD TOPO « brûlés »), directions D8,
accumulation, talwegs et bassins versants des ruisseaux nommés de Rezé. Grille 5 m."""
import json
import numpy as np, rasterio
if not hasattr(np, "in1d"): np.in1d = np.isin
from rasterio.transform import from_origin
from rasterio.features import rasterize
from shapely.geometry import shape
from scipy import ndimage
from pysheds.grid import Grid

X0, Y0, X1, Y1 = json.load(open("data/meta.json"))["bbox_l93"]
RES = 5.0
mnt = ndimage.zoom(np.load("data/mnt_2m.npy"), 2 / RES, order=1).astype("f4")
tr = from_origin(X0, Y1, RES, RES)
feats = json.load(open("data/troncons_hydro.geojson"))["features"]
streams = rasterize([(shape(f["geometry"]), 1) for f in feats if f["geometry"]], out_shape=mnt.shape, transform=tr, all_touched=True)
burn = mnt - 3.0 * streams     # stream burning : force le passage par le tracé connu
with rasterio.open("data/mnt_burn_5m.tif", "w", driver="GTiff", width=mnt.shape[1], height=mnt.shape[0], count=1,
                   dtype="float32", crs="EPSG:2154", transform=tr, nodata=-9999) as dst:
    dst.write(burn, 1)

grid = Grid.from_raster("data/mnt_burn_5m.tif")
dem = grid.read_raster("data/mnt_burn_5m.tif")
dem = grid.resolve_flats(grid.fill_depressions(grid.fill_pits(dem)))
fdir = grid.flowdir(dem)
acc = grid.accumulation(fdir)
np.save("data/acc_5m.npy", np.asarray(acc, "f4"))

# --- Grands bassins : destination finale de chaque cellule (saut de pointeurs sur le graphe D8)
fd = np.asarray(fdir); H, W = fd.shape
dmap = {64: (-1, 0), 128: (-1, 1), 1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1)}
rr, cc = np.indices(fd.shape); nr, nc = rr.copy(), cc.copy()
for code, (dr, dc) in dmap.items():
    m = fd == code; nr[m] += dr; nc[m] += dc
out = (nr < 0) | (nr >= H) | (nc < 0) | (nc >= W)
lit = ndimage.zoom(np.load("data/lit_2m.npy").astype("u1"), 2 / RES, order=0) > 0
idx = np.arange(H * W).reshape(H, W)
down = np.where(out | lit, idx, np.clip(nr, 0, H-1) * W + np.clip(nc, 0, W-1)).ravel()
for _ in range(30):
    down = down[down]
term = down.reshape(H, W)
tr_, tc_ = term // W, term % W
sevre = rasterize([(shape(f["geometry"]).buffer(60), 1) for f in feats if f["geometry"] and
                   "Sèvre" in (f["properties"].get("cpx_toponyme_de_cours_d_eau") or "")], out_shape=(H, W), transform=tr)
GB = np.zeros((H, W), "i1")              # 1 Loire, 2 Sèvre Nantaise, 3 sortie sud/ouest (vers Ognon/Boulogne ou Loire aval)
is_lit = lit[tr_, tc_]
GB[is_lit & (sevre[tr_, tc_] == 0)] = 1
GB[is_lit & (sevre[tr_, tc_] == 1)] = 2
GB[~is_lit] = 3
np.save("data/grands_bv_5m.npy", GB)
reze = rasterize([(shape(json.load(open("data/reze_l93.geojson"))["geometry"]), 1)], out_shape=(H, W), transform=tr) > 0
for k, n in ((1, "Loire"), (2, "Sèvre Nantaise"), (3, "sortie bord sud/ouest")):
    print(f"Grand BV {n:22s}: {(GB[reze] == k).sum() * RES * RES / 1e6:.2f} km² dans Rezé")

# --- Sous-bassins des ruisseaux nommés : exutoire = cellule du ruisseau d'accumulation max (hors bords)
A = np.asarray(acc); bv = np.zeros((H, W), "i2"); noms = {}
groups = {}
for f in feats:
    n = f["properties"].get("cpx_toponyme_de_cours_d_eau")
    if n and f["geometry"] and "Loire" not in n and "Sèvre" not in n:
        n = "l'Îlette" if "llette" in n or "Îlette" in n else n
        groups.setdefault(n, []).append(shape(f["geometry"]))
order = []
for n, geoms in groups.items():
    m = rasterize([(g, 1) for g in geoms], out_shape=(H, W), transform=tr, all_touched=True).astype(bool)
    m[:12, :] = m[-12:, :] = m[:, :12] = m[:, -12:] = False
    if not m.any(): continue
    a = np.where(m, A, -1)
    for flat in np.argsort(a.ravel())[::-1][:40]:   # 1er candidat dont le bassin n'est pas vide
        r, c = divmod(int(flat), W)
        x, y = X0 + (c + .5) * RES, Y1 - (r + .5) * RES
        catch = np.asarray(grid.catchment(x=x, y=y, fdir=fdir, xytype="coordinate")).astype(bool)
        if catch.sum() > 100: break
    order.append((catch.sum(), n, x, y, catch))
for k, (_, n, x, y, catch) in enumerate(sorted(order, key=lambda t: t[0]), 1):   # petits d'abord
    bv[catch & (bv == 0)] = k; noms[k] = n
    print(f"{n:30s} exutoire ({x:.0f},{y:.0f})  BV {catch.sum() * RES * RES / 1e6:.2f} km²")
np.save("data/bv_5m.npy", bv); json.dump(noms, open("data/bv_noms.json", "w"), ensure_ascii=False)
