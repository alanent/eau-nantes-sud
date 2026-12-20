"""Carte stylisée de l'hydrographie de Rezé et de ses bassins versants (zone étendue).

Lecture en un coup d'œil : grands bassins (Loire / Sèvre / Ognon), bassins des ruisseaux,
réseau hiérarchisé par surface drainée, noms, sens d'écoulement, exutoires.
"""
import json
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.colors import LightSource
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, FancyArrowPatch
from PIL import Image
from scipy import ndimage
from shapely.geometry import shape, LineString, Point
from shapely.ops import linemerge, unary_union
from pyproj import Transformer

Image.MAX_IMAGE_PIXELS = None
D = "data/ext"
X0, Y0, X1, Y1 = json.load(open(f"{D}/meta.json"))["bbox_l93"]
E = (X0, X1, Y0, Y1)
RES = 5.0
V = (350500, 359500, 6680500, 6689000)                # cadrage de la carte (zoom sur Rezé)
OUT = "out/carte_hydrographie_reze"

PAPER = "#f5f2ea"; INK = "#1f2937"; WATER = "#2f6fd6"; WATER_D = "#173f8a"; WATER_L = "#8cc0f5"
halo = lambda w=4, c=PAPER: [pe.withStroke(linewidth=w, foreground=c)]

A = np.load(f"{D}/acc_5m.npy") * RES * RES / 1e6        # km² drainés
H, W = A.shape
GB = np.load(f"{D}/grands_bv_5m.npy"); TOP = np.load(f"{D}/bv_top_5m.npy"); SUB = np.load(f"{D}/bv_sub_5m.npy")
info = {int(k): v for k, v in json.load(open(f"{D}/bv_info.json")).items()}


def acc_at(x, y):
    r = int(np.clip((Y1 - y) / RES, 0, H - 1)); c = int(np.clip((x - X0) / RES, 0, W - 1))
    return A[max(r-2, 0):r+3, max(c-2, 0):c+3].max()


def clean(lbl, min_cells):
    keep = lbl == 0
    for k in np.unique(lbl):
        if k == 0: continue
        cc, n = ndimage.label(lbl == k)
        sz = ndimage.sum(np.ones_like(cc), cc, range(1, n + 1))
        keep |= np.isin(cc, 1 + np.where((sz == sz.max()) | (sz > min_cells))[0])
    _, (ii, jj) = ndimage.distance_transform_edt(~keep, return_indices=True)
    return lbl[ii, jj]


TOP = clean(TOP, 3000)
VCLS = {"Loire": 1, "Sèvre Nantaise": 2, "lac de Grand-Lieu": 3, "L'Ognon": 3, "La Boulogne": 3, "L'Acheneau": 3,
        "L'Erdre": 4, "Erdre": 4, "Goulaine": 5, "La Goulaine": 5}
for k, v in info.items():
    if v["niveau"] == 1 and v["vers"] in VCLS:
        GB[TOP == k] = VCLS[v["vers"]]
GB = clean(ndimage.median_filter(GB, 15), 30000)


def smooth_mask(m, sigma=5):
    cc, n = ndimage.label(m)
    if n > 1:                                    # composante principale seulement
        sz = ndimage.sum(m, cc, range(1, n + 1)); m = cc == 1 + int(np.argmax(sz))
    return ndimage.gaussian_filter(m.astype("f4"), sigma)

# ================= figure
FW = 32.0
MAPH = FW * (V[3] - V[2]) / (V[1] - V[0])
FH = MAPH + 8.2
fig = plt.figure(figsize=(FW, FH), dpi=250, facecolor=PAPER)
ax = fig.add_axes([0, 6.2 / FH, 1, MAPH / FH]); ax.set_facecolor(PAPER)

# ---- fond : ortho fantôme + relief + papier
print("fond…")
m2 = np.load(f"{D}/mnt_2m.npy")[::2, ::2]
hs = LightSource(315, 40).hillshade(m2, vert_exag=6, dx=4, dy=4)
paper = np.array(matplotlib.colors.to_rgb(PAPER))
try:
    o = Image.open(f"{D}/ortho_1m.jpg").resize(hs.shape[::-1], Image.BILINEAR)
    o = np.asarray(o).astype("f4") / 255
    o = o.mean(-1, keepdims=True) * 0.6 + o * 0.4                   # quasi grisé
    base = paper * 0.72 + o * 0.28                                   # photo « transparente »
except FileNotFoundError:
    base = np.broadcast_to(paper, hs.shape + (3,)).copy()
base = base * (0.78 + 0.30 * hs[..., None])
ax.imshow(np.clip(base, 0, 1), extent=E, interpolation="lanczos", zorder=0)

# ---- bâti (texture urbaine discrète)
print("bâti…")
polys = []
for f in json.load(open(f"{D}/batiments.geojson"))["features"]:
    g = f["geometry"]
    if not g: continue
    for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
        polys.append(np.asarray(p[0])[:, :2])
ax.add_collection(PolyCollection(polys, facecolors="#cfc9bd", edgecolors="none", alpha=0.75, zorder=1))

# ---- grands bassins : teinte de fond
ext_img = (E[0], E[1], E[2], E[3])
GBCOL = {1: "#c9dcf2", 2: "#d5ead0", 3: "#f3e2c7", 4: "#e6dcf0", 5: "#f0d9d9"}
rgba = np.zeros(GB.shape + (4,))
for k, c in GBCOL.items():
    rgba[GB == k] = matplotlib.colors.to_rgba(c, 0.38)
# (teinte des grands bassins retirée : seules les lignes de partage sont tracées)

# ---- bassins des ruisseaux (premier niveau) : aplat + contour coloré
PAL = ["#d1495b", "#00798c", "#edae49", "#7d5ba6", "#30638e", "#66a182", "#2b9348", "#8d6e63", "#ef8354", "#3d5a80",
       "#9c6644", "#5e548e", "#2a9d8f", "#bc4749"]
# focus Rezé : bassins qui touchent la commune ou ses abords (1 km) – aucune limite n'est tracée
from rasterio.features import rasterize as _rz
from rasterio.transform import from_origin as _fo
zone = _rz([(shape(json.load(open("data/reze_l93.geojson"))["geometry"]).buffer(1000), 1)], out_shape=TOP.shape,
           transform=_fo(X0, Y1, RES, RES)) > 0
tops = [k for k in info if info[k]["niveau"] == 1 and ((TOP == k) & zone).sum() * RES * RES > 200_000]
subs_ok = set(np.unique(SUB[zone]))
tops.sort(key=lambda k: -info[k]["km2"])
col = {k: PAL[i % len(PAL)] for i, k in enumerate(tops)}
rgba = np.zeros(TOP.shape + (4,))
for k in tops:
    cc, n = ndimage.label(TOP == k)
    mk = cc == 1 + int(np.argmax(ndimage.sum(TOP == k, cc, range(1, n + 1)))) if n > 1 else TOP == k
    rgba[mk] = matplotlib.colors.to_rgba(col[k], 0.20)
ax.imshow(rgba, extent=ext_img, interpolation="nearest", zorder=3)
cext = (E[0], E[1], E[2], E[3])   # contour + origin="upper" : même convention que imshow
for k in tops:
    ax.contour(smooth_mask(TOP == k), [0.5], colors=[col[k]], linewidths=2.6,
               extent=cext, origin="upper", zorder=4, alpha=0.9)
# sous-bassins : pointillés fins
subs = [k for k in info if info[k]["niveau"] == 2 and k in subs_ok]
for k in subs:
    ax.contour(smooth_mask(SUB == k), [0.5], colors=["#6b7280"], linewidths=1.2,
               linestyles="dotted", extent=cext, origin="upper", zorder=4)
# lignes de partage des grands bassins
for k in (1, 2, 3, 4, 5):
    ax.contour(smooth_mask(GB == k, 8), [0.5], colors=[INK], linewidths=4.2, linestyles=[(0, (7, 3, 1.5, 3))],
               extent=cext, origin="upper", zorder=5, alpha=0.85)

# ---- talwegs calculés (réseau « potentiel »)
print("réseau…")
segs, lws = [], []
for f in json.load(open(f"{D}/talwegs.geojson"))["features"]:
    km2 = f["properties"]["km2"]
    segs.append(np.asarray(f["geometry"]["coordinates"])); lws.append(0.5 + 1.1 * np.log10(1 + 20 * km2))
ax.add_collection(LineCollection(segs, linewidths=lws, colors=WATER_L, alpha=0.75, zorder=6, capstyle="round"))

# ---- surfaces en eau
for f in json.load(open(f"{D}/surfaces_hydro.geojson"))["features"]:
    if not f["geometry"]: continue
    g = shape(f["geometry"])
    for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
        ax.fill(*p.exterior.xy, facecolor=WATER, edgecolor=WATER_D, lw=0.8, alpha=0.9, zorder=7)
        for hole in p.interiors:
            ax.fill(*hole.xy, facecolor=PAPER, edgecolor=WATER_D, lw=0.8, zorder=7)

# ---- cours d'eau cartographiés : largeur ∝ surface drainée
feats = json.load(open(f"{D}/troncons_nommes.geojson"))["features"]
osm_c = json.load(open(f"{D}/osm_complements.geojson"))["features"]


def width(km2):
    return 1.4 + 2.6 * np.log10(1 + 4 * km2)


for f in feats:
    g = shape(f["geometry"]); pr = f["properties"]
    perm = pr.get("persistance") == "Permanent"
    for L in (g.geoms if g.geom_type == "MultiLineString" else [g]):
        xy = np.asarray(L.coords)[:, :2]
        km2 = max(acc_at(*xy[0]), acc_at(*xy[-1]))
        lw = width(km2)
        ax.plot(xy[:, 0], xy[:, 1], color=WATER_D if perm else WATER, lw=lw, ls="-" if perm else (0, (3.5, 1.6)),
                solid_capstyle="round", zorder=8, path_effects=[pe.Stroke(linewidth=lw + 2.4, foreground="white", alpha=0.85), pe.Normal()])
for f in osm_c:
    g = shape(f["geometry"])
    for L in (g.geoms if g.geom_type == "MultiLineString" else [g]):
        xy = np.asarray(L.coords)[:, :2]
        ax.plot(xy[:, 0], xy[:, 1], color=WATER, lw=2.0, ls=(0, (1, 1.4)), zorder=8,
                path_effects=[pe.Stroke(linewidth=4.4, foreground="white", alpha=0.85), pe.Normal()])

# ---- noms le long des cours d'eau + flèches d'écoulement
print("noms…")
groups = {}
for f in feats + osm_c:
    n = f["properties"].get("nom")
    if n and f["geometry"]:
        g = shape(f["geometry"])
        groups.setdefault(n, []).extend(g.geoms if g.geom_type == "MultiLineString" else [g])
inner = LineString([(V[0] + 250, V[2] + 250), (V[1] - 250, V[2] + 250), (V[1] - 250, V[3] - 250), (V[0] + 250, V[3] - 250)]).convex_hull


def label_line(n, line, size, color=WATER_D, spacing=2600):
    line = line.intersection(inner) if not inner.contains(line) else line
    if line.is_empty: return
    if line.geom_type != "LineString":
        line = max(line.geoms, key=lambda g: g.length) if hasattr(line, "geoms") else line
        if line.geom_type != "LineString" or line.length < 300: return
    L = line.length
    k = max(1, int(L // spacing))
    for i in range(k):
        s = L * (i + 0.5) / k
        p = line.interpolate(s)
        if not inner.contains(p): continue
        a = line.interpolate(max(s - 180, 0)); b = line.interpolate(min(s + 180, L))
        ang = np.degrees(np.arctan2(b.y - a.y, b.x - a.x))
        if ang > 90: ang -= 180
        if ang < -90: ang += 180
        ax.text(p.x, p.y, n, rotation=ang, rotation_mode="anchor", ha="center", va="bottom", fontsize=size,
                style="italic", color=color, fontweight="semibold", path_effects=halo(5), zorder=12,
                transform_rotates_text=True)


def flow_arrow(line, frac, color=WATER_D):
    L = line.length; s = L * frac
    a = line.interpolate(max(s - 60, 0)); b = line.interpolate(min(s + 60, L))
    if acc_at(a.x, a.y) > acc_at(b.x, b.y): a, b = b, a      # sens = vers l'accumulation croissante
    if not inner.contains(a): return
    ax.add_patch(FancyArrowPatch((a.x, a.y), (b.x, b.y), arrowstyle="-|>", mutation_scale=34, color=color, lw=0,
                                 zorder=11, path_effects=halo(3, "white")))


for n, geoms in groups.items():
    u = unary_union([LineString(np.asarray(g.coords)[:, :2]) for g in geoms if not g.is_empty])
    merged = linemerge(u) if u.geom_type == "MultiLineString" else u
    parts = list(merged.geoms) if merged.geom_type == "MultiLineString" else [merged]
    parts = [q for p in parts for q in (lambda g: list(g.geoms) if hasattr(g, "geoms") else [g])(p.intersection(inner))
             if q.geom_type == "LineString" and q.length > 250]
    if not parts: continue
    main = max(parts, key=lambda p: p.length)
    big = n in ("La Loire", "La Sèvre Nantaise")
    if big:
        continue
    km2 = max(acc_at(*c) for c in main.coords)
    size = 19 if km2 < 2 else 23 if km2 < 8 else 27
    label_line(n, main, size)
    for fr in ((0.3, 0.75) if main.length > 2500 else (0.55,)):
        flow_arrow(main, fr)

# grands cours d'eau : texte espacé sur la surface en eau
t4326 = Transformer.from_crs(4326, 2154, always_xy=True)
def big_label(txt, lon, lat, rot, size=44):
    x, y = t4326.transform(lon, lat)
    ax.text(x, y, txt, fontsize=size, color="white", style="italic", fontweight="bold", ha="center", va="center",
            rotation=rot, zorder=13, path_effects=halo(6, WATER_D))
big_label("L  A     L  O  I  R  E", -1.598, 47.2035, 5, 50)
big_label("L A   S È V R E   N A N T A I S E", -1.511, 47.1935, -50, 30)

# ---- exutoires des bassins de premier niveau
for k in tops:
    x, y = info[k]["exutoire"]
    ax.plot(x, y, "o", ms=17, mfc="white", mec=col[k], mew=4, zorder=14)

# ---- étiquettes des grands bassins
GBTXT = {1: "BASSIN DE\nLA LOIRE", 2: "BASSIN DE LA\nSÈVRE NANTAISE", 3: "BASSIN DU\nLAC DE GRAND-LIEU\n(Ognon, Boulogne)",
         5: "BASSIN DE\nLA GOULAINE"}
GBPOS = {1: (351350, 6684500), 2: (357300, 6683300), 3: (354300, 6682300)}
for k, t in GBTXT.items():
    if k in GBPOS:
        ax.text(*GBPOS[k], t, fontsize=28, color="#4b5563", ha="center", va="center", fontweight="bold",
                linespacing=1.1, alpha=0.8, zorder=10, path_effects=halo(6))
        continue
    m = GB == k
    if m.sum() < 5000: continue
    mm = np.zeros_like(m)
    r0, r1 = int((Y1 - V[3]) / RES) + 120, int((Y1 - V[2]) / RES) - 120
    c0, c1 = int((V[0] - X0) / RES) + 120, int((V[1] - X0) / RES) - 120
    mm[r0:r1, c0:c1] = m[r0:r1, c0:c1]
    if mm.sum() < 2000: continue
    d = ndimage.distance_transform_edt(mm); r, c = np.unravel_index(d.argmax(), d.shape)
    ax.text(X0 + c * RES, Y1 - r * RES, t, fontsize=28, color="#4b5563", ha="center", va="center", fontweight="bold",
            linespacing=1.1, alpha=0.8, zorder=10, path_effects=halo(6))

# ---- lieux (repères, sans limites administratives)
for name, lon, lat, sz in [("REZÉ", -1.556, 47.1835, 56), ("NANTES", -1.553, 47.2215, 34), ("Bouguenais", -1.623, 47.178, 26),
                           ("Vertou", -1.47, 47.168, 26), ("Les Sorinières", -1.529, 47.148, 24),
                           ("Pont-Rousseau", -1.548, 47.196, 20),
                           ("Trentemoult", -1.583, 47.1935, 20)]:
    x, y = t4326.transform(lon, lat)
    if V[0] < x < V[1] and V[2] < y < V[3]:
        ax.text(x, y, name, fontsize=sz, color=INK if sz > 40 else "#374151", ha="center", va="center",
                fontweight="heavy" if sz > 40 else "bold", alpha=0.85 if sz > 40 else 0.75, zorder=10,
                path_effects=halo(8 if sz > 40 else 5))

ax.set_xlim(V[0], V[1]); ax.set_ylim(V[2], V[3]); ax.set_axis_off()

# ---- échelle + nord
sx, sy = V[1] - 2600, V[2] + 300
for i in range(4):
    ax.add_patch(plt.Rectangle((sx + i * 500, sy), 500, 45, fc=INK if i % 2 == 0 else "white", ec=INK, lw=1.5, zorder=15))
for i, t in enumerate(["0", "0,5", "1", "1,5", "2 km"]):
    ax.text(sx + i * 500, sy + 90, t, ha="center", fontsize=20, color=INK, zorder=15, path_effects=halo())
ax.annotate("N", xy=(V[1] - 350, V[3] - 250), xytext=(V[1] - 350, V[3] - 750), ha="center", va="center", fontsize=40,
            fontweight="bold", color=INK, arrowprops=dict(arrowstyle="-|>", lw=5, color=INK, mutation_scale=60),
            path_effects=halo(), zorder=15)

# ================= bandeau titre
fig.text(0.025, 1 - 0.75 / FH, "L'eau à Rezé", fontsize=86, fontweight="heavy", color=INK, va="center")
fig.text(0.025, 1 - 1.55 / FH,
         "Entre Loire et Sèvre Nantaise : les ruisseaux, leurs bassins versants et le chemin de l'eau de pluie",
         fontsize=34, color="#4b5563", va="center")

# ================= panneau bas : légende, bassins, clés de lecture
y_top = 6.0 / FH
fig.add_artist(Line2D([0.025, 0.975], [y_top, y_top], color=INK, lw=2, transform=fig.transFigure))
hand = [Line2D([], [], color=WATER_D, lw=5, label="Cours d'eau permanent"),
        Line2D([], [], color=WATER, lw=4, ls=(0, (3.5, 1.6)), label="Cours d'eau intermittent"),
        Line2D([], [], color=WATER, lw=3, ls=(0, (1, 1.4)), label="Tracé OSM complémentaire"),
        Line2D([], [], color=WATER_L, lw=4, label="Talweg calculé (LiDAR HD)"),
        Patch(fc=WATER, ec=WATER_D, label="Loire, Sèvre, plans d'eau"),
        Line2D([], [], color=INK, lw=4, ls=(0, (7, 3, 1.5, 3)), label="Partage des grands bassins"),
        Line2D([], [], color="#6b7280", lw=2, ls="dotted", label="Sous-bassin d'affluent"),
        Line2D([], [], marker="o", ms=16, mfc="white", mec=WATER_D, mew=4, lw=0, label="Exutoire d'un bassin"),
        Line2D([], [], marker=">", ms=16, color=WATER_D, lw=0, label="Sens d'écoulement")]
fig.legend(handles=hand, loc="upper left", bbox_to_anchor=(0.02, y_top - 0.004), fontsize=19, frameon=False,
           title="LÉGENDE", title_fontsize=24, alignment="left", handlelength=3, labelspacing=0.75)
# l'épaisseur
fig.text(0.255, 0.75 / FH, "Épaisseur des traits proportionnelle à la surface drainée",
         fontsize=19, color="#4b5563", style="italic")

# tableau des bassins
x0 = 0.255
fig.text(x0, y_top - 0.25 / FH, "BASSINS VERSANTS DES RUISSEAUX", fontsize=24, fontweight="bold", color=INK, va="top")
rows = sorted(tops, key=lambda k: -info[k]["km2"])[:14]
for i, k in enumerate(rows):
    yy = y_top - (0.95 + i * 0.36) / FH
    if i >= 7:
        xx = x0 + 0.245; yy = y_top - (0.95 + (i - 7) * 0.36) / FH
    else:
        xx = x0
    fig.add_artist(Patch(fc=matplotlib.colors.to_rgba(col[k], .35), ec=col[k], lw=3,
                         transform=fig.transFigure, ) if False else plt.Rectangle((xx, yy - 0.1 / FH), 0.014, 0.22 / FH,
                         fc=matplotlib.colors.to_rgba(col[k], .35), ec=col[k], lw=3, transform=fig.transFigure))
    fig.text(xx + 0.019, yy, f"{info[k]['nom']} · {info[k]['km2']:.1f} km² → {info[k]['vers']}", fontsize=17.5,
             color=INK, va="center")

# clés de lecture
x2 = 0.76
fig.text(x2, y_top - 0.25 / FH, "LIRE LA CARTE", fontsize=24, fontweight="bold", color=INK, va="top")
cles = ("① Rezé est partagée entre trois grands bassins :\n    la Loire au nord-ouest, la Sèvre Nantaise à l'est,\n"
        "    le lac de Grand-Lieu (Ognon) au sud.\n"
        "② Les ruisseaux (Jaguère, Ilette, Douet…) drainent\n    le plateau urbain vers la Loire et la Sèvre ;\n"
        "    la plupart sont intermittents.\n"
        "③ Les talwegs bleu clair montrent où l'eau de pluie\n    se concentre, même sans ruisseau visible :\n"
        "    ce sont les axes de ruissellement en cas d'orage.\n"
        "④ En aval, Loire et Sèvre subissent la marée :\n    les exutoires peuvent être bloqués à marée haute.")
fig.text(x2, y_top - 0.95 / FH, cles, fontsize=17.5, color=INK, va="top", linespacing=1.35)

fig.text(0.975, 0.18 / FH, "Sources : IGN LiDAR HD, BD TOPO® V3, BD ORTHO® · Sandre BD TOPAGE® · © contributeurs OpenStreetMap (ODbL)"
         " · Lambert-93 · analyse D8 maille 5 m", fontsize=16, color="#6b7280", ha="right")

fig.savefig(OUT + ".png", dpi=250, facecolor=PAPER)
fig.savefig(OUT + ".pdf", facecolor=PAPER)
im = Image.open(OUT + ".png").convert("RGB"); print("ok", im.size)
im.resize((2400, int(2400 * im.size[1] / im.size[0])), Image.LANCZOS).save(OUT + "_apercu.jpg", quality=88)
