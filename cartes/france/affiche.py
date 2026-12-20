"""Affiche éducative : toute l'eau qui coule en France, et le nom des cours d'eau écrit dans leur tracé.

    RES=100 SEUIL=1 LARG=100 DPI=300 python cartes/france/affiche.py   ->  out/france/france_<RES>m.png (+ _apercu.jpg)

Fond : relief ombré de l'IGN sur papier, mer et lacs, pays voisins. Chaque cellule qui draine plus de SEUIL km² est reliée à
celle qui la reçoit ; l'épaisseur du trait croît avec le logarithme de la surface drainée. Les noms (BD TOPO, accrochés au
tracé par cartes/france/noms.py) s'écrivent lettre à lettre le long du cours d'eau, à la place du trait, en italique comme le veut
l'usage pour l'eau ; leur taille dit l'importance du cours d'eau. LARG : largeur de l'affiche en cm.
"""
import json, os, sys, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.textpath import TextPath, text_to_path
from pyproj import Transformer, Geod
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter, gaussian_filter1d, binary_dilation
from shapely.geometry import box as sbox, shape, Point
from shapely.ops import transform as stransform
sys.path.insert(0, "cartes/france"); from shp import dbf, polygones
RES = int(os.environ.get("RES", 100)); SEUIL = float(os.environ.get("SEUIL", 1)); LARG = float(os.environ.get("LARG", 100)); DPI = int(os.environ.get("DPI", 300))
X0, Y0, X1, Y1 = 96000, 6036000, 1248000, 7128000; t0 = time.time(); os.makedirs("out/france", exist_ok=True)
K = LARG / 100; MPP = (X1 - X0) / (LARG / 2.54 * 72)            # mètres de terrain par point typographique
PAPIER, ENCRE, GRIS, MER, ETRANGER, COURS, TEXTE = "#f5f2ea", "#1c2733", "#4a5560", "#cfe0ee", "#ebe8e1", "#1f5fbf", "#0b3470"
P = "data/france/polices/avenir_"; police = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
def ecrit(x, y, s, style="regular", t=9, **kw):                    # texte de la légende, en coordonnées de l'axe (0-1)
    return ax.text(x, y, s, transform=ax.transAxes, fontproperties=police(style, t * K), **kw)
z = np.load(f"data/france/mnt_{RES}m.npy"); acc = np.load(f"data/france/acc_{RES}m.npy"); dr = np.load(f"data/france/dir_{RES}m.npy"); H, W = z.shape
TR = from_origin(X0, Y1, RES, RES); L93 = Transformer.from_crs(4326, 2154, always_xy=True).transform
CADRE_LL = (-7, 40, 11, 52.5); CADRE = sbox(*CADRE_LL)

# --- terre, mer, lacs, France ---------------------------------------------------------------------------------------------
terres = [stransform(L93, g.intersection(CADRE)) for _, g in polygones("data/france/ne_land/ne_10m_land.shp", CADRE_LL) if not g.intersection(CADRE).is_empty]
terre = rasterize([(g, 1) for g in terres], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool)
reg = [shape(f["geometry"]) for f in json.load(open("data/france/regions.json"))["features"]]
fr = rasterize([(g, 1) for g in reg], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool); terre |= fr
lacs = []                                                         # (géométrie L93, nom affiché, superficie km²)
G = Geod(ellps="WGS84")
for n in ("ne_10m_lakes", "ne_10m_lakes_europe"):
    at = dbf(f"data/france/ne_lacs/{n}.dbf")
    for k, g in polygones(f"data/france/ne_lacs/{n}.shp", CADRE_LL):
        a = abs(G.geometry_area_perimeter(g)[0]) / 1e6
        if a > 8 and not any(stransform(L93, g).intersects(l[0]) for l in lacs): lacs.append((stransform(L93, g), at[k]["name"], a))
# noms français des lacs : la BD TOPO (plans d'eau), interrogée au centre de chaque lac de France ; gardés dans data/france
f_noms = "data/france/lacs_noms.json"; NL = json.load(open(f_noms)) if os.path.exists(f_noms) else {}
import urllib.request
from shapely.ops import unary_union
lacs_fr = []                                                       # (point au centre de la partie française, superficie)
for g, nom, a in lacs:
    rs = [r for r in reg if r.intersects(g)]
    if not rs: continue
    p = unary_union([g.intersection(r) for r in rs]).representative_point(); cle = f"{p.x:.0f},{p.y:.0f}"; lacs_fr.append((p, a))
    if cle in NL: continue
    u = ("https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=BDTOPO_V3:plan_d_eau&COUNT=20"
         f"&OUTPUTFORMAT=application/json&PROPERTYNAME=toponyme,geometrie&SRSNAME=EPSG:2154&BBOX={p.x - 300},{p.y - 300},{p.x + 300},{p.y + 300},EPSG:2154")
    try:
        fs = [f for f in json.load(urllib.request.urlopen(u, timeout=60))["features"] if f["properties"]["toponyme"]]
        NL[cle] = max(fs, key=lambda f: shape(f["geometry"]).area)["properties"]["toponyme"] if fs else None
    except Exception as e: print("  lac", nom, type(e).__name__)
json.dump(NL, open(f_noms, "w"), ensure_ascii=False, indent=0)
lac = rasterize([(g, 1) for g, _, _ in lacs], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool)
print(f"masques {time.time() - t0:.0f} s, {len(lacs)} lacs", flush=True)

# --- relief ombré -----------------------------------------------------------------------------------------------------------
zf = np.where(np.isfinite(z), z, 0).astype("f4")
ex = 2.2 + 250 / RES * 0.4
e = np.radians(45); hs = np.zeros_like(zf)
for zz, exa, poids in ((zf, ex, 0.62), (gaussian_filter(zf, 7), ex * 2.6, 0.38)):   # le détail, puis les grandes formes (Massif central, Vosges, Jura)
    gy, gx = np.gradient(zz * exa, RES); asp = np.arctan2(-gy, gx).astype("f4"); sl = (np.pi / 2 - np.arctan(np.hypot(gx, gy))).astype("f4"); del gx, gy
    for az, pa in ((315, 0.7), (270, 0.3)):
        hs += poids * pa * (np.sin(e) * np.sin(sl) + np.cos(e) * np.cos(sl) * np.cos(np.radians(360 - az + 90) - asp))
    del asp, sl
hs -= np.sin(e); hs = 0.42 * np.tanh(hs * 2.4 / 0.42)                     # ombres fortes mais bornées : les Alpes restent lisibles sous les noms
haut = np.clip(np.log1p(np.where(fr & np.isfinite(z), np.maximum(z, 0), 0) / 80) / np.log1p(3500 / 80), 0, 1).astype("f4")
rgb = lambda c: np.array(matplotlib.colors.to_rgb(c), "f4")
img = np.empty((H, W, 3), "u1")
for b in range(0, H, 1024):                                        # par bandes, pour ménager la mémoire
    s = slice(b, b + 1024); h = hs[s][..., None]; t = haut[s][..., None]
    base = rgb(PAPIER) * (1 - 0.14 * t)
    c = base * (1 + 0.90 * h) + np.where(h < 0, -h, 0) * np.array([-0.03, -0.01, 0.05], "f4")   # ombres légèrement bleutées
    c = np.where(fr[s][..., None], c, np.where(terre[s][..., None], rgb(ETRANGER), rgb(MER)))
    c = np.where(lac[s][..., None], rgb(MER), c)
    img[s] = np.clip(c * 255 + 0.5, 0, 255).astype("u1")
del hs, haut, zf
print(f"fond {time.time() - t0:.0f} s", flush=True)

# --- ce qui est montré ------------------------------------------------------------------------------------------------------
fr_large = binary_dilation(fr, iterations=int(2000 / RES))          # le Rhin suit la frontière : bande de 2 km pour les grands fleuves
montre = (acc >= SEUIL) & (dr >= 0) & ~lac & (fr | (fr_large & (acc >= 2000)))
def largeur(a): L = np.log10(np.maximum(a, 1)); return (0.08 + 0.30 * L + 0.07 * L * L + 0.012 * L ** 3) * K   # points : 1 km² 0,08 · 100 km² 1,0 · 100 000 km² 4,8
def opacite(a): return float(min(1.0, 0.36 + 0.21 * np.log10(max(a, 1))))   # ruisseaux plus légers : le relief se voit à travers
H_CM = LARG * H / W
fig = plt.figure(figsize=(LARG / 2.54, H_CM / 2.54), dpi=DPI, facecolor=PAPIER); ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
ax.imshow(img, extent=(X0, X1, Y0, Y1), interpolation="antialiased"); ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); del img

# --- placement des noms ------------------------------------------------------------------------------------------------------
GR = 0.5                                                          # grille d'occupation de l'affiche, en points
GW, GH = int((X1 - X0) / MPP / GR) + 1, int((Y1 - Y0) / MPP / GR) + 1; occupe = np.zeros((GH, GW), bool)
def g_xy(x, y): return ((np.asarray(x) - X0) / MPP / GR).astype(int), ((Y1 - np.asarray(y)) / MPP / GR).astype(int)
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
def prend(gx, gy, r):
    d = disque(r)
    for x, y in zip(gx, gy):
        if r <= x < GW - r and r <= y < GH - r: occupe[y - r:y + r + 1, x - r:x + r + 1] |= d
def reserve(x0, y0, x1, y1):                                      # zone de l'affiche (fractions de l'axe) interdite aux noms
    occupe[int((1 - y1) * GH):int((1 - y0) * GH), int(x0 * GW):int(x1 * GW)] = True
trou = np.zeros((H, W), bool)                                      # cellules où le trait s'efface pour laisser place au nom
def efface(x, y, r_pt):
    r = int(np.ceil(r_pt * MPP / RES)); d = disque(r)
    for i, j in zip(((Y1 - np.asarray(y)) / RES).astype(int), ((np.asarray(x) - X0) / RES).astype(int)):
        if r <= i < H - r and r <= j < W - r: trou[i - r:i + r + 1, j - r:j + r + 1] |= d
B = 4; bloc = acc[:H // B * B, :W // B * B].reshape(H // B, B, W // B, B).max(axis=(1, 3))   # surface drainée maximale par blocs de 400 m
def grand_voisin(x, y, r_pt, seuil):                               # un cours d'eau bien plus grand passe-t-il sous le nom ?
    r = int(np.ceil(r_pt * MPP / RES / B)); d = disque(r)
    for i, j in zip(((Y1 - np.asarray(y)) / RES / B).astype(int), ((np.asarray(x) - X0) / RES / B).astype(int)):
        w = bloc[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1]
        if w.shape == d.shape and (w[d] > seuil).any(): return True
    return False
CACHE = {}
def glyphe(ch, style, t):
    k = (ch, style, t)
    if k not in CACHE: CACHE[k] = TextPath((0, 0), ch, size=t, prop=police(style, t))
    return CACHE[k]
def avances(s, style, t):
    fp = police(style, t); w = [text_to_path.get_text_width_height_descent(s[:k], fp, ismath=False)[0] if k else 0 for k in range(len(s) + 1)]
    return np.array(w[:-1]), np.diff(w)
glyphes = []                                                       # (chemin de la lettre en mètres L93, épaisseur du halo en points)
def pose(s, style, t, cx, cy, ang, pen, adv, halo):
    for ch, x, y, a, p0, av in zip(s, cx, cy, ang, pen, adv):
        if ch == " ": continue
        g = glyphe(ch, style, t); v = g.vertices - [av / 2, 0.33 * t]; c, si = np.cos(a), np.sin(a)
        v = np.c_[v[:, 0] * c - v[:, 1] * si, v[:, 0] * si + v[:, 1] * c] * MPP + [x, y]
        glyphes.append((Path(v, g.codes), halo))
# styles par surface du bassin versant (l'« importance » de la BD TOPO est trop inégale : la Durance y est plus petite que l'Ill)
STYLE = {1: ("demi_italique", 7.6, 0.10, 12), 2: ("demi_italique", 6.4, 0.05, 15), 3: ("medium_italique", 5.4, 0.03, 20), 4: ("italique", 4.6, 0.02, 30)}
RUBAN = 1.2                                                      # classes 1 à 3 : le lit s'élargit en ruban bleu (largeur = RUBAN × taille) et le nom s'y écrit en blanc
rubans = []                                                       # (points du ruban en mètres L93, largeur en points)
# (police, taille en points, espacement des lettres en em, distance en cm entre deux répétitions du nom)
classe = lambda a: 1 if a >= 20000 else 2 if a >= 5000 else 3 if a >= 1000 else 4

# --- titre, légende pédagogique, sources (posés d'abord : les noms ne doivent pas s'y glisser) ---------------------------------
import textwrap
PTX, PTY = 2.54 / 72 / LARG * K, 2.54 / 72 / H_CM * K             # un point typographique (mis à l'échelle) en fraction de l'axe
fond = dict(facecolor=PAPIER, edgecolor="#b9b3a6", lw=0.6 * K, alpha=0.92, transform=ax.transAxes, zorder=8)
REND = fig.canvas.get_renderer()
def boite(t): return t.get_window_extent(REND).transformed(ax.transAxes.inverted())
def bloc_texte(x, haut, lignes):                                   # empile des textes ; rend leurs boîtes
    y = haut; bs = []
    for txt, style, t, coul, apres in lignes:
        o = ecrit(x, y, txt, style, t, color=coul, va="top", linespacing=1.15, zorder=9); b = boite(o); bs.append((o, b)); y = b.y0 - apres * PTY
    return bs
bt = bloc_texte(0.030, 0.978, [("L'EAU QUI COULE EN FRANCE", "demi", 50, ENCRE, 10),
                              ("Le chemin de chaque goutte de pluie, calculé sur le relief,\net le nom des rivières qu'elle forme", "regular", 15, GRIS, 8),
                              ("0 000 noms posés sur 0 000 cours d'eau · relief de l'IGN au pas de 100 m · 100 cm de large", "regular", 11, GRIS, 0)])
sous_titre = bt[-1][0]
TITRE = (0.015, bt[-1][1].y0 - 16 * PTY, max(b.x1 for _, b in bt) + 18 * PTX, 0.978 + 16 * PTY)
ax.add_patch(Rectangle((TITRE[0], TITRE[1]), TITRE[2] - TITRE[0], TITRE[3] - TITRE[1], **fond))
LX, LH = 0.012, 0.530; lx = LX + 16 * PTX; cur = [LH - 16 * PTY]
def ligne(txt, style="regular", t=11, coul=ENCRE, apres=4, **kw):
    o = ecrit(lx, cur[0], txt, style, t, color=coul, va="top", linespacing=1.15, zorder=9, **kw); cur[0] = boite(o).y0 - apres * PTY
para = lambda txt: textwrap.fill(txt, 50)
ligne("COMMENT LIRE CETTE CARTE", "demi", 14, apres=8)
ligne(para("La pluie qui tombe sur le sol descend la pente. On a suivi l'eau de cellule en cellule (100 m sur 100 m), toujours vers "
           "la voisine la plus basse : les chemins se rejoignent et forment des ruisseaux, des rivières, puis des fleuves, jusqu'à la mer."), apres=14)
ligne("L'ÉPAISSEUR DU TRAIT", "demi", 11.5, apres=3)
ligne(para("dit la surface qui alimente le cours d'eau : son bassin versant. Un trait commence dès que l'eau de 1 km² se rassemble."), apres=10)
for aire, quoi in ((1, "1 km² · un ruisseau"), (100, "100 km²"), (1000, "1 000 km² · l'Erdre à Nantes"), (14300, "14 300 km² · l'Allier"), (117700, "117 700 km² · la Loire à la mer")):
    y = cur[0] - 6 * PTY
    ax.plot([lx, lx + 40 * PTX], [y, y], transform=ax.transAxes, color=COURS, lw=float(largeur(aire)), solid_capstyle="round", alpha=opacite(aire), zorder=9)
    ecrit(lx + 50 * PTX, y, quoi, "regular", 10.5, color=ENCRE, va="center", zorder=9); cur[0] -= 17 * PTY
cur[0] -= 10 * PTY
ligne("LES NOMS", "demi", 11.5, apres=3)
ligne(para("s'écrivent dans le lit, en italique comme le veut l'usage pour l'eau : en blanc dans un ruban pour les cours d'eau de plus de "
           "1 000 km² de bassin, en bleu foncé à la place du trait pour les plus petits. Leur taille suit le bassin versant :"), apres=10)
for cl, ex_, quoi in ((1, "la Loire", "plus de 20 000 km²"), (2, "l'Allier", "5 000 à 20 000 km²"), (3, "la Sèvre Nantaise", "1 000 à 5 000 km²"), (4, "l'Erdre", "moins de 1 000 km²")):
    style, t, esp, _ = STYLE[cl]; y = cur[0] - 9 * PTY; x_ = lx + (0.66 * t * PTX if cl <= 3 else 0)
    o = ecrit(x_, y, ex_, style, t, color="white" if cl <= 3 else TEXTE, va="center", zorder=9)
    if cl <= 3:
        b = boite(o); ax.plot([b.x0, b.x1], [y, y], transform=ax.transAxes, color=COURS, lw=RUBAN * t * K, solid_capstyle="round", zorder=8.5)
    ecrit(lx + 118 * PTX, y, quoi, "regular", 10, color=GRIS, va="center", zorder=9); cur[0] -= 21 * PTY
cur[0] -= 10 * PTY
ligne("BON À SAVOIR", "demi", 11.5, apres=3)
ligne(para("Une ligne de crête sépare deux bassins : d'un côté l'eau part vers l'Atlantique ou la Manche, de l'autre vers la Méditerranée "
           "ou la mer du Nord. La Loire draine à elle seule plus d'un cinquième de la France."), apres=16)
km = 200; frac = km * 1000 / (X1 - X0); ey = cur[0] - 10 * PTY
for q in range(4):
    ax.add_patch(Rectangle((lx + q * frac / 4, ey), frac / 4, 4 * PTY, transform=ax.transAxes, facecolor=ENCRE if q % 2 == 0 else PAPIER, edgecolor=ENCRE, lw=0.5 * K, zorder=9))
for q, v in ((0, "0"), (2, "100"), (4, "200 km")): ecrit(lx + q * frac / 4, ey + 7 * PTY, v, "regular", 9, color=ENCRE, ha="center" if q < 4 else "left", va="bottom", zorder=9)
cur[0] = ey - 6 * PTY; ligne(f"Affiche de {LARG:g} cm de large : 1 cm représente {(X1 - X0) / LARG / 1000:.1f} km", "regular", 8.5, GRIS, apres=0)
LEG = (LX, cur[0] - 14 * PTY, LX + 14 * PTX + 0.0, LH)
larg = max(t.get_window_extent(fig.canvas.get_renderer()).transformed(ax.transAxes.inverted()).x1 for t in ax.texts if t.get_position()[0] >= LX and t.get_position()[0] < 0.3 and t.get_position()[1] < LH)
LEG = (LX, LEG[1], larg + 16 * PTX, LH)
ax.add_patch(Rectangle((LEG[0], LEG[1]), LEG[2] - LEG[0], LEG[3] - LEG[1], **fond))
SRC = (0.42, 0.004, 0.995, 0.022)
ecrit(0.99, 0.008, "Relief : IGN, RGE ALTI® (Géoplateforme) · Noms : IGN, BD TOPO® · Mer et lacs : Natural Earth · Eau venue de Suisse (Rhin à Bâle, Rhône à Chancy) : OFEV · "
      "Calcul : comblement des cuvettes et descente D8", "regular", 8, color=GRIS, ha="right", va="bottom", zorder=9)
for zr in (TITRE, LEG, SRC): reserve(*zr)
print(f"légende : {LEG[2] - LEG[0]:.3f} × {LEG[3] - LEG[1]:.3f} de l'affiche", flush=True)
# mers et pays voisins : repères pour s'orienter
REPERES = [("MANCHE", 0.25, 0.865, "mer"), ("OCÉAN ATLANTIQUE", 0.09, 0.597, "mer"), ("MER MÉDITERRANÉE", 0.639, 0.116, "mer"),
           ("BELGIQUE", 0.610, 0.940, "pays"), ("LUX.", 0.718, 0.848, "pays"), ("ALLEMAGNE", 0.877, 0.830, "pays"), ("SUISSE", 0.826, 0.551, "pays"),
           ("ITALIE", 0.876, 0.376, "pays"), ("ESPAGNE", 0.138, 0.118, "pays"), ("ANDORRE", 0.421, 0.107, "pays")]      # en fractions de l'affiche
for s, fx, fy, sorte in REPERES:
    x, y = X0 + fx * (X1 - X0), Y0 + fy * (Y1 - Y0); t = (11 if sorte == "mer" else 8.5) * K; st = "medium_italique" if sorte == "mer" else "medium"
    pen, adv = avances(s, st, t); pen = pen + 0.35 * t * np.arange(len(s)); L = pen[-1] + adv[-1]
    cx = x + (pen + adv / 2 - L / 2) * MPP; cy = np.full(len(s), y)
    pose(s, st, t, cx, cy, np.zeros(len(s)), pen, adv, sorte)
    gx, gy = g_xy(cx, cy); prend(gx, gy, int((0.55 * t + 1) / GR))
# lacs de France : nom horizontal au centre
n_lacs = 0
for p, a in sorted(lacs_fr, key=lambda l: -l[1]):
    n = NL.get(f"{p.x:.0f},{p.y:.0f}")
    if not n or not n.startswith(("Lac", "Étang", "le Léman", "Retenue", "Réservoir")): continue
    n = n.split(" (")[0]                                              # « Lac d'Orient (Réservoir Seine) » -> « Lac d'Orient »
    t = (6.0 if a > 100 else 5.2) * K; pen, adv = avances(n, "medium_italique", t); L = pen[-1] + adv[-1]
    cx = p.x + (pen + adv / 2 - L / 2) * MPP; cy = np.full(len(n), p.y); gx, gy = g_xy(cx, cy); r = int((0.5 * t + 0.6) / GR)
    if libre(gx, gy, r): prend(gx, gy, r); pose(n, "medium_italique", t, cx, cy, np.zeros(len(n)), pen, adv, 0.9 * K); n_lacs += 1
# cours d'eau, des plus importants aux plus petits
d = np.load(f"data/france/noms_{RES}m.npz"); NOMS, OFF, CEL = list(d["noms"]), d["off"], d["cel"]
BV = np.array([acc.flat[CEL[OFF[k + 1] - 1]] for k in range(len(NOMS))]); ordre = np.argsort(-BV)
deja = {}; n_noms = 0; n_poses = 0
for k in ordre:
    nom = NOMS[k]; style, t, esp, rep = STYLE[classe(BV[k])]; t *= K; rep_m = rep / 2.54 * 72 * K * MPP
    c = CEL[OFF[k]:OFF[k + 1]]; i, j = np.divmod(c, W); x = X0 + (j + 0.5) * RES; y = Y1 - (i + 0.5) * RES
    ok = montre.flat[c] & fr.flat[c] | (montre.flat[c] & (acc.flat[c] >= 2000))
    pen, adv = avances(nom, style, t); pen = pen + esp * t * np.arange(len(nom)); Lpt = pen[-1] + adv[-1]; Lm = Lpt * MPP
    sig = max(2.0, 0.8 * t * MPP / RES); xs = gaussian_filter1d(x, sig, mode="nearest"); ys = gaussian_filter1d(y, sig, mode="nearest")
    xa = gaussian_filter1d(x, sig * 1.8, mode="nearest"); ya = gaussian_filter1d(y, sig * 1.8, mode="nearest"); dxa, dya = np.gradient(xa), np.gradient(ya)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]; S = s[-1]
    if S < Lm * 1.1: continue
    mauvais = np.r_[0, np.cumsum(~ok)]; bons = np.nonzero(ok)[0]; milieu = (s[bons[0]] + s[bons[-1]]) / 2 if bons.size else S / 2
    debuts = np.arange(0, S - Lm, max(Lm / 5, 2 * RES)); debuts = debuts[np.argsort(np.abs(debuts + Lm / 2 - milieu))]
    ruban = classe(BV[k]) <= 3
    places = []; nmax = 1 + int(S / rep_m); r = int(np.ceil(((RUBAN / 2 if ruban else 0.5) * t + 0.5) / GR))
    for s0 in debuts:
        if len(places) >= nmax: break
        if any(abs(s0 - q) < rep_m for q in places): continue
        k0, k1 = np.searchsorted(s, [s0, s0 + Lm]); k1 = min(k1, len(s) - 1)
        if mauvais[k1 + 1] - mauvais[k0] > 0: continue
        sc = s0 + (pen + adv / 2) * MPP; cx = np.interp(sc, s, xs); cy = np.interp(sc, s, ys)
        if cx[-1] < cx[0] - 0.3 * Lm:                                # on lit de gauche à droite : le nom part de l'autre bout
            sc = s0 + Lm - (pen + adv / 2) * MPP; cx = np.interp(sc, s, xs); cy = np.interp(sc, s, ys); sens = np.pi
        else: sens = 0.0
        ang = np.unwrap(np.arctan2(np.interp(sc, s, dya), np.interp(sc, s, dxa)) + sens)
        if len(ang) > 1 and (np.abs(np.diff(ang)).max() > 0.33 or np.ptp(ang) > 0.95): continue
        if np.hypot(x[k0:k1 + 1] - xs[k0:k1 + 1], y[k0:k1 + 1] - ys[k0:k1 + 1]).max() > 0.45 * t * MPP: continue
        if any(np.hypot(cx.mean() - a_, cy.mean() - b_) < 0.8 * rep_m for a_, b_ in deja.get(nom, [])): continue   # homonymes et autres tronçons du même nom
        gx, gy = g_xy(cx, cy)
        if not libre(gx, gy, r): continue
        amax = acc.flat[c[k0:k1 + 1]].max()
        if grand_voisin(cx, cy, 0.55 * t, max(1.6 * amax, amax + 20)): continue
        prend(gx, gy, r)
        if ruban:                                                   # le ruban suit la même courbe que les lettres, un peu au-delà des deux bouts
            pad = 0.45 * t * MPP; ss = np.linspace(max(s0 - pad, 0), min(s0 + Lm + pad, S), max(10, int((Lm + 2 * pad) / (0.7 * MPP))))
            rubans.append((np.c_[np.interp(ss, s, xs), np.interp(ss, s, ys)], RUBAN * t)); pose(nom, style, t, cx, cy, ang, pen, adv, "blanc")
        else: pose(nom, style, t, cx, cy, ang, pen, adv, 0.16 * t); efface(cx, cy, 0.5 * t + 1.6 * K)
        places.append(s0); deja.setdefault(nom, []).append((cx.mean(), cy.mean())); n_poses += 1
    n_noms += bool(places)
sous_titre.set_text(f"{n_poses:,} noms posés sur {n_noms:,} cours d'eau · relief de l'IGN au pas de {RES} m · {LARG:g} cm de large".replace(",", " "))
print(f"{n_noms} cours d'eau nommés ({n_poses} étiquettes), {n_lacs} lacs, {time.time() - t0:.0f} s", flush=True)

# --- l'eau qui coule ---------------------------------------------------------------------------------------------------------
DI = np.array([-1, -1, 0, 1, 1, 1, 0, -1]); DJ = np.array([0, 1, 1, 1, 0, -1, -1, -1])
i, j = np.nonzero(montre & ~trou); dd = dr[i, j]; a = acc[i, j]; del trou
x0 = X0 + (j + 0.5) * RES; y0 = Y1 - (i + 0.5) * RES
seg = np.stack([np.stack([x0, y0], 1), np.stack([x0 + DJ[dd] * RES, y0 - DI[dd] * RES], 1)], 1).astype("f4"); del x0, y0, i, j
cl = np.clip(np.floor(np.log10(np.maximum(a, 1)) * 4), 0, 24).astype(int)
for q in np.unique(cl):
    m = cl == q; am = 10 ** ((q + 0.5) / 4)
    ax.add_collection(LineCollection(seg[m], colors=COURS, linewidths=float(largeur(am)), capstyle="round", joinstyle="round", alpha=opacite(am)))
print(f"{len(seg):,} segments, {time.time() - t0:.0f} s", flush=True); del seg
# lettres : halo de papier puis encre ; mers en bleu gris, pays en gris
def dessine(ps, z_, **kw):
    for q in range(0, len(ps), 300): ax.add_patch(PathPatch(Path.make_compound_path(*ps[q:q + 300]), zorder=z_, **kw))
for sorte, coul in (("mer", "#5d7f9e"), ("pays", "#8a857c")): dessine([p for p, h in glyphes if h == sorte], 5, facecolor=coul, edgecolor="none")
if rubans: ax.add_collection(LineCollection([r_ for r_, _ in rubans], linewidths=[w for _, w in rubans], colors=COURS, capstyle="round", joinstyle="round", zorder=5.5))
dessine([p for p, h in glyphes if h == "blanc"], 7, facecolor="white", edgecolor="none")
eaux = [(p, h) for p, h in glyphes if not isinstance(h, str)]
for hw in sorted({h for _, h in eaux}): dessine([p for p, h in eaux if h == hw], 6, facecolor="none", edgecolor=PAPIER, lw=hw, joinstyle="round")
dessine([p for p, _ in eaux], 7, facecolor=TEXTE, edgecolor="none")

nom = f"out/france/france_{RES}m"; fig.savefig(nom + ".png", dpi=DPI, facecolor=PAPIER); plt.close(fig)
from PIL import Image
Image.MAX_IMAGE_PIXELS = None; im = Image.open(nom + ".png").convert("RGB"); print(f"affiche {im.size[0]}×{im.size[1]} px", flush=True)
for nm, (cx_, cy_) in {"nantes": (0.27, 0.56), "alpes": (0.80, 0.33), "paris": (0.50, 0.73)}.items():   # détails à pleine résolution
    w_ = 1600; X = int(cx_ * im.size[0]); Yp = int((1 - cy_) * im.size[1]); im.crop((X - w_ // 2, Yp - w_ // 2, X + w_ // 2, Yp + w_ // 2)).save(f"{nom}_detail_{nm}.jpg", quality=90)
im.thumbnail((2400, 2400)); im.save(nom + "_apercu.jpg", quality=88)
print(f"ok {nom}.png {time.time() - t0:.0f} s", flush=True)
