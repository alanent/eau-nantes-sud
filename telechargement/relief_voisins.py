"""Relief des pays voisins au pas de 100 m :  python telechargement/relief_voisins.py  ->  data/france/mnt_voisins_100m.npz

Le relief de l'IGN s'arrête à la frontière. Pour que les Alpes, les Pyrénées, le Jura et la Forêt-Noire ne soient pas coupés net
sur la carte, on lit le modèle Copernicus GLO-90 (90 m, dalles de 1° × 1° lues à distance, rien n'est gardé sur le disque) et on
le reprojette en Lambert-93 sur la grille de la France. Il ne sert qu'au dessin : les écoulements restent calculés sur l'IGN.
"""
import os, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject, transform_bounds
RES = 100; X0, Y0, X1, Y1 = 96000, 6036000 - 75000, 1248000, 7128000 + 30000; W, H = (X1 - X0) // RES, (Y1 - Y0) // RES; t0 = time.time()
# le cadre de la carte : la grille de la France (relief, écoulements), avec 75 km de plus au sud et 30 au nord
URL = "https://copernicus-dem-90m.s3.amazonaws.com/Copernicus_DSM_COG_30_{0}_DEM/Copernicus_DSM_COG_30_{0}_DEM.tif"
# le fichier de certificats du système (proxy d'entreprise compris) : rasterio impose sinon celui de certifi par GDAL_CURL_CA_BUNDLE
ENV = dict(GDAL_CURL_CA_BUNDLE=os.environ.get("SSL_CERT_FILE", "/etc/ssl/cert.pem"), GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif")
dalles = []
for lat in range(39, 53):
    for lon in range(-8, 12):
        b = transform_bounds(4326, 2154, lon, lat, lon + 1, lat + 1, densify_pts=21)
        if b[2] > X0 and b[0] < X1 and b[3] > Y0 and b[1] < Y1: dalles.append((f"N{lat:02d}_00_{'W' if lon < 0 else 'E'}{abs(lon):03d}_00", b))
def lit(d):
    nom, b = d
    for essai in range(4):
        try:
            with rasterio.Env(**ENV), rasterio.open(URL.format(nom)) as s: return nom, b, s.read(1), s.transform
        except Exception as e:
            if "404" in str(e) or "does not exist" in str(e): return nom, b, None, None      # pleine mer : pas de dalle
            err = e; time.sleep(2 + 3 * essai)
    return nom, b, err, None
z = np.zeros((H, W), "i2"); lues = vides = 0; rates = []
with ThreadPoolExecutor(6) as ex:
    for nom, b, a, tr in ex.map(lit, dalles):
        if a is None: vides += 1; continue
        if isinstance(a, Exception): rates.append(nom); print(f"  {nom} : échec ({type(a).__name__} {str(a)[:80]})", flush=True); continue
        j0 = max(int((b[0] - X0) // RES), 0); j1 = min(int(np.ceil((b[2] - X0) / RES)), W); i0 = max(int((Y1 - b[3]) // RES), 0); i1 = min(int(np.ceil((Y1 - b[1]) / RES)), H)
        d = np.full((i1 - i0, j1 - j0), -32768, "f4")
        reproject(a, d, src_transform=tr, src_crs=4326, dst_transform=from_origin(X0 + j0 * RES, Y1 - i0 * RES, RES, RES), dst_crs=2154, resampling=Resampling.bilinear, dst_nodata=-32768)
        ok = d > -32000; z[i0:i1, j0:j1][ok] = np.round(d[ok]).astype("i2"); lues += 1
        if lues % 20 == 0: print(f"  {lues} dalles · {time.time() - t0:.0f} s", flush=True)
if rates: raise SystemExit(f"{len(rates)} dalles manquent ({', '.join(rates)}) : rien n'est écrit")
np.savez_compressed(f"data/france/mnt_voisins_{RES}m.npz", z=z)
print(f"ok {lues} dalles lues, {vides} en pleine mer · altitudes de {z.min()} à {z.max()} m · {time.time() - t0:.0f} s")
