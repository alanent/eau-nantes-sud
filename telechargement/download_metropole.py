"""Données de Nantes Métropole entière (24 communes, 43 × 29 km) -> data/nm

    python telechargement/download_metropole.py [mnt wfs cosia ortho]

  mnt_2m.npy          MNT LiDAR HD IGN, pas de 2 m
  cosia_4m.npy        occupation du sol CoSIA en 7 classes (voir download_cosia_classes.py), pas de 4 m
  ortho_4m.jpg        BD ORTHO, 4 m par pixel
  batiments.geojson, troncons_hydro.geojson, surfaces_hydro.geojson   BD TOPO
L'emprise est un multiple de 30 m (pas de la grille de simulation) qui contient les 24 communes.
"""
import io, json, sys, time
sys.path.insert(0, "telechargement")
import numpy as np
from PIL import Image
import download as D
BB = (328000, 6676200, 371200, 6705000)
D.X0, D.Y0, D.X1, D.Y1 = BB; OUT = "data/nm"
json.dump({"bbox_l93": list(BB)}, open(f"{OUT}/meta.json", "w"))
_wms = D.wms
def wms_retry(*a):
    for k in range(10):
        try: return _wms(*a)
        except Exception as e: print("  nouvel essai", k + 1, type(e).__name__, flush=True); time.sleep(20)
    raise RuntimeError("WMS indisponible")
D.wms = wms_retry
COUL = [((206, 112, 121), 2), ((166, 170, 183), 1), ((51, 117, 161), 3), ((76, 145, 41), 4), ((18, 100, 33), 4),
        ((140, 215, 106), 5), ((181, 195, 53), 5), ((222, 207, 85), 6), ((208, 163, 73), 6), ((152, 119, 82), 0)]
_RGB = np.array([c for c, _ in COUL], "i2"); _K = np.array([k for _, k in COUL], "u1")
def classes(b, n):
    a = np.asarray(Image.open(io.BytesIO(b)).convert("RGB")).astype("i2")
    return _K[np.abs(a[:, :, None, :] - _RGB).sum(-1).argmin(-1)]
what = sys.argv[1:] or ["mnt", "wfs", "cosia", "ortho"]
if "mnt" in what:
    m = D.tiled("IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", 2.0, 2000, D.bil)
    np.save(f"{OUT}/mnt_2m.npy", m.astype("f4")); print("MNT", m.shape, float(np.nanmin(m)), float(np.nanmax(m)), flush=True)
    del m
if "wfs" in what:
    D.wfs("BDTOPO_V3:troncon_hydrographique", f"{OUT}/troncons_hydro.geojson")
    D.wfs("BDTOPO_V3:surface_hydrographique", f"{OUT}/surfaces_hydro.geojson")
    D.wfs("BDTOPO_V3:batiment", f"{OUT}/batiments.geojson")
if "cosia" in what:
    m = D.tiled("IGNF_COSIA_2024-2026", "image/png", 4.0, 1000, classes)
    np.save(f"{OUT}/cosia_4m.npy", m); print("COSIA", m.shape, [round(100 * float((m == k).mean()), 1) for k in range(7)], flush=True)
if "ortho" in what:
    o = D.tiled("ORTHOIMAGERY.ORTHOPHOTOS", "image/jpeg", 4.0, 1000, D.jpg)
    Image.fromarray(o).save(f"{OUT}/ortho_4m.jpg", quality=90); print("ORTHO", o.shape, flush=True)
print("NM_TELECHARGE", flush=True)
