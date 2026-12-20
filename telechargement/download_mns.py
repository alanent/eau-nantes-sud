"""MNS LiDAR HD (surface : bâti, arbres) par zone d'affiche.  python telechargement/download_mns.py <zone>"""
import sys, numpy as np
sys.argv, zone = sys.argv[:1], sys.argv[1]
sys.path.insert(0, "telechargement")
import download as d

ZONES = {"blordiere": ((355800, 6683500, 358200, 6686900), 0.5),
         "reze": ((351600, 6679900, 358600, 6689700), 1.0),
         "sud_loire": ((346000, 6678400, 362000, 6689600), 2.0),
         "erdre_chapelle": ((356300, 6697200, 359268, 6701400), 2.0, 1500),  # l'Erdre large, entre La Chapelle et Carquefou (cartes/lieux/vue3d_ville.py)
         "sevre_est": ((367000, 6677000, 371200, 6690400), 2.0, 1050),     # ce qui manque à la grande vue pour le cadre de la carte de la Sèvre
         "erdre_nord": ((351200, 6694600, 364800, 6705000), 2.0, 1360)}    # et pour celui de l'Erdre
(d.X0, d.Y0, d.X1, d.Y1), res, *tuile = ZONES[zone]                # tuile : le côté des tuiles en pixels (2000 par défaut)
m = d.tiled("IGNF_LIDAR-HD_MNS_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", res, tuile[0] if tuile else 2000, d.bil)
m = m.astype("f4"); bad = m < -100
if bad.any():
    from scipy import ndimage
    idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
    m = m[tuple(idx)]
np.save(f"data/mns/{zone}.npy", m); print(zone, m.shape, float(m.min()), float(m.max()))
