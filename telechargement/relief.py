"""Relief de la France métropolitaine (Corse comprise) à la résolution voulue, depuis le service de l'IGN.

    RES=100 python telechargement/relief.py        ->  data/france/mnt_100m.npy (float32, mètres NGF, NaN en mer et hors de France)

Le service WMS de la Géoplateforme (couche ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES, RGE ALTI) rend directement une grille
d'altitudes (format BIL 32 bits) à la résolution demandée : rien à télécharger à pleine résolution. Requêtes de 4 000 px
au plus, 4 en parallèle, reprises si elles échouent ; les dalles déjà reçues sont gardées (data/france/dalles_<RES>m).
"""
import os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
RES = int(os.environ.get("RES", 250)); X0, Y0, X1, Y1 = 96000, 6036000, 1248000, 7128000      # emprise Lambert-93, 1 152 × 1 092 km
W, H = (X1 - X0) // RES, (Y1 - Y0) // RES; T = 4000; D = f"data/france/dalles_{RES}m"; os.makedirs(D, exist_ok=True)
URL = ("https://data.geopf.fr/wms-r?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES&STYLES="
       "&CRS=EPSG:2154&FORMAT=image/x-bil;bits=32&BBOX={},{},{},{}&WIDTH={}&HEIGHT={}")
def dalle(ij):
    i, j = ij; f = f"{D}/{i}_{j}.npy"
    h, w = min(T, H - i), min(T, W - j)
    if os.path.exists(f): return f
    bb = (X0 + j * RES, Y1 - (i + h) * RES, X0 + (j + w) * RES, Y1 - i * RES)
    for essai in range(6):
        try:
            b = urllib.request.urlopen(urllib.request.Request(URL.format(*bb, w, h), headers={"User-Agent": "etude-hydrologie-opendata"}), timeout=600).read()
            if len(b) != 4 * w * h: raise ValueError(b[:200])
            np.save(f + ".tmp.npy", np.frombuffer(b, "<f4").reshape(h, w)); os.replace(f + ".tmp.npy", f); return f
        except Exception as e: print("  dalle", i, j, "nouvel essai", type(e).__name__, flush=True); time.sleep(10 * (essai + 1))
    raise RuntimeError(f"dalle {i} {j}")
t0 = time.time(); L = [(i, j) for i in range(0, H, T) for j in range(0, W, T)]
print(f"{W} × {H} cases de {RES} m, {len(L)} dalles", flush=True)
with ThreadPoolExecutor(4) as ex:
    for k, f in enumerate(ex.map(dalle, L)): print(f"  {k + 1}/{len(L)}  {time.time() - t0:.0f} s", flush=True)
z = np.lib.format.open_memmap(f"data/france/mnt_{RES}m.npy", "w+", "f4", (H, W))
for i, j in L:
    b = np.load(f"{D}/{i}_{j}.npy"); z[i:i + b.shape[0], j:j + b.shape[1]] = np.where(b > -30, b, np.nan)      # -99999 = mer et étranger (bords mêlés)
z.flush(); v = z[np.isfinite(z)]
print(f"ok {time.time() - t0:.0f} s · terre {v.size * RES * RES / 1e6:,.0f} km² · altitude {v.min():.1f} à {v.max():.0f} m", flush=True)
