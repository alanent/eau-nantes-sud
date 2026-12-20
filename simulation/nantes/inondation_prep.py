"""Prépare la grille du modèle d'inondation de Nantes Sud-Loire (pas 10 m).

    python simulation/nantes/inondation_prep.py      ->  data/crues/grille.npz

  z      : terrain LiDAR HD (MNT 2 m moyenné), m NGF-IGN69
  loire  : cellules de la Loire (niveau imposé = marée + crue)
  imp    : part imperméable de la cellule (bâti + voirie, CoSIA IGN)
  bati   : part bâtie (les bâtiments freinent l'écoulement)
  sevre  : cellules d'entrée de la Sèvre Nantaise (débit amont imposé)
  vertou : cellule de la station Vigicrues de Vertou (zéro d'échelle 3,33 m NGF)
  anne   : cellule de la station Loire à Nantes – pont Anne de Bretagne (zéro −3,21 m NGF)
"""
import io, json, sys, numpy as np, requests
from PIL import Image
from scipy import ndimage
from shapely.geometry import shape, box, Point
from shapely.ops import unary_union
from pyproj import Transformer
import rasterio.features as rf
from rasterio.transform import from_origin

X0, Y0, X1, Y1 = 344000, 6677000, 366000, 6692000
DX = 10.0
W, H = int((X1 - X0) / DX), int((Y1 - Y0) / DX)
TR = from_origin(X0, Y1, DX, DX)
k = int(DX / 2)

EX = json.load(open("data/grand/meta.json"))["bbox_l93"]
m2 = np.load("data/grand/mnt_2m.npy", mmap_mode="r")
r0, c0 = int((EX[3] - Y1) / 2), int((X0 - EX[0]) / 2)
blk = np.asarray(m2[r0:r0 + H * k, c0:c0 + W * k], dtype="f4").reshape(H, k, W, k)
z = np.nanmean(blk, (1, 3))
zmin = np.nanmin(blk, (1, 3))
del blk
# les petits rus font moins de 10 m : on garde le fond du lit là où le réseau d'écoulement passe
acc = np.load("data/grand/acc_5m.npy", mmap_mode="r")          # cellules 5 m amont
ra0, ca0 = int((EX[3] - Y1) / 5), int((X0 - EX[0]) / 5)
a = np.asarray(acc[ra0:ra0 + H * 2, ca0:ca0 + W * 2], dtype="f4").reshape(H, 2, W, 2).max((1, 3))
lit = a * 25 > 0.05e6                                            # > 5 ha drainés
z = np.where(lit, 0.5 * z + 0.5 * zmin, z).astype("f4")
z = np.nan_to_num(z, nan=float(np.nanmedian(z)))
print("grille", W, H, "lit", lit.mean().round(3))

# ---- Loire : surfaces BD TOPO dont le cours d'eau s'appelle Loire, + eau CoSIA connexe
d = json.load(open("data/grand/surfaces_hydro.geojson"))
dom = box(X0, Y0, X1, Y1)
geoms = [shape(f["geometry"]) for f in d["features"]
         if "Loire" in str(f["properties"].get("cpx_toponyme_de_cours_d_eau"))
         or "Loire" in str(f["properties"].get("cpx_toponyme_d_entite_de_transition"))]
lo = unary_union(geoms).intersection(dom)
loire = rf.rasterize([(lo, 1)], out_shape=(H, W), transform=TR, fill=0).astype(bool)
loire = ndimage.binary_erosion(loire, iterations=1) | ndimage.binary_opening(loire, iterations=2)
print("Loire", loire.sum(), "cellules")

# ---- occupation du sol CoSIA (IGN) : bâti et surfaces imperméables
BAT, IMP = np.array([206, 112, 121]), np.array([166, 170, 183])
imp = np.zeros((H, W), "f4"); bati = np.zeros((H, W), "f4")
T = 2000                                                      # tuiles de 2 km à 2 m
for ty in range(int((Y1 - Y0) / T)):
    for tx in range(int((X1 - X0) / T)):
        bb = (X0 + tx * T, Y1 - (ty + 1) * T, X0 + (tx + 1) * T, Y1 - ty * T)
        p = dict(SERVICE="WMS", REQUEST="GetMap", VERSION="1.3.0", LAYERS="IGNF_COSIA_2024-2026", STYLES="",
                 CRS="EPSG:2154", BBOX=",".join(map(str, bb)), WIDTH=1000, HEIGHT=1000, FORMAT="image/png")
        for _ in range(4):
            try:
                img = np.asarray(Image.open(io.BytesIO(requests.get("https://data.geopf.fr/wms-r", params=p, timeout=120).content)).convert("RGB")).astype("i2"); break
            except Exception as e: print("retry", e)
        b_ = (np.abs(img - BAT).sum(-1) < 12).astype("f4"); i_ = (np.abs(img - IMP).sum(-1) < 12).astype("f4")
        n = int(T / DX); f = 1000 // n
        sl = (slice(ty * n, (ty + 1) * n), slice(tx * n, (tx + 1) * n))
        bati[sl] = b_.reshape(n, f, n, f).mean((1, 3)); imp[sl] = np.clip(bati[sl] + i_.reshape(n, f, n, f).mean((1, 3)), 0, 1)
    print("CoSIA ligne", ty + 1, "/", int((Y1 - Y0) / T), flush=True)
print("imperméable %.1f %%, bâti %.1f %%" % (imp.mean() * 100, bati.mean() * 100))

# ---- Sèvre Nantaise : entrée à la limite est du domaine
d = json.load(open("data/grand/troncons_nommes.geojson"))
sev = unary_union([shape(f["geometry"]) for f in d["features"] if "Sèvre Nantaise" in str(f["properties"])])
edge = box(X1 - 3 * DX, Y0, X1, Y1).intersection(sev)
sevre = rf.rasterize([(edge.buffer(25), 1)], out_shape=(H, W), transform=TR, fill=0).astype(bool) if not edge.is_empty else np.zeros((H, W), bool)
print("entrée Sèvre", sevre.sum(), "cellules", edge.bounds if not edge.is_empty else None)

t = Transformer.from_crs(4326, 2154, always_xy=True)
def cell(x, y): return int((Y1 - y) / DX), int((x - X0) / DX)
st = json.load(open("data/crues/stations.json")) if False else None
vertou = cell(*t.transform(-1.4717, 47.1724))
anne = cell(*t.transform(-1.5603, 47.2071))
np.savez_compressed("data/crues/grille.npz", z=z, loire=loire, imp=imp, bati=bati, sevre=sevre, lit=lit,
                    vertou=np.array(vertou), anne=np.array(anne), bbox=np.array([X0, Y0, X1, Y1]), dx=DX)
print("ok", vertou, anne)
