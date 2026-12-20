"""Écoulements de surface sur toute la France : comblement des cuvettes, direction D8 et surface drainée.

    RES=100 python cartes/france/ecoulements.py   ->  data/france/dir_<RES>m.npy (direction 0-7, -1 = sortie en mer ou à l'étranger)
                                               data/france/acc_<RES>m.npy (surface drainée en km², float32)
    RES=100 CADRE=1 python cartes/france/ecoulements.py   ->  dir_cadre_<RES>m.npy et acc_cadre_<RES>m.npy, sur tout le cadre de la carte

Le mode CADRE calcule l'eau sur le relief de tout le cadre de la carte (voir telechargement/relief_voisins.py) : l'IGN en France, Copernicus
ailleurs, raccordés en biseau comme sur la carte. L'eau coule alors d'un pays à l'autre sans rupture (Alpes, Pyrénées, Jura).

Méthode « priority-flood + epsilon » (Barnes et al., 2014) : on part des bords (côte, frontière) et on remonte en ordre
d'altitude ; une cellule plus basse que celle qui l'atteint est relevée d'un cheveu, si bien que les cuvettes se vident
par leur point de débordement et que les zones plates s'écoulent vers leur exutoire. L'ordre de remontée sert ensuite au
cumul des surfaces (chaque cellule passe après celle qui la reçoit). Tout est compilé par numba : une demi-minute pour
toute la France à 100 m sur un ordinateur portable (3 Go de mémoire).

En France seule, trois corrections aux frontières, là où le relief de l'IGN s'arrête : le lit du Rhin est gravé le long de la frontière
allemande, le Léman devient un exutoire, et l'eau venue de Suisse (Rhin à Bâle, Rhône à Chancy, Doubs après sa boucle
de Saint-Ursanne) est ajoutée à l'aval.
"""
import json, os, sys, time
import numpy as np, numba as nb
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from shapely.geometry import LineString, box, shape
from shapely.ops import transform as stransform
sys.path.insert(0, "cartes/france"); from shp import dbf, polygones
RES = int(os.environ.get("RES", 250)); CADRE = os.environ.get("CADRE") == "1"; SUF = "_cadre" if CADRE else ""; t0 = time.time()
L93 = Transformer.from_crs(4326, 2154, always_xy=True).transform
z = np.load(f"data/france/mnt_{RES}m.npy"); z[z < -10] = np.nan       # bords de côte mêlés de « sans donnée »
X0, Y1 = 96000, 7128000
if CADRE:                                                          # le relief de tout le cadre : 30 km de plus au nord, 75 au sud, et les voisins
    PN, PS = 30000 // RES, 75000 // RES; z = np.pad(z, ((PN, PS), (0, 0)), constant_values=np.nan); Y1 += 30000; H, W = z.shape; TR = from_origin(X0, Y1, RES, RES)
    from scipy.ndimage import binary_dilation, uniform_filter
    fr = rasterize([(shape(f["geometry"]), 1) for f in json.load(open("data/france/regions.json"))["features"]], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool)
    CL = (-8, 39.5, 12, 53); terres = [stransform(L93, g.intersection(box(*CL))) for _, g in polygones("data/france/ne_land/ne_10m_land.shp", CL) if not g.intersection(box(*CL)).is_empty]
    terre = rasterize([(g, 1) for g in terres], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool) | fr
    ign = np.isfinite(z) & binary_dilation(fr, iterations=2)       # hors de France, l'IGN ne donne que des bandes : Copernicus
    poids = np.clip(uniform_filter(ign.astype("f4"), 9) * 2 - 1, 0, 1); poids[~ign] = 0
    v = np.load(f"data/france/mnt_voisins_{RES}m.npz")["z"].astype("f4"); assert v.shape == z.shape, (v.shape, z.shape)
    z = np.where(terre | ign, poids * np.where(ign, z, 0) + (1 - poids) * v, np.nan).astype("f4"); del v, poids, ign, terre, fr
    print(f"relief du cadre : {np.isfinite(z).mean() * 100:.0f} % de terre · {time.time() - t0:.0f} s", flush=True)
# trous du relief à l'intérieur des terres (quelques plans d'eau et tronçons de Loire, de Seine… sans altitude) : sans cela, ils deviennent
# des exutoires et coupent les fleuves. Un trou qui ne touche pas le bord de la grille est comblé à l'altitude la plus basse de son pourtour.
from scipy import ndimage
lab, n = ndimage.label(np.isnan(z), np.ones((3, 3))); ext = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]).tolist()); nt = 0
for k, sl in enumerate(ndimage.find_objects(lab), 1):
    if k in ext or sl is None: continue
    sl = tuple(slice(max(q.start - 1, 0), q.stop + 1) for q in sl); m = lab[sl] == k; ring = ndimage.binary_dilation(m, np.ones((3, 3))) & ~m & np.isfinite(z[sl])
    if ring.any(): z[sl][m] = z[sl][ring].min(); nt += 1
del lab; print(f"{nt} trous comblés", flush=True)
H, W = z.shape; DI = np.array([-1, -1, 0, 1, 1, 1, 0, -1]); DJ = np.array([0, 1, 1, 1, 0, -1, -1, -1]); DL = np.array([1, 2 ** .5] * 4)
TR = from_origin(X0, Y1, RES, RES)
# Le Rhin, de Bâle à Lauterbourg : le Grand canal d'Alsace est perché entre ses digues, et l'eau du relief brut file dans la plaine
# de l'Ill. La frontière franco-allemande suit le fleuve : on grave son tracé 30 m sous le relief pour y ramener l'eau.
RHIN = [(7.589, 47.597), (7.53, 47.69), (7.58, 48.02), (7.60, 48.16), (7.70, 48.32), (7.73, 48.38), (7.80, 48.57), (7.90, 48.69),
        (8.00, 48.77), (8.12, 48.89), (8.23, 48.975)]
couloir = stransform(L93, LineString(RHIN)).buffer(3000)
bas = L93(7.589, 47.596)[1]
fr = [shape(f["geometry"]).boundary for f in json.load(open("data/france/regions.json"))["features"]]
lit = [b.intersection(couloir) for b in fr if b.intersects(couloir)]
lit = [g for g in lit if not g.is_empty]
grave = rasterize([(g, 1) for g in lit], out_shape=(H, W), transform=TR, all_touched=True, dtype="uint8").astype(bool)
ii, jj = np.nonzero(grave); garde = (Y1 - (ii + 0.5) * RES) > bas; grave[ii[~garde], jj[~garde]] = False
z[grave & np.isfinite(z)] -= 30; print(f"Rhin gravé sur {grave.sum() * RES / 1000:.0f} km", flush=True)
# Le Léman : sa surface plate rejoint le bord des données côté suisse, et l'Arve comme les torrents du Chablais partaient s'y
# « écouler » vers l'est. On en fait un exutoire : ce qui s'y jette en sort, et le Rhône repart de Genève (voir les apports plus bas).
at = dbf("data/france/ne_lacs/ne_10m_lakes.dbf")
leman = [g for k, g in polygones("data/france/ne_lacs/ne_10m_lakes.shp", (5.5, 45.9, 7.5, 46.6)) if at[k]["name"] == "Lake Geneva"]
lac = rasterize([(stransform(L93, g).buffer(1500), 1) for g in leman], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool)
lac &= (z > 371.5) & (z < 372.6)
if not CADRE: z[lac] = np.nan; print(f"Léman : {lac.sum() * RES * RES / 1e6:.0f} km² mis hors calcul", flush=True)   # sur le cadre, la Suisse est là : le Rhône sort du Léman
del lac
# Apports venus de l'étranger, ajoutés tout le long du cours aval : surface officielle du bassin à l'entrée en France moins ce que le
# relief disponible en fournit déjà (km² ; Office fédéral suisse de l'environnement)
APPORTS = [("le Rhin à Bâle", 7.589, 47.600, 35900), ("le Rhône à Chancy", 5.970, 46.148, 10300)]
# Le Doubs fait une boucle en Suisse (Saint-Ursanne) où le relief s'arrête : ce qu'il emporte à sa sortie est rendu à son retour en France
TRANSFERTS = [] if CADRE else [("le Doubs, de Morteau à Glère", (6.530, 47.060), (6.8998, 47.346))]   # sur le cadre, la boucle suisse est calculée

@nb.njit(cache=True)
def pousse(hz, hs, hi, n, z_, s, i):
    k = n; hz[k] = z_; hs[k] = s; hi[k] = i
    while k > 0:
        p = (k - 1) >> 1
        if hz[p] < hz[k] or (hz[p] == hz[k] and hs[p] < hs[k]): break
        hz[p], hz[k] = hz[k], hz[p]; hs[p], hs[k] = hs[k], hs[p]; hi[p], hi[k] = hi[k], hi[p]; k = p
    return n + 1

@nb.njit(cache=True)
def retire(hz, hs, hi, n):
    i = hi[0]; n -= 1; hz[0] = hz[n]; hs[0] = hs[n]; hi[0] = hi[n]; k = 0
    while True:
        a = 2 * k + 1; b = a + 1; m = k
        if a < n and (hz[a] < hz[m] or (hz[a] == hz[m] and hs[a] < hs[m])): m = a
        if b < n and (hz[b] < hz[m] or (hz[b] == hz[m] and hs[b] < hs[m])): m = b
        if m == k: break
        hz[m], hz[k] = hz[k], hz[m]; hs[m], hs[k] = hs[k], hs[m]; hi[m], hi[k] = hi[k], hi[m]; k = m
    return i, n

@nb.njit(cache=True)
def inonde(z, DI, DJ):
    H, W = z.shape; N = 0
    for i in range(H):
        for j in range(W):
            if z[i, j] == z[i, j]: N += 1
    f = np.empty((H, W), np.float64); ferme = np.zeros((H, W), np.bool_)
    hz = np.empty(N, np.float64); hs = np.empty(N, np.int64); hi = np.empty(N, np.int64); n = 0; s = 0
    ordre = np.empty(N, np.int64); no = 0
    for i in range(H):                                   # graines : cellules de terre au bord de la grille ou touchant la mer / l'étranger
        for j in range(W):
            if z[i, j] != z[i, j]: continue
            bord = i == 0 or j == 0 or i == H - 1 or j == W - 1
            if not bord:
                for d in range(8):
                    v = z[i + DI[d], j + DJ[d]]
                    if v != v: bord = True; break
            if bord:
                f[i, j] = z[i, j]; ferme[i, j] = True; n = pousse(hz, hs, hi, n, f[i, j], s, i * W + j); s += 1
    while n > 0:
        c, n = retire(hz, hs, hi, n); i = c // W; j = c % W; ordre[no] = c; no += 1
        for d in range(8):
            a = i + DI[d]; b = j + DJ[d]
            if a < 0 or b < 0 or a >= H or b >= W or ferme[a, b] or z[a, b] != z[a, b]: continue
            ferme[a, b] = True; f[a, b] = max(np.float64(z[a, b]), np.nextafter(f[i, j], np.inf))
            n = pousse(hz, hs, hi, n, f[a, b], s, a * W + b); s += 1
    return f, ordre[:no]

@nb.njit(cache=True, parallel=True)
def directions(f, z, DI, DJ, DL):
    H, W = f.shape; dr = np.full((H, W), -1, np.int8)
    for i in nb.prange(H):
        for j in range(W):
            if z[i, j] != z[i, j]: continue
            best = 0.0; bd = -1
            for d in range(8):
                a = i + DI[d]; b = j + DJ[d]
                if a < 0 or b < 0 or a >= H or b >= W or z[a, b] != z[a, b]: continue
                p = (f[i, j] - f[a, b]) / DL[d]
                if p > best: best = p; bd = d
            dr[i, j] = bd                                  # -1 : cellule de bord sans voisin plus bas, l'eau sort en mer ou à l'étranger
    return dr

@nb.njit(cache=True)
def cumul(dr, ordre, DI, DJ, aire):
    H, W = dr.shape; acc = np.zeros((H, W), np.float32)
    for k in range(ordre.size - 1, -1, -1):              # de l'amont vers l'aval : chaque cellule passe avant celle qui la reçoit
        c = ordre[k]; i = c // W; j = c % W; acc[i, j] += aire; d = dr[i, j]
        if d >= 0: acc[i + DI[d], j + DJ[d]] += acc[i, j]
    return acc

f, ordre = inonde(z, DI, DJ); print(f"cuvettes comblées : {time.time() - t0:.0f} s, {ordre.size:,} cellules de terre", flush=True)
dr = directions(f, z, DI, DJ, DL); del f; print(f"directions : {time.time() - t0:.0f} s, {(dr == -1).sum() - np.isnan(z).sum():,} sorties", flush=True)
acc = cumul(dr, ordre, DI, DJ, np.float32(RES * RES / 1e6)); del ordre
def cellule(lon, lat, rayon):          # la cellule la plus drainée autour d'un point : le cours d'eau qui y passe
    x, y = L93(lon, lat); i0 = int((Y1 - y) / RES); j0 = int((x - X0) / RES); w = max(rayon // RES, 1)
    fen = acc[i0 - w:i0 + w + 1, j0 - w:j0 + w + 1]; k = np.unravel_index(np.argmax(fen), fen.shape); return i0 - w + k[0], j0 - w + k[1]
def aval(i, j, ajout=0.0):             # suit l'eau jusqu'à sa sortie, en ajoutant au passage ; rend la dernière cellule et la distance
    n = 0
    while True:
        acc[i, j] += ajout; n += 1; d = dr[i, j]
        if d < 0: return i, j, n
        i += DI[d]; j += DJ[d]
for nom, lon, lat, aire in APPORTS:
    i, j = cellule(lon, lat, 1500); ajout = max(aire - float(acc[i, j]), 0.0); n = aval(i, j, ajout)[2]   # sur le cadre : seulement ce qui vient d'au-delà
    print(f"{nom} : {aire - ajout:,.0f} km² calculés, {ajout:,.0f} km² ajoutés sur {n * RES / 1000:.0f} km", flush=True)
for nom, (lo0, la0), (lo1, la1) in TRANSFERTS:
    i, j, _ = aval(*cellule(lo0, la0, 1000)); ajout = float(acc[i, j]); i, j = cellule(lo1, la1, 300); n = aval(i, j, ajout)[2]
    print(f"{nom} : {ajout:,.0f} km² rendus sur {n * RES / 1000:.0f} km", flush=True)
np.save(f"data/france/dir{SUF}_{RES}m.npy", dr); np.save(f"data/france/acc{SUF}_{RES}m.npy", acc)
print(f"ok {time.time() - t0:.0f} s · plus grand bassin {acc.max():,.0f} km²", flush=True)
