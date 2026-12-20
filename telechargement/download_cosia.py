"""Masque d'eau CoSIA (IGN, segmentation IA de la BD ORTHO, 2024-2026), sur la grille du MNS de chaque zone.
python telechargement/download_cosia.py <zone>   ->  data/cosia/<zone>_eau.npy (uint8, 1 = eau)"""
import io, sys, numpy as np
from PIL import Image
sys.argv, zone = sys.argv[:1], sys.argv[1]
sys.path.insert(0, "telechargement")
import download as d
ZONES = {"blordiere": ((355800, 6683500, 358200, 6686900), 0.5),          # mêmes emprises et résolutions que le MNS
         "reze": ((351600, 6679900, 358600, 6689700), 1.0),
         "sud_loire": ((346000, 6678400, 362000, 6689600), 2.0)}
EAU = np.array([51, 117, 161])                                # classe « Surface d'eau » de la légende CoSIA

def png_eau(b, n):
    a = np.asarray(Image.open(io.BytesIO(b)).convert("RGB")).astype("i2")
    return (np.abs(a - EAU).sum(-1) < 30).astype("u1")

(d.X0, d.Y0, d.X1, d.Y1), res = ZONES[zone]
m = d.tiled("IGNF_COSIA_2024-2026", "image/png", res, 2000, png_eau)
np.save(f"data/cosia/{zone}_eau.npy", m); print(zone, m.shape, float(m.mean()))
