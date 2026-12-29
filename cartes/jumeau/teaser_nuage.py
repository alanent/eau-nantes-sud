"""Les points laser de l'IGN pour l'ouverture du teaser : château, cathédrale, centre et Loire.

  .venv/bin/python -I cartes/jumeau/teaser_nuage.py <sortie.bin>

Lit les dalles LiDAR HD déjà rangées dans data/ (jamais publiées ici) à une finesse d'environ un mètre. Écrit x, altitude, z et la classe en float32, dans le repère de la maquette ; filmer.mjs les affiche avec --nuage=<sortie.bin>.
"""
import sys, glob
import numpy as np
from laspy import CopcReader, Bounds

O, (X0, Y0, X1, Y1), MAX = np.array([354500, 6688350]), (350, 300, 2350, 2300), 2_600_000
P = []
for f in sorted(set(glob.glob("data/**/lidar/*.copc.laz", recursive=True))):
    with CopcReader.open(f) as c:
        a, b = np.maximum(c.header.mins[:2] - O, (X0, Y0)), np.minimum(c.header.maxs[:2] - O, (X1, Y1))
        if (a >= b).any(): continue
        p = c.query(Bounds(a + O, b + O), resolution=1.1); P.append(np.c_[np.asarray(p.x) - O[0], np.asarray(p.z), O[1] - np.asarray(p.y), np.asarray(p.classification)]); print(f, len(p), flush=True)
P = np.vstack(P); P = P[np.isin(P[:, 3], (2, 3, 4, 5, 6, 9, 17))]
if len(P) > MAX: P = P[np.random.default_rng(1).permutation(len(P))[:MAX]]
P.astype("<f4").tofile(sys.argv[1]); print(len(P), "points")
