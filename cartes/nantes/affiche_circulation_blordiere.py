"""Affiche 50 × 70 cm « La Blordière – la circulation de l'eau » : le quartier de Rezé en une seule encre, mode clair.

    python telechargement/download_blordiere.py ; python simulation/nantes/talwegs_blordiere.py       # données (une fois)
    python cartes/nantes/affiche_circulation_blordiere.py [dpi]                            # 300 dpi par défaut ; 110 pour un essai
      -> out/affiche_blordiere_eau.png / .pdf / _apercu.jpg
    TEXTURE=1 python cartes/nantes/affiche_circulation_blordiere.py 600                    # carte seule pour la vue 3D
      -> out/_texture_blordiere.png + data/blordiere/relief_3d.npy (sol + bâtiments, pas de 1 m)

Même langage que cartes/nantes/affiche_circulation.py (papier crème, bleu outremer), à l'échelle du quartier (1 : 5 500) :
les chemins de la pluie naissent dès 100 m² (D8 sur le LiDAR HD 1 m, bâtiments = obstacles), les bâtiments sont en
teinte de papier un peu plus soutenue, les rues en filet à peine visible.
"""
import json, sys, os
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import matplotlib.patheffects as pe
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from PIL import Image
from scipy import ndimage
from shapely.geometry import shape, box, Point
from shapely.ops import linemerge, unary_union

Image.MAX_IMAGE_PIXELS = None
DPI = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 300
TEX = bool(os.environ.get("TEXTURE"))
for f in ("/System/Library/Fonts/Avenir Next.ttc", "/System/Library/Fonts/Supplemental/Didot.ttc"): fm.fontManager.addfont(f)
DIDOT = fm.FontProperties(fname="/System/Library/Fonts/Supplemental/Didot.ttc")
DIDOT_I = fm.FontProperties(fname="/System/Library/Fonts/Supplemental/Didot.ttc"); DIDOT_I.set_style("italic")
AV = lambda w="medium": fm.FontProperties(family="Avenir Next", weight=w)
PAPER = np.array([0.957, 0.941, 0.906]); BLEU = np.array([0.086, 0.165, 0.600])
BATI = PAPER * np.array([0.90, 0.895, 0.885])                     # bâtiments : le papier, un ton plus bas
BLEU_H, TXT, TXT2 = "#162a99", "#1c2233", "#3a3f52"
sp = lambda s, n=1: (" " * n).join(s)

D = "data/blordiere"
PW, PH = 50.0, 70.0
MX0, MX1, MY0, MY1 = 3.0, 47.0, 12.5, 67.0
BX0, BX1, BY0, BY1 = 355800, 358200, 6683800, 6686773
assert abs((BX1 - BX0) / (BY1 - BY0) - (MX1 - MX0) / (MY1 - MY0)) < 0.002
view = box(BX0, BY0, BX1, BY1)
EX = json.load(open(f"{D}/meta_1m.json"))["bbox_l93"]

fig = plt.figure(figsize=(PW / 2.54, PH / 2.54), dpi=DPI, facecolor=tuple(PAPER))
ax = fig.add_axes([MX0 / PW, MY0 / PH, (MX1 - MX0) / PW, (MY1 - MY0) / PH])
ax.set_xlim(BX0, BX1); ax.set_ylim(BY0, BY1); ax.set_axis_off()

# ---------- relief : ombrage très discret (absent de la texture 3D, où le relief est réel)
z = np.load(f"{D}/mnt_1m.npy", mmap_mode="r")
r0, r1, c0, c1 = int(EX[3] - BY1), int(EX[3] - BY0), int(BX0 - EX[0]), int(BX1 - EX[0])
z = np.asarray(z[r0:r1, c0:c1], "f4")
zs = ndimage.gaussian_filter(z, 4.0); gy, gx = np.gradient(zs, 1.0)
sl = np.pi / 2 - np.arctan(np.hypot(gx, gy) * 7); asp = np.arctan2(-gx, gy)
hs = np.sin(np.radians(45)) * np.sin(sl) + np.cos(np.radians(45)) * np.cos(sl) * np.cos(np.radians(315) - asp)
hs = np.clip((hs - np.sin(np.radians(45))) * 1.6, -1, 1)
bas = np.clip((9 - zs) / 9, 0, 1)[..., None]                       # fonds de vallée à peine bleutés
img = np.broadcast_to(PAPER, z.shape + (3,)) if TEX else PAPER[None, None] * (1 + 0.085 * np.minimum(hs, 0)[..., None]) + 0.02 * np.maximum(hs, 0)[..., None]
img = img * (1 - 0.035 * bas * (1 - BLEU))
ax.imshow(np.clip(img, 0, 1), extent=(BX0, BX1, BY0, BY1), interpolation="bilinear", zorder=0)

def patches(geoms):
    out = []
    for g in geoms:
        for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
            if p.geom_type != "Polygon": continue
            v, c = [], []
            for ring in [p.exterior] + list(p.interiors):
                xy = np.asarray(ring.coords)[:, :2]; v += list(xy); c += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
            out.append(PathPatch(Path(v, c)))
    return out
lit = lambda g: [np.asarray(l.coords)[:, :2] for l in (g.geoms if g.geom_type.startswith("Multi") else [g]) if l.geom_type == "LineString"]

# ---------- rues (filet à peine visible) et bâtiments
R = [f for f in json.load(open(f"{D}/routes.geojson"))["features"] if f["geometry"] and shape(f["geometry"]).intersects(view)]
rues = [s for f in R if f["properties"]["nature"] not in ("Sentier", "Escalier", "Chemin") for s in lit(shape(f["geometry"]))]
ax.add_collection(LineCollection(rues, colors=[TXT2], linewidths=0.32, alpha=0.20, capstyle="round", zorder=1))
B = [f for f in json.load(open("data/ext/batiments.geojson"))["features"] if f["geometry"]]
B = [(shape(f["geometry"]).buffer(0), f["properties"].get("hauteur") or 5.0) for f in B]
B = [(g, h) for g, h in B if g.intersects(view)]
ax.add_collection(PatchCollection(patches([g for g, _ in B]), fc=tuple(BATI), ec=tuple(PAPER * 0.80), lw=0.18, zorder=1.5))

# ---------- capillaires : chemins de ruissellement (100 m² -> 1 km²)
T = json.load(open(f"{D}/talwegs_1m_100m2.geojson"))["features"]
km = np.array([f["properties"]["km2"] for f in T])
t = np.clip((np.log10(np.maximum(km, 1e-5)) + 4) / 4, 0, 1)
NB = 14; b = np.minimum((t * NB).astype(int), NB - 1)
LW = lambda u: 0.12 + 1.55 * u ** 2.2
AL = lambda u: 0.20 + 0.72 * u ** 0.9
for k in range(NB):
    segs = [np.asarray(T[i]["geometry"]["coordinates"]) for i in np.nonzero(b == k)[0]]
    segs = [s for s in segs if s[:, 0].max() > BX0 and s[:, 0].min() < BX1 and s[:, 1].max() > BY0 and s[:, 1].min() < BY1]
    u = (k + 0.5) / NB
    ax.add_collection(LineCollection(segs, colors=[tuple(BLEU)], linewidths=LW(u), alpha=AL(u), capstyle="round", joinstyle="round",
                                     zorder=2 + k * 0.01, rasterized=True))
del T

# ---------- eau libre et cours d'eau (BD TOPO)
eau, marais = [], []
for f in json.load(open("data/ext/surfaces_hydro.geojson"))["features"]:
    g = shape(f["geometry"])
    if g.intersects(view): (marais if f["properties"]["nature"] == "Marais" else eau).append(g.buffer(0))
ax.add_collection(PatchCollection(patches(marais), fc=tuple(BLEU), ec="none", alpha=0.10, zorder=3))
eau_u = unary_union(eau)
ax.add_collection(PatchCollection(patches([eau_u]), fc=tuple(BLEU), ec=tuple(BLEU), lw=0.25, zorder=5))
cls = {"perm": [], "temp": [], "buse": []}; noms = {}
for f in json.load(open("data/ext/troncons_nommes.geojson"))["features"]:
    p = f["properties"]
    if p["nature"] in ("Lac", "Marais", "Mare", "Retenue", "Réservoir-bassin", "Réservoir-bassin d'orage", "Retenue-barrage"): continue
    g = shape(f["geometry"])
    if not g.intersects(view): continue
    k = "buse" if p["position_par_rapport_au_sol"] == "-1" or p["nature"] == "Conduit buse" else "perm" if p["persistance"] == "Permanent" else "temp"
    cls[k] += lit(g)
    if p.get("nom"): noms.setdefault(p["nom"], []).append(g)
ax.add_collection(LineCollection(cls["temp"], colors=[tuple(BLEU)], linewidths=1.3, alpha=0.9, capstyle="round", zorder=4))
ax.add_collection(LineCollection(cls["perm"], colors=[tuple(BLEU)], linewidths=2.2, capstyle="round", zorder=4.1))
ax.add_collection(LineCollection(cls["buse"], colors=[tuple(BLEU)], linewidths=1.4, linestyles=[(0, (0.6, 2.4))], capstyle="round", zorder=4.2))

# ---------- noms
K = 1.5 if TEX else 1.0                                            # vue 3D : noms un peu plus grands
def halo(txt, lw=2.2): txt.set_path_effects([pe.withStroke(linewidth=lw * K, foreground=tuple(PAPER), alpha=0.9)]); return txt
def le_long(geom, x, y, label, size, dy, font, color, demi=60, hal=2.2, **kw):
    """texte posé le long d'une ligne, près du point (x, y), tourné selon sa direction locale"""
    g = unary_union(geom); g = linemerge(g) if g.geom_type.startswith("Multi") else g; P = Point(x, y)
    l = min(g.geoms if g.geom_type.startswith("Multi") else [g], key=lambda q: q.distance(P))
    d = l.project(P); a, c, m = l.interpolate(max(d - demi, 0)), l.interpolate(min(d + demi, l.length)), l.interpolate(d)
    ang = np.degrees(np.arctan2(c.y - a.y, c.x - a.x)); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
    nx, ny = -np.sin(np.radians(ang)), np.cos(np.radians(ang))
    tx = ax.text(m.x + nx * dy, m.y + ny * dy, label, fontproperties=font, fontsize=size * K, color=color, rotation=ang, rotation_mode="anchor",
                 ha="center", va="center", zorder=9, **kw)
    if hal: halo(tx, hal)
for nom, x, y, size, dy, lab in [("L'Ilette", 357480, 6684420, 12.5, 38, "L’Ilette"), ("Ruisseau du Jaunais", 356700, 6684720, 10.5, -42, "Ruisseau du Jaunais")]:
    if nom in noms: le_long(noms[nom], x, y, lab, size, dy, DIDOT_I, BLEU_H)
if "La Sèvre Nantaise" in noms:                                    # en réserve (crème) dans l'aplat bleu
    le_long(noms["La Sèvre Nantaise"], 357420 if TEX else 357650, 6685560, sp("La Sèvre Nantaise", 2), 12, 0, DIDOT_I, tuple(PAPER), demi=150, hal=0)
RUES = {"BD DE VENDEE": "Boulevard de Vendée", "RTE DE VERTOU": "Route de Vertou", "R JEAN BAPTISTE VIGIER": "Rue Jean-Baptiste Vigier",
        "R DES BOURDONNIERES": "Rue des Bourdonnières", "RTE DE CLISSON": "Route de Clisson", "R ARISTIDE BRIAND": "Rue Aristide Briand",
        "R DES CARTERONS": "Rue des Carterons", "R DE LA GILARDERIE": "Rue de la Gilarderie", "R CHARLES RIVIERE": "Rue Charles Rivière",
        "R DE LA CHAUSSEE": "Rue de la Chaussée", "R JEAN FRAIX": "Rue Jean Fraix", "R DE LA BLORDIERE": "Rue de la Blordière",
        "R DU JAUNAIS": "Rue du Jaunais", "R DES NAUDIERES": "Rue des Naudières", "R DE LA ROUSSELIERE": "Rue de la Rousselière",
        "R DE LA MAILLARDIERE": "Rue de la Maillardière", "R DU CHENE CREUX": "Rue du Chêne Creux", "R DU CHATEAU D'EAU": "Rue du Château d’Eau"}
inner = box(BX0 + 120, BY0 + 120, BX1 - 120, BY1 - 120)
for brut, joli in RUES.items():
    gs = [shape(f["geometry"]).intersection(inner) for f in R if f["properties"].get("nom_collaboratif_gauche") == brut]
    gs = [g for g in gs if not g.is_empty and g.length > 0]
    if not gs: continue
    g = unary_union(gs); g = linemerge(g) if g.geom_type == "MultiLineString" else g; l = max(g.geoms if g.geom_type.startswith("Multi") else [g], key=lambda q: q.length)
    if l.length < 150: continue
    m = l.interpolate(0.5, normalized=True)
    le_long([l], m.x, m.y, joli, 5.0, 9, AV("medium"), TXT2, demi=45, hal=1.8, alpha=0.82)
vus = set(); ETIQ = []                           # vue 3D : les noms de lieux sont posés après le rendu (ils se déformeraient sur les toits)
for f in json.load(open(f"{D}/lieux.geojson"))["features"]:
    p = f["properties"]; c = shape(f["geometry"]).centroid; n = p.get("toponyme")
    if not n or n in vus or n in ("Rezé", "Nantes Sud", "Sèvres") or p.get("nature") == "Château" or eau_u.distance(c) < 60 or not (BX0 + 170 < c.x < BX1 - 170 and BY0 + 60 < c.y < BY1 - 60): continue
    vus.add(n)
    if TEX: ETIQ.append(dict(n="LA BLORDIÈRE", x=356640, y=6685440, fort=1) if n == "la Blordière" else dict(n=n.upper(), x=c.x, y=c.y, fort=0)); continue
    if n == "la Blordière": halo(ax.text(356640, 6685440, sp("LA BLORDIÈRE", 4), fontproperties=AV("demibold"), fontsize=10.5 * K, color=TXT, ha="center", va="center", zorder=8), 2.8)
    else: halo(ax.text(c.x, c.y, sp((n[0].upper() + n[1:]).upper(), 2), fontproperties=AV("demibold"), fontsize=6.0 * K, color=TXT2, ha="center", va="center", zorder=8, alpha=0.85), 2.2)
fig.add_artist(plt.Rectangle((MX0 / PW, MY0 / PH), (MX1 - MX0) / PW, (MY1 - MY0) / PH, fill=False, ec=BLEU_H, lw=0.6))

# ---------- cartouche
X = lambda cm: cm / PW
Y = lambda cm: cm / PH
f84 = dict(fontproperties=AV("medium"), fontsize=8.4, color=TXT, va="center")
fig.text(X(MX0) - 0.002, Y(8.15), "La Blordière", fontproperties=DIDOT, fontsize=96, color=BLEU_H, ha="left", va="baseline")
fig.text(X(MX0), Y(11.25), sp("REZÉ · LA CIRCULATION DE L’EAU", 4), fontproperties=AV("demibold"), fontsize=12.5, color=BLEU_H, ha="left", va="baseline")
fig.text(X(MX1), Y(11.25), sp("TOITS · RUES · RUISSEAUX · SÈVRE", 4), fontproperties=AV("medium"), fontsize=12.5, color=BLEU_H, ha="right", va="baseline")
fig.add_artist(plt.Line2D([X(MX0), X(MX1)], [Y(6.75), Y(6.75)], color=BLEU_H, lw=0.6))
fig.text(X(MX0), Y(5.75),
         "Chaque trait est un chemin que prend la pluie quand elle ruisselle. Les plus fins\n"
         "naissent dès 100 m² : un toit, une cour. Ils contournent les maisons, suivent les rues,\n"
         "se rejoignent, et l’eau gagne le Jaunais et l’Ilette, puis la Sèvre Nantaise.",
         fontproperties=DIDOT, fontsize=13.2, color=TXT, ha="left", va="top", linespacing=1.42)
lax = fig.add_axes([X(27.2), Y(2.95), X(11.2), Y(2.9)]); lax.set_axis_off(); lax.set_xlim(0, 11.2); lax.set_ylim(0, 2.9)
for i, (a, lab) in enumerate([(1e-4, "100 m²"), (1e-3, "1 000 m²"), (1e-2, "1 ha"), (1e-1, "10 ha"), (1, "1 km²")]):
    u = min((int(np.clip((np.log10(a) + 4) / 4, 0, 1) * NB) + 0.5) / NB, 1 - 0.5 / NB); yy = 2.62 - i * 0.40
    lax.plot([0, 2.3], [yy, yy], color=tuple(BLEU), lw=LW(u), alpha=AL(u), solid_capstyle="round"); lax.text(2.75, yy, lab, **f84)
lax.text(0, 0.42, "Surface dont la pluie", **f84); lax.text(0, 0.06, "passe par ce trait", **f84)
for i, (kw, lab) in enumerate([(dict(lw=2.2), "cours d'eau permanent"), (dict(lw=1.3, alpha=0.9), "cours d'eau intermittent"), (dict(lw=1.4, ls=(0, (0.6, 2.4))), "tronçon enterré (busé)")]):
    yy = 2.62 - i * 0.40
    lax.plot([5.6, 7.3], [yy, yy], color=tuple(BLEU), solid_capstyle="round", dash_capstyle="round", **kw); lax.text(7.7, yy, lab, **f84)
lax.add_patch(plt.Rectangle((5.6, 1.26), 1.7, 0.3, fc=tuple(BLEU), ec="none")); lax.text(7.7, 1.41, "Sèvre, plans d'eau", **f84)
lax.add_patch(plt.Rectangle((5.6, 0.86), 1.7, 0.3, fc=tuple(BATI), ec=tuple(PAPER * 0.80), lw=0.4)); lax.text(7.7, 1.01, "bâtiment", **f84)
sax = fig.add_axes([X(40.2), Y(2.95), X(6.8), Y(2.9)]); sax.set_axis_off(); sax.set_xlim(0, 6.8); sax.set_ylim(0, 2.9)
c250 = (MX1 - MX0) / ((BX1 - BX0) / 250)
sax.plot([6.8 - c250, 6.8], [2.62, 2.62], color=BLEU_H, lw=0.9)
for xx in (6.8 - c250, 6.8 - c250 * 0.6, 6.8 - c250 * 0.2, 6.8): sax.plot([xx, xx], [2.54, 2.72], color=BLEU_H, lw=0.9)
sax.text(6.8, 2.24, "250 m", ha="right", **f84); sax.text(6.8 - c250, 2.24, "0", ha="left", **f84)
sax.text(6.8, 1.62, f"1 : {round((BX1 - BX0) * 100 / (MX1 - MX0) / 100) * 100:,}".replace(",", " "), ha="right", **f84)
sax.annotate("", xy=(6.62, 1.25), xytext=(6.62, 0.38), arrowprops=dict(arrowstyle="-|>", color=BLEU_H, lw=0.9, mutation_scale=9))
sax.text(6.62, 0.06, "N", fontproperties=AV("demibold"), fontsize=8.4, color=BLEU_H, ha="center", va="center")
fig.text(X(MX0), Y(2.05), "Écoulements calculés sur le relief LiDAR HD de l'IGN (pas de 1 m, méthode D8), bâtiments pris comme obstacles : les caniveaux, avaloirs et tuyaux du réseau pluvial "
         "ne sont pas représentés.   Bâtiments, rues, cours d'eau : IGN BD TOPO.", fontproperties=AV("regular"), fontsize=6.6, color=TXT2, ha="left", va="center")

out = "out/affiche_blordiere_eau" + ("_tex" if TEX else "" if DPI >= 300 else f"_{DPI}")
fig.savefig(out + ".png", dpi=DPI, facecolor=fig.get_facecolor())
im = Image.open(out + ".png").convert("RGB")
if TEX:                                          # carte seule + relief (sol aplani sur l'eau, bâtiments à leur hauteur) pour cartes/nantes/vue_3d_blordiere.py
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    Wp, Hp = im.size
    im.crop((int(MX0 / PW * Wp) + 4, int((PH - MY1) / PH * Hp) + 4, int(MX1 / PW * Wp) - 4, int((PH - MY0) / PH * Hp) - 4)).save("out/_texture_blordiere.png")
    tr = from_origin(BX0, BY1, 1, 1); sol = ndimage.gaussian_filter(z, 1.0)
    wm = rasterize([(eau_u, 1)], out_shape=z.shape, transform=tr) > 0
    lab, n = ndimage.label(wm)
    if n: sol[wm] = ndimage.median(sol, lab, np.arange(1, n + 1))[lab[wm] - 1]
    hb = rasterize(sorted(((g, float(h)) for g, h in B), key=lambda q: q[1]), out_shape=z.shape, transform=tr, dtype="float32")
    np.save(f"{D}/relief_3d.npy", np.stack([sol, hb]).astype("f4"))
    json.dump(ETIQ, open(f"{D}/etiquettes_3d.json", "w"), ensure_ascii=False)
    os.remove(out + ".png"); print("texture ok", z.shape); sys.exit()
if DPI >= 300: im.save(out + ".pdf", resolution=DPI, quality=92)
im.resize((1500, 2100), Image.LANCZOS).save("out/affiche_blordiere_eau_apercu.jpg", quality=90)
print("ok", im.size)
