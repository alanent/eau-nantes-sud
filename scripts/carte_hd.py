"""Carte haute résolution du réseau hydrographique de Rezé.

Fond : orthophoto 50 cm atténuée × relief ombré LiDAR. Bassins versants des ruisseaux nommés,
lignes de partage des grands bassins, talwegs (accumulation D8), cours d'eau BD TOPO
(permanents / intermittents), Loire et Sèvre, toponymes.
"""
import json
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import matplotlib.patheffects as pe
from PIL import Image
from scipy import ndimage
from shapely.geometry import shape

Image.MAX_IMAGE_PIXELS = None
G0, G1 = (351600, 6681300), (358600, 6688300)          # grille d'étude (MNT, rasters 5 m)
E = (351850, 358350, 6681700, 6687900)                 # emprise de la carte (= ortho 50 cm)
OUTPNG = "out/carte_hd_reseau_hydro_reze.png"

reze = shape(json.load(open("data/reze_l93.geojson"))["geometry"])
feats = json.load(open("data/troncons_hydro.geojson"))["features"]
surf = json.load(open("data/surfaces_hydro.geojson"))["features"]

# --- fond : ortho 50 cm atténuée × relief ombré
print("fond…")
ortho = np.asarray(Image.open("data/ortho_reze_50cm.jpg")).astype("f4") / 255
mnt2 = np.load("data/mnt_2m.npy")
r0 = int((G1[1] - E[3]) / 2); c0 = int((E[0] - G0[0]) / 2)
m = mnt2[r0:r0 + int((E[3] - E[2]) / 2), c0:c0 + int((E[1] - E[0]) / 2)]
hs = LightSource(315, 40).hillshade(m, vert_exag=5, dx=2, dy=2)
hs = np.asarray(Image.fromarray((hs * 255).astype("u1")).resize(ortho.shape[1::-1], Image.BILINEAR)).astype("f4") / 255
gray = ortho.mean(-1, keepdims=True)
fond = 0.55 * ortho + 0.45 * gray                      # désaturation partielle
fond = fond * (0.45 + 0.65 * hs[..., None])            # relief
fond = 0.72 * fond + 0.28                              # éclaircissement pour la lisibilité
fond = np.clip(fond, 0, 1)

# masque hors commune
from matplotlib.path import Path
H, W = fond.shape[:2]
ys = E[3] - (np.arange(H // 8) * 8 + 4) * 0.5; xs = E[0] + (np.arange(W // 8) * 8 + 4) * 0.5
XX, YY = np.meshgrid(xs, ys)
inside = Path(np.asarray(reze.exterior.coords)).contains_points(np.c_[XX.ravel(), YY.ravel()]).reshape(XX.shape)
inside = np.asarray(Image.fromarray(inside.astype("u1") * 255).resize((W, H), Image.BILINEAR)).astype("f4")[..., None] / 255
fond = fond * (0.55 + 0.45 * inside) + 0.0 * (1 - inside)
fond = (fond * 255).astype("u1")

# --- rasters 5 m recadrés
def crop5(a):
    r = int((G1[1] - E[3]) / 5); c = int((E[0] - G0[0]) / 5)
    return a[r:r + int((E[3] - E[2]) / 5), c:c + int((E[1] - E[0]) / 5)]

acc = crop5(np.load("data/acc_5m.npy")) * 25 / 1e6       # km² drainés
bv = crop5(np.load("data/bv_5m.npy"))
gb = crop5(np.load("data/grands_bv_5m.npy"))
def clean(lbl, min_cells=4000):
    keep = np.zeros(lbl.shape, bool)
    for k in np.unique(lbl):
        if k == 0: continue
        cc, n = ndimage.label(lbl == k)
        if n == 0: continue
        sz = ndimage.sum(np.ones_like(cc), cc, range(1, n + 1))
        keep |= np.isin(cc, 1 + np.where((sz == sz.max()) | (sz > min_cells))[0])
    keep |= lbl == 0
    _, (ii, jj) = ndimage.distance_transform_edt(~keep, return_indices=True)
    return lbl[ii, jj]

bv = clean(bv); gb = clean(gb, 20000)
noms = {int(k): v for k, v in json.load(open("data/bv_noms.json")).items()}

fig = plt.figure(figsize=(30, 30 * (E[3] - E[2]) / (E[1] - E[0]) + 3.2), dpi=300)
ax = fig.add_axes([0.0, 0.10, 1.0, 0.83])
ax.imshow(fond, extent=E, interpolation="lanczos")

# bassins versants des ruisseaux nommés
pal = ["#e76f51", "#2a9d8f", "#e9c46a", "#9b5de5", "#f15bb5", "#00bbf9", "#90be6d"]
cols = {k: pal[(k - 1) % len(pal)] for k in noms}
rgba = np.zeros(bv.shape + (4,))
for k, c in cols.items():
    rgba[bv == k] = matplotlib.colors.to_rgba(c, 0.20)
ax.imshow(rgba, extent=E, interpolation="nearest")
for k, c in cols.items():
    ax.contour(ndimage.binary_opening(bv == k, iterations=1).astype(float), levels=[0.5], colors=[c],
               linewidths=2.2, extent=(E[0], E[1], E[3], E[2]), origin="upper")
# partage des grands bassins (Loire / Sèvre / sortie sud-ouest)
gbs = ndimage.median_filter(gb, 9)
for k in (1, 2, 3):
    ax.contour((gbs == k).astype(float), levels=[0.5], colors="#111827", linewidths=3.4, linestyles="dashed",
               extent=(E[0], E[1], E[3], E[2]), origin="upper", alpha=0.95)

# talwegs (écoulement concentré) : seuil 2 ha, épaisseur ∝ log(surface drainée)
tal = np.ma.masked_less(acc, 0.02)
ax.imshow(np.log10(tal), extent=E, cmap=ListedColormap(["#7fd6ff"]), interpolation="nearest", alpha=0.85)
strong = np.ma.masked_less(acc, 0.25)
ax.imshow(np.log10(strong), extent=E, cmap="Blues", vmin=-1.5, vmax=1.2, interpolation="nearest", alpha=0.9)

# surfaces en eau (Loire, Sèvre, plans d'eau)
for f in surf:
    g = shape(f["geometry"])
    for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
        ax.fill(*p.exterior.xy, color="#1d4ed8", alpha=0.55, lw=0)

# cours d'eau BD TOPO
for f in feats:
    g = f["geometry"]
    if not g: continue
    pr = f["properties"]
    perm = pr.get("persistance") == "Permanent"
    lw = {"Entre 0 et 15 m": 3.2, "Entre 15 et 50 m": 5, "Plus de 50 m": 6}.get(pr.get("classe_de_largeur"), 2.6)
    lines = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
    for L in lines:
        x, y = zip(*[(c[0], c[1]) for c in L])
        ax.plot(x, y, color="#0b3d91" if perm else "#1e88e5", lw=lw if perm else lw * 0.8,
                ls="-" if perm else (0, (4, 2)), solid_capstyle="round", zorder=5,
                path_effects=[pe.Stroke(linewidth=lw + 2.2, foreground="white", alpha=0.8), pe.Normal()])

# limite communale
ax.plot(*reze.exterior.xy, color="#f59e0b", lw=4.5, zorder=6,
        path_effects=[pe.Stroke(linewidth=8, foreground="black", alpha=0.35), pe.Normal()])

# toponymes : au milieu du plus long tronçon nommé
halo = [pe.withStroke(linewidth=5, foreground="white")]
best = {}
for f in feats:
    n = f["properties"].get("cpx_toponyme_de_cours_d_eau")
    if not n or not f["geometry"]: continue
    g = shape(f["geometry"])
    g = g.intersection(shape({"type": "Polygon", "coordinates": [[(E[0], E[2]), (E[1], E[2]), (E[1], E[3]), (E[0], E[3])]]}))
    if g.is_empty: continue
    n = {"Fleuve la Loire": "La Loire", "la Loire": "La Loire", "Ruisseau l'Illette": "l'Îlette"}.get(n, n)
    if n not in best or g.length > best[n].length: best[n] = g
for n, g in best.items():
    p = g.interpolate(0.5, normalized=True)
    big = n in ("La Loire", "la Sèvre Nantaise")
    px = min(max(p.x, E[0] + 700), E[1] - 700); py = min(max(p.y, E[2] + 200), E[3] - 200)
    ax.text(px, py + (90 if big else 45), n[0].upper() + n[1:], fontsize=34 if big else 22,
            color="#0b3d91", style="italic", weight="bold", ha="center", path_effects=halo, zorder=8)

ax.set_xlim(E[0], E[1]); ax.set_ylim(E[2], E[3]); ax.set_axis_off()

# échelle + nord
x0, y0 = E[0] + 250, E[2] + 250
for i in range(4):
    ax.add_patch(plt.Rectangle((x0 + i * 250, y0), 250, 45, color="black" if i % 2 == 0 else "white", ec="black", zorder=9))
for i, t in enumerate(["0", "250", "500", "750", "1 km"]):
    ax.text(x0 + i * 250, y0 + 80, t, ha="center", fontsize=20, path_effects=halo, zorder=9)
ax.annotate("N", xy=(E[1] - 300, E[3] - 250), xytext=(E[1] - 300, E[3] - 650), ha="center", fontsize=36, weight="bold",
            arrowprops=dict(arrowstyle="-|>", lw=5, color="black", mutation_scale=60), path_effects=halo, zorder=9)

# titre & légende
fig.text(0.02, 0.965, "Rezé – Réseau hydrographique et bassins versants", fontsize=58, weight="bold", va="center")
fig.text(0.02, 0.938, "Cours d'eau BD TOPO, talwegs calculés sur le LiDAR HD (D8, maille 5 m), sous-bassins des ruisseaux nommés",
         fontsize=26, color="#333", va="center")
hand = [Line2D([], [], color="#0b3d91", lw=5, label="Cours d'eau permanent"),
        Line2D([], [], color="#1e88e5", lw=4, ls=(0, (4, 2)), label="Cours d'eau intermittent"),
        Patch(color="#1d4ed8", alpha=0.55, label="Surface en eau (Loire, Sèvre, étangs)"),
        Line2D([], [], color="#7fd6ff", lw=5, label="Talweg (> 2 ha drainés)"),
        Line2D([], [], color="#2f6db5", lw=6, label="Écoulement concentré (> 25 ha)"),
        Line2D([], [], color="#111827", lw=4, ls="--", label="Partage des grands bassins (Loire / Sèvre / sud-ouest)"),
        Line2D([], [], color="#f59e0b", lw=6, label="Limite communale")]
km2 = {k: (np.load("data/bv_5m.npy") == k).sum() * 25 / 1e6 for k in noms}
hand += [Patch(facecolor=matplotlib.colors.to_rgba(cols[k], .35), edgecolor=cols[k], lw=3,
               label=f"BV {noms[k][0].upper() + noms[k][1:]} ({km2[k]:.1f} km²)") for k in sorted(noms, key=lambda k: noms[k])]
leg = fig.legend(handles=hand, loc="lower left", bbox_to_anchor=(0.015, 0.018), ncol=3, fontsize=22, frameon=False,
                 handlelength=3.2, columnspacing=2.5)
fig.text(0.985, 0.006, "Sources : IGN LiDAR HD, BD ORTHO 2023, BD TOPO V3 · geo.api.gouv.fr · Lambert-93 · traitement démo",
         fontsize=18, color="#555", ha="right")
fig.patch.set_facecolor("white")
fig.savefig(OUTPNG, dpi=300, facecolor="white")
fig.savefig(OUTPNG.replace(".png", ".pdf"), facecolor="white")
Image.open(OUTPNG).convert("RGB").resize((2400, int(2400 * fig.get_figheight() / fig.get_figwidth())), Image.LANCZOS).save(
    OUTPNG.replace(".png", "_apercu.jpg"), quality=88)
print("ok", Image.open(OUTPNG).size)
