"""Le rendu de « 1001 cours d'eau en France », sur le modèle fin de Nantes Métropole (relief LiDAR HD de l'IGN, 2 m) :

    ZONE=nm python france/zone.py       ->  france/out/nantes_metropole_A3.png et .pdf   (A3 paysage, toute la métropole)
    ZONE=sevre python france/zone.py    ->  france/out/sevre_A4.png et .pdf              (A4 paysage : la Sèvre, de la Haie-Fouassière à la Loire)
    ZONE=erdre python france/zone.py    ->  france/out/erdre_A4.png et .pdf              (A4 portrait : l'Erdre, de Sucé à la Loire)

Les mêmes ingrédients que la carte de France, à l'échelle d'une agglomération :
- le relief LiDAR HD (data/nm/mnt_2m.npy), ombré, avec ombres portées et lumière du ciel ;
- l'occupation du sol CoSIA de l'IGN (data/nm/cosia_4m.npy) et les zones humides, teintées et texturées ;
- l'eau calculée sur ce relief à 4 m (comblement des cuvettes, direction D8, surface drainée) : le réseau de la BD TOPO est gravé
  de 2 m pour que l'eau suive les buses et les fossés, et les bâtiments sont des obstacles de 4 m, que l'eau contourne ;
  l'eau venue d'ailleurs (Loire, Erdre, Sèvre…) est reprise du modèle de la France à 100 m et ajoutée là où elle entre ;
  la bordure du cadre est un mur, sauf là où l'eau en sort à l'échelle de la France ;
- deux sortes de traits : les cours d'eau (le réseau de la BD TOPO et tout ce qui coule en aval), épais selon leur bassin,
  et le ruissellement calculé ailleurs sur le relief, en filets fins et clairs ;
- les noms de la BD TOPO accrochés au tracé calculé, le plus possible : en blanc dans l'eau quand elle est assez large
  (la Loire, l'Erdre), à côté du trait sinon, sur le trait pour un petit ruisseau ; les communes ensuite, en petit ;
- les plans d'eau de la BD TOPO, du bleu des cours d'eau.
Un encart discret, posé sur la carte dans le coin du bas le moins chargé en eau, porte le titre, quelques lignes, la légende des sols et l'échelle.
Le calcul de l'eau est gardé dans france/data/zone_<ZONE>.npz (REFAIRE=1 pour le refaire). Variables : DPI, SEUIL, EXAG, OMBRES, CIEL.
"""
import json, os, re, sys, time, unicodedata
from collections import defaultdict
import numpy as np, numba as nb
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.textpath import TextPath, text_to_path
from PIL import Image
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy import ndimage
from scipy.ndimage import gaussian_filter, gaussian_filter1d
import shapely
from shapely.geometry import shape, box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

t0 = time.time(); env = lambda n, d: type(d)(os.environ.get(n, d)); ZONE = os.environ.get("ZONE", "nm")
ZONES = {"nm": dict(bbox=(328000, 6676200, 371200, 6705000), page=(420, 297), fmt="A3", rel=4, seuil=0.05, fichier="nantes_metropole"),
         "sevre": dict(bbox=(352000, 6677000, 371200, 6690400), page=(297, 210), fmt="A4", rel=2, seuil=0.02, fichier="sevre", riviere="la Sèvre Nantaise"),
         "erdre": dict(bbox=(351200, 6686000, 364800, 6705000), page=(210, 297), fmt="A4", rel=2, seuil=0.02, fichier="erdre", riviere="l'Erdre")}
Z = ZONES[ZONE]; XA, YA, XB, YB = Z["bbox"]; RR, RE = Z["rel"], 4; SEUIL = env("SEUIL", Z["seuil"]); FORMAT = Z["fmt"]
NX0, NY1, NH, NW = 328000, 6705000, 7200, 10800                    # data/nm : la grille du modèle fin (relief à 2 m, CoSIA à 4 m)
HE, WE = (YB - YA) // RE, (XB - XA) // RE                          # la grille de l'eau, 4 m
C4 = (slice((NY1 - YB) // 4, (NY1 - YA) // 4), slice((XA - NX0) // 4, (XB - NX0) // 4))   # la zone dans les grilles de 4 m de data/nm
L93 = Transformer.from_crs(4326, 2154, always_xy=True).transform
DI = np.array([-1, -1, 0, 1, 1, 1, 0, -1]); DJ = np.array([0, 1, 1, 1, 0, -1, -1, -1]); DL = np.array([1, 2 ** .5] * 4)
os.makedirs("france/out", exist_ok=True)

def releve(res):                                                   # le relief de la zone, moyenné par blocs de res m ; trous intérieurs comblés
    m = np.load("data/nm/mnt_2m.npy", mmap_mode="r"); k = res // 2
    a = np.asarray(m[(NY1 - YB) // 2:(NY1 - YA) // 2, (XA - NX0) // 2:(XB - NX0) // 2], "f4"); ok = a > -100
    a = np.where(ok, np.maximum(a, -2.0), 0).astype("f4")         # quelques creux aberrants sous -2 m : relevés
    h, w = a.shape[0] // k, a.shape[1] // k
    s = a[:h * k, :w * k].reshape(h, k, w, k).sum((1, 3)); n = ok[:h * k, :w * k].reshape(h, k, w, k).sum((1, 3)); del a, ok
    z = np.where(n > 0, s / np.maximum(n, 1), np.nan).astype("f4"); del s, n
    lab, _ = ndimage.label(np.isnan(z), np.ones((3, 3))); ext = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]).tolist())
    for q, sl in enumerate(ndimage.find_objects(lab), 1):
        if q in ext or sl is None: continue
        sl = tuple(slice(max(u.start - 1, 0), u.stop + 1) for u in sl); mm_ = lab[sl] == q; ring = ndimage.binary_dilation(mm_, np.ones((3, 3))) & ~mm_ & np.isfinite(z[sl])
        if ring.any(): z[sl][mm_] = z[sl][ring].min()
    return z
def batiments():                                                   # emprises des bâtiments de la BD TOPO à 4 m sur toute la grille de data/nm (gardées en cache)
    f_ = "france/data/bati_nm_4m.npz"
    if not os.path.exists(f_):
        feats = json.load(open("data/nm/batiments.geojson"))["features"]
        b = rasterize(((shapely.force_2d(shape(f["geometry"])), 1) for f in feats if f["geometry"]), out_shape=(NH, NW), transform=from_origin(NX0, NY1, 4, 4), dtype="uint8")
        del feats; np.savez_compressed(f_, b=np.packbits(b.astype(bool)))
    return np.unpackbits(np.load(f_)["b"])[:NH * NW].reshape(NH, NW).astype(bool)

# --- l'eau : comblement des cuvettes, directions, surfaces drainées (comme france/ecoulements.py) ---------------------------------------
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
    hz = np.empty(N, np.float64); hs = np.empty(N, np.int64); hi = np.empty(N, np.int64); n = 0; s = 0; ordre = np.empty(N, np.int64); no = 0
    for i in range(H):
        for j in range(W):
            if z[i, j] != z[i, j]: continue
            bord = i == 0 or j == 0 or i == H - 1 or j == W - 1
            if not bord:
                for d in range(8):
                    v = z[i + DI[d], j + DJ[d]]
                    if v != v: bord = True; break
            if bord: f[i, j] = z[i, j]; ferme[i, j] = True; n = pousse(hz, hs, hi, n, f[i, j], s, i * W + j); s += 1
    while n > 0:
        c, n = retire(hz, hs, hi, n); i = c // W; j = c % W; ordre[no] = c; no += 1
        for d in range(8):
            a = i + DI[d]; b = j + DJ[d]
            if a < 0 or b < 0 or a >= H or b >= W or ferme[a, b] or z[a, b] != z[a, b]: continue
            ferme[a, b] = True; f[a, b] = max(np.float64(z[a, b]), np.nextafter(f[i, j], np.inf)); n = pousse(hz, hs, hi, n, f[a, b], s, a * W + b); s += 1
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
            dr[i, j] = bd
    return dr
@nb.njit(cache=True)
def cumul(dr, ordre, DI, DJ, aire):
    H, W = dr.shape; acc = np.zeros((H, W), np.float32)
    for k in range(ordre.size - 1, -1, -1):
        c = ordre[k]; i = c // W; j = c % W; acc[i, j] += aire; d = dr[i, j]
        if d >= 0: acc[i + DI[d], j + DJ[d]] += acc[i, j]
    return acc
@nb.njit(cache=True)
def longueur(dr, ordre, DI, DJ):                                   # nombre de cellules jusqu'à la sortie du cadre (l'aval passe avant dans l'ordre de comblement)
    H, W = dr.shape; L = np.zeros(H * W, np.int32)
    for k in range(ordre.size):
        c = ordre[k]; i = c // W; j = c % W; d = dr[i, j]
        if d >= 0: L[c] = L[(i + DI[d]) * W + j + DJ[d]] + 1
    return L
@nb.njit(cache=True)
def en_aval(dr, ordre, riv, DI, DJ):                               # ce qui coule en aval d'un cours d'eau est un cours d'eau
    H, W = dr.shape
    for k in range(ordre.size - 1, -1, -1):
        c = ordre[k]; i = c // W; j = c % W
        if riv[i, j]:
            d = dr[i, j]
            if d >= 0: riv[i + DI[d], j + DJ[d]] = True
@nb.njit(cache=True)
def ajoute(acc, dr, i, j, v, DI, DJ):                              # l'eau venue d'ailleurs, ajoutée tout le long de l'aval
    n = 0
    while True:
        acc[i, j] += v; n += 1; d = dr[i, j]
        if d < 0: return n
        i += DI[d]; j += DJ[d]

def propre(n):                                                     # « Fleuve la Loire » -> « la Loire » ; « Ruisseau la Goulaine » -> « la Goulaine »
    n = unicodedata.normalize("NFC", n).split("/")[0].strip(); n = re.sub(r"^(Fleuve|Rivière|Ruisseau|Torrent) (?=(la |le |les |l'))", "", n)
    return re.sub(r"^((?:la |le |les |l').+) (Canalisée?|Rivière)$", r"\1", n)
ECARTES = re.compile(r"^(Conduite|Aqueduc|Galerie)")               # des tuyaux, pas des cours d'eau
RAYON = {"Entre 15 et 50 m": 60, "Plus de 50 m": 200, "Entre 250 et 1250 m": 400, "Entre 5 et 15 m": 24}   # rayon de recherche du lit selon la largeur, m
OSM = "france/data/osm/waterways_nm.json"                          # les cours d'eau nommés d'OpenStreetMap (france/osm_cours_d_eau.py)
OSM_EAU = ("river", "stream", "canal", "ditch", "drain", "brook", "tidal_channel")
def cle(n):                                                        # pour reconnaître un même cours d'eau sous deux graphies
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower()
    return " ".join(m for m in re.sub(r"[^a-z0-9]", " ", n).split() if m not in {"la", "le", "les", "l", "du", "de", "des", "d", "ruisseau", "riviere", "fleuve", "rau"})
def nom_osm(n):                                                    # « La Loire - Bras de Pirmil » -> « Bras de Pirmil » ; « Le Gourdeau » -> « le Gourdeau », comme la BD TOPO
    n = re.sub(r"^La Loire - ", "", unicodedata.normalize("NFC", n).replace("’", "'").strip()); n = re.sub(r"^(?:Le|La|Les) (Ruisseau|Canal|Étier|Boire|Douve) ", r"\1 ", n)
    return re.sub(r"^(La|Le|Les) ", lambda m: m.group(1).lower() + " ", re.sub(r"^L'", "l'", n))
def inventaire():                                                  # tous les cours d'eau nommés du cadre : ceux de la BD TOPO, et ceux qu'OpenStreetMap est seul à nommer
    B = sbox(XA - 500, YA - 500, XB + 500, YB + 500); inv = defaultdict(list); topo = defaultdict(list); vus = {}
    for f in json.load(open("data/nm/troncons_hydro.geojson"))["features"]:
        n = f["properties"].get("cpx_toponyme_de_cours_d_eau")
        if not n or not f["geometry"]: continue
        n = propre(n); g = shapely.force_2d(shape(f["geometry"]))
        if ECARTES.match(n) or not g.intersects(B): continue
        inv[n].append((g, RAYON.get(f["properties"].get("classe_de_largeur"), 12), False)); topo[cle(n)].append(g)
    topo = {k: unary_union(v) for k, v in topo.items()}
    if not os.path.exists(OSM): print(f"pas de {OSM} : les noms d'OpenStreetMap manqueront (python france/osm_cours_d_eau.py)", flush=True); return inv
    for e in json.load(open(OSM))["elements"]:
        t_ = e.get("tags", {}); n = t_.get("name")
        if not n or t_.get("waterway", "river") not in OSM_EAU: continue
        n = nom_osm(n); k = cle(n); n = vus.setdefault(k, n)        # « l'Hocmard » et « Ruisseau de l'Hocmard » : un seul nom
        for l in ([e.get("geometry")] if e["type"] == "way" else [m.get("geometry") for m in e.get("members", []) if m.get("type") == "way"]):
            if not l or len(l) < 2: continue
            g = shapely.LineString([L93(q["lon"], q["lat"]) for q in l])
            if g.intersects(B) and not (k in topo and g.distance(topo[k]) < 1000): inv[n].append((g, 24 if t_.get("waterway") in ("river", "canal") else 12, True))
    return inv
INV = inventaire()

CACHE = f"france/data/zone_{ZONE}.npz"
if os.path.exists(CACHE) and not os.environ.get("REFAIRE"):
    d = np.load(CACHE); acc, dr, NOMS, OFF, CEL, ENTREES = d["acc"], d["dr"], [str(n) for n in d["noms"]], d["off"], d["cel"], d["entrees"]
    RIV = np.unpackbits(d["riv"])[:HE * WE].reshape(HE, WE).astype(bool); del d
    print(f"eau reprise de {CACHE}", flush=True)
else:
    ze = releve(RE); TRE = from_origin(XA, YB, RE, RE)
    TRONCONS = json.load(open("data/nm/troncons_hydro.geojson"))["features"]
    grave = rasterize([(shapely.force_2d(shape(f["geometry"])), 1) for f in TRONCONS if f["geometry"]] + [(g, 1) for v in INV.values() for g, _, o in v if o],
                      out_shape=(HE, WE), transform=TRE, all_touched=True, dtype="uint8").astype(bool)   # le réseau de la BD TOPO, et les ruisseaux qu'OSM est seul à tracer
    bat = batiments()[C4]; ok_ = np.isfinite(ze)
    ze[bat & ~grave & ok_] += 4.0; ze[grave & ok_] -= 2.0; del bat   # les bâtiments : des obstacles que l'eau contourne ; le réseau : gravé de 2 m
    # l'eau venue d'ailleurs : les cellules de 100 m hors du cadre qui se déversent dedans (modèle de la France, france/ecoulements.py)
    FX0, FY1 = 96000, 7128000; aF = np.load("france/data/acc_100m.npy", mmap_mode="r"); dF = np.load("france/data/dir_100m.npy", mmap_mode="r")
    i0, i1, j0, j1 = (FY1 - YB) // 100 - 3, (FY1 - YA) // 100 + 3, (XA - FX0) // 100 - 3, (XB - FX0) // 100 + 3
    a_ = np.asarray(aF[i0:i1, j0:j1]); d_ = np.asarray(dF[i0:i1, j0:j1]).astype(int); ii, jj = np.mgrid[0:i1 - i0, 0:j1 - j0]
    cx_, cy_ = FX0 + (jj + j0 + 0.5) * 100, FY1 - (ii + i0 + 0.5) * 100; dedans = (cx_ > XA) & (cx_ < XB) & (cy_ > YA) & (cy_ < YB)
    ai, aj = ii + DI[np.maximum(d_, 0)], jj + DJ[np.maximum(d_, 0)]; v = (d_ >= 0) & ~dedans & (a_ >= 0.3) & (ai >= 0) & (aj >= 0) & (ai < a_.shape[0]) & (aj < a_.shape[1])
    v[v] = dedans[ai[v], aj[v]]; ENT = sorted(((float(a_[p, q]), float(cx_[ai[p, q], aj[p, q]]), float(cy_[ai[p, q], aj[p, q]])) for p, q in zip(*np.nonzero(v))), reverse=True)
    so = dedans & (d_ >= 0); so[so] = ~dedans[ai[so], aj[so]]; so = ndimage.maximum_filter(np.where(so, a_, 0.0), 3)   # ce qui sort du cadre à 100 m, km²
    rayon = lambda A: max(150, min(500, 60 * A ** 0.25)) / RE
    bi, bj = np.nonzero(np.pad(np.zeros((HE - 4, WE - 4), bool), 2, constant_values=True))   # la bordure du cadre, deux cellules
    fi = ((FY1 - (YB - (bi + 0.5) * RE)) // 100 - i0).astype(int); fj = (((XA + (bj + 0.5) * RE) - FX0) // 100 - j0).astype(int)
    permis = so[fi, fj]; mur = permis <= 0; ze[bi[mur], bj[mur]] += 50.0   # ailleurs, la bordure est un mur : l'eau ne sort du cadre que là où elle en sort à l'échelle de la France
    print(f"bordure : {100 * mur.mean():.0f} % en mur", flush=True)
    del a_, d_, ii, jj, cx_, cy_, dedans, ai, aj, v, so, fi, fj
    for A, x, y in ENT:                                            # là où l'eau entre, la bordure est un mur : elle ne peut pas ressortir par où elle arrive
        m_ = np.hypot(bi - (YB - y) / RE, bj - (x - XA) / RE) <= rayon(A); ze[bi[m_], bj[m_]] += 50.0; mur |= m_
    ze0 = ze; murs = np.zeros(bi.size, bool)
    for tour in range(4):                                          # une sortie qui vide bien plus d'eau qu'à l'échelle de la France (la Loire qui remonte vers une sortie
        ze = ze0.copy(); ze[bi[murs], bj[murs]] += 50.0            # de marais, plus basse que ses quais) devient un mur, et l'on recommence
        f, ordre = inonde(ze, DI, DJ); dr = directions(f, ze, DI, DJ, DL); del ze
        acc = cumul(dr, ordre, DI, DJ, np.float32(RE * RE / 1e6)); L = longueur(dr, ordre, DI, DJ).reshape(HE, WE)
        print(f"eau calculée sur {HE}×{WE} cellules de {RE} m, {time.time() - t0:.0f} s", flush=True)
        entrees = []
        for A, x, y in ENT:                                        # posée sur le lit le plus bas parmi ceux qui traversent le cadre, à moins de 150-500 m
            i, j = int((YB - y) / RE), int((x - XA) / RE); r = int(rayon(A)); a0, a1, b0, b1 = max(i - r, 0), min(i + r + 1, HE), max(j - r, 0), min(j + r + 1, WE)
            Lw = np.where(dr[a0:a1, b0:b1] >= 0, L[a0:a1, b0:b1], -1)
            if Lw.max() <= 0: continue
            p, q = np.unravel_index(np.argmin(np.where(Lw >= 0.8 * Lw.max(), f[a0:a1, b0:b1], np.inf)), Lw.shape); p += a0; q += b0
            if acc[p, q] >= 0.7 * A: continue                     # déjà calculée dans le cadre (un cours d'eau qui sort et rentre)
            n = ajoute(acc, dr, p, q, np.float32(A), DI, DJ); entrees.append((A, XA + (q + 0.5) * RE, YB - (p + 0.5) * RE, n))
        del f, L
        trop = (dr[bi, bj] < 0) & ~mur & ~murs & (acc[bi, bj] > 10 * permis + 5)
        if not trop.any() or tour == 3: break
        for p in np.nonzero(trop)[0]: murs |= np.hypot(bi - bi[p], bj - bj[p]) <= 300 / RE
        print("  sortie trop chargée murée : " + ", ".join(f"{acc[bi[p], bj[p]]:,.0f} km² en ({XA + bj[p] * RE}, {YB - bi[p] * RE}) au lieu de {permis[p]:.1f}".replace(",", " ") for p in np.nonzero(trop)[0][:4]), flush=True)
        del dr, acc, ordre
    del ze0
    ENTREES = np.array(entrees, "f8").reshape(-1, 4)
    print(f"{len(entrees)} entrées d'eau venue d'ailleurs ; les plus grandes : " + ", ".join(f"{A:,.0f} km² sur {n * RE / 1000:.0f} km".replace(",", " ") for A, _, _, n in entrees[:6]), flush=True)
    RIV = ndimage.binary_dilation(grave, np.ones((3, 3), bool)); en_aval(dr, ordre, RIV, DI, DJ); del grave, ordre   # les vrais cours d'eau
    # les noms de la BD TOPO accrochés au tracé calculé (comme france/noms.py) ; le lit est cherché d'autant plus loin que le cours d'eau est large
    groupes = defaultdict(list)
    for n, v in INV.items():
        for g, r_, _ in v:
            for k, (g2, r2) in enumerate(groupes[n]):
                if g.distance(g2) < 2000: groupes[n][k] = (g2.union(g), max(r2, r_)); break
            else: groupes[n].append((g, r_))
    del TRONCONS
    def jalons(g, r_):
        g = shapely.segmentize(g, max(RE, r_ / 2)); xy = np.concatenate([np.asarray(l.coords)[:, :2] for l in getattr(g, "geoms", [g])])
        i = ((YB - xy[:, 1]) / RE).astype(int); j = ((xy[:, 0] - XA) / RE).astype(int); w = int(r_ // RE); ok = (i >= w) & (j >= w) & (i < HE - w) & (j < WE - w); i, j = i[ok], j[ok]
        best = np.full(i.size, -1.0); bi_ = i.copy(); bj_ = j.copy()
        for di in range(-w, w + 1):
            for dj in range(-w, w + 1):
                if di * di + dj * dj > w * w: continue
                a = acc[i + di, j + dj]; m = a > best; best[m] = a[m]; bi_[m] = i[m] + di; bj_[m] = j[m] + dj
        c = np.unique(bi_ * WE + bj_); return c[acc.flat[c] > 0]
    def suit(c, fin, n_max=400000):
        p = [c]
        while len(p) < n_max and acc.flat[c] < fin:
            d = dr.flat[c]
            if d < 0: break
            c = c + DI[d] * WE + DJ[d]; p.append(c)
        return np.array(p)
    VOIS = np.array([di * WE + dj for di in range(-2, 3) for dj in range(-2, 3)]); yx = lambda c: np.c_[c // WE, c % WE].astype(float)
    def trace(J):
        bout = J[np.argmax(acc.flat[J])]; loin = J[np.argsort(-np.hypot(*(yx(J) - yx(np.array([bout]))).T))]; tetes = []
        for c in loin:
            if all(np.hypot(*(yx(np.array([c])) - yx(np.array([t])))[0]) * RE > 200 for t in tetes): tetes.append(c)
            if len(tetes) == 8: break
        meilleur = None
        for tete in tetes:                                         # jusqu'au bout, à 2 % près de ce que la rivière gagne en chemin (la Loire n'y gagne que 4 %)
            fin = acc.flat[bout] - 0.02 * max(acc.flat[bout] - acc.flat[tete], 0.0); p = suit(tete, fin)
            if acc.flat[p[-1]] < fin and dr.flat[p[-1]] >= 0: continue
            vu = set(p.tolist()); pres = np.array([any((c + v_) in vu for v_ in VOIS) for c in J]); cover = pres.mean()
            if meilleur is None or cover > meilleur[0] + 0.02 or (cover > meilleur[0] - 0.02 and p.size > meilleur[1].size): meilleur = (cover, p, pres)
        return meilleur
    noms, chem = [], []
    for nom, gs in groupes.items():
        for g, r_ in gs:
            J = jalons(g, r_)
            for passe in range(3):
                if J.size < (2 if passe == 0 else 15): break
                meilleur = trace(J)
                if meilleur is None or meilleur[0] < 0.3 or meilleur[1].size < 5: break
                p = meilleur[1]
                while p.size > 2 and acc.flat[p[-1]] > 1.3 * acc.flat[p[-2]] + SEUIL: p = p[:-1]
                a = acc.flat[p]; saut = np.nonzero(a[1:] > 1.6 * a[:-1] + SEUIL)[0]; saut = saut[saut >= max(p.size - int(3000 / RE), 4)]
                if saut.size: p = p[:saut[0] + 1]
                noms.append(nom); chem.append(p); reste = J[~meilleur[2]]
                if reste.size < 0.2 * J.size: break
                J = reste
    pris = np.zeros(HE * WE, bool)
    for p in chem: pris[p] = True
    def amont_principal(c):
        i, j = divmod(int(c), WE); best, ba = -1, -1.0
        for q in range(8):
            a, b = i - DI[q], j - DJ[q]
            if 0 <= a < HE and 0 <= b < WE and dr[a, b] == q and acc[a, b] > ba: ba, best = float(acc[a, b]), a * WE + b
        return best, ba
    for k in sorted(range(len(chem)), key=lambda k: -acc.flat[chem[k][-1]]):
        c = chem[k][0]; haut = []                                  # vers l'amont, par le bras principal : une grande rivière dont la BD TOPO ne nomme que l'aval
        while acc.flat[c] >= 20 * SEUIL:                           # (l'Erdre, décrite en surfaces), un ruisseau que la BD TOPO fait naître un peu bas
            b, ba = amont_principal(c)
            if b < 0 or ba < 0.7 * acc.flat[c] or pris[b]: break
            haut.append(b); c = b
        c = chem[k][-1]; plus = []; n_max = int((30000 if acc.flat[c] >= 2000 else 2400) / RE)   # vers l'aval, tant que l'eau n'a pas d'autre nom
        while len(plus) < n_max and dr.flat[c] >= 0:
            c2 = c + DI[dr.flat[c]] * WE + DJ[dr.flat[c]]
            if pris[c2] or acc.flat[c2] > 1.3 * acc.flat[c] + SEUIL: break
            plus.append(c2); c = c2
        if haut or plus: chem[k] = np.r_[np.array(haut[::-1], "i8"), chem[k], np.array(plus, "i8")].astype("i8"); pris[haut] = True; pris[plus] = True
    NOMS = noms; OFF = np.cumsum([0] + [c.size for c in chem]); CEL = np.concatenate(chem).astype("i8")
    np.savez_compressed(CACHE, acc=acc, dr=dr, riv=np.packbits(RIV), noms=np.array(NOMS), off=OFF, cel=CEL, entrees=ENTREES)
    print(f"{len(NOMS)} tracés nommés, {time.time() - t0:.0f} s", flush=True)

# --- la page -------------------------------------------------------------------------------------------------------------------
PAGE = Z["page"]; DPI = env("DPI", 600); PX = DPI / 25.4; PT = DPI / 72; MARGE = 10.0
MPM = (XB - XA) / (PAGE[0] - 2 * MARGE); mw_mm, mh_mm = (XB - XA) / MPM, (YB - YA) / MPM     # mètres de terrain par millimètre de papier
pw, ph = round(PAGE[0] * PX), round(PAGE[1] * PX); mw, mh = round(mw_mm * PX), round(mh_mm * PX); marge = round(MARGE * PX); bas = (ph - mh) // 2
MPP = MPM * 25.4 / 72; ECHELLE = MPM * 1000; MX0, MY0 = marge / PX, bas / PX                # mètres par point ; coin bas gauche de la carte en mm
print(f"{FORMAT} {'paysage' if PAGE[0] > PAGE[1] else 'portrait'} · {pw}×{ph} px à {DPI} ppp · carte {mw}×{mh} px · 1 : {ECHELLE:,.0f} · {MPP:.1f} m par point".replace(",", " "), flush=True)
PAPIER, ENCRE, GRIS, COURS, CLAIR, TEXTE = "#f6f3ec", "#1c2733", "#56606a", "#1c58b5", "#4f83cf", "#0b3470"
RUISSELLE = "#7ea6dc"                                              # le ruissellement : un bleu plus clair que le plus petit cours d'eau
N = " "; mille = lambda v: f"{v:,.0f}".replace(",", N); rgb = lambda c: np.array(matplotlib.colors.to_rgb(c), "f4")
COUL = {m: rgb(c) for m, c in {"cultures": "#f4eed6", "prairies": "#dde7bf", "arbres": "#b7d1a1", "humide": "#cfe3da", "nu": "#e2ddd1", "route": "#d8d2c8",
                                "bati": "#a2998f", "eau": "#aac9e6"}.items()}       # eau vue d'avion hors des plans d'eau (prés inondés, marais) : bleu clair
MOTIF = {"arbres": (rgb("#7aa46e"), 0.30, 0.60, 0.85), "humide": (rgb("#4f8fbd"), 0.25, 0.50, 0.90)}
RELIEF = 0.85; CIEL = env("CIEL", 0.30); OMBRES = env("OMBRES", 0.22); EXAG = env("EXAG", 2.0); PALE = 0.42
P = "france/data/polices/avenir_"; police = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
def taille(a, filtre=Image.BILINEAR): return np.asarray(Image.fromarray(a).resize((mw, mh), filtre))   # grille de la zone -> pixels de la carte

# --- relief ombré -----------------------------------------------------------------------------------------------------------------
zr = releve(RR); zr[np.isnan(zr)] = np.nanmin(zr)
e = np.radians(45); hs = np.zeros_like(zr)
for zz, exa, pds in ((zr, EXAG, 0.72), (gaussian_filter(zr, 120 / RR), EXAG * 1.3, 0.28)):   # le détail (talus, digues, coteaux), puis les grandes formes
    gy, gx = np.gradient(zz * exa, RR); asp = np.arctan2(-gy, gx).astype("f4"); sl = (np.pi / 2 - np.arctan(np.hypot(gx, gy))).astype("f4"); del gx, gy
    for az, pa in ((315, 0.7), (270, 0.3)): hs += pds * pa * (np.sin(e) * np.sin(sl) + np.cos(e) * np.cos(sl) * np.cos(np.radians(360 - az + 90) - asp))
    del asp, sl
del zz; hs -= np.sin(e); hs = 0.42 * np.tanh(hs * 2.4 / 0.42)
@nb.njit(cache=True)
def masque(z, dj, monte, doux):                                    # ombre d'une lumière rasante venue du nord (dj : nord-ouest, nord, nord-est), de 0 à 255
    h, w = z.shape; o = np.zeros((h, w), np.uint8); r = np.full(w, -1e30, np.float32); rn = np.empty(w, np.float32)
    for i in range(h):
        for j in range(w):
            g = z[i, j] + monte * i; q = j - dj; rm = r[q] if 0 <= q < w else -1e30; d = rm - g
            if d > 0: o[i, j] = 255 if d >= doux else int(255 * d / doux)
            rn[j] = max(rm, g)
        r, rn = rn, r
    return o
omb = masque(zr, 1, float(np.tan(np.radians(32)) / 2.5 * np.sqrt(2) * RR), 2.5)   # ombres portées d'un soleil au nord-ouest, relief grossi 2,5 fois
tot = np.zeros(zr.shape, "f4"); pente = np.tan(np.radians(12)) / 2.0             # lumière du ciel : part du ciel cachée sur huit directions
for zz, defait in ((zr, lambda a: a), (zr[::-1], lambda a: a[::-1])):
    for dj in (-1, 0, 1): tot += defait(masque(zz, dj, float(pente * RR * (2 ** 0.5 if dj else 1)), 1.5))
zt = np.ascontiguousarray(zr.T)
for zz, defait in ((zt, lambda a: a.T), (zt[::-1], lambda a: a[::-1].T)): tot += defait(masque(zz, 0, float(pente * RR), 1.5))
cie = np.round(gaussian_filter(tot / 8, 1.0)).astype("u1"); del zt, tot, zz, zr
hs_o = taille(hs.astype("f4")); omb_o = taille(omb); cie_o = taille(cie); del hs, omb, cie
print(f"relief {time.time() - t0:.0f} s", flush=True)

# --- occupation du sol (CoSIA, 4 m) et zones humides ---------------------------------------------------------------------------------
cos = np.asarray(np.load("data/nm/cosia_4m.npy", mmap_mode="r")[C4]); TR4 = from_origin(XA, YB, 4, 4)
zh = [shapely.force_2d(shape(f["geometry"])) for f in json.load(open("data/nm/zones_humides.geojson"))["features"] if f["geometry"]]
humide = rasterize([(g, 1) for g in zh], out_shape=cos.shape, transform=TR4, dtype="uint8").astype(bool) if zh else np.zeros(cos.shape, bool)
CLS = {0: "nu", 1: "route", 2: "bati", 3: "eau", 4: "arbres", 5: "prairies", 6: "cultures"}; mou = humide & np.isin(cos, (0, 5, 6))
OCC = {m: taille(np.round(gaussian_filter(((cos == k) & ~mou).astype("f4"), 0.6) * 255).astype("u1")) for k, m in CLS.items()}
OCC["humide"] = taille(np.round(gaussian_filter(mou.astype("f4"), 0.6) * 255).astype("u1")); del cos, humide, mou
def semis(pas, r, graine, long=0.0):                              # points (tirets si long > 0) en quinconce un peu bousculée ; dimensions en points -> masque 0-1
    p, r_, l_ = pas * PT, r * PT, long * PT; dy = p * (0.55 if long else 0.866); ny, nx = int(mh / dy) + 2, int(mw / p) + 2; g = np.random.default_rng(graine)
    cx = ((np.arange(nx)[None] + 0.5 * (np.arange(ny)[:, None] % 2) + g.uniform(-0.3, 0.3, (ny, nx))) * p).ravel()
    cy = ((np.arange(ny)[:, None] + g.uniform(-0.3, 0.3, (ny, nx))) * dy).ravel(); ix, iy = np.round(cx).astype(int), np.round(cy).astype(int)
    m = np.zeros((mh, mw), "f4"); rx, ry = int(np.ceil(r_ + l_ / 2 + 1)), int(np.ceil(r_ + 1))
    for oy in range(-ry, ry + 1):
        for ox in range(-rx, rx + 1):
            x, y = ix + ox, iy + oy; v = np.clip(r_ + 0.5 - np.hypot(np.maximum(np.abs(x - cx) - l_ / 2, 0), y - cy), 0, 1).astype("f4")
            ok = (v > 0) & (x >= 0) & (x < mw) & (y >= 0) & (y < mh); m[y[ok], x[ok]] = np.maximum(m[y[ok], x[ok]], v[ok])
    return m
GRAIN = {"arbres": semis(1.5, 0.32, 1), "humide": semis(2.6, 0.16, 3, long=1.3)}
def peint(f, h, grain):
    tot = sum(f.values())[..., None]; c = sum(f[m][..., None] * COUL[m] for m in f) / np.maximum(tot, 0.05); c = np.where(tot > 0.05, c, rgb(PAPIER))
    for m, (encre, a0, a1, force) in MOTIF.items():
        w_ = (np.clip((f[m] - a0) / (a1 - a0), 0, 1) * grain[m] * force)[..., None]; c = c * (1 - w_) + encre * w_
    hh = h[..., None]; return c * (1 + RELIEF * hh) + np.maximum(-hh, 0) * np.array([-0.03, -0.01, 0.05], "f4") + np.maximum(hh, 0) * np.array([0.05, 0.025, -0.03], "f4")

# --- la Sèvre : son bassin dans le cadre, le reste pâlit -----------------------------------------------------------------------------
@nb.njit(cache=True)
def vers_cible(d1, w, di, dj, cible):                             # 1 pour chaque cellule dont l'eau passe par la cellule cible
    out = np.full(d1.size, -1, np.int8); out[cible] = 1; pile = np.empty(d1.size, np.int64)
    for c0 in range(d1.size):
        if out[c0] >= 0: continue
        c = c0; n = 0
        while out[c] < 0:
            pile[n] = c; n += 1; d = d1[c]
            if d < 0: break
            c = c + di[d] * w + dj[d]
        r = out[c] if out[c] >= 0 else 0
        for k in range(n): out[pile[k]] = r
    return out
BASSIN = None; A_RIV = 0.0
if "riviere" in Z:                                                 # le bassin de la rivière de la carte : le reste pâlit
    k = max((k for k in range(len(NOMS)) if NOMS[k] == Z["riviere"]), key=lambda k: acc.flat[CEL[OFF[k + 1] - 1]]); fin = CEL[OFF[k + 1] - 1]
    A_RIV = float(acc.flat[fin]); BASSIN = (vers_cible(dr.ravel(), WE, DI, DJ, fin).reshape(HE, WE) == 1)
    print(f"{Z['riviere']} arrive à la Loire avec {A_RIV:,.0f} km² ; son bassin couvre {BASSIN.mean() * 100:.0f} % du cadre".replace(",", " "), flush=True)
    fade_o = taille(np.round(gaussian_filter(BASSIN.astype("f4"), 1.0) * 255).astype("u1"))

# --- le fond, pixel par pixel ------------------------------------------------------------------------------------------------------
img = np.empty((mh, mw, 3), "u1")
for b in range(0, mh, 512):
    s = slice(b, min(b + 512, mh)); h = hs_o[s]; c = peint({m: OCC[m][s].astype("f4") / 255 for m in COUL}, h, {m: GRAIN[m][s] for m in GRAIN})
    c *= 1 - (cie_o[s].astype("f4") / 255 * CIEL)[..., None] * np.array([1.0, 0.94, 0.80], "f4")      # creux moins éclairés par le ciel
    c *= 1 - (omb_o[s].astype("f4") / 255 * OMBRES)[..., None] * np.array([1.0, 0.92, 0.70], "f4")    # ombres portées, un peu bleutées
    e_ = (OCC["eau"][s].astype("f4") / 255)[..., None]; c = c * (1 - e_) + e_ * COUL["eau"]            # l'eau : un aplat, sans ombre ni relief
    if BASSIN is not None: k = (1 - fade_o[s].astype("f4") / 255)[..., None] * PALE; c = c * (1 - k) + rgb(PAPIER) * k
    img[s] = np.clip(c * 255 + 0.5, 0, 255).astype("u1")
del hs_o, omb_o, cie_o, OCC, GRAIN
print(f"fond {time.time() - t0:.0f} s", flush=True)
fig = plt.figure(figsize=(pw / DPI, ph / DPI), dpi=DPI, facecolor=PAPIER)
ax = fig.add_axes([marge / pw, bas / ph, mw / pw, mh / ph]); ax.set_axis_off(); ax.set_xlim(XA, XB); ax.set_ylim(YA, YB)
pg = fig.add_axes([0, 0, 1, 1]); pg.set_axis_off(); pg.set_xlim(0, PAGE[0]); pg.set_ylim(0, PAGE[1])          # la page en millimètres, par-dessus la carte (l'encart)
fig.figimage(img, xo=marge, yo=bas, zorder=-1); del img
REND = fig.canvas.get_renderer(); mm = lambda t: t * 25.4 / 72
def texte(x, y, s, style="regular", t=7.2, coul=ENCRE, **kw): return pg.text(x, y, s, fontproperties=police(style, t), color=coul, **{"va": "baseline", "zorder": 9, **kw})
def larg_mm(s, style, t): return mm(text_to_path.get_text_width_height_descent(s, police(style, t), False)[0])
def coupe(s, style, t, l):
    lignes, cur = [], ""
    for mot in [m for m in s.split(" ") if m]:
        essai = (cur + " " + mot).strip()
        if cur and larg_mm(essai, style, t) > l: lignes.append(cur); cur = mot
        else: cur = essai
    return lignes + [cur]
def para(x, y, s, l, style="regular", t=7.2, coul=ENCRE, inter=1.34):
    for li in coupe(s, style, t, l): texte(x, y, li, style, t, coul); y -= mm(t) * inter
    return y

# --- les traits : chaque cellule vers sa voisine aval, le tracé lissé pour effacer l'escalier de la grille --------------------------------
montre = (acc >= SEUIL) & (dr >= 0); idx = np.flatnonzero(montre); n = idx.size; si, sj = np.divmod(idx, WE); sd = dr.flat[idx].astype(int); i2, j2 = si + DI[sd], sj + DJ[sd]
pos = np.full(HE * WE, -1, np.int64); pos[idx] = np.arange(n); dk = pos[i2 * WE + j2]; del pos
sa = acc.flat[idx]; o = np.argsort(sa, kind="stable"); up = np.full(n, -1, np.int64); v = dk[o] >= 0; up[dk[o][v]] = o[v]   # l'affluent principal de chaque cellule
upi = np.where(up >= 0, up, np.arange(n)); dni = np.where(dk >= 0, dk, np.arange(n))
S = np.c_[XA + (sj + 0.5) * RE, YB - (si + 0.5) * RE]; Q = np.c_[XA + (j2 + 0.5) * RE, YB - (i2 + 0.5) * RE]
for _ in range(4): S = 0.25 * S[upi] + 0.5 * S + 0.25 * S[dni]
E = np.where((dk >= 0)[:, None], S[np.maximum(dk, 0)], Q); sx, sy = S[:, 0], S[:, 1]; riv = RIV.flat[idx]
L_MIN, FILET, L_MAX = 0.26, 0.14, {"A3": 4.6, "A4": 5.4}[FORMAT]; EXPO = np.log((L_MAX - FILET) / L_MIN) / np.log(117700 / SEUIL)
def largeur(a): return FILET + L_MIN * (np.maximum(a, SEUIL) / SEUIL) ** EXPO
def couleur(a): u = np.clip(np.log10(np.maximum(a, SEUIL) / SEUIL) / np.log10(500), 0, 1); return rgb(CLAIR) * (1 - u) + rgb(COURS) * u
LW_RUIS = 0.24                                                     # le ruissellement : un filet de 0,24 point, plus fin que le plus petit cours d'eau
dans = BASSIN.flat[idx] if BASSIN is not None else np.ones(n, bool)
GR = 0.5; GW, GH = int(mw / PT / GR) + 1, int(mh / PT / GR) + 1; occupe = np.zeros((GH, GW), bool); trou = np.zeros((GH, GW), bool); AMAX = np.zeros((GH, GW), "f4")
def g_xy(x, y): return ((np.asarray(x) - XA) / MPP / GR).astype(int), ((YB - np.asarray(y)) / MPP / GR).astype(int)
sgx, sgy = g_xy(sx, sy); sok = (sgx >= 0) & (sgx < GW) & (sgy >= 0) & (sgy < GH); np.maximum.at(AMAX, (sgy[sok & riv], sgx[sok & riv]), sa[sok & riv])

# --- les plans d'eau de la BD TOPO --------------------------------------------------------------------------------------------------
CADRE = sbox(XA - 200, YA - 200, XB + 200, YB + 200); eaux = []; lacs = {}
for f in json.load(open("data/nm/surfaces_hydro.geojson"))["features"]:
    p_ = f["properties"]; nat = p_.get("nature") or ""
    if not f["geometry"] or nat.startswith(("Réservoir", "Marais")) or (p_.get("persistance") != "Permanent" and nat not in ("Ecoulement naturel", "Canal", "Lac")): continue
    g = shapely.force_2d(shape(f["geometry"])).intersection(CADRE)
    if g.is_empty: continue
    eaux.append(g); nl = p_.get("cpx_toponyme_de_plan_d_eau")
    if nl and g.area > 60000:                                        # un nom par plan d'eau, posé sur son plus grand morceau
        nl = unicodedata.normalize("NFC", nl).split("/")[-1].strip()
        if nl not in lacs or g.area > lacs[nl].area: lacs[nl] = g
EAU = unary_union(eaux); del eaux

# --- l'encart : dans le coin du bas où passe le moins d'eau ----------------------------------------------------------------------------
IW, IH = {"A3": (112, 50), "A4": (92, 44)}[FORMAT]; IO = 6.0                       # taille de l'encart et retrait depuis le bord de la carte, mm
TT = {"A3": (19.0, 8.0, 6.3), "A4": (15.5, 7.2, 5.8)}[FORMAT]; PAD = 4.6
def textes(n_noms): return {"nm": ("NANTES MÉTROPOLE",
                                      "Ici, toute l'eau va à la Loire. Qu'une goutte tombe sur Orvault ou sur Vertou, la pente la confie au Cens, à l'Erdre ou à la Sèvre, qui la rendent au fleuve, puis à la mer.",
                                      f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief, autour des bâtiments."),
                            "sevre": ("LA SÈVRE NANTAISE",
                                      f"Née dans les collines des Deux-Sèvres, elle a fait plus de cent kilomètres quand elle arrive ici. Entre Rezé et Nantes, elle confie à la Loire l'eau de {mille(round(A_RIV, -1))}{N}km².",
                                      f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief. Hors du bassin de la Sèvre, la carte pâlit ; le pointillé suit la ligne de partage des eaux."),
                            "erdre": ("L'ERDRE",
                                      f"Née en Anjou, elle s'étale entre Sucé et Nantes en un long plan d'eau tranquille. Elle y reçoit le Gesvres puis le Cens, passe sous la ville par un tunnel et confie à la Loire l'eau de {mille(round(A_RIV, -1))}{N}km².",
                                      f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief, autour des bâtiments. Hors du bassin de l'Erdre, la carte pâlit ; le pointillé suit la ligne de partage des eaux.")}[ZONE]
LEGENDE = [("bati", "Bâti"), ("route", "Routes"), ("nu", "Sol nu"), ("cultures", "Cultures"), ("prairies", "Prairies"), ("arbres", "Arbres"),
           ("humide", "Zones humides"), ("eau", "Marais, prés inondés"), ("cours", "Rivières, plans d'eau")]   # les couleurs du sol, chacune avec son nom
SW, SH, SG, SE, RANG = {"A3": (4.4, 2.7, 1.3, 3.4, 4.1), "A4": (3.8, 2.4, 1.0, 2.4, 3.7)}[FORMAT]   # case, son écart au nom, écart entre deux entrées, hauteur d'un rang, mm
LEG = [[]]; x_ = 0.0
for m_, s_ in LEGENDE:
    w_ = SW + SG + larg_mm(s_, "regular", TT[2])
    if LEG[-1] and x_ + w_ > IW - 2 * PAD: LEG.append([]); x_ = 0.0
    LEG[-1].append((m_, s_, x_)); x_ += w_ + SE
T_ = textes(len(INV)); n1, n2 = (len(coupe(T_[q], "regular", TT[q], IW - 2 * PAD)) for q in (1, 2))   # la hauteur juste : titre, textes, légende, échelle
IH = PAD + mm(TT[0]) * 0.72 + mm(TT[1]) * (1.9 + 1.32 * n1) + mm(TT[2]) * (0.35 + 1.3 * (n2 - 1)) + 3.0 + PAD + 6.2 + (len(LEG) - 1) * RANG + SH
encre = np.where(riv, largeur(sa), LW_RUIS) * np.hypot(*(E - S).T) * np.where(dans, 3.0, 1.0); cmx, cmy = (S[:, 0] + E[:, 0]) / 2, (S[:, 1] + E[:, 1]) / 2
def charge(x0):
    r = sbox(x0, YA + IO * MPM, x0 + IW * MPM, YA + (IO + IH) * MPM)
    return float(encre[(cmx >= r.bounds[0]) & (cmx <= r.bounds[2]) & (cmy >= r.bounds[1]) & (cmy <= r.bounds[3])].sum() + EAU.intersection(r).area / MPP)
gauche, droite = charge(XA + IO * MPM), charge(XB - (IO + IW) * MPM); COIN = "g" if gauche <= droite else "d"
IX = MX0 + IO if COIN == "g" else MX0 + mw_mm - IO - IW; IY = MY0 + IO
print(f"encart en bas à {'gauche' if COIN == 'g' else 'droite'} (eau : {gauche:,.0f} à gauche, {droite:,.0f} à droite)".replace(",", " "), flush=True)
gx0, gx1 = int((IX - MX0 - 1.5) / 25.4 * 72 / GR), int((IX - MX0 + IW + 1.5) / 25.4 * 72 / GR); gy1 = GH - int((IY - MY0 - 1.5) / 25.4 * 72 / GR); gy0 = GH - int((IY - MY0 + IH + 1.5) / 25.4 * 72 / GR)
occupe[max(gy0, 0):max(gy1, 0), max(gx0, 0):max(gx1, 0)] = True

# --- textes posés lettre par lettre ------------------------------------------------------------------------------------------------
DISQUES = {}
def disque(r):
    if r not in DISQUES: o_ = np.arange(-r, r + 1); DISQUES[r] = (o_[:, None] ** 2 + o_[None] ** 2) <= r * r
    return DISQUES[r]
def libre(gx, gy, r):
    d_ = disque(r)
    for x, y in zip(gx, gy):
        if x - r < 0 or y - r < 0 or x + r >= GW or y + r >= GH: return False
        if (occupe[y - r:y + r + 1, x - r:x + r + 1] & d_).any(): return False
    return True
def marque(g, gx, gy, r):
    d_ = disque(r)
    for x, y in zip(gx, gy):
        if r <= x < GW - r and r <= y < GH - r: g[y - r:y + r + 1, x - r:x + r + 1] |= d_
def dessous(x, y, r_pt):
    r = int(np.ceil(r_pt / GR)); m = 0.0
    for gx, gy in zip(*g_xy(x, y)): m = max(m, float(AMAX[max(gy - r, 0):gy + r + 1, max(gx - r, 0):gx + r + 1].max(initial=0)))
    return m
CACHE_G = {}
def glyphe(ch, style, t):
    k = (ch, style, t)
    if k not in CACHE_G: CACHE_G[k] = TextPath((0, 0), ch, size=t, prop=police(style, t))
    return CACHE_G[k]
def avances(s, style, t):
    fp = police(style, t); w = [text_to_path.get_text_width_height_descent(s[:k], fp, ismath=False)[0] if k else 0 for k in range(len(s) + 1)]
    return np.array(w[:-1]), np.diff(w)
glyphes = []
def pose(s, style, t, cx, cy, ang, adv, sorte, halo=0.0):
    for ch, x, y, a, av in zip(s, cx, cy, ang, adv):
        if ch == " ": continue
        g = glyphe(ch, style, t); v_ = g.vertices - [av / 2, 0.33 * t]; c, si_ = np.cos(a), np.sin(a)
        glyphes.append((Path(np.c_[v_[:, 0] * c - v_[:, 1] * si_, v_[:, 0] * si_ + v_[:, 1] * c] * MPP + [x, y], g.codes), sorte, halo))
def a_plat(s, style, t, x, y, esp=0.0, ancre="c", angle=0.0):
    pen, adv = avances(s, style, t); pen = pen + esp * t * np.arange(len(s)); L = pen[-1] + adv[-1]; o_ = (pen + adv / 2 - {"g": 0, "c": L / 2, "d": L}[ancre]) * MPP
    return x + o_ * np.cos(angle), y + o_ * np.sin(angle), adv

# --- les noms : d'abord l'eau (plans d'eau, puis cours d'eau du plus grand au plus petit), le plus possible ; les communes ensuite ----------
SV = 1.0 if FORMAT == "A3" else 0.92; n_lacs = 0
for nl, g in sorted(lacs.items(), key=lambda l: -l[1].area):
    p_ = g.representative_point(); t = 6.0 * SV; cx, cy, adv = a_plat(nl, "medium_italique", t, p_.x, p_.y, 0.02); gx, gy = g_xy(cx, cy); r = int((0.5 * t + 0.6) / GR)
    gb = g.buffer(0); dedans_ = all(gb.contains(shapely.Point(a_, b_)) for a_, b_ in zip(np.r_[cx[0] - 0.45 * t * MPP, cx[-1] + 0.45 * t * MPP], np.r_[cy[0], cy[-1]]))
    if libre(gx, gy, r): marque(occupe, gx, gy, r); pose(nl, "medium_italique", t, cx, cy, np.zeros(len(nl)), adv, "blanc" if dedans_ else "eau", 0.0 if dedans_ else 0.30 * t); n_lacs += 1
STYLE = {1: ("demi_italique", 12.0 * SV, 0.12, 13), 2: ("demi_italique", 9.0 * SV, 0.06, 10), 3: ("demi_italique", 7.0 * SV, 0.03, 9),
         4: ("etroit_italique", 6.4 * SV, 0.02, 10), 5: ("etroit_italique", 5.8 * SV, 0.01, 12),   # 5 : 5,8 points (5,3 à l'A4)
         6: ("etroit_italique", 5.0 * SV, 0.0, 14)}                  # 6 : le tout dernier recours d'un nom qui ne trouve pas de place, 5 points (4,6 à l'A4)
classe = lambda a: 1 if a >= 20000 else 2 if a >= 300 else 3 if a >= 10 else 4; MARGE_NOM = 1.0
CHENAL = re.compile(r"^(la |le |les )?(Ancien |Anc\. )?(Bras|Boire|Canal|Chenal|Étier|Ét\.|Douve|Rade|Percée|Charreau)(?=\s)")   # un bras ou un canal est lui-même de l'eau : son nom peut s'y écrire
LIGNE = {n: (unary_union([g for g, _, _ in v]), max(r_ for _, r_, _ in v) + 4 * RE) for n, v in INV.items()}   # la ligne de chaque nom, et jusqu'où le tracé calculé peut s'en écarter
for g_, _ in LIGNE.values(): shapely.prepare(g_)
VISIBLE = sbox(XA, YA, XB, YB).difference(sbox(XA + (IX - MX0 - 1.5) * MPM, YA + (IY - MY0 - 1.5) * MPM, XA + (IX - MX0 + IW + 1.5) * MPM, YA + (IY - MY0 + IH + 1.5) * MPM))   # le cadre, moins l'encart
VISIBLE_50 = VISIBLE.intersection(sbox(XA + 50, YA + 50, XB - 50, YB - 50))
refus = defaultdict(int); deja = {}; nommes = set(); n_poses = 0; n_plat = 0; pris = np.zeros(HE * WE, bool)
BV = np.array([acc.flat[CEL[OFF[k + 1] - 1]] for k in range(len(NOMS))]); BVMAX = defaultdict(float)
for k in range(len(NOMS)): BVMAX[NOMS[k]] = max(BVMAX[NOMS[k]], BV[k])
def grand(nom): return bool(CHENAL.match(nom)) or nom == "la Loire" or 10 <= BVMAX.get(nom, 0.0) < 20000   # assez d'eau pour que son nom s'écrive en blanc dedans
def court(nom): return re.sub(r"^Ancien ", "Anc. ", re.sub(r"^Ruisseau ", "Rau ", re.sub(r"^Étier ", "Ét. ", nom)))     # l'abréviation des cartes de l'IGN, quand le nom entier ne tient pas
shapely.prepare(EAU); EAU_IN = {}
def eau_dedans(t):                                                 # le plan d'eau, rétréci pour qu'un nom de t points y tienne
    if t not in EAU_IN: EAU_IN[t] = EAU.buffer(-0.4 * t * MPP); shapely.prepare(EAU_IN[t])
    return EAU_IN[t]
def sur_eau(px_, py_, nx, ny, t):                                  # un nom écrit à côté de l'eau ne doit pas mordre sur un plan d'eau (le pied, le milieu ou le haut des lettres)
    h_ = 0.45 * t * MPP; return any(shapely.contains_xy(EAU, px_ + s_ * h_ * nx, py_ + s_ * h_ * ny).any() for s_ in (-1, 0, 1))
def a_plat_pres(nom, c, x, y, ok, tailles=(5,)):                   # le dernier recours d'un ruisseau trop court pour son nom : à l'horizontale, juste à côté de lui
    bons = np.nonzero(ok)[0]; amax = acc.flat[c].max(); pourquoi = defaultdict(int)
    if not bons.size: return 0
    s = np.r_[0, np.cumsum(np.hypot(np.diff(x[bons]), np.diff(y[bons])))]; pas = max(1, int(len(bons) * 1.5 * MPM / max(s[-1], 1.0)), -(-len(bons) // 40))   # un essai tous les 1,5 mm le long du trait, 40 au plus
    ks = bons[np.argsort(np.abs(np.arange(len(bons)) - len(bons) / 2))][::pas][:40]
    for cl in tailles:
        style, t, esp, _ = STYLE[cl]; r = int(np.ceil((0.5 * t + (0.4 if cl < 6 else 0.25)) / GR))
        for n_ in dict.fromkeys((nom, court(nom))):
            L_ = larg_mm(n_, style, t) / 25.4 * 72; h, d = 0.8 * t, L_ / 2 + 0.6 * t; cx0, cy0, adv = a_plat(n_, style, t, 0.0, 0.0, esp)
            for k in ks:
                for dx, dy in (((0, h), (0, -h), (d, 0), (-d, 0), (d, h), (-d, h), (d, -h), (-d, -h), (0, 2 * h), (0, -2 * h), (d, 2 * h), (-d, 2 * h), (d, -2 * h), (-d, -2 * h))
                               + (((0, 3 * h), (0, -3 * h), (d, 3 * h), (-d, 3 * h), (d, -3 * h), (-d, -3 * h), (0, 4 * h), (0, -4 * h)) if cl == 6 else ())):
                    cx, cy = cx0 + x[k] + dx * MPP, cy0 + y[k] + dy * MPP; gx, gy = g_xy(cx, cy)
                    if not libre(gx, gy, r): pourquoi["place"] += 1; continue
                    if sur_eau(cx, cy, 0.0, 1.0, t) and not (cl == 6 and grand(nom)): pourquoi["eau"] += 1; continue   # un bras, une douve ou une rivière peut, en dernier recours, s'écrire sur son eau
                    if dessous(cx, cy, 0.38 * t) > max(0.3 * amax, 20 * SEUIL) and not (cl == 6 and CHENAL.match(nom)): pourquoi["rivière"] += 1; continue   # et une douve croiser un canal
                    marque(occupe, gx, gy, r); pose(n_, style, t, cx, cy, np.zeros(len(n_)), adv, "eau", 0.26 * t); return 1
    if os.environ.get("BAVARD") and len(tailles) > 1: print(f"  à plat impossible : {nom} ({len(ks)} points) " + ", ".join(f"{q} {v}" for q, v in pourquoi.items()), flush=True)
    return 0
def le_long(nom, morceaux):                                        # un nom que le tracé calculé n'a pas porté : posé le long de sa ligne de la BD TOPO ou d'OSM
    g = unary_union([m for m, _, _ in morceaux]).intersection(VISIBLE_50)   # la partie visible : ni au ras du cadre, ni sous l'encart
    if not grand(nom):                                             # un ruisseau s'écrit sur la terre, pas dans la Loire où finit sa ligne
        terre = g.difference(EAU)
        if terre.length >= 100: g = terre
    traits = [r for q in getattr(g, "geoms", [g]) for r in getattr(q, "geoms", [q]) if r.geom_type == "LineString"]   # les traits seuls, sans les points d'une découpe
    g = shapely.line_merge(shapely.MultiLineString(traits)) if traits else g
    parts = sorted([q for q in getattr(g, "geoms", [g]) if q.geom_type == "LineString" and q.length > 2 * RE], key=lambda q: -q.length)[:6]; lignes = []
    for q in parts:
        xy = np.asarray(shapely.segmentize(q, RE).coords)[:, :2]; x, y = xy[:, 0], xy[:, 1]
        c = np.clip(((YB - y) / RE).astype(int), 0, HE - 1) * WE + np.clip(((x - XA) / RE).astype(int), 0, WE - 1); lignes.append((c, x, y, np.ones(c.size, bool)))
    for c, x, y, ok in lignes:
        a = float(np.percentile(acc.flat[c], 80))                  # la taille du cours d'eau, pas celle de la rivière qu'il croise ou rejoint
        for cl in range(classe(a) if a < 20000 else 3, 7):
            n_ = essaie(nom, c, x, y, ok, cl) or (court(nom) != nom and cl >= 4 and essaie(court(nom), c, x, y, ok, cl))
            if n_: return n_
    for c, x, y, ok in lignes:
        if a_plat_pres(nom, c, x, y, ok, (5, 6)): return 1
    return 0
def essaie(nom, c, x, y, ok, cl):                                  # un nom posé le long de son cours d'eau : dans l'eau s'il est large, sinon à côté, sinon sur un petit trait
    style, t, esp, rep = STYLE[cl]; rep_m = rep / 2.54 * 72 * MPP
    pen, adv = avances(nom, style, t); pen = pen + esp * t * np.arange(len(nom)); Lm = (pen[-1] + adv[-1]) * MPP
    sig = max(2.0, 0.8 * t * MPP / RE); xs = gaussian_filter1d(x, sig, mode="nearest"); ys = gaussian_filter1d(y, sig, mode="nearest")
    xa = gaussian_filter1d(x, sig * 1.8, mode="nearest"); ya = gaussian_filter1d(y, sig * 1.8, mode="nearest"); dxa, dya = np.gradient(xa), np.gradient(ya)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]; S_ = s[-1]
    if S_ < Lm * MARGE_NOM: refus["trop court"] += 1; return 0
    mauvais = np.r_[0, np.cumsum(~ok)]; bons = np.nonzero(ok)[0]; milieu = (s[bons[0]] + s[bons[-1]]) / 2 if bons.size else S_ / 2
    debuts = np.arange(0, S_ - Lm, max(Lm / 8, 2 * RE)); debuts = debuts[np.argsort(np.abs(debuts + Lm / 2 - milieu))]
    places = []; nmax = 1 + int(S_ / rep_m); r = int(np.ceil((0.5 * t + 0.4) / GR))
    for s0 in debuts:
        if len(places) >= nmax: break
        if any(abs(s0 - q_) < rep_m for q_ in places): continue
        k0, k1 = np.searchsorted(s, [s0, s0 + Lm]); k1 = min(k1, len(s) - 1)
        if mauvais[k1 + 1] - mauvais[k0] > 0: refus["hors du trait"] += 1; continue
        sc = s0 + (pen + adv / 2) * MPP; cx = np.interp(sc, s, xs); cy = np.interp(sc, s, ys); sens = 0.0
        if cx[-1] < cx[0] - 0.3 * Lm: sc = s0 + Lm - (pen + adv / 2) * MPP; cx = np.interp(sc, s, xs); cy = np.interp(sc, s, ys); sens = np.pi
        ang = np.unwrap(np.arctan2(np.interp(sc, s, dya), np.interp(sc, s, dxa)) + sens)
        if len(ang) > 1 and (np.abs(np.diff(ang)).max() > 0.42 or np.ptp(ang) > 1.3): refus["trop courbe"] += 1; continue
        if np.hypot(x[k0:k1 + 1] - xs[k0:k1 + 1], y[k0:k1 + 1] - ys[k0:k1 + 1]).max() > 0.6 * t * MPP: refus["méandres"] += 1; continue
        if any(np.hypot(cx.mean() - a_, cy.mean() - b_) < 0.6 * rep_m for a_, b_ in deja.get(nom, [])): refus["déjà nommé à côté"] += 1; continue
        amax = acc.flat[c[k0:k1 + 1]].max(); lw = float(largeur(amax)) if RIV.flat[c[k0:k1 + 1]].mean() > 0.5 else LW_RUIS
        nx, ny = -np.sin(ang), np.cos(ang); choix = None             # le haut des lettres
        for mode in ("dans", "dessus", "dessous") + (("sur",) if lw <= 1.2 else ()):
            if mode in ("dans", "sur"): px_, py_ = cx, cy
            else: sg = 1 if mode == "dessus" else -1; d_ = (lw / 2 + 0.8 + (0.45 if sg > 0 else 0.47) * t) * MPP; px_, py_ = cx + sg * d_ * nx, cy + sg * d_ * ny
            if mode == "dans" and (not grand(nom) or not shapely.contains_xy(eau_dedans(t), px_, py_).all()): continue
            gx, gy = g_xy(px_, py_)
            if not libre(gx, gy, r): continue
            if mode in ("dessus", "dessous") and (sur_eau(px_, py_, nx, ny, t) or dessous(px_, py_, 0.38 * t) > max(0.3 * amax, 6 * SEUIL)): continue
            if mode == "sur" and dessous(cx, cy, 0.55 * t) > max(1.6 * amax, amax + 10 * SEUIL): continue
            choix = mode; break
        if choix is None: refus["place prise"] += 1; continue
        marque(occupe, gx, gy, r)
        if choix == "dans": pose(nom, style, t, px_, py_, ang, adv, "blanc")
        else: pose(nom, style, t, px_, py_, ang, adv, "eau", (0.34 if choix == "sur" else 0.26) * t)
        if choix == "sur": marque(trou, gx, gy, int(np.ceil((0.5 * t + 0.5) / GR)))
        places.append(s0); deja.setdefault(nom, []).append((cx.mean(), cy.mean()))
    return len(places)
for k in np.lexsort((-np.diff(OFF), -BV)):
    c = CEL[OFF[k]:OFF[k + 1]]; i, j = np.divmod(c, WE); x, y = XA + (j + 0.5) * RE, YB - (i + 0.5) * RE; G_ = LIGNE.get(NOMS[k])
    pres_ = shapely.dwithin(G_[0], shapely.points(x, y), G_[1]) if G_ else np.ones(c.size, bool)   # le nom ne s'écrit que là où le tracé calculé suit sa vraie ligne
    if not grand(NOMS[k]): pres_ &= ~shapely.contains_xy(EAU, x, y)   # un ruisseau ne se nomme pas dans la Loire qu'il rejoint
    ok = montre.flat[c] & ~pris[c] & pres_; pris[c[pres_]] = True
    if not ok.any() or BV[k] < SEUIL or (BVMAX[NOMS[k]] >= 100 and BV[k] < 0.02 * BVMAX[NOMS[k]]): continue   # un fossé du lit majeur qui porte le nom du fleuve
    if BV[k] >= 20000 and NOMS[k] != "la Loire" and not CHENAL.match(NOMS[k]): continue   # un ruisseau dont le tracé a filé dans la Loire
    avant = dict(refus)
    for cl in range(classe(BV[k]) if BV[k] < 20000 or NOMS[k] == "la Loire" else 3, 6):   # un bras qui porte l'eau de la Loire reste un bras                              # trop court ou trop sinueux pour son nom : on réessaie plus petit, puis abrégé
        n_ = essaie(NOMS[k], c, x, y, ok, cl) or (court(NOMS[k]) != NOMS[k] and cl >= 4 and essaie(court(NOMS[k]), c, x, y, ok, cl))
        if n_: nommes.add(NOMS[k]); n_poses += n_; break
    if not n_ and NOMS[k] not in nommes and BV[k] >= 20 * SEUIL:
        n_ = a_plat_pres(NOMS[k], c, x, y, ok)
        if n_: nommes.add(NOMS[k]); n_poses += n_; n_plat += 1
    if os.environ.get("BAVARD") and not n_ and NOMS[k] not in nommes and BV[k] >= 1:
        print(f"  sans nom : {NOMS[k]} ({BV[k]:.0f} km², {c.size * RE / 1000:.1f} km) " + ", ".join(f"{q} {v - avant.get(q, 0)}" for q, v in refus.items() if v > avant.get(q, 0)), flush=True)
oublies = []; n_secours = 0; caches = []; embouchures = []
for nom, v in sorted(INV.items(), key=lambda q: -sum(g.length for g, _, _ in q[1])):   # aucun nom oublié : ceux que le tracé calculé n'a pas portés, le long de leur ligne
    if nom in nommes: continue
    vu_ = LIGNE[nom][0].intersection(VISIBLE); dedans_ = vu_.length
    if not grand(nom) and dedans_ > 0 and vu_.difference(EAU).length < 100: embouchures.append(nom); continue   # seule son embouchure, dans la Loire, est dans le cadre
    if dedans_ < 100:                                              # un bout de fossé de quelques mètres au bord du cadre ne compte pas ; une ligne sous l'encart non plus
        if LIGNE[nom][0].intersection(sbox(XA, YA, XB, YB)).length >= 100: caches.append(nom)
        continue
    n_ = le_long(nom, v)
    if n_: nommes.add(nom); n_poses += n_; n_secours += 1
    else: oublies.append(nom)
print(f"{len(nommes)} noms de cours d'eau posés sur {len(nommes) + len(oublies)} dans le cadre ({n_secours} le long de leur ligne)"
      + (f" ; oubliés : {', '.join(oublies)}" if oublies else " ; aucun oublié") + (f" ; sous l'encart : {', '.join(caches)}" if caches else "") + (f" ; embouchure seule : {', '.join(embouchures)}" if embouchures else ""), flush=True)
n_noms = len(nommes)
NM = {unicodedata.normalize("NFC", f["properties"]["nom"]) for f in json.load(open("data/nm_communes.geojson"))["features"]}
COMMUNES = [(unicodedata.normalize("NFC", c["nom"]), *L93(*(c.get("mairie") or c["centre"])["coordinates"]), c.get("population", 0)) for c in json.load(open("france/data/geo_api/communes_44.json"))]
n_villes = 0
for nom, x, y, pop in sorted(COMMUNES, key=lambda c: -c[3]):     # les communes, en petites capitales grises, là où l'eau laisse de la place
    if not (XA + 700 < x < XB - 700 and YA + 500 < y < YB - 500): continue
    st, t, esp = ("demi", 8.0, 0.18) if nom == "Nantes" else ("medium", 5.4, 0.12) if (nom in NM or ZONE != "nm") else ("regular", 5.0, 0.10)
    t *= SV; s_ = nom.upper()
    for oy in (0, 1.3 * t, -1.3 * t, 2.4 * t, -2.4 * t, 3.5 * t, -3.5 * t):
        cx, cy, adv = a_plat(s_, st, t, x, y + oy * MPP, esp); gx, gy = g_xy(cx, cy); r = int(np.ceil((0.5 * t + 0.6) / GR))
        if libre(gx, gy, r): marque(occupe, gx, gy, r); pose(s_, st, t, cx, cy, np.zeros(len(s_)), adv, "ville" if (nom in NM or ZONE != "nm") else "village", 0.34 * t); n_villes += 1; break
print(f"{n_noms} cours d'eau nommés ({n_poses} étiquettes, dont {n_plat} à l'horizontale) sur {len(set(NOMS))} noms tracés, {n_lacs} plans d'eau, {n_villes} communes · refus : "
      + ", ".join(f"{q} {v}" for q, v in sorted(refus.items(), key=lambda q: -q[1])) + f" · {time.time() - t0:.0f} s", flush=True)

# --- dessin ----------------------------------------------------------------------------------------------------------------------
m = ~(sok & trou[np.clip(sgy, 0, GH - 1), np.clip(sgx, 0, GW - 1)]); seg = np.stack([S, E], 1).astype("f4")
pale = lambda c_: c_ * (1 - PALE) + rgb(PAPIER) * PALE
for dd in (True, False):                                           # le ruissellement : un filet fin et clair, sous les cours d'eau
    sel = m & ~riv & (dans == dd)
    if sel.any(): ax.add_collection(LineCollection(seg[sel], colors=[rgb(RUISSELLE) if dd else pale(rgb(RUISSELLE))], linewidths=LW_RUIS, capstyle="round", joinstyle="round", zorder=2.9))
cl = np.clip(np.floor(np.log10(np.maximum(sa, SEUIL) / SEUIL) * 6), 0, 60).astype(int)
for q in np.unique(cl[m & riv]):
    am = SEUIL * 10 ** ((q + 0.5) / 6); lw_ = float(largeur(am))
    for dd in (True, False):
        sel = m & riv & (cl == q) & (dans == dd)
        if sel.any(): ax.add_collection(LineCollection(seg[sel], colors=[couleur(am) if dd else pale(couleur(am))], linewidths=lw_, capstyle="round", joinstyle="round", zorder=3))
print(f"{int((m & riv).sum()):,} segments de cours d'eau, {int((m & ~riv).sum()):,} de ruissellement, {time.time() - t0:.0f} s".replace(",", " "), flush=True)
def dessine(ps, z_, **kw):
    for q in range(0, len(ps), 300): ax.add_patch(PathPatch(Path.make_compound_path(*ps[q:q + 300]), zorder=z_, **kw))
def chemins(g):
    out = []
    for p_ in getattr(g, "geoms", [g]):
        if p_.geom_type != "Polygon" or p_.area < 1: continue
        p_ = orient(p_, 1.0); out.append(Path.make_compound_path(*[Path(np.asarray(r_.coords)[:, :2], closed=True) for r_ in (p_.exterior, *p_.interiors)]))
    return out
dessine(chemins(EAU), 3.2, facecolor=COURS, edgecolor=COURS, lw=0.15, joinstyle="round")
if BASSIN is not None:                                             # la ligne de partage des eaux autour du bassin de la rivière : un pointillé
    from contourpy import contour_generator
    lp = [np.c_[XA + (l[:, 0] + 0.5) * RE, YB - (l[:, 1] + 0.5) * RE] for l in contour_generator(z=gaussian_filter(BASSIN.astype("f4"), 2.0)).lines(0.5) if len(l) > 20]
    ax.add_collection(LineCollection(lp, colors="#2f3a44", linewidths=1.1, linestyles=[(0, (0.01 / 1.1, 2.4 / 1.1))], capstyle="round", zorder=3.4))
dessine([p for p, s_, _ in glyphes if s_ == "blanc"], 7, facecolor="white", edgecolor="none")
for sorte, coul in (("village", "#7a756e"), ("ville", "#4d4741"), ("eau", TEXTE)):
    lot = [(p, h_) for p, s_, h_ in glyphes if s_ == sorte]
    for hw in sorted({h_ for _, h_ in lot}): dessine([p for p, h_ in lot if h_ == hw], 6, facecolor="none", edgecolor=PAPIER, lw=hw, joinstyle="round")
    dessine([p for p, _ in lot], 7, facecolor=coul, edgecolor="none")
pg.add_patch(Rectangle((MX0, MY0), mw_mm, mh_mm, fill=False, edgecolor=ENCRE, lw=0.5, zorder=20))

# --- l'encart ----------------------------------------------------------------------------------------------------------------------
TXT = textes(n_noms)
pg.add_patch(Rectangle((IX, IY), IW, IH, facecolor=PAPIER, alpha=0.94, edgecolor=ENCRE, lw=0.45, zorder=8))
x0, y = IX + PAD, IY + IH - PAD - mm(TT[0]) * 0.72; texte(x0, y, TXT[0], "demi", TT[0])
y = para(x0, y - mm(TT[1]) * 1.9, TXT[1], IW - 2 * PAD, "regular", TT[1], ENCRE, 1.32)
y = para(x0, y - mm(TT[2]) * 0.35, TXT[2], IW - 2 * PAD, "regular", TT[2], GRIS, 1.3)
def motif(xa, ya, w, h, pas, r, long, coul):                     # le semis de la carte (points ou tirets), en mm, dans une case de la légende
    dy = pas * (0.55 if long else 0.866); pts = [(xa + (i + 0.5 * (k % 2) + 0.5) * pas, ya + (k + 0.5) * dy) for k in range(int(h / dy)) for i in range(int(w / pas))]
    pts = [(a, b) for a, b in pts if xa + r + long / 2 < a < xa + w - r - long / 2 and ya + r < b < ya + h - r]
    if long: pg.add_collection(LineCollection([[(a - long / 2, b), (a + long / 2, b)] for a, b in pts], colors=[coul], linewidths=2 * r / 25.4 * 72, capstyle="round", zorder=9.5))
    else: pg.scatter([a for a, _ in pts], [b for _, b in pts], s=(2 * r / 25.4 * 72) ** 2, color=coul, linewidths=0, zorder=9.5)
yl = IY + PAD + 6.2                                                # la légende, au-dessus de l'échelle
for k_, rang in enumerate(LEG):
    yk = yl + (len(LEG) - 1 - k_) * RANG
    for m_, s_, xo in rang:
        fond_ = rgb(COURS) if m_ == "cours" else COUL[m_]
        pg.add_patch(Rectangle((x0 + xo, yk), SW, SH, facecolor=fond_, edgecolor=GRIS, lw=0.3, zorder=9))
        if m_ in MOTIF:
            ink, _, _, force = MOTIF[m_]; pas, r, long = {"arbres": (1.5, 0.32, 0.0), "humide": (2.6, 0.16, 1.3)}[m_]
            motif(x0 + xo, yk, SW, SH, mm(pas), mm(r), mm(long), fond_ * (1 - force) + ink * force)
        texte(x0 + xo + SW + SG, yk + SH / 2 - 0.85, s_, "regular", TT[2])
km = {"A3": 5, "A4": 2}[FORMAT]; lg = km * 1000 / MPM; ey = IY + PAD + 0.2; bornes = (0, 1, 2, 3, 4, 5) if km == 5 else (0, 0.5, 1, 1.5, 2)
for q_, (a_, b_) in enumerate(zip(bornes[:-1], bornes[1:])):
    pg.add_patch(Rectangle((x0 + a_ / km * lg, ey), (b_ - a_) / km * lg, 1.0, facecolor=ENCRE if q_ % 2 == 0 else PAPIER, edgecolor=ENCRE, lw=0.35, zorder=9))
for v_ in (bornes if km == 5 else (0, 1, 2)): texte(x0 + v_ / km * lg, ey + 1.9, f"{v_:g}", "regular", TT[2], ha="center")
texte(x0 + lg + 1.6, ey + 0.05, "km", "regular", TT[2]); texte(IX + IW - PAD, ey + 0.05, f"1 : {round(ECHELLE, -3):,.0f}".replace(",", " "), "medium", TT[1] + 0.6, ha="right")
para(MX0, MY0 - 4.2, "Relief : IGN, LiDAR HD · Réseau, noms, plans d'eau et bâtiments : IGN, BD TOPO® · Occupation du sol : IGN, CoSIA · Communes : geo.api.gouv.fr · "
     "Noms complétés : © les contributeurs d'OpenStreetMap (ODbL) · Eau venue de l'amont : modèle de la France à 100 m (IGN, RGE ALTI®) · Lambert-93", mw_mm, "regular", 5.2, GRIS, 1.4)

# --- fichiers ----------------------------------------------------------------------------------------------------------------------
fig.canvas.draw(); im = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig); nom = f"france/out/{Z['fichier']}_{FORMAT}"
im.save(nom + ".png", dpi=(DPI, DPI)); im.save(nom + ".pdf", resolution=DPI, quality=94, subsampling=0, title=TXT[0].capitalize())
cote_px = round(75 * PX)
DETAILS = {"nm": {"erdre": (355800, 6691500), "loire_ouest": (338000, 6684000), "sevre": (360500, 6683500)}, "sevre": {"confluence": (356500, 6687300), "vertou": (362000, 6682500)},
           "erdre": {"suce": (359800, 6701500), "chapelle": (357500, 6695500), "nantes": (355800, 6690000)}}[ZONE]
for nm_, (x, y) in DETAILS.items():
    X = marge + int((x - XA) / MPM * PX); Yp = ph - bas - int((y - YA) / MPM * PX); im.crop((X - cote_px // 2, Yp - cote_px // 2, X + cote_px // 2, Yp + cote_px // 2)).save(f"{nom}_detail_{nm_}.jpg", quality=90)
X = marge + int((IX - MX0) * PX); im.crop((max(X - 40, 0), ph - bas - int((IO + IH) * PX) - 40, X + int(IW * PX) + 40, ph - bas - int(IO * PX) + 40)).save(f"{nom}_detail_encart.jpg", quality=90)
im.thumbnail((2400, 2400)); im.save(nom + "_apercu.jpg", quality=88)
print(f"ok {nom}.png {time.time() - t0:.0f} s", flush=True)
