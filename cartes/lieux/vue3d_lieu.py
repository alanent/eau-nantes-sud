"""Un village du Livradois-Forez en 3D, pleine page : la photo aérienne de l'IGN posée sur le relief LiDAR, avec ses arbres et ses
toits, ses ruisseaux et leurs noms.

    python cartes/lieux/vue3d_lieu.py [vernet]            ->  out/france/vernet_la_varenne_3d.png, .pdf, _apercu.jpg   (A2 paysage, 300 ppp)
    ESSAI=1 python cartes/lieux/vue3d_lieu.py [vernet]    ->  la même chose en petit (75 ppp), pour régler la vue

1. La caméra regarde le bourg de biais, de VUE_DIST mètres, penchée de VUE_PLONGEE degrés sous l'horizon. L'image remplit la
   feuille : le bourg au milieu, le paysage jusqu'à la brume au fond.
2. Cinq niveaux de détail emboîtés, choisis d'après ce que la caméra voit : plus c'est près, plus c'est fin.
       A  à moins de 2,7 km   photo à 20 cm   relief LiDAR de surface (arbres, toits) à 1 m
       B  à moins de 7 km     photo à 50 cm   relief de surface à 2 m
       C  à moins de 22 km    photo à 1,5 m   sol LiDAR à 10 m
       D  le cadre du parc    photo à 5 m     sol LiDAR à 25 m
       E  autour              photo à 30 m    relief national à 100 m
   La photo (BD ORTHO) et le relief de surface (LiDAR HD, MNS) sont téléchargés par dalles sur la Géoplateforme et gardés dans
   data/lf/dalles/ : changer de vue ne retélécharge que les dalles nouvelles. Seules les dalles que la caméra voit sont demandées.
3. Blender (cartes/lieux/vue3d_blender.py) rend le terrain, une image par dalle de photo, sous un soleil placé comme celui des prises de
   vue (les ombres de la photo et celles du relief tombent du même côté). Le rendu est gardé dans data/lf/vue3d/<lieu>/.
4. Ici : la distance de chaque pixel à la caméra (en suivant son rayon jusqu'au relief), la brume, puis l'eau mise en lumière.
   Les cours d'eau de la BD TOPO sont projetés avec la même caméra, posés sur ce qu'on voit (la cime des arbres quand le ruisseau
   coule sous bois) et dessinés là où rien ne les cache : un trait clair dans un halo, sur une ombre douce, donc lisible sur les
   prés clairs comme sur les bois sombres sans compter sur la couleur ; plein pour les cours d'eau permanents, en tirets pour les
   temporaires. Les plans d'eau (contours de la BD TOPO, classe « eau » de CoSIA au loin) sont lus au sol sous chaque pixel :
   une nappe claire, cachée par les arbres qui sont devant. Les noms le long de l'eau, les lieux-dits de la BD TOPO, le titre.
Variables : VUE_AZ (d'où regarde la caméra, degrés depuis le nord : 270 = de l'ouest), VUE_PLONGEE, VUE_DIST (m, de la caméra au
bourg), VUE_U et VUE_V (où tombe le bourg dans la page, 0 à 1 depuis le coin en haut à gauche), VUE_FOCALE (mm), VUE_EXAG (le sol
grossi, pas les arbres ni les toits),
SOLEIL_AZ, SOLEIL_H, SOLEIL_FORCE, CIEL3D, BLENDER (son chemin), FORMAT (A2, A1).
En A1, deux étapes, pour agrandir le rendu de Blender entre les deux (super-résolution) :
    FORMAT=A1 DPI=75 BRUT_SEUL=1 python cartes/lieux/vue3d_lieu.py   ->  out/france/super_resolution/<fichier>_A1_brut_2483x1754.png, à agrandir ×4
    FORMAT=A1 BRUT=<l'image agrandie> python cartes/lieux/vue3d_lieu.py   ->  out/france/<fichier>_3d_A1.png, .pdf (A1 paysage, 300 ppp)
Données : IGN (BD ORTHO®, LiDAR HD, BD TOPO®), Licence Ouverte Etalab 2.0.
"""
import hashlib, io, json, os, re, subprocess, sys, time, unicodedata, warnings
from concurrent.futures import ThreadPoolExecutor
import numpy as np, numba as nb, requests, shapely
from PIL import Image
from shapely.geometry import shape, box as sbox
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, maximum_filter, maximum_filter1d, median_filter
from pyproj import Transformer
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.patches import FancyArrow
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path
from matplotlib.textpath import TextPath, text_to_path

LIEUX = dict(vernet=dict(titre="LE VERNET-LA-VARENNE", fichier="vernet_la_varenne", x=735277, y=6486028, az=235.0, plongee=45.0, dist=6250.0, u=0.18, v=0.76,
                         ou="commune du Vernet-Chaméane, Puy-de-Dôme", fond="Au fond, Saint-Germain-l'Herm ; à droite, Sainte-Catherine.",
                         montre=("Sainte-Catherine", "Lozemond", "Saint-Germain-l'Herm")))       # montre : des lieux à nommer quoi qu'il arrive
L = LIEUX[(sys.argv[1:] or ["vernet"])[0]]
Image.MAX_IMAGE_PIXELS = None; t0 = time.time(); warnings.filterwarnings("ignore", "Mean of empty slice")
env = lambda k, d: type(d)(os.environ.get(k, d))
XA, YA, XB, YB = 709800, 6445600, 783800, 6549900                  # le cadre du parc : le relief à 5 m de telechargement/donnees_lf.py
LXA, LYA, LXB, LYB = 700000, 6385000, 880000, 6610000              # autour : le relief national à 100 m
OX, OY = L["x"], L["y"]                                            # l'origine de la scène : le bourg. x = X − OX, y = Y − OY (m), z = altitude × EXAG
DON = "data/lf"; VD = f"{DON}/vue3d/{L['fichier']}"; DAL = f"{DON}/dalles"; os.makedirs(VD, exist_ok=True)
FORMAT = os.environ.get("FORMAT", "A2"); FEUILLE = {"A2": (594.0, 420.0), "A1": (841.0, 594.0)}[FORMAT]   # paysage, mm ; l'A1 : la mise en page de l'A2, agrandie
ESSAI = env("ESSAI", 0) > 0; DPI_F = env("DPI", 75 if ESSAI else 300); PW, PH = 594.0, 420.0; DPI = DPI_F * FEUILLE[0] / PW   # DPI_F : sur la feuille ; DPI : sur la mise en page
W, H = round(FEUILLE[0] / 25.4 * DPI_F), round(FEUILLE[1] / 25.4 * DPI_F); PX = DPI / 25.4; PT = DPI / 72; W300 = round(PW / 25.4 * 300)   # W300 : le choix des niveaux, réglé sur l'A2
AZ, PLONGEE, FOCALE, DIST = env("VUE_AZ", L["az"]), env("VUE_PLONGEE", L["plongee"]), env("VUE_FOCALE", 35.0), env("VUE_DIST", L["dist"])
EXAG, U0, V0 = env("VUE_EXAG", 1.0), env("VUE_U", L.get("u", 0.5)), env("VUE_V", L.get("v", 0.6)); SOL_AZ, SOL_H = env("SOLEIL_AZ", 165.0), env("SOLEIL_H", 40.0)
BLENDER = os.environ.get("BLENDER", "/Volumes/Blender/Blender.app/Contents/MacOS/Blender")
P_ = "data/france/polices/avenir_"; police = lambda s, t=None: FontProperties(fname=f"{P_}{s}.ttf", size=t); rgb = lambda c: np.array(matplotlib.colors.to_rgb(c))
ENCRE, COURS, TEXTE = "#1c2733", "#1c58b5", "#0b3470"; BRUME = np.array([0.845, 0.885, 0.935]); EAU_CLAIRE = np.array([0.74, 0.90, 1.0]); NUIT = "#0a2440"
print(f"{L['titre']} · vue 3D {FORMAT} {W}×{H} px ({DPI_F:g} ppp) · caméra depuis {AZ:g}°, plongée {PLONGEE:g}°, à {DIST:g} m, focale {FOCALE:g} mm", flush=True)

# --- le relief de fond : le sol LiDAR du cadre à 25 m (D), le relief national à 100 m autour (E) -----------------------------------
m5 = np.load(f"{DON}/mnt_5m.npy", mmap_mode="r")                    # sol, 5 m, ligne 0 au nord
def moy(a, f): return a.reshape(a.shape[0] // f, f, a.shape[1] // f, f).mean((1, 3))
zD = np.empty((m5.shape[0] // 5, m5.shape[1] // 5), "f4")
for i in range(0, m5.shape[0], 2000): zD[i // 5:(i + 2000) // 5] = moy(np.asarray(m5[i:i + 2000]), 5)
ML = f"{DON}/vue3d/mnt_large_100m.npy"
if not os.path.exists(ML):                                          # telechargement/relief.py : grille de 100 m, coin nord-ouest (96 000, 7 128 000)
    mf = np.load("data/france/mnt_100m.npy", mmap_mode="r")
    np.save(ML, np.nan_to_num(np.asarray(mf[(7128000 - LYB) // 100:(7128000 - LYA) // 100, (LXA - 96000) // 100:(LXB - 96000) // 100]), nan=150.0).astype("f4")); del mf
def niveau(nom, z, R, X0, Y1, res, **k): return dict(nom=nom, z=np.ascontiguousarray(z, "f4"), R=float(R), x0=float(X0 - OX), y1=float(Y1 - OY), res=res,
                                                      bb=(X0, Y1 - z.shape[0] * R, X0 + z.shape[1] * R, Y1), **k)
NIV = [niveau("D, le cadre", zD * EXAG, 25, XA, YB, 5.0), niveau("E, le lointain", np.load(ML) * EXAG, 100, LXA, LYB, 30.0)]; del zD   # du plus fin au plus grossier
def hauteur(x, y):                                                  # z de la surface rendue : le niveau le plus fin qui couvre le point
    xa, ya = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); h = np.zeros(xa.shape); fait = np.zeros(xa.shape, bool)
    for n in NIV:
        z, R = n["z"], n["R"]; fj, fi = (xa - n["x0"]) / R - 0.5, (n["y1"] - ya) / R - 0.5
        k = ~fait if n is NIV[-1] else ~fait & (fj >= 0) & (fi >= 0) & (fj <= z.shape[1] - 1) & (fi <= z.shape[0] - 1)
        if k.any(): h[k] = map_coordinates(z, [np.clip(fi[k], 0, z.shape[0] - 1), np.clip(fj[k], 0, z.shape[1] - 1)], order=1); fait |= k
    return h.reshape(np.shape(x))

# --- 1. la caméra : le bourg tombe au point (U0, V0) de la page (0, 0 en haut à gauche) ------------------------------------------------
a_, p_ = np.radians(AZ), np.radians(PLONGEE); hor = np.array([np.sin(a_), np.cos(a_), 0.0])
FW = -np.cos(p_) * hor - np.array([0, 0, np.sin(p_)]); RT = np.cross(FW, [0, 0, 1.0]); RT /= np.linalg.norm(RT); UP = np.cross(RT, FW); S_ = FOCALE / 36.0
ZT = float(m5[(YB - OY) // 5, (OX - XA) // 5]); T = np.array([0.0, 0.0, ZT * EXAG])
r_ = FW + RT * ((U0 - 0.5) / S_) + UP * ((0.5 - V0) * H / W / S_); r_ /= np.linalg.norm(r_); C = T - DIST * r_   # le rayon du point (U0, V0) de la page passe par le bourg
CAM = [[RT[0], UP[0], -FW[0], C[0]], [RT[1], UP[1], -FW[1], C[1]], [RT[2], UP[2], -FW[2], C[2]], [0, 0, 0, 1]]
D1 = env("BRUME_FIN", 48000.0); DMAX = D1 * 1.02                    # la brume est complète à D1 : rien n'est rendu au-delà
def projette(Pt, C=C):                                              # même calcul que Blender : capteur ajusté sur la largeur
    d = Pt - C; dep = d @ FW; return W * (0.5 + (d @ RT) / dep * S_), H / 2 - W * (d @ UP) / dep * S_, np.linalg.norm(d, axis=-1)
def dans_la_vue(Pt, marge):                                         # dans l'image, ou à moins d'une marge (en parts de l'image) de son bord
    u, v, d = projette(Pt); return ((Pt - C) @ FW > 0) & (u > -marge * W) & (u < (1 + marge) * W) & (v > -marge * H) & (v < (1 + marge) * H) & (d < DMAX)

@nb.njit(cache=True, fastmath=True)
def sol(FL, ME, x, y):                                              # z de la surface (comme hauteur()) et le pas du niveau qui la donne
    n = ME.shape[0]
    for k in range(n):
        ny, nx, R = int(ME[k, 1]), int(ME[k, 2]), ME[k, 5]; fj = (x - ME[k, 3]) / R - 0.5; fi = (ME[k, 4] - y) / R - 0.5
        if k < n - 1 and (fj < 0.0 or fi < 0.0 or fj > nx - 1.0 or fi > ny - 1.0): continue
        fi = min(max(fi, 0.0), ny - 1.001); fj = min(max(fj, 0.0), nx - 1.001); i0 = int(fi); j0 = int(fj); di = fi - i0; dj = fj - j0; o = int(ME[k, 0]) + i0 * nx + j0
        return (FL[o] * (1 - di) + FL[o + nx] * di) * (1 - dj) + (FL[o + 1] * (1 - di) + FL[o + nx + 1] * di) * dj, R
    return 0.0, 1.0
@nb.njit(parallel=True, fastmath=True, cache=True)
def distances(FL, ME, zmax, C, FW, RT, UP, S, Wp, Hp, dmax):
    """Pour chaque pixel, la distance de la caméra à ce qu'on y voit (inf : rien avant la brume complète) et l'altitude de ce point."""
    out = np.full((Hp, Wp), np.inf, np.float32); alt = np.zeros((Hp, Wp), np.float32); n = ME.shape[0] - 1
    X0, Y1 = ME[n, 3], ME[n, 4]; X1 = X0 + ME[n, 2] * ME[n, 5]; Y0 = Y1 - ME[n, 1] * ME[n, 5]
    for v in nb.prange(Hp):
        for u in range(Wp):
            xn = ((u + 0.5) / Wp - 0.5) / S; yn = ((Hp / 2 - (v + 0.5)) / Wp) / S
            dx = FW[0] + RT[0] * xn + UP[0] * yn; dy = FW[1] + RT[1] * xn + UP[1] * yn; dz = FW[2] + RT[2] * xn + UP[2] * yn
            q = np.sqrt(dx * dx + dy * dy + dz * dz); dx /= q; dy /= q; dz /= q
            if dz > -1e-4: continue
            t = max(0.0, (zmax - C[2]) / dz); t1 = dmax                # du plus haut sommet jusqu'à la brume, sans sortir du lointain
            if abs(dx) > 1e-12: ta = (X0 - C[0]) / dx; tb = (X1 - C[0]) / dx; t = max(t, min(ta, tb)); t1 = min(t1, max(ta, tb))
            if abs(dy) > 1e-12: ta = (Y0 - C[1]) / dy; tb = (Y1 - C[1]) / dy; t = max(t, min(ta, tb)); t1 = min(t1, max(ta, tb))
            tp = t
            while t <= t1:
                z = C[2] + t * dz; h, R = sol(FL, ME, C[0] + t * dx, C[1] + t * dy)
                if z <= h:
                    a_ = tp; b_ = t
                    for _ in range(12):                             # entre le dernier pas au-dessus et le premier en dessous
                        m_ = 0.5 * (a_ + b_); hm, _r = sol(FL, ME, C[0] + m_ * dx, C[1] + m_ * dy)
                        if C[2] + m_ * dz <= hm: b_ = m_
                        else: a_ = m_
                    out[v, u] = b_; alt[v, u] = C[2] + b_ * dz; break
                tp = t; t += max(0.7 * R, 0.22 * (z - h))             # de grands pas loin du sol, petits tout près
    return out, alt
def tout_a_plat():                                                  # les niveaux bout à bout, pour numba
    ME = np.zeros((len(NIV), 6)); o = 0
    for k, n in enumerate(NIV): ME[k] = (o, *n["z"].shape, n["x0"], n["y1"], n["R"]); o += n["z"].size
    return np.concatenate([n["z"].ravel() for n in NIV]), ME, float(max(n["z"].max() for n in NIV))
def rayons(Wp, Hp):                                                 # la direction du rayon de chaque pixel
    xn = ((np.arange(Wp) + 0.5) / Wp - 0.5) / S_; yn = ((Hp / 2 - (np.arange(Hp) + 0.5)) / Wp) / S_
    r = FW + RT * xn[None, :, None] + UP * yn[:, None, None]; return r / np.linalg.norm(r, axis=-1, keepdims=True)

# --- 2. les niveaux de détail, d'après ce que la caméra voit sur le relief de fond -----------------------------------------------------
FL, ME, zmax = tout_a_plat(); Df, _ = distances(FL, ME, zmax, C, FW, RT, UP, S_, 351, 248, DMAX); hit = C + Df[..., None] * rayons(351, 248); vu_ = np.isfinite(Df)
hx, hy = hit[..., 0][vu_], hit[..., 1][vu_]; Df = Df[vu_]; D0 = float(Df.min()); ANG = 36.0 / FOCALE / W300   # l'angle d'un pixel de l'affiche à 300 ppp
print(f"caméra à {C[2] / EXAG - ZT:.0f} m au-dessus du bourg ; le terrain de {D0 / 1000:.1f} km à la brume ({D1 / 1000:.0f} km) ; un pixel de l'affiche couvre "
      f"{D0 * ANG * 100:.0f} cm au premier plan, {DIST * ANG * 100:.0f} cm au bourg · {time.time() - t0:.0f} s", flush=True)
def emprise(dlim):                                                  # le rectangle (Lambert-93, arrondi à 100 m) de ce qui se voit à moins de dlim
    k = Df < dlim; m = 0.06 * dlim + 100
    return (max(int(np.floor((OX + hx[k].min() - m) / 100)) * 100, XA + 200), max(int(np.floor((OY + hy[k].min() - m) / 100)) * 100, YA + 200),
            min(int(np.ceil((OX + hx[k].max() + m) / 100)) * 100, XB - 200), min(int(np.ceil((OY + hy[k].max() + m) / 100)) * 100, YB - 200))
S = requests.Session(); S.headers["User-Agent"] = "etude-hydrologie-opendata"; WMS = "https://data.geopf.fr/wms-r"; NPX, MARGE = 2000, 20
def getmap(layer, fmt, bb, w, h):                                   # une image de la Géoplateforme ; redemandée si elle arrive abîmée
    for k in range(8):
        try:
            r = S.get(WMS, params=dict(SERVICE="WMS", VERSION="1.3.0", REQUEST="GetMap", LAYERS=layer, STYLES="", CRS="EPSG:2154", BBOX=",".join(f"{v:.2f}" for v in bb),
                                       WIDTH=w, HEIGHT=h, FORMAT=fmt), timeout=300); r.raise_for_status()
            ct = r.headers.get("content-type", "")
            if "xml" in ct or "html" in ct or "json" in ct: raise RuntimeError(r.text[:200])
            if "bil" in fmt and len(r.content) != w * h * 4: raise RuntimeError(f"relief incomplet : {len(r.content)} octets sur {w * h * 4} ({ct})")
            if "jpeg" in fmt:                                       # une photo tronquée s'ouvre quand même : la décoder en entier
                im_ = Image.open(io.BytesIO(r.content)); im_.load()
                if im_.size != (w, h) or r.content[-2:] != b"\xff\xd9": raise RuntimeError("photo incomplète")
            return r.content
        except Exception as e: print(f"  nouvel essai {k + 1} : {type(e).__name__} {str(e)[:120]}", flush=True); time.sleep(15)
    sys.exit("la Géoplateforme ne répond pas")
def garde(f, octets):                                               # écrit d'un coup : pas de dalle à moitié écrite si on s'arrête
    os.makedirs(os.path.dirname(f), exist_ok=True); open(f + ".tmp", "wb").write(octets); os.replace(f + ".tmp", f)
def telecharge(quoi, taches):                                       # quatre dalles à la fois
    if not taches: return
    with ThreadPoolExecutor(4) as ex:
        for k, _ in enumerate(ex.map(lambda f: f(), taches)):
            if k % 10 == 9 or k == len(taches) - 1: print(f"  {quoi} : {k + 1}/{len(taches)} dalles · {time.time() - t0:.0f} s", flush=True)
def surface(bb, res):
    """Le relief de surface du LiDAR HD (MNS : le sol, les arbres, les toits) sur bb, au pas res : demandé deux fois plus fin, puis moyenné."""
    Tm = 1000 * res; I0, I1, J0, J1 = int(bb[1] // Tm), int(-(-bb[3] // Tm)), int(bb[0] // Tm), int(-(-bb[2] // Tm)); f_ = lambda I, J: f"{DAL}/surface_{res:g}m/{I}_{J}.npy"
    def une(I, J):
        a = np.frombuffer(getmap("IGNF_LIDAR-HD_MNS_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", (J * Tm, I * Tm, (J + 1) * Tm, (I + 1) * Tm), 2000, 2000), "<f4").reshape(2000, 2000)
        b = io.BytesIO(); np.save(b, np.nanmean(np.where(a < -1000, np.nan, a).reshape(1000, 2, 1000, 2), (1, 3)).astype("f4")); garde(f_(I, J), b.getvalue())
    telecharge(f"relief de surface à {res:g} m", [lambda I=I, J=J: une(I, J) for I in range(I0, I1) for J in range(J0, J1) if not os.path.exists(f_(I, J))])
    out = np.empty((round((bb[3] - bb[1]) / res), round((bb[2] - bb[0]) / res)), "f4")
    for I in range(I0, I1):
        for J in range(J0, J1):                                     # la dalle (I, J) : X de J·Tm à (J+1)·Tm, Y de I·Tm à (I+1)·Tm, ligne 0 au nord
            a = np.load(f_(I, J)); x0, x1, y0, y1 = max(J * Tm, bb[0]), min((J + 1) * Tm, bb[2]), max(I * Tm, bb[1]), min((I + 1) * Tm, bb[3])
            out[round((bb[3] - y1) / res):round((bb[3] - y0) / res), round((x0 - bb[0]) / res):round((x1 - bb[0]) / res)] = \
                a[round(((I + 1) * Tm - y1) / res):round(((I + 1) * Tm - y0) / res), round((x0 - J * Tm) / res):round((x1 - J * Tm) / res)]
    return out
def sol_nu(bb, res):                                                # le sol (LiDAR à 5 m) au pas res sur bb
    j0, i0 = (bb[0] - XA) // 5 - 2, (YB - bb[3]) // 5 - 2; c = np.asarray(m5[i0:(YB - bb[1]) // 5 + 2, j0:(bb[2] - XA) // 5 + 2])
    fi = 1.5 + (np.arange(round((bb[3] - bb[1]) / res)) + 0.5) * res / 5; fj = 1.5 + (np.arange(round((bb[2] - bb[0]) / res)) + 0.5) * res / 5
    return map_coordinates(c, np.meshgrid(fi, fj, indexing="ij"), order=1).astype("f4")
def batiments(bb):                                                  # les emprises des bâtiments de la BD TOPO sur bb (gardées dans data/lf/vue3d/<lieu>/)
    f = f"{VD}/batiments_{'_'.join(map(str, bb))}.json"
    if not os.path.exists(f):
        G, debut = [], 0
        while True:
            r = S.get("https://data.geopf.fr/wfs/ows", params=dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES="BDTOPO_V3:batiment", SRSNAME="EPSG:2154", BBOX=",".join(map(str, bb)) + ",EPSG:2154",
                                                                   OUTPUTFORMAT="application/json", COUNT=5000, STARTINDEX=debut), timeout=300); r.raise_for_status(); F_ = r.json()["features"]
            G += [shapely.to_wkt(shapely.force_2d(shape(q["geometry"])), rounding_precision=1) for q in F_ if q["geometry"]]; debut += 5000
            if len(F_) < 5000: break
        json.dump(G, open(f, "w")); print(f"  {len(G)} bâtiments de la BD TOPO · {time.time() - t0:.0f} s", flush=True)
    return shapely.from_wkt(json.load(open(f)))
PLANS = [shapely.force_2d(shape(f["geometry"])) for f in json.load(open(f"{DON}/surfaces_hydro.geojson"))["features"] if f["geometry"]]   # les plans d'eau de la BD TOPO
SURSOL = os.environ.get("SURSOL", "bois")                           # ce qui dépasse du sol : "non" (la photo sur le sol nu), "bois" (la végétation seule, adoucie), "tout" (avec les bâtiments)
def avec_sursol(bb, res, fondu=0.0):
    """Le sol grossi EXAG fois + ce qui dépasse du sol, à sa vraie hauteur. Une nappe ne sait pas faire un mur ni un tronc : la photo du bord du toit
    ou de la cime s'y étire de haut en bas. D'où le choix par défaut : les bâtiments restent à plat, peints par la photo, et la végétation est adoucie
    (ARBRES_FLOU, m) et un peu rabaissée (ARBRES_HAUTEUR). Les plans d'eau sont mis à plat : le laser s'y perd et la surface interpolée y fait des
    plis. fondu : le sursol s'efface vers le bord."""
    g0 = sol_nu(bb, res); g = g0; tr = from_origin(bb[0], bb[3], res, res); e = None
    E_ = [(q.buffer(-1.0), i + 1) for i, q in enumerate(q for q in PLANS if q.area > 150 and q.intersects(sbox(*bb)))]; E_ = [q for q in E_ if not q[0].is_empty]
    if E_:
        e = rasterize(E_, out_shape=g.shape, transform=tr, dtype="int32"); g = g0.copy()
        for i in np.unique(e[e > 0]): g[e == i] = np.median(g0[e == i])
    if SURSOL == "non": return g * EXAG
    s = surface(bb, res); s = median_filter(np.where(np.isfinite(s), s, g0) - g0, 3)                                  # sans les pointes isolées (fils, oiseaux)
    B_ = [(q, 1) for q in batiments(NIV_BATI) if q.intersects(sbox(*bb))] or [(sbox(0, 0, 1, 1), 0)]; b = rasterize(B_, out_shape=s.shape, transform=tr, dtype="uint8", all_touched=True)
    if SURSOL == "tout": b = gaussian_filter(maximum_filter(b, 3).astype("f4"), 0.6); s = gaussian_filter(s, 0.5 / res) * b + env("ARBRES_HAUTEUR", 0.9) * gaussian_filter(s, env("ARBRES_FLOU", 1.6) / res) * (1 - b)
    else:                                                               # sans les bâtiments (élargis de 2,5 m : les emprises et le laser ne tombent pas juste) ni ce qui fait moins de 2 m
        b = maximum_filter(b, 2 * int(np.ceil(2.5 / res)) + 1); s = np.where((b > 0) | (s < 2.0), 0, s); s = env("ARBRES_HAUTEUR", 0.7) * gaussian_filter(s, env("ARBRES_FLOU", 3.0) / res)
    if e is not None: s[e > 0] = 0
    if fondu:
        wy = np.minimum(np.arange(s.shape[0]) + 0.5, s.shape[0] - np.arange(s.shape[0]) - 0.5) * res / fondu; wx = np.minimum(np.arange(s.shape[1]) + 0.5, s.shape[1] - np.arange(s.shape[1]) - 0.5) * res / fondu
        s *= np.clip(np.minimum.outer(wy, wx), 0, 1).astype("f4")
    return g * EXAG + s
DA, DB, DC = env("NIVEAU_A", 0.40) / ANG, env("NIVEAU_B", 1.03) / ANG, env("NIVEAU_C", 3.3) / ANG    # la taille du pixel de l'affiche (m) où l'on passe au niveau suivant
A_SEUL = (Df < DA).mean() < 0.05                                   # vue de haut ou de loin : aucun pixel de l'affiche n'est assez fin pour la photo à 20 cm ;
bB, bC = emprise(DB), emprise(DC); NIV_BATI = bB                   # on la garde quand même sur le bourg, 1,2 km de côté
bA = (max((OX - 600) // 100 * 100, bB[0]), max((OY - 600) // 100 * 100, bB[1]), min(-(-(OX + 600) // 100) * 100, bB[2]), min(-(-(OY + 600) // 100) * 100, bB[3])) if A_SEUL else emprise(DA)
zC = moy(np.asarray(m5[(YB - bC[3]) // 5:(YB - bC[1]) // 5, (bC[0] - XA) // 5:(bC[2] - XA) // 5]), 2) * EXAG
NIV = [niveau("A, le bourg", avec_sursol(bA, 1.0), 1, bA[0], bA[3], 0.2), niveau("B, les environs", avec_sursol(bB, 2.0, 300.0), 2, bB[0], bB[3], 0.5),
       niveau("C, le pays", zC, 10, bC[0], bC[3], 1.5)] + NIV; del zC
for n in NIV[:3]: print(f"niveau {n['nom']} : {(n['bb'][2] - n['bb'][0]) / 1000:.1f} × {(n['bb'][3] - n['bb'][1]) / 1000:.1f} km, relief à {n['R']:g} m, photo à {n['res']:g} m", flush=True)

ORTHO = os.environ.get("ORTHO", "ORTHOIMAGERY.ORTHOPHOTOS.BDORTHO"); COUCHES = []; n_dalles = n_mpx = 0; taches = []
for k, n in enumerate(NIV):                                         # les dalles de photo que la caméra voit, niveau par niveau
    res = n["res"]; Tm = NPX * res; bb = n["bb"]; fin = NIV[k - 1] if k else None; f_ = lambda I, J, res=res: f"{DAL}/photo_{res:g}m/{I}_{J}.jpg"
    trou = [fin["bb"][0] + 1.5 * n["R"], fin["bb"][1] + 1.5 * n["R"], fin["bb"][2] - 1.5 * n["R"], fin["bb"][3] - 1.5 * n["R"]] if fin else None   # là, le niveau plus fin le remplace
    I0, I1, J0, J1 = int(bb[1] // Tm), int(-(-bb[3] // Tm)), int(bb[0] // Tm), int(-(-bb[2] // Tm)); images = {}
    for I in range(I0, I1):
        for J in range(J0, J1):
            x0, x1, y0, y1 = max(J * Tm, bb[0]), min((J + 1) * Tm, bb[2]), max(I * Tm, bb[1]), min((I + 1) * Tm, bb[3])
            if trou and x0 >= trou[0] and y0 >= trou[1] and x1 <= trou[2] and y1 <= trou[3]: continue
            gx, gy = np.meshgrid(np.linspace(x0, x1, 13) - OX, np.linspace(y0, y1, 13) - OY); gx, gy = gx.ravel(), gy.ravel()
            if not dans_la_vue(np.c_[gx, gy, hauteur(gx, gy)], 0.25).any(): continue
            images[f"{I1 - 1 - I},{J - J0}"] = os.path.abspath(f_(I, J))
            if not os.path.exists(f_(I, J)):
                taches.append(lambda I=I, J=J, Tm=Tm, res=res, f_=f_: garde(f_(I, J), getmap(ORTHO, "image/jpeg", (J * Tm - MARGE * res, I * Tm - MARGE * res, (J + 1) * Tm + MARGE * res, (I + 1) * Tm + MARGE * res), NPX + 2 * MARGE, NPX + 2 * MARGE)))
    mnt = os.path.abspath(f"{VD}/niveau_{n['nom'][0]}.npy"); np.save(mnt, n["z"]); n_dalles += len(images); n_mpx += len(images) * (NPX + 2 * MARGE) ** 2 / 1e6
    COUCHES.append(dict(nom=n["nom"], mnt=mnt, forme=list(n["z"].shape), empreinte=hashlib.sha1(np.ascontiguousarray(n["z"]).tobytes()).hexdigest()[:10], pas=n["R"], x0=n["x0"], y1=n["y1"], jupe=(3.0 * NIV[k + 1]["R"] + 10.0) if k < len(NIV) - 1 else 0,
                        trou=[trou[0] - OX, trou[1] - OY, trou[2] - OX, trou[3] - OY] if trou else None,
                        photos=dict(x0=J0 * Tm - OX, y1=I1 * Tm - OY, pas=Tm, marge=MARGE * res, images=images)))
print(f"{n_dalles} dalles de photo ({n_mpx:,.0f} millions de pixels), dont {len(taches)} à télécharger · {time.time() - t0:.0f} s".replace(",", " "), flush=True)
telecharge("photo aérienne", taches)

# --- 3. Blender : la vue ----------------------------------------------------------------------------------------------------------
PRM = dict(couches=COUCHES[::-1], exag=EXAG, focale=FOCALE, capteur=36.0, shift=[0.0, 0.0], camera=CAM, dmax=DMAX, pres=20.0, res=[W, H], passes=env("PASSES", 32 if ESSAI else 128),
           soleil=[SOL_AZ, SOL_H, env("SOLEIL_FORCE", 2.8)], soleil_flou=env("SOLEIL_FLOU", 2.0), couleur_soleil=[1.0, 0.97, 0.92], ciel=[0.72, 0.82, 1.0, env("CIEL3D", 0.65)],
           developpe=[env("PHOTO_SATURATION", 1.10), env("PHOTO_VALEUR", 1.22), env("PHOTO_GAMMA", 0.86)], flancs=[0.75, 0.25, env("FLANCS", 0.6)],
           rendu=os.environ.get("RENDU", "Standard"), allure=os.environ.get("ALLURE", "None"), exposition=env("EXPOSITION", 0.0))
cle = hashlib.sha1(json.dumps(PRM, sort_keys=True).encode()).hexdigest()[:10]; PRM.update(sortie_vue=os.path.abspath(f"{VD}/vue_{cle}.png"))
BRUT = os.environ.get("BRUT", "")                                  # deux étapes : le brut de Blender (BRUT_SEUL=1), agrandi ailleurs (super-résolution), puis habillé ici
if BRUT:
    b_ = Image.open(BRUT).convert("RGB"); print(f"brut repris de {os.path.basename(BRUT)} ({b_.width}×{b_.height}, mis à {W}×{H})", flush=True)
    vue = np.ones((H, W, 4), "f4"); vue[..., :3] = np.asarray(b_ if b_.size == (W, H) else b_.resize((W, H), Image.LANCZOS)).astype("f4") / 255; del b_
elif not os.path.exists(PRM["sortie_vue"]):
    json.dump(PRM, open(f"{VD}/parametres_{cle}.json", "w"))
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", "cartes/lieux/vue3d_blender.py", "--", f"{VD}/parametres_{cle}.json"], capture_output=True, text=True)
    print("\n".join(l for l in r.stdout.splitlines() if not l.startswith(("Fra:", "   ")) and "use_nodes" not in l and l.strip())[-1500:], flush=True)
    if r.returncode or not os.path.exists(PRM["sortie_vue"]): sys.exit(f"Blender s'est arrêté, code {r.returncode} :\n" + r.stderr[-1500:])
else: print(f"vue reprise de {VD} ({cle})", flush=True)
if not BRUT: vue = np.asarray(Image.open(PRM["sortie_vue"]).convert("RGBA")).astype("f4") / 255
if os.environ.get("BRUT_SEUL"):                                    # la première étape : le rendu de Blender seul, sans brume ni eau ni noms
    os.makedirs("out/france/super_resolution", exist_ok=True); sortie = f"out/france/super_resolution/{L['fichier']}_{FORMAT}_brut_{W}x{H}.png"
    Image.fromarray(np.round(255 * (vue[..., :3] * vue[..., 3:] + BRUME * (1 - vue[..., 3:]))).astype("u1")).save(sortie)
    W3, H3 = round(FEUILLE[0] / 25.4 * 300), round(FEUILLE[1] / 25.4 * 300)
    sys.exit(print(f"brut : {sortie} ; pour l'{FORMAT} à 300 ppp, {W3}×{H3} px (×{W3 / W:.2f}) : FORMAT={FORMAT} BRUT=<l'image agrandie> python cartes/lieux/vue3d_lieu.py"))

FL, ME, zmax = tout_a_plat(); D, ALT = distances(FL, ME, zmax, C, FW, RT, UP, S_, W, H, DMAX); del FL
ALT = ALT / EXAG; fin = np.isfinite(D)
if BRUT: vue[..., 3] = fin                                         # l'image agrandie n'a pas de transparence : le ciel, c'est là où aucun rayon ne touche le relief
print(f"distances calculées · terrain sur {100 * fin.mean():.0f} % de la page ; même silhouette que Blender pour {100 * float(((vue[..., 3] > 0.5) == fin).mean()):.2f} % des pixels · {time.time() - t0:.0f} s", flush=True)

# --- 4. la brume : elle s'épaissit avec la distance, davantage dans les vallées que sur les crêtes -------------------------------------
def brume(d, alt):
    b = np.clip((np.where(np.isfinite(d), d, D1) - D0) / (D1 - D0), 0, 1) ** env("BRUME_COURBE", 1.25)
    return 1 - (1 - b) ** (1.35 - 0.6 * np.clip((alt - 500) / 900, 0, 1))
al = vue[..., 3:4]; img = vue[..., :3] * al + BRUME * (1 - al); b_ = brume(D, ALT)[..., None]
img = img * (1 - b_) + BRUME * b_; del vue, al, b_

# --- 5. les cours d'eau de la BD TOPO, posés sur ce qu'on voit, là où rien ne les cache -------------------------------------------------
def propre(n):                                                     # comme dans zone.py : « la Combe/Ruisseau de la Combe » -> « la Combe »
    n = unicodedata.normalize("NFC", n).split("/")[0].strip(); n = re.sub(r"^(Fleuve|Rivière|Ruisseau|Torrent) (?=(la |le |les |l'))", "", n)
    return re.sub(r"^((?:la |le |les |l').+) (Canalisée?|Rivière)$", r"\1", n)
ECARTES = re.compile(r"^(Conduite|Aqueduc|Galerie)")               # des tuyaux, pas des cours d'eau
k = Df < 30000; ZE = sbox(max(OX + hx[k].min(), XA + 1), max(OY + hy[k].min(), YA + 1), min(OX + hx[k].max(), XB - 1), min(OY + hy[k].max(), YB - 1)); eb = [int(v) for v in ZE.bounds]
i0, j0 = (YB - eb[3]) // 10, (eb[0] - XA) // 10; acc = maximum_filter(np.load("data/france/zone_lf.npz")["acc"][i0:(YB - eb[1]) // 10 + 1, j0:(eb[2] - XA) // 10 + 1], 5)   # km² drainés (modèle à 10 m)
PRES = sbox(*NIV[1]["bb"]); TR = []
for f in json.load(open(f"{DON}/troncons_hydro.geojson"))["features"]:
    pr = f["properties"]; nom = propre(pr.get("cpx_toponyme_de_cours_d_eau") or "")
    if not f["geometry"] or ECARTES.match(nom) or pr.get("fosse") or pr.get("nature") in ("Conduit buse", "Retenue"): continue    # Retenue : l'axe tracé au travers d'un plan d'eau, déjà montré
    g = shapely.force_2d(shape(f["geometry"]))
    if not g.intersects(ZE): continue
    g = g.intersection(ZE)
    for l in getattr(g, "geoms", [g]):
        if l.geom_type != "LineString" or l.length < 1: continue
        pres = l.intersects(PRES); XY = np.asarray(shapely.segmentize(l, 5.0 if pres else 25.0).coords)
        a = float(np.percentile(acc[np.clip(((YB - XY[:, 1]) / 10).astype(int) - i0, 0, acc.shape[0] - 1), np.clip(((XY[:, 0] - XA) / 10).astype(int) - j0, 0, acc.shape[1] - 1)], 80))
        xy = XY - [OX, OY]; h = hauteur(xy[:, 0], xy[:, 1])
        if pres and len(h) > 8: h = np.maximum(h, gaussian_filter1d(maximum_filter1d(h, 9), 2.0))   # sous les arbres, le trait suit leur cime, sans dents de scie
        TR.append((nom, np.c_[xy, h + 1.5], a, pr.get("persistance") == "Intermittent", (pr.get("liens_vers_cours_d_eau") or "").split("/")[0]))
del acc
def voit(pu, pv, pd):                                               # le point tombe dans la page, et rien n'est devant lui
    return (pu >= 0) & (pu < W) & (pv >= 0) & (pv < H) & (pd <= D[np.clip(np.floor(pv).astype(int), 0, H - 1), np.clip(np.floor(pu).astype(int), 0, W - 1)] * 1.003 + 4.0)
def vers_page(P3):                                                  # des points de la scène : leur place dans la page, leur distance, leur brume, s'ils se voient
    u, v, d = projette(P3); ok = ((P3 - C) @ FW > 1.0); return u, v, d, brume(d, P3[:, 2] / EXAG), ok & voit(u, v, d)
P3 = np.concatenate([t[1] for t in TR]); cut = np.cumsum([0] + [len(t[1]) for t in TR]); uu, vv, dd, bb_, VU = vers_page(P3)
print(f"{len(TR)} tronçons, {len(P3):,} points ; {100 * VU.mean():.0f} % des points visibles · {time.time() - t0:.0f} s".replace(",", " "), flush=True)

def calque(dessine):                                                # un calque en niveaux de gris (0 à 1), de la taille de la page : ce que dessine() trace en blanc
    f = plt.figure(figsize=((W + 0.1) / DPI, (H + 0.1) / DPI), dpi=DPI, facecolor="black"); a = f.add_axes([0, 0, 1, 1]); a.set_xlim(0, W); a.set_ylim(H, 0); a.axis("off")
    dessine(a); f.canvas.draw(); m = np.asarray(f.canvas.buffer_rgba())[:H, :W, 0].astype("f4") / 255; plt.close(f); return m
def flou(m, mm): return gaussian_filter(m, max(mm * PX, 0.6))
def lumiere(img, m, coul): return 1 - (1 - img) * (1 - np.clip(m, 0, 1)[..., None] * coul)   # éclaire : le clair s'ajoute, sans jamais brûler
LUEUR, COEUR, NAPPE = np.array([0.36, 0.78, 1.0]), np.array([0.93, 0.985, 1.0]), np.array([0.46, 0.78, 1.0])   # le halo, le trait, les plans d'eau

# les plans d'eau : les contours de la BD TOPO et, plus loin, la classe « eau » de CoSIA. Un masque au sol, lu là où tombe chaque pixel :
# un arbre devant l'étang le cache, comme dans la vue
SURF = []
for f in json.load(open(f"{DON}/surfaces_hydro.geojson"))["features"]:
    if not f["geometry"]: continue
    g = shapely.force_2d(shape(f["geometry"]))
    if g.intersects(ZE) and g.area > 60: SURF.append((g, 255 if f["properties"].get("persistance") != "Intermittent" else 150, propre(f["properties"].get("cpx_toponyme_de_plan_d_eau") or "")))
def masque_sol(bb, res):
    return rasterize([(g, p) for g, p, _ in SURF if g.intersects(sbox(*bb))] or [(sbox(0, 0, 1, 1), 0)], out_shape=(round((bb[3] - bb[1]) / res), round((bb[2] - bb[0]) / res)),
                     transform=from_origin(bb[0], bb[3], res, res), dtype="uint8")
bA, bC = NIV[0]["bb"], NIV[2]["bb"]; M1, M2 = masque_sol(bA, 0.5), masque_sol(bC, 2.0)
MC = (gaussian_filter((np.asarray(np.load(f"{DON}/cosia_5m.npy", mmap_mode="r")[(YB - bC[3]) // 5:(YB - bC[1]) // 5, (bC[0] - XA) // 5:(bC[2] - XA) // 5]) == 5).astype("f4"), 0.6) * 255).astype("u1")
EAUS = np.zeros((H, W), "f4"); xn = ((np.arange(W) + 0.5) / W - 0.5) / S_
for r0 in range(0, H, 256):
    r1 = min(r0 + 256, H); yn = ((H / 2 - (np.arange(r0, r1) + 0.5)) / W) / S_; ray = FW + RT * xn[None, :, None] + UP * yn[:, None, None]; ray /= np.linalg.norm(ray, axis=-1, keepdims=True)
    d_ = D[r0:r1]; k = np.isfinite(d_) & (d_ < 26000); X = OX + C[0] + d_[k] * ray[..., 0][k]; Y = OY + C[1] + d_[k] * ray[..., 1][k]; m = np.zeros(X.shape, "f4")
    for M, bb, res in ((M2, bC, 2.0), (MC, bC, 5.0), (M1, bA, 0.5)):
        fi, fj = (bb[3] - Y) / res - 0.5, (X - bb[0]) / res - 0.5; q = (fi > 0) & (fj > 0) & (fi < M.shape[0] - 1) & (fj < M.shape[1] - 1)
        if q.any(): v_ = map_coordinates(M, [fi[q], fj[q]], order=1, output="f4") / 255; m[q] = v_ if res == 0.5 else np.maximum(m[q], v_)   # près du bourg, le contour fin seul
    EAUS[r0:r1][k] = m * (1 - brume(d_[k], ALT[r0:r1][k]))
del M1, M2, MC
print(f"{len(SURF)} plans d'eau ; {100 * float((EAUS > 0.5).mean()):.2f} % de la page · {time.time() - t0:.0f} s", flush=True)

def largeur(a): return 0.42 + 0.40 * (max(a, 0.05) / 0.05) ** 0.22                  # en points : 0,8 pour une source, 1,5 pour 5 km², 3,5 pour la Dore
def recul(d): return np.clip((DIST / d) ** 0.7, 0.32, 1.5)                          # plus fin au loin
def assez(a, d): return a >= (0 if d < 6000 else 0.5 if d < 14000 else 3 if d < 28000 else 25)   # au loin, seulement les plus gros
GR = 0.5 * PT; GW_, GH_ = int(W / GR) + 2, int(H / GR) + 2; occupe = np.zeros((GH_, GW_), bool); AMAX = np.zeros((GH_, GW_), "f4")   # une grille d'un demi-point : la place prise, l'eau dessous
def g_xy(x, y): return (np.asarray(x) / GR).astype(int), (np.asarray(y) / GR).astype(int)
PASP, TIRET, VIDE = 0.25 * PX, 2.2 * PX, 1.9 * PX                   # les traits sont redécoupés tous les quarts de millimètre de page ; les tirets des cours d'eau temporaires
SG, SL, SB, ST = [], [], [], []; vis_l = vis_t = 0.0; GARDE = np.zeros(len(TR), bool)   # segments, largeur (points), brume, 1 = trait plein ou tiret, 0 = entre deux tirets
def trait(u, v, d, b, w0, inter):                                   # une suite de points visibles -> des segments réguliers
    sl = np.r_[0, np.cumsum(np.hypot(np.diff(u), np.diff(v)))]
    if sl[-1] < PASP: return
    t = np.linspace(0, sl[-1], max(int(sl[-1] / PASP), 1) + 1); U, V, Dd, Bb = (np.interp(t, sl, q) for q in (u, v, d, b)); tm = 0.5 * (t[:-1] + t[1:])
    SG.append(np.stack([np.c_[U[:-1], V[:-1]], np.c_[U[1:], V[1:]]], 1)); SL.append(w0 * recul(0.5 * (Dd[:-1] + Dd[1:]))); SB.append(0.5 * (Bb[:-1] + Bb[1:]))
    ST.append(((tm % (TIRET + VIDE)) < TIRET).astype("f4") if inter else np.ones(len(tm), "f4"))
for k, (nom, p3, a, inter, _) in enumerate(TR):
    s, e = cut[k], cut[k + 1]; idx = np.nonzero(VU[s:e])[0]
    for run in (np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1) if idx.size else []):
        if run.size < 2 or not assez(a, float(dd[s + run].mean())): continue
        GARDE[k] = True; trait(uu[s + run], vv[s + run], dd[s + run], bb_[s + run], largeur(a) * (0.85 if inter else 1.0), inter)
        gx, gy = g_xy(uu[s + run], vv[s + run]); np.maximum.at(AMAX, (gy, gx), max(a, 0.01)); l_ = float(np.linalg.norm(np.diff(p3[run, :2], axis=0), axis=1).sum()); vis_l += l_; vis_t += l_ * inter
# la légende : un bout de trait plein, un bout de tirets, un bout d'étang, traités comme le reste
tx, ty = 14 * PX, 12 * PX; YL = ty + 34.8 * PX; XL = [tx, tx + 50 * PX, tx + 102 * PX]
for x_, inter in ((XL[0], False), (XL[1], True)): u_ = np.linspace(x_, x_ + 11 * PX, 12); trait(u_, np.full(12, YL), np.full(12, DIST), np.zeros(12), largeur(1.0), inter)
EAUS[int(YL - 1.3 * PX):int(YL + 1.3 * PX), int(XL[2]):int(XL[2] + 7 * PX)] = 1.0
SG, SL, SB, ST = np.concatenate(SG), np.concatenate(SL), np.concatenate(SB), np.concatenate(ST); LOIN = np.clip(SB / 0.45, 0, 1)   # dans la brume claire, pas de halo : un trait bleu franc
print(f"{vis_l / 1000:,.0f} km de cours d'eau visibles, dont {vis_t / 1000:,.0f} km temporaires · {time.time() - t0:.0f} s".replace(",", " "), flush=True)

# --- 6. les noms, posés lettre par lettre comme sur les cartes à plat (cartes/lieux/zone.py) : clairs sur la photo, sombres dans la brume ------
TEINTES = dict(eau=("#e4f5ff", None), eau_loin=(TEXTE, "#edf1f6"), lieu=("#ffffff", None), lieu_loin=("#2a3138", "#edf1f6"))   # la teinte et le liseré (None : une ombre douce)
DISQUES = {}
def disque(r):
    if r not in DISQUES: o_ = np.arange(-r, r + 1); DISQUES[r] = (o_[:, None] ** 2 + o_[None] ** 2) <= r * r
    return DISQUES[r]
def libre(gx, gy, r):
    d_ = disque(r)
    for x, y in zip(gx, gy):
        if x - r < 0 or y - r < 0 or x + r >= GW_ or y + r >= GH_ or (occupe[y - r:y + r + 1, x - r:x + r + 1] & d_).any(): return False
    return True
def marque(gx, gy, r):
    d_ = disque(r)
    for x, y in zip(gx, gy):
        if r <= x < GW_ - r and r <= y < GH_ - r: occupe[y - r:y + r + 1, x - r:x + r + 1] |= d_
def dessous(x, y, r_pt):                                            # le plus gros cours d'eau sous ces points
    r = int(np.ceil(r_pt / 0.5)); m = 0.0
    for gx, gy in zip(*g_xy(x, y)): m = max(m, float(AMAX[max(gy - r, 0):gy + r + 1, max(gx - r, 0):gx + r + 1].max(initial=0)))
    return m
for x0, y0, x1, y1 in ((0, 0, 0.60 * W, 0.155 * H), (W - 36 * PX, 0, W, 24 * PX), (0, H - 6 * PX, W, H)):      # le titre et la légende, le nord, les sources
    occupe[int(y0 / GR):int(y1 / GR) + 1, int(x0 / GR):int(x1 / GR) + 1] = True
CACHE_G = {}; glyphes = []; deja = {}
def glyphe(ch, st, t):
    if (ch, st, t) not in CACHE_G: CACHE_G[ch, st, t] = TextPath((0, 0), ch, size=t, prop=police(st, t))
    return CACHE_G[ch, st, t]
def avances(s, st, t, esp=0.0):                                     # où commence chaque lettre, sa largeur, la longueur du nom (points)
    fp = police(st, t); w = [text_to_path.get_text_width_height_descent(s[:k], fp, ismath=False)[0] if k else 0 for k in range(len(s) + 1)]
    pen = np.array(w[:-1]) + esp * t * np.arange(len(s)); adv = np.diff(w); return pen, adv, pen[-1] + adv[-1]
def pose(s, st, t, cx, cy, ang, adv, sorte, halo):                  # chaque lettre à sa place, tournée (l'angle se compte vers le haut de la page)
    for ch, x, y, a, av in zip(s, cx, cy, ang, adv):
        if ch == " ": continue
        g = glyphe(ch, st, t); v_ = (g.vertices - [av / 2, 0.33 * t]) * PT; c, si = np.cos(a), np.sin(a)
        glyphes.append((Path(np.c_[x + v_[:, 0] * c - v_[:, 1] * si, y - (v_[:, 0] * si + v_[:, 1] * c)], g.codes), sorte, halo))
def le_long(nom, st, t, esp, x, y, a, sorte, rep=110.0):            # un nom le long d'une suite de points visibles (pixels) ; répété tous les rep mm s'il y a la place
    pen, adv, Lg = avances(nom, st, t, esp); Lp = Lg * PT; pas_ = max(float(np.hypot(np.diff(x), np.diff(y)).mean()), 1e-3); sig = max(2.0, 0.8 * t * PT / pas_)
    xs_, ys_ = gaussian_filter1d(x, sig, mode="nearest"), gaussian_filter1d(y, sig, mode="nearest")
    dxa, dya = np.gradient(gaussian_filter1d(x, 1.8 * sig, mode="nearest")), np.gradient(gaussian_filter1d(y, 1.8 * sig, mode="nearest"))
    s = np.r_[0, np.cumsum(np.hypot(np.diff(xs_), np.diff(ys_)))]; S_l = s[-1]
    if S_l < Lp * 1.05: return 0
    debuts = np.arange(0, S_l - Lp, max(Lp / 8, 2 * pas_)); debuts = debuts[np.argsort(np.abs(debuts + Lp / 2 - S_l / 2))]
    places = []; nmax = 1 + int(S_l / (rep * PX)); r = int(np.ceil((0.5 * t + 0.4) / 0.5)); lw = largeur(a)
    for s0 in debuts:
        if len(places) >= nmax: break
        if any(abs(s0 - q) < rep * PX for q in places): continue
        k0, k1 = np.searchsorted(s, [s0, s0 + Lp]); k1 = min(k1, len(s) - 1)
        sc = s0 + (pen + adv / 2) * PT; cx, cy = np.interp(sc, s, xs_), np.interp(sc, s, ys_); sens = 0.0
        if cx[-1] < cx[0] - 0.3 * Lp: sc = s0 + Lp - (pen + adv / 2) * PT; cx, cy = np.interp(sc, s, xs_), np.interp(sc, s, ys_); sens = np.pi    # toujours lisible de gauche à droite
        ang = np.unwrap(np.arctan2(-np.interp(sc, s, dya), np.interp(sc, s, dxa)) + sens)
        if len(ang) > 1 and (np.abs(np.diff(ang)).max() > 0.42 or np.ptp(ang) > 1.3): continue                  # trop courbe
        if np.hypot(x[k0:k1 + 1] - xs_[k0:k1 + 1], y[k0:k1 + 1] - ys_[k0:k1 + 1]).max() > 0.6 * t * PT: continue  # des méandres
        if any(np.hypot(cx.mean() - a_, cy.mean() - b_) < 0.6 * rep * PX for a_, b_ in deja.get(nom, [])): continue
        for sg in (1, -1):                                          # au-dessus de l'eau, sinon au-dessous
            d_ = (lw / 2 + 1.6 + (0.45 if sg > 0 else 0.47) * t) * PT; px_, py_ = cx - sg * d_ * np.sin(ang), cy - sg * d_ * np.cos(ang); gx, gy = g_xy(px_, py_)
            if not libre(gx, gy, r) or dessous(px_, py_, 0.38 * t) > max(1.5 * a, 0.2): continue
            marque(gx, gy, r); pose(nom, st, t, px_, py_, ang, adv, sorte, 0.28 * t); places.append(s0); deja.setdefault(nom, []).append((cx.mean(), cy.mean())); break
    return len(places)
def a_plat(s, st, t, x, y, sorte, esp=0.0, halo=0.3, eau=None):     # un nom à l'horizontale, centré en (x, y) ; eau : le cours d'eau qu'il nomme (il n'en couvre pas de plus gros)
    pen, adv, Lg = avances(s, st, t, esp); cx = x + (pen + adv / 2 - Lg / 2) * PT; cy = np.full(len(s), float(y)); gx, gy = g_xy(cx, cy); r = int(np.ceil((0.5 * t + 0.5) / 0.5))
    if not libre(gx, gy, r) or (eau is not None and dessous(cx, cy, 0.38 * t) > max(1.5 * eau, 0.2)): return False
    marque(gx, gy, r); pose(s, st, t, cx, cy, np.zeros(len(s)), adv, sorte, halo * t); return True
def taille(t, d): return round(t * float(np.clip((DIST / d) ** 0.4, 0.8, 1.25)), 1)   # un peu plus petit au loin
def teinte(sorte, b): return sorte + ("_loin" if b > 0.42 else "")

# les lieux-dits de la BD TOPO d'abord (les bourgs, puis les hameaux), et les communes plus loin : ce sont les repères
k = Df < 11000; hb = [int(v) for v in (OX + hx[k].min(), OY + hy[k].min(), OX + hx[k].max(), OY + hy[k].max())]; fh = f"{VD}/lieux_dits_{'_'.join(map(str, hb))}.json"
if not os.path.exists(fh):
    r = S.get("https://data.geopf.fr/wfs/ows", params=dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES="BDTOPO_V3:zone_d_habitation", SRSNAME="EPSG:2154",
                                                           BBOX=",".join(map(str, hb)) + ",EPSG:2154", OUTPUTFORMAT="application/json", COUNT=5000), timeout=300); r.raise_for_status()
    json.dump([dict(nom=f["properties"].get("toponyme"), rang=int(f["properties"].get("importance") or 9), nature=f["properties"].get("nature"),
                    xy=list(shapely.force_2d(shape(f["geometry"])).representative_point().coords[0])) for f in r.json()["features"] if f["geometry"]], open(fh, "w"))
MONTRE = L.get("montre", ())
LIEUXD = [(q["rang"], unicodedata.normalize("NFC", q["nom"]), q["xy"]) for q in json.load(open(fh)) if q["nom"] and q["nature"] == "Lieu-dit habité" and not q["nom"].startswith("Commune d")]
to93 = Transformer.from_crs(4326, 2154, always_xy=True); pris = {n_.lower() for _, n_, _ in LIEUXD}
for c_ in json.load(open(f"{DON}/communes.json")):                  # les chefs-lieux au-delà de ce que couvre la requête ci-dessus
    x, y = to93.transform(*(c_.get("mairie") or c_["centre"])["coordinates"]); pop = c_.get("population") or 0
    if XA < x < XB and YA < y < YB and c_["nom"].lower() not in pris and not (hb[0] < x < hb[2] and hb[1] < y < hb[3]): LIEUXD.append((1 if pop >= 3000 else 2 if pop >= 400 or c_["nom"] in MONTRE else 9, unicodedata.normalize("NFC", c_["nom"]), [x, y]))
n_lieux = 0
if LIEUXD:
    xy = np.array([q[2] for q in LIEUXD]) - [OX, OY]; pu, pv, pd, pb, ok = vers_page(np.c_[xy, hauteur(xy[:, 0], xy[:, 1]) + 12.0])
    for i in sorted(np.nonzero(ok)[0], key=lambda i: (LIEUXD[i][1] not in MONTRE, LIEUXD[i][0], pd[i])):
        rang, nom, _ = LIEUXD[i]; d = float(pd[i])
        if nom not in MONTRE and (rang > (4 if d < 3500 else 3 if d < 7000 else 2) or (rang == 2 and d > 26000)): continue
        st, t, esp, s_ = ("medium", 7.2, 0.20, nom.upper()) if rang <= 2 else ("regular", 6.2, 0.05, nom) if rang == 3 else ("regular", 5.5, 0.04, nom); t = taille(t, d)
        for oy in (-1.5, 1.6, -2.6, 2.7):
            if a_plat(s_, st, t, pu[i], pv[i] + oy * t * PT, teinte("lieu", pb[i]), esp, 0.32): n_lieux += 1; break

RIVS = {}                                                           # les tronçons de chaque cours d'eau nommé, remis bout à bout
for k, (nom, p3, a, _, lien) in enumerate(TR):
    if nom and GARDE[k]: r_ = RIVS.setdefault((nom, lien), dict(a=0.0, l=[])); r_["a"] = max(r_["a"], a); r_["l"].append(shapely.LineString(p3))
n_noms = n_et = n_plat = 0
for (nom, _), r_ in sorted(RIVS.items(), key=lambda q: -q[1]["a"]):
    a = r_["a"]; g = shapely.line_merge(shapely.MultiLineString(r_["l"])); suites = []
    for l in getattr(g, "geoms", [g]):
        p3 = np.asarray(l.coords); pu, pv, pd, pb, ok = vers_page(p3); q = np.nonzero(ok)[0]
        suites += [(pu[b], pv[b], float(pd[b].mean()), float(pb[b].mean())) for b in np.split(q, np.nonzero(np.diff(q) > 1)[0] + 1) if b.size >= 8]
    suites.sort(key=lambda q: -np.hypot(np.diff(q[0]), np.diff(q[1])).sum())
    if not suites: continue
    n_ = 0; cl = 0 if a >= 100 else 1 if a >= 10 else 2 if a >= 1.5 else 3
    for st, t, esp in (("medium_italique", 9.6, 0.12), ("medium_italique", 8.4, 0.10), ("medium_italique", 7.4, 0.08), ("italique", 6.6, 0.06), ("italique", 6.0, 0.04))[cl:]:
        for x, y, d, b in suites[:4]: n_ += le_long(nom, st, taille(t, d), esp, x, y, a, teinte("eau", b))   # trop court ou trop sinueux pour son nom : on réessaie plus petit
        if n_: break
    if not n_:                                                      # le dernier recours : à l'horizontale, juste à côté de l'eau
        x, y, d, b = suites[0]; t = taille(6.0, d); Lg = avances(nom, "italique", t, 0.04)[2] * PT
        for f_ in (0.5, 0.3, 0.7):
            k = int(f_ * (len(x) - 1))
            for ox, oy in ((0.55, -0.9), (0.55, 0.9), (-0.55, -0.9), (-0.55, 0.9), (0.0, -1.2), (0.0, 1.2)):
                if not n_ and a_plat(nom, "italique", t, x[k] + ox * (Lg + 1.5 * t * PT), y[k] + oy * t * PT, teinte("eau", b), 0.04, 0.28, a): n_ = 1; n_plat += 1
    n_noms += n_ > 0; n_et += n_
for g, _, nom in sorted(SURF, key=lambda q: -q[0].area):            # les plans d'eau qui ont un nom
    if not nom: continue
    c_ = g.representative_point(); pu, pv, pd, pb, ok = vers_page(np.array([[c_.x - OX, c_.y - OY, float(hauteur(c_.x - OX, c_.y - OY)) + 2.0]]))
    if ok[0]: t = taille(6.6, pd[0]); n_et += any(a_plat(nom, "italique", t, pu[0], pv[0] + oy * t * PT, teinte("eau", pb[0]), 0.06, 0.28) for oy in (0, -1.4, 1.4))
print(f"{n_noms} cours d'eau nommés sur {len(RIVS)} visibles ({n_et} étiquettes, dont {n_plat} à l'horizontale), {n_lieux} lieux-dits · {time.time() - t0:.0f} s", flush=True)

# --- 7. la lumière : une ombre douce sous l'eau et sous les noms, puis le halo, puis les traits ; le titre, le nord, les sources ------------
BLANC, OMBRE = "#ffffff", (*rgb("#10161c"), 0.55); ROSE = ["le nord", "le nord-nord-est", "le nord-est", "l'est-nord-est", "l'est", "l'est-sud-est", "le sud-est", "le sud-sud-est", "le sud",
    "le sud-sud-ouest", "le sud-ouest", "l'ouest-sud-ouest", "l'ouest", "l'ouest-nord-ouest", "le nord-ouest", "le nord-nord-ouest"]
de = ROSE[int(round(AZ / 22.5)) % 16]; de = "de l'" + de[2:] if de.startswith("l'") else "du " + de[3:]
km_ = f"{vis_l / 1000:,.0f}".replace(",", " "); haut_ = f"{round((C[2] / EXAG - ZT) / 50) * 50:,.0f}".replace(",", " ")
c0 = np.array([T + [0, 0, 100.0], T + [0, 800.0, 100.0]]); nu, nv, _ = projette(c0); ang = np.arctan2(nv[1] - nv[0], nu[1] - nu[0]); ox, oy = W - 20 * PX, 13 * PX
def ecrits(a_, masque=False):                                       # le titre, la légende, le nord, les sources ; masque : en blanc épais, pour leur ombre
    def ligne(x, y, s, st, t, coul=BLANC, **k):
        a_.text(x, y, s, fontproperties=police(st), fontsize=t, color="w" if masque else coul, zorder=8, path_effects=[pe.withStroke(linewidth=0.14 * t + 1.0, foreground="w" if masque else OMBRE)], **k)
    ligne(tx, ty, L["titre"], "demi", 38, va="top")
    ligne(tx, ty + 17.0 * PX, f"Le bourg ({L['ou']}) vu {de}, de {haut_} m au-dessus de ses toits. {L['fond']}", "medium", 11.5, va="top")
    ligne(tx, ty + 24.4 * PX, "La photo aérienne de l'IGN (un pixel pour 20 cm au premier plan) posée sur le relief mesuré au laser" + dict(non="", bois=", avec le volume des bois", tout=", avec ses arbres et ses maisons")[SURSOL] + ""
          + (f" ; le sol est grossi {EXAG:g} fois." if EXAG != 1 else ", sans rien grossir."), "medium", 8.5, "#eef2f5", va="top")
    ligne(tx, ty + 28.5 * PX, f"L'eau de la BD TOPO que l'on voit d'ici est mise en lumière : {km_} km de cours d'eau, dont {n_noms} portent leur nom, plus épais quand ils drainent plus de terrain.", "medium", 8.5, "#eef2f5", va="top")
    for x_, s_ in ((XL[0] + 13 * PX, "cours d'eau permanent"), (XL[1] + 13 * PX, "cours d'eau temporaire"), (XL[2] + 9 * PX, "plan d'eau")): ligne(x_, YL, s_, "medium", 8.5, "#eef2f5", va="center")
    a_.add_patch(FancyArrow(ox - 6 * PX * np.cos(ang), oy - 6 * PX * np.sin(ang), 12 * PX * np.cos(ang), 12 * PX * np.sin(ang), width=0.7 * PX, head_width=3.0 * PX, head_length=3.4 * PX,
                            length_includes_head=True, fc="w" if masque else BLANC, ec="w" if masque else OMBRE, lw=2.0 if masque else 0.6, zorder=8))
    ligne(ox + 9.5 * PX * np.cos(ang), oy + 9.5 * PX * np.sin(ang), "N", "demi", 12, ha="center", va="center")
    ligne(tx, H - 2.6 * PX, "Photo aérienne : IGN, BD ORTHO® · Relief, arbres et toits : IGN, LiDAR HD · Cours d'eau, plans d'eau et lieux-dits : IGN, BD TOPO® ; occupation du sol CoSIA · Communes : geo.api.gouv.fr · "
          "Rendu 3D : Blender (Cycles)", "regular", 6.5, "#f4f6f8", va="bottom")
clairs = [(p, h_) for p, s_, h_ in glyphes if TEINTES[s_][1] is None]
def ombres(a_):                                                     # ce qui porte une ombre : les noms clairs, le titre
    for hw in sorted({h_ for _, h_ in clairs}): a_.add_collection(PathCollection([p for p, h_ in clairs if h_ == hw], facecolors="w", edgecolors="w", linewidths=1.1 * hw, joinstyle="round"))
    ecrits(a_, True)
PRES_ = (1 - LOIN)[:, None]; blanc_ = lambda al: np.c_[np.ones((len(SG), 3)), al]
img *= 1 - 0.60 * np.clip(flou(calque(ombres), 0.32), 0, 1)[..., None]                                             # l'ombre des noms
img *= 1 - 0.36 * flou(calque(lambda a_: a_.add_collection(LineCollection(SG, colors=blanc_(PRES_[:, 0] * (0.12 + 0.88 * ST)), linewidths=SL + 1.8, capstyle="round"))), 0.42)[..., None]   # celle de l'eau
e_ = flou(EAUS, 0.07); img = img * (1 - 0.5 * e_[..., None]) + NAPPE * 0.5 * e_[..., None]                          # les plans d'eau : une nappe claire, son liseré, sa lueur
img = lumiere(img, 0.85 * 4 * e_ * (1 - e_), COEUR); img = lumiere(img, 0.6 * flou(EAUS, 1.1) * (1 - e_), LUEUR); del e_
lu = calque(lambda a_: a_.add_collection(LineCollection(SG, colors=blanc_(PRES_[:, 0] * (0.10 + 0.90 * ST)), linewidths=1.6 * SL + 0.9, capstyle="round")))
img = lumiere(img, env("HALO", 0.80) * flou(lu, 0.28) + 0.5 * env("HALO", 0.80) * flou(lu, 1.2), LUEUR); del lu                                     # le halo des cours d'eau : serré, puis large

fig = plt.figure(figsize=((W + 0.1) / DPI, (H + 0.1) / DPI), dpi=DPI); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
ax.imshow(np.clip(img, 0, 1), extent=(0, W, H, 0), interpolation="none", zorder=0); del img
kk = ST > 0.5; f_ = (0.8 * SB[kk])[:, None]; l_ = LOIN[kk][:, None]                                                 # les traits : pleins, ou en tirets pour les temporaires
ax.add_collection(LineCollection(SG[kk], colors=(COEUR * (1 - l_) + rgb(COURS) * l_) * (1 - f_) + BRUME * f_, linewidths=SL[kk], capstyle="round", joinstyle="round", zorder=3))
for sorte, (coul, bord) in TEINTES.items():                         # les noms : un liseré clair dans la brume, rien de plus sur la photo (l'ombre est déjà posée)
    lot = [(p, h_) for p, s_, h_ in glyphes if s_ == sorte]
    for hw in sorted({h_ for _, h_ in lot} if bord else ()): ax.add_collection(PathCollection([p for p, h_ in lot if h_ == hw], facecolors="none", edgecolors=(*rgb(bord), 0.9), linewidths=hw, joinstyle="round", zorder=6))
    if lot: ax.add_collection(PathCollection([p for p, _ in lot], facecolors=coul, edgecolors="none", zorder=7))
ecrits(ax)

nom = f"out/france/{L['fichier']}_3d" + ("" if FORMAT == "A2" else f"_{FORMAT}") + ("_essai" if ESSAI else "") + os.environ.get("SUFFIXE", ""); os.makedirs("out/france", exist_ok=True)
fig.canvas.draw(); im = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)
im.save(nom + ".png", dpi=(DPI_F, DPI_F))
if not ESSAI:
    im.save(nom + ".pdf", resolution=DPI_F, quality=94, subsampling=0, title=L["titre"].title() + " en 3D")
    pu, pv, _ = projette(T[None]); s_ = round(70 * PX); im.crop((int(pu[0]) - s_, int(pv[0]) - s_ * 2 // 3, int(pu[0]) + s_, int(pv[0]) + s_ * 2 // 3)).save(f"{nom}_detail_bourg.jpg", quality=92)
im.thumbnail((2400, 2400)); im.save(nom + "_apercu.jpg", quality=88)
print(f"ok {nom}.png · {time.time() - t0:.0f} s", flush=True)
