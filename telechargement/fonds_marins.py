"""Fonds marins au pas de 100 m :  python telechargement/fonds_marins.py  ->  data/france/fonds_marins_100m.npz

Source : EMODnet Bathymetry, modèle numérique des fonds des mers d'Europe (1/16 de minute d'arc, soit 115 m), demandé par son
service WCS en dalles de 2° × 2° à demi-résolution (230 m), sans rien garder sur le disque. Chaque dalle est reprojetée en
Lambert-93 sur la grille de la France. Résultat : la profondeur en mètres, négative en mer et nulle sur terre. Elle ne sert
qu'au dessin de la mer (teinte et ombrage des fonds).
"""
import os, ssl, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from rasterio.io import MemoryFile
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject, transform_bounds
RES = 100; X0, Y0, X1, Y1 = 96000, 6036000 - 75000, 1248000, 7128000 + 30000; W, H = (X1 - X0) // RES, (Y1 - Y0) // RES; t0 = time.time(); PAS = 2
# le cadre de la carte : la grille de la France (relief, écoulements), avec 75 km de plus au sud et 30 au nord
URL = ("https://ows.emodnet-bathymetry.eu/wcs?service=WCS&version=2.0.1&request=GetCoverage&CoverageId=emodnet__mean&format=image/tiff"
       "&subset=Lat({},{})&subset=Long({},{})&scaleFactor=0.5")
TLS = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE", "/etc/ssl/cert.pem"))      # certificats du système, proxy d'entreprise compris
dalles = []
for lat in range(38, 54, PAS):
    for lon in range(-8, 12, PAS):
        b = transform_bounds(4326, 2154, lon, lat, lon + PAS, lat + PAS, densify_pts=21)
        if b[2] > X0 and b[0] < X1 and b[3] > Y0 and b[1] < Y1: dalles.append((lat, lon, b))
def lit(d):
    lat, lon, b = d
    for essai in range(4):
        try:
            with urllib.request.urlopen(URL.format(lat, lat + PAS, lon, lon + PAS), timeout=180, context=TLS) as r: octets = r.read()
            if octets[:2] not in (b"II", b"MM"): raise ValueError("réponse qui n'est pas une image : " + octets[:120].decode("utf8", "replace"))
            with MemoryFile(octets) as m, m.open() as s: return d, s.read(1).astype("f4"), s.transform
        except Exception as e: err = e; time.sleep(3 + 4 * essai)
    return d, err, None
z = np.zeros((H, W), "i2"); vu = np.zeros((H, W), bool); rates = []; lues = 0
with ThreadPoolExecutor(4) as ex:
    for (lat, lon, b), a, tr in ex.map(lit, dalles):
        if isinstance(a, Exception): rates.append(f"{lat},{lon}"); print(f"  dalle {lat},{lon} : échec ({type(a).__name__} {str(a)[:90]})", flush=True); continue
        j0 = max(int((b[0] - X0) // RES), 0); j1 = min(int(np.ceil((b[2] - X0) / RES)), W); i0 = max(int((Y1 - b[3]) // RES), 0); i1 = min(int(np.ceil((Y1 - b[1]) / RES)), H)
        d = np.full((i1 - i0, j1 - j0), np.nan, "f4"); a[~np.isfinite(a) | (a < -12000)] = np.nan
        reproject(a, d, src_transform=tr, src_crs=4326, dst_transform=from_origin(X0 + j0 * RES, Y1 - i0 * RES, RES, RES), dst_crs=2154, resampling=Resampling.bilinear,
                  src_nodata=np.nan, dst_nodata=np.nan)
        ok = np.isfinite(d); z[i0:i1, j0:j1][ok] = np.round(np.minimum(d[ok], 0)).astype("i2"); vu[i0:i1, j0:j1] |= ok; lues += 1
        if lues % 10 == 0: print(f"  {lues} dalles sur {len(dalles)} · {time.time() - t0:.0f} s", flush=True)
if rates: raise SystemExit(f"{len(rates)} dalles manquent ({' ; '.join(rates)}) : rien n'est écrit")
np.savez_compressed(f"data/france/fonds_marins_{RES}m.npz", z=z)
print(f"ok {lues} dalles · profondeur jusqu'à {z.min()} m · {(z < 0).mean() * 100:.0f} % de la grille en mer · {(~vu).mean() * 100:.1f} % sans donnée · {time.time() - t0:.0f} s")
