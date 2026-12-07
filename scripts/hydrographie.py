"""Analyse hydrographique de la zone étendue (data/ext).

- MNT 5 m conditionné (cours d'eau BD TOPO brûlés), D8, accumulation
- réseau de talwegs vectorisé (pysheds.extract_river_network)
- noms des cours d'eau : BD TOPO + OpenStreetMap (appariement géométrique)
- bassins versants des cours d'eau nommés (niveau principal et sous-bassins)
- grands bassins : Loire / Sèvre Nantaise / sortie sud (Ognon – lac de Grand-Lieu)
Sorties dans data/ext/.
"""
import json, re, unicodedata
import numpy as np, rasterio
if not hasattr(np, "in1d"): np.in1d = np.isin
from rasterio.transform import from_origin
from rasterio.features import rasterize
from shapely.geometry import shape, LineString, mapping, Point
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree
from scipy import ndimage
from pysheds.grid import Grid
from pyproj import Transformer

import os, sys
D = os.environ.get("HYDRO_DIR", "data/ext")              # HYDRO_DIR=data/grand pour la grande vue
X0, Y0, X1, Y1 = json.load(open(f"{D}/meta.json"))["bbox_l93"]
RES = 5.0
m2 = np.load(f"{D}/mnt_2m.npy")
bad = m2 < -100                                   # no-data LiDAR : plus proche voisin valide
if bad.any():
    _, (ii, jj) = ndimage.distance_transform_edt(bad, return_indices=True); m2 = m2[ii, jj]
    np.save(f"{D}/mnt_2m.npy", m2)
mnt = ndimage.zoom(m2, 2 / RES, order=1).astype("f4")
H, W = mnt.shape
tr = from_origin(X0, Y1, RES, RES)
troncons = [f for f in json.load(open(f"{D}/troncons_hydro.geojson"))["features"] if f["geometry"]]
surfaces = [f for f in json.load(open(f"{D}/surfaces_hydro.geojson"))["features"] if f["geometry"]]

# ---------- noms : BD TOPO + OSM
def norm(n):
    n = n.strip()
    n = re.sub(r"^(Fleuve|Rivière) ", "", n)
    n = re.sub(r"^(l'|la |le |les )", lambda m: m.group(1).capitalize(), n)
    n = {"L'Îlette": "L'Ilette", "Ruisseau l'Illette": "L'Ilette", "La Chèzine": "La Chézine", "L'Erdre": "L'Erdre", "Ruisseau l'Illette": "L'Ilette", "la Loire": "La Loire", "la Sèvre Nantaise": "La Sèvre Nantaise",
         "La Jaguère": "Ruisseau de la Jaguère", "Ruisseau la Goulaine": "La Goulaine"}.get(n, n)
    return n[0].upper() + n[1:]

t = Transformer.from_crs(4326, 2154, always_xy=True)
osm = []
try:
    for e in json.load(open(f"{D}/osm_waterways.json"))["elements"]:
        if e["tags"].get("waterway") in ("dock", "boatyard", "fish_pass", "dam", "weir"):
            continue
        xs, ys = t.transform([p["lon"] for p in e["geometry"]], [p["lat"] for p in e["geometry"]])
        if len(xs) > 1:
            osm.append((norm(e["tags"]["name"]), LineString(zip(xs, ys)), e["tags"]["waterway"]))
except (FileNotFoundError, KeyError, json.JSONDecodeError):
    print("OSM indisponible : noms BD TOPO seuls")
# noms officiels BD TOPAGE (Sandre) : même traitement que OSM
try:
    for f in json.load(open(f"{D}/topage_CoursEau_FXX.geojson"))["features"]:
        n = f["properties"].get("TopoOH")
        if not n or not f["geometry"]: continue
        g = shape(f["geometry"])
        for L in (g.geoms if g.geom_type == "MultiLineString" else [g]):
            osm.append((norm(n), LineString([c[:2] for c in L.coords]), "stream"))
except FileNotFoundError:
    pass
tree = STRtree([g.buffer(30) for _, g, _ in osm]) if osm else None

named = {}
for f in troncons:
    g = shape(f["geometry"]); g2 = LineString([c[:2] for c in g.coords]) if g.geom_type == "LineString" else g
    n = f["properties"].get("cpx_toponyme_de_cours_d_eau")
    n = norm(n) if n else None
    if n is None and tree is not None:
        best, frac = None, 0
        for i in tree.query(g2):
            fr = g2.intersection(tree.geometries[i]).length / max(g2.length, 1)
            if fr > frac: best, frac = osm[i][0], fr
        if frac > 0.6: n = best
    f["properties"]["nom"] = n
    if n: named.setdefault(n, []).append(g2)
# cours d'eau OSM absents de la BD TOPO : on garde leur tracé
bd_union = unary_union([LineString([c[:2] for c in shape(f["geometry"]).coords]) if f["geometry"]["type"] == "LineString"
                        else shape(f["geometry"]) for f in troncons]).buffer(25)
osm_only = []
for n, g, ww in osm:
    rest = g.difference(bd_union)
    if rest.length > 150 and ww in ("stream", "river", "drain", "ditch", "canal"):
        osm_only.append({"type": "Feature", "properties": {"nom": n, "waterway": ww}, "geometry": mapping(rest)})
        named.setdefault(n, []).append(rest)
json.dump({"type": "FeatureCollection", "features": troncons}, open(f"{D}/troncons_nommes.geojson", "w"), ensure_ascii=False)
json.dump({"type": "FeatureCollection", "features": osm_only}, open(f"{D}/osm_complements.geojson", "w"), ensure_ascii=False)
print(f"{len(named)} cours d'eau nommés :", ", ".join(sorted(named)))

# ---------- MNT conditionné, D8, accumulation
streams = rasterize([(shape(f["geometry"]), 1) for f in troncons], out_shape=(H, W), transform=tr, all_touched=True)
with rasterio.open(f"{D}/mnt_burn_5m.tif", "w", driver="GTiff", width=W, height=H, count=1, dtype="float32",
                   crs="EPSG:2154", transform=tr, nodata=-9999) as dst:
    dst.write(mnt - 3.0 * streams, 1)
grid = Grid.from_raster(f"{D}/mnt_burn_5m.tif")
dem = grid.resolve_flats(grid.fill_depressions(grid.fill_pits(grid.read_raster(f"{D}/mnt_burn_5m.tif"))))
fdir = grid.flowdir(dem); acc = grid.accumulation(fdir)
A = np.asarray(acc, "f4"); np.save(f"{D}/acc_5m.npy", A)
net = grid.extract_river_network(fdir, acc > 30_000 / 25)     # talwegs > 3 ha
for f in net["features"]:
    cs = f["geometry"]["coordinates"]; xe, ye = cs[-1]
    r, c = min(int((Y1 - ye) / RES), H - 1), min(int((xe - X0) / RES), W - 1)
    f["properties"] = {"km2": float(A[r, c] * RES * RES / 1e6)}
json.dump(net, open(f"{D}/talwegs.geojson", "w"))
print("talwegs :", len(net["features"]))
if os.environ.get("RESEAU_SEUL"): sys.exit()                # noms + talwegs seulement

# ---------- lit majeur permanent (Loire, Sèvre) : grandes surfaces en eau
eau = rasterize([(shape(f["geometry"]), 1) for f in surfaces], out_shape=(H, W), transform=tr) > 0
lab, nl = ndimage.label(eau); sz = ndimage.sum(eau, lab, range(1, nl + 1))
lit = np.isin(lab, 1 + np.where(sz * RES * RES > 100_000)[0])
sevre_m = rasterize([(g.buffer(80), 1) for g in named.get("La Sèvre Nantaise", [])], out_shape=(H, W), transform=tr) > 0

# ---------- grands bassins : terminal de chaque cellule (saut de pointeurs)
fd = np.asarray(fdir)
dmap = {64: (-1, 0), 128: (-1, 1), 1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1)}
rr, cc = np.indices((H, W)); nr, nc = rr.copy(), cc.copy()
for code, (dr, dc) in dmap.items():
    m = fd == code; nr[m] += dr; nc[m] += dc
out = (nr < 0) | (nr >= H) | (nc < 0) | (nc >= W)
idx = np.arange(H * W).reshape(H, W)
down = np.where(out | lit, idx, np.clip(nr, 0, H - 1) * W + np.clip(nc, 0, W - 1)).ravel()
for _ in range(32):
    down = down[down]
tr_, tc_ = np.divmod(down.reshape(H, W), W)
GB = np.zeros((H, W), "i1")
GB[lit[tr_, tc_] & ~sevre_m[tr_, tc_]] = 1                      # Loire
GB[lit[tr_, tc_] & sevre_m[tr_, tc_]] = 2                       # Sèvre Nantaise
GB[~lit[tr_, tc_] & (tr_ >= H - 2)] = 3                         # sortie sud → Ognon / Grand-Lieu
GB[(GB == 0) & ~lit[tr_, tc_]] = 4                              # autres bords (hors zone)
# Référence officielle : bassins versants topographiques BD TOPAGE (Sandre), regroupés
SANDRE = [("LA LOIRE", 1), ("SEVRE NANTAISE", 2), ("GRANDE MAINE", 2), ("BOULOGNE", 3), ("ERDRE", 4),
          ("GOULAINE", 5), ("ACHENEAU DU TENU", 1)]
shp = []
for f in json.load(open(f"{D}/topage_BassinVersantTopographique_FXX.geojson"))["features"]:
    nm = f["properties"]["TopoOH"]
    k = next((v for key, v in SANDRE if key in nm), 0)
    if k: shp.append((shape(f["geometry"]), k))
GB = rasterize(shp, out_shape=(H, W), transform=tr).astype("i1")
np.save(f"{D}/grands_bv_5m.npy", GB)
VERS = {0: "?", 1: "Loire", 2: "Sèvre Nantaise", 3: "lac de Grand-Lieu", 4: "Erdre", 5: "Goulaine"}

# ---------- bassins des cours d'eau nommés
skip = {"La Loire", "La Sèvre Nantaise", "Canal Saint-Félix", "Canal de Goulaine"}
cands = []
for n, geoms in named.items():
    if n in skip or n.startswith("La Loire") or n.startswith("Cale"): continue
    m = rasterize([(g, 1) for g in geoms if not g.is_empty], out_shape=(H, W), transform=tr, all_touched=True).astype(bool)
    m[:12, :] = m[-12:, :] = m[:, :12] = m[:, -12:] = False
    if m.sum() < 20: continue
    a = np.where(m, A, -1)
    for flat in np.argsort(a.ravel())[::-1][:40]:
        r, c = divmod(int(flat), W)
        x, y = X0 + (c + .5) * RES, Y1 - (r + .5) * RES
        catch = np.asarray(grid.catchment(x=x, y=y, fdir=fdir, xytype="coordinate")).astype(bool)
        if catch.sum() > 400: break
    else:
        continue
    if catch.sum() * RES * RES < 300_000: continue          # < 0,3 km² : non retenu
    cands.append((int(catch.sum()), n, x, y, catch))
cands.sort(key=lambda t: -t[0])
RECEPT = {}
for rn in ("La Loire", "La Sèvre Nantaise", "L'Erdre", "La Goulaine", "L'Ognon", "La Boulogne", "L'Acheneau"):
    gs = [g for g in named.get(rn, []) if not g.is_empty] + [g for n2, gg in named.items() if n2.startswith(rn + " -") for g in gg]
    if gs: RECEPT[rn] = unary_union(gs)
loire_eau = unary_union([shape(f["geometry"]) for f in surfaces]).buffer(0)


def recepteur(n, x, y, catch):
    """Cours d'eau récepteur : le plus proche de l'exutoire (≤ 400 m), sinon bassin Sandre majoritaire."""
    p = Point(x, y); best, dmin = None, 400
    for rn, g in RECEPT.items():
        if rn == n: continue
        d = g.distance(p)
        if d < dmin: best, dmin = rn, d
    if best:
        return {"La Loire": "Loire", "La Sèvre Nantaise": "Sèvre Nantaise"}.get(best, best)
    return VERS[int(np.bincount(GB[catch].ravel(), minlength=6).argmax())]
top = np.zeros((H, W), "i2"); sub = np.zeros((H, W), "i2"); info = {}
for k, (s, n, x, y, catch) in enumerate(cands, 1):          # du plus grand au plus petit : bassins de premier niveau
    new = catch & (top == 0)
    lvl = 1 if new.sum() > 0.8 * s else 2
    if lvl == 1: top[new] = k
    info[k] = {"nom": n, "km2": round(s * RES * RES / 1e6, 2), "exutoire": [round(x), round(y)], "niveau": lvl,
               "vers": recepteur(n, x, y, catch)}
for k, (s, n, x, y, catch) in sorted(enumerate(cands, 1), key=lambda t: t[1][0]):   # du plus petit au plus grand
    sub[catch & (sub == 0)] = k
np.save(f"{D}/bv_top_5m.npy", top); np.save(f"{D}/bv_sub_5m.npy", sub)
json.dump(info, open(f"{D}/bv_info.json", "w"), ensure_ascii=False, indent=1)
for k, v in info.items():
    print(f"  {v['nom']:32s} {v['km2']:6.2f} km²  niveau {v['niveau']}  → {v['vers']}")
