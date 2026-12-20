"""Données fines du quartier de la Blordière (Rezé) pour l'affiche « La circulation de l'eau ».

    python telechargement/download_blordiere.py
      -> data/blordiere/mnt_1m.npy   relief LiDAR HD (sol) au pas de 1 m, emprise de l'affiche + 600 m de marge
         data/blordiere/meta_1m.json emprise du MNT
         data/blordiere/routes.geojson  tronçons de route BD TOPO (noms de rues)
"""
import sys, json, numpy as np
sys.argv = sys.argv[:1]
sys.path.insert(0, "telechargement")
import download as d
from scipy import ndimage
import time
_wms = d.wms
def wms_retry(*a):                      # le serveur IGN coupe parfois : on réessaie
    for k in range(5):
        try: return _wms(*a)
        except Exception as e: print("  nouvel essai", k + 1, type(e).__name__, flush=True); time.sleep(5)
    raise RuntimeError("WMS indisponible")
d.wms = wms_retry

BB = json.load(open("data/blordiere/meta.json"))["bbox_l93"]
M = 600
d.X0, d.Y0, d.X1, d.Y1 = BB[0] - M, BB[1] - M, BB[2] + M, BB[3] + M
m = d.tiled("IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", 1.0, 1000, d.bil).astype("f4")
bad = ~np.isfinite(m) | (m < -100)
if bad.any():
    idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True); m = m[tuple(idx)]
np.save("data/blordiere/mnt_1m.npy", m)
json.dump({"bbox_l93": [d.X0, d.Y0, d.X1, d.Y1], "pas": 1.0}, open("data/blordiere/meta_1m.json", "w"))
print("mnt", m.shape, float(m.min()), float(m.max()))
d.wfs("BDTOPO_V3:troncon_de_route", "data/blordiere/routes.geojson")
