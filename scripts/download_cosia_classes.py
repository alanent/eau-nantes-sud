"""Occupation du sol CoSIA (IGN, segmentation IA de la BD ORTHO 2024-2026) en quatre classes, au pas de 2 m.

    python scripts/download_cosia_classes.py      -> data/cosia/ext_classes_2m.npy (uint8, emprise data/ext, 16 × 14 km)

Classes : 0 = perméable (pelouse, arbres, cultures, sol nu…), 1 = imperméable hors bâti (voirie, parkings),
2 = bâti, 3 = eau. Elles sont reconnues par la couleur de la légende CoSIA dans les tuiles WMS.
Sert à pondérer le ruissellement (scripts/talwegs_fins.py) et à la couche « occupation du sol » de l'application.
"""
import io, sys, json, time, numpy as np
from PIL import Image
sys.argv = sys.argv[:1]
sys.path.insert(0, "scripts")
import download as d

COUL = {2: (206, 112, 121), 1: (166, 170, 183), 3: (51, 117, 161)}      # bâti, zone imperméable, surface d'eau
def classes(b, n):
    a = np.asarray(Image.open(io.BytesIO(b)).convert("RGB")).astype("i2"); c = np.zeros(a.shape[:2], "u1")
    for k, rgb in COUL.items(): c[np.abs(a - np.array(rgb)).sum(-1) < 14] = k
    return c
_wms = d.wms
def wms_retry(*a):
    for k in range(5):
        try: return _wms(*a)
        except Exception as e: print("  nouvel essai", k + 1, type(e).__name__, flush=True); time.sleep(5)
    raise RuntimeError("WMS indisponible")
d.wms = wms_retry
d.X0, d.Y0, d.X1, d.Y1 = json.load(open("data/ext/meta.json"))["bbox_l93"]
m = d.tiled("IGNF_COSIA_2024-2026", "image/png", 2.0, 1000, classes)
np.save("data/cosia/ext_classes_2m.npy", m)
print(m.shape, "perméable %.1f %% · imperméable %.1f %% · bâti %.1f %% · eau %.1f %%" % tuple(100 * (m == k).mean() for k in range(4)))
