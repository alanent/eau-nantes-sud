"""Le rendu de « 1001 cours d'eau en France », sur le modèle fin de Nantes Métropole (relief LiDAR HD de l'IGN, 2 m) :

    ZONE=nm python cartes/lieux/zone.py       ->  out/france/nantes_metropole_A3.png et .pdf   (A3 paysage, toute la métropole)
    ZONE=sevre python cartes/lieux/zone.py    ->  out/france/sevre_A4.png et .pdf              (A4 paysage : la Sèvre, de la Haie-Fouassière à la Loire)
    ZONE=erdre python cartes/lieux/zone.py    ->  out/france/erdre_A4.png et .pdf              (A4 portrait : l'Erdre, de Sucé à la Loire)
    ZONE=vernet python cartes/lieux/zone.py   ->  out/france/vernet_la_varenne_A3.png et .pdf (A3 paysage : le Vernet-la-Varenne, Sainte-Catherine, Saint-Germain-l'Herm)
    ZONE=dore python cartes/lieux/zone.py     ->  out/france/dore_A2.png et .pdf (A2 portrait : le bassin de la Dore, de sa source à l'Allier)
    ZONE=lf python cartes/lieux/zone.py       ->  out/france/livradois_forez_A2.png et .pdf    (A2 portrait : le Parc naturel régional Livradois-Forez,
                                            données de telechargement/donnees_lf.py ; relief LiDAR à 10 m, eau à 10 m ; relief ombré
                                            par Blender si data/lf/relief_blender.png existe (cartes/lieux/relief_blender.py) ;
                                            vue en relief : les sommets remontent vers le nord, PLAN mètres par mètre d'altitude)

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
Le calcul de l'eau est gardé dans data/france/zone_<ZONE>.npz (REFAIRE=1 pour le refaire). Variables : DPI, SEUIL, EXAG, OMBRES, CIEL, PLAN, VOILE,
NOM_MIN (km² drainés pour qu'un cours d'eau ait son nom), BLENDER=0 (l'ombrage calculé plutôt que celui de Blender),
FOND=fichier.png (n'écrit que le fond à plat, sans relief : la texture de cartes/lieux/vue3d_lf.py).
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
NM_ = dict(don="data/nm", grille=(328000, 6705000), pas_mnt=2, pas_sol=4, eau=4, bati=True, osm="data/france/osm/waterways_nm.json", amax=117700)   # data/nm : le modèle fin de Nantes Métropole
ZONES = {"nm": dict(NM_, bbox=(328000, 6676200, 371200, 6705000), page=(420, 297), fmt="A3", rel=4, seuil=0.05, fichier="nantes_metropole"),
         "sevre": dict(NM_, bbox=(352000, 6677000, 371200, 6690400), page=(297, 210), fmt="A4", rel=2, seuil=0.02, fichier="sevre", riviere="la Sèvre Nantaise"),
         "erdre": dict(NM_, bbox=(351200, 6686000, 364800, 6705000), page=(210, 297), fmt="A4", rel=2, seuil=0.02, fichier="erdre", riviere="l'Erdre"),
         # le Livradois-Forez (telechargement/donnees_lf.py) : la grille de data/lf est le cadre lui-même ; le relief grossi 2 fois pour l'ombrage, comme
         # à Nantes, mais les ombres portées moins longues et plus douces (relief ×1,5, bord de 6 m), pour ne pas noyer les gorges ; grandes formes plus larges
         "lf": dict(don="data/lf", grille=(709800, 6549900), pas_mnt=5, pas_sol=5, eau=10, bati=False, osm="data/france/osm/waterways_lf.json",
                    bbox=(709800, 6445600, 783800, 6549900), page=(420, 594), fmt="A2", rel=10, seuil=0.25, fichier="livradois_forez",
                    parc="data/lf/parc.geojson", exag=2.0, formes=500, ombre=(34, 1.5, 6.0), ciel=(14, 1.5, 4.0), plan=2.5, plan_lisse=300, plan_sud=8000, lisere=0.6, blender="data/lf/relief_blender.png", bl_gain=1.0, communes_hors=2000,
                    detail=20, poids=(0.65, 0.35), nom_min=5, pale=0.0,   # hors du parc, la carte ne pâlit pas (la limite du parc la borde)
                    versants={"l'Allier": (3.4253, 46.1278), "la Loire": (4.0784, 46.0353)})}    # l'eau de chaque sortie du cadre passe par Vichy ou par Roanne
# le Vernet-la-Varenne, Lozemond, Sainte-Catherine et Saint-Germain-l'Herm : le même modèle que le parc, découpé et vu de plus près, comme la Sèvre et
# l'Erdre (relief à 5 m, eau à 5 m, carte à plat)
ZONES["vernet"] = dict({k: v for k, v in ZONES["lf"].items() if k not in ("parc", "versants", "blender", "plan", "plan_lisse", "plan_sud", "pale")},
                       bbox=(733200, 6481000, 743800, 6488500), page=(420, 297), fmt="A3", rel=5, eau=5, seuil=0.03, fichier="vernet_la_varenne",
                       formes=200, detail=0, nom_min=0.0, communes_hors=0, ruban_min=10.0,
                       renomme={"Le Vernet-Chaméane": "Le Vernet-la-Varenne"}, lieux=[("Lozemond", 736944, 6485091)])   # le bourg, chef-lieu de la commune nouvelle ; un hameau
# Sauxillanges, Usson, le Vernet-la-Varenne et Saint-Germain-l'Herm, 23 × 20 km : la texture de la vue 3D (cartes/lieux/vue3d_ville.py, ZONE=sauxillanges)
ZONES["sauxillanges"] = dict(ZONES["vernet"], bbox=(724000, 6479000, 747000, 6499000), page=(594, 420), fmt="A2", fichier="sauxillanges", lieux=[])
# le Vernet-la-Varenne et ses hameaux, 7,4 × 6,8 km : la texture de la vue 3D (cartes/lieux/vue3d_ville.py, ZONE=vernet_zoom)
ZONES["vernet_zoom"] = dict(ZONES["vernet"], bbox=(731600, 6482600, 739000, 6489400), page=(594, 420), fmt="A2", fichier="vernet_zoom", lieux=[])
# Lozemond, du Moulinet à Farges, avec la Borie, 2,2 × 2 km : relief et CoSIA à 1 m (ZONE=lozemond python telechargement/donnees_lf.py fin), la texture de sa vue 3D ;
# les cours d'eau calculés sur le relief à 2 m (l'eau venue d'ailleurs ajoutée, comme partout)
ZONES["lozemond"] = dict(ZONES["vernet"], don="data/lozemond", grille=(735700, 6486100), pas_mnt=1, pas_sol=1, bbox=(735700, 6484100, 737900, 6486100),
                         rel=2, eau=2, seuil=0.01, page=(594, 420), fmt="A2", fichier="lozemond", lieux=[], formes=40)
# Lozemond en plus grand, 3,55 × 3,5 km (ZONE=lozemond_grand python telechargement/donnees_lf.py fin) : du plan d'eau des Sagnes à Torsiac, de Pierre Grosse au bas de la vallée du Cé
ZONES["lozemond_grand"] = dict(ZONES["lozemond"], don="data/lozemond_grand", grille=(734450, 6487000), bbox=(734450, 6483500, 738000, 6487000), fichier="lozemond_grand")
# plus large encore, 5,55 × 3,7 km (ZONE=lozemond_large python telechargement/donnees_lf.py fin) : jusqu'au Sapt et à Sainte-Catherine
ZONES["lozemond_large"] = dict(ZONES["lozemond"], don="data/lozemond_large", grille=(734450, 6488000), bbox=(734450, 6482300, 740000, 6488000), fichier="lozemond_large")
# la vallée de la Dore, de sa source à l'Allier : son bassin garde ses couleurs, le reste pâlit, comme pour la Sèvre et l'Erdre
ZONES["dore"] = dict({k: v for k, v in ZONES["lf"].items() if k not in ("parc", "versants", "blender", "plan", "plan_lisse", "plan_sud", "pale")},
                     bbox=(718900, 6462000, 778900, 6548000), seuil=0.2, fichier="dore", riviere="la Dore", nom_min=3, nature=1)
ZONES["dore_cadre"] = dict(ZONES["dore"], bbox=ZONES["lf"]["bbox"], fichier="dore_cadre", cache="lf")   # la texture de la vue 3D de la Dore (FOND) : tout le cadre du parc
ZONES["vertou"] = dict({k: v for k, v in ZONES["sevre"].items() if k != "riviere"}, bbox=(359600, 6680800, 363800, 6683768), fichier="vertou")   # la texture de la vue 3D de Vertou (cartes/lieux/vue3d_ville.py)
ZONES["erdre_nantes"] = dict({k: v for k, v in ZONES["erdre"].items() if k != "riviere"}, bbox=(355000, 6690400, 357968, 6694600), fichier="erdre_nantes")   # l'Erdre dans Nantes, en 3D
ZONES["erdre_chapelle"] = dict(ZONES["erdre_nantes"], bbox=(356300, 6697200, 359268, 6701400), fichier="erdre_chapelle")   # l'Erdre large, entre La Chapelle et Carquefou
# Quimper et le bassin de l'Odet, des Montagnes Noires à la mer (ZONE=quimper python telechargement/donnees_lf.py ...) : le rendu du Livradois-Forez, ses données
# et ses couleurs, le relief vu de biais (plus poussé : les Montagnes Noires culminent vers 320 m), la mer en plus, du bleu des rivières (la ria de l'Odet
# s'y lit comme une rivière) ; hors du bassin, la carte garde ses couleurs : seul le pointillé du partage des eaux le borde.
# La variante « 1001 cours d'eau », à plat : STYLE=1001 NATURE=1 PLAN=0
ZONES["quimper"] = dict(don="data/quimper", grille=(153500, 6810400), pas_mnt=5, pas_sol=5, eau=10, bati=False, osm="data/france/osm/waterways_quimper.json",
                        bbox=(153500, 6772800, 207500, 6810400), page=(594, 420), fmt="A2", rel=5, seuil=0.1, fichier="quimper", riviere="l'Odet",
                        exag=2.0, formes=300, detail=10, ombre=(34, 1.5, 6.0), ciel=(14, 1.5, 4.0), plan=4.0, plan_lisse=300, plan_sud=4000, lisere=0.6,
                        poids=(0.65, 0.35), nom_min=1.0, mer=True, mer_bleue=True, pale=0.0, ville="Quimper", landes="Landes",
                        embouchure=(168800, 6776500))                  # l'Odet à Bénodet, dans le modèle de la France à 100 m : la ria et ses ruisseaux sont de son bassin
# le Finistère sud, 110 × 76,6 km, de Sein au Morbihan, des Glénan à Crozon et Carhaix (ZONE=finistere_sud python telechargement/donnees_lf.py mnt cosia wfs rpg osm communes) :
# le rendu de Quimper, à plat, en A2 ; pas une rivière mais toutes, la mer du bleu des rivières ; autant de relief que le Livradois-Forez
ZONES["finistere_sud"] = dict({k: v for k, v in ZONES["quimper"].items() if k not in ("riviere", "embouchure")}, don="data/finistere_sud", grille=(116000, 6831600),
                              osm="data/france/osm/waterways_finistere_sud.json", bbox=(116000, 6755000, 226000, 6831600), page=(594, 420), fmt="A2",
                              seuil=0.3, nom_min=5.0, formes=500, plan=0.0, fichier="finistere_sud", mer_bleue=False, fonds="bleu", rias=1000.0,
                              amax=10000.0)   # le plus gros trait pour 10 000 km² : l'Aulne (1 800 km²) moins épaisse, comme la Loire règle Nantes   # la mer du bleu des rivières, ses fonds (EMODnet) en nuances et en ombrage
# la Bretagne, 316 × 220 km, d'Ouessant à Fougères, de Belle-Île aux Sept-Îles (ZONE=bretagne python telechargement/donnees_lf.py mnt cosia wfs rpg osm communes) :
# le rendu du Finistère sud sur toute la péninsule, relief et CoSIA au pas de 20 m, l'eau au pas de 40 m ; en A1 : FEUILLE=A1 (la mise en page de l'A2, agrandie)
ZONES["bretagne"] = dict(ZONES["finistere_sud"], don="data/bretagne", grille=(96400, 6906000), pas_mnt=20, pas_sol=20, rel=20, eau=40,
                         osm="data/france/osm/waterways_bretagne.json", bbox=(96400, 6686000, 412400, 6906000), seuil=1.0, nom_min=40.0,
                         formes=1200, detail=30, rias=1500.0, fichier="bretagne", ville="Rennes", communes_min=3000)
ZONES["quimper_ville"] = dict({k: v for k, v in ZONES["quimper"].items() if k not in ("riviere", "embouchure")}, bbox=(167100, 6787900, 174500, 6793130),
                             fichier="quimper_ville", mer_legende=False)   # la texture de la vue 3D de Quimper et ses collines (cartes/lieux/vue3d_ville.py) ; la ria y est l'Odet, pas la mer
LF = ZONES[ZONE]["don"] != "data/nm"                               # hors de Nantes Métropole : les données de telechargement/donnees_lf.py (CoSIA en 17 classes, RPG) et les couleurs du parc
Z = dict(ZONES[ZONE], **json.loads(os.environ.get("REGLAGES", "{}")))   # REGLAGES='{"exag": 2, "fichier": "essai"}' : un réglage de la zone changé pour un essai
XA, YA, XB, YB = Z["bbox"]; RR, RE = Z["rel"], Z["eau"]; SEUIL = env("SEUIL", Z["seuil"]); FORMAT = Z["fmt"]; DON = Z["don"]
(NX0, NY1), SM, SS = Z["grille"], Z["pas_mnt"], Z["pas_sol"]       # la grille des données : coin nord-ouest, pas du relief et de l'occupation du sol
NH, NW = 7200, 10800                                               # data/nm : la grille des bâtiments, 4 m
HE, WE = (YB - YA) // RE, (XB - XA) // RE                          # la grille de l'eau
C4 = (slice((NY1 - YB) // SS, (NY1 - YA) // SS), slice((XA - NX0) // SS, (XB - NX0) // SS))   # la zone dans la grille de l'occupation du sol
L93 = Transformer.from_crs(4326, 2154, always_xy=True).transform
DI = np.array([-1, -1, 0, 1, 1, 1, 0, -1]); DJ = np.array([0, 1, 1, 1, 0, -1, -1, -1]); DL = np.array([1, 2 ** .5] * 4)
os.makedirs("out/france", exist_ok=True)

def mer_grille():                                                  # la mer au pas du relief : ce que CoSIA ne couvre pas (ni, souvent, le LiDAR), d'un seul tenant avec le
    f = f"{DON}/mer_{SM}m.npy"                                     # bord du cadre ; la ria de l'Odet en est, jusqu'à Quimper où la marée s'arrête (gardée en cache)
    if not os.path.exists(f):
        c = np.load(f"{DON}/cosia_{SS}m.npy", mmap_mode="r"); assert SS == SM
        v = (np.asarray(np.load(f"{DON}/mnt_{SM}m.npy", mmap_mode="r")) < -100) | (np.asarray(c) == 255)
        lab, _ = ndimage.label(v, np.ones((3, 3), bool)); del v; b_ = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])
        np.save(f, np.isin(lab, b_[b_ > 0])); del lab
    return np.load(f, mmap_mode="r")
def releve(res):                                                   # le relief de la zone, moyenné par blocs de res m ; trous intérieurs comblés
    m = np.load(f"{DON}/mnt_{SM}m.npy", mmap_mode="r"); k = res // SM; sl_ = (slice((NY1 - YB) // SM, (NY1 - YA) // SM), slice((XA - NX0) // SM, (XB - NX0) // SM))
    a = np.asarray(m[sl_], "f4"); ok = a > -100
    if Z.get("mer"): ok &= ~np.asarray(mer_grille()[sl_])          # la mer : sans relief, l'eau y sort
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
    f_ = "data/france/bati_nm_4m.npz"
    if not os.path.exists(f_):
        feats = json.load(open("data/nm/batiments.geojson"))["features"]
        b = rasterize(((shapely.force_2d(shape(f["geometry"])), 1) for f in feats if f["geometry"]), out_shape=(NH, NW), transform=from_origin(NX0, NY1, 4, 4), dtype="uint8")
        del feats; np.savez_compressed(f_, b=np.packbits(b.astype(bool)))
    return np.unpackbits(np.load(f_)["b"])[:NH * NW].reshape(NH, NW).astype(bool)

# --- l'eau : comblement des cuvettes, directions, surfaces drainées (comme cartes/france/ecoulements.py) ---------------------------------------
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
OSM = Z["osm"]                                                     # les cours d'eau nommés d'OpenStreetMap (telechargement/osm_cours_d_eau.py, telechargement/donnees_lf.py)
OSM_EAU = ("river", "stream", "canal", "ditch", "drain", "brook", "tidal_channel")
def cle(n):                                                        # pour reconnaître un même cours d'eau sous deux graphies
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower()
    return " ".join(m for m in re.sub(r"[^a-z0-9]", " ", n).split() if m not in {"la", "le", "les", "l", "du", "de", "des", "d", "ruisseau", "riviere", "fleuve", "rau"})
def nom_osm(n):                                                    # « La Loire - Bras de Pirmil » -> « Bras de Pirmil » ; « Le Gourdeau » -> « le Gourdeau », comme la BD TOPO
    n = re.sub(r"^La Loire - ", "", unicodedata.normalize("NFC", n).replace("’", "'").strip()); n = re.sub(r"^(?:Le|La|Les) (Ruisseau|Canal|Étier|Boire|Douve) ", r"\1 ", n)
    return re.sub(r"^(La|Le|Les) ", lambda m: m.group(1).lower() + " ", re.sub(r"^L'", "l'", n))
def inventaire():                                                  # tous les cours d'eau nommés du cadre : ceux de la BD TOPO, et ceux qu'OpenStreetMap est seul à nommer
    B = sbox(XA - 500, YA - 500, XB + 500, YB + 500); inv = defaultdict(list); topo = defaultdict(list); vus = {}
    for f in json.load(open(f"{DON}/troncons_hydro.geojson"))["features"]:
        n = f["properties"].get("cpx_toponyme_de_cours_d_eau")
        if not n or not f["geometry"]: continue
        n = propre(n); g = shapely.force_2d(shape(f["geometry"]))
        if ECARTES.match(n) or not g.intersects(B): continue
        inv[n].append((g, RAYON.get(f["properties"].get("classe_de_largeur"), 12), False)); topo[cle(n)].append(g)
    topo = {k: unary_union(v) for k, v in topo.items()}
    if not os.path.exists(OSM): print(f"pas de {OSM} : les noms d'OpenStreetMap manqueront (python telechargement/osm_cours_d_eau.py)", flush=True); return inv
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

CACHE = f"data/france/zone_{Z.get('cache', ZONE)}.npz"                 # dore_cadre : le même cadre et la même eau que le parc
if os.path.exists(CACHE) and not os.environ.get("REFAIRE"):
    d = np.load(CACHE); acc, dr, NOMS, OFF, CEL, ENTREES = d["acc"], d["dr"], [str(n) for n in d["noms"]], d["off"], d["cel"], d["entrees"]
    RIV = np.unpackbits(d["riv"])[:HE * WE].reshape(HE, WE).astype(bool); del d
    print(f"eau reprise de {CACHE}", flush=True)
else:
    ze = releve(RE); TRE = from_origin(XA, YB, RE, RE)
    TRONCONS = json.load(open(f"{DON}/troncons_hydro.geojson"))["features"]
    grave = rasterize([(shapely.force_2d(shape(f["geometry"])), 1) for f in TRONCONS if f["geometry"]] + [(g, 1) for v in INV.values() for g, _, o in v if o],
                      out_shape=(HE, WE), transform=TRE, all_touched=True, dtype="uint8").astype(bool)   # le réseau de la BD TOPO, et les ruisseaux qu'OSM est seul à tracer
    ok_ = np.isfinite(ze)
    if Z["bati"]: bat = batiments()[(slice((NY1 - YB) // 4, (NY1 - YA) // 4), slice((XA - NX0) // 4, (XB - NX0) // 4))]; ze[bat & ~grave & ok_] += 4.0; del bat   # les bâtiments : des obstacles que l'eau contourne
    ze[grave & ok_] -= 2.0                                         # le réseau : gravé de 2 m
    # l'eau venue d'ailleurs : les cellules de 100 m hors du cadre qui se déversent dedans (modèle de la France, cartes/france/ecoulements.py)
    FX0, FY1 = 96000, 7128000; aF = np.load("data/france/acc_100m.npy", mmap_mode="r"); dF = np.load("data/france/dir_100m.npy", mmap_mode="r")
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
    # les noms de la BD TOPO accrochés au tracé calculé (comme cartes/france/noms.py) ; le lit est cherché d'autant plus loin que le cours d'eau est large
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
AGRANDI = os.environ.get("FEUILLE") == "A1" and FORMAT == "A2"      # FEUILLE=A1 : la mise en page de l'A2, rendue pour s'imprimer en A1 (textes et traits agrandis d'autant)
PAGE = Z["page"]; DPI_F = env("DPI", 300 if AGRANDI else 450 if FORMAT in ("A2", "A1") else 600); DPI = DPI_F * (841 / 594 if AGRANDI else 1.0)   # DPI_F : sur la feuille
PX = DPI / 25.4; PT = DPI / 72; MARGE = 10.0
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
SEMIS = {"arbres": (1.5, 0.32, 0.0, 1), "humide": (2.6, 0.16, 1.3, 3)}   # pas, rayon, longueur des tirets (points), graine
if LF:                                                             # la montagne : feuillus et résineux, landes des hautes chaumes, coupes ; les prairies plus vertes que les cultures
    COUL = {m: rgb(c) for m, c in {"cultures": "#f5efd3", "prairies": "#d6e3b0", "landes": "#e0d6a6", "coupes": "#e6dccb", "feuillus": "#b9d39c", "resineux": "#9cbf8e",
                                    "humide": "#cfe3da", "nu": "#e2ddd1", "route": "#d8d2c8", "bati": "#a2998f", "eau": "#aac9e6"}.items()}
    MOTIF = {"feuillus": (rgb("#76a463"), 0.30, 0.60, 0.80), "resineux": (rgb("#3f6f45"), 0.30, 0.60, 0.85), "landes": (rgb("#9b8f4e"), 0.30, 0.60, 0.70),
             "humide": (rgb("#4f8fbd"), 0.25, 0.50, 0.90)}
    SEMIS = {"feuillus": (1.6, 0.34, 0.0, 1), "resineux": (1.15, 0.27, 0.0, 2), "landes": (2.2, 0.15, 0.55, 4), "humide": (2.6, 0.16, 1.3, 3)}
    if env("NATURE", float(Z.get("nature", 0))) > 0:               # les milieux naturels ressortent : bois, landes et zones humides plus soutenus et plus marqués,
        for m_, c_ in {"cultures": "#f6f3e8", "prairies": "#e9eed8", "coupes": "#ece5d7", "landes": "#d9c27c", "feuillus": "#93c27b", "resineux": "#5d9962", "humide": "#9cd2c4"}.items():
            COUL[m_] = rgb(c_)                                     # cultures et prairies pâlies : l'écart se lit à la valeur et au semis, pas seulement à la teinte
        MOTIF.update(feuillus=(rgb("#4b8840"), 0.30, 0.60, 0.92), resineux=(rgb("#214c29"), 0.30, 0.60, 0.95), landes=(rgb("#86722c"), 0.30, 0.60, 0.85),
                     humide=(rgb("#1d6ca6"), 0.25, 0.50, 1.0))
FR = os.environ.get("STYLE", Z.get("style", "")) == "1001"           # STYLE=1001 : comme « 1001 cours d'eau en France » (cartes/france/carte.py) : tout le chevelu en bleu, rubans, halos
PHOTO = env("PHOTO", float(Z.get("photo", 0))) > 0               # PHOTO=1 : le fond est l'image satellite de l'IGN (data/lf/ortho_5m.jpg), sans couleurs du sol ni arbres
ARBRES = env("ARBRES", float(Z.get("arbres", 0))) > 0 and not PHOTO and not os.environ.get("FOND")
SEUIL_T = env("SEUIL_TRAIT", 10.0 if PHOTO else SEUIL)            # sur la photo, seuls les cours d'eau qui drainent 10 km² sont tracés : la photo garde la place            # ARBRES=1 : les forêts plantées de petits arbres debout, éclairés du nord-ouest, avec leur ombre
SORTES_ARB = [m for m in ("feuillus", "resineux", "arbres") if m in COUL]   # (boules pour les feuillus, cônes pour les résineux) au lieu du semis de points
if ARBRES:
    for m_ in SORTES_ARB: MOTIF.pop(m_, None); SEMIS.pop(m_, None)
SOL3D = env("SOL3D", 0) > 0                                         # SOL3D=1 (avec FOND) : l'occupation du sol franche, pour la texture des vues 3D, où les arbres
if SOL3D:                                                           # et les bâtiments sont en volume : les cultures blondes et striées, les prairies vertes, l'eau bleue
    for m_, c_ in {"cultures": "#ecd88f", "prairies": "#a9cf80", "arbres": "#86b56c", "feuillus": "#86b56c", "resineux": "#558f5c", "landes": "#d4be6e",
                   "coupes": "#dfcaa8", "humide": "#94d0c2", "nu": "#ded6c6", "route": "#c8c0b4", "eau": "#80b3df"}.items():
        if m_ in COUL: COUL[m_] = rgb(c_)
    for m_ in ("arbres", "feuillus", "resineux"): MOTIF.pop(m_, None); SEMIS.pop(m_, None)   # sous les arbres en volume, pas de semis
    MOTIF["cultures"] = (rgb("#a7893a"), 0.30, 0.60, 0.80); SEMIS["cultures"] = (2.0, 0.13, 0.9, 5)   # les cultures striées : elles se distinguent des prairies sans la couleur
    if "landes" in MOTIF: MOTIF["landes"] = (rgb("#86722c"), 0.30, 0.60, 0.85)
    if "humide" in MOTIF: MOTIF["humide"] = (rgb("#1d6ca6"), 0.25, 0.50, 1.0)
RUBAN_MIN, RUBAN, rubans = env("RUBAN_MIN", float(Z.get("ruban_min", 200.0))), 1.12, []   # km² ; au-delà, le lit s'élargit en ruban (RUBAN × la taille des lettres), le nom s'y écrit en blanc
RELIEF = env("RELIEF", 0.85); CIEL = env("CIEL", 0.30); OMBRES = env("OMBRES", 0.22); EXAG = env("EXAG", Z.get("exag", 2.0)); PALE = env("PALE", float(Z.get("pale", 0.42))); VOILE = env("VOILE", 0.16)
P = "data/france/polices/avenir_"; police = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
def taille(a, filtre=Image.BILINEAR): return np.asarray(Image.fromarray(a).resize((mw, mh), filtre))   # grille de la zone -> pixels de la carte

# --- relief ombré -----------------------------------------------------------------------------------------------------------------
zr = releve(RR); MER_R = np.isnan(zr) if Z.get("mer") else None; zr[np.isnan(zr)] = np.nanmin(zr)   # la mer : ce qui reste sans relief, touchant le bord du cadre
e = np.radians(45); hs = np.zeros_like(zr); (p1, p2), d1 = Z.get("poids", (0.72, 0.28)), Z.get("detail", 0)   # d1 : à petite échelle, le détail est un peu lissé (m)
for zz, exa, pds in ((gaussian_filter(zr, d1 / RR) if d1 else zr, EXAG, p1), (gaussian_filter(zr, Z.get("formes", 120) / RR), EXAG * 1.3, p2)):   # le détail (talus, digues, coteaux), puis les grandes formes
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
(oa, og, od), (ca, cg, cd) = Z.get("ombre", (32, 2.5, 2.5)), Z.get("ciel", (12, 2.0, 1.5))   # hauteur du soleil, relief grossi, flou du bord (m) ; idem pour le ciel
omb = masque(zr, 1, float(np.tan(np.radians(oa)) / og * np.sqrt(2) * RR), od)   # ombres portées d'un soleil au nord-ouest
tot = np.zeros(zr.shape, "f4"); pente = np.tan(np.radians(ca)) / cg             # lumière du ciel : part du ciel cachée sur huit directions
for zz, defait in ((zr, lambda a: a), (zr[::-1], lambda a: a[::-1])):
    for dj in (-1, 0, 1): tot += defait(masque(zz, dj, float(pente * RR * (2 ** 0.5 if dj else 1)), cd))
zt = np.ascontiguousarray(zr.T)
for zz, defait in ((zt, lambda a: a.T), (zt[::-1], lambda a: a[::-1].T)): tot += defait(masque(zz, 0, float(pente * RR), cd))
cie = np.round(gaussian_filter(tot / 8, 1.0)).astype("u1"); del zt, tot, zz
hs_o = taille(hs.astype("f4")); omb_o = taille(omb); cie_o = taille(cie); del hs, omb, cie
BL = Z.get("blender", "")                                          # le relief rendu par Blender (cartes/lieux/relief_blender.py), s'il est là : il remplace ombrage, ombres et ciel
if BL and os.path.exists(BL) and env("BLENDER", 1.0) > 0:
    L = np.asarray(Image.open(BL)).astype("f4")
    if L.shape != (mh, mw): L = np.array(Image.fromarray(L).resize((mw, mh), Image.BILINEAR))   # une copie modifiable
    gy, gx = np.gradient(gaussian_filter(zr, 2.0), RR); plat = taille((np.hypot(gx, gy) < 0.015).astype("u1"), Image.NEAREST) > 0; del gy, gx
    L /= float(np.median(L[plat])); del plat                          # 1 : un terrain plat ; moins : un versant à l'ombre, un creux que le ciel éclaire peu
    s_ = (slice(None, None, 4), slice(None, None, 4))                 # même contraste que l'ombrage calculé (ombrage, ciel, ombres portées réunis)
    lp = (1 + RELIEF * hs_o[s_]) * (1 - CIEL * cie_o[s_] / 255) * (1 - OMBRES * omb_o[s_] / 255)
    g_ = float(lp.std() / (RELIEF * L[s_].std())) * Z.get("bl_gain", 1.0)
    hs_o = (0.55 * np.tanh((L - 1) * g_ / 0.55)).astype("f4"); omb_o = np.zeros_like(omb_o); cie_o = np.zeros_like(cie_o); del L, lp
    print(f"relief rendu par Blender ({BL}), contraste ×{g_:.2f}", flush=True)

# --- la vue en relief (PLAN) : chaque point remonte vers le nord de PLAN fois son altitude, comme vu de biais depuis le sud ; la carte
# se lit toujours à plat (nord en haut, échelle juste d'est en ouest). Le décalage suit un relief lissé (les grandes formes, pas chaque
# talus), et s'éteint sur les 6 derniers kilomètres du sud, où le cadre n'a rien à montrer au-delà. Plus bas, plus de voile : la profondeur.
PLAN = 0.0 if os.environ.get("FOND") else env("PLAN", Z.get("plan", 0.0)); Z0 = float(np.percentile(zr, 1)); ZMAX = float(zr.max())
if PLAN > 0:
    ZS = gaussian_filter(zr, Z.get("plan_lisse", 150) / RR); ZS -= Z0; np.maximum(ZS, 0, out=ZS)
    ZS *= np.clip((YB - (np.arange(zr.shape[0])[:, None] + 0.5) * RR - YA) / Z.get("plan_sud", 6000.0), 0, 1) ** 0.7 * PLAN    # décalage vers le nord, m
    def decal(x, y):                                               # décalage (m) aux points (x, y), lu sur le relief lissé
        i = np.clip(((YB - np.asarray(y)) / RR).astype(int), 0, ZS.shape[0] - 1); j = np.clip(((np.asarray(x) - XA) / RR).astype(int), 0, ZS.shape[1] - 1); return ZS[i, j]
else:
    def decal(x, y): return np.zeros(np.shape(x))
voile_o = taille(np.clip((ZMAX - zr) / max(ZMAX - Z0, 1.0), 0, 1).astype("f4")) if PLAN > 0 else None   # 1 au plus bas, 0 au sommet
del zr
print(f"relief {time.time() - t0:.0f} s", flush=True)

# --- occupation du sol (CoSIA, 4 m) et zones humides ---------------------------------------------------------------------------------
if not PHOTO:                                                      # l'occupation du sol (pas avec l'image satellite)
    cos = np.asarray(np.load(f"{DON}/cosia_{SS}m.npy", mmap_mode="r")[C4]); TR4 = from_origin(XA, YB, SS, SS)
    zh = [shapely.force_2d(shape(f["geometry"])) for f in json.load(open(f"{DON}/zones_humides.geojson"))["features"] if f["geometry"]]
    humide = rasterize([(g, 1) for g in zh], out_shape=cos.shape, transform=TR4, dtype="uint8").astype(bool) if zh else np.zeros(cos.shape, bool)
    CLS = {0: "nu", 1: "route", 2: "bati", 3: "eau", 4: "arbres", 5: "prairies", 6: "cultures"}; MOUS = (0, 5, 6)
    if LF:                                                             # les 17 classes de CoSIA regroupées ; prairies et cultures d'après le registre parcellaire (RPG)
        LF_CLS = ["nu", "route", "bati", "eau", "feuillus", "resineux", "prairies", "landes", "cultures", "coupes"]
        T_ = np.full(256, 255, "u1"); T_[:17] = [2, 0, 1, 1, 0, 3, 0, 5, 4, 7, 8, 6, 8, 8, 2, 9, 0]   # bâtiment, zone perméable, imperméable, piscine, sol nu, eau, neige,
        sol = T_[cos]; del cos                                         # conifère, feuillu, broussaille, vigne, pelouse, culture, terre labourée, serre, coupe, autre
        PRES = {"16", "17", "18", "19", "11", "28"}                    # fourrage, estives et landes, prairies permanentes, prairies temporaires, gel, divers
        rpg = rasterize(((shape(f["geometry"]), 3 if f["properties"]["code_group"] == "17" else 1 if f["properties"]["code_group"] in PRES else 2)
                         for f in json.load(open(f"{DON}/rpg.geojson"))["features"] if f["geometry"] and f["properties"].get("code_group")),
                        out_shape=sol.shape, transform=TR4, dtype="uint8")   # 1 : prairie, 2 : culture, 3 : estive ou lande
        herbe = (sol == 6) | (sol == 8)
        print("RPG : " + ", ".join(f"{n} {100 * float(((rpg == k) & herbe).sum()) / max(int(herbe.sum()), 1):.0f} %" for k, n in ((1, "prairies"), (2, "cultures"), (3, "landes"), (0, "hors RPG")))
              + " des prairies et cultures de CoSIA", flush=True)
        sol[herbe & (rpg == 1)] = 6; sol[herbe & (rpg == 2)] = 8; sol[herbe & (rpg == 3)] = 7
        sol[herbe & (rpg == 0) & (sol == 8)] = Z.get("hors_rpg", 6); del rpg, herbe     # hors du registre : de l'herbe en montagne, le plus souvent (voir le README)
        cos = sol; CLS = dict(enumerate(LF_CLS)); MOUS = (0, 6, 7, 8)
    elif os.path.exists(f"{DON}/rpg.geojson"):                       # à Nantes aussi, si le registre parcellaire est là (ZONE=nm python telechargement/donnees_lf.py rpg) :
        PRES = {"16", "17", "18", "19", "11", "28"}                    # CoSIA range les prairies temporaires avec les cultures ; le RPG les sépare
        rpg = rasterize(((shape(f["geometry"]), 4 if f["properties"]["code_group"] == "21" else 1 if f["properties"]["code_group"] in PRES else 2)
                         for f in json.load(open(f"{DON}/rpg.geojson"))["features"] if f["geometry"] and f["properties"].get("code_group")),
                        out_shape=cos.shape, transform=TR4, dtype="uint8"); cos = cos.copy(); herbe = (cos == 5) | (cos == 6)
        vig = (rpg == 4) & np.isin(cos, (0, 2, 5, 6))                  # les vignes (groupe 21) : CoSIA en 7 classes n'en a pas, leur teinte les range dans le bâti
        if vig.mean() > 0.001:
            cos[vig] = 7; CLS[7] = "vignes"; COUL["vignes"] = rgb("#c9a3bd" if SOL3D else "#e9dbe3")
            MOTIF["vignes"] = (rgb("#7b4d6e"), 0.30, 0.60, 0.85); SEMIS["vignes"] = (1.25, 0.17, 0.0, 6)   # des points en semis serré : les rangs de ceps
        print(f"vignes : {100 * float(vig.mean()):.1f} % du cadre", flush=True); del vig
        print("RPG : " + ", ".join(f"{n} {100 * float(((rpg == k) & herbe).sum()) / max(int(herbe.sum()), 1):.0f} %" for k, n in ((1, "prairies"), (2, "cultures"), (0, "hors RPG")))
              + " de l'herbe et des cultures de CoSIA ; " + f"hors RPG, {100 * float(((rpg == 0) & (cos == 6)).sum()) / max(int((cos == 6).sum()), 1):.0f} % de ses cultures", flush=True)
        cos[herbe & (rpg == 1)] = 5; cos[herbe & (rpg == 2)] = 6; del rpg, herbe   # hors du registre : ce que voit CoSIA (jardins, pelouses, maraîchage)
    mou = humide & np.isin(cos, MOUS)
    OCC = {m: taille(np.round(gaussian_filter(((cos == k) & ~mou).astype("f4"), 0.6) * 255).astype("u1")) for k, m in CLS.items()}
    OCC["humide"] = taille(np.round(gaussian_filter(mou.astype("f4"), 0.6) * 255).astype("u1")); del cos, humide, mou
else: OCC = {}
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
GRAIN = {m: semis(p_, r_, g_, long=l_) for m, (p_, r_, l_, g_) in SEMIS.items()} if not PHOTO else {}
def teintes_bdortho():                                             # l'image satellite, plus sombre et plus jaune que la BD ORTHO : ses teintes ramenées à celles de la
    import glob                                                    # BD ORTHO, canal par canal, d'après les dalles du Vernet (comme cartes/lieux/vue3d_lf.py)
    o_ = Image.open(f"{DON}/ortho_5m.jpg"); o_.draft("RGB", (o_.width // 8, o_.height // 8)); a_ = np.asarray(o_).reshape(-1, 3)
    fs = sorted(glob.glob(f"{DON}/dalles/photo_0.5m/*"))[:60]; T_ = np.tile(np.arange(256, dtype="u1")[:, None], (1, 3))
    if not fs: return T_
    b_ = np.concatenate([np.asarray(Image.open(f).convert("RGB").reduce(4)).reshape(-1, 3) for f in fs])
    for c in range(3): T_[:, c] = np.clip(np.round(np.percentile(b_[:, c], 100 * np.cumsum(np.bincount(a_[:, c], minlength=256)) / len(a_))), 0, 255)
    return T_
if PHOTO:                                                          # l'image satellite du cadre, à la taille de la carte
    Image.MAX_IMAGE_PIXELS = None; e_ = json.load(open(f"{DON}/meta.json"))["bbox_l93"]; o_ = Image.open(f"{DON}/ortho_5m.jpg"); r_ = o_.width / (e_[2] - e_[0])
    o_ = o_.crop((round((XA - e_[0]) * r_), round((e_[3] - YB) * r_), round((XB - e_[0]) * r_), round((e_[3] - YA) * r_))).resize((mw, mh), Image.LANCZOS)
    T_ = np.round(255 * (teintes_bdortho() / 255) ** env("GAMMA_PHOTO", 0.80)).astype("u1")   # éclaircie : une photo s'imprime sombre, et les rivières bleues s'y lisent mieux
    PHOTO_O = T_[np.asarray(o_), np.arange(3)]; del o_
    print(f"image satellite : {mw}×{mh} px, {(XB - XA) / mw:.1f} m par pixel · {time.time() - t0:.0f} s", flush=True)
ARB_COUL = {"feuillus": "#5f9448", "resineux": "#2c5a36", "arbres": "#5f9448"}   # les houppiers, plus foncés que le sol des forêts
def arbre(sorte, ech, S=4):                                        # un arbre vu de côté, éclairé du nord-ouest : (rgba, pied x, pied y) ; son ombre : (alpha, pied x, pied y)
    cone = sorte == "resineux"; R = (0.55 if cone else 0.80) * PT * ech; Hc = 2.2 * PT * ech if cone else 2 * R; Tt = (0.25 if cone else 0.38) * PT * ech
    w, h = int(np.ceil(2 * R + 3)), int(np.ceil(Hc + Tt + 3)); fx, fy = w / 2, h - 1.5
    v, u = (np.mgrid[0:h * S, 0:w * S] + 0.5) / S; base = rgb(ARB_COUL[sorte])
    if cone:                                                       # trois étages de branches, le côté ouest éclairé
        top = fy - Tt - Hc; t_ = np.clip((v - top) / Hc, 0, 1); dent = 0.80 + 0.20 * ((t_ * 3) % 1); lar = R * t_ * dent
        dans = (v >= top) & (v <= fy - Tt) & (np.abs(u - fx) <= lar); xn = np.clip((u - fx) / np.maximum(lar, 1e-3), -1, 1)
        lum = 0.60 + 0.42 * (0.5 - 0.5 * xn) + 0.10 * (1 - ((t_ * 3) % 1))
    else:                                                          # un houppier rond, un peu plus haut que large
        cy = fy - Tt - R; dx, dy = (u - fx) / R, (v - cy) / (R * 1.06); rr = dx * dx + dy * dy; dans = rr <= 1
        nz = np.sqrt(np.clip(1 - rr, 0, 1)); L_ = np.array([-0.55, 0.60, 0.58]); L_ /= np.linalg.norm(L_)
        lum = 0.55 + 0.62 * np.clip(dx * L_[0] - dy * L_[1] + nz * L_[2], 0, 1); lum *= 1 - 0.22 * np.clip((rr - 0.78) / 0.22, 0, 1)
    tronc = (np.abs(u - fx) <= 0.09 * PT * ech + 0.25) & (v > fy - Tt - (0.3 * R if not cone else 0)) & (v <= fy) & ~dans
    a = (dans | tronc).astype("f4"); col = np.where(dans[..., None], base * lum[..., None], rgb("#5d4c3c"))
    a4 = a.reshape(h, S, w, S).mean((1, 3)); c4 = (col * a[..., None]).reshape(h, S, w, S, 3).mean((1, 3)) / np.maximum(a4, 1e-6)[..., None]
    rgba = np.concatenate([c4, a4[..., None]], -1).astype("f4")
    # l'ombre portée, couchée vers le sud-est sur le sol vu de biais
    lo, la_ = (1.7 * R, 0.36 * R) if cone else (1.2 * R, 0.42 * R); ox, oy = (0.85 * R, 0.10 * R) if cone else (0.70 * R, 0.14 * R)
    ws, hs_ = int(np.ceil(2 * lo + abs(ox) * 2 + 3)), int(np.ceil(2 * la_ + abs(oy) * 2 + 3)); sx, sy = ws / 2, hs_ / 2
    v, u = (np.mgrid[0:hs_ * S, 0:ws * S] + 0.5) / S; e_ = ((u - sx - ox) / lo) ** 2 + ((v - sy - oy) / la_) ** 2
    om = np.clip((1 - e_) * 2.5, 0, 1).reshape(hs_, S, ws, S).mean((1, 3)).astype("f4")
    return rgba, fx, fy, om, sx, sy
@nb.njit(cache=True)
def plante(img, xs, ys, ks, lum, fk, SP, SPF, OM, OMF, papier, f_ombre):   # les ombres d'abord, puis les arbres du nord au sud : les plus proches devant
    H, W = img.shape[0], img.shape[1]
    for t in range(xs.size):
        k = ks[t]; x0 = xs[t] - int(OMF[k, 0]); y0 = ys[t] - int(OMF[k, 1])
        for r in range(OM.shape[1]):
            for c in range(OM.shape[2]):
                a = OM[k, r, c] * f_ombre * (1.0 - fk[t])
                y = y0 + r; x = x0 + c
                if a <= 0.0 or y < 0 or x < 0 or y >= H or x >= W: continue
                img[y, x, 0] = np.uint8(img[y, x, 0] * (1.0 - a)); img[y, x, 1] = np.uint8(img[y, x, 1] * (1.0 - 0.92 * a)); img[y, x, 2] = np.uint8(img[y, x, 2] * (1.0 - 0.70 * a))
    for t in range(xs.size):
        k = ks[t]; x0 = xs[t] - int(SPF[k, 0]); y0 = ys[t] - int(SPF[k, 1])
        for r in range(SP.shape[1]):
            for c in range(SP.shape[2]):
                a = SP[k, r, c, 3]; y = y0 + r; x = x0 + c
                if a <= 0.0 or y < 0 or x < 0 or y >= H or x >= W: continue
                for b in range(3):
                    v = SP[k, r, c, b] * lum[t]; v = v * (1.0 - fk[t]) + papier[b] * fk[t]
                    img[y, x, b] = np.uint8(min(max((img[y, x, b] / 255.0) * (1.0 - a) + v * a, 0.0), 1.0) * 255.0 + 0.5)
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
@nb.njit(cache=True)
def sorties(d1, w, di, dj, lab):                                   # chaque cellule prend l'étiquette de la cellule par où son eau quitte le cadre
    out = lab.copy(); pile = np.empty(d1.size, np.int64)
    for c0 in range(d1.size):
        if out[c0] != -9: continue
        c = c0; n = 0
        while out[c] == -9:
            pile[n] = c; n += 1; d = d1[c]
            if d < 0: break
            c = c + di[d] * w + dj[d]
        for k in range(n): out[pile[k]] = out[c]
    return out
BASSIN = None; A_RIV = 0.0; LPE = None; PARC_G = None; PART = {}     # BASSIN : ce qui garde ses couleurs ; LPE : le champ dont la ligne 0,5 est la ligne de partage des eaux
if "riviere" in Z:                                                 # le bassin de la rivière de la carte : le reste pâlit
    k = max((k for k in range(len(NOMS)) if NOMS[k] == Z["riviere"]), key=lambda k: acc.flat[CEL[OFF[k + 1] - 1]]); fin = CEL[OFF[k + 1] - 1]
    A_RIV = float(acc.flat[fin]); BASSIN = (vers_cible(dr.ravel(), WE, DI, DJ, fin).reshape(HE, WE) == 1); LPE = BASSIN
    if "embouchure" in Z:                                          # la rivière finit dans une ria : son bassin, c'est toute l'eau qui gagne la mer par la ria. La ria :
        FX0, FY1 = 96000, 7128000; ex_, ey_ = Z["embouchure"]       # la mer du cadre comprise dans le bassin de l'embouchure, au modèle de la France à 100 m
        i0, i1, j0, j1 = (FY1 - YB) // 100 - 2, (FY1 - YA) // 100 + 3, (XA - FX0) // 100 - 2, (XB - FX0) // 100 + 3
        dF_ = np.array(np.load("data/france/dir_100m.npy", mmap_mode="r")[i0:i1, j0:j1], np.int8); dF_[[0, -1], :] = -1; dF_[:, [0, -1]] = -1
        bF = vers_cible(dF_.ravel(), j1 - j0, DI, DJ, ((FY1 - ey_) // 100 - i0) * (j1 - j0) + (ex_ - FX0) // 100 - j0).reshape(i1 - i0, j1 - j0) == 1
        fi = ((FY1 - (YB - (np.arange(HE) + 0.5) * RE)) // 100 - i0).astype(int); fj = ((XA + (np.arange(WE) + 0.5) * RE - FX0) // 100 - j0).astype(int)
        mer_e = np.isnan(releve(RE)); ria = mer_e & bF[fi[:, None], fj[None, :]]; del dF_, bF
        bout = dr < 0; lab = np.where(bout, np.where(ria | (bout & ~mer_e & ndimage.binary_dilation(ria, np.ones((3, 3), bool))), 1, 0), -9).astype("i1")
        BASSIN = sorties(dr.ravel(), WE, DI, DJ, lab.ravel()).reshape(HE, WE) == 1; LPE = BASSIN; del lab, bout, mer_e
        A_RIV = float(BASSIN.sum()) * RE * RE / 1e6
        print(f"{Z['riviere']} : {acc.flat[fin]:.0f} km² à la marée, {A_RIV:.0f} km² avec la ria ({ria.sum() * RE * RE / 1e6:.1f} km² d'eau de mer)", flush=True); del ria
    print(f"{Z['riviere']} finit avec {A_RIV:,.0f} km² ; son bassin couvre {BASSIN.mean() * 100:.0f} % du cadre".replace(",", " "), flush=True)
@nb.njit(cache=True)
def aboutit(dF, i, j, ci, cj, r2, di, dj, nmax):                  # suit l'eau du modèle de la France jusqu'à la première cible approchée à moins de r cellules
    H, W = dF.shape
    for _ in range(nmax):
        for k in range(ci.size):
            if (i - ci[k]) ** 2 + (j - cj[k]) ** 2 <= r2: return k
        d = dF[i, j]
        if d < 0: return -1
        i += di[d]; j += dj[d]
        if i < 0 or j < 0 or i >= H or j >= W: return -1
    return -1
if "parc" in Z:                                                    # le parc garde ses couleurs, le reste du cadre pâlit
    PARC_G = unary_union([shapely.force_2d(shape(f["geometry"])) for f in json.load(open(Z["parc"]))["features"]])
    BASSIN = rasterize([(PARC_G, 1)], out_shape=(HE, WE), transform=from_origin(XA, YB, RE, RE), dtype="uint8").astype(bool)
if "versants" in Z:                                                # vers quelle rivière part l'eau de chaque cellule : on suit le modèle de la France depuis sa sortie du cadre
    FX0, FY1 = 96000, 7128000; dF = np.ascontiguousarray(np.load("data/france/dir_100m.npy", mmap_mode="r")); VN = list(Z["versants"])
    cib = np.array([L93(*p) for p in Z["versants"].values()]); ci, cj = ((FY1 - cib[:, 1]) // 100).astype(np.int64), ((cib[:, 0] - FX0) // 100).astype(np.int64)
    term = np.flatnonzero(dr.ravel() < 0); ti, tj = np.divmod(term, WE)
    fi = ((FY1 - (YB - (ti + 0.5) * RE)) // 100).astype(np.int64); fj = (((XA + (tj + 0.5) * RE) - FX0) // 100).astype(np.int64)
    u, inv_ = np.unique(fi * 100000 + fj, return_inverse=True); vu_ = np.array([aboutit(dF, int(q // 100000), int(q % 100000), ci, cj, 25 * 25, DI, DJ, 20000) for q in u], "i1")
    lab = np.full(HE * WE, -9, "i1"); lab[term] = vu_[inv_]; del dF
    VERS = sorties(dr.ravel(), WE, DI, DJ, lab).reshape(HE, WE); del lab
    LPE = VERS == 1; dedans_p = BASSIN if BASSIN is not None else np.ones((HE, WE), bool)
    for k, n in enumerate(VN): PART[n] = float((VERS[dedans_p] == k).mean())
    if "la Dore" in NOMS:                                          # la Dore, à sa sortie du cadre ou à l'Allier
        k = max((k for k in range(len(NOMS)) if NOMS[k] == "la Dore"), key=lambda k: acc.flat[CEL[OFF[k + 1] - 1]]); fin = CEL[OFF[k + 1] - 1]
        PART["la Dore"] = float((vers_cible(dr.ravel(), WE, DI, DJ, fin).reshape(HE, WE) == 1)[dedans_p].mean())
    print("l'eau du parc : " + ", ".join(f"{100 * v:.0f} % {n}" for n, v in PART.items()) + f", inconnue {100 * float((VERS[dedans_p] < 0).mean()):.1f} %", flush=True)
    del VERS
if BASSIN is not None: fade_o = taille(np.round(gaussian_filter(BASSIN.astype("f4"), 1.0) * 255).astype("u1"))
MER_FOND, MER_COTE, COTE = "#dbe9f3", "#b4cfe4", "#6b93b8"         # la mer de « 1001 cours d'eau en France » (cartes/france/carte.py) : plus soutenue le long de la côte, un liseré
if MER_R is not None:
    mer_o = taille(np.round(gaussian_filter(MER_R.astype("f4"), 0.6) * 255).astype("u1")); q_ = 4
    d_ = ndimage.distance_transform_edt(mer_o[::q_, ::q_] >= 128) * q_ / PT                       # en mer : la distance à la terre, en points
    cote_o = np.asarray(Image.fromarray((np.exp(-d_ / 6.0) * 255).astype("u1")).resize((mw, mh), Image.BILINEAR)); del d_
    tl_ = gaussian_filter(1 - mer_o.astype("f4") / 255, 0.22 * PT); lis_o = np.round(4 * tl_ * (1 - tl_) * 0.7 * 255).astype("u1"); del tl_
    print(f"mer : {100 * float(MER_R.mean()):.1f} % du cadre", flush=True)
FONDS_O = None
if MER_R is not None and Z.get("fonds"):                           # les fonds marins de la carte de France (telechargement/fonds_marins.py, EMODnet, pas de 100 m) : teinte de la
    if os.path.exists(f"{DON}/fonds_50m.npz"):                      # les fonds du cadre (donnees_lf.py fonds) : pleine résolution, sans trou
        f_ = np.load(f"{DON}/fonds_50m.npz"); FA_ = f_["cadre"]; PF_ = int(f_["pas"])
        fz = f_["z"][(FA_[3] - YB) // PF_:(FA_[3] - YA) // PF_, (XA - FA_[0]) // PF_:(XB - FA_[0]) // PF_].astype("f4")
    else:
        fz = np.load("data/france/fonds_marins_100m.npz")["z"]; FX0_, FY1_, PF_ = 96000, 7158000, 100   # profondeur et fonds ombrés, grossis 5 fois (le plateau breton est presque plat)
        fz = fz[(FY1_ - YB) // 100:(FY1_ - YA) // 100, (XA - FX0_) // 100:(XB - FX0_) // 100].astype("f4")
    fz = gaussian_filter(np.minimum(fz, 0), 100.0 / PF_)
    gy_, gx_ = np.gradient(5.0 * fz, float(PF_)); sl_ = np.arctan(np.hypot(gx_, gy_)); as_ = np.arctan2(-gx_, gy_); e_ = np.radians(45)
    h_ = sum(pa * (np.sin(e_) * np.cos(sl_) + np.cos(e_) * np.sin(sl_) * np.cos(np.radians(az) - as_)) for az, pa in ((315, 0.7), (270, 0.3))) - np.sin(e_)
    taille_f = lambda a: np.asarray(Image.fromarray(a.astype("f4"), "F").resize((mw, mh), Image.BILINEAR))
    FONDS_O = (taille_f(np.sqrt(np.clip(-fz, 0, 150) / 150)), taille_f(np.clip(h_, -0.8, 0.8)))
    print(f"fonds marins : jusqu'à {-fz.min():.0f} m", flush=True); del fz, gy_, gx_, sl_, as_, h_
RIA_O = None
if MER_R is not None and Z.get("rias"):                            # les rias : la mer plus étroite que 2 × rias m, qui ne contient aucun disque de ce rayon (ouverture
    q_ = max(1, round(50 / RR)); m_ = MER_R[::q_, ::q_]; r_ = Z["rias"] / (RR * q_)   # morphologique au pas de 50 m) : l'Odet, l'Aven, la Laïta, l'Aulne et leurs anses
    large_ = ndimage.distance_transform_edt(~(ndimage.distance_transform_edt(m_) >= r_)) < r_
    RIA_O = taille(np.round(gaussian_filter((m_ & ~large_).astype("f4"), 0.8) * 255).astype("u1"))
    print(f"rias : {100 * float((m_ & ~large_).sum()) / max(1, int(m_.sum())):.1f} % de la mer", flush=True); del m_, large_
FONDS_BLEU = ("#2c6ac4", COURS, "#133f8c")                        # fonds="bleu" : la mer du bleu des rivières (COURS), de la côte à 150 m
FONDS_T = [(0.0, "#dbe9f3"), (0.45, "#c6dbeb"), (0.75, "#a9c7e0"), (1.0, "#93b6d5")]   # la teinte de la mer de la carte de France, de la côte à 150 m
def mer(c, s):                                                     # la mer posée sur le fond, après la pâleur hors du bassin : elle garde sa teinte
    if MER_R is None: return c
    k = (mer_o[s].astype("f4") / 255)[..., None]
    if Z.get("mer_bleue"): return c * (1 - k) + rgb(COURS) * k      # la mer du bleu des rivières, sans liseré
    if FONDS_O is not None and Z.get("fonds") == "bleu":           # le bleu des rivières, un peu plus clair sur les hauts-fonds, plus sombre au large ; les fonds ombrés, sans liseré
        pr_, h_ = FONDS_O[0][s], FONDS_O[1][s]; fc_ = np.array([rgb(b) for b in FONDS_BLEU])
        mc = np.stack([np.interp(pr_, (0.0, 0.45, 1.0), fc_[:, b_]) for b_ in range(3)], -1) * (1 + 0.80 * h_[..., None])
        return c * (1 - k) + np.clip(mc, 0, 1) * k
    if FONDS_O is not None:                                        # la teinte de la profondeur, les fonds ombrés, plus soutenue le long de la côte
        pr_, h_ = FONDS_O[0][s], FONDS_O[1][s]; fu_ = [a for a, _ in FONDS_T]; fc_ = np.array([rgb(b) for _, b in FONDS_T])
        mc = np.stack([np.interp(pr_, fu_, fc_[:, b_]) for b_ in range(3)], -1) * (1 + 0.60 * h_[..., None])
        mc += (rgb(MER_COTE) - mc) * (0.5 * cote_o[s].astype("f4") / 255)[..., None]
    else: mc = rgb(MER_FOND) + (rgb(MER_COTE) - rgb(MER_FOND)) * (0.5 * cote_o[s].astype("f4") / 255)[..., None]
    if RIA_O is not None: r_ = (RIA_O[s].astype("f4") / 255)[..., None]; mc = mc * (1 - r_) + rgb(COURS) * r_   # les rias du bleu des rivières
    c = c * (1 - k) + mc * k; k = (lis_o[s].astype("f4") / 255)[..., None]; return c * (1 - k) + rgb(COTE) * k

if os.environ.get("FOND"):                                         # le fond seul, à plat : ni relief, ni ombre, ni vue de biais. La texture de la vue en 3D (cartes/lieux/vue3d_lf.py)
    f_ = np.empty((mh, mw, 3), "u1")
    if Z.get("mer_bleue"): COUL["eau"] = rgb(COURS)                 # en 3D aussi, la mer, la ria et les plans d'eau du bleu des rivières tracées par-dessus
    if os.environ.get("FOND_BATI"): COUL["bati"] = rgb(os.environ["FOND_BATI"])   # en 3D, les vrais bâtiments sont montés : le bâti de CoSIA (serres, hangars, cours) s'éclaircit
    for b in range(0, mh, 512):
        s = slice(b, min(b + 512, mh)); c = peint({m: OCC[m][s].astype("f4") / 255 for m in COUL}, np.zeros((s.stop - s.start, mw), "f4"), {m: GRAIN[m][s] for m in GRAIN})
        e_ = (OCC["eau"][s].astype("f4") / 255)[..., None]; c = c * (1 - e_) + e_ * COUL["eau"]
        if BASSIN is not None: k = (1 - fade_o[s].astype("f4") / 255)[..., None] * PALE; c = c * (1 - k) + rgb(PAPIER) * k
        f_[s] = np.clip(mer(c, s) * 255 + 0.5, 0, 255).astype("u1")
    hx_ = lambda c_: "#" + "".join(f"{int(round(255 * float(v_))):02x}" for v_ in c_)   # la légende du sol, telle que peinte : l'habillage de la vue 3D la reprend
    LIB_ = {"cultures": "Cultures", "prairies": "Prairies, pelouses", "vignes": "Vignes", "landes": Z.get("landes", "Landes"), "coupes": "Coupes forestières", "humide": "Zones humides",
            "nu": "Sol nu", "route": "Routes, parkings", "bati": "Bâti léger, cours", "eau": "Cours d'eau, plans d'eau" + (", mer" if Z.get("mer_bleue") and Z.get("mer_legende", True) else "")}
    LEG_ = [[m_, hx_(COUL[m_]), l_, hx_(MOTIF[m_][0]) if m_ in MOTIF else None] for m_, l_ in LIB_.items() if m_ in COUL]
    Image.fromarray(f_).save(os.environ["FOND"]); json.dump({"bbox": [XA, YA, XB, YB], "legende": LEG_}, open(os.path.splitext(os.environ["FOND"])[0] + ".json", "w"))   # l'emprise, pour caler la texture
    if BASSIN is not None and PALE > 0: Image.fromarray(fade_o).save(os.path.splitext(os.environ["FOND"])[0] + "_bassin.png")   # le bassin (255 dedans) : en 3D, arbres et bâtiments pâlissent aussi hors de lui
    print(f"fond seul : {os.environ['FOND']}, {mw}×{mh} px, {(XB - XA) / mw:.1f} m par pixel", flush=True)
    if env("FOND_COURS", 1) <= 0: sys.exit()                       # FOND_COURS=0 : le sol seul ; sinon les cours d'eau sont gardés, plus bas, pour l'habillage
    del f_
FOND_COURS = bool(os.environ.get("FOND"))
# --- le fond, pixel par pixel ------------------------------------------------------------------------------------------------------
img = None if FOND_COURS else np.empty((mh, mw, 3), "u1")
for b in (() if FOND_COURS else range(0, mh, 512)):
    s = slice(b, min(b + 512, mh)); h = hs_o[s]
    if PHOTO: c = PHOTO_O[s].astype("f4") / 255 * (1 + 0.5 * RELIEF * h[..., None])   # la photo a déjà ses ombres : le relief y est ajouté à moitié
    else: c = peint({m: OCC[m][s].astype("f4") / 255 for m in COUL}, h, {m: GRAIN[m][s] for m in GRAIN})
    c *= 1 - (cie_o[s].astype("f4") / 255 * CIEL)[..., None] * np.array([1.0, 0.94, 0.80], "f4")      # creux moins éclairés par le ciel
    c *= 1 - (omb_o[s].astype("f4") / 255 * OMBRES)[..., None] * np.array([1.0, 0.92, 0.70], "f4")    # ombres portées, un peu bleutées
    if "eau" in OCC: e_ = (OCC["eau"][s].astype("f4") / 255)[..., None]; c = c * (1 - e_) + e_ * COUL["eau"]   # l'eau : un aplat, sans ombre ni relief
    if voile_o is not None: v_ = (voile_o[s] ** 1.6 * VOILE)[..., None]; c = c * (1 - v_) + rgb("#e3e9ee") * v_   # un voile léger au fond des vallées
    if BASSIN is not None: k = (1 - fade_o[s].astype("f4") / 255)[..., None] * PALE; c = c * (1 - k) + rgb(PAPIER) * k
    img[s] = np.clip(mer(c, s) * 255 + 0.5, 0, 255).astype("u1")
if ARBRES:                                                         # un semis en quinconce bousculée ; un arbre là où la forêt l'emporte, plus rares dans les bois clairs
    g_ = np.random.default_rng(11); pas_ = float(Z.get("arbres_pas", 1.75)) * PT; dy_ = pas_ * 0.866; ny_, nx_ = int(mh / dy_) + 1, int(mw / pas_) + 1
    ax_ = ((np.arange(nx_)[None] + 0.5 * (np.arange(ny_)[:, None] % 2) + g_.uniform(-0.35, 0.35, (ny_, nx_))) * pas_).ravel()
    ay_ = ((np.arange(ny_)[:, None] + g_.uniform(-0.35, 0.35, (ny_, nx_))) * dy_).ravel()
    ax_ = np.clip(np.round(ax_), 0, mw - 1).astype(np.int64); ay_ = np.clip(np.round(ay_), 0, mh - 1).astype(np.int64)
    oc_ = np.stack([OCC[m][ay_, ax_] for m in SORTES_ARB], 1).astype("f4") / 255; tot_ = oc_.sum(1)
    ok_ = (tot_ > g_.uniform(0.30, 0.95, tot_.size)) & (OCC["eau"][ay_, ax_] < 100)
    if MER_R is not None: ok_ &= mer_o[ay_, ax_] < 100
    ax_, ay_, oc_ = ax_[ok_], ay_[ok_], oc_[ok_]; sorte_ = oc_.argmax(1); n_ = ax_.size; ech_ = g_.integers(0, 4, n_)   # quatre tailles
    lum_ = ((1 + RELIEF * hs_o[ay_, ax_]) * (1 - cie_o[ay_, ax_] / 255 * CIEL) * (1 - omb_o[ay_, ax_] / 255 * OMBRES) * g_.uniform(0.90, 1.10, n_)).astype("f4")   # la lumière de son versant
    fk_ = ((1 - fade_o[ay_, ax_] / 255) * PALE).astype("f4") if BASSIN is not None else np.zeros(n_, "f4")
    print(f"arbres : {n_:,} plantés ({', '.join(f'{int((sorte_ == q).sum()):,} {m}' for q, m in enumerate(SORTES_ARB))})".replace(",", " "), flush=True)
del hs_o, omb_o, cie_o, OCC, GRAIN, voile_o
if PHOTO: del PHOTO_O
if PLAN > 0:                                                       # la vue en relief : chaque pixel montre le point du terrain qui s'y projette
    @nb.njit(parallel=True, cache=True)
    def vue_oblique(dz):                                           # dz : remontée en pixels -> pour chaque pixel affiché, la ligne du terrain que l'on y voit
        h, w = dz.shape; src = np.empty((h, w), np.int32)
        for j in nb.prange(w):
            haut = h                                               # on remonte du sud (premier plan) vers le nord : `haut` est la limite déjà peinte
            for i in range(h - 1, -1, -1):
                t = int(np.floor(i - dz[i, j] + 0.5))
                if t < 0: t = 0
                if t < haut:
                    for r in range(t, haut): src[r, j] = i
                    haut = t
            for r in range(haut): src[r, j] = 0
        return src
    @nb.njit(parallel=True, cache=True)
    def derriere(src, n):                                          # au pied d'une crête, du côté caché, une ombre douce qui détache les plans
        h, w = src.shape; o = np.zeros((h, w), np.float32)
        for j in nb.prange(w):
            a = 0.0
            for r in range(h - 2, -1, -1):
                a = max(0.97 * a, min((src[r + 1, j] - src[r, j] - 1) / n, 1.0)); o[r, j] = a
        return o
    @nb.njit(parallel=True, cache=True)
    def visibles(dz, tol):                                         # une cellule est cachée si une autre, plus au sud, se projette plus au nord qu'elle
        h, w = dz.shape; v = np.zeros((h, w), np.bool_)
        for j in nb.prange(w):
            m = 1e9
            for i in range(h - 1, -1, -1):
                t = i - dz[i, j]
                if t <= m + tol: v[i, j] = True
                if t < m: m = t
        return v
    k_ = max(RE // RR, 1); vu = visibles((ZS / RR).astype("f4"), 0.5)[k_ // 2::k_, k_ // 2::k_][:HE, :WE]; eau_ = (acc >= SEUIL) & RIV   # vu au pas de l'eau
    print(f"vue en relief : {PLAN:g} m vers le nord par mètre d'altitude, jusqu'à {ZS.max() / MPM:.1f} mm ; cours d'eau cachés derrière une crête : "
          f"{100 * float((~vu & eau_).sum()) / max(int(eau_.sum()), 1):.2f} %", flush=True); del vu, eau_
    dzo = taille(ZS.astype("f4")) * (PX / MPM); SRC = vue_oblique(dzo); img = img[SRC, np.arange(mw)[None, :]]
    o_ = derriere(SRC, 40.0); img = (img * (1 - 0.22 * o_[..., None])).astype("u1"); del o_
    if ARBRES:
        yv_ = np.clip(np.round(ay_ - dzo[ay_, ax_]), 0, mh - 1).astype(np.int64); vis_ = np.abs(SRC[yv_, ax_] - ay_) <= 3
        print(f"arbres cachés derrière une crête : {100 * (1 - vis_.mean()):.1f} %", flush=True); ay_ = np.where(vis_, yv_, -10 ** 6)
    del SRC, dzo
if ARBRES:
    SPR = [arbre(SORTES_ARB[q], e) for q in range(len(SORTES_ARB)) for e in (0.82, 0.94, 1.06, 1.18)]
    hm, wm = max(a[0].shape[0] for a in SPR), max(a[0].shape[1] for a in SPR); ho, wo = max(a[3].shape[0] for a in SPR), max(a[3].shape[1] for a in SPR)
    SP = np.zeros((len(SPR), hm, wm, 4), "f4"); OM = np.zeros((len(SPR), ho, wo), "f4")
    for k_, (r_, fx_, fy_, o_, sx_, sy_) in enumerate(SPR): SP[k_, :r_.shape[0], :r_.shape[1]] = r_; OM[k_, :o_.shape[0], :o_.shape[1]] = o_
    SPF = np.array([[a[1], a[2]] for a in SPR], "f4"); OMF = np.array([[a[4], a[5]] for a in SPR], "f4")
    v_ = ay_ >= 0; o_ = np.argsort(ay_[v_], kind="stable")
    plante(img, ax_[v_][o_], ay_[v_][o_], (sorte_ * 4 + ech_)[v_][o_].astype(np.int64), lum_[v_][o_], fk_[v_][o_], SP, SPF, OM, OMF, rgb(PAPIER).astype("f4"), 0.30)
    del ax_, ay_, sorte_, ech_, lum_, fk_, SP, OM
    print(f"arbres plantés {time.time() - t0:.0f} s", flush=True)
print(f"fond {time.time() - t0:.0f} s", flush=True)
fig = plt.figure(figsize=(pw / DPI, ph / DPI), dpi=DPI, facecolor=PAPIER)
ax = fig.add_axes([marge / pw, bas / ph, mw / pw, mh / ph]); ax.set_axis_off(); ax.set_xlim(XA, XB); ax.set_ylim(YA, YB)
pg = fig.add_axes([0, 0, 1, 1]); pg.set_axis_off(); pg.set_xlim(0, PAGE[0]); pg.set_ylim(0, PAGE[1])          # la page en millimètres, par-dessus la carte (l'encart)
if img is not None: fig.figimage(img, xo=marge, yo=bas, zorder=-1)
del img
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
montre = (acc >= SEUIL_T) & (dr >= 0); idx = np.flatnonzero(montre); n = idx.size; si, sj = np.divmod(idx, WE); sd = dr.flat[idx].astype(int); i2, j2 = si + DI[sd], sj + DJ[sd]
pos = np.full(HE * WE, -1, np.int64); pos[idx] = np.arange(n); dk = pos[i2 * WE + j2]; del pos
sa = acc.flat[idx]; o = np.argsort(sa, kind="stable"); up = np.full(n, -1, np.int64); v = dk[o] >= 0; up[dk[o][v]] = o[v]   # l'affluent principal de chaque cellule
upi = np.where(up >= 0, up, np.arange(n)); dni = np.where(dk >= 0, dk, np.arange(n))
S = np.c_[XA + (sj + 0.5) * RE, YB - (si + 0.5) * RE]; Q = np.c_[XA + (j2 + 0.5) * RE, YB - (i2 + 0.5) * RE]
for _ in range(4): S = 0.25 * S[upi] + 0.5 * S + 0.25 * S[dni]
E = np.where((dk >= 0)[:, None], S[np.maximum(dk, 0)], Q); sx, sy = S[:, 0], S[:, 1]; riv = RIV.flat[idx]
L_MIN, FILET, L_MAX = 0.26, 0.14, {"A2": 4.4, "A3": 4.6, "A4": 5.4}[FORMAT]; EXPO = np.log((L_MAX - FILET) / L_MIN) / np.log(Z.get("amax", float(acc.max())) / SEUIL)   # le plus gros trait : la Loire à Nantes, ou la plus grande rivière du cadre
if FR: L_MIN, FILET = 0.30, 0.22; EXPO = np.log((L_MAX - FILET) / L_MIN) / np.log(Z.get("amax", float(acc.max())) / SEUIL)   # 1001 : des capillaires plus épais et plus bleus
def largeur(a): return FILET + L_MIN * (np.maximum(a, SEUIL) / SEUIL) ** EXPO
def couleur(a): u = np.clip(np.log10(np.maximum(a, SEUIL) / SEUIL) / np.log10(60 if FR else 500), 0, 1); return rgb(CLAIR) * (1 - u) + rgb(COURS) * u
LW_RUIS = 0.24                                                     # le ruissellement : un filet de 0,24 point, plus fin que le plus petit cours d'eau
dans = BASSIN.flat[idx] if BASSIN is not None else np.ones(n, bool)
GR = 0.5; GW, GH = int(mw / PT / GR) + 1, int(mh / PT / GR) + 1; occupe = np.zeros((GH, GW), bool); trou = np.zeros((GH, GW), bool); AMAX = np.zeros((GH, GW), "f4")
def g_xy(x, y): return ((np.asarray(x) - XA) / MPP / GR).astype(int), ((YB - np.asarray(y)) / MPP / GR).astype(int)
sgx, sgy = g_xy(sx, sy); sok = (sgx >= 0) & (sgx < GW) & (sgy >= 0) & (sgy < GH); np.maximum.at(AMAX, (sgy[sok & riv], sgx[sok & riv]), sa[sok & riv])

# --- les plans d'eau de la BD TOPO --------------------------------------------------------------------------------------------------
CADRE = sbox(XA - 200, YA - 200, XB + 200, YB + 200); eaux = []; lacs = {}
for f in json.load(open(f"{DON}/surfaces_hydro.geojson"))["features"]:          # ceux de la zone : à Nantes, ceux de data/nm ; au parc, ceux de data/lf
    p_ = f["properties"]; nat = p_.get("nature") or ""
    if not f["geometry"] or nat.startswith(("Réservoir", "Marais")) or (p_.get("persistance") != "Permanent" and nat not in ("Ecoulement naturel", "Canal", "Lac")): continue
    g = shapely.make_valid(shapely.force_2d(shape(f["geometry"]))).intersection(CADRE)   # make_valid : un contour simplifié (un grand cadre) peut se recouper
    if g.is_empty: continue
    eaux.append(g); nl = p_.get("cpx_toponyme_de_plan_d_eau")
    if nl and g.area > 60000:                                        # un nom par plan d'eau, posé sur son plus grand morceau
        nl = unicodedata.normalize("NFC", nl).split("/")[-1].strip()
        if nl not in lacs or g.area > lacs[nl].area: lacs[nl] = g
EAU = unary_union(eaux); del eaux
if FOND_COURS:                                                     # les cours d'eau de la carte, pour les vues 3D : l'habillage (cartes/lieux/vue3d_ville.py) les trace
    t_ = np.asarray(Image.open(os.environ["FOND"])).copy()         # et les plans d'eau de la BD TOPO sur la texture, comme sur la carte : CoSIA ne voit pas tous les étangs
    e_ = rasterize([(g, 1) for g in getattr(EAU, "geoms", [EAU]) if not g.is_empty], out_shape=t_.shape[:2], transform=from_origin(XA, YB, (XB - XA) / t_.shape[1], (YB - YA) / t_.shape[0]),
                   dtype="uint8").astype(bool)
    k_ = ((1 - fade_o.astype("f4") / 255) * PALE)[..., None] if BASSIN is not None and fade_o.shape == t_.shape[:2] else 0.0
    t_[e_] = np.clip((COUL["eau"] * (1 - k_) + rgb(PAPIER) * k_)[e_] * 255 + 0.5 if np.ndim(k_) else COUL["eau"] * 255 + 0.5, 0, 255).astype("u1")
    Image.fromarray(t_).save(os.environ["FOND"]); print(f"plans d'eau de la BD TOPO : {100 * float(e_.mean()):.2f} % de la texture", flush=True); del t_, e_
    if FR: riv = np.ones_like(riv)                                 # par-dessus l'image, comme les noms, sinon les arbres les cachent
    u_ = np.clip(np.log10(np.maximum(sa[riv], SEUIL) / SEUIL) / np.log10(60 if FR else 500), 0, 1)[:, None]
    c_ = rgb(CLAIR) * (1 - u_) + rgb(COURS) * u_; c_ = np.where(dans[riv][:, None], c_, c_ * (1 - PALE) + rgb(PAPIER) * PALE)
    f_ = os.path.splitext(os.environ["FOND"])[0] + "_cours.npz"
    np.savez_compressed(f_, a=(S[riv] - [XA, YA]).astype("f4"), b=(E[riv] - [XA, YA]).astype("f4"), origine=np.array([XA, YA], "f8"), lw=largeur(sa[riv]).astype("f4"),
                        coul=c_.astype("f4"), km2=sa[riv].astype("f4"), carte_mm=np.float32(mw / DPI * 25.4))
    print(f"cours d'eau : {f_}, " + f"{int(riv.sum()):,}".replace(",", " ") + f" segments, de {float(largeur(SEUIL)):.2f} à {float(largeur(sa.max())):.2f} pt sur une carte de {mw / DPI * 25.4:.0f} mm", flush=True); sys.exit()

# --- l'encart : dans le coin du bas où passe le moins d'eau ----------------------------------------------------------------------------
IW, IH = {"A2": (134, 60), "A3": (112, 50), "A4": (92, 44)}[FORMAT]; IO = 6.0      # taille de l'encart et retrait depuis le bord de la carte, mm
TT = {"A2": (24.0, 8.6, 6.5), "A3": (19.0, 8.0, 6.3), "A4": (15.5, 7.2, 5.8)}[FORMAT]; PAD = 4.6 if FORMAT != "A2" else 5.4
def textes(n_noms): return {"nm": ("NANTES MÉTROPOLE",
                                      "Ici, toute l'eau va à la Loire. Qu'une goutte tombe sur Orvault ou sur Vertou, la pente la confie au Cens, à l'Erdre ou à la Sèvre, qui la rendent au fleuve, puis à la mer.",
                                      f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief, autour des bâtiments."),
                            "sevre": ("LA SÈVRE NANTAISE",
                                      f"Née dans les collines des Deux-Sèvres, elle a fait plus de cent kilomètres quand elle arrive ici. Entre Rezé et Nantes, elle confie à la Loire l'eau de {mille(round(A_RIV, -1))}{N}km².",
                                      f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief. Hors du bassin de la Sèvre, la carte pâlit ; le pointillé suit la ligne de partage des eaux."),
                            "erdre": ("L'ERDRE",
                                      f"Née en Anjou, elle s'étale entre Sucé et Nantes en un long plan d'eau tranquille. Elle y reçoit le Gesvres puis le Cens, passe sous la ville par un tunnel et confie à la Loire l'eau de {mille(round(A_RIV, -1))}{N}km².",
                                      f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief, autour des bâtiments. Hors du bassin de l'Erdre, la carte pâlit ; le pointillé suit la ligne de partage des eaux."),
                            "vernet": ("LE VERNET-LA-VARENNE",
                                       f"Sur les hauteurs du Livradois, entre {mille(round(Z0, -1))} et {mille(round(ZMAX, -1))}{N}m d'altitude : le bourg "
                                       "du Vernet-la-Varenne, Lozemond, Sainte-Catherine et, à l'est, Saint-Germain-l'Herm. Ici, les ruisseaux naissent : la carte les suit de leur source.",
                                       f"{n_noms} cours d'eau nommés. Traits pleins : les cours d'eau ; traits fins : le ruissellement calculé sur le relief. Carte à plat, le nord en haut."),
                            "dore": ("LA DORE",
                                     "Elle naît à 930 m, près de Saint-Bonnet-le-Bourg, file vers Dore-l'Église, puis remonte vers le nord entre le Livradois et le Forez, "
                                     f"par Arlanc, Ambert, Olliergues et Courpière. Au nord de Puy-Guillaume, à 265 m, elle confie à l'Allier l'eau de {mille(round(A_RIV, -1))}{N}km².",
                                     f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief. Hors du bassin de la Dore, la carte pâlit ; "
                                     "le pointillé suit la ligne de partage des eaux."),
                            "quimper": ("QUIMPER",
                                        "Kemper, en breton : le confluent. Née dans les Montagnes Noires, l'Odet reçoit le Jet aux portes de la ville, puis le Steir "
                                        f"en son cœur, où la marée remonte jusqu'aux quais. Son estuaire mène à la mer, à Bénodet, l'eau de {mille(round(A_RIV, -1))}{N}km².",
                                        f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief. "
                                        + ("Le relief est vu de biais, depuis le sud : les sommets remontent vers le nord. " if PLAN > 0 else "")
                                        + ("Hors du bassin de l'Odet, la carte pâlit ; le pointillé suit la ligne de partage des eaux." if PALE > 0
                                           else "Le pointillé suit la ligne de partage des eaux du bassin de l'Odet.")),
                            "finistere_sud": ("FINISTÈRE SUD",
                                              "Penn-ar-Bed, le bout du monde. Des Montagnes Noires à l'Atlantique, l'Aulne, l'Odet, l'Aven, l'Ellé et l'Isole "
                                              "descendent vers la mer, qui remonte au-devant d'eux dans les rias, jusqu'aux quais de Quimper, de Pont-Aven et de Quimperlé.",
                                              f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief. Carte à plat, le nord en haut."),
                            "bretagne": ("BRETAGNE",
                                         "Breizh, la péninsule tendue vers l'Atlantique. Des monts d'Arrée et des Montagnes Noires, l'eau part au nord vers la Manche, "
                                         "au sud vers l'océan, par l'Aulne, le Blavet, l'Odet ou la Rance ; la Vilaine emporte celle de l'est, de Rennes à la mer. "
                                         "Partout, la mer remonte les rias au-devant des rivières.",
                                         f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief. Carte à plat, le nord en haut."),
                            "lf": ("LIVRADOIS-FOREZ", texte_lf(),
                                   f"{n_noms} cours d'eau nommés. Traits fins : le ruissellement calculé sur le relief. Le relief est vu de biais, depuis le sud : "
                                   "les sommets remontent vers le nord." + (" Hors du parc, la carte pâlit." if PALE > 0 else ""))}[ZONE]
def texte_lf():                                                    # les parts viennent du calcul : l'eau de chaque cellule du parc, suivie jusqu'à Vichy ou jusqu'à Roanne
    pd, pa, pl = (round(100 * PART.get(n, 0.0)) for n in ("la Dore", "l'Allier", "la Loire"))
    return ("Entre la plaine de l'Allier et celle de la Loire, deux montagnes : le Livradois à l'ouest, le Forez à l'est, qui culmine à Pierre-sur-Haute "
            f"(1{N}634 m). La Dore coule entre les deux, du sud au nord, et emporte vers l'Allier l'eau de {pd} % du parc ; "
            f"{pa - pd} % gagne l'Allier par d'autres rivières, {pl} % part vers la Loire, au-delà de la ligne de partage des eaux.")
LEGENDE = [("bati", "Bâti"), ("route", "Routes"), ("nu", "Sol nu"), ("cultures", "Cultures"), ("prairies", "Prairies"), ("arbres", "Arbres"),
           ("humide", "Zones humides"), ("eau", "Marais, prés inondés"), ("cours", "Rivières, plans d'eau")]   # les couleurs du sol, chacune avec son nom
if LF: LEGENDE = [("bati", "Bâti"), ("route", "Routes"), ("nu", "Sol nu"), ("cultures", "Cultures"), ("prairies", "Prairies"), ("landes", Z.get("landes", "Landes, estives")),
                            ("coupes", "Coupes"), ("feuillus", "Feuillus"), ("resineux", "Résineux"), ("humide", "Zones humides"), ("cours", "Rivières, plans d'eau"),
                            ("parc", "Limite du parc"), ("lpe", "Partage des eaux Allier · Loire")][:None if ZONE == "lf" else -2]   # le Vernet : ni limite du parc ni partage des eaux dans le cadre
if Z.get("mer_bleue") or Z.get("fonds") == "bleu": LEGENDE = [(m_, "Rivières, plans d'eau, mer" if m_ == "cours" else t_) for m_, t_ in LEGENDE]
if PHOTO: LEGENDE = [(m_, s_) for m_, s_ in LEGENDE if m_ in ("cours", "parc", "lpe")]   # sur la photo, pas de couleurs du sol à expliquer
SW, SH, SG, SE, RANG = {"A2": (4.8, 2.9, 1.4, 3.8, 4.6), "A3": (4.4, 2.7, 1.3, 3.4, 4.1), "A4": (3.8, 2.4, 1.0, 2.4, 3.7)}[FORMAT]   # case, son écart au nom, écart entre deux entrées, hauteur d'un rang, mm
LEG = [[]]; x_ = 0.0
for m_, s_ in LEGENDE:
    w_ = SW + SG + larg_mm(s_, "regular", TT[2])
    if LEG[-1] and x_ + w_ > IW - 2 * PAD: LEG.append([]); x_ = 0.0
    LEG[-1].append((m_, s_, x_)); x_ += w_ + SE
if FR:                                                             # 1001 : la dernière ligne dit ce que sont les traits bleus et les rubans
    textes_0 = textes
    def textes(n_noms):
        a_, b_, c_ = textes_0(n_noms); reste = c_.split(". ", 2)
        return a_, b_, (f"{n_noms} cours d'eau nommés. Chaque trait bleu suit l'eau calculée sur le relief, dès {f"{SEUIL_T:g}".replace(".", ",")}{N}km² drainés, et s'épaissit vers l'aval ; "
                        f"au-delà de {mille(RUBAN_MIN)}{N}km², la rivière s'élargit en ruban et son nom s'y écrit en blanc." + (" " + reste[2] if len(reste) == 3 else ""))
if PHOTO:                                                          # la dernière ligne dit d'où vient le fond
    textes_2 = textes
    def textes(n_noms):
        a_, b_, c_ = textes_2(n_noms)
        return a_, b_, c_ + " Le fond est l'image satellite de l'IGN (mosaïque SPOT 2025, pixels de 5 m), ses teintes ramenées à celles de la BD ORTHO."
if ARBRES:                                                         # la dernière ligne dit ce que sont les petits arbres
    textes_1 = textes
    def textes(n_noms):
        a_, b_, c_ = textes_1(n_noms)
        return a_, b_, c_ + " Chaque petit arbre figure un bout de forêt, d'après CoSIA : " + ("boules pour les feuillus, cônes pour les résineux." if LF else "un arbre pour un bosquet.")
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
if PLAN > 0: gy1 = GH                                              # vue en relief : ce qui est sous l'encart remonte vers lui ; pas de nom au-dessous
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
def pose(s, style, t, cx, cy, ang, adv, sorte, halo=0.0, ancre=None):   # ancre : les points dont le nom suit la remontée (vue en relief) ; par défaut, chaque lettre la sienne
    dz = np.broadcast_to(decal(*(ancre if ancre is not None else (cx, cy))), np.shape(cx))
    for ch, x, y, a, av, d in zip(s, cx, cy, ang, adv, dz):
        if ch == " ": continue
        g = glyphe(ch, style, t); v_ = g.vertices - [av / 2, 0.33 * t]; c, si_ = np.cos(a), np.sin(a)
        glyphes.append((Path(np.c_[v_[:, 0] * c - v_[:, 1] * si_, v_[:, 0] * si_ + v_[:, 1] * c] * MPP + [x, y + d], g.codes), sorte, halo))
un = lambda s, x, y: (np.full(len(s), float(x)), np.full(len(s), float(y)))   # un nom posé d'un bloc : la remontée de son point d'attache
def a_plat(s, style, t, x, y, esp=0.0, ancre="c", angle=0.0):
    pen, adv = avances(s, style, t); pen = pen + esp * t * np.arange(len(s)); L = pen[-1] + adv[-1]; o_ = (pen + adv / 2 - {"g": 0, "c": L / 2, "d": L}[ancre]) * MPP
    return x + o_ * np.cos(angle), y + o_ * np.sin(angle), adv

# --- les noms : d'abord l'eau (plans d'eau, puis cours d'eau du plus grand au plus petit), le plus possible ; les communes ensuite ----------
SV = 0.92 if FORMAT == "A4" else 1.0; n_lacs = 0
for nl, g in sorted(lacs.items(), key=lambda l: -l[1].area):
    if PHOTO and g.area < 5e5: continue                            # sur la photo, les grands lacs seulement
    p_ = g.representative_point(); t = 6.0 * SV; cx, cy, adv = a_plat(nl, "medium_italique", t, p_.x, p_.y, 0.02); gx, gy = g_xy(cx, cy); r = int((0.5 * t + 0.6) / GR)
    gb = g.buffer(0); dedans_ = all(gb.contains(shapely.Point(a_, b_)) for a_, b_ in zip(np.r_[cx[0] - 0.45 * t * MPP, cx[-1] + 0.45 * t * MPP], np.r_[cy[0], cy[-1]]))
    if libre(gx, gy, r): marque(occupe, gx, gy, r); pose(nl, "medium_italique", t, cx, cy, np.zeros(len(nl)), adv, "blanc" if dedans_ else "eau", 0.0 if dedans_ else 0.30 * t, un(nl, p_.x, p_.y)); n_lacs += 1
STYLE = {1: ("demi_italique", 12.0 * SV, 0.12, 13), 2: ("demi_italique", 9.0 * SV, 0.06, 10), 3: ("demi_italique", 7.0 * SV, 0.03, 9),
         4: ("etroit_italique", 6.4 * SV, 0.02, 10), 5: ("etroit_italique", 5.8 * SV, 0.01, 12),   # 5 : 5,8 points (5,3 à l'A4)
         6: ("etroit_italique", 5.0 * SV, 0.0, 14)}                  # 6 : le tout dernier recours d'un nom qui ne trouve pas de place, 5 points (4,6 à l'A4)
classe = lambda a: 1 if a >= 20000 else 2 if a >= 300 else 3 if a >= 10 else 4; MARGE_NOM = 1.0; NOM_MIN = env("NOM_MIN", 80.0 if PHOTO else Z.get("nom_min", 0.0))   # sur la photo, les noms des rivières qui drainent 80 km²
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
                    marque(occupe, gx, gy, r); pose(n_, style, t, cx, cy, np.zeros(len(n_)), adv, "eau", 0.26 * t, un(n_, x[k], y[k])); return 1
    if os.environ.get("BAVARD") and len(tailles) > 1: print(f"  à plat impossible : {nom} ({len(ks)} points) " + ", ".join(f"{q} {v}" for q, v in pourquoi.items()), flush=True)
    return 0
def le_long(nom, morceaux):                                        # un nom que le tracé calculé n'a pas porté : posé le long de sa ligne de la BD TOPO ou d'OSM
    g = unary_union([m for m, _, _ in morceaux]).intersection(VISIBLE_50)   # la partie visible : ni au ras du cadre, ni sous l'encart
    if not grand(nom):                                             # un ruisseau s'écrit sur la terre, pas dans la Loire où finit sa ligne
        terre = g.difference(EAU)
        if terre.length >= 100: g = terre
    traits = [r for q in getattr(g, "geoms", [g]) for r in getattr(q, "geoms", [q]) if r.geom_type == "LineString" and not r.is_empty]   # les traits seuls, sans les points d'une découpe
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
    places = []; nmax = 1 + int(S_ / rep_m); r = int(np.ceil((0.5 * t + 0.4) / GR)); rr = int(np.ceil((RUBAN / 2 * t + 0.5) / GR)); pad = 0.45 * t * MPP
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
        for mode in (("ruban",) if FR and BVMAX[nom] >= RUBAN_MIN else ()) + ("dans", "dessus", "dessous") + (("sur",) if lw <= 1.2 else ()):
            if mode in ("dans", "sur", "ruban"): px_, py_ = cx, cy
            if mode == "ruban":                                    # le ruban suit la même courbe que les lettres, un peu au-delà des deux bouts
                ss = np.linspace(max(s0 - pad, 0), min(s0 + Lm + pad, S_), max(10, int((Lm + 2 * pad) / (0.7 * MPP)))); rx, ry = np.interp(ss, s, xs), np.interp(ss, s, ys)
                gx, gy = g_xy(rx, ry)
                if libre(gx, gy, rr): choix = mode; break
                continue
            else: sg = 1 if mode == "dessus" else -1; d_ = (lw / 2 + 0.8 + (0.45 if sg > 0 else 0.47) * t) * MPP; px_, py_ = cx + sg * d_ * nx, cy + sg * d_ * ny
            if mode == "dans" and (not grand(nom) or not shapely.contains_xy(eau_dedans(t), px_, py_).all()): continue
            gx, gy = g_xy(px_, py_)
            if not libre(gx, gy, r): continue
            if mode in ("dessus", "dessous") and (sur_eau(px_, py_, nx, ny, t) or dessous(px_, py_, 0.38 * t) > max(0.3 * amax, 6 * SEUIL)): continue
            if mode == "sur" and dessous(cx, cy, 0.55 * t) > max(1.6 * amax, amax + 10 * SEUIL): continue
            choix = mode; break
        if choix is None: refus["place prise"] += 1; continue
        marque(occupe, gx, gy, rr if choix == "ruban" else r)
        if choix == "ruban": rubans.append((np.c_[rx, ry], RUBAN * t)); pose(nom, style, t, px_, py_, ang, adv, "blanc")
        elif choix == "dans": pose(nom, style, t, px_, py_, ang, adv, "blanc")
        else: pose(nom, style, t, px_, py_, ang, adv, "eau", (0.34 if choix == "sur" else 0.26) * t * (1.5 if FR else 1.0), (cx, cy))   # le nom suit son cours d'eau
        if choix == "sur": marque(trou, gx, gy, int(np.ceil((0.5 * t + 0.5) / GR)))
        places.append(s0); deja.setdefault(nom, []).append((cx.mean(), cy.mean()))
    return len(places)
for k in np.lexsort((-np.diff(OFF), -BV)):
    c = CEL[OFF[k]:OFF[k + 1]]; i, j = np.divmod(c, WE); x, y = XA + (j + 0.5) * RE, YB - (i + 0.5) * RE; G_ = LIGNE.get(NOMS[k])
    pres_ = shapely.dwithin(G_[0], shapely.points(x, y), G_[1]) if G_ else np.ones(c.size, bool)   # le nom ne s'écrit que là où le tracé calculé suit sa vraie ligne
    if not grand(NOMS[k]): pres_ &= ~shapely.contains_xy(EAU, x, y)   # un ruisseau ne se nomme pas dans la Loire qu'il rejoint
    ok = montre.flat[c] & ~pris[c] & pres_; pris[c[pres_]] = True
    if not ok.any() or BV[k] < SEUIL_T or (BVMAX[NOMS[k]] >= 100 and BV[k] < 0.02 * BVMAX[NOMS[k]]): continue   # un fossé du lit majeur qui porte le nom du fleuve
    if BVMAX[NOMS[k]] < NOM_MIN: continue                          # à petite échelle, seuls les cours d'eau qui drainent assez de terrain ont leur nom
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
    if nom in nommes or BVMAX.get(nom, 0.0) < NOM_MIN: continue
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
COMMUNES = [(unicodedata.normalize("NFC", c["nom"]), *L93(*(c.get("mairie") or c["centre"])["coordinates"]), c.get("population", 0) or 0)
            for c in json.load(open(f"{DON}/communes.json" if LF else "data/france/geo_api/communes_44.json"))]
COMMUNES = [(Z.get("renomme", {}).get(n, n), x, y, p) for n, x, y, p in COMMUNES] + [(n, x, y, 0) for n, x, y in Z.get("lieux", [])]
n_villes = 0
def style_commune(nom, pop):                                       # Nantes en grand ; au Livradois-Forez, trois tailles selon la population
    if nom == Z.get("ville"): return ("demi", 9.0, 0.20), True           # la ville de la carte, en grand
    if not LF: return (("demi", 8.0, 0.18) if nom == "Nantes" else ("medium", 5.4, 0.12) if (nom in NM or ZONE != "nm") else ("regular", 5.0, 0.10)), nom in NM or ZONE != "nm"
    return (("demi", 7.4, 0.16) if pop >= 8000 else ("medium", 6.0, 0.13) if pop >= 2500 else ("medium", 5.0, 0.10)), pop >= 800
for nom, x, y, pop in sorted(COMMUNES, key=lambda c: -c[3]):     # les communes, en petites capitales grises, là où l'eau laisse de la place
    if not (XA + 700 < x < XB - 700 and YA + 500 < y < YB - 500): continue
    if PARC_G is not None and pop < Z.get("communes_hors", 0) and not PARC_G.contains(shapely.Point(x, y)): continue   # hors du parc, les plus grandes seulement
    if pop < Z.get("communes_min", 0) and nom != Z.get("ville"): continue   # un grand cadre : les communes les plus peuplées seulement
    if PHOTO and pop < env("COMMUNES_MIN", 4000): continue           # sur la photo, les villes seulement
    (st, t, esp), fonce = style_commune(nom, pop)
    t *= SV; s_ = nom.upper()
    for oy in (0, 1.3 * t, -1.3 * t, 2.4 * t, -2.4 * t, 3.5 * t, -3.5 * t):
        cx, cy, adv = a_plat(s_, st, t, x, y + oy * MPP, esp); gx, gy = g_xy(cx, cy); r = int(np.ceil((0.5 * t + 0.6) / GR))
        if libre(gx, gy, r): marque(occupe, gx, gy, r); pose(s_, st, t, cx, cy, np.zeros(len(s_)), adv, "ville" if fonce else "village", 0.34 * t, un(s_, x, y)); n_villes += 1; break
print(f"{n_noms} cours d'eau nommés ({n_poses} étiquettes, dont {n_plat} à l'horizontale) sur {len(set(NOMS))} noms tracés, {n_lacs} plans d'eau, {n_villes} communes · refus : "
      + ", ".join(f"{q} {v}" for q, v in sorted(refus.items(), key=lambda q: -q[1])) + f" · {time.time() - t0:.0f} s", flush=True)

# --- dessin ----------------------------------------------------------------------------------------------------------------------
m = ~(sok & trou[np.clip(sgy, 0, GH - 1), np.clip(sgx, 0, GW - 1)])
leve = lambda P_: np.c_[P_[:, 0], P_[:, 1] + decal(P_[:, 0], P_[:, 1])]   # vue en relief : chaque point remonte vers le nord avec le terrain
seg = np.stack([leve(S), leve(E)], 1).astype("f4")
pale = lambda c_: c_ * (1 - PALE) + rgb(PAPIER) * PALE
if FR: riv = np.ones_like(riv)                                     # 1001 : tout ce qui draine plus de SEUIL est un cours d'eau, du même bleu
LISERE = Z.get("lisere", 0.6) if PHOTO else 0.0 if FR else Z.get("lisere", 0.0)   # sur la photo, même en 1001                       # un liseré clair sous les cours d'eau : ils se détachent des versants ombrés
if LISERE:
    dl_ = dans | (PALE == 0)                                       # sans pâleur, le liseré partout
    for q in np.unique(np.clip(np.floor(np.log10(np.maximum(sa, SEUIL) / SEUIL) * 6), 0, 60).astype(int)[m & riv & dl_]):
        sel = m & riv & dl_ & (np.clip(np.floor(np.log10(np.maximum(sa, SEUIL) / SEUIL) * 6), 0, 60).astype(int) == q)
        ax.add_collection(LineCollection(seg[sel], colors=[rgb(PAPIER)], alpha=0.55, linewidths=float(largeur(SEUIL * 10 ** ((q + 0.5) / 6))) + LISERE, capstyle="round", joinstyle="round", zorder=2.95))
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
dessine(chemins(shapely.transform(EAU, leve) if PLAN > 0 else EAU), 3.2, facecolor=COURS, edgecolor=COURS, lw=0.15, joinstyle="round")
TRAIT_LPE = [("#2f3a44", 1.1, (0, (0.01 / 1.1, 2.4 / 1.1)), 1.0)]                # couleur, épaisseur, tirets, opacité
TRAIT_PARC = [("#5d7d52", 3.2, "solid", 0.30), ("#3d5636", 0.7, "solid", 1.0)]   # la limite du parc : une bande verte transparente et un trait fin
if PHOTO: TRAIT_PARC = [("#fbf8f0", 2.6, "solid", 0.55), ("#2f4a2a", 0.9, "solid", 1.0)]   # sur la photo : une bande claire, qui se détache des forêts sombres, et un trait vert foncé
if LPE is not None:                                                # la ligne de partage des eaux : un pointillé
    from contourpy import contour_generator
    lp = [l for l in contour_generator(z=gaussian_filter(LPE.astype("f4"), 2.0)).lines(0.5) if len(l) > 20]
    if MER_R is not None:                                          # le long de la côte, le bassin touche la mer : pas de partage des eaux
        pres = ndimage.binary_dilation(MER_R[::4, ::4], iterations=8); f_ = RE / (4 * RR); lp_ = []
        for l in lp:
            ok_ = ~pres[np.clip((l[:, 1] * f_).astype(int), 0, pres.shape[0] - 1), np.clip((l[:, 0] * f_).astype(int), 0, pres.shape[1] - 1)]
            b_ = np.flatnonzero(np.diff(np.r_[0, ok_.astype(int), 0])); lp_ += [l[a:b] for a, b in zip(b_[::2], b_[1::2]) if b - a > 20]
        lp = lp_; del pres
    lp = [leve(np.c_[XA + (l[:, 0] + 0.5) * RE, YB - (l[:, 1] + 0.5) * RE]) for l in lp]
    for c_, lw_, ls_, al_ in TRAIT_LPE: ax.add_collection(LineCollection(lp, colors=c_, linewidths=lw_, linestyles=[ls_], alpha=al_, capstyle="round", zorder=3.4))
if PARC_G is not None:                                             # la limite du parc, qui suit le relief
    lp = [leve(np.asarray(shapely.segmentize(r_, 50).coords)[:, :2]) for p_ in getattr(PARC_G, "geoms", [PARC_G]) for r_ in (p_.exterior, *p_.interiors)]
    for c_, lw_, ls_, al_ in TRAIT_PARC: ax.add_collection(LineCollection(lp, colors=c_, linewidths=lw_, linestyles=[ls_], alpha=al_, capstyle="round", joinstyle="round", zorder=3.3))
def hors_bassin(xy_): return BASSIN is not None and not BASSIN[int(np.clip((YB - xy_[:, 1].mean()) / RE, 0, HE - 1)), int(np.clip((xy_[:, 0].mean() - XA) / RE, 0, WE - 1))]
if rubans: ax.add_collection(LineCollection([leve(r_) for r_, _ in rubans], linewidths=[w_ for _, w_ in rubans], colors=[pale(rgb(COURS)) if hors_bassin(r_) else rgb(COURS) for r_, _ in rubans],
                                            capstyle="round", joinstyle="round", zorder=5))
dessine([p for p, s_, _ in glyphes if s_ == "blanc"], 7, facecolor="white", edgecolor="none")
for sorte, coul in (("village", "#7a756e"), ("ville", "#4d4741"), ("eau", TEXTE)):
    lot = [(p, h_) for p, s_, h_ in glyphes if s_ == sorte]
    for hw in sorted({h_ for _, h_ in lot}): dessine([p for p, h_ in lot if h_ == hw], 6, facecolor="none", edgecolor="white" if FR and sorte == "eau" else PAPIER, lw=hw, joinstyle="round")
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
        if m_ in ("parc", "lpe"):                                  # deux lignes : la limite du parc, la ligne de partage des eaux
            seg_ = [[(x0 + xo, yk + SH / 2), (x0 + xo + SW, yk + SH / 2)]]
            for c_, lw_, ls_, al_ in (TRAIT_PARC if m_ == "parc" else TRAIT_LPE): pg.add_collection(LineCollection(seg_, colors=[c_], linewidths=lw_, linestyles=[ls_], alpha=al_, capstyle="round", zorder=9.5))
            texte(x0 + xo + SW + SG, yk + SH / 2 - 0.85, s_, "regular", TT[2]); continue
        fond_ = rgb(COURS) if m_ == "cours" else COUL[m_]
        pg.add_patch(Rectangle((x0 + xo, yk), SW, SH, facecolor=fond_, edgecolor=GRIS, lw=0.3, zorder=9))
        if ARBRES and m_ in SORTES_ARB:                            # trois petits arbres dans la case
            r_, fx_, fy_ = arbre(m_, 1.6)[:3]; im_ = np.concatenate([np.clip(r_[..., :3], 0, 1), r_[..., 3:]], -1)   # un peu grossis, pour se lire
            for q_ in (0.22, 0.52, 0.80): fig.figimage(im_, xo=int((x0 + xo + q_ * SW) * PX - fx_), yo=int((yk + 0.35) * PX), zorder=9.6, origin="upper")
        elif m_ in MOTIF:
            ink, _, _, force = MOTIF[m_]; pas, r, long, _ = SEMIS[m_]
            motif(x0 + xo, yk, SW, SH, mm(pas), mm(r), mm(long), fond_ * (1 - force) + ink * force)
        texte(x0 + xo + SW + SG, yk + SH / 2 - 0.85, s_, "regular", TT[2])
km = max((k for k in (1, 2, 5, 10) if k * 1000 / MPM <= IW - 2 * PAD - 26), default=1); lg = km * 1000 / MPM; ey = IY + PAD + 0.2   # la plus longue qui laisse la place au 1 : …
bornes = (0, 0.5, 1, 1.5, 2) if km == 2 else tuple(k_ * km / 5 for k_ in range(6))
for q_, (a_, b_) in enumerate(zip(bornes[:-1], bornes[1:])):
    pg.add_patch(Rectangle((x0 + a_ / km * lg, ey), (b_ - a_) / km * lg, 1.0, facecolor=ENCRE if q_ % 2 == 0 else PAPIER, edgecolor=ENCRE, lw=0.35, zorder=9))
for v_ in (bornes if km != 2 else (0, 1, 2)): texte(x0 + v_ / km * lg, ey + 1.9, f"{v_:g}", "regular", TT[2], ha="center")
texte(x0 + lg + 1.6, ey + 0.05, "km", "regular", TT[2]); texte(IX + IW - PAD, ey + 0.05, f"1 : {round(ECHELLE / (841 / 594 if AGRANDI else 1), -3):,.0f}".replace(",", " "), "medium", TT[1] + 0.6, ha="right")
SOURCES = ("Relief : IGN, LiDAR HD · Réseau, noms, plans d'eau et bâtiments : IGN, BD TOPO® · Occupation du sol : IGN, CoSIA · Communes : geo.api.gouv.fr · "
           "Noms complétés : © les contributeurs d'OpenStreetMap (ODbL) · Eau venue de l'amont : modèle de la France à 100 m (IGN, RGE ALTI®) · Lambert-93")
if LF: SOURCES = ("Relief : IGN, LiDAR HD" + (", ombré avec Blender (Cycles)" if BL and os.path.exists(BL) and env("BLENDER", 1.0) > 0 else "") + " · Réseau, noms et plans d'eau : IGN, BD TOPO® · Occupation du sol : IGN, CoSIA ; prairies et cultures : registre parcellaire "
                            "graphique (ASP, IGN) · " + ("Limite du parc : PatriNat (OFB, MNHN) · " if ZONE == "lf" else "") + "Zones humides et noms complétés : © les contributeurs d'OpenStreetMap (ODbL) · "
                            "Communes : geo.api.gouv.fr · Eau venue de l'amont : modèle de la France à 100 m (IGN, RGE ALTI®) · Lambert-93")
if Z.get("fonds"): SOURCES = SOURCES.replace(" · Lambert-93", " · Fonds marins : EMODnet Bathymetry · Lambert-93")   # (data/<zone>/fonds_50m.npz s'il existe)
if PHOTO: SOURCES = SOURCES.replace("Occupation du sol : IGN, CoSIA ; prairies et cultures : registre parcellaire graphique (ASP, IGN) · ", "Image satellite : IGN, mosaïque SPOT 2025 ; teintes d'après la BD ORTHO® · ").replace("Zones humides et noms complétés", "Noms complétés")
para(MX0, MY0 - 4.2, SOURCES, mw_mm, "regular", 5.2, GRIS, 1.4)

# --- fichiers ----------------------------------------------------------------------------------------------------------------------
if os.environ.get("MEMOIRE"):                                      # les plus gros tableaux encore en mémoire au moment de dessiner
    print(", ".join(f"{k_} {v_.nbytes / 1e6:.0f} Mo" for k_, v_ in sorted(((k_, v_) for k_, v_ in globals().items() if isinstance(v_, np.ndarray)), key=lambda q: -q[1].nbytes)[:25]), flush=True)
for k_ in ("acc", "dr", "RIV", "BASSIN", "LPE", "dedans_p", "montre", "pris", "fade_o", "AMAX", "occupe", "trou", "CEL"): globals().pop(k_, None)   # l'eau est tracée :
import gc; gc.collect()                                            # sa grille n'est plus utile, et le dessin final (600 ppp : 140 millions de pixels) a besoin de place
fig.canvas.draw(); im = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig); nom = f"out/france/{Z['fichier']}{'_1001' if FR else ''}{'_arbres' if ARBRES else ''}{'_photo' if PHOTO else ''}_{'A1' if AGRANDI else FORMAT}"
for ext_, kw_ in ((".png", dict(dpi=(DPI_F, DPI_F))), (".pdf", dict(resolution=DPI_F, quality=94, subsampling=0, title=TXT[0].capitalize()))):
    im.save(nom + ".tmp" + ext_, **kw_); os.replace(nom + ".tmp" + ext_, nom + ext_)   # écrit à côté puis renommé : jamais de fichier tronqué
cote_px = round(75 * PX)
DETAILS = {"nm": {"erdre": (355800, 6691500), "loire_ouest": (338000, 6684000), "sevre": (360500, 6683500)}, "sevre": {"confluence": (356500, 6687300), "vertou": (362000, 6682500)},
           "erdre": {"suce": (359800, 6701500), "chapelle": (357500, 6695500), "nantes": (355800, 6690000)},
           "vernet": {"bourg": (735277, 6486028), "sainte_catherine": (737096, 6483568), "saint_germain": (742314, 6484539)},
           "dore": {"source": (747369, 6483367), "ambert": (757989, 6494674), "courpiere": (741854, 6517320), "allier": (736645, 6545655)},
           "lf": {"thiers": (742500, 6528600), "ambert": (757800, 6494700), "vernet": (735100, 6486200), "pierre_sur_haute": (764000, 6505500), "chaise_dieu": (754600, 6469400)},
           "bretagne": {"brest": (146600, 6836200), "rennes": (352100, 6789400), "morlaix": (197000, 6852600), "vannes": (268000, 6744400), "saint_brieuc": (274600, 6839300)},
           "finistere_sud": {"quimper": (170980, 6789987), "crozon": (144825, 6820312), "quimperle": (210960, 6772692), "penmarch": (148766, 6770047), "carhaix": (212905, 6817581)},
           "quimper": {"quimper": (170980, 6789987), "benodet": (169494, 6776510), "concarneau": (183483, 6775153), "briec": (179704, 6801032)}}.get(ZONE, {})
for nm_, (x, y) in DETAILS.items():
    y = y + float(decal(np.array([x]), np.array([y]))[0])        # vue en relief : là où le point s'affiche
    X = marge + int((x - XA) / MPM * PX); Yp = ph - bas - int((y - YA) / MPM * PX); im.crop((X - cote_px // 2, Yp - cote_px // 2, X + cote_px // 2, Yp + cote_px // 2)).save(f"{nom}_detail_{nm_}.jpg", quality=90)
X = marge + int((IX - MX0) * PX); im.crop((max(X - 40, 0), ph - bas - int((IO + IH) * PX) - 40, X + int(IW * PX) + 40, ph - bas - int(IO * PX) + 40)).save(f"{nom}_detail_encart.jpg", quality=90)
im.thumbnail((2400, 2400)); im.save(nom + "_apercu.jpg", quality=88)
print(f"ok {nom}.png {time.time() - t0:.0f} s", flush=True)
