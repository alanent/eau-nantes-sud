"""Occupation du sol CoSIA (IGN, segmentation IA de la BD ORTHO 2024-2026) en quatre classes, au pas de 2 m.

    python telechargement/download_cosia_classes.py      -> data/cosia/ext_classes_2m.npy (uint8, emprise data/ext, 16 × 14 km)

Classes regroupées : 0 = sol nu ou autre sol perméable, 1 = imperméable hors bâti (routes, parkings), 2 = bâti,
3 = eau, 4 = arbres, 5 = herbe et broussailles, 6 = cultures. Elles sont reconnues par la couleur de la légende
CoSIA dans les tuiles WMS.
Sert à pondérer le ruissellement (simulation/nantes/talwegs_fins.py) et à la couche « occupation du sol » de l'application.
"""
import io, sys, json, time, numpy as np
from PIL import Image
sys.argv = sys.argv[:1]
sys.path.insert(0, "telechargement")
import download as d

# couleur de la légende CoSIA -> classe regroupée (couleurs relevées sur les tuiles ; les autres teintes vont en 0)
COUL = [((206, 112, 121), 2),                                             # bâtiment
        ((166, 170, 183), 1),                                             # zone imperméable (routes, parkings)
        ((51, 117, 161), 3),                                              # surface d'eau
        ((76, 145, 41), 4), ((18, 100, 33), 4),                           # feuillus, conifères
        ((140, 215, 106), 5), ((181, 195, 53), 5),                        # pelouse, broussaille
        ((222, 207, 85), 6), ((208, 163, 73), 6),                         # culture, terre labourée
        ((152, 119, 82), 0)]                                              # zone perméable, sol nu
_RGB = np.array([c for c, _ in COUL], "i2"); _K = np.array([k for _, k in COUL], "u1")
def classes(b, n):
    # la tuile est rééchantillonnée par le serveur : les pixels de bord mélangent deux teintes. On prend donc la teinte
    # de légende la plus proche, sans seuil (avec un seuil, un quart des pixels et des maisons restaient non classés).
    a = np.asarray(Image.open(io.BytesIO(b)).convert("RGB")).astype("i2")
    return _K[np.abs(a[:, :, None, :] - _RGB).sum(-1).argmin(-1)]
_wms = d.wms
def wms_retry(*a):
    for k in range(8):
        try: return _wms(*a)
        except Exception as e: print("  nouvel essai", k + 1, type(e).__name__, flush=True); time.sleep(25)
    raise RuntimeError("WMS indisponible")
d.wms = wms_retry
d.X0, d.Y0, d.X1, d.Y1 = json.load(open("data/ext/meta.json"))["bbox_l93"]
m = d.tiled("IGNF_COSIA_2024-2026", "image/png", 2.0, 1000, classes)
np.save("data/cosia/ext_classes_2m.npy", m)
print(m.shape, "sol nu/autre %.1f %% · imperméable %.1f %% · bâti %.1f %% · eau %.1f %% · arbres %.1f %% · herbe %.1f %% · cultures %.1f %%" % tuple(100 * (m == k).mean() for k in range(7)))
