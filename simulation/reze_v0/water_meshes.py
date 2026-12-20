"""Convertit les rasters de hauteur d'eau en maillages (npz) importables dans Blender.

Chaque maillage = quads des cellules mouillées, z = (sol*EX + profondeur), attribut profondeur.
Coordonnées locales centrées (origine = centre de l'emprise).
"""
import numpy as np
from scipy import ndimage

EX, HALF = 2.0, 3500.0


def grid_mesh(ground, depth, res, thr, out):
    ny, nx = depth.shape
    wet = depth > thr
    # sommets aux coins des cellules : on prend la valeur max des cellules voisines
    zc = np.where(wet, ground * EX + depth * (EX if out.startswith("crue") else 1.0) + 0.5, np.nan)
    dc = np.where(wet, depth, 0)
    pad = np.pad(zc, 1, constant_values=np.nan); padd = np.pad(dc, 1)
    corners = np.nanmax(np.stack([pad[:-1, :-1], pad[:-1, 1:], pad[1:, :-1], pad[1:, 1:]]), 0)
    cdep = np.max(np.stack([padd[:-1, :-1], padd[:-1, 1:], padd[1:, :-1], padd[1:, 1:]]), 0)
    used = np.zeros((ny + 1, nx + 1), bool)
    jj, ii = np.nonzero(wet)
    for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
        used[jj + a, ii + b] = True
    idx = -np.ones(used.shape, np.int64); idx[used] = np.arange(used.sum())
    vj, vi = np.nonzero(used)
    verts = np.stack([vi * res - HALF, HALF - vj * res, corners[vj, vi]], 1).astype("f4")
    faces = np.stack([idx[jj, ii], idx[jj + 1, ii], idx[jj + 1, ii + 1], idx[jj, ii + 1]], 1).astype("i4")
    np.savez_compressed(f"data/mesh_{out}.npz", verts=verts, faces=faces, depth=cdep[vj, vi].astype("f4"))
    print(out, len(verts), len(faces))


if __name__ == "__main__":
    mnt2 = np.load("data/mnt_2m.npy")
    lit = np.load("data/lit_2m.npy")
    # Crue fluviale : grille 8 m pour Blender (hors lit mineur, toujours en eau)
    fl = np.load("data/crue_bathtub_2m.npz")
    g8 = mnt2[::4, ::4]
    lit8 = ndimage.binary_dilation(lit[::4, ::4], iterations=1)
    for k in fl.files:
        d8 = fl[k][::4, ::4].copy()
        lvl = int(k[1:]) / 10
        d8[lit8] = np.maximum(lvl - g8[lit8], 0.01)  # lit mineur rempli au niveau
        grid_mesh(g8, d8, 8.0, 0.05, f"crue_{k}")
    # Lit mineur au niveau moyen (2 m NGF) pour la vue de base
    d = np.where(lit8, np.maximum(2.0 - g8, 0.01), 0)
    grid_mesh(g8, d, 8.0, 0.0, "crue_base")
    # Pluie : grille 5 m
    p = np.load("data/pluie_5m.npz")
    g5 = ndimage.zoom(mnt2, 0.4, order=1)
    for k in ["hmax"] + [f for f in p.files if f.startswith("t")]:
        grid_mesh(g5, p[k], 5.0, 0.05, f"pluie_{k}")
