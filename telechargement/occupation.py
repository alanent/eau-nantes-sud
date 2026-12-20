"""Occupation du sol du cadre de la carte (la France et ses voisins) au pas de 100 m :  python telechargement/occupation.py  ->  data/france/occsol_100m.npz

Source : ESA WorldCover 2021 (10 m, CC BY 4.0), lu à distance dans ses dalles de 3° × 3° à demi-résolution (20 m), sans rien
télécharger sur le disque. Chaque dalle est reprojetée en Lambert-93 sur une grille de 25 m, puis on compte, dans chaque cellule
de 100 m (16 points), la part de chaque milieu. Résultat : une couche par milieu, de 0 (absent) à 255 (toute la cellule).

    arbres    forêts et bois                      bati      villes, villages, sols imperméables
    landes    landes, garrigues, maquis           nu        roches, éboulis, sables
    prairies  prairies et pelouses                neige     neiges et glaciers
    cultures  terres cultivées                    eau       eau permanente      ·   humide   marais
"""
import json, os, time
import numpy as np, rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject, transform_bounds
from shapely.geometry import box, shape
RES = 100; X0, Y0, X1, Y1 = 96000, 6036000 - 75000, 1248000, 7128000 + 30000; W, H = (X1 - X0) // RES, (Y1 - Y0) // RES; t0 = time.time()
# le cadre de la carte (voir relief_voisins.py)
MILIEUX = {"arbres": (10,), "landes": (20,), "prairies": (30,), "cultures": (40,), "bati": (50,), "nu": (60, 100), "neige": (70,), "eau": (80,), "humide": (90, 95)}
URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{}_Map.tif"
CADRE = box(X0, Y0, X1, Y1)
cnt = {m: np.zeros((H, W), "u1") for m in MILIEUX}; tot = np.zeros((H, W), "u1"); F = 4; P = RES // F; rates = 0   # 16 points de 25 m par cellule
# le fichier de certificats du système (proxy d'entreprise compris) : rasterio impose sinon celui de certifi par GDAL_CURL_CA_BUNDLE
ENV = dict(GDAL_CURL_CA_BUNDLE=os.environ.get("SSL_CERT_FILE", "/etc/ssl/cert.pem"), GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_MULTIRANGE="YES", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", VSI_CACHE="TRUE", GDAL_CACHEMAX=1024)
for lat in range(39, 52, 3):
    for lon in range(-6, 10, 3):
        b = transform_bounds(4326, 2154, lon, lat, lon + 3, lat + 3, densify_pts=41); bb = box(*b)
        if not CADRE.intersects(bb): continue                        # les dalles de pleine mer n'existent pas : elles sont signalées absentes
        nom = f"N{lat:02d}{'W' if lon < 0 else 'E'}{abs(lon):03d}"
        try:
            with rasterio.Env(**ENV), rasterio.open(URL.format(nom)) as s:
                a = s.read(1, out_shape=(s.height // 2, s.width // 2), resampling=Resampling.nearest); tr = s.transform * s.transform.scale(2, 2)
        except Exception as e: print(f"  {nom} : absente ({type(e).__name__} {str(e)[:90]})", flush=True); rates += 1; continue
        # fenêtre de la dalle dans la grille de la France, calée sur les cellules de 100 m
        j0 = max(int((b[0] - X0) // RES), 0); j1 = min(int(np.ceil((b[2] - X0) / RES)), W); i0 = max(int((Y1 - b[3]) // RES), 0); i1 = min(int(np.ceil((Y1 - b[1]) / RES)), H)
        d = np.zeros(((i1 - i0) * F, (j1 - j0) * F), "u1")
        reproject(a, d, src_transform=tr, src_crs=4326, dst_transform=from_origin(X0 + j0 * RES, Y1 - i0 * RES, P, P), dst_crs=2154, resampling=Resampling.nearest, src_nodata=0, dst_nodata=0)
        del a; blocs = lambda m: m.reshape(i1 - i0, F, j1 - j0, F).sum(axis=(1, 3), dtype="u1")
        tot[i0:i1, j0:j1] += blocs(d > 0)
        for m, codes in MILIEUX.items(): cnt[m][i0:i1, j0:j1] += blocs(np.isin(d, codes))
        print(f"  {nom} : {time.time() - t0:.0f} s", flush=True); del d
if not tot.any(): raise SystemExit("aucune dalle lue : rien n'est écrit")
n = np.maximum(tot, 1).astype("f4")
np.savez_compressed(f"data/france/occsol_{RES}m.npz", **{m: np.round(c / n * 255).astype("u1") for m, c in cnt.items()})
aire = lambda c: (c / n).sum() * RES * RES / 1e6
print(f"ok {time.time() - t0:.0f} s · " + " · ".join(f"{m} {aire(c):,.0f} km²" for m, c in cnt.items()))
