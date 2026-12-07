"""MNS LiDAR HD (surface : bâti, arbres) par zone d'affiche.  python scripts/download_mns.py <zone>"""
import sys, numpy as np
sys.argv, zone = sys.argv[:1], sys.argv[1]
sys.path.insert(0, "scripts")
import download as d

ZONES = {"blordiere": ((355800, 6683500, 358200, 6686900), 0.5),
         "reze": ((351600, 6679900, 358600, 6689700), 1.0),
         "sud_loire": ((346000, 6678400, 362000, 6689600), 2.0)}
(d.X0, d.Y0, d.X1, d.Y1), res = ZONES[zone]
m = d.tiled("IGNF_LIDAR-HD_MNS_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", res, 2000, d.bil)
m = m.astype("f4"); bad = m < -100
if bad.any():
    from scipy import ndimage
    idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
    m = m[tuple(idx)]
np.save(f"data/mns/{zone}.npy", m); print(zone, m.shape, float(m.min()), float(m.max()))
