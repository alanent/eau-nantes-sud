"""Matière de la maquette (cartes/jumeau/) : dalles LiDAR HD brutes et relief à 50 cm de l'IGN, une dalle à la fois.
    .venv/bin/python -I telechargement/lidar_brut.py relief      MNS et MNT des quartiers détaillés, 50 cm → data/jumeau/ile/{MNS,MNT}_nantes.tif
    .venv/bin/python -I telechargement/lidar_brut.py lidar       dalles .copc.laz → data/jumeau/ile/lidar/ (reprend une dalle coupée)
    .venv/bin/python -I telechargement/lidar_brut.py buses       referme dans le MNT les deux fausses tranchées de Rezé
La liste et les adresses viennent du service public de l'IGN ; il limite à une demande par seconde environ."""
import io, json, os, subprocess, sys, time, urllib.parse, urllib.request
sys.path.insert(0, "cartes/jumeau")
import numpy as np, rasterio
from preparer import CADRES, D, dalles

UA = {"User-Agent": "python"}; B = (352000, 6685000, 359000, 6693000)


def lit(u, essais=6):
    for k in range(essais):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
        except Exception as e: print("   attente :", str(e)[:80], flush=True); time.sleep(3 * 2 ** k)
    raise SystemExit("abandon : " + u[:120])


def relief():
    for n in ("MNS", "MNT"):
        f = f"{D}{n}_nantes.tif"; l, h = (B[2] - B[0]) * 2, (B[3] - B[1]) * 2
        a = np.full((h, l), np.nan, "f4"); vieux = f if os.path.exists(f) else f"{D}{n}_ile.tif"      # ce qui est déjà là n'est pas redemandé
        if os.path.exists(f):
            with rasterio.open(f) as r:
                if (r.height, r.width) == (h, l): continue
        if os.path.exists(vieux):
            with rasterio.open(vieux) as r: q = r.bounds; a[int((B[3] - q.top) * 2):int((B[3] - q.bottom) * 2), int((q.left - B[0]) * 2):int((q.right - B[0]) * 2)] = r.read(1)
        for x in range(B[0], B[2], 1000):
            for y in range(B[1], B[3], 1000):
                if np.isfinite(a[(B[3] - y - 500) * 2, (x + 500 - B[0]) * 2]): continue
                u = f"https://data.geopf.fr/wms-r?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=IGNF_LIDAR-HD_{n}_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93&FORMAT=image/geotiff&STYLES=&CRS=EPSG:2154&BBOX={x},{y},{x + 1000},{y + 1000}&WIDTH=2000&HEIGHT=2000"
                with rasterio.open(io.BytesIO(lit(u))) as r: t = r.read(1)
                i, j = (x - B[0]) * 2, (B[3] - y - 1000) * 2; a[j:j + 2000, i:i + 2000] = np.where(t < -100, np.nan, t); print(n, x, y, float(np.nanmin(a[j:j + 2000, i:i + 2000])), flush=True); time.sleep(1.1)
        v = ~np.isfinite(a)
        if v.any(): print("  sans mesure :", round(v.mean() * 100, 2), "%"); a[v] = 2.2 if n == "MNT" else 2.2
        with rasterio.open(f + ".tmp", "w", driver="GTiff", height=h, width=l, count=1, dtype="float32", crs="EPSG:2154", transform=rasterio.transform.from_origin(B[0], B[3], .5, .5), tiled=True, compress="deflate", predictor=3) as r: r.write(a, 1)
        os.rename(f + ".tmp", f)                                 # le nom définitif seulement quand le fichier est complet


# Deux ruisseaux busés à Rezé : l'IGN classe la rue et la voie ferrée « pont » et creuse son sol dessous, alors que c'est du plein. contour à refaire ; axe et demi-largeur : la plateforme, reprise du relief de surface
BUSES = [dict(contour=[(353804.5, 6686392), (353814, 6686392), (353819.5, 6686355.5), (353809, 6686353)], axe=None),
         dict(contour=[(353757, 6685862), (353770, 6685876), (353791, 6685874), (353788, 6685856), (353772, 6685846), (353762, 6685849)], axe=[(353735, 6685835), (353770, 6685856.9), (353805, 6685880)], demi=3.)]


def buses():                                                       # se relance sans dommage : tout vient du bord du contour et du relief de surface
    import shapely
    from scipy import ndimage as ndi
    f = f"{D}MNT_nantes.tif"
    with rasterio.open(f) as r: a = r.read(1); T = r.transform; prof = r.profile
    with rasterio.open(f"{D}MNS_nantes.tif") as s: h = s.read(1)
    for q in BUSES:
        g = shapely.Polygon(q["contour"]); x0, y0, x1, y1 = g.buffer(12).bounds; i0, j0 = int((T.f - y1) * 2), int((x0 - T.c) * 2); w = np.s_[i0:i0 + int((y1 - y0) * 2), j0:j0 + int((x1 - x0) * 2)]; v = a[w].copy(); X, Y = np.meshgrid(T.c + (np.arange(v.shape[1]) + j0 + .5) / 2, T.f - (np.arange(v.shape[0]) + i0 + .5) / 2)
        trou = shapely.contains_xy(g, X, Y)
        if q["axe"]: k = trou & (shapely.distance(shapely.LineString(q["axe"]), shapely.points(X, Y)) < q["demi"]); v[k] = ndi.median_filter(h[w], 5)[k]; trou &= ~k
        u = v[tuple(ndi.distance_transform_edt(trou, return_distances=False, return_indices=True))]
        for s_ in (8, 4, 2, 1, 1): u = np.where(trou, ndi.gaussian_filter(u, s_), v)
        print("buse refermée :", round(float((u - a[w]).max()), 1), "m au plus,", int((np.abs(u - a[w]) > .1).sum() / 4), "m²"); a[w] = u
    with rasterio.open(f + ".tmp", "w", **prof) as r: r.write(a, 1)
    os.rename(f + ".tmp", f)


def seul(f):                                                       # un seul téléchargement à la fois : le second attend que le premier ait fini
    import fcntl
    v = open(f, "w"); fcntl.flock(v, fcntl.LOCK_EX); return v


def lidar():
    os.makedirs(D + "lidar", exist_ok=True); verrou = seul(D + "lidar/.verrou")
    q = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES="IGNF_LIDAR-HD_METADONNEE:metadata", OUTPUTFORMAT="application/json", SRSNAME="EPSG:2154", COUNT="400", CQL_FILTER=f"BBOX(geom,{B[0]},{B[1]},{B[2]},{B[3]},'EPSG:2154')")
    U = [f["properties"]["url_npl"] for f in json.loads(lit("https://data.geopf.fr/wfs/ows?" + urllib.parse.urlencode(q)))["features"]]; os.makedirs(D + "lidar", exist_ok=True); voulu = sorted({d for b in CADRES.values() for d in dalles(b, 60)}); print(len(voulu), "dalles :", *voulu, flush=True)
    for d in voulu:
        u = next(x for x in U if d in x); f = f"{D}lidar/{d}.copc.laz"
        if os.path.exists(f): continue
        r = urllib.request.urlopen(urllib.request.Request(u, headers={**UA, "Range": "bytes=0-9"}), timeout=60); t = int(r.headers["Content-Range"].split("/")[1]); r.close(); time.sleep(1.2); p = f + ".part"
        for k in range(12):
            if os.path.exists(p) and os.path.getsize(p) >= t: break
            subprocess.run(["curl", "-s", "-L", "-C", "-", "--retry", "3", "--speed-limit", "20000", "--speed-time", "40", "-o", p, u]); time.sleep(2)
        if os.path.getsize(p) != t: print("INCOMPLET", d, os.path.getsize(p), t, flush=True); continue
        os.rename(p, f); print(d, round(t / 1e6), "Mo", flush=True)


if __name__ == "__main__": {"relief": relief, "lidar": lidar, "buses": buses}[sys.argv[1]]()
