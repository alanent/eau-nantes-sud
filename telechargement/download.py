"""Téléchargement des données open data IGN pour Rezé (Lambert-93, EPSG:2154).

- MNT LiDAR HD (WMS-R Géoplateforme, float32 brut x-bil)
- Orthophoto BD ORTHO (WMS-R, JPEG)
- Bâti, tronçons et surfaces hydrographiques BD TOPO (WFS Géoplateforme)
"""
import io, json, os, sys
import numpy as np
import requests
from PIL import Image

X0, Y0, X1, Y1 = 351600, 6681300, 358600, 6688300   # emprise Rezé + ~500 m tampon
OUT = "data"
WMS = "https://data.geopf.fr/wms-r"
WFS = "https://data.geopf.fr/wfs/ows"
S = requests.Session()


def wms(layer, fmt, bbox, w, h):
    p = dict(SERVICE="WMS", VERSION="1.3.0", REQUEST="GetMap", LAYERS=layer, STYLES="",
             CRS="EPSG:2154", BBOX=",".join(map(str, bbox)), WIDTH=w, HEIGHT=h, FORMAT=fmt)
    r = S.get(WMS, params=p, timeout=120)
    r.raise_for_status()
    if "xml" in r.headers.get("content-type", ""):
        raise RuntimeError(r.text[:500])
    return r.content


def tiled(layer, fmt, res, tile_px, decode):
    """Assemble une mosaïque de tuiles WMS (ligne 0 = nord)."""
    span = tile_px * res
    nx = int(np.ceil((X1 - X0) / span)); ny = int(np.ceil((Y1 - Y0) / span))
    rows = []
    for j in range(ny):
        row = []
        ytop = Y1 - j * span
        for i in range(nx):
            xl = X0 + i * span
            row.append(decode(wms(layer, fmt, (xl, ytop - span, xl + span, ytop), tile_px, tile_px), tile_px))
            print(f"  {layer[:40]} tuile {j},{i}", flush=True)
        rows.append(np.concatenate(row, axis=1))
    full = np.concatenate(rows, axis=0)
    H = int(round((Y1 - Y0) / res)); W = int(round((X1 - X0) / res))
    return full[:H, :W]


def bil(b, n):
    return np.frombuffer(b, dtype="<f4").reshape(n, n)


def jpg(b, n):
    return np.asarray(Image.open(io.BytesIO(b)).convert("RGB"))


def wfs(typename, out):
    feats, start = [], 0
    while True:
        p = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES=typename,
                 SRSNAME="EPSG:2154", BBOX=f"{X0},{Y0},{X1},{Y1},EPSG:2154",
                 OUTPUTFORMAT="application/json", COUNT=5000, STARTINDEX=start)
        r = S.get(WFS, params=p, timeout=180); r.raise_for_status()
        f = r.json()["features"]; feats += f
        print(f"  {typename}: {len(feats)}", flush=True)
        if len(f) < 5000:
            break
        start += 5000
    json.dump({"type": "FeatureCollection", "features": feats}, open(out, "w"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    what = sys.argv[1:] or ["mnt", "ortho", "wfs"]
    if "mnt" in what:
        mnt = tiled("IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", 2.0, 1750, bil)
        np.save(f"{OUT}/mnt_2m.npy", mnt.astype("f4"))
        print("MNT", mnt.shape, np.nanmin(mnt), np.nanmax(mnt))
    if "ortho" in what:
        o = tiled("ORTHOIMAGERY.ORTHOPHOTOS", "image/jpeg", 1.0, 1750, jpg)
        Image.fromarray(o).save(f"{OUT}/ortho_1m.jpg", quality=92)
        print("ORTHO", o.shape)
    if "wfs" in what:
        wfs("BDTOPO_V3:batiment", f"{OUT}/batiments.geojson")
        wfs("BDTOPO_V3:troncon_hydrographique", f"{OUT}/troncons_hydro.geojson")
        wfs("BDTOPO_V3:surface_hydrographique", f"{OUT}/surfaces_hydro.geojson")
    json.dump({"bbox_l93": [X0, Y0, X1, Y1], "origin_l93": [X0, Y0]}, open(f"{OUT}/meta.json", "w"))
