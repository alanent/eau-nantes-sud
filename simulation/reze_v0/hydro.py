"""Modèles hydrologiques simplifiés (démo) sur Rezé.

1. Rastérisation bâti / eau BD TOPO sur la grille du MNT.
2. Crue fluviale « bathtub connecté » : niveaux Loire/Sèvre (m NGF) propagés depuis le lit.
3. Ruissellement pluvial 2D : schéma « local inertial » (Bates et al., 2010) sur grille 5 m,
   pluie de projet triangulaire, pertes par infiltration / réseau selon un proxy de perméabilité.

Tous les paramètres sont illustratifs et NON calibrés.
"""
import json, sys, time
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

X0, Y0, X1, Y1 = json.load(open("data/meta.json"))["bbox_l93"]


def rasterize(geojson, res, attr=None, default=1.0, min_area=0.0):
    W = int(round((X1 - X0) / res)); H = int(round((Y1 - Y0) / res))
    img = Image.new("F", (W, H), 0.0); d = ImageDraw.Draw(img)
    for f in json.load(open(geojson))["features"]:
        g = f["geometry"]
        if g is None:
            continue
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        val = default
        if attr:
            val = f["properties"].get(attr) or default
        for p in polys:
            ring = [((x - X0) / res, (Y1 - y) / res) for x, y, *_ in p[0]]
            if len(ring) > 2:
                d.polygon(ring, fill=float(val))
            for hole in p[1:]:
                d.polygon([((x - X0) / res, (Y1 - y) / res) for x, y, *_ in hole], fill=0.0)
    return np.asarray(img)


def bathtub(mnt, water_seed, levels):
    """Profondeur d'eau pour chaque niveau, uniquement pour les zones connectées au lit."""
    out = {}
    for L in levels:
        wet = mnt < L
        lab, _ = ndimage.label(wet)
        ids = np.unique(lab[water_seed & wet]); ids = ids[ids > 0]
        conn = np.isin(lab, ids)
        out[L] = np.where(conn, L - mnt, 0.0).astype("f4")
        print(f"  niveau {L} m NGF : {conn.sum() * 4 / 1e6:.2f} km² inondés")
    return out


def rain_sim(z, sink, loss_mmh, dx=5.0, dur=5400, storm=3600, total_mm=50, peak=1200,
             n=0.035, snaps=(600, 1200, 1800, 2400, 3600, 5400)):
    """Local inertial 2D. z: altitude (bâti surélevé), sink: cellules exutoires (rivières, bords)."""
    g = 9.81
    h = np.zeros_like(z); qx = np.zeros((z.shape[0], z.shape[1] - 1), "f4"); qy = np.zeros((z.shape[0] - 1, z.shape[1]), "f4")
    hmax = np.zeros_like(z); t = 0.0; out = {}; si = 0
    loss = loss_mmh / 1000 / 3600
    n = np.asarray(n, dtype="f4")
    if n.ndim == 2:  # rugosité spatialisée : moyenne aux faces
        n2x = ((n[:, 1:] + n[:, :-1]) / 2) ** 2; n2y = ((n[1:, :] + n[:-1, :]) / 2) ** 2
    else:
        n2x = n2y = float(n) ** 2
    ipeak = 2 * total_mm / storm / 1000  # m/s au pic (hyétogramme triangulaire)
    vol_in = vol_out = 0.0
    while t < dur:
        hm = max(float(h.max()), 0.01)
        dt = min(0.7 * dx / np.sqrt(g * hm), 5.0)
        if t < peak: r = ipeak * t / peak
        elif t < storm: r = ipeak * (storm - t) / (storm - peak)
        else: r = 0.0
        eta = z + h
        # flux x
        hf = np.maximum(eta[:, 1:], eta[:, :-1]) - np.maximum(z[:, 1:], z[:, :-1]); hf = np.maximum(hf, 0)
        s = (eta[:, 1:] - eta[:, :-1]) / dx
        qx = (qx - g * hf * dt * s) / (1 + g * dt * n2x * np.abs(qx) / np.maximum(hf, 1e-4) ** (7 / 3))
        qx[hf < 1e-3] = 0
        hf = np.maximum(eta[1:, :], eta[:-1, :]) - np.maximum(z[1:, :], z[:-1, :]); hf = np.maximum(hf, 0)
        s = (eta[1:, :] - eta[:-1, :]) / dx
        qy = (qy - g * hf * dt * s) / (1 + g * dt * n2y * np.abs(qy) / np.maximum(hf, 1e-4) ** (7 / 3))
        qy[hf < 1e-3] = 0
        # limiteur de flux : une cellule ne peut pas céder plus d'eau qu'elle n'en contient
        qout = np.zeros_like(h)
        qout[:, :-1] += np.maximum(qx, 0); qout[:, 1:] += np.maximum(-qx, 0)
        qout[:-1, :] += np.maximum(qy, 0); qout[1:, :] += np.maximum(-qy, 0)
        fac = np.minimum(1.0, h * dx / np.maximum(qout * dt, 1e-12))
        qx = np.where(qx > 0, qx * fac[:, :-1], qx * fac[:, 1:])
        qy = np.where(qy > 0, qy * fac[:-1, :], qy * fac[1:, :])
        div = np.zeros_like(h)
        div[:, :-1] -= qx; div[:, 1:] += qx
        div[:-1, :] -= qy; div[1:, :] += qy
        h = h + dt * (div / dx + r)
        # pertes (infiltration / réseau), limitées à l'eau disponible
        h = np.maximum(h - loss * dt, 0)
        vol_in += r * dt * h.size * dx * dx
        vol_out += h[sink].sum() * dx * dx
        h[sink] = 0
        np.maximum(hmax, h, out=hmax)
        t += dt
        if si < len(snaps) and t >= snaps[si]:
            out[snaps[si]] = h.copy(); si += 1
            print(f"  t={t/60:5.1f} min  dt={dt:.2f}s  hmax={h.max():.2f} m  "
                  f"surf>10cm={(h > 0.1).sum() * dx * dx / 1e6:.2f} km²", flush=True)
    return out, hmax


if __name__ == "__main__":
    mnt2 = np.load("data/mnt_2m.npy")
    print("Rastérisation…")
    bati_h2 = rasterize("data/batiments.geojson", 2.0, attr="hauteur", default=6.0)
    eau2 = rasterize("data/surfaces_hydro.geojson", 2.0) > 0
    np.save("data/bati_h_2m.npy", bati_h2); np.save("data/eau_2m.npy", eau2)

    # Graines « lit mineur » : grandes surfaces en eau (Loire, Sèvre) uniquement
    lab, nl = ndimage.label(eau2)
    sizes = ndimage.sum(eau2, lab, range(1, nl + 1))
    big = np.isin(lab, 1 + np.where(sizes * 4 > 50_000)[0])
    np.save("data/lit_2m.npy", big)

    print("Crue fluviale (bathtub connecté)…")
    levels = [4.0, 5.0, 6.0, 7.0]
    fl = bathtub(mnt2, big, levels)
    np.savez_compressed("data/crue_bathtub_2m.npz", **{f"L{int(L*10)}": v for L, v in fl.items()})

    print("Ruissellement pluvial 5 m…")
    f = 2.0 / 5.0
    mnt5 = ndimage.zoom(mnt2, f, order=1)
    bati5 = ndimage.zoom(bati_h2, f, order=0)
    lit5 = ndimage.zoom(big.astype("u1"), f, order=0) > 0
    # proxy de perméabilité : indice de verdure de l'ortho (ExG) si disponible
    try:
        o = np.asarray(Image.open("data/ortho_1m.jpg").resize(mnt5.shape[::-1], Image.BILINEAR)).astype("f4")
        exg = 2 * o[..., 1] - o[..., 0] - o[..., 2]
        green = exg > 12
    except FileNotFoundError:
        green = np.zeros_like(lit5)
    loss = np.where(green, 20.0, 8.0)            # mm/h : sols végétalisés vs imperméabilisés + réseau
    loss[bati5 > 0] = 8.0
    z = mnt5 + np.where(bati5 > 0, np.maximum(bati5, 3.0), 0.0)
    sink = lit5.copy(); sink[0, :] = sink[-1, :] = sink[:, 0] = sink[:, -1] = True
    t0 = time.time()
    snaps, hmax = rain_sim(z.astype("f4"), sink, loss.astype("f4"))
    print(f"  durée calcul {time.time()-t0:.0f}s ; part végétalisée {green.mean():.0%}")
    np.savez_compressed("data/pluie_5m.npz", hmax=hmax, **{f"t{k}": v for k, v in snaps.items()})
    np.save("data/permeable_5m.npy", green)
