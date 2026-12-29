"""Images satellite et cartes de l'air pour le chantier « bien vivre » (docs/JUMEAU_BIEN_VIVRE.md).

Seule la fenêtre de Nantes est lue, sans compte, depuis Microsoft Planetary Computer :
  Landsat 8 et 9 (USGS, NASA)  température de surface et réflectances, 30 m, vers 13 h
  MODIS Terra et Aqua (NASA)   température de surface la nuit, 1 km
  Sentinel-2 (Copernicus)      réflectances, lues à 20 m
Cartes annuelles de l'air 2025 : Air Pays de la Loire, https://data.airpl.org

Les dates mises de côté dans tests/simulation/canicule.json vont dans « scelle/ » : ce script n'affiche aucune de leurs valeurs.

  .venv/bin/python -I telechargement/satellites_chaleur.py [landsat] [modis] [sentinel] [air]
"""
import json, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, rasterio
from rasterio.windows import from_bounds, Window
from rasterio.warp import transform_bounds
R = Path(__file__).resolve().parents[1]; S = R / "data/jumeau/canicule"; PC = "https://planetarycomputer.microsoft.com/api"
NANTES = (349000, 6681000, 363000, 6699000); METRO = tuple(json.load(open(R / "data/nm/meta.json"))["bbox_l93"]); AGENT = {"User-Agent": "Mozilla/5.0 (lecture de donnees ouvertes)", "Content-Type": "application/json"}
VUES, SCELLEES = ("2018-07-15", "2022-07-18", "2025-07-10", "2026-07-05"), ("2022-07-10", "2022-08-11", "2023-08-22", "2026-07-21", "2026-07-29")
BANDES = {"lwir11": METRO, "qa_pixel": METRO, "blue": NANTES, "red": NANTES, "nir08": NANTES, "swir16": NANTES, "swir22": NANTES}
jetons = {}


def lit(u, corps=None):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, corps and json.dumps(corps).encode(), AGENT), timeout=60).read()
        except Exception as e:
            if k == 3: raise
            time.sleep(2 + 4 * k)


def signe(u):
    """Jeton de lecture public, sans compte, par conteneur."""
    q = urllib.parse.urlparse(u); k = q.netloc.split(".")[0] + "/" + q.path.split("/")[1]
    if k not in jetons: jetons[k] = json.loads(lit(f"{PC}/sas/v1/token/{k}"))["token"]
    return u + "?" + jetons[k]


def cherche(coll, dates, **q):
    b = transform_bounds(2154, 4326, *NANTES); return json.loads(lit(f"{PC}/stac/v1/search", {"collections": [coll], "bbox": b, "datetime": dates, "limit": 200, **q}))["features"]


def fenetre(u, boite, pas=1):
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=4, GDAL_HTTP_RETRY_DELAY=2), rasterio.open("/vsicurl/" + u) as d:
        w = from_bounds(*transform_bounds(2154, d.crs, *boite), d.transform); x, y = max(0, int(w.col_off)), max(0, int(w.row_off)); w = Window(x, y, min(d.width, int(w.col_off + w.width) + 1) - x, min(d.height, int(w.row_off + w.height) + 1) - y); f = (round(w.height / pas), round(w.width / pas))
        a = d.read(1, window=w, out_shape=f, resampling=rasterio.enums.Resampling.average if pas > 1 else rasterio.enums.Resampling.nearest); t = d.window_transform(w); return a, np.array(t * t.scale(w.width / f[1], w.height / f[0]))[:6], d.crs.to_wkt()


def range_(nom, scelle, **q): p = S / ("scelle" if scelle else "vu"); p.mkdir(parents=True, exist_ok=True); np.savez_compressed(p / nom, **q); return (p / nom).stat().st_size


def landsat():
    for d in VUES + SCELLEES:
        l = [i for i in cherche("landsat-c2-l2", f"{d}T00:00:00Z/{d}T23:59:59Z") if i["id"].startswith(("LC08_L2SP_201027", "LC09_L2SP_201027"))]
        if len(l) != 1: print("Landsat", d, ":", len(l), "image"); continue
        o = {"heure": l[0]["properties"]["datetime"], "id": l[0]["id"]}
        with ThreadPoolExecutor(4) as e:
            for b, (a, t, c) in zip(BANDES, e.map(lambda b: fenetre(signe(l[0]["assets"][b]["href"]), BANDES[b]), BANDES)): o[b], o[b + "_t"], o["crs"] = a, t, c
        print("Landsat", d, o["heure"], range_(f"landsat_{d}.npz", d in SCELLEES, **o) // 1024, "Ko", "(scellée)" if d in SCELLEES else "", flush=True)


def modis():
    for dates, sc in (("2022-07-11/2022-07-20", 0), ("2026-06-20/2026-06-27", 0), ("2026-07-04/2026-07-14", 0), ("2022-08-01/2022-08-31", 1), ("2025-06-01/2025-06-30", 1), ("2026-08-01/2026-08-31", 1)):
        a, b = dates.split("/"); l = [i for i in cherche("modis-11A1-061", f"{a}T00:00:00Z/{b}T23:59:59Z") if ".h17v04." in i["id"] and a <= i["properties"]["start_datetime"][:10] <= b]
        def un(i): return i, {k: fenetre(signe(i["assets"][k]["href"]), METRO) for k in ("LST_Night_1km", "QC_Night", "Night_view_time", "Night_view_angl")}
        o = {}; signe(l[0]["assets"]["QC_Night"]["href"])
        with ThreadPoolExecutor(5) as e:
            for i, q in e.map(un, l):
                n = i["properties"]["start_datetime"][:10] + ("_terra" if i["id"].startswith("MOD") else "_aqua")
                for k, (v, t, c) in q.items(): o[f"{n}_{k}"], o["t"], o["crs"] = v, t, c
        print("MODIS", dates, len(l), "nuits,", range_(f"modis_{a}.npz", sc, **o) // 1024, "Ko", "(scellées)" if sc else "", flush=True)


def sentinel():
    l = sorted((i for i in cherche("sentinel-2-l2a", "2026-07-03T00:00:00Z/2026-07-06T23:59:59Z") if i["properties"]["eo:cloud_cover"] < 1), key=lambda i: i["properties"]["datetime"]); print("Sentinel-2 :", *(i["id"] for i in l), sep="\n  ")
    for i in l:
        try: a = {b: fenetre(signe(i["assets"][b]["href"]), NANTES, 2 if b in ("B02", "B03", "B04", "B08") else 1) for b in ("B02", "B03", "B04", "B08", "B11", "B12")}
        except Exception as e: print("  écartée :", e); continue
        if (a["B04"][0] == 0).mean() > .01: print("  incomplète", i["id"]); continue
        o = {k: v[0] for k, v in a.items()}; o.update({k + "_t": v[1] for k, v in a.items()}); print("Sentinel-2", i["properties"]["datetime"], range_("sentinel2_2026-07.npz", 0, **o, crs=a["B04"][2], heure=i["properties"]["datetime"], id=i["id"]) // 1024, "Ko"); return


def air():
    p = S / "air"; p.mkdir(parents=True, exist_ok=True); b = METRO
    for n in ("NO2_Moy", "PM25_Moy", "NO2_PercJ95"):
        q = urllib.parse.urlencode([("service", "WCS"), ("version", "2.0.1"), ("request", "GetCoverage"), ("coverageId", COUCHE % n), ("format", "image/tiff"), ("subset", f"X({b[0]},{b[2]})"), ("subset", f"Y({b[1]},{b[3]})")])
        d = lit("https://data.airpl.org/geoserver/ows?" + q)
        if d[:2] not in (b"II", b"MM"): print("air", n, "refusé :", d[:300]); continue
        (p / f"2025_{n}.tif").write_bytes(d)
        with rasterio.open(p / f"2025_{n}.tif") as t: print("air", n, len(d) // 1024, "Ko", t.width, "x", t.height, t.crs, t.res, t.nodata)


COUCHE = "mod_pays_de_la_loire_2025_%s"
if __name__ == "__main__":
    for f in sys.argv[1:] or ("landsat", "modis", "sentinel", "air"): globals()[f]()
