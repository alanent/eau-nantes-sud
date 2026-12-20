"""Affiche 50 × 70 cm « La circulation de l'eau » : Nantes Sud-Loire en une seule encre.

    python cartes/nantes/affiche_circulation.py [dpi] [sombre]      (300 dpi par défaut ; 110 pour un essai rapide)
      -> out/affiche_circulation_eau[_sombre].png / .pdf / _apercu.jpg
    « sombre » : même affiche en bleu glacier sur fond nuit.
    « grand »  : tout le périmètre étudié, de la Loire au lac de Grand-Lieu (26 × 21,2 km), en 70 × 50 cm à l'italienne.
                 Demande d'abord simulation/nantes/talwegs_grand.py (chemins au pas de 4 m) ; noms de communes : geo.api.gouv.fr.

Papier crème, bleu outremer. Les chemins de ruissellement de la pluie (D8 sur le LiDAR HD 2 m, dès
1 000 m² drainés : data/app_fin/talwegs_2m_0.1ha.geojson) sont tracés très fins et pâles, comme des
capillaires ; le trait s'épaissit et fonce à mesure que l'eau se rassemble, jusqu'aux ruisseaux de la
BD TOPO, puis à la Sèvre et à la Loire en aplat. Un ombrage du relief, à peine visible, porte l'ensemble.
"""
import json, sys, os
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from PIL import Image
from scipy import ndimage
from shapely.geometry import shape, box, Point
from shapely.ops import linemerge, unary_union

Image.MAX_IMAGE_PIXELS = None
DPI = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 300
TEX = bool(os.environ.get("TEXTURE"))            # TEXTURE=1 : carte seule pour la vue 3D, sans ombrage peint (le relief 3D le fait)
for f in ("/System/Library/Fonts/Avenir Next.ttc", "/System/Library/Fonts/Supplemental/Didot.ttc"): fm.fontManager.addfont(f)
DIDOT = fm.FontProperties(fname="/System/Library/Fonts/Supplemental/Didot.ttc")
DIDOT_I = fm.FontProperties(fname="/System/Library/Fonts/Supplemental/Didot.ttc"); DIDOT_I.set_style("italic")
AV = lambda w="medium": fm.FontProperties(family="Avenir Next", weight=w)

SOMBRE = "sombre" in sys.argv                    # python cartes/nantes/affiche_circulation.py 300 sombre
if SOMBRE:
    PAPER = np.array([0.035, 0.055, 0.105])      # nuit
    BLEU = np.array([0.62, 0.88, 1.00])          # bleu glacier
    BLEU_H = "#9ee0ff"; TXT = "#d5dde8"; TXT2 = "#9aa6b8"
else:
    PAPER = np.array([0.957, 0.941, 0.906])      # crème
    BLEU = np.array([0.086, 0.165, 0.600])       # outremer
    BLEU_H = "#162a99"; TXT = "#1c2233"; TXT2 = "#3a3f52"
GRAND = "grand" in sys.argv                      # tout le périmètre étudié (26 × 21,2 km), affiche 70 × 50 cm à l'italienne
if GRAND:
    PW, PH = 70.0, 50.0
    BX0, BY0, BX1, BY1 = json.load(open("data/grand/meta.json"))["bbox_l93"]
    MX0, MY0, MY1 = 3.0, 3.0, 47.0; MX1 = MX0 + (MY1 - MY0) * (BX1 - BX0) / (BY1 - BY0)
    DATA, TALW, STEP, LK, EX = "data/grand", "data/grand_fin/talwegs_4m_0.1ha.geojson", 4, 0.72, [BX0, BY0, BX1, BY1]
else:
    PW, PH = 50.0, 70.0                              # cm
    MX0, MX1, MY0, MY1 = 3.0, 47.0, 12.5, 67.0       # carte (cm, depuis le bas)
    BX0, BX1, BY0, BY1 = 350900, 361800, 6677000, 6690500
    DATA, TALW, STEP, LK = "data/ext", "data/app_fin/talwegs_2m_0.1ha.geojson", 2, 1.0
    EX = json.load(open("data/ext/meta.json"))["bbox_l93"]
assert abs((BX1 - BX0) / (BY1 - BY0) - (MX1 - MX0) / (MY1 - MY0)) < 0.002
view = box(BX0, BY0, BX1, BY1)
sp = lambda s, n=1: (" " * n).join(s)       # interlettrage

fig = plt.figure(figsize=(PW / 2.54, PH / 2.54), dpi=DPI, facecolor=tuple(PAPER))
ax = fig.add_axes([MX0 / PW, MY0 / PH, (MX1 - MX0) / PW, (MY1 - MY0) / PH])
ax.set_xlim(BX0, BX1); ax.set_ylim(BY0, BY1); ax.set_axis_off()

# ---------- relief : ombrage très discret
z = np.load(f"{DATA}/mnt_2m.npy", mmap_mode="r")
r0, r1 = int((EX[3] - BY1) / 2), int((EX[3] - BY0) / 2); c0, c1 = int((BX0 - EX[0]) / 2), int((BX1 - EX[0]) / 2)
z = np.asarray(z[r0:r1:STEP, c0:c1:STEP], "f4"); z = np.where(np.isfinite(z) & (z > -50), z, 0)
zs = ndimage.gaussian_filter(z, 5.0 / STEP); gy, gx = np.gradient(zs, 2.0 * STEP)
sl = np.pi / 2 - np.arctan(np.hypot(gx, gy) * 6); asp = np.arctan2(-gx, gy)
hs = np.sin(np.radians(45)) * np.sin(sl) + np.cos(np.radians(45)) * np.cos(sl) * np.cos(np.radians(315) - asp)
hs = np.clip((hs - np.sin(np.radians(45))) * 1.6, -1, 1)                    # 0 = à plat
if SOMBRE:
    img = PAPER[None, None] * (1 + 0.45 * np.minimum(hs, 0)[..., None]) + 0.045 * np.maximum(hs, 0)[..., None] * np.array([0.8, 0.9, 1.0])
    img = img + 0.018 * np.clip((12 - zs) / 12, 0, 1)[..., None] * BLEU
else:
    img = PAPER[None, None] * (1 + 0.085 * np.minimum(hs, 0)[..., None]) + 0.02 * np.maximum(hs, 0)[..., None]
    img = img * (1 - 0.035 * np.clip((12 - zs) / 12, 0, 1)[..., None] * (1 - BLEU))  # fonds de vallée à peine bleutés
if TEX: img = np.broadcast_to(PAPER, img.shape) * (1 - 0.035 * np.clip((12 - zs) / 12, 0, 1)[..., None] * (1 - BLEU))
ax.imshow(np.clip(img, 0, 1), extent=(BX0, BX1, BY0, BY1), interpolation="bilinear", zorder=0)

# ---------- capillaires : chemins de ruissellement
T = json.load(open(TALW))["features"]
km = np.array([f["properties"]["km2"] for f in T])
t = np.clip((np.log10(km) + 3) / 4, 0, 1)                                    # 0,001 km² -> 0 ; 10 km² -> 1
NB = 14; b = np.minimum((t * NB).astype(int), NB - 1)
for k in range(NB):
    segs = [np.asarray(T[i]["geometry"]["coordinates"])[:, :2] for i in np.nonzero(b == k)[0]]
    segs = [s for s in segs if s[:, 0].max() > BX0 and s[:, 0].min() < BX1 and s[:, 1].max() > BY0 and s[:, 1].min() < BY1]
    u = (k + 0.5) / NB
    ax.add_collection(LineCollection(segs, colors=[tuple(BLEU)], linewidths=(0.11 + 1.25 * u ** 2.2) * LK, alpha=(0.16 + 0.76 * u ** 0.9) if SOMBRE else (0.20 + 0.72 * u ** 0.9),
                                     capstyle="round", joinstyle="round", zorder=2 + k * 0.01, rasterized=True))
del T

# ---------- eau libre (BD TOPO) : aplats
S = json.load(open(f"{DATA}/surfaces_hydro.geojson"))["features"]
def patches(geoms):
    out = []
    for g in geoms:
        for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
            v, c = [], []
            for ring in [p.exterior] + list(p.interiors):
                xy = np.asarray(ring.coords)[:, :2]; v += list(xy); c += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
            out.append(PathPatch(Path(v, c)))
    return out
eau, marais = [], []
for f in S:
    g = shape(f["geometry"])
    if not g.intersects(view): continue
    (marais if f["properties"]["nature"] == "Marais" else eau).append(g.buffer(0))
ax.add_collection(PatchCollection(patches(marais), fc=tuple(BLEU), ec="none", alpha=0.10, zorder=3))
eau_u = unary_union(eau)
ax.add_collection(PatchCollection(patches([eau_u]), fc=tuple(BLEU), ec=tuple(BLEU), lw=0.25, zorder=5))

# ---------- cours d'eau (BD TOPO)
H = json.load(open(f"{DATA}/troncons_nommes.geojson"))["features"]
cls = {"perm": [], "temp": [], "buse": []}; noms = {}
for f in H:
    p = f["properties"]
    if p["nature"] in ("Lac", "Marais", "Mare", "Retenue", "Réservoir-bassin", "Réservoir-bassin d'orage", "Retenue-barrage"): continue
    g = shape(f["geometry"])
    if not g.intersects(view): continue
    k = "buse" if p["position_par_rapport_au_sol"] == "-1" or p["nature"] == "Conduit buse" else "perm" if p["persistance"] == "Permanent" else "temp"
    for l in (g.geoms if g.geom_type.startswith("Multi") else [g]): cls[k].append(np.asarray(l.coords)[:, :2])
    if p.get("nom"): noms.setdefault(p["nom"], []).append(g)
ax.add_collection(LineCollection(cls["temp"], colors=[tuple(BLEU)], linewidths=0.85 * LK, alpha=0.9, capstyle="round", zorder=4))
ax.add_collection(LineCollection(cls["perm"], colors=[tuple(BLEU)], linewidths=1.5 * LK, capstyle="round", zorder=4.1))
ax.add_collection(LineCollection(cls["buse"], colors=[tuple(BLEU)], linewidths=1.0 * LK, linestyles=[(0, (0.6, 2.4))], capstyle="round", zorder=4.2))

# ---------- noms
def halo(txt, lw=2.2):
    import matplotlib.patheffects as pe
    txt.set_path_effects([pe.withStroke(linewidth=lw, foreground=tuple(PAPER), alpha=0.9)])
def nom_cours(nom, x, y, size, dy=110, label=None, color=BLEU_H, reserve=False):
    """nom posé le long du cours d'eau, tourné selon sa direction locale"""
    g = linemerge(unary_union(noms[nom]))
    if x is None:                                          # ancre automatique : milieu du plus long tronçon dans le cadre
        gi = g.intersection(box(BX0 + 900, BY0 + 900, BX1 - 900, BY1 - 900))
        l = max(gi.geoms if gi.geom_type.startswith("Multi") else [gi], key=lambda q: q.length); P = l.interpolate(l.length * y)
    else:
        P = Point(x, y); l = min(g.geoms if g.geom_type.startswith("Multi") else [g], key=lambda q: q.distance(P))
    d = l.project(P); a, c = l.interpolate(max(d - 350, 0)), l.interpolate(min(d + 350, l.length)); m = l.interpolate(d)
    ang = np.degrees(np.arctan2(c.y - a.y, c.x - a.x))
    if ang > 90: ang -= 180
    if ang < -90: ang += 180
    nx, ny = -np.sin(np.radians(ang)), np.cos(np.radians(ang))
    if TEX and not reserve: size *= 1.55; dy *= 1.35   # vue 3D : noms des cours d'eau plus lisibles
    tx = ax.text(m.x + nx * dy, m.y + ny * dy, (label or nom).replace("'", "’"), fontproperties=DIDOT_I, fontsize=size, color=color, rotation=ang,
                 rotation_mode="anchor", ha="center", va="center", zorder=9)
    if not reserve: halo(tx, 3.4 if TEX else 2.2)
if GRAND:
    from pyproj import Transformer
    for nom, fr_, size, dy, lab in [
            ("La Sèvre Nantaise", 0.42, 11.5, 260, None), ("L'Acheneau", 0.5, 10, 200, None), ("La Goulaine", 0.5, 9.5, 190, None),
            ("L'Ognon", 0.55, 9.5, 190, None), ("Le Tenu", 0.5, 9, 180, None), ("La Maine", 0.5, 9.5, 190, None), ("La Chézine", 0.5, 9, 180, None),
            ("Le Cens", 0.5, 9, 180, None), ("L'Erdre/Canal de Nantes à Brest", 0.5, 10, 330, "L'Erdre"),
            ("Ruisseau de la Patouillère", 0.45, 8.5, 180, None), ("L'Ilette", 0.5, 8.5, 180, None), ("La Boulogne", 0.5, 9, 180, None),
            ("Étier de Bouguenais", 0.6, 8.5, 180, None), ("La Chaussée", 0.5, 8.5, 180, None), ("L'Aubinière", 0.5, 8.5, 180, None),
            ("Ruisseau de la Jaguère", 0.5, 8, 170, None)]:
        if nom in noms:
            try: nom_cours(nom, None, fr_, size, dy, label=lab)
            except Exception as e: print("nom", nom, e)
    if TEX:                                      # vue 3D : on nomme aussi les autres ruisseaux (souvent temporaires) de plus de 2 km
        deja = {"La Sèvre Nantaise", "L'Acheneau", "La Goulaine", "L'Ognon", "Le Tenu", "La Maine", "La Chézine", "Le Cens", "L'Erdre/Canal de Nantes à Brest",
                "Ruisseau de la Patouillère", "L'Ilette", "La Boulogne", "Étier de Bouguenais", "La Chaussée", "L'Aubinière", "Ruisseau de la Jaguère", "La Loire", "Le Gesvres"}
        for nom in sorted(noms):
            if nom in deja: continue
            try:
                gi = unary_union(noms[nom]).intersection(box(BX0 + 900, BY0 + 900, BX1 - 900, BY1 - 900))
                if gi.length > 2000: nom_cours(nom, None, 0.5, 7.2, 150)
            except Exception as e: print("nom", nom, e)
    ax.text(350600, 6687170, sp("La Loire", 3), fontproperties=DIDOT_I, fontsize=15, color=tuple(PAPER), rotation=-2, ha="center", va="center", zorder=9)
    ax.text(346300, 6676300, sp("Lac de Grand-Lieu", 3), fontproperties=DIDOT_I, fontsize=17, color=tuple(PAPER), ha="center", va="center", zorder=9)
    tr_ = Transformer.from_crs(4326, 2154, always_xy=True)
    for c in json.load(open("data/grand_fin/communes44.json")):
        x, y = tr_.transform(*c["centre"]["coordinates"])
        if BX0 + 1500 < x < BX1 - 1500 and BY0 + 500 < y < BY1 - 500 and c["nom"] != "Nantes":
            halo(ax.text(x, y, sp(c["nom"].upper(), 3), fontproperties=AV("demibold"), fontsize=5.6 if c["population"] < 9000 else 6.6, color=TXT2,
                         ha="center", va="center", zorder=8, alpha=0.85), 2.2)
    halo(ax.text(355600, 6690900, sp("NANTES", 5), fontproperties=AV("demibold"), fontsize=9.5, color=TXT2, ha="center", va="center", zorder=8, alpha=0.85), 2.6)
else:
    for nom, x, y, size, dy in [
            ("Ruisseau de la Patouillère", 355572, 6681960, 10.5, 210), ("L'Ilette", 358059, 6683740, 10.5, 200),
            ("Ruisseau de la Jaguère", 354100, 6684900, 10.5, 190), ("Ruisseau du Chaffault", 352066, 6685180, 10.5, 190),
            ("L'Ognon", 356300, 6678500, 11.5, 200),
            ("La Vertonne", 361200, 6683300, 10.5, 190), ("La Jaunaie", 355300, 6686100, 9.5, 100),
            ("Boire de Malet", 359600, 6686700, 10, 110), ("La Goulaine", 361300, 6688300, 10.5, 110)]:
        if nom in noms:
            try: nom_cours(nom, x, y, size, dy)
            except Exception as e: print("nom", nom, e)
    # grandes eaux : en réserve (crème) dans l'aplat bleu
    nom_cours("La Loire", 352600, 6686800, 22, 0, label=sp("La Loire", 3), color=tuple(PAPER), reserve=True)
    nom_cours("La Sèvre Nantaise", 358700, 6684800, 14, -300)
    for s, x, y in [("REZÉ", 355400, 6684250), ("BOUGUENAIS", 351900, 6683900), ("VERTOU", 360700, 6681700), ("LES SORINIÈRES", 357700, 6680450),
                    ("SAINT-SÉBASTIEN-SUR-LOIRE", 359300, 6687350), ("NANTES", 355100, 6689900), ("PONT-SAINT-MARTIN", 353300, 6677700)]:
        halo(ax.text(x, y, sp(s, 3), fontproperties=AV("demibold"), fontsize=8.2, color=TXT2, ha="center", va="center", zorder=8, alpha=0.85), 2.6)
    for s, x, y in [("Trentemoult", 353150, 6687050), ("Île de Nantes", 355700, 6688050), ("Pont-Rousseau", 355500, 6686650), ("Ragon", 355900, 6683300),
                    ("Les Couëts", 352000, 6685750), ("Beautour", 359850, 6684050)]:
        halo(ax.text(x, y, s, fontproperties=AV("medium"), fontsize=7.2, color=TXT2, ha="center", va="center", zorder=8, alpha=0.8), 2.2)

# filet du cadre de la carte
fig.add_artist(plt.Rectangle((MX0 / PW, MY0 / PH), (MX1 - MX0) / PW, (MY1 - MY0) / PH, fill=False, ec=BLEU_H, lw=0.6))

# ---------- cartouche
X = lambda cm: cm / PW
Y = lambda cm: cm / PH
if GRAND:
    import textwrap
    CX0, CX1 = MX1 + 1.6, PW - 3.0
    fig.text(X(CX0), Y(46.3), sp("DE LA LOIRE À GRAND-LIEU", 4), fontproperties=AV("demibold"), fontsize=8.6, color=BLEU_H, ha="left", va="baseline")
    fig.text(X(CX0) - 0.001, Y(37.2), "La\ncirculation\nde l’eau", fontproperties=DIDOT, fontsize=42, color=BLEU_H, ha="left", va="baseline", linespacing=1.02)
    fig.add_artist(plt.Line2D([X(CX0), X(CX1)], [Y(35.6), Y(35.6)], color=BLEU_H, lw=0.6))
    fig.text(X(CX0), Y(34.9), sp("RIVIÈRES · RUISSEAUX", 4) + "\n" + sp("CHEMINS DE LA PLUIE", 4), fontproperties=AV("medium"), fontsize=7.6, color=BLEU_H, ha="left", va="top", linespacing=1.6)
    fig.text(X(CX0), Y(32.3), "\n".join(textwrap.wrap(
             "Chaque trait est un chemin que prend la pluie quand elle ruisselle. Les plus fins naissent dès 1 000 m² de terrain : un jardin, "
             "un bout de rue. Ils se rejoignent, le trait s’affirme, et l’eau gagne les ruisseaux, puis la Sèvre, l’Acheneau ou le lac de Grand-Lieu, "
             "et enfin la Loire.", 41)), fontproperties=DIDOT, fontsize=10.6, color=TXT, ha="left", va="top", linespacing=1.42)
    lax = fig.add_axes([X(CX0), Y(11.6), X(CX1 - CX0), Y(8.6)]); lax.set_axis_off(); lax.set_xlim(0, CX1 - CX0); lax.set_ylim(0, 8.6)
    f8 = dict(fontproperties=AV("medium"), fontsize=7.6, color=TXT, va="center")
    lax.text(0, 8.35, "Surface de terrain dont la pluie passe par ce trait", **f8)
    for i, (a, lab) in enumerate([(0.001, "1 000 m²"), (0.01, "1 ha"), (0.1, "10 ha"), (1, "1 km²"), (10, "10 km²")]):
        u = np.clip((np.log10(a) + 3) / 4, 0.5 / NB, 1 - 0.5 / NB); u = (int(u * NB) + 0.5) / NB if a < 10 else 1 - 0.5 / NB
        yy = 7.7 - i * 0.44
        lax.plot([0, 2.3], [yy, yy], color=tuple(BLEU), lw=(0.11 + 1.25 * u ** 2.2) * LK, alpha=0.20 + 0.72 * u ** 0.9, solid_capstyle="round")
        lax.text(2.75, yy, lab, **f8)
    for i, (kw, lab) in enumerate([(dict(lw=1.5 * LK), "cours d'eau permanent"), (dict(lw=0.85 * LK, alpha=0.9), "cours d'eau intermittent"),
                                    (dict(lw=1.0 * LK, ls=(0, (0.6, 2.4))), "tronçon enterré (busé)")]):
        yy = 4.9 - i * 0.44
        lax.plot([0, 2.3], [yy, yy], color=tuple(BLEU), solid_capstyle="round", dash_capstyle="round", **kw); lax.text(2.75, yy, lab, **f8)
    lax.add_patch(plt.Rectangle((0, 3.43), 2.3, 0.3, fc=tuple(BLEU), ec="none")); lax.text(2.75, 3.58, "Loire, rivières, lac, plans d'eau", **f8)
    lax.add_patch(plt.Rectangle((0, 2.99), 2.3, 0.3, fc=tuple(BLEU), ec="none", alpha=0.10)); lax.text(2.75, 3.14, "marais", **f8)
    cm_km = (MX1 - MX0) / ((BX1 - BX0) / 1000)
    lax.plot([0, 2 * cm_km], [1.7, 1.7], color=BLEU_H, lw=0.9)
    for xx in (0, cm_km, 2 * cm_km): lax.plot([xx, xx], [1.62, 1.8], color=BLEU_H, lw=0.9)
    lax.text(0, 1.32, "0", **f8); lax.text(2 * cm_km, 1.32, "2 km", ha="right", **f8)
    lax.text(0, 0.72, f"1 : {round((BX1 - BX0) * 100 / (MX1 - MX0) / 100) * 100:,}".replace(",", " "), **f8)
    lax.annotate("", xy=(CX1 - CX0 - 0.2, 1.85), xytext=(CX1 - CX0 - 0.2, 0.95), arrowprops=dict(arrowstyle="-|>", color=BLEU_H, lw=0.9, mutation_scale=9))
    lax.text(CX1 - CX0 - 0.2, 0.66, "N", fontproperties=AV("demibold"), fontsize=7.6, color=BLEU_H, ha="center", va="center")
    fig.text(X(CX0), Y(3.0), "\n".join(textwrap.wrap(
             "Écoulements calculés sur le relief LiDAR HD de l'IGN (pas de 4 m, méthode D8), sol nu : les caniveaux, avaloirs et tuyaux du réseau pluvial "
             "ne sont pas représentés. Cours d'eau et plans d'eau : IGN BD TOPO. Projection Lambert-93.", 62)),
             fontproperties=AV("regular"), fontsize=5.6, color=TXT2, ha="left", va="bottom", linespacing=1.5)
else:
    fig.text(X(MX0) - 0.002, Y(8.15), "La circulation de l’eau", fontproperties=DIDOT, fontsize=96, color=BLEU_H, ha="left", va="baseline")
    fig.text(X(MX0), Y(11.25), sp("NANTES SUD-LOIRE", 4), fontproperties=AV("demibold"), fontsize=12.5, color=BLEU_H, ha="left", va="baseline")
    fig.text(X(MX1), Y(11.25), sp("RIVIÈRES · RUISSEAUX · CHEMINS DE LA PLUIE", 4), fontproperties=AV("medium"), fontsize=12.5, color=BLEU_H, ha="right", va="baseline")
    fig.add_artist(plt.Line2D([X(MX0), X(MX1)], [Y(6.75), Y(6.75)], color=BLEU_H, lw=0.6))
    # texte
    fig.text(X(MX0), Y(5.75),
             "Chaque trait est un chemin que prend la pluie quand elle ruisselle. Les plus fins\n"
             "naissent dès 1 000 m² de terrain : un jardin, un bout de rue. Ils se rejoignent, le trait\n"
             "s’affirme, et l’eau gagne les ruisseaux, puis la Sèvre, puis la Loire.",
             fontproperties=DIDOT, fontsize=13.2, color=TXT, ha="left", va="top", linespacing=1.42)
    # légende : l'épaisseur du trait
    lx0 = X(27.2); lax = fig.add_axes([lx0, Y(2.95), X(11.2), Y(2.9)]); lax.set_axis_off(); lax.set_xlim(0, 11.2); lax.set_ylim(0, 2.9)
    for i, (a, lab) in enumerate([(0.001, "1 000 m²"), (0.01, "1 ha"), (0.1, "10 ha"), (1, "1 km²"), (10, "10 km²")]):
        u = np.clip((np.log10(a) + 3) / 4, 0.5 / NB, 1 - 0.5 / NB); u = (int(u * NB) + 0.5) / NB if a < 10 else 1 - 0.5 / NB
        yy = 2.62 - i * 0.40
        lax.plot([0, 2.3], [yy, yy], color=tuple(BLEU), lw=0.11 + 1.25 * u ** 2.2, alpha=0.20 + 0.72 * u ** 0.9, solid_capstyle="round")
        lax.text(2.75, yy, lab, fontproperties=AV("medium"), fontsize=8.4, color=TXT, va="center")
    lax.text(0, 0.42, "Surface de terrain dont la pluie", fontproperties=AV("medium"), fontsize=8.4, color=TXT, va="center")
    lax.text(0, 0.06, "passe par ce trait", fontproperties=AV("medium"), fontsize=8.4, color=TXT, va="center")
    for i, (kw, lab) in enumerate([(dict(lw=1.5), "cours d'eau permanent"), (dict(lw=0.85, alpha=0.9), "cours d'eau intermittent"),
                                    (dict(lw=1.0, ls=(0, (0.6, 2.4))), "tronçon enterré (busé)")]):
        yy = 2.62 - i * 0.40
        lax.plot([5.6, 7.3], [yy, yy], color=tuple(BLEU), solid_capstyle="round", dash_capstyle="round", **kw)
        lax.text(7.7, yy, lab, fontproperties=AV("medium"), fontsize=8.4, color=TXT, va="center")
    lax.add_patch(plt.Rectangle((5.6, 1.26), 1.7, 0.3, fc=tuple(BLEU), ec="none")); lax.text(7.7, 1.41, "Loire, Sèvre, plans d'eau", fontproperties=AV("medium"), fontsize=8.4, color=TXT, va="center")
    # échelle + nord
    sax = fig.add_axes([X(40.2), Y(2.95), X(6.8), Y(2.9)]); sax.set_axis_off(); sax.set_xlim(0, 6.8); sax.set_ylim(0, 2.9)
    cm_km = (MX1 - MX0) / ((BX1 - BX0) / 1000)
    sax.plot([6.8 - cm_km, 6.8], [2.62, 2.62], color=BLEU_H, lw=0.9)
    for xx in (6.8 - cm_km, 6.8 - cm_km / 2, 6.8): sax.plot([xx, xx], [2.54, 2.72], color=BLEU_H, lw=0.9)
    sax.text(6.8, 2.24, "1 km", fontproperties=AV("medium"), fontsize=8.4, color=TXT, ha="right", va="center")
    sax.text(6.8 - cm_km, 2.24, "0", fontproperties=AV("medium"), fontsize=8.4, color=TXT, ha="left", va="center")
    sax.text(6.8, 1.62, f"1 : {round((BX1 - BX0) * 100 / (MX1 - MX0) / 100) * 100:,}".replace(",", " "), fontproperties=AV("medium"), fontsize=8.4, color=TXT, ha="right", va="center")
    sax.annotate("", xy=(6.62, 1.25), xytext=(6.62, 0.38), arrowprops=dict(arrowstyle="-|>", color=BLEU_H, lw=0.9, mutation_scale=9))
    sax.text(6.62, 0.06, "N", fontproperties=AV("demibold"), fontsize=8.4, color=BLEU_H, ha="center", va="center")
    fig.text(X(MX0), Y(2.05), "Écoulements calculés sur le relief LiDAR HD de l'IGN (pas de 2 m, méthode D8), sol nu : les caniveaux, avaloirs et tuyaux du réseau pluvial ne sont pas représentés.   "
             "Cours d'eau et plans d'eau : IGN BD TOPO.   Projection Lambert-93.",
             fontproperties=AV("regular"), fontsize=6.6, color=TXT2, ha="left", va="center")

base_ = "out/affiche_circulation_eau" + ("_grand" if GRAND else "") + ("_sombre" if SOMBRE else "")
out = base_ + ("_tex" if os.environ.get("TEXTURE") else "" if DPI >= 300 else f"_{DPI}")
fig.savefig(out + ".png", dpi=DPI, facecolor=fig.get_facecolor())
im = Image.open(out + ".png").convert("RGB")
if os.environ.get("TEXTURE"):                    # carte seule, sans cadre ni cartouche : texture de la vue 3D (cartes/nantes/vue_3d_circulation.py)
    Wp, Hp = im.size
    im.crop((int(MX0 / PW * Wp) + 4, int((PH - MY1) / PH * Hp) + 4, int(MX1 / PW * Wp) - 4, int((PH - MY0) / PH * Hp) - 4)).save(
        "out/_texture_circulation" + ("_grand" if GRAND else "") + ".png")
    if GRAND:                                    # relief 10 m pour la vue 3D, plans d'eau aplanis (le LiDAR est bruité sur l'eau)
        from rasterio.features import rasterize
        from rasterio.transform import from_origin
        m2 = np.load(f"{DATA}/mnt_2m.npy", mmap_mode="r"); Hh, Ww = m2.shape[0] // 5, m2.shape[1] // 5
        z10 = np.zeros((Hh, Ww), "f4")
        for i in range(0, Hh, 200):
            bb = np.asarray(m2[i * 5:min(i + 200, Hh) * 5, :Ww * 5], "f4"); z10[i:i + bb.shape[0] // 5] = bb.reshape(-1, 5, Ww, 5).mean((1, 3))
        z10 = np.where(np.isfinite(z10) & (z10 > -50), z10, 0)
        wm = rasterize([(eau_u, 1)], out_shape=z10.shape, transform=from_origin(BX0, BY1, 10, 10)) > 0
        lab, n = ndimage.label(wm)
        if n: z10[wm] = ndimage.median(z10, lab, np.arange(1, n + 1))[lab[wm] - 1]
        np.save("data/grand_fin/mnt_10m_plat.npy", z10.astype("f4"))
    os.remove(out + ".png"); print("texture ok"); sys.exit()
if DPI >= 300: im.save(out + ".pdf", resolution=DPI, quality=92)
im.resize((2100, 1500) if GRAND else (1500, 2100), Image.LANCZOS).save(base_ + "_apercu.jpg", quality=90)
print("ok", im.size)
