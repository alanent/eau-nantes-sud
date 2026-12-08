"""1001 cours d'eau en France : la carte de l'eau qui coule, à imprimer du A3 au A1 :

    FORMAT=A3 python france/carte.py      ->  france/out/france_A3.png et .pdf     (FORMAT=A2, FORMAT=A1)

Même mise en page en portrait pour les trois formats : le titre, la carte, puis la légende. Ce qui change avec le format, c'est
le contenu de la carte : plus elle est grande, plus le réseau est fin et plus il y a de noms. Les lettres gardent à peu près la
même taille sur le papier, pour rester lisibles.

Fond : l'occupation du sol (france/occupation.py), teintée et texturée, sous le relief ombré de l'IGN prolongé chez les voisins
(france/relief_voisins.py). Dessus : l'eau calculée (france/ecoulements.py) et ses noms (france/noms.py), écrits dans le lit.
Le fond est composé pixel par pixel à la résolution d'impression : les textures restent nettes.

Variables : DPI · SEUIL (km² à partir desquels un trait commence) · RUBAN_MIN (km² à partir desquels le nom s'écrit en blanc dans
un ruban) · INCLINE (0 : vue verticale ; 35 : la France est basculée de 35° et vue depuis le sud, le relief se dresse) · EXAG (relief
grossi autant de fois dans la vue inclinée) · FUITE (rétrécissement du bord nord par la perspective) · OMBRES (force des ombres portées, 0 pour
les retirer) · SUFFIXE du fichier.
"""
import json, os, sys, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch, Polygon, Rectangle
from matplotlib.path import Path
from matplotlib.textpath import TextPath, text_to_path
from numba import njit, prange
from PIL import Image
from pyproj import Transformer, Geod
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter, gaussian_filter1d, binary_dilation, binary_opening, distance_transform_edt, label, maximum_filter, uniform_filter
from shapely.geometry import box as sbox, shape
from shapely.geometry.polygon import orient
from shapely.ops import transform as stransform, unary_union
sys.path.insert(0, "france"); from shp import dbf, polygones

FORMAT = os.environ.get("FORMAT", "A3").upper(); PAGE = {"A3": (297, 420), "A2": (420, 594), "A1": (594, 841)}[FORMAT]; F = PAGE[0] / 297
env = lambda n, d: type(d)(os.environ.get(n, d))
DPI = env("DPI", {"A3": 600, "A2": 450, "A1": 400}[FORMAT]); SEUIL = env("SEUIL", {"A3": 12.0, "A2": 6.0, "A1": 3.0}[FORMAT])
RUBAN_MIN = env("RUBAN_MIN", {"A3": 5000.0, "A2": 5000.0, "A1": 1000.0}[FORMAT]); INCLINE = env("INCLINE", 0.0); PLAN = env("PLAN", 2.0); CIEL = env("CIEL", 0.38); EXAG = env("EXAG", 7.0); FUITE = env("FUITE", 0.12); OMBRES = env("OMBRES", 0.26); SUFFIXE = os.environ.get("SUFFIXE", "")
NIVEAU_VILLES = {"A3": 3, "A2": 4, "A1": 4}[FORMAT]; L_MAX = {"A3": 2.8, "A2": 3.6, "A1": 4.8}[FORMAT]; SUIVI = set(os.environ.get("SUIVI", "").split(","))
RES = 100; X0, X1, Y0G, Y1G = 96000, 1248000, 6036000, 7128000          # la grille de la France (relief de l'IGN, écoulements de la France seule)
PN, PS = 30000 // RES, 75000 // RES; Y0, Y1 = Y0G - PS * RES, Y1G + PN * RES   # le cadre de la carte : 30 km de plus au nord, 75 au sud (voir relief_voisins.py)
W, HG = (X1 - X0) // RES, (Y1G - Y0G) // RES; H = HG + PN + PS; t0 = time.time(); os.makedirs("france/out", exist_ok=True)
# la page en pixels : marges, bandeau du titre, carte, légende
PX = DPI / 25.4; PT = DPI / 72; U = PX * F                       # pixels par millimètre, par point, par millimètre de la maquette (dessinée pour l'A3)
pw, ph = round(PAGE[0] * PX), round(PAGE[1] * PX); marge = round(10 * F ** 0.75 * PX); titre_h = round(31 * U)
# vue inclinée : le sol est tassé du sud au nord (cos de l'angle), le bord nord rétrécit (perspective), le relief remonte vers le nord
CI = float(np.cos(np.radians(INCLINE))); KOB = EXAG * float(np.tan(np.radians(INCLINE))) if INCLINE else PLAN; PF = FUITE / (1 - FUITE) if INCLINE else 0.0
# KOB : remontée vers le nord par mètre d'altitude ; PLAN, dans la vue droite, redresse les sommets vers le nord
mw = pw - 2 * marge; mh = round(mw * H / W * CI); bas = ph - marge - titre_h - mh      # la carte ; `bas` : son bord inférieur compté depuis le bas de la page
MPP = (X1 - X0) / (mw / PT); KT = F ** 0.25                       # mètres de terrain par point ; grossissement des lettres de la carte
PHU = ph / U; MX0, MX1, MY0, MY1 = marge / U, (marge + mw) / U, bas / U, (bas + mh) / U   # maquette : millimètres de l'A3, origine en bas à gauche
ECHELLE = (X1 - X0) / (mw / PX / 1000); WM, HM = X1 - X0, Y1 - Y0; YT = Y0 + HM * CI      # YT : haut de la carte, en mètres affichés
def vers(x, y, zd=0.0):                                           # Lambert-93 (et remontée zd due au relief) -> mètres de la carte affichée
    v = (np.asarray(y, "f8") + zd - Y0) / HM; w = 1 + PF * v
    return X0 + WM * (0.5 + ((np.asarray(x, "f8") - X0) / WM - 0.5) / w), Y0 + HM * CI * (1 + PF) * v / w
PAPIER, ENCRE, GRIS, ETRANGER, COURS, CLAIR, TEXTE = "#f6f3ec", "#1c2733", "#56606a", "#ebe8e1", "#1c58b5", "#4f83cf", "#0b3470"
N = "\u00a0"; mille = lambda v: f"{v:,.0f}".replace(",", N)          # espace insécable ; 52 000
MER_COTE, MER_LARGE, LAC, LAGUNE, COTE, FRONTIERE = "#b4cfe4", "#dce8f1", COURS, "#b9d3e8", "#6b93b8", "#7b746b"   # les lacs du bleu des cours d'eau : une rivière n'est pas coupée par son lac
FONDS = [(0, "#dbe9f3"), (200, "#c6dbeb"), (1000, "#a9c7e0"), (3000, "#93b6d5"), (5000, "#86abcd")]   # teinte de la mer selon la profondeur (m) ; PANACHE : l'eau douce
PANACHE = "#f4f9f7"
rgb = lambda c: np.array(matplotlib.colors.to_rgb(c), "f4")
# l'occupation du sol : une teinte par milieu, claire pour laisser l'eau au premier plan ; la valeur (clair-foncé) et la texture
# distinguent les milieux autant que la couleur, pour rester lisible par un œil daltonien
COUL = {m: rgb(c) for m, c in {"cultures": "#f4eed6", "prairies": "#dde7bf", "arbres": "#b7d1a1", "landes": "#d3d7ab", "bati": "#6f6968", "nu": "#d8d4cb",
                                "neige": "#fcfdfe", "eau": COURS, "humide": "#cfe3da"}.items()}
MOTIF = {"arbres": (rgb("#7aa46e"), 0.30, 0.60, 0.85), "landes": (rgb("#979d69"), 0.30, 0.60, 0.80), "humide": (rgb("#4f8fbd"), 0.25, 0.50, 0.90)}   # (encre, seuils, force)
RELIEF = 0.85
P = "france/data/polices/avenir_"; police = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
if not os.path.exists(P + "etroit_italique.ttf"):                  # les petites rivières : Avenir Next Condensed Medium Italic, tirée de la police du système
    from fontTools.ttLib import TTCollection; TTCollection("/System/Library/Fonts/Avenir Next Condensed.ttc").fonts[6].save(P + "etroit_italique.ttf")
TR = from_origin(X0, Y1, RES, RES); L93 = Transformer.from_crs(4326, 2154, always_xy=True).transform; LL = Transformer.from_crs(2154, 4326, always_xy=True).transform
CADRE_LL = (-8, 39.5, 12, 53); CADRE = sbox(*CADRE_LL)
print(f"{FORMAT} · {pw}×{ph} px à {DPI} ppp · carte {mw}×{mh} px, 1 : {ECHELLE:,.0f} · {MPP:.0f} m par point".replace(",", " "), flush=True)
cale = lambda a, v: np.pad(a, ((PN, PS), (0, 0)), constant_values=v)          # grille de la France -> cadre de la carte
z = cale(np.load(f"france/data/mnt_{RES}m.npy"), np.nan)                          # l'eau de tout le cadre (ecoulements.py, CADRE=1) : elle passe les frontières
acc = np.load(f"france/data/acc_cadre_{RES}m.npy"); dr = np.load(f"france/data/dir_cadre_{RES}m.npy"); assert acc.shape == (H, W), acc.shape

# --- terre, mer, lacs, France ---------------------------------------------------------------------------------------------
terres = [stransform(L93, g.intersection(CADRE)) for _, g in polygones("france/data/ne_land/ne_10m_land.shp", CADRE_LL) if not g.intersection(CADRE).is_empty]
terre = rasterize([(g, 1) for g in terres], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool)
reg = [shape(f["geometry"]) for f in json.load(open("france/data/regions.json"))["features"]]
fr = rasterize([(g, 1) for g in reg], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool); terre |= fr
lacs = []; GEO = Geod(ellps="WGS84")                               # (géométrie L93, nom, superficie km²)
for n in ("ne_10m_lakes", "ne_10m_lakes_europe"):
    at = dbf(f"france/data/ne_lacs/{n}.dbf")
    for k, g in polygones(f"france/data/ne_lacs/{n}.shp", CADRE_LL):
        a = abs(GEO.geometry_area_perimeter(g)[0]) / 1e6
        if a > 8 and not any(stransform(L93, g).intersects(l[0]) for l in lacs): lacs.append((stransform(L93, g), at[k]["name"], a))
NL = json.load(open("france/data/lacs_noms.json")) if os.path.exists("france/data/lacs_noms.json") else {}   # noms français des lacs, relevés par france/affiche.py
lacs_fr = []
for g, nom, a in lacs:
    rs = [r for r in reg if r.intersects(g)]
    if rs: lacs_fr.append((unary_union([g.intersection(r) for r in rs]).representative_point(), a))
LACS_ETR = [("Lac de Constance", 9.34, 47.66), ("Lac Majeur", 8.63, 45.95), ("Lac de Côme", 9.26, 46.00), ("Lac de Neuchâtel", 6.84, 46.90), ("Lac des Quatre-Cantons", 8.50, 46.99),
            ("Lac de Zurich", 8.61, 47.28), ("Lac de Bienne", 7.16, 47.09), ("Lac de Thoune", 7.70, 46.71), ("Lac de Lugano", 8.96, 45.98), ("Lac d'Iseo", 10.07, 45.74), ("Lac de Garde", 10.71, 45.69)]
lacs_etr = []                                                     # (point L93, nom français, superficie) : les grands lacs des voisins
for g, _, a in lacs:
    if any(r.intersects(g) for r in reg) or a < 30: continue
    pt = g.representative_point(); lo, la = LL(pt.x, pt.y); k = min(range(len(LACS_ETR)), key=lambda q: abs(LACS_ETR[q][1] - lo) + abs(LACS_ETR[q][2] - la))
    if abs(LACS_ETR[k][1] - lo) + abs(LACS_ETR[k][2] - la) < 0.25 and not any(q[1] == LACS_ETR[k][0] and q[2] >= a for q in lacs_etr):
        lacs_etr = [q for q in lacs_etr if q[1] != LACS_ETR[k][0]] + [(pt, LACS_ETR[k][0], a)]
lac = rasterize([(g, k + 1) for k, (g, _, _) in enumerate(lacs)], out_shape=(H, W), transform=TR, dtype="int32")   # un « lac » vu surtout en marais (la Brière) : pas d'aplat
sel = lac > 0; ouvert = np.bincount(lac[sel], weights=np.load(f"france/data/occsol_{RES}m.npz")["eau"][sel] >= 128, minlength=len(lacs) + 1) / np.maximum(np.bincount(lac[sel], minlength=len(lacs) + 1), 1) >= 0.5
ouvert[0] = False; lac = ouvert[lac]; lacs_ouverts = [l for k, l in enumerate(lacs) if ouvert[k + 1]]; del sel
print(f"masques {time.time() - t0:.0f} s", flush=True)

# --- relief complet (IGN en France, Copernicus ailleurs, raccord en biseau sur 400 m) et ombrage ---------------------------------
ign = np.isfinite(z) & binary_dilation(fr, iterations=2)          # hors de France, l'IGN ne donne que des bandes et des rectangles : on prend Copernicus
poids = np.clip(uniform_filter(ign.astype("f4"), 9) * 2 - 1, 0, 1); poids[~ign] = 0
zc = np.where(terre | ign, poids * np.where(ign, z, 0) + (1 - poids) * np.load(f"france/data/mnt_voisins_{RES}m.npz")["z"], 0).astype("f4"); np.maximum(zc, 0, out=zc); del z, poids, ign
fm = np.load(f"france/data/fonds_marins_{RES}m.npz")["z"].astype("f4"); fm[terre] = 0          # fonds marins (EMODnet) : profondeur négative en mer
prof = (np.sqrt(np.clip(-fm, 0, 5000) / 5000) * 255).astype("u1")                                 # pour la teinte de la mer
zr = zc + 2.5 * gaussian_filter(fm, 1.5); del fm                                                  # relief ombré : la terre, et les fonds grossis 2,5 fois
ex = 3.2; e = np.radians(45); hs = np.zeros_like(zc)
for zz, exa, pds in ((zr, ex, 0.62), (gaussian_filter(zr, 7), ex * 2.6, 0.38)):      # le détail, puis les grandes formes (Massif central, Vosges, Jura)
    gy, gx = np.gradient(zz * exa, RES); asp = np.arctan2(-gy, gx).astype("f4"); sl = (np.pi / 2 - np.arctan(np.hypot(gx, gy))).astype("f4"); del gx, gy
    for az, pa in ((315, 0.7), (270, 0.3)): hs += pds * pa * (np.sin(e) * np.sin(sl) + np.cos(e) * np.cos(sl) * np.cos(np.radians(360 - az + 90) - asp))
    del asp, sl
del zz, zr; hs -= np.sin(e); hs = 0.42 * np.tanh(hs * 2.4 / 0.42)       # ombres fortes mais bornées : les Alpes restent lisibles sous les noms
@njit(cache=True)
def portees(z, monte, doux):                                       # ombres portées d'un soleil au nord-ouest : l'ombre s'allonge vers le sud-est, le long des diagonales
    h, w = z.shape; o = np.zeros((h, w), np.uint8); r = np.full(w, -1e30, np.float32); rn = np.empty(w, np.float32)
    for i in range(h):                                             # r[j] : le plus haut rayon venu du nord-ouest qui arrive en (i, j) ; il descend de `monte` m par pas
        for j in range(w):
            g = z[i, j] + monte * i; rm = r[j - 1] if j > 0 else -1e30; d = rm - g
            if d > 0: o[i, j] = 255 if d >= doux else int(255 * d / doux)
            rn[j] = max(rm, g)
        r, rn = rn, r
    return o
# soleil à 40° au-dessus de l'horizon, relief grossi 1,9 fois pour l'ombre (pente du rayon : 24°) ; le bord de l'ombre s'adoucit sur 80 m de dénivelé
omb = portees(zc, float(np.tan(np.radians(40)) / 1.9 * np.sqrt(2) * RES), 80.0) if OMBRES > 0 else None
@njit(cache=True)
def masque(z, dj, monte, doux):                                    # ombre d'une lumière rasante venue du nord (dj = ±1 : nord-ouest, nord-est), de 0 à 255
    h, w = z.shape; o = np.zeros((h, w), np.uint8); r = np.full(w, -1e30, np.float32); rn = np.empty(w, np.float32)
    for i in range(h):
        for j in range(w):
            g = z[i, j] + monte * i; q = j - dj; rm = r[q] if 0 <= q < w else -1e30; d = rm - g
            if d > 0: o[i, j] = 255 if d >= doux else int(255 * d / doux)
            rn[j] = max(rm, g)
        r, rn = rn, r
    return o
def lumiere_du_ciel(z, e=20, ex=2.0):                              # part du ciel cachée par le relief, sur huit directions (0 : ciel ouvert, 255 : fond de gorge)
    tot = np.zeros(z.shape, "f4"); pente = np.tan(np.radians(e)) / ex
    for zz, defait in ((z, lambda a: a), (z[::-1], lambda a: a[::-1])):
        for dj in (-1, 0, 1): tot += defait(masque(zz, dj, float(pente * RES * (2 ** 0.5 if dj else 1)), 40.0))
    zt = np.ascontiguousarray(z.T)
    for zz, defait in ((zt, lambda a: a.T), (zt[::-1], lambda a: a[::-1].T)): tot += defait(masque(zz, 0, float(pente * RES), 40.0))
    del zt; return np.round(gaussian_filter(tot / 8, 1.0)).astype("u1")
cie = lumiere_du_ciel(zc) if CIEL > 0 else None
print(f"relief {time.time() - t0:.0f} s", flush=True)

# --- vue inclinée : chaque point remonte vers le nord en proportion de son altitude ; ce qui est derrière une crête disparaît -------
@njit(parallel=True, cache=True)
def vue_oblique(dz):                                               # dz : décalage en cellules -> pour chaque pixel affiché, la ligne de la cellule que l'on y voit
    h, w = dz.shape; src = np.empty((h, w), np.int32)
    for j in prange(w):
        haut = h                                                  # on remonte du sud (premier plan) vers le nord : `haut` est la limite déjà peinte
        for i in range(h - 1, -1, -1):
            t = int(np.floor(i - dz[i, j] + 0.5))
            if t < 0: t = 0
            if t < haut:
                for r in range(t, haut): src[r, j] = i
                haut = t
        for r in range(haut): src[r, j] = 0
    return src
@njit(parallel=True, cache=True)
def visibles(dz, tol):                                             # une cellule est cachée si une autre, plus au sud, se projette plus au nord qu'elle (de plus de tol cellules)
    h, w = dz.shape; v = np.zeros((h, w), np.bool_)
    for j in prange(w):
        m = 1e9
        for i in range(h - 1, -1, -1):
            t = i - dz[i, j]
            if t <= m + tol: v[i, j] = True
            if t < m: m = t
    return v
@njit(parallel=True, cache=True)
def derriere(src):                                                 # ombre portée au pied des crêtes, du côté caché : elle détache les plans
    h, w = src.shape; o = np.zeros((h, w), np.float32)
    for j in prange(w):
        a = 0.0
        for r in range(h - 2, -1, -1):
            s = (src[r + 1, j] - src[r, j] - 1) / 60.0             # nombre de cellules cachées entre deux lignes affichées
            a = max(0.96 * a, min(s, 1.0)); o[r, j] = a
    return o
SRC = ZD = VIS = OMBRE = None
if INCLINE > 0: ZD = KOB * gaussian_filter(zc, 2.0); dzc = ZD / RES; SRC = vue_oblique(dzc); VIS = visibles(dzc, 4000 / RES); OMBRE = derriere(SRC); del dzc
del zc
mw2, mh2 = (round(mw * (1 + PF)), round(mh * (1 + PF))) if PF else (mw, mh)                       # image intermédiaire, avant la mise en perspective
PERSP = (mw2 * (1 + PF) / mw, 0.5 * mw2 * PF / mh, -0.5 * mw2 * PF, 0.0, mh2 * (1 + PF) / mh, 0.0, 0.0, PF / mh)
def sortie(a, filtre=Image.BILINEAR, vu=False):                   # champ de la grille de 100 m -> pixels de la carte (vue inclinée comprise) ; vu : déjà projeté
    if SRC is not None and not vu: a = np.take_along_axis(a, SRC, 0)
    if a.dtype == bool: a = a.view("u1") * np.uint8(255)
    im = Image.fromarray(a).resize((mw2, mh2), filtre)
    if PF: im = im.transform((mw, mh), Image.PERSPECTIVE, PERSP, Image.BILINEAR)
    return np.asarray(im)
hs_o = sortie(hs); del hs; omb_o = sortie(omb) if omb is not None else None; del omb; cie_o = sortie(cie) if cie is not None else None; del cie; terre_o = sortie(terre); lac_o = sortie(lac); prof_o = sortie(prof); del prof
dans_o = sortie(np.ones((H, W), bool), vu=True); ombre_o = sortie(OMBRE, vu=True) if OMBRE is not None else None; del OMBRE
occ = np.load(f"france/data/occsol_{RES}m.npz"); OCC = {m: sortie(occ[m]) for m in COUL}; del occ
# l'eau du littoral (lagunes, salins, estuaires, à moins de 6 km de la mer) garde le bleu clair de la mer ; l'eau de l'intérieur prend celui des rivières
cotier = np.repeat(np.repeat(distance_transform_edt(terre[::4, ::4]) * 4 * RES < 6000, 4, 0), 4, 1)[:H, :W]; cotier_o = sortie(cotier)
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
GRAIN = {"arbres": semis(1.4, 0.30, 1), "landes": semis(2.1, 0.24, 2), "humide": semis(2.6, 0.16, 3, long=1.3)}
def peint(f, h, grain):                                            # parts de chaque milieu (0-1), ombrage, textures -> couleur
    tot = sum(f.values())[..., None]; c = sum(f[m][..., None] * COUL[m] for m in f) / np.maximum(tot, 0.05); c = np.where(tot > 0.05, c, rgb(PAPIER))
    for m, (encre, a0, a1, force) in MOTIF.items():
        w_ = (np.clip((f[m] - a0) / (a1 - a0), 0, 1) * grain[m] * force)[..., None]; c = c * (1 - w_) + encre * w_
    hh = h[..., None]; return (c * (1 + RELIEF * hh) + np.maximum(-hh, 0) * np.array([-0.03, -0.01, 0.05], "f4")    # ombres légèrement bleutées,
            + np.maximum(hh, 0) * np.array([0.05, 0.025, -0.03], "f4"))                                                # pentes au soleil un peu dorées
# l'eau douce qui arrive en mer : un panache clair devant chaque embouchure, d'autant plus large que le fleuve est grand
QP = 8; mer8 = ~terre[::QP, ::QP]; h8, w8 = mer8.shape; pan = np.zeros((h8, w8), "f4"); embouchures = []
for i, j in zip(*np.nonzero((dr < 0) & (acc >= max(250.0, 20 * SEUIL)))):
    A = float(acc[i, j]); sig = 24000 * (A / 117700) ** 0.42 / (RES * QP); R = int(np.ceil(3.3 * sig)) + 8; ci, cj = i / QP, j / QP   # en cellules de 800 m
    i0, i1, j0, j1 = max(int(ci) - R, 0), min(int(ci) + R + 1, h8), max(int(cj) - R, 0), min(int(cj) + R + 1, w8); yy, xx = np.mgrid[i0:i1, j0:j1]
    d_ = np.hypot(yy - ci, xx - cj); m_ = mer8[i0:i1, j0:j1]
    if not (m_ & (d_ <= 6)).any(): continue                         # pas de mer à moins de 5 km : l'eau sort par une frontière
    large = m_ & (d_ <= 2 * sig + 4); dy, dx = yy[large].mean() - ci, xx[large].mean() - cj; n_ = np.hypot(dy, dx) or 1.0      # le large : là où est la mer alentour
    g = np.clip((A / 117700) ** 0.33, 0.12, 1) * np.exp(-((yy - ci - 0.7 * sig * dy / n_) ** 2 + (xx - cj - 0.7 * sig * dx / n_) ** 2) / (2 * sig ** 2))
    pan[i0:i1, j0:j1] = np.maximum(pan[i0:i1, j0:j1], g); embouchures.append((A, i, j))
print(f"{len(embouchures)} embouchures", flush=True)
pl_o = sortie((np.asarray(Image.fromarray(pan).resize((W, H), Image.BILINEAR)) * 255).astype("u1"))
FU = np.sqrt(np.array([f_[0] for f_ in FONDS]) / 5000); FC = np.array([rgb(f_[1]) for f_ in FONDS])
q = 4; d = distance_transform_edt(terre_o[::q, ::q] < 128) * q / PT           # un liseré plus soutenu le long de la côte
cote = np.asarray(Image.fromarray(np.exp(-d / (3.5 * F ** 0.5)).astype("f4")).resize((mw, mh), Image.BILINEAR)); del d
tl = gaussian_filter(terre_o.astype("f4") / 255, 0.22 * PT)   # pour le liseré de la côte
img = np.empty((mh, mw, 3), "u1")
for b in range(0, mh, 512):
    s = slice(b, min(b + 512, mh)); h = hs_o[s]; c = peint({m: OCC[m][s].astype("f4") / 255 for m in COUL}, h, {m: GRAIN[m][s] for m in GRAIN})
    t_ = (terre_o[s].astype("f4") / 255)[..., None]; l_ = (lac_o[s].astype("f4") / 255)[..., None]
    if cie_o is not None: c *= 1 - (cie_o[s].astype("f4") / 255 * CIEL)[..., None] * np.array([1.0, 0.94, 0.80], "f4")   # creux moins éclairés par le ciel
    if omb_o is not None: c *= 1 - (omb_o[s].astype("f4") / 255 * OMBRES)[..., None] * np.array([1.0, 0.92, 0.70], "f4")   # ombres portées, un peu bleutées
    pr = prof_o[s].astype("f4") / 255; mer = np.stack([np.interp(pr, FU, FC[:, b_]) for b_ in range(3)], -1) * (1 + 0.60 * h[..., None])   # la mer : teinte de la profondeur, fonds ombrés
    mer += (rgb(MER_COTE) - mer) * (0.50 * cote[s])[..., None]; k = (pl_o[s].astype("f4") / 255)[..., None] * 0.88; mer = mer * (1 - k) + rgb(PANACHE) * k
    e_ = t_ * (OCC["eau"][s].astype("f4") / 255)[..., None]; k = (cotier_o[s].astype("f4") / 255)[..., None]   # l'eau vue d'avion : un aplat, sans ombre ni relief
    c = t_ * c + (1 - t_) * mer; c = c * (1 - e_) + e_ * (k * rgb(LAGUNE) + (1 - k) * rgb(LAC)); c = l_ * rgb(LAC) + (1 - l_) * c
    if ombre_o is not None: c *= 1 - 0.30 * ombre_o[s][..., None]
    k = (4 * tl[s] * (1 - tl[s]))[..., None] * 0.7; c = c * (1 - k) + rgb(COTE) * k
    k = (dans_o[s].astype("f4") / 255)[..., None]; c = k * c + (1 - k) * rgb(PAPIER)                  # hors du cadre incliné : le papier
    img[s] = np.clip(c * 255 + 0.5, 0, 255).astype("u1")
del hs_o, terre_o, lac_o, cote, tl, OCC, prof_o, pl_o, dans_o, ombre_o, omb_o, cie_o
print(f"fond {time.time() - t0:.0f} s", flush=True)

# --- la page -------------------------------------------------------------------------------------------------------------------
fig = plt.figure(figsize=(pw / DPI, ph / DPI), dpi=DPI, facecolor=PAPIER)
pg = fig.add_axes([0, 0, 1, 1]); pg.set_axis_off(); pg.set_xlim(0, pw / U); pg.set_ylim(0, PHU)          # la maquette, en millimètres de l'A3
ax = fig.add_axes([marge / pw, bas / ph, mw / pw, mh / ph]); ax.set_axis_off(); ax.set_xlim(X0, X1); ax.set_ylim(Y0, YT)   # la carte, en mètres affichés (Lambert-93 si la vue est verticale)
fig.figimage(img, xo=marge, yo=bas, zorder=-1); del img            # le fond, pixel pour pixel
ax.add_patch(Polygon(np.array([vers(X0, Y0), vers(X1, Y0), vers(X1, Y1), vers(X0, Y1)], float), closed=True, fill=False, edgecolor=ENCRE, lw=0.5 * F, zorder=20, clip_on=False))
REND = fig.canvas.get_renderer(); mm = lambda t: t * 25.4 / 72     # points -> millimètres
def texte(x, y, s, style="regular", t=7.2, coul=ENCRE, **kw): return pg.text(x, y, s, fontproperties=police(style, t * F), color=coul, **{"va": "baseline", "zorder": 9, **kw})
def boite(o): return o.get_window_extent(REND).transformed(pg.transData.inverted())
def larg_mm(s, style, t): return mm(text_to_path.get_text_width_height_descent(s, police(style, t), False)[0])
def coupe(s, style, t, l):                                         # coupe un paragraphe à la largeur l (mm de la maquette)
    lignes, cur = [], ""
    for mot in [m for m in s.split(" ") if m]:                     # une espace insécable (\u00a0) colle deux mots
        essai = (cur + " " + mot).strip()
        if cur and larg_mm(essai, style, t) > l: lignes.append(cur); cur = mot
        else: cur = essai
    return lignes + [cur]
def para(x, y, s, l, style="regular", t=7.2, coul=ENCRE, inter=1.34):   # écrit un paragraphe à partir de la ligne de base y ; rend la ligne de base suivante
    for li in coupe(s, style, t, l): texte(x, y, li, style, t, coul); y -= mm(t) * inter
    return y

# --- ce qui est montré, épaisseurs, grilles d'occupation -------------------------------------------------------------------------
montre = (acc >= SEUIL) & (dr >= 0) & ~lac                        # l'eau de tout le cadre : pas de rupture à la frontière
sur_lac = (np.load(f"france/data/occsol_{RES}m.npz")["eau"] >= 200) & (acc < 1500) & ~cotier   # un petit filet sur l'eau d'un lac : c'est le lac qu'on voit, pas un ruisseau (non tracé, mais le nom peut y passer)
if VIS is not None: montre &= VIS                                  # vue inclinée : ce qui coule derrière une montagne ne se voit pas
L_MIN = 0.22 * KT; FILET = env("FILET", 0.12) * KT; EXPO = np.log((L_MAX - FILET) / L_MIN) / np.log(117700 / SEUIL)
def largeur(a): return FILET + L_MIN * (np.maximum(a, SEUIL) / SEUIL) ** EXPO  # points : du premier filet (FILET + L_MIN) au fleuve ; FILET épaissit les capillaires
def couleur(a): u = np.clip(np.log10(np.maximum(a, SEUIL) / SEUIL) / np.log10(1500 / SEUIL), 0, 1); return rgb(CLAIR) * (1 - u) + rgb(COURS) * u   # les filets en bleu plus clair
DI = np.array([-1, -1, 0, 1, 1, 1, 0, -1]); DJ = np.array([0, 1, 1, 1, 0, -1, -1, -1])
def decal(i, j): return ZD[i, j] if ZD is not None else 0.0          # remontée vers le nord (vue inclinée), en mètres
def carte_ij(i, j): return vers(X0 + (np.asarray(j) + 0.5) * RES, Y1 - (np.asarray(i) + 0.5) * RES, decal(i, j))   # centre d'une cellule -> carte affichée
si, sj = np.nonzero(montre); sa = acc[si, sj]; sd = dr[si, sj]; sx, sy = carte_ij(si, sj)   # les cellules tracées
GR = 0.5                                                          # grilles de la carte, au demi-point
GW, GH = int(mw / PT / GR) + 1, int(mh / PT / GR) + 1; occupe = np.zeros((GH, GW), bool); trou = np.zeros((GH, GW), bool); AMAX = np.zeros((GH, GW), "f4")
def g_xy(x, y): return ((np.asarray(x) - X0) / MPP / GR).astype(int), ((YT - np.asarray(y)) / MPP / GR).astype(int)
gx, gy = g_xy(sx, sy); ok = (gx >= 0) & (gx < GW) & (gy >= 0) & (gy < GH); np.maximum.at(AMAX, (gy[ok], gx[ok]), sa[ok]); sgx, sgy, sok = gx, gy, ok   # plus grande surface drainée par case
DISQUES = {}
def disque(r):
    if r not in DISQUES: o = np.arange(-r, r + 1); DISQUES[r] = (o[:, None] ** 2 + o[None] ** 2) <= r * r
    return DISQUES[r]
def libre(gx, gy, r):
    d = disque(r)
    for x, y in zip(gx, gy):
        if x - r < 0 or y - r < 0 or x + r >= GW or y + r >= GH: return False
        if (occupe[y - r:y + r + 1, x - r:x + r + 1] & d).any(): return False
    return True
def marque(g, gx, gy, r):
    d = disque(r)
    for x, y in zip(gx, gy):
        if r <= x < GW - r and r <= y < GH - r: g[y - r:y + r + 1, x - r:x + r + 1] |= d
def dessous(x, y, r_pt):                                           # plus grande surface drainée qui passe sous un texte
    r = int(np.ceil(r_pt / GR)); m = 0.0
    for gx, gy in zip(*g_xy(x, y)): m = max(m, float(AMAX[max(gy - r, 0):gy + r + 1, max(gx - r, 0):gx + r + 1].max(initial=0)))
    return m
def grand_voisin(x, y, r_pt, seuil): return dessous(x, y, r_pt) > seuil   # un cours d'eau bien plus grand passe-t-il sous le nom ?
CACHE = {}
def glyphe(ch, style, t):
    k = (ch, style, t)
    if k not in CACHE: CACHE[k] = TextPath((0, 0), ch, size=t, prop=police(style, t))
    return CACHE[k]
def avances(s, style, t):
    fp = police(style, t); w = [text_to_path.get_text_width_height_descent(s[:k], fp, ismath=False)[0] if k else 0 for k in range(len(s) + 1)]
    return np.array(w[:-1]), np.diff(w)
glyphes = []                                                       # (chemin de la lettre en mètres, sorte, épaisseur du halo en points)
def pose(s, style, t, cx, cy, ang, adv, sorte, halo=0.0):
    for ch, x, y, a, av in zip(s, cx, cy, ang, adv):
        if ch == " ": continue
        g = glyphe(ch, style, t); v = g.vertices - [av / 2, 0.33 * t]; c, si_ = np.cos(a), np.sin(a)
        glyphes.append((Path(np.c_[v[:, 0] * c - v[:, 1] * si_, v[:, 0] * si_ + v[:, 1] * c] * MPP + [x, y], g.codes), sorte, halo))
def a_plat(s, style, t, x, y, esp=0.0, ancre="c", angle=0.0):      # texte droit : centres des lettres, selon l'ancrage (g, c, d) et l'angle
    pen, adv = avances(s, style, t); pen = pen + esp * t * np.arange(len(s)); L = pen[-1] + adv[-1]; o = (pen + adv / 2 - {"g": 0, "c": L / 2, "d": L}[ancre]) * MPP
    return x + o * np.cos(angle), y + o * np.sin(angle), adv

# --- mers et pays voisins, lacs, villes : posés avant les cours d'eau, qui les contournent ------------------------------------------
REPERES = [("MANCHE", 0.25, 0.865, "mer", 9.5), ("OCÉAN", 0.095, 0.507, "mer", 9.5), ("ATLANTIQUE", 0.095, 0.477, "mer", 9.5), ("MER MÉDITERRANÉE", 0.745, 0.085, "mer", 9.5),
           ("Golfe de Gascogne", 0.085, 0.36, "mer", 7), ("Golfe du Lion", 0.60, 0.150, "mer", 7),
           ("BELGIQUE", 0.610, 0.940, "pays", 7.2), ("LUX.", 0.718, 0.848, "pays", 7.2), ("ALLEMAGNE", 0.877, 0.830, "pays", 7.2), ("SUISSE", 0.826, 0.551, "pays", 7.2),
           ("ITALIE", 0.876, 0.376, "pays", 7.2), ("ESPAGNE", 0.138, 0.118, "pays", 7.2), ("ANDORRE", 0.421, 0.107, "pays", 5.6), ("ROYAUME-UNI", 0.36, 0.985, "pays", 7.2), ("PAYS-BAS", 0.70, 1.015, "pays", 7.2)]
def ij(x, y): return int((Y1 - y) / RES), int((x - X0) / RES)
for s, fx, fy, sorte, t in REPERES:                                # en fractions de la carte verticale
    xr, yr = X0 + fx * WM, Y0G + fy * (Y1G - Y0G); xr, yr = vers(xr, yr, decal(*ij(xr, yr)))    # fractions de la grille de la France
    t *= KT; st = "medium_italique" if sorte == "mer" else "medium"; cx, cy, adv = a_plat(s, st, t, xr, yr, 0.35 if s.isupper() else 0.06)
    pose(s, st, t, cx, cy, np.zeros(len(s)), adv, sorte, 0.36 * t if sorte == "pays" else 0.0); marque(occupe, *g_xy(cx, cy), int((0.55 * t + 1) / GR))
gx_, gy_ = L93(-0.86, 45.38); t = 5.4 * KT; an = np.radians(-55); p0, p1 = vers(gx_, gy_), vers(gx_ + 1000 * np.cos(an), gy_ + 1000 * np.sin(an))
(gx_, gy_), an = p0, np.arctan2(p1[1] - p0[1], p1[0] - p0[0]); cx, cy, adv = a_plat("Gironde", "medium_italique", t, gx_, gy_, 0.08, "c", an)   # l'estuaire, nom couché dans son axe
pose("Gironde", "medium_italique", t, cx, cy, np.full(7, an), adv, "mer"); marque(occupe, *g_xy(cx, cy), int((0.55 * t + 1) / GR)); marque(trou, *g_xy(cx, cy), int((0.55 * t + 1) / GR))
VILLES = [("Paris", 2.3522, 48.8566, 1), ("Marseille", 5.3698, 43.2965, 2), ("Lyon", 4.8357, 45.7640, 2), ("Toulouse", 1.4442, 43.6047, 2), ("Nice", 7.2620, 43.7102, 2),
    ("Nantes", -1.5536, 47.2184, 2), ("Strasbourg", 7.7521, 48.5734, 2), ("Montpellier", 3.8767, 43.6108, 2), ("Bordeaux", -0.5792, 44.8378, 2), ("Lille", 3.0573, 50.6292, 2),
    ("Rennes", -1.6778, 48.1173, 2), ("Reims", 4.0317, 49.2583, 3), ("Le Havre", 0.1079, 49.4944, 3), ("Saint-Étienne", 4.3872, 45.4397, 3), ("Toulon", 5.9280, 43.1242, 3),
    ("Grenoble", 5.7245, 45.1885, 3), ("Dijon", 5.0415, 47.3220, 3), ("Angers", -0.5632, 47.4784, 3), ("Nîmes", 4.3601, 43.8367, 3), ("Clermont-Ferrand", 3.0870, 45.7772, 3),
    ("Le Mans", 0.1996, 48.0061, 3), ("Brest", -4.4861, 48.3904, 3), ("Tours", 0.6848, 47.3941, 3), ("Amiens", 2.2957, 49.8941, 3), ("Limoges", 1.2611, 45.8336, 3),
    ("Metz", 6.1757, 49.1193, 3), ("Perpignan", 2.8954, 42.6887, 3), ("Besançon", 6.0241, 47.2378, 3), ("Orléans", 1.9093, 47.9029, 3), ("Rouen", 1.0993, 49.4432, 3),
    ("Mulhouse", 7.3359, 47.7508, 3), ("Caen", -0.3707, 49.1829, 3), ("Nancy", 6.1844, 48.6921, 3), ("Poitiers", 0.3404, 46.5802, 3), ("La Rochelle", -1.1511, 46.1603, 3),
    ("Pau", -0.3708, 43.2951, 3), ("Bayonne", -1.4748, 43.4929, 3), ("Ajaccio", 8.7369, 41.9192, 3), ("Bastia", 9.4509, 42.6973, 3), ("Avignon", 4.8055, 43.9493, 3),
    ("Troyes", 4.0744, 48.2973, 3), ("Bourges", 2.3988, 47.0810, 3), ("Calais", 1.8587, 50.9513, 3),
    ("Dunkerque", 2.3768, 51.0343, 4), ("Valence", 4.8924, 44.9334, 4), ("Chambéry", 5.9178, 45.5646, 4), ("Annecy", 6.1294, 45.8992, 4), ("Quimper", -4.0973, 47.9960, 4),
    ("Lorient", -3.3702, 47.7482, 4), ("Vannes", -2.7603, 47.6582, 4), ("Saint-Brieuc", -2.7657, 48.5144, 4), ("Saint-Nazaire", -2.2137, 47.2735, 4), ("Cherbourg", -1.6222, 49.6337, 4),
    ("Chartres", 1.4892, 48.4439, 4), ("Nevers", 3.1590, 46.9896, 4), ("Auxerre", 3.5731, 47.7982, 4), ("Mâcon", 4.8286, 46.3069, 4), ("Aurillac", 2.4439, 44.9308, 4),
    ("Rodez", 2.5748, 44.3506, 4), ("Albi", 2.1481, 43.9298, 4), ("Tarbes", 0.0781, 43.2328, 4), ("Agen", 0.6208, 44.2033, 4), ("Périgueux", 0.7212, 45.1840, 4),
    ("Angoulême", 0.1562, 45.6484, 4), ("Niort", -0.4594, 46.3237, 4), ("Laval", -0.7700, 48.0707, 4), ("Charleville-Mézières", 4.7200, 49.7623, 4), ("Épinal", 6.4496, 48.1724, 4),
    ("Colmar", 7.3585, 48.0794, 4), ("Gap", 6.0786, 44.5594, 4), ("Digne-les-Bains", 6.2356, 44.0925, 4), ("Montauban", 1.3550, 44.0175, 4), ("Béziers", 3.2158, 43.3442, 4),
    ("Carcassonne", 2.3537, 43.2130, 4), ("Le Puy-en-Velay", 3.8850, 45.0433, 4), ("Mende", 3.4991, 44.5181, 4), ("Brive-la-Gaillarde", 1.5333, 45.1590, 4),
    ("Châteauroux", 1.6913, 46.8103, 4), ("Blois", 1.3359, 47.5861, 4), ("Saint-Malo", -2.0260, 48.6493, 4), ("Boulogne-sur-Mer", 1.6135, 50.7264, 4), ("Arras", 2.7772, 50.2910, 4),
    ("Saint-Quentin", 3.2876, 49.8489, 4), ("Beauvais", 2.0801, 49.4295, 4), ("Évreux", 1.1508, 49.0241, 4), ("Alençon", 0.0931, 48.4329, 4), ("La Roche-sur-Yon", -1.4269, 46.6705, 4),
    ("Mont-de-Marsan", -0.4994, 43.8903, 4), ("Auch", 0.5864, 43.6465, 4), ("Foix", 1.6054, 42.9647, 4), ("Belfort", 6.8628, 47.6397, 4), ("Lons-le-Saunier", 5.5544, 46.6744, 4),
    ("Bourg-en-Bresse", 5.2281, 46.2052, 4), ("Roanne", 4.0703, 46.0360, 4), ("Montluçon", 2.6033, 46.3408, 4), ("Moulins", 3.3340, 46.5660, 4), ("Chalon-sur-Saône", 4.8530, 46.7808, 4),
    ("Chaumont", 5.1390, 48.1113, 4), ("Bar-le-Duc", 5.1620, 48.7731, 4), ("Châlons-en-Champagne", 4.3630, 48.9566, 4), ("Laon", 3.6200, 49.5641, 4), ("Guéret", 1.8720, 46.1690, 4),
    ("Tulle", 1.7697, 45.2670, 4), ("Cahors", 1.4410, 44.4491, 4), ("Privas", 4.5990, 44.7353, 4), ("Vesoul", 6.1550, 47.6230, 4), ("Saint-Lô", -1.0900, 49.1160, 4),
    ("Arles", 4.6278, 43.6767, 4), ("Narbonne", 3.0034, 43.1839, 4), ("Cannes", 7.0174, 43.5528, 4), ("Valenciennes", 3.5235, 50.3570, 4), ("Montélimar", 4.7500, 44.5580, 4),
    # les voisins, nommés en français : jamais plus grands qu'une préfecture de région
    ("Genève", 6.143, 46.204, 3), ("Turin", 7.686, 45.070, 3), ("Milan", 9.190, 45.464, 3), ("Barcelone", 2.173, 41.385, 3), ("Bruxelles", 4.352, 50.847, 3), ("Zurich", 8.541, 47.377, 3),
    ("Cologne", 6.960, 50.938, 3), ("Francfort", 8.682, 50.110, 3), ("Luxembourg", 6.130, 49.611, 3), ("Saragosse", -0.889, 41.649, 3), ("Bilbao", -2.935, 43.263, 3), ("Gênes", 8.946, 44.405, 3),
    ("Lausanne", 6.633, 46.520, 4), ("Berne", 7.447, 46.948, 4), ("Bâle", 7.588, 47.560, 4), ("Lucerne", 8.310, 47.050, 4), ("Aoste", 7.320, 45.737, 4), ("Saint-Sébastien", -1.981, 43.318, 4),
    ("Pampelune", -1.645, 42.812, 4), ("Lérida", 0.620, 41.617, 4), ("Gérone", 2.821, 41.979, 4), ("Huesca", -0.408, 42.136, 4), ("Andorre-la-Vieille", 1.521, 42.507, 4), ("Liège", 5.571, 50.633, 4),
    ("Gand", 3.717, 51.054, 4), ("Charleroi", 4.444, 50.411, 4), ("Namur", 4.867, 50.465, 4), ("Sarrebruck", 6.996, 49.234, 4), ("Trèves", 6.641, 49.750, 4), ("Coblence", 7.589, 50.356, 4),
    ("Mayence", 8.247, 49.993, 4), ("Mannheim", 8.466, 49.487, 4), ("Karlsruhe", 8.404, 49.007, 4), ("Stuttgart", 9.180, 48.775, 4), ("Fribourg-en-Brisgau", 7.842, 47.999, 4),
    ("Constance", 9.175, 47.660, 4), ("Monaco", 7.420, 43.738, 4), ("Plymouth", -4.143, 50.375, 4), ("Southampton", -1.404, 50.904, 4), ("Brighton", -0.137, 50.822, 4)]
V_STYLE = {1: ("demi", 6.8, 1.55), 2: ("demi", 5.9, 1.25), 3: ("medium", 5.2, 1.0), 4: ("medium", 4.8, 0.85)}      # (police, taille, rayon du rond) en points
bati = np.load(f"france/data/occsol_{RES}m.npz")["bati"]; ronds = []; n_villes = 0; cachees = []
for nom, lon, lat, niv in VILLES:
    if niv > NIVEAU_VILLES: continue
    x, y = L93(lon, lat)
    if not (X0 + 4000 < x < X1 - 4000 and Y0 + 4000 < y < Y1 - 4000): continue
    i, j = ij(x, y); w = 30; b = gaussian_filter(bati[i - w:i + w + 1, j - w:j + w + 1].astype("f4"), 8)   # le rond se cale sur le cœur bâti, à 3 km près
    di, dj = np.unravel_index(np.argmax(b), b.shape); i, j = i - w + di, j - w + dj; x, y = carte_ij(i, j)
    if VIS is not None and not VIS[i, j]:                           # derrière une montagne : les petites villes sont laissées de côté
        cachees.append(nom)
        if niv >= 4: continue
    st, t, r = V_STYLE[niv]; t *= KT; r *= KT; e_ = (r + 0.40 * t) * MPP; h_ = (r + 0.62 * t) * MPP; choix = None
    for ancre, ox, oy in (("g", e_, 0), ("d", -e_, 0), ("g", 0.5 * r * MPP, h_), ("g", 0.5 * r * MPP, -h_), ("d", -0.5 * r * MPP, h_), ("d", -0.5 * r * MPP, -h_), ("c", 0, h_), ("c", 0, -h_)):
        cx, cy, adv = a_plat(nom, st, t, x + ox, y + oy, 0.02, ancre); gx, gy = g_xy(cx, cy); rr = int(np.ceil((0.5 * t + 0.6) / GR))
        if not libre(gx, gy, rr): continue
        gene = dessous(cx, cy, 0.8 * t); gene = 0.0 if gene < 150 else gene        # on prend la place qui recouvre le plus petit cours d'eau
        if choix is None or gene < choix[0]: choix = (gene, cx, cy, adv, gx, gy, rr)
        if not gene: break
    gx, gy = g_xy([x], [y]); marque(occupe, gx, gy, int(np.ceil((r + 0.8) / GR))); ronds.append((x, y, r))
    if choix: _, cx, cy, adv, gx, gy, rr = choix; marque(occupe, gx, gy, rr); pose(nom, st, t, cx, cy, np.zeros(len(nom)), adv, "ville", 0.34 * t); n_villes += 1
del bati
n_lacs = 0
for p, a, n in sorted([(p, a, NL.get(f"{p.x:.0f},{p.y:.0f}")) for p, a in lacs_fr] + [(p, a, n) for p, n, a in lacs_etr], key=lambda l: -l[1]):   # nom horizontal au centre
    if not n or not n.startswith(("Lac", "Étang", "le Léman", "Retenue", "Réservoir")): continue
    if not (X0 < p.x < X1 and Y0 < p.y < Y1): continue
    n = n.split(" (")[0]; t = (5.4 if a > 100 else 4.7) * KT; cx, cy, adv = a_plat(n, "medium_italique", t, *vers(p.x, p.y, decal(*ij(p.x, p.y))), 0.02)
    gx, gy = g_xy(cx, cy); r = int((0.5 * t + 0.6) / GR)
    px_ = np.r_[cx, cx, cx[0] - 0.45 * t * MPP, cx[-1] + 0.45 * t * MPP]; py_ = np.r_[cy - 0.42 * t * MPP, cy + 0.42 * t * MPP, cy[0], cy[-1]]   # le nom tient-il dans le lac ?
    blanc = not INCLINE and bool(lac[np.clip(((Y1 - py_) / RES).astype(int), 0, H - 1), np.clip(((px_ - X0) / RES).astype(int), 0, W - 1)].all())
    if libre(gx, gy, r): marque(occupe, gx, gy, r); pose(n, "medium_italique", t, cx, cy, np.zeros(len(n)), adv, "blanc" if blanc else "eau", 0.0 if blanc else 0.30 * t); n_lacs += 1   # en blanc dans le lac, comme dans un ruban

# --- les noms des cours d'eau, des plus importants aux plus petits ---------------------------------------------------------------
# styles par surface du bassin versant : (police, taille en points, espacement des lettres en em, distance en cm entre deux répétitions)
LETTRES = env("LETTRES", 0.94)                                     # toutes les lettres des noms un peu plus petites : 5,5 points pour les plus petites à l'A1
STYLE = {1: ("demi_italique", 7.0 * LETTRES, 0.10, 4.5), 2: ("demi_italique", 5.9 * LETTRES, 0.05, 5.0), 3: ("demi_italique", 5.3 * LETTRES, 0.03, 6.5), 4: ("etroit_italique", 4.9 * LETTRES, 0.02, 9)}
# les plus petits en lettres étroites : à 4,9 points, l'œil des lettres a la hauteur de l'Avenir de 4,7 points, et le nom est 18 % plus court
NOMS_MAX = int(env("NOMS_MAX", 1001)); MARGE_NOM = env("MARGE_NOM", 1.04)   # 1001 cours d'eau nommés au plus, comme le titre ; le tracé dépasse le nom de 4 %
BORNE = {1: 20000, 2: 5000, 3: 1000, 4: 0}; classe = lambda a: 1 if a >= 20000 else 2 if a >= 5000 else 3 if a >= 1000 else 4
RUBAN = 1.12                                                      # au-dessus de RUBAN_MIN, le lit s'élargit en ruban bleu (RUBAN × taille des lettres) et le nom s'y écrit en blanc
rubans = []; refus = {}
d = np.load(f"france/data/noms_cadre_{RES}m.npz"); NOMS, OFF, CEL = list(d["noms"]), d["off"], d["cel"]
BV = np.array([acc.flat[CEL[OFF[k + 1] - 1]] for k in range(len(NOMS))]); deja = {}; n_noms = n_poses = 0
pris = np.zeros(H * W, bool)                                       # cellules déjà attribuées à un cours d'eau plus important : un bras ou un affluent qui les longe ne s'y écrit pas
def essaie(nom, c, x, y, ok, cl, ruban):                           # pose le nom autant de fois que le tracé le permet, dans le style de la classe cl ; rend le nombre de poses
    style, t, esp, rep = STYLE[cl]; t *= KT; rep_m = rep * F ** 0.5 / 2.54 * 72 * MPP;
    def non(q_): d_ = refus.setdefault(nom, {}); d_[q_] = d_.get(q_, 0) + 1
    pen, adv = avances(nom, style, t); pen = pen + esp * t * np.arange(len(nom)); Lm = (pen[-1] + adv[-1]) * MPP
    sig = max(2.0, 0.8 * t * MPP / RES); xs = gaussian_filter1d(x, sig, mode="nearest"); ys = gaussian_filter1d(y, sig, mode="nearest")
    xa = gaussian_filter1d(x, sig * 1.8, mode="nearest"); ya = gaussian_filter1d(y, sig * 1.8, mode="nearest"); dxa, dya = np.gradient(xa), np.gradient(ya)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]; S = s[-1]
    if S < Lm * MARGE_NOM: non("trop court"); return 0
    mauvais = np.r_[0, np.cumsum(~ok)]; bons = np.nonzero(ok)[0]; milieu = (s[bons[0]] + s[bons[-1]]) / 2 if bons.size else S / 2
    debuts = np.arange(0, S - Lm, max(Lm / 6, 2 * RES)); debuts = debuts[np.argsort(np.abs(debuts + Lm / 2 - milieu))]
    places = []; nmax = 1 + int(S / rep_m); r = int(np.ceil(((RUBAN / 2 if ruban else 0.5) * t + 0.5) / GR)); pad = 0.45 * t * MPP
    for s0 in debuts:
        if len(places) >= nmax: break
        if any(abs(s0 - q_) < rep_m for q_ in places): continue
        k0, k1 = np.searchsorted(s, [s0, s0 + Lm]); k1 = min(k1, len(s) - 1)
        if mauvais[k1 + 1] - mauvais[k0] > 0: non("hors du trait"); continue
        sc = s0 + (pen + adv / 2) * MPP; cx = np.interp(sc, s, xs); cy = np.interp(sc, s, ys); sens = 0.0
        if cx[-1] < cx[0] - 0.3 * Lm:                                # on lit de gauche à droite : le nom part de l'autre bout
            sc = s0 + Lm - (pen + adv / 2) * MPP; cx = np.interp(sc, s, xs); cy = np.interp(sc, s, ys); sens = np.pi
        ang = np.unwrap(np.arctan2(np.interp(sc, s, dya), np.interp(sc, s, dxa)) + sens)
        if len(ang) > 1 and (np.abs(np.diff(ang)).max() > 0.33 or np.ptp(ang) > 1.0): non("trop courbe"); continue
        if np.hypot(x[k0:k1 + 1] - xs[k0:k1 + 1], y[k0:k1 + 1] - ys[k0:k1 + 1]).max() > (0.6 if ruban else 0.45) * t * MPP: non("méandres"); continue
        if any(np.hypot(cx.mean() - a_, cy.mean() - b_) < 0.6 * rep_m for a_, b_ in deja.get(nom, [])): non("déjà nommé à côté"); continue   # homonymes et autres tronçons du même nom
        if ruban: ss = np.linspace(max(s0 - pad, 0), min(s0 + Lm + pad, S), max(10, int((Lm + 2 * pad) / (0.7 * MPP)))); px, py = np.interp(ss, s, xs), np.interp(ss, s, ys); gx, gy = g_xy(px, py)
        else: gx, gy = g_xy(cx, cy)
        if not libre(gx, gy, r): non("place prise"); continue
        amax = acc.flat[c[k0:k1 + 1]].max()
        if grand_voisin(cx, cy, 0.55 * t, max(1.6 * amax, amax + 20)): non("plus grand que lui dessous"); continue
        marque(occupe, gx, gy, r)
        if ruban: rubans.append((np.c_[px, py], RUBAN * t)); pose(nom, style, t, cx, cy, ang, adv, "blanc")   # le ruban suit la même courbe que les lettres, un peu au-delà des deux bouts
        else: pose(nom, style, t, cx, cy, ang, adv, "eau", 0.34 * t); marque(trou, gx, gy, int(np.ceil((0.5 * t + 0.5) / GR)))
        places.append(s0); deja.setdefault(nom, []).append((cx.mean(), cy.mean()))
    return len(places)
for k in np.lexsort((-np.diff(OFF), -BV)):                         # du plus grand bassin au plus petit ; à bassin égal, le plus long d'abord
    if n_noms >= NOMS_MAX: break
    c = CEL[OFF[k]:OFF[k + 1]]; i, j = np.divmod(c, W); x, y = carte_ij(i, j); ok = montre.flat[c] & ~pris[c]; pris[c] = True
    if not ok.any() or (BV[k] >= 400 and NOMS[k].startswith(("Ruisseau", "Ravin", "Riou", "Rec ", "Còrrec", "Rau "))): continue   # un « ruisseau » de 400 km² : c'est le tracé d'un autre
    for cl in range(classe(BV[k]), 5):                              # un grand cours d'eau trop court ou trop sinueux pour son nom : on réessaie en plus petit
        n = essaie(NOMS[k], c, x, y, ok, cl, BV[k] >= RUBAN_MIN)
        if n: n_noms += 1; n_poses += n; break
for nom in SUIVI & set(refus): print(f"   {nom} : {refus[nom]}")
print(f"{n_noms} cours d'eau nommés ({n_poses} étiquettes), {n_lacs} lacs, {n_villes} villes, {time.time() - t0:.0f} s" + (f" · villes cachées par le relief : {', '.join(cachees)}" if cachees else ""), flush=True)

# --- vers quelle mer ? Chaque cellule de France est rattachée à l'exutoire où son eau quitte le pays, et chaque exutoire à une mer --
@njit(cache=True)
def exutoires(d1, w, di, dj):
    out = np.full(d1.size, -1, np.int32); pile = np.empty(400000, np.int32)
    for c0 in range(d1.size):
        if out[c0] >= 0: continue
        c = c0; n = 0
        while out[c] < 0 and d1[c] >= 0: pile[n] = c; n += 1; c = c + di[d1[c]] * w + dj[d1[c]]
        o = out[c] if out[c] >= 0 else c; out[c] = o
        for k in range(n): out[pile[k]] = o
    return out
MERS = [("Atlantique", "#a9cbe8"), ("Manche", "#f1d6a8"), ("mer du Nord", "#e6b0a2"), ("Méditerranée", "#a8dbc8")]
TOUR = [(-1.79, 43.37, 0), (-1.3, 44.6, 0), (-1.2, 46.0, 0), (-2.2, 47.0, 0), (-3.1, 47.5, 0), (-4.4, 47.8, 0), (-4.75, 48.05, 0), (-4.35, 48.33, 0), (-4.8, 48.42, 1),   # le tour de la France :
        (-4.6, 48.65, 1), (-3.0, 48.9, 1), (-1.6, 48.65, 1), (-1.9, 49.7, 1), (0.1, 49.5, 1), (1.5, 50.1, 1), (1.58, 50.87, 2), (2.55, 51.09, 2), (4.2, 50.0, 2),       # (longitude, latitude,
        (4.85, 49.8, 2), (5.8, 49.55, 2), (6.4, 49.47, 2), (8.23, 48.97, 2), (7.59, 47.59, 2), (7.10, 47.50, 3), (6.95, 47.26, 3), (6.70, 47.05, 3), (6.45, 46.85, 2),     # mer où va l'eau qui sort
        (6.20, 46.60, 2), (6.07, 46.44, 3), (6.3, 46.3, 3), (6.85, 46.4, 3), (7.0, 45.9, 3), (7.0, 45.0, 3), (7.5, 44.1, 3), (7.5, 43.78, 3), (6.6, 43.2, 3),              # entre ce point et le suivant)
        (5.0, 43.3, 3), (3.5, 43.25, 3), (3.17, 42.43, 3), (1.75, 42.5, 3), (0.7, 42.85, 3), (-0.3, 42.8, 3), (-1.3, 43.0, 0), (-1.79, 43.37, 0)]
BASSINS = [("Loire", -2.1, 47.28), ("Rhône", 4.85, 43.35), ("Garonne\nDordogne", -0.75, 45.3), ("Seine", 0.25, 49.43), ("Rhin", 8.2, 48.97), ("Adour", -1.52, 43.52), ("Moselle", 6.49, 49.65),
           ("Vilaine", -2.5, 47.5), ("Charente", -1.05, 45.95), ("Meuse", 4.83, 50.15), ("Somme", 1.6, 50.2), ("Escaut", 3.5, 50.45)]
accF = np.load(f"france/data/acc_{RES}m.npy"); drF = np.load(f"france/data/dir_{RES}m.npy"); frG = fr[PN:PN + HG]   # la France seule (statistiques de la légende)
m_ = (accF >= SEUIL) & (drF >= 0) & frG; i_, j_ = np.nonzero(m_); d_ = drF[i_, j_]; i_, j_ = i_ + DI[d_], j_ + DJ[d_]; k_ = (i_ >= 0) & (i_ < HG) & (j_ >= 0) & (j_ < W)
amont = np.zeros((HG, W), bool); amont[i_[k_], j_[k_]] = True; n_sources = int((m_ & ~amont).sum()); del m_, i_, j_, d_, k_, amont   # sources des ruisseaux de France
Q = 4; ex2 = exutoires(drF.ravel(), W, DI, DJ).reshape(HG, W)[::Q, ::Q]; del drF; fr2 = frG[::Q, ::Q]; u, inv = np.unique(ex2[fr2], return_inverse=True); ux = X0 + (u % W + 0.5) * RES; uy = Y1G - (u // W + 0.5) * RES
tx, ty = L93(np.array([t_[0] for t_ in TOUR]), np.array([t_[1] for t_ in TOUR])); dmin = np.full(u.size, np.inf); mer_u = np.zeros(u.size, int)
for k in range(len(TOUR) - 1):                                     # chaque exutoire prend la mer du segment du tour le plus proche
    vx, vy = tx[k + 1] - tx[k], ty[k + 1] - ty[k]; t_ = np.clip(((ux - tx[k]) * vx + (uy - ty[k]) * vy) / (vx * vx + vy * vy), 0, 1); d_ = np.hypot(ux - tx[k] - t_ * vx, uy - ty[k] - t_ * vy)
    m = d_ < dmin; dmin[m] = d_[m]; mer_u[m] = TOUR[k][2]
aire_u = np.bincount(inv) * (Q * RES) ** 2 / 1e6; france = aire_u.sum(); part = [aire_u[mer_u == k].sum() / france for k in range(4)]
grands = np.nonzero(aire_u >= 3000)[0]; rang = np.zeros(u.size, "u1"); rang[grands] = 1 + np.arange(grands.size)
cls2 = np.zeros(fr2.shape, "u1"); cls2[fr2] = mer_u[inv] + 1; bid2 = np.zeros(fr2.shape, "u1"); bid2[fr2] = rang[inv]
# lignes de partage des eaux entre deux mers : un pointillé sur les crêtes
from contourpy import contour_generator
partage = []
for k in range(1, 4):                                              # limite entre le versant k et les versants de numéro plus grand
    for l in contour_generator(z=np.ma.array((cls2 == k).astype("f4"), mask=cls2 < k)).lines(0.5):
        if len(l) < 25: continue                                   # moins de 10 km : une enclave du calcul
        cj_, ci_ = gaussian_filter1d(l[:, 0], 4, mode="nearest") * Q, gaussian_filter1d(l[:, 1], 4, mode="nearest") * Q + PN   # en cellules de 100 m du cadre
        zd = gaussian_filter1d(ZD[np.clip(ci_.astype(int), 0, H - 1), np.clip(cj_.astype(int), 0, W - 1)], 4, mode="nearest") if ZD is not None else 0.0
        partage.append(np.c_[vers(X0 + (cj_ + 0.5) * RES, Y1 - (ci_ + 0.5) * RES, zd)])
LP = 1.0 * KT; PER = 3.0 * LP                                      # diamètre des points et distance d'un point au suivant
for lw_, coul in ((1.9 * LP, "white"), (LP, ENCRE)):               # un point sombre cerclé de blanc : lisible sur la forêt comme sur la neige
    ax.add_collection(LineCollection(partage, colors=coul, linewidths=lw_, linestyles=[(0, (0.01 / lw_, (PER - 0.01) / lw_))], capstyle="round", zorder=3.4))
# la frontière de la France : tirets et points sombres sur un liseré clair, sous l'eau (seule limite tracée : le sol et l'eau continuent de part et d'autre)
bord_fr = []; etr, n_ = label(binary_opening(terre & ~fr, iterations=3))   # la terre étrangère, sans les liserés où les côtes de Natural Earth et des régions divergent
taille = np.bincount(etr.ravel()); pres = maximum_filter(fr[::4, ::4], size=27); colle = np.bincount(etr[::4, ::4][pres].ravel(), minlength=n_ + 1) > 0
vrai = (taille >= 2000) & ((taille >= 100000) | ~colle); vrai[0] = False   # plus de 20 km², et loin de la France (Jersey, Wight) ou grande (un pays) : pas une île ou une baie mal calée
etr = ~vrai[etr[::2, ::2]]
for l in contour_generator(z=etr.astype("f4")).lines(0.5):         # la France ou la mer d'un côté, un pays voisin de l'autre : pas la côte
    if len(l) < 4: continue
    cj_, ci_ = gaussian_filter1d(l[:, 0], 1.5, mode="nearest") * 2, gaussian_filter1d(l[:, 1], 1.5, mode="nearest") * 2
    zd = ZD[np.clip(ci_.astype(int), 0, H - 1), np.clip(cj_.astype(int), 0, W - 1)] if ZD is not None else 0.0
    bord_fr.append(np.c_[vers(X0 + (cj_ + 0.5) * RES, Y1 - (ci_ + 0.5) * RES, zd)])
LF = 0.65 * KT
ax.add_collection(LineCollection(bord_fr, colors=PAPIER, linewidths=2.4 * LF, alpha=0.75, capstyle="round", joinstyle="round", zorder=2.7))
ax.add_collection(LineCollection(bord_fr, colors="#4a4350", linewidths=LF, linestyles=[(0, (7, 2.2, 1.2, 2.2))], capstyle="butt", joinstyle="round", zorder=2.8))
# les ondes des panaches : quelques courbes blanches autour de chaque embouchure, en mer seulement
ondes = []
for niveau in (0.26, 0.42, 0.60, 0.80):                           # une onde dès 2 000 km² de bassin, quatre pour les plus grands fleuves
    for l in contour_generator(z=pan).lines(niveau):
        ci_, cj_ = (l[:, 1] + 0.5) * QP, (l[:, 0] + 0.5) * QP; en_mer = ~terre[np.clip(ci_.astype(int), 0, H - 1), np.clip(cj_.astype(int), 0, W - 1)]
        xo, yo = vers(X0 + cj_ * RES, Y1 - ci_ * RES); coupes = np.flatnonzero(np.diff(en_mer.astype("i1")) != 0) + 1
        for a_, b_ in zip(np.r_[0, coupes], np.r_[coupes, len(l)]):
            if en_mer[a_] and b_ - a_ >= 3: ondes.append(np.c_[xo[a_:b_], yo[a_:b_]])
ax.add_collection(LineCollection(ondes, colors="white", linewidths=0.42 * KT, alpha=0.95, capstyle="round", zorder=2.5))

# --- l'eau qui coule ---------------------------------------------------------------------------------------------------------
m = ~(sok & trou[np.clip(sgy, 0, GH - 1), np.clip(sgx, 0, GW - 1)]) & ~sur_lac[si, sj]; i2 = si[m] + DI[sd[m]]; j2 = sj[m] + DJ[sd[m]]; a = sa[m]
seg = np.stack([np.stack([sx[m], sy[m]], 1), np.stack(carte_ij(i2, j2), 1)], 1).astype("f4")
cl = np.clip(np.floor(np.log10(np.maximum(a, 1)) * 6), 0, 40).astype(int)
for q in np.unique(cl):
    am = 10 ** ((q + 0.5) / 6); ax.add_collection(LineCollection(seg[cl == q], colors=[couleur(am)], linewidths=float(largeur(am)), capstyle="round", joinstyle="round", zorder=3))
print(f"{len(seg):,} segments, {time.time() - t0:.0f} s".replace(",", " "), flush=True); del seg
def dessine(ps, z_, **kw):
    for q in range(0, len(ps), 300): ax.add_patch(PathPatch(Path.make_compound_path(*ps[q:q + 300]), zorder=z_, **kw))
eaux = []                                                         # les lacs en aplat par-dessus les filets : un bord net, pas de rayures de ruisseaux sur l'eau calme
for g, _, _ in lacs_ouverts:
    for p_ in getattr(g, "geoms", [g]):
        p_ = orient(p_, 1.0); eaux.append(Path.make_compound_path(*[Path(np.c_[vers(*np.asarray(r_.coords).T)], closed=True) for r_ in (p_.exterior, *p_.interiors)]))
dessine(eaux, 3.2, facecolor=LAC, edgecolor=LAC, lw=0.2 * KT, joinstyle="round")
for sorte, coul in (("mer", "#3d6588"),): dessine([p for p, s_, _ in glyphes if s_ == sorte], 4, facecolor=coul, edgecolor="none")
if rubans: ax.add_collection(LineCollection([r_ for r_, _ in rubans], linewidths=[w_ for _, w_ in rubans], colors=COURS, capstyle="round", joinstyle="round", zorder=5))
dessine([p for p, s_, _ in glyphes if s_ == "blanc"], 7, facecolor="white", edgecolor="none")
for sorte, coul in (("pays", "#5a534b"), ("eau", TEXTE), ("ville", ENCRE)):             # halo de papier, puis encre
    lot = [(p, h_) for p, s_, h_ in glyphes if s_ == sorte]
    for hw in sorted({h_ for _, h_ in lot}): dessine([p for p, h_ in lot if h_ == hw], 6, facecolor="none", edgecolor=PAPIER, lw=hw, joinstyle="round")
    dessine([p for p, _ in lot], 7, facecolor=coul, edgecolor="none")
if ronds: ax.scatter([r_[0] for r_ in ronds], [r_[1] for r_ in ronds], s=[(2 * r_[2]) ** 2 for r_ in ronds], facecolor="white", edgecolor=ENCRE, linewidth=0.5 * KT, zorder=6.5)

# --- titre ------------------------------------------------------------------------------------------------------------------------
HAUT = PHU - marge / U
texte(MX0 - 0.4, HAUT - 10.6, "1001 COURS D'EAU EN FRANCE", "demi", 31)
texte(MX0, HAUT - 18.0, "Le chemin de chaque goutte de pluie, calculé sur le relief, et le nom des rivières qu'elle forme", "regular", 11.2, GRIS)
if INCLINE:
    texte(MX1, HAUT - 10.6, f"vue inclinée de {INCLINE:g}°, depuis le sud", "medium", 11.2, ENCRE, ha="right")
    texte(MX1, HAUT - 18.0, f"relief grossi {EXAG:g} fois · au premier plan, 1 cm = {ECHELLE / 1e5:.0f} km · format {FORMAT}", "regular", 8.2, GRIS, ha="right")
else:
    texte(MX1, HAUT - 10.6, f"1 : {round(ECHELLE, -3):,.0f}".replace(",", " "), "medium", 11.2, ENCRE, ha="right")
    # l'échelle graphique : 200 km à leur longueur exacte sur la page, le premier tronçon de 50 km coupé en cinq
    lg = 200000 / (X1 - X0) * (MX1 - MX0); ey = HAUT - 19.4; o = texte(MX1, ey, "km", "regular", 6.2, ha="right"); e0 = boite(o).x0 - 1.2 - lg
    bornes = (0, 10, 20, 30, 40, 50, 100, 150, 200)
    for q_, (a_, b_) in enumerate(zip(bornes[:-1], bornes[1:])):
        pg.add_patch(Rectangle((e0 + a_ / 200 * lg, ey), (b_ - a_) / 200 * lg, 1.1, facecolor=ENCRE if q_ % 2 == 0 else PAPIER, edgecolor=ENCRE, lw=0.35 * F, zorder=9))
    for v in (0, 50, 100, 150, 200): texte(e0 + v / 200 * lg, ey + 2.1, str(v), "regular", 6.2, ha="center")
texte(MX0, HAUT - 24.6, f"{mille(n_noms)} cours d'eau nommés, et plus de {mille(n_sources // 1000 * 1000)} ruisseaux, trop petits ici pour porter leur nom", "regular", 8.2, GRIS)

# --- légende : cinq colonnes serrées sous la carte, pour laisser le plus de place à l'image -----------------------------------------
GOUT = 7.0; LY = MY0 - 6.6; NC = 5; CW = (MX1 - MX0 - (NC - 1) * GOUT) / NC; COL = [MX0 + k * (CW + GOUT) for k in range(NC)]; GI = (CW / 63) ** 0.7
T, TS, IL = 6.6, 6.2, 1.30                                         # corps du texte, des échantillons ; interlignage
def tete(k, y, s, t=7.4): texte(COL[k], y, s, "demi", t); return y - (4.6 if t > 7 else 3.9)
def lp(k, y, s, t=T, coul=ENCRE): return para(COL[k], y, s, CW, "regular", t, coul, IL)
# 1. comment lire ; le relief et la lumière
y = tete(0, LY, "DE LA GOUTTE À LA MER")
y = lp(0, y, "Une goutte tombe sur le Massif central. Elle ne choisit pas son chemin : la pente choisit pour elle. Filet, ruisseau, rivière, fleuve : "
             "des jours ou des siècles plus tard, selon qu'elle ruisselle ou s'infiltre, elle atteint la mer. Chaque trait bleu est l'un de ces chemins ; "
             "aucun n'est dessiné à la main, tous naissent du relief, comme l'eau. Sur les crêtes, deux gouttes voisines se quittent pour toujours, "
             "l'une vers l'Atlantique, l'autre vers la Méditerranée.") - 1.2
y = lp(0, y, "Les noms viennent de plus loin que nous : Seine, Loire, Garonne se disaient déjà avant le latin.", T, GRIS)
# 2. l'épaisseur du trait ; les noms
y = tete(1, LY, "L'ÉPAISSEUR DU TRAIT")
y = lp(1, y, f"grandit avec le bassin versant, toute la surface dont l'eau passe là. Un trait dès {SEUIL:g} km².") - 0.3
X2 = COL[1] + 13.5
for aire, quoi in ((SEUIL, f"{SEUIL:g} km² · un ruisseau"), (100, "100 km²"), (1000, "1 000 km² · l'Erdre"), (14300, "14 300 km² · l'Allier"), (117700, "117 700 km² · la Loire")):
    pg.plot([COL[1], COL[1] + 10.5], [y + 0.85] * 2, color=couleur(aire), lw=float(largeur(aire)), solid_capstyle="round", zorder=9); texte(X2, y, quoi, "regular", TS); y -= 3.5
for lw_, coul in ((1.9 * LP, "white"), (LP, ENCRE)):               # la ligne de partage des eaux
    pg.plot([COL[1] + 0.4, COL[1] + 10.5], [y + 0.85] * 2, color=coul, lw=lw_, linestyle=(0, (0.01 / lw_, (PER - 0.01) / lw_)), dash_capstyle="round", zorder=9)
texte(X2, y, "partage des eaux entre deux mers", "regular", TS); y -= 5.2
y = tete(1, y, "LES NOMS", 6.8)
y = lp(1, y, "dans le lit, en italique, plus grands avec le bassin ; au-delà de " + f"{RUBAN_MIN:,.0f}".replace(",", " ") + " km², en blanc dans un ruban.") - 0.2
rangs = []
for cl, ex_, quoi in ((1, "la Loire", "plus de 20 000 km²"), (2, "l'Allier", "5 000 à 20 000 km²"), (3, "la Sèvre Nantaise", "1 000 à 5 000 km²"), (4, "l'Erdre", "moins de 1 000 km²")):
    style, t, _, _ = STYLE[cl]; t *= KT; rub = BORNE[cl] >= RUBAN_MIN
    o = pg.text(COL[1] + (mm(0.7 * t) / F if rub else 0), y + 0.85, ex_, fontproperties=police(style, t), color="white" if rub else TEXTE, va="center_baseline", zorder=9)
    b = boite(o); fin_ = b.x1 + (mm(RUBAN * t / 2) / F if rub else 0); rangs.append((y, quoi, fin_)); y -= 4.2
    if rub: pg.plot([b.x0, b.x1], [y + 4.2 + 0.85] * 2, color=COURS, lw=RUBAN * t, solid_capstyle="round", zorder=8)
for y_, quoi, _ in rangs: texte(max(X2, max(r_[2] for r_ in rangs) + 2.5), y_, quoi, "regular", TS, GRIS)   # les exemples sont à la taille de la carte : le texte suit le plus long
# 3. ce qui couvre le sol ; les villes
y = tete(2, LY, "CE QUI COUVRE LE SOL")
EW, EH = 7.5, 3.5; ew, eh = round(EW * U), round(EH * U)
def echantillon(x, y_, milieu, nom):
    f = {m: np.full((eh, ew), 1.0 if m == milieu else 0.0, "f4") for m in COUL}
    c = peint(f, np.zeros((eh, ew), "f4"), {m: GRAIN[m][:eh, :ew] for m in GRAIN}); xo, yo = round(x * U), round((y_ - 0.8) * U)
    fig.figimage(np.clip(c * 255 + 0.5, 0, 255).astype("u1"), xo=xo, yo=yo, zorder=-1)
    pg.add_patch(Rectangle((xo / U, yo / U), ew / U, eh / U, fill=False, edgecolor="#8f897d", lw=0.4 * F, zorder=9)); texte(x + EW + 2.2, y_, nom, "regular", TS)
for chapeau, lot in (("L'eau s'infiltre ou est retenue", (("arbres", "forêts et bois"), ("landes", "landes, garrigues, maquis"), ("prairies", "prairies et alpages"), ("cultures", "cultures"), ("humide", "marais"))),
                     ("L'eau ruisselle vite", (("bati", "villes, sols imperméables"), ("nu", "roches, éboulis, sables"), ("neige", "neiges et glaciers")))):
    texte(COL[2], y, chapeau, "medium_italique", TS, GRIS); y -= 4.3
    for milieu, nom in lot: echantillon(COL[2], y, milieu, nom); y -= 4.5
    y -= 0.5
y -= 1.2; pg.scatter([COL[2] + 1.2], [y + 0.85], s=(2 * V_STYLE[3][2] * KT) ** 2, facecolor="white", edgecolor=ENCRE, linewidth=0.5 * KT, zorder=9)
o = pg.text(COL[2] + 1.2 + mm(2.2 * KT) / F, y + 0.85, "Nantes", fontproperties=police("medium", V_STYLE[3][1] * KT), color=ENCRE, va="center_baseline", zorder=9)
texte(max(COL[2] + EW + 2.2, boite(o).x1 + 2.5), y, "les villes, en lettres droites", "regular", TS, GRIS)
# 5. vers quelle mer ? (le calcul est fait plus haut, avant le dessin de l'eau) : la France seule, sur sa grille
iw = round(CW * U); ih = round(iw * HG / W); IX, IY = round(COL[4] * U), round((LY - 3.2) * U) - ih
petit = lambda a: np.asarray(Image.fromarray(np.ascontiguousarray(a)).resize((iw, ih), Image.NEAREST)); ci, bi, ti = petit(cls2), petit(bid2), petit(terre[PN:PN + HG][::Q, ::Q].view("u1"))
def bords(a, ep):                                                  # limites entre zones, épaissies à `ep` points de la maquette
    b_ = np.zeros(a.shape, bool); b_[:, 1:] |= a[:, 1:] != a[:, :-1]; b_[1:] |= a[1:] != a[:-1]; return maximum_filter(b_, size=max(1, round(ep * PT * F * GI ** 0.7)))
c = np.where(ti[..., None] > 0, rgb(ETRANGER), rgb(MER_LARGE)).astype("f4")
for k, (_, coul) in enumerate(MERS): c[ci == k + 1] = rgb(coul)
riv2 = ((accF >= 5000) & frG).reshape(HG // Q, Q, W // Q, Q).any(axis=(1, 3))     # les grands cours d'eau, pour voir par où l'eau s'en va
c[maximum_filter(np.asarray(Image.fromarray(riv2.view("u1") * np.uint8(255)).resize((iw, ih), Image.BILINEAR)) > 60, size=max(1, round(0.28 * PT * F * GI))) & (ci > 0)] = rgb(COURS)
c[bords(ci > 0, 0.30)] = rgb("#8f897d"); c[bords(bi, 0.38) & (ci > 0)] = 1.0                                   # contour du pays ; limites des grands bassins, en blanc
deux = np.zeros(ci.shape, bool)                                    # lignes de partage des eaux entre deux mers, en trait sombre
for sl_a, sl_b in (((slice(None), slice(1, None)), (slice(None), slice(None, -1))), ((slice(1, None), slice(None)), (slice(None, -1), slice(None)))):
    dif = (ci[sl_a] != ci[sl_b]) & (ci[sl_a] > 0) & (ci[sl_b] > 0); deux[sl_a] |= dif
c[maximum_filter(deux, size=max(2, round(0.75 * PT * F * GI ** 0.7)))] = rgb(ENCRE)
fig.figimage(np.clip(c * 255 + 0.5, 0, 255).astype("u1"), xo=IX, yo=IY, zorder=-1); pg.add_patch(Rectangle((IX / U, IY / U), iw / U, ih / U, fill=False, edgecolor=ENCRE, lw=0.4 * F, zorder=9))
tete(4, LY, "VERS QUELLE MER ?")
import matplotlib.patheffects as pe
dans = lambda fx, fy: (IX / U + fx * iw / U, IY / U + fy * ih / U)   # fractions du carton -> maquette
for k, (fx, fy, ha) in enumerate(((0.035, 0.40, "left"), (0.22, 0.895, "center"), (0.80, 0.93, "center"), (0.70, 0.085, "center"))):
    x_, y_ = dans(fx, fy); texte(x_, y_, MERS[k][0], "medium_italique", 5.8 * GI, ENCRE, ha=ha); texte(x_, y_ - 2.9 * GI, f"{part[k] * 100:.0f} %", "demi", 6.6 * GI, ENCRE, ha=ha)
ii2, jj2 = np.nonzero(bid2); lon_u, lat_u = LL(ux[grands], uy[grands])
for nom_b, lon, lat in BASSINS:
    d_ = np.hypot((lon_u - lon) * 75, (lat_u - lat) * 111); k = int(np.argmin(d_))
    if d_[k] > 45 or aire_u[grands[k]] < 5500: continue
    m = bid2[ii2, jj2] == k + 1; x_, y_ = dans(jj2[m].mean() / fr2.shape[1], 1 - ii2[m].mean() / fr2.shape[0])
    texte(x_, y_, nom_b, "medium", 5.0 * GI, ENCRE, ha="center", va="center", linespacing=1.0, path_effects=[pe.withStroke(linewidth=1.2 * F * GI, foreground="white", alpha=0.75)])
loire = aire_u[grands[int(np.argmin(np.hypot((lon_u + 2.1) * 75, (lat_u - 47.28) * 111)))]] / france
lp(4, IY / U - 3.9, f"Une couleur par mer. Traits sombres{N}: partage des eaux{N}; traits blancs{N}: grands bassins. La Loire emporte à elle seule l'eau de {loire * 100:.0f}{N}% du pays.", 6.0)
# 4. les grands bassins (surface drainée à la mer ou à la frontière, barres à la couleur de leur mer), puis l'échelle
y = tete(3, LY, "LES GRANDS BASSINS"); lignes = []
y = lp(3, y, "surface drainée à la mer ou à la frontière, en km²", TS, GRIS) - 0.4
for nom_b, lon, lat in BASSINS:
    d_ = np.hypot((lon_u - lon) * 75, (lat_u - lat) * 111); k = int(np.argmin(d_))
    if d_[k] <= 45: lignes.append((float(accF.flat[u[grands[k]]]), nom_b.replace("\n", "-"), mer_u[grands[k]]))
del accF
lignes.sort(reverse=True); B0, B1 = 21.5, CW - 10.0
for a_, nom_b, mer in lignes[:9]:
    texte(COL[3], y, nom_b, "regular", TS); lg_ = (B1 - B0) * a_ / lignes[0][0]
    pg.add_patch(Rectangle((COL[3] + B0, y - 0.1), lg_, 1.9, facecolor=MERS[mer][1], edgecolor=ENCRE, lw=0.3 * F, zorder=9))
    texte(COL[3] + CW, y, f"{round(a_, -2):,.0f}".replace(",", " "), "regular", TS, ha="right"); y -= 3.5
y = lp(3, y + 0.2, "Rhin et Rhône : eau venue de Suisse comprise.", 5.6, GRIS)
print("vers quelle mer : " + " · ".join(f"{n_} {p_ * 100:.1f} %" for (n_, _), p_ in zip(MERS, part)) + f" · Loire {loire * 100:.1f} % · {grands.size} grands bassins · légende jusqu'à {y - marge / U:.1f} mm du bas", flush=True)
EY = y - 3.0; km = 200; lg = km * 1000 / (X1 - X0) * (MX1 - MX0)   # la vue inclinée garde son échelle dans la légende (la vue droite l'a sous le titre)
for q_ in range(4 if INCLINE else 0): pg.add_patch(Rectangle((COL[3] + q_ * lg / 4, EY), lg / 4, 0.9, facecolor=ENCRE if q_ % 2 == 0 else PAPIER, edgecolor=ENCRE, lw=0.4 * F, zorder=9))
for q_, v in ((0, "0"), (1, "50"), (2, "100"), (4, "200 km")) if INCLINE else (): texte(COL[3] + q_ * lg / 4, EY + 1.9, v if q_ < 4 or not INCLINE else v + ", au premier plan", "regular", 5.6, ha="center" if q_ < 4 else "right")
para(MX0, marge / U + 3.4, "Relief : IGN, RGE ALTI® et Copernicus DEM GLO-90 · Noms : IGN, BD TOPO® · Occupation du sol : ESA WorldCover 2021, CC BY 4.0 · "
     "Fonds marins : EMODnet Bathymetry · Mer et lacs : Natural Earth · Eau venue de Suisse : OFEV · Projection Lambert-93", MX1 - MX0, "regular", 5.2, GRIS, 1.3)

# --- fichiers ----------------------------------------------------------------------------------------------------------------------
fig.canvas.draw(); im = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig); nom = f"france/out/france_{FORMAT}{SUFFIXE}"
im.save(nom + ".png", dpi=(DPI, DPI)); im.save(nom + ".pdf", resolution=DPI, quality=94, subsampling=0, title="1001 cours d'eau en France")
cote_px = round(75 * PX)                                           # détails à taille réelle : 75 mm de papier
def place(fx, fy): xd, yd = vers(X0 + fx * WM, Y0G + fy * (Y1G - Y0G)); return marge + int((xd - X0) / WM * mw), ph - bas - int((yd - Y0) / (YT - Y0) * mh)   # fractions de la carte verticale -> pixels de la page
for nm, (fx, fy) in {"nantes": (0.27, 0.56), "alpes": (0.80, 0.33), "paris": (0.50, 0.73), "massif_central": (0.52, 0.40), "pyrenees": (0.35, 0.15)}.items():
    X, Yp = place(fx, fy); im.crop((X - cote_px // 2, Yp - cote_px // 2, X + cote_px // 2, Yp + cote_px // 2)).save(f"{nom}_detail_{nm}.jpg", quality=90)
im.crop((0, ph - bas - round(4 * U), pw, ph)).save(f"{nom}_detail_legende.jpg", quality=90); im.thumbnail((2400, 2400)); im.save(nom + "_apercu.jpg", quality=88)
# feuille d'essai : un extrait à taille réelle sur une page A4, à imprimer à 100 % pour juger de la lisibilité avant le tirage
from PIL import ImageDraw, ImageFont
gd = Image.open(nom + ".png"); aw, ah = round(210 * PX), round(297 * PX); bm = round(8 * PX); eh_ = round(17 * PX); A4 = Image.new("RGB", (aw, ah), "white")
cw_, ch_ = aw - 2 * bm, ah - 2 * bm - eh_; X, Yp = place(0.43, 0.50); X = min(max(X - cw_ // 2, 0), pw - cw_); Yp = min(max(Yp - ch_ // 2, 0), ph - ch_)
A4.paste(gd.crop((X, Yp, X + cw_, Yp + ch_)), (bm, bm + eh_)); dessin = ImageDraw.Draw(A4); f1 = ImageFont.truetype(P + "demi.ttf", round(11 * PT)); f2 = ImageFont.truetype(P + "regular.ttf", round(8.5 * PT))
dessin.text((bm, bm), f"Feuille d'essai · extrait de la carte au format {FORMAT}, à taille réelle", font=f1, fill=ENCRE)
dessin.text((bm, bm + round(5.6 * PX)), "À imprimer à 100 %, sans « ajuster à la page ». Contrôle : le trait ci-contre doit mesurer exactement 10 cm.", font=f2, fill=GRIS)
x1_ = aw - bm; dessin.line([(x1_ - round(100 * PX), bm + round(12.5 * PX)), (x1_, bm + round(12.5 * PX))], fill=ENCRE, width=max(2, round(0.3 * PX)))
for xx in (x1_ - round(100 * PX), x1_): dessin.line([(xx, bm + round(11 * PX)), (xx, bm + round(14 * PX))], fill=ENCRE, width=max(2, round(0.3 * PX)))
A4.save(f"france/out/essai_A4_{FORMAT}{SUFFIXE}.pdf", resolution=DPI, quality=93, subsampling=0, title=f"Feuille d'essai {FORMAT}")
print(f"ok {nom}.png {time.time() - t0:.0f} s", flush=True)
