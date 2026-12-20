"""Le Livradois-Forez en 3D, pleine page : le relief vu de biais depuis l'ouest, habillé comme la carte à plat, ses cours d'eau et leurs noms.

    ZONE=lf FOND=data/lf/vue3d/fond_carte.png python cartes/lieux/zone.py     (une fois : le fond de la carte, à plat)
    python cartes/lieux/vue3d_lf.py          ->  out/france/livradois_forez_3d.png, .pdf, _apercu.jpg   (A2 paysage, 300 ppp)
    ESSAI=1 python cartes/lieux/vue3d_lf.py  ->  la même chose en petit (75 ppp), pour régler la vue
    CADRE=dore ...                     ->  out/france/dore_3d* : le bassin de la Dore (d'abord ZONE=dore_cadre FOND=data/lf/vue3d/fond_carte_dore.png python cartes/lieux/zone.py)
    TEXTURE=photo ...                  ->  *_satellite* : l'image satellite de l'IGN (SPOT 2025, data/lf/ortho_5m.jpg) à la place du fond de la carte
    En A1, deux étapes, pour agrandir le rendu de Blender entre les deux (super-résolution) :
    FORMAT=A1 DPI=75 BRUT_SEUL=1 python cartes/lieux/vue3d_lf.py   ->  out/france/super_resolution/<nom>_A1_brut_2483x1754.png, à agrandir ×4
    FORMAT=A1 BRUT=<l'image agrandie> python cartes/lieux/vue3d_lf.py   ->  out/france/<nom>_A1.png, .pdf (A1 paysage, 300 ppp : la mise en page de l'A2, agrandie)

1. Les textures : sur le cadre du parc, le fond de la carte du Livradois-Forez (cartes/lieux/zone.py : occupation du sol CoSIA et RPG,
   semis des bois, le dehors du parc pâli), sans son relief ; autour, l'occupation du sol à 100 m (telechargement/occupation.py) dans
   les mêmes teintes.
2. La caméra : en perspective, depuis l'ouest, penchée de VUE_PLONGEE degrés sous l'horizon ; placée pour que le parc tienne dans
   la largeur de la page, son bord proche en bas. L'image remplit la feuille : au premier plan la plaine de l'Allier, au fond la
   plaine de la Loire et les monts du Lyonnais, qui se perdent dans la brume.
3. Blender (cartes/lieux/vue3d_blender.py) rend le terrain : relief LiDAR à 20 m dans le cadre du parc, relief national à 100 m autour,
   grossi EXAG fois, sous un soleil bas. Le rendu est gardé dans data/lf/vue3d/ (un nom par réglage).
4. Ici : la distance de chaque pixel à la caméra (en suivant son rayon jusqu'au relief), la brume qui s'épaissit avec elle (plus
   dans les vallées que sur les crêtes), puis les cours d'eau de la BD TOPO, projetés avec la même caméra et dessinés seulement
   là où on les voit (pas derrière une crête) : les bleus et les épaisseurs de la carte à plat, plus fins au loin. Leurs noms
   écrits le long de l'eau, lettre par lettre, les plus grands cours d'eau d'abord, autant qu'il en tient sans chevauchement.
   La limite du parc, les villes, le sommet, le titre et les sources.
Variables : CADRE (parc, dore), TEXTURE (carte, photo), FORMAT (A2, A1), BRUT_SEUL, BRUT, PALE_PHOTO (0,35), VUE_AZ (d'où regarde la caméra, degrés depuis le nord : 270 = de l'ouest), VUE_PLONGEE, VUE_FOCALE (mm), VUE_EXAG,
SOLEIL_AZ, SOLEIL_H, EAU_MIN (km² drainés pour dessiner un cours d'eau, 1), NOM_MIN (pour le nommer, 5), BLENDER (son chemin).
"""
import glob, hashlib, json, os, re, subprocess, sys, time, unicodedata
import numpy as np, numba as nb, shapely
from PIL import Image
from shapely.geometry import shape, box as sbox
from shapely.ops import unary_union
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, maximum_filter
from scipy.optimize import least_squares
from pyproj import Transformer
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.patches import Polygon as MPoly, FancyArrow
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path
from matplotlib.textpath import TextPath, text_to_path

Image.MAX_IMAGE_PIXELS = None; t0 = time.time()
env = lambda k, d: type(d)(os.environ.get(k, d))
XA, YA, XB, YB = 709800, 6445600, 783800, 6549900; W0, H0 = XB - XA, YB - YA      # le cadre du parc (telechargement/donnees_lf.py)
LXA, LYA, LXB, LYB = 700000, 6385000, 880000, 6610000                             # le lointain
DON = "data/lf"; VD = f"{DON}/vue3d"; os.makedirs(VD, exist_ok=True)
FORMAT = os.environ.get("FORMAT", "A2"); FEUILLE = {"A2": (594.0, 420.0), "A1": (841.0, 594.0)}[FORMAT]   # paysage, mm ; l'A1 : la mise en page de l'A2, agrandie
ESSAI = env("ESSAI", 0) > 0; DPI_F = env("DPI", 75 if ESSAI else 300); PW, PH = 594.0, 420.0; DPI = DPI_F * FEUILLE[0] / PW   # DPI_F : sur la feuille ; DPI : sur la mise en page
W, H = round(FEUILLE[0] / 25.4 * DPI_F), round(FEUILLE[1] / 25.4 * DPI_F); PX = DPI / 25.4; PT = DPI / 72       # pixels par mm, par point
QUOI, TEXTURE = os.environ.get("CADRE", "parc"), os.environ.get("TEXTURE", "carte")   # le parc ou le bassin de la Dore ; le fond de la carte ou l'image satellite
AZ, PLONGEE, FOCALE, EXAG = env("VUE_AZ", 270.0), env("VUE_PLONGEE", 34.0), env("VUE_FOCALE", 35.0), env("VUE_EXAG", 3.0)
SOL_AZ, SOL_H = env("SOLEIL_AZ", 200.0), env("SOLEIL_H", 26.0); Z0 = 200.0; F, PAS = 4, 5; R = PAS * F; RL = 100
BLENDER = os.environ.get("BLENDER", "/Volumes/Blender/Blender.app/Contents/MacOS/Blender")
P_ = "data/france/polices/avenir_"; police = lambda s, t=None: FontProperties(fname=f"{P_}{s}.ttf", size=t); rgb = lambda c: np.array(matplotlib.colors.to_rgb(c))
PAPIER, ENCRE, COURS, CLAIR, TEXTE = "#f6f3ec", "#1c2733", "#1c58b5", "#4f83cf", "#0b3470"; BRUME = np.array([0.845, 0.885, 0.935]); PALE = 0.42   # les teintes de cartes/lieux/zone.py
print(f"vue 3D {QUOI}, {TEXTURE}, {FORMAT} {W}×{H} px ({DPI_F:g} ppp) · caméra depuis {AZ:g}°, plongée {PLONGEE:g}°, focale {FOCALE:g} mm, relief ×{EXAG:g}", flush=True)

# --- le relief : LiDAR à 20 m dans le cadre (le maillage de Blender), relief national à 100 m autour ; le parc -----------------------
m = np.load(f"{DON}/mnt_5m.npy", mmap_mode="r"); z20 = np.empty((m.shape[0] // F, m.shape[1] // F), np.float32)
for i in range(0, m.shape[0], 400 * F): z20[i // F:(i + 400 * F) // F] = np.asarray(m[i:i + 400 * F]).reshape(-1, F, m.shape[1] // F, F).mean((1, 3))
del m; ny, nx = z20.shape; zz = (z20 - Z0) * EXAG; del z20
ML = f"{VD}/mnt_large_100m.npy"; X0L, Y0L, X1L, Y1L = LXA - XA, LYA - YA, LXB - XA, LYB - YA
if not os.path.exists(ML):                                          # telechargement/relief.py : grille de 100 m, coin nord-ouest (96 000, 7 128 000)
    mf = np.load("data/france/mnt_100m.npy", mmap_mode="r")
    np.save(ML, np.nan_to_num(np.asarray(mf[(7128000 - LYB) // RL:(7128000 - LYA) // RL, (LXA - 96000) // RL:(LXB - 96000) // RL]), nan=150.0).astype("f4")); del mf
zl = (np.load(ML) - Z0) * EXAG; nyl, nxl = zl.shape
def hauteur(x, y):                                                  # z du terrain rendu : le maillage du cadre, sinon celui du lointain
    xa, ya = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    h = map_coordinates(zl, [np.clip((Y1L - ya) / RL - 0.5, 0, nyl - 1), np.clip((xa - X0L) / RL - 0.5, 0, nxl - 1)], order=1)
    d = (xa >= R / 2) & (xa <= W0 - R / 2) & (ya >= R / 2) & (ya <= H0 - R / 2)
    if d.any(): h[d] = map_coordinates(zz, [(H0 - ya[d]) / R - 0.5, xa[d] / R - 0.5], order=1)
    return h.reshape(np.shape(x))
PARC = unary_union([shapely.force_2d(shape(f["geometry"])) for f in json.load(open(f"{DON}/parc.geojson"))["features"]])
@nb.njit(cache=True)
def vers_cible(d1, w, di, dj, cible):                             # 1 pour chaque cellule dont l'eau passe par la cellule cible (comme cartes/lieux/zone.py)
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
if QUOI == "dore":                                                  # le bassin de la Dore, d'après l'eau du parc (cartes/lieux/zone.py, modèle à 10 m), jusqu'à l'Allier
    BD = f"{VD}/bassin_dore.geojson"
    if not os.path.exists(BD):
        from rasterio.features import shapes
        z_ = np.load("data/france/zone_lf.npz"); acc_, dr_, nm_, off_, cel_ = z_["acc"], z_["dr"], list(z_["noms"]), z_["off"], z_["cel"]
        k = max((k for k, n in enumerate(nm_) if n == "la Dore"), key=lambda k: acc_.flat[cel_[off_[k + 1] - 1]])
        b_ = (vers_cible(dr_.ravel(), acc_.shape[1], np.array([-1, -1, 0, 1, 1, 1, 0, -1]), np.array([0, 1, 1, 1, 0, -1, -1, -1]), int(cel_[off_[k + 1] - 1])).reshape(acc_.shape) == 1)
        g_ = max((shape(g) for g, v in shapes(b_.astype("u1"), mask=b_, transform=from_origin(XA, YB, 10, 10)) if v == 1), key=lambda g: g.area)
        json.dump(shapely.geometry.mapping(shapely.Polygon(g_.exterior).simplify(20)), open(BD, "w")); del z_, acc_, dr_, b_
    CIBLE = shape(json.load(open(BD)))
else: CIBLE = PARC

# --- 1. les textures : le fond de la carte à plat sur le cadre ; autour, l'occupation du sol à 100 m dans les mêmes teintes, pâlie ---
TEX, TEXL = f"{VD}/fond_carte" + ("_dore" if QUOI == "dore" else "") + ".png", f"{VD}/fond_large.jpg"
if TEXTURE == "carte" and not os.path.exists(TEX): sys.exit(f"d'abord le fond de la carte :  ZONE={'dore_cadre' if QUOI == 'dore' else 'lf'} FOND={TEX} python cartes/lieux/zone.py")
if not os.path.exists(TEXL):                                        # telechargement/occupation.py : une couche par milieu, coin nord-ouest (96 000, 7 158 000)
    o = np.load("data/france/occsol_100m.npz"); i0, j0, n_, m_ = (7158000 - LYB) // 100, (LXA - 96000) // 100, (LYB - LYA) // 100, (LXB - LXA) // 100
    c = np.zeros((n_, m_, 3), "f4"); tot = np.zeros((n_, m_, 1), "f4")
    for k, t in dict(cultures="#f5efd3", prairies="#d6e3b0", landes="#e0d6a6", arbres="#a3c290", bati="#b9b1a7", nu="#e2ddd1", neige="#ffffff", eau="#aac9e6", humide="#cfe3da").items():
        f = gaussian_filter(o[k][i0:i0 + n_, j0:j0 + m_].astype("f4") / 255, 0.7)[..., None]; c += f * rgb(t); tot += f
    c = np.where(tot > 0.05, c / np.maximum(tot, 0.05), rgb(PAPIER)); c = c * (1 - PALE) + rgb(PAPIER) * PALE
    Image.fromarray(np.round(c * 255).astype("u1")).resize((m_ * 2, n_ * 2), Image.BICUBIC).save(TEXL, quality=93, subsampling=0); del o, c, tot
    print(f"texture du lointain {TEXL} · {time.time() - t0:.0f} s", flush=True)
def teintes_bdortho():                                             # l'image satellite, plus sombre et plus jaune que la BD ORTHO : ses teintes ramenées à celles
    o_ = Image.open(f"{DON}/ortho_5m.jpg"); o_.draft("RGB", (o_.width // 8, o_.height // 8)); a_ = np.asarray(o_).reshape(-1, 3)   # de la BD ORTHO, canal par canal
    fs = sorted(glob.glob(f"{DON}/dalles/photo_0.5m/*"))[:60]; T_ = np.tile(np.arange(256, dtype="u1")[:, None], (1, 3))
    if not fs: return T_                                            # sans dalles de la BD ORTHO (cartes/lieux/vue3d_lieu.py), l'image telle quelle
    b_ = np.concatenate([np.asarray(Image.open(f).convert("RGB").reduce(4)).reshape(-1, 3) for f in fs])
    for c in range(3): T_[:, c] = np.clip(np.round(np.percentile(b_[:, c], 100 * np.cumsum(np.bincount(a_[:, c], minlength=256)) / len(a_))), 0, 255)
    return T_
if TEXTURE == "photo":                                              # l'image satellite (SPOT 2025, IGN) ; hors du parc ou du bassin, pâlie comme la carte
    PALE_P = env("PALE_PHOTO", 0.35); TEX, TEXL_P = f"{VD}/satellite_{QUOI}.jpg", f"{VD}/satellite_large.jpg"
    if not (os.path.exists(TEX) and os.path.exists(TEXL_P)): T_ = teintes_bdortho(); C3 = np.arange(3)
    if not os.path.exists(TEX):                                     # au plus 16 384 pixels de côté, pour la carte graphique : 6,4 m par pixel
        o_ = Image.open(f"{DON}/ortho_5m.jpg"); hs_ = min(o_.height, 16380); ws_ = round(o_.width * hs_ / o_.height); o_ = np.asarray(o_.resize((ws_, hs_), Image.LANCZOS))
        m_ = gaussian_filter(rasterize([(CIBLE, 1)], out_shape=(H0 // 50, W0 // 50), transform=from_origin(XA, YB, 50, 50), dtype="uint8").astype("f4"), 4.0)
        m_ = np.asarray(Image.fromarray(np.round(m_ * 255).astype("u1")).resize((ws_, hs_), Image.BILINEAR)); t_ = np.empty_like(o_)
        for b in range(0, hs_, 1024):
            k = ((1 - m_[b:b + 1024].astype("f4") / 255) * PALE_P)[..., None]; t_[b:b + 1024] = np.round(T_[o_[b:b + 1024], C3] * (1 - k) + 255 * rgb(PAPIER) * k).astype("u1")
        Image.fromarray(t_).save(TEX, quality=92, subsampling=0); del o_, m_, t_; print(f"texture {TEX}, {ws_}×{hs_} px · {time.time() - t0:.0f} s", flush=True)
    if not os.path.exists(TEXL_P):                                  # le lointain : 180 × 225 km à 30 m, tout pâli
        o_ = T_[np.asarray(Image.open(f"{DON}/ortho_large_30m.jpg")), C3].astype("f4"); Image.fromarray(np.round(o_ * (1 - PALE_P) + 255 * rgb(PAPIER) * PALE_P).astype("u1")).save(TEXL_P, quality=92); del o_
    TEXL = TEXL_P

# --- 2. la caméra : depuis l'ouest, penchée ; le parc tient dans la largeur de la page, son bord proche en bas ------------------------
a_, p_ = np.radians(AZ), np.radians(PLONGEE); hor = np.array([np.sin(a_), np.cos(a_), 0.0])
FW = -np.cos(p_) * hor - np.array([0, 0, np.sin(p_)]); RT = np.cross(FW, [0, 0, 1.0]); RT /= np.linalg.norm(RT); UP = np.cross(RT, FW)
S_ = FOCALE / 36.0; SHIFT = (0.0, 0.0)
def projette(Pt, C):                                                # même calcul que Blender : capteur ajusté sur la largeur
    d = Pt - C; dep = d @ FW; return W * (0.5 + (d @ RT) / dep * S_), H / 2 - W * (d @ UP) / dep * S_, np.linalg.norm(d, axis=-1)
g_ = CIBLE.simplify(150); pp = np.concatenate([np.asarray(p.exterior.coords) for p in getattr(g_, "geoms", [g_])])
gx, gy = np.meshgrid(np.arange(XA, XB, 1000.0), np.arange(YA, YB, 1000.0)); k_ = shapely.contains_xy(CIBLE, gx.ravel(), gy.ravel())
pp = np.r_[pp, np.c_[gx.ravel()[k_], gy.ravel()[k_]]] - [XA, YA]; PTS = np.c_[pp, hauteur(pp[:, 0], pp[:, 1])]; del gx, gy, k_
PC = np.array([CIBLE.centroid.x - XA, CIBLE.centroid.y - YA, 0.0]); LARG, BAS = env("VUE_LARGEUR", 0.92), env("VUE_BAS", 0.95)
def place(q): return PC + q[0] * hor + q[1] * RT + q[2] * np.array([0, 0, 1.0])
def ecart(q): u, v, _ = projette(PTS, place(q)); return [(u.max() - u.min()) / W - LARG, (u.max() + u.min()) / 2 / W - 0.5, v.max() / H - BAS]
C = place(least_squares(ecart, [100000.0, 0.0, 60000.0], x_scale=[1e4, 1e4, 1e4]).x)
up_, vp_, dp_ = projette(PTS, C); D0, DP = float(dp_.min()), float(dp_.max()); DREF = float(np.median(dp_))
D1 = D0 + (DP - D0) / env("BRUME_PARC", 0.20) ** (1 / 1.6); DMAX = D1 * 1.02   # la brume : rien au premier plan, 20 % au fond du parc, tout à D1
CAM = [[RT[0], UP[0], -FW[0], C[0]], [RT[1], UP[1], -FW[1], C[1]], [RT[2], UP[2], -FW[2], C[2]], [0, 0, 0, 1]]
print(f"caméra à {(C - PC)[:2] @ hor[:2] / 1000:.0f} km du centre du parc, {C[2] / 1000:.0f} km au-dessus ; le parc de {D0 / 1000:.0f} à {DP / 1000:.0f} km, "
      f"sur {100 * (vp_.max() - vp_.min()) / H:.0f} % de la hauteur ; brume complète à {D1 / 1000:.0f} km · {time.time() - t0:.0f} s", flush=True)

# --- 3. Blender : la vue ----------------------------------------------------------------------------------------------------------
PRM = dict(mnt=f"{DON}/mnt_5m.npy", facteur=F, pas=PAS, exag=EXAG, z0=Z0, texture=TEX, fond=int(os.path.getmtime(TEX)), focale=FOCALE, capteur=36.0, shift=list(SHIFT),
           loin=dict(mnt=ML, pas=RL, x0=X0L, y0=Y0L, x1=X1L, y1=Y1L, texture=TEXL), camera=CAM, dmax=DMAX, res=[W, H], passes=env("PASSES", 32 if ESSAI else 128),
           soleil=[SOL_AZ, SOL_H, env("SOLEIL_FORCE", 3.8)], soleil_flou=env("SOLEIL_FLOU", 3.0), couleur_soleil=[1.0, 0.96, 0.90],
           ciel=[0.70, 0.80, 1.0, env("CIEL3D", 0.45)], rendu=os.environ.get("RENDU", "Standard"), allure=os.environ.get("ALLURE", "None"), exposition=env("EXPOSITION", 0.0))
cle = hashlib.sha1(json.dumps(PRM, sort_keys=True).encode()).hexdigest()[:10]; PRM.update(sortie_vue=os.path.abspath(f"{VD}/vue_{cle}.png"))
BRUT = os.environ.get("BRUT", "")                                  # deux étapes : le brut de Blender (BRUT_SEUL=1), agrandi ailleurs (super-résolution), puis habillé ici
BASE = ("dore" if QUOI == "dore" else "livradois_forez") + "_3d" + ("_satellite" if TEXTURE == "photo" else "")
if BRUT:
    b_ = Image.open(BRUT).convert("RGB"); print(f"brut repris de {os.path.basename(BRUT)} ({b_.width}×{b_.height}, mis à {W}×{H})", flush=True)
    vue = np.ones((H, W, 4), "f4"); vue[..., :3] = np.asarray(b_ if b_.size == (W, H) else b_.resize((W, H), Image.LANCZOS)).astype("f4") / 255; del b_
elif not os.path.exists(PRM["sortie_vue"]):
    json.dump(PRM, open(f"{VD}/parametres_{cle}.json", "w"))
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", "cartes/lieux/vue3d_blender.py", "--", f"{VD}/parametres_{cle}.json"], capture_output=True, text=True)
    print("\n".join(l for l in r.stdout.splitlines() if not l.startswith(("Fra:", " ")) and "use_nodes" not in l and l.strip())[-900:], flush=True)
    if r.returncode or not os.path.exists(PRM["sortie_vue"]): sys.exit(f"Blender s'est arrêté, code {r.returncode} :\n" + r.stderr[-1500:])
else: print(f"vue reprise de {VD} ({cle})", flush=True)
if not BRUT: vue = np.asarray(Image.open(PRM["sortie_vue"]).convert("RGBA")).astype("f4") / 255
if os.environ.get("BRUT_SEUL"):                                    # la première étape : le rendu de Blender seul, sans brume ni eau ni noms
    os.makedirs("out/france/super_resolution", exist_ok=True); sortie = f"out/france/super_resolution/{BASE}_{FORMAT}_brut_{W}x{H}.png"
    Image.fromarray(np.round(255 * (vue[..., :3] * vue[..., 3:] + BRUME * (1 - vue[..., 3:]))).astype("u1")).save(sortie)
    W3, H3 = round(FEUILLE[0] / 25.4 * 300), round(FEUILLE[1] / 25.4 * 300)
    sys.exit(print(f"brut : {sortie} ; pour l'{FORMAT} à 300 ppp, {W3}×{H3} px (×{W3 / W:.2f}) : CADRE={QUOI} TEXTURE={TEXTURE} FORMAT={FORMAT} BRUT=<l'image agrandie> python cartes/lieux/vue3d_lf.py"))

@nb.njit(cache=True, fastmath=True)
def sol(zz, zl, R, RL, W0, H0, X0L, Y1L, x, y):                    # z du terrain (comme hauteur())
    if x >= 0.5 * R and x <= W0 - 0.5 * R and y >= 0.5 * R and y <= H0 - 0.5 * R:
        a, fi, fj = zz, min((H0 - y) / R - 0.5, zz.shape[0] - 1.001), min(x / R - 0.5, zz.shape[1] - 1.001)
    else:
        a, fi, fj = zl, min(max((Y1L - y) / RL - 0.5, 0.0), zl.shape[0] - 1.001), min(max((x - X0L) / RL - 0.5, 0.0), zl.shape[1] - 1.001)
    i0, j0 = int(fi), int(fj); di, dj = fi - i0, fj - j0
    return (a[i0, j0] * (1 - di) + a[i0 + 1, j0] * di) * (1 - dj) + (a[i0, j0 + 1] * (1 - di) + a[i0 + 1, j0 + 1] * di) * dj
@nb.njit(parallel=True, fastmath=True, cache=True)
def distances(zz, zl, R, RL, W0, H0, X0L, Y0L, X1L, Y1L, zmax, C, FW, RT, UP, S, Wp, Hp, dmax):
    """Pour chaque pixel, la distance de la caméra au terrain que l'on y voit (inf : rien avant la brume complète) et l'altitude de ce point."""
    out = np.full((Hp, Wp), np.inf, np.float32); alt = np.zeros((Hp, Wp), np.float32)
    for v in nb.prange(Hp):
        for u in range(Wp):
            xn = ((u + 0.5) / Wp - 0.5) / S; yn = ((Hp / 2 - (v + 0.5)) / Wp) / S
            dx = FW[0] + RT[0] * xn + UP[0] * yn; dy = FW[1] + RT[1] * xn + UP[1] * yn; dz = FW[2] + RT[2] * xn + UP[2] * yn
            n = np.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            if dz > -1e-4: continue
            t = max(0.0, (zmax - C[2]) / dz); t1 = dmax                # du plus haut sommet jusqu'à la brume, sans sortir du lointain
            for c, d, lo, hi in ((C[0], dx, X0L, X1L), (C[1], dy, Y0L, Y1L)):
                if abs(d) > 1e-12:
                    ta, tb = (lo - c) / d, (hi - c) / d; t = max(t, min(ta, tb)); t1 = min(t1, max(ta, tb))
            tp = t
            while t <= t1:
                x, y, z = C[0] + t * dx, C[1] + t * dy, C[2] + t * dz; h = sol(zz, zl, R, RL, W0, H0, X0L, Y1L, x, y)
                if z <= h:
                    a_, b_ = tp, t
                    for _ in range(10):                             # entre le dernier pas au-dessus et le premier en dessous
                        m_ = 0.5 * (a_ + b_)
                        if C[2] + m_ * dz <= sol(zz, zl, R, RL, W0, H0, X0L, Y1L, C[0] + m_ * dx, C[1] + m_ * dy): b_ = m_
                        else: a_ = m_
                    out[v, u] = b_; alt[v, u] = C[2] + b_ * dz; break
                dans = x >= 0.0 and x <= W0 and y >= 0.0 and y <= H0
                tp = t; t += max(10.0 if dans else 40.0, 0.2 * (z - h))  # de grands pas loin du sol, petits tout près
    return out, alt
D, ALT = distances(zz, zl, float(R), float(RL), float(W0), float(H0), float(X0L), float(Y0L), float(X1L), float(Y1L), float(max(zz.max(), zl.max())),
                   C.astype(np.float64), FW, RT, UP, S_, W, H, DMAX)
ALT = ALT / EXAG + Z0; fin = np.isfinite(D)
if BRUT: vue[..., 3] = fin                                         # l'image agrandie n'a pas de transparence : le ciel, c'est là où aucun rayon ne touche le relief
print(f"distances calculées · terrain sur {100 * fin.mean():.0f} % de la page ; même silhouette que Blender pour {100 * float(((vue[..., 3] > 0.5) == fin).mean()):.2f} % des pixels · {time.time() - t0:.0f} s", flush=True)

# --- 4. la brume : elle s'épaissit avec la distance, davantage dans les vallées que sur les crêtes ---------------------------------
def brume(d, alt):
    b = np.clip((np.where(np.isfinite(d), d, D1) - D0) / (D1 - D0), 0, 1) ** 1.6
    return 1 - (1 - b) ** (1.35 - 0.6 * np.clip((alt - 300) / 1100, 0, 1))
al = vue[..., 3:4]; img = vue[..., :3] * al + BRUME * (1 - al); b_ = brume(D, ALT)[..., None]
b_ = 1 - (1 - b_) * (1 - 0.55 * np.clip(1 - (np.arange(H)[:, None, None] / H) / 0.16, 0, 1) ** 1.5)   # et tout en haut, où va le titre
img = img * (1 - b_) + BRUME * b_; del vue, al, b_

# --- 5. les cours d'eau de la BD TOPO, projetés, là où on les voit : les bleus et les épaisseurs de la carte à plat ------------------
def propre(n):                                                     # comme dans zone.py : « la Combe/Ruisseau de la Combe » -> « la Combe »
    n = unicodedata.normalize("NFC", n).split("/")[0].strip(); n = re.sub(r"^(Fleuve|Rivière|Ruisseau|Torrent) (?=(la |le |les |l'))", "", n)
    return re.sub(r"^((?:la |le |les |l').+) (Canalisée?|Rivière)$", r"\1", n)
ECARTES = re.compile(r"^(Conduite|Aqueduc|Galerie)")               # des tuyaux, pas des cours d'eau
EAU_MIN, EAU_HORS, NOM_MIN = env("EAU_MIN", 1.0), env("EAU_HORS", 5.0), env("NOM_MIN", 5.0)   # km² drainés : en dessous, pas de trait (dans le parc, hors du parc), pas de nom
acc = np.load("data/france/zone_lf.npz")["acc"]; acc = maximum_filter(acc, 5)           # km² drainés (modèle à 10 m), au plus près du trait
DANS = rasterize([(CIBLE, 1)], out_shape=(H0 // 50, W0 // 50), transform=from_origin(XA, YB, 50, 50), dtype="uint8")   # le parc, à 50 m
CADRE = sbox(XA + 1, YA + 1, XB - 1, YB - 1); TR = []
for f in json.load(open(f"{DON}/troncons_hydro.geojson"))["features"]:
    pr = f["properties"]; nom = propre(pr.get("cpx_toponyme_de_cours_d_eau") or "")
    if not f["geometry"] or ECARTES.match(nom) or pr.get("fosse") or pr.get("nature") == "Conduit buse": continue
    g = shapely.force_2d(shape(f["geometry"])).intersection(CADRE)
    for l in getattr(g, "geoms", [g]):
        if l.geom_type != "LineString" or l.length < 1: continue
        xy = np.asarray(shapely.segmentize(l, 25.0).coords) - [XA, YA]
        a = float(np.percentile(acc[np.clip(((H0 - xy[:, 1]) / 10).astype(int), 0, acc.shape[0] - 1), np.clip((xy[:, 0] / 10).astype(int), 0, acc.shape[1] - 1)], 80))
        dans = DANS[np.clip(((H0 - xy[:, 1]) / 50).astype(int), 0, DANS.shape[0] - 1), np.clip((xy[:, 0] / 50).astype(int), 0, DANS.shape[1] - 1)].mean() > 0.5
        if a >= (EAU_MIN if dans else EAU_HORS): TR.append((nom, xy, a, dans, (pr.get("liens_vers_cours_d_eau") or "").split("/")[0]))
del acc
def voit(pu, pv, pd, tol=60.0):                                     # le point tombe dans la page, et rien n'est devant lui
    return (pu >= 0) & (pu < W) & (pv >= 0) & (pv < H) & (pd <= D[np.clip(np.floor(pv).astype(int), 0, H - 1), np.clip(np.floor(pu).astype(int), 0, W - 1)] * 1.004 + tol)
def vers_page(xy, dz=3.0):                                          # des points du terrain (x, y) : leur place dans la page, leur distance, leur brume, s'ils se voient
    h = hauteur(xy[:, 0], xy[:, 1]); u, v, d = projette(np.c_[xy, h + dz], C); return u, v, d, brume(d, h / EXAG + Z0), voit(u, v, d)
xs = np.concatenate([t[1][:, 0] for t in TR]); ys = np.concatenate([t[1][:, 1] for t in TR]); cut = np.cumsum([0] + [len(t[1]) for t in TR])
uu, vv, dd, bb, VU = vers_page(np.c_[xs, ys])
print(f"{len(TR)} tronçons, {xs.size:,} points ; {100 * VU.mean():.0f} % des points visibles · {time.time() - t0:.0f} s".replace(",", " "), flush=True)

fig = plt.figure(figsize=((W + 0.1) / DPI, (H + 0.1) / DPI), dpi=DPI); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
ax.imshow(np.clip(img, 0, 1), extent=(0, W, H, 0), interpolation="none", zorder=0); del img
def largeur(a): return 0.14 + 0.26 * (max(a, 0.25) / 0.25) ** 0.256                 # en points, comme la carte à plat : 0,5 pour 1 km², 4,4 pour l'Allier
def couleur(a): u = np.clip(np.log10(max(a, 0.25) / 0.25) / np.log10(500), 0, 1); return rgb(CLAIR) * (1 - u) + rgb(COURS) * u
GR = 0.5 * PT; GW_, GH_ = int(W / GR) + 2, int(H / GR) + 2; occupe = np.zeros((GH_, GW_), bool); AMAX = np.zeros((GH_, GW_), "f4")   # une grille d'un demi-point : la place prise, l'eau dessous
def g_xy(x, y): return (np.asarray(x) / GR).astype(int), (np.asarray(y) / GR).astype(int)
S1, L1, K1 = [], [], []; vis_l = 0.0
for k, (nom, xy, a, dans, _) in enumerate(TR):
    s, e = cut[k], cut[k + 1]; ok = VU[s:e]; q = np.nonzero(ok[:-1] & ok[1:])[0] + s
    if not q.size: continue
    c = couleur(a) if dans else couleur(a) * (1 - PALE) + rgb(PAPIER) * PALE; b_ = (0.85 * bb[q])[:, None]     # hors du parc, pâli comme le fond ; au loin, dans la brume
    S1.append(np.stack([np.c_[uu[q], vv[q]], np.c_[uu[q + 1], vv[q + 1]]], 1)); L1.append(largeur(a) * np.clip(DREF / dd[q], 0.6, 1.35)); K1.append(c * (1 - b_) + BRUME * b_)
    gx, gy = g_xy(uu[q], vv[q]); np.maximum.at(AMAX, (gy, gx), a)
    if dans: vis_l += float(np.hypot(xs[q + 1] - xs[q], ys[q + 1] - ys[q]).sum())
ax.add_collection(LineCollection(np.concatenate(S1), colors=np.concatenate(K1), linewidths=np.concatenate(L1), capstyle="round", joinstyle="round", zorder=3)); del S1, L1, K1
EAU_G = []
for f in json.load(open(f"{DON}/surfaces_hydro.geojson"))["features"]:   # les plans d'eau assez grands pour se voir
    if not f["geometry"]: continue
    g = shapely.force_2d(shape(f["geometry"])).intersection(CADRE)
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon" or p.area < 40000: continue
        xy = np.asarray(p.exterior.coords) - [XA, YA]; zl_ = float(hauteur(xy[:, 0], xy[:, 1]).min()) + 3.0; pu, pv, pd = projette(np.c_[xy, np.full(len(xy), zl_)], C)
        if voit(pu, pv, pd).mean() > 0.6:
            b_ = 0.85 * float(brume(pd.mean(), 400.0)); c = rgb(COURS) * (1 - b_) + BRUME * b_; ax.add_patch(MPoly(np.c_[pu, pv], closed=True, fc=c, ec=c, lw=0.15, zorder=3.2))
print(f"{vis_l / 1000:,.0f} km de cours d'eau visibles dans le parc · {time.time() - t0:.0f} s".replace(",", " "), flush=True)

# la limite du parc, posée sur le relief : la bande verte transparente et le trait fin de la carte à plat ; pour la Dore, la ligne de partage des eaux, en pointillé
for p in getattr(CIBLE, "geoms", [CIBLE]):
    pu, pv, pd, pb, ok = vers_page(np.asarray(shapely.segmentize(p.exterior, 40.0).coords) - [XA, YA], 6.0)
    q = np.nonzero(ok[:-1] & ok[1:])[0]; sg = np.stack([np.c_[pu[q], pv[q]], np.c_[pu[q + 1], pv[q + 1]]], 1); f_ = (1 - 0.8 * pb[q])[:, None]; e_ = np.clip(DREF / pd[q], 0.6, 1.35)
    if QUOI == "dore":
        ax.add_collection(LineCollection(sg, colors=np.c_[np.tile(rgb(PAPIER), (q.size, 1)), 0.55 * f_], linewidths=2.4 * e_, capstyle="round", zorder=3.3))
        ax.add_collection(LineCollection(sg, colors=np.c_[np.tile(rgb("#2f3a44"), (q.size, 1)), f_], linewidths=1.0 * e_, linestyles=[(0, (0.6, 2.2))], capstyle="round", zorder=3.4)); continue
    ax.add_collection(LineCollection(sg, colors=np.c_[np.tile(rgb("#5d7d52"), (q.size, 1)), 0.30 * f_], linewidths=3.2 * e_, capstyle="round", zorder=3.3))
    ax.add_collection(LineCollection(sg, colors=np.c_[np.tile(rgb("#3d5636"), (q.size, 1)), f_], linewidths=0.7 * e_, capstyle="round", zorder=3.4))

# --- 6. les noms, posés lettre par lettre comme sur la carte à plat (cartes/lieux/zone.py) : le long de l'eau, juste au-dessus ou au-dessous ---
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
for x0, y0, x1, y1 in ((0, 0, 0.50 * W, 0.142 * H), (W - 36 * PX, 0, W, 24 * PX), (0, H - 6 * PX, W, H)):      # le titre, le nord, les sources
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
def le_long(nom, st, t, esp, x, y, a, rep=95.0):                    # un nom le long d'une suite de points visibles (pixels) ; répété tous les rep mm s'il y a la place
    pen, adv, L = avances(nom, st, t, esp); Lp = L * PT; pas_ = max(float(np.hypot(np.diff(x), np.diff(y)).mean()), 1e-3); sig = max(2.0, 0.8 * t * PT / pas_)
    xs_, ys_ = gaussian_filter1d(x, sig, mode="nearest"), gaussian_filter1d(y, sig, mode="nearest")
    dxa, dya = np.gradient(gaussian_filter1d(x, 1.8 * sig, mode="nearest")), np.gradient(gaussian_filter1d(y, 1.8 * sig, mode="nearest"))
    s = np.r_[0, np.cumsum(np.hypot(np.diff(xs_), np.diff(ys_)))]; S = s[-1]
    if S < Lp * 1.05: return 0
    debuts = np.arange(0, S - Lp, max(Lp / 8, 2 * pas_)); debuts = debuts[np.argsort(np.abs(debuts + Lp / 2 - S / 2))]
    places = []; nmax = 1 + int(S / (rep * PX)); r = int(np.ceil((0.5 * t + 0.4) / 0.5)); lw = largeur(a)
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
            d_ = (lw / 2 + 0.8 + (0.45 if sg > 0 else 0.47) * t) * PT; px_, py_ = cx - sg * d_ * np.sin(ang), cy - sg * d_ * np.cos(ang); gx, gy = g_xy(px_, py_)
            if not libre(gx, gy, r) or dessous(px_, py_, 0.38 * t) > max(0.3 * a, 1.5): continue
            marque(gx, gy, r); pose(nom, st, t, px_, py_, ang, adv, "eau", 0.26 * t); places.append(s0); deja.setdefault(nom, []).append((cx.mean(), cy.mean())); break
    return len(places)
def a_plat(s, st, t, x, y, sorte, esp=0.0, halo=0.3, eau=None):     # un nom à l'horizontale, centré en (x, y) ; eau : le cours d'eau qu'il nomme (il n'en couvre pas de plus gros)
    pen, adv, L = avances(s, st, t, esp); cx = x + (pen + adv / 2 - L / 2) * PT; cy = np.full(len(s), float(y)); gx, gy = g_xy(cx, cy); r = int(np.ceil((0.5 * t + 0.5) / 0.5))
    if not libre(gx, gy, r) or (eau is not None and dessous(cx, cy, 0.38 * t) > max(0.3 * eau, 1.5)): return False
    marque(gx, gy, r); pose(s, st, t, cx, cy, np.zeros(len(s)), adv, sorte, halo * t); return True
def taille(t, d): return round(t * float(np.clip((DREF / d) ** 0.5, 0.86, 1.10)), 1)   # un peu plus petit au loin

# les villes et le sommet d'abord : ils sont peu nombreux et servent de repères
to93 = Transformer.from_crs(4326, 2154, always_xy=True); n_villes = 0
for c_ in sorted(json.load(open(f"{DON}/communes.json")), key=lambda c_: -(c_.get("population") or 0)):
    pop = c_.get("population") or 0; x, y = to93.transform(*(c_.get("mairie") or c_["centre"])["coordinates"])
    if not (XA + 700 < x < XB - 700 and YA + 500 < y < YB - 500) or pop < (2500 if CIBLE.contains(shapely.Point(x, y)) else 9000): continue
    pu, pv, pd, _, ok = vers_page(np.array([[x - XA, y - YA]]), 5.0)
    if not ok[0]: continue
    st, t, esp = ("demi", 7.4, 0.16) if pop >= 8000 else ("medium", 6.2, 0.13); t = taille(t, pd[0]); s_ = unicodedata.normalize("NFC", c_["nom"]).upper()
    for oy in (0, -1.3, 1.3, -2.4, 2.4, -3.5):
        if a_plat(s_, st, t, pu[0], pv[0] + oy * t * PT, "ville", esp, 0.34): n_villes += 1; break
i_, j_ = np.unravel_index(np.argmax(np.where(rasterize([(PARC, 1)], out_shape=zz.shape, transform=from_origin(XA, YB, R, R), dtype="uint8") > 0, zz, -1e9)), zz.shape)
pu, pv, pd = projette(np.array([[(j_ + 0.5) * R, H0 - (i_ + 0.5) * R, zz[i_, j_] + 5]]), C); t = taille(6.6, pd[0])
ax.plot([pu[0]], [pv[0]], "^", ms=3.4, mfc=ENCRE, mec=PAPIER, mew=0.5, zorder=7.5)
a_plat("Pierre-sur-Haute  1 634 m", "medium", t, pu[0], pv[0] - 1.5 * t * PT, "ville", 0.02, 0.34)

RIVS = {}                                                           # les tronçons de chaque cours d'eau nommé, remis bout à bout
for nom, xy, a, dans, lien in TR:
    if nom and (dans or a >= 300):                                  # hors du parc, seulement les grandes rivières
        r_ = RIVS.setdefault((nom, lien), dict(a=0.0, l=[])); r_["a"] = max(r_["a"], a); r_["l"].append(shapely.LineString(xy))
n_noms = n_et = n_plat = n_cand = 0
for (nom, _), r_ in sorted(RIVS.items(), key=lambda q: -q[1]["a"]):
    a = r_["a"]
    if a < NOM_MIN: continue
    g = shapely.line_merge(shapely.MultiLineString(r_["l"])); suites = []
    for l in getattr(g, "geoms", [g]):
        pu, pv, pd, _, ok = vers_page(np.asarray(shapely.segmentize(l, 25.0).coords)); q = np.nonzero(ok)[0]
        suites += [(pu[b], pv[b], float(pd[b].mean())) for b in np.split(q, np.nonzero(np.diff(q) > 1)[0] + 1) if b.size >= 8]
    suites.sort(key=lambda q: -np.hypot(np.diff(q[0]), np.diff(q[1])).sum())
    if not suites: continue
    n_cand += 1; n_ = 0; cl = 0 if a >= 1000 else 1 if a >= 300 else 2 if a >= 10 else 3
    for st, t, esp in (("demi_italique", 10.5, 0.10), ("demi_italique", 9.0, 0.06), ("demi_italique", 7.0, 0.03), ("etroit_italique", 6.4, 0.02), ("etroit_italique", 5.8, 0.01))[cl:]:
        for x, y, d in suites[:4]: n_ += le_long(nom, st, taille(t, d), esp, x, y, a)   # trop court ou trop sinueux pour son nom : on réessaie plus petit
        if n_: break
    if not n_:                                                      # le dernier recours : à l'horizontale, juste à côté de l'eau
        x, y, d = suites[0]; t = taille(5.8, d); L = avances(nom, "etroit_italique", t)[2] * PT
        for f_ in (0.5, 0.3, 0.7):
            k = int(f_ * (len(x) - 1))
            for ox, oy in ((0.55, -0.9), (0.55, 0.9), (-0.55, -0.9), (-0.55, 0.9), (0.0, -1.2), (0.0, 1.2)):
                if not n_ and a_plat(nom, "etroit_italique", t, x[k] + ox * (L + 1.5 * t * PT), y[k] + oy * t * PT, "eau", 0.01, 0.26, a): n_ = 1; n_plat += 1
    n_noms += n_ > 0; n_et += n_
print(f"{n_noms} cours d'eau nommés sur {n_cand} visibles ({n_et} étiquettes, dont {n_plat} à l'horizontale), {n_villes} villes · {time.time() - t0:.0f} s", flush=True)
for sorte, coul in (("ville", "#4d4741"), ("eau", TEXTE)):         # un liseré couleur papier, puis la lettre
    lot = [(p, h_) for p, s_, h_ in glyphes if s_ == sorte]
    for hw in sorted({h_ for _, h_ in lot}): ax.add_collection(PathCollection([p for p, h_ in lot if h_ == hw], facecolors="none", edgecolors=PAPIER, linewidths=hw, joinstyle="round", zorder=6))
    ax.add_collection(PathCollection([p for p, _ in lot], facecolors=coul, edgecolors="none", zorder=7))

# --- 7. titre, nord, sources ------------------------------------------------------------------------------------------------------
tx, ty = 14 * PX, 12 * PX; halo = [pe.withStroke(linewidth=2.4, foreground=(*BRUME, 0.9))]
def ligne(y_mm, s, st, t, coul): ax.text(tx, ty + y_mm * PX, s, fontproperties=police(st), fontsize=t, color=coul, va="top", zorder=8, path_effects=halo)
TITRES = {"parc": ("LIVRADOIS-FOREZ", "Le parc naturel régional vu depuis l'ouest : au premier plan la plaine de l'Allier, puis le Livradois, la vallée de la Dore",
                    "et les monts du Forez ; derrière la crête, la plaine de la Loire."),
          "dore": ("LA DORE", "Sa vallée vue depuis l'ouest : à droite, sa source près de Saint-Bonnet-le-Bourg ; à gauche, l'Allier qu'elle rejoint au nord de Puy-Guillaume.",
                   "Au premier plan le Livradois, au fond les monts du Forez ; entre les deux, Arlanc, Ambert, Olliergues, Courpière et Thiers.")}[QUOI]
ligne(0, TITRES[0], "demi", 38, ENCRE); ligne(17.0, TITRES[1], "regular", 11.5, ENCRE); ligne(22.6, TITRES[2], "regular", 11.5, ENCRE)
km_ = f"{vis_l / 1000:,.0f}".replace(",", " ")
ligne(30.5, f"En bleu, les cours d'eau de la BD TOPO que l'on voit d'ici ({km_} km dans le {'bassin' if QUOI == 'dore' else 'parc'}), plus épais quand ils drainent plus de terrain ; {n_noms} portent leur nom.",
      "regular", 8.5, "#3d4650")
ligne(34.6, ("En pointillé, la ligne de partage des eaux ; hors du bassin de la Dore" if QUOI == "dore" else "En vert, la limite du parc ; hors du parc")
      + f", les teintes sont pâlies. {'Image satellite' if TEXTURE == 'photo' else 'Fond de la carte'} posé sur le relief, grossi {EXAG:g} fois.", "regular", 8.5, "#3d4650")
c0 = np.array([PC + [0, 0, 1000.0], PC + [0, 8000.0, 1000.0]]); nu, nv, _ = projette(c0, C)
ang = np.arctan2(nv[1] - nv[0], nu[1] - nu[0]); ox, oy = W - 20 * PX, 13 * PX
ax.add_patch(FancyArrow(ox - 6 * PX * np.cos(ang), oy - 6 * PX * np.sin(ang), 12 * PX * np.cos(ang), 12 * PX * np.sin(ang), width=0.7 * PX, head_width=3.0 * PX,
                        head_length=3.4 * PX, length_includes_head=True, color=ENCRE, zorder=8))
ax.text(ox + 9.5 * PX * np.cos(ang), oy + 9.5 * PX * np.sin(ang), "N", fontproperties=police("demi"), fontsize=12, color=ENCRE, ha="center", va="center", zorder=8)
ax.text(tx, H - 2.6 * PX, "Relief : IGN, LiDAR HD et RGE ALTI · " + ("Image satellite : IGN, mosaïque SPOT 2025 à 5 m (30 m au loin)" if TEXTURE == "photo" else
        "Occupation du sol : IGN (CoSIA), ASP (RPG), ESA WorldCover au loin") + " · Cours d'eau, noms et plans d'eau : IGN, BD TOPO® · "
        + ("" if QUOI == "dore" else "Limite du parc : PatriNat (OFB, MNHN) · ") + "Communes : geo.api.gouv.fr · Rendu 3D : Blender (Cycles)", fontproperties=police("regular"), fontsize=6.5,
        color="#3d4650", va="bottom", zorder=8, path_effects=[pe.withStroke(linewidth=1.8, foreground=PAPIER)])

nom = f"out/france/{BASE}" + ("" if FORMAT == "A2" else f"_{FORMAT}") + ("_essai" if ESSAI else "") + os.environ.get("SUFFIXE", ""); os.makedirs("out/france", exist_ok=True)
fig.canvas.draw(); im = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)
im.save(nom + ".png", dpi=(DPI_F, DPI_F))
if not ESSAI: im.save(nom + ".pdf", resolution=DPI_F, quality=94, subsampling=0, title=TITRES[0].capitalize() + " en 3D")
for k_, (x, y) in {"dore_ambert": (757800, 6494700), "forez": (764000, 6505500), "thiers": (742500, 6528600)}.items():
    if ESSAI: break
    pu, pv, _ = projette(np.array([[x - XA, y - YA, float(hauteur(x - XA, y - YA))]]), C); s_ = round(60 * PX)
    im.crop((int(pu[0]) - s_, int(pv[0]) - s_ * 2 // 3, int(pu[0]) + s_, int(pv[0]) + s_ * 2 // 3)).save(f"{nom}_detail_{k_}.jpg", quality=90)
im.thumbnail((2400, 2400)); im.save(nom + "_apercu.jpg", quality=88)
print(f"ok {nom}.png · {time.time() - t0:.0f} s", flush=True)
