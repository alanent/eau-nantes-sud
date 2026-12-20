"""Ruissellement pluvial 2D sur Rezé (réutilise hydro.rain_sim). Usage : python simulation/reze_v0/pluie.py [res_m]"""
import sys, time
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, "simulation/reze_v0")
from hydro import rain_sim

args = [a for a in sys.argv[1:] if not a.startswith("--")]
res = float(args[0]) if args else 5.0
f = 2.0 / res
mnt2 = np.load("data/mnt_2m.npy")
mnt = ndimage.zoom(mnt2, f, order=1)
bati = ndimage.zoom(np.load("data/bati_h_2m.npy"), f, order=0)
lit = ndimage.zoom(np.load("data/lit_2m.npy").astype("u1"), f, order=0) > 0
o = np.asarray(Image.open("data/ortho_1m.jpg").resize(mnt.shape[::-1], Image.BILINEAR)).astype("f4")
green = (2 * o[..., 1] - o[..., 0] - o[..., 2]) > 12
loss = np.where(green, 20.0, 8.0); loss[bati > 0] = 8.0     # repli hors OCS (mm/h)
nman = np.full(mnt.shape, 0.035, "f4")
if "--ocs" in sys.argv:
    from hydro import rasterize
    from ocs_params import P, loss_mmh
    code = rasterize("data/ocs2022_l93.geojson", res, attr="c", default=0).astype(int)
    covered = code > 0
    loss[covered] = np.vectorize(lambda c: loss_mmh(c) if c in P else 8.0)(code[covered])
    nman[covered] = np.vectorize(lambda c: P[c][1] if c in P else 0.035)(code[covered])
    loss[bati > 0] = 10.0   # toitures raccordées au réseau
    print(f"OCS : {covered.mean():.0%} de l'emprise couverte ; pertes moy. {loss.mean():.1f} mm/h")
    np.save(f"data/ocs_{int(res)}m.npy", code.astype("i2"))
z = mnt + np.where(bati > 0, np.maximum(bati, 3.0), 0.0)
# exutoires : lit mineur Loire/Sèvre, zones sous 2.5 m NGF connectées (estran/lit), bords du domaine
low = mnt < 2.5
lab, _ = ndimage.label(low)
ids = np.unique(lab[lit & low]); low = np.isin(lab, ids[ids > 0])
sink = lit | low
sink[0, :] = sink[-1, :] = sink[:, 0] = sink[:, -1] = True
t0 = time.time()
snaps, hmax = rain_sim(z.astype("f4"), sink, loss.astype("f4"), dx=res, n=nman, dur=float(args[1]) if len(args) > 1 else 4500,
                       snaps=(600, 1200, 1800, 2400, 3600, 4500))
print(f"calcul {time.time()-t0:.0f}s ; végétalisé {green.mean():.0%} ; exutoires {sink.mean():.1%}")
tag = "_ocs" if "--ocs" in sys.argv else ""
np.savez_compressed(f"data/pluie_{int(res)}m{tag}.npz", hmax=hmax, **{f"t{k}": v for k, v in snaps.items()})
