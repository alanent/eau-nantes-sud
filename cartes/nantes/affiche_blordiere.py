"""Affiche 50 × 70 cm : les cours d'eau autour de la Blordière (Rezé), sur photo aérienne.

Photo IGN 30 cm assombrie et désaturée, cours d'eau en traits lumineux :
permanents (pleins), intermittents (fins), busés (pointillés), axes de ruissellement (LiDAR, très fins).
"""
import json
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import matplotlib.font_manager as fm
from matplotlib.collections import LineCollection
from PIL import Image, ImageFilter
from shapely.geometry import shape, box, LineString, Point
from shapely.ops import linemerge, unary_union

Image.MAX_IMAGE_PIXELS = None
for f in ("/System/Library/Fonts/Avenir Next.ttc",):
    fm.fontManager.addfont(f)
FONT = "Avenir Next"
plt.rcParams["font.family"] = FONT

X0, Y0, X1, Y1 = json.load(open("data/blordiere/meta.json"))["bbox_l93"]
OX0, OY0, OX1, OY1 = X0, Y0, X1, Y1                         # emprise de l'ortho
MAPFRAC = 0.80                                             # part de la hauteur de l'affiche occupée par la carte
_h = (X1 - X0) * MAPFRAC * (70 / 50)                       # hauteur de terrain visible (m)
_cy = 6685200
Y0, Y1 = _cy - _h / 2, _cy + _h / 2
B = box(X0, Y0, X1, Y1)
OUT = "out/affiche_blordiere"
BLORD = (356790, 6685330)                                  # rue de la Blordière (BAN)

GLOW = "#38bdf8"; CORE = "#e0f7ff"; MID = "#7dd3fc"; INK = "#0b1220"
AMB = "#f59e0b"; AMB_CORE = "#fde68a"                     # ruisseaux temporaires : ambre

# ---------------- figure 50 × 70 cm
W_IN, H_IN, DPI = 50 / 2.54, 70 / 2.54, 300
fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI, facecolor=INK)
map_h = H_IN * MAPFRAC
ax = fig.add_axes([0, 1 - map_h / H_IN, 1, map_h / H_IN]); ax.set_axis_off()

# ---------------- photo : désaturée, assombrie, légère teinte froide, vignettage
print("photo…")
im = Image.open("data/blordiere/ortho_30cm.jpg")
a = np.asarray(im).astype("f4") / 255
g = a.mean(-1, keepdims=True)
a = 0.30 * a + 0.70 * g                                    # désaturation
a = np.clip((a - 0.5) * 1.15 + 0.5, 0, 1)                  # contraste
a = a * np.array([0.50, 0.56, 0.64])                       # assombrissement froid
yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
r = np.hypot((xx / a.shape[1] - 0.5) * 1.2, (yy / a.shape[0] - 0.45))
a *= (1 - 0.55 * np.clip(r - 0.25, 0, 1) ** 1.4)[..., None]
ax.imshow(a, extent=(OX0, OX1, OY0, OY1), interpolation="lanczos", zorder=0)
del a, xx, yy, r

# ---------------- données
tr = [f for f in json.load(open("data/ext/troncons_nommes.geojson"))["features"]
      if f["geometry"] and shape(f["geometry"]).intersects(B.buffer(200))]
osm = [f for f in json.load(open("data/ext/osm_complements.geojson"))["features"]
       if shape(f["geometry"]).intersects(B.buffer(200))]
surf = [f for f in json.load(open("data/ext/surfaces_hydro.geojson"))["features"]
        if f["geometry"] and shape(f["geometry"]).intersects(B.buffer(200))]
tal = [f for f in json.load(open("data/blordiere/talwegs_2m.geojson"))["features"]
       if shape(f["geometry"]).intersects(B.buffer(200))]


def glow_line(xy, core_w, color=GLOW, core=CORE, ls="-", z=5, strength=1.0):
    """Trait lumineux : halos successifs + cœur clair."""
    for w, al in ((core_w * 9, 0.05), (core_w * 5.5, 0.09), (core_w * 3, 0.18), (core_w * 1.8, 0.35)):
        ax.plot(xy[:, 0], xy[:, 1], color=color, lw=w, alpha=al * strength, solid_capstyle="round",
                solid_joinstyle="round", zorder=z)
    ax.plot(xy[:, 0], xy[:, 1], color=core, lw=core_w, ls=ls, solid_capstyle="round", dash_capstyle="round",
            solid_joinstyle="round", zorder=z + 1)


# ---------------- axes de ruissellement (talwegs LiDAR) : très fins
print("réseau…")
segs, lws, als = [], [], []
for f in tal:
    km2 = f["properties"]["km2"]
    if km2 < 0.01: continue
    segs.append(np.asarray(f["geometry"]["coordinates"]))
    lws.append(0.45 + 1.4 * np.log10(1 + 60 * km2)); als.append(0.5)
ax.add_collection(LineCollection(segs, linewidths=[w * 5 for w in lws], colors=GLOW, alpha=0.06, zorder=2,
                                 capstyle="round"))
ax.add_collection(LineCollection(segs, linewidths=lws, colors=MID, alpha=0.48, zorder=3, capstyle="round",
                                 joinstyle="round"))

# ---------------- surfaces en eau (Sèvre, bassins)
for f in surf:
    gg = shape(f["geometry"])
    for p in (gg.geoms if gg.geom_type == "MultiPolygon" else [gg]):
        x, y = p.exterior.xy
        for lw, al in ((26, 0.05), (12, 0.10), (5, 0.25)):
            ax.plot(x, y, color=GLOW, lw=lw, alpha=al, zorder=4)
        ax.fill(x, y, color="#0c4a6e", alpha=0.75, zorder=4)
        ax.fill(x, y, color=GLOW, alpha=0.22, zorder=4)
        ax.plot(x, y, color=MID, lw=1.6, alpha=0.9, zorder=5)

# ---------------- cours d'eau cartographiés
def lines_of(geom):
    g = shape(geom)
    return [np.asarray(L.coords)[:, :2] for L in (g.geoms if g.geom_type == "MultiLineString" else [g])]

for f in tr:
    p = f["properties"]
    under = str(p.get("position_par_rapport_au_sol")) == "-1"
    perm = p.get("persistance") == "Permanent"
    big = p.get("nom") == "La Sèvre Nantaise"
    for xy in lines_of(f["geometry"]):
        if under:
            ax.plot(xy[:, 0], xy[:, 1], color=AMB_CORE, lw=3.6, ls=(0, (0.1, 2.0)), dash_capstyle="round", alpha=0.95, zorder=6)
            ax.plot(xy[:, 0], xy[:, 1], color=AMB, lw=14, alpha=0.14, zorder=5)
        elif perm:
            glow_line(xy, 7.5 if big else 4.2, z=7)
        else:
            glow_line(xy, 3.8, color=AMB, core=AMB_CORE, z=6, strength=1.5)
for f in osm:
    for xy in lines_of(f["geometry"]):
        glow_line(xy, 3.4, color=AMB, core=AMB_CORE, z=6, strength=1.4)

# ---------------- noms (capitales espacées, le long du tracé)
inner = B.buffer(-120)
def spaced(t): return "  ".join(" ".join(w) for w in t.upper().split(" "))
named = {}
for f in tr + osm:
    n = f["properties"].get("nom")
    if n:
        for xy in lines_of(f["geometry"]):
            named.setdefault(n, []).append(LineString(xy))
LABEL = {"L'Ilette": [0.35, 0.78], "Ruisseau du Jaunais": [0.5], "La Sèvre Nantaise": [0.45]}
for n, ls_ in named.items():
    u = unary_union(ls_).intersection(inner)
    m = linemerge(u) if u.geom_type == "MultiLineString" else u
    parts = [q for q in (m.geoms if hasattr(m, "geoms") else [m]) if q.geom_type == "LineString" and q.length > 300]
    if not parts: continue
    L = max(parts, key=lambda q: q.length)
    for fr in LABEL.get(n, [0.5]):
        s = L.length * fr; pnt = L.interpolate(s)
        a_ = L.interpolate(max(s - 120, 0)); b_ = L.interpolate(min(s + 120, L.length))
        ang = np.degrees(np.arctan2(b_.y - a_.y, b_.x - a_.x))
        ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
        off = 38 if n != "La Sèvre Nantaise" else 0
        nx, ny = -np.sin(np.radians(ang)) * off, np.cos(np.radians(ang)) * off
        ax.text(pnt.x + nx, pnt.y + ny, spaced(n), rotation=ang, rotation_mode="anchor", ha="center",
                va="bottom" if off else "center", fontsize=15 if n != "La Sèvre Nantaise" else 19,
                color=AMB_CORE if n == "Ruisseau du Jaunais" else "white",
                fontweight="demibold", alpha=0.95, zorder=12, transform_rotates_text=True,
                path_effects=[pe.withStroke(linewidth=4, foreground=INK, alpha=0.55)])

# ---------------- rus temporaires sans nom : étiquette descriptive + cours d'eau récepteur
recv = {n: unary_union(v) for n, v in named.items()}
short = {"La Sèvre Nantaise": "la Sèvre", "L'Ilette": "l'Ilette", "Ruisseau du Jaunais": "le Jaunais"}
unn = [LineString(xy) for f in tr if not f["properties"].get("nom") and str(f["properties"].get("position_par_rapport_au_sol")) != "-1"
       for xy in lines_of(f["geometry"])]
u = unary_union(unn)
comps = list(u.geoms) if hasattr(u, "geoms") else [u]
# regroupe les tronçons qui se touchent
groups_, used = [], set()
for i, c in enumerate(comps):
    if i in used: continue
    grp = [c]; used.add(i); changed = True
    while changed:
        changed = False
        gu = unary_union(grp).buffer(3)
        for j, d in enumerate(comps):
            if j not in used and gu.intersects(d):
                grp.append(d); used.add(j); changed = True
    groups_.append(unary_union(grp))
k = 0
for gg in sorted(groups_, key=lambda g_: -g_.length):
    gi = gg.intersection(inner)
    if gi.is_empty or gi.length < 120: continue
    mg = linemerge(gi) if gi.geom_type == "MultiLineString" else gi
    L = max(mg.geoms, key=lambda q: q.length) if hasattr(mg, "geoms") else mg
    if L.length < 110: continue
    dest = min(recv.items(), key=lambda kv: kv[1].distance(gg))
    dd = dest[1].distance(gg)
    if dest[0] == "Ruisseau du Jaunais" and dd < 5:
        continue                                            # prolongement du Jaunais : déjà nommé
    txt = "ru temporaire" + (f" · vers {short.get(dest[0], dest[0])}" if dd < 40 else "")
    s_ = L.length * 0.5; pnt = L.interpolate(s_)
    a_ = L.interpolate(max(s_ - 70, 0)); b_ = L.interpolate(min(s_ + 70, L.length))
    ang = np.degrees(np.arctan2(b_.y - a_.y, b_.x - a_.x)); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
    nx, ny = -np.sin(np.radians(ang)) * 22, np.cos(np.radians(ang)) * 22
    ax.text(pnt.x + nx, pnt.y + ny, txt, rotation=ang, rotation_mode="anchor", ha="center", va="bottom", fontsize=11.5,
            style="italic", color=AMB_CORE, alpha=0.95, zorder=12, transform_rotates_text=True,
            path_effects=[pe.withStroke(linewidth=3.5, foreground=INK, alpha=0.6)])
    k += 1
print("rus temporaires étiquetés :", k)

# ---------------- repère la Blordière
x, y = BLORD
for rr, al in ((70, 0.10), (45, 0.25)):
    ax.add_patch(plt.Circle((x, y), rr, color="white", alpha=al, zorder=13, lw=0))
ax.add_patch(plt.Circle((x, y), 22, fc=INK, ec="white", lw=3, zorder=14))
ax.text(x + 110, y + 10, "L A   B L O R D I È R E", fontsize=17, color="white", fontweight="bold", va="center",
        zorder=14, path_effects=[pe.withStroke(linewidth=5, foreground=INK, alpha=0.6)])

ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1)

# ---------------- bandeau bas
bh = 1 - map_h / H_IN
grad = np.linspace(0, 1, 256)[:, None]
gx = fig.add_axes([0, bh, 1, 0.07]); gx.set_axis_off()   # fondu photo → bandeau
gx.imshow(np.dstack([np.full((256, 1, 3), matplotlib.colors.to_rgb(INK)), (grad ** 1.6)[:, :, None]]),
          aspect="auto", extent=(0, 1, 0, 1), zorder=20)
F = lambda **k: dict(color="white", **k)
fig.text(0.06, bh - 0.022, "L A   B L O R D I È R E", fontsize=92, fontweight="bold", **F(va="top"))
fig.text(0.062, bh - 0.085, "R E Z É   ·   L E S   C H E M I N S   D E   L ' E A U", fontsize=27, alpha=0.75, **F(va="top"))
fig.text(0.062, bh - 0.108, "47.1798° N   ·   1.5340° O", fontsize=20, alpha=0.5, **F(va="top"))

# légende épurée
lx, ly = 0.062, bh - 0.140
items = [("Cours d'eau permanent", dict(lw=4.2), GLOW), ("Ruisseau temporaire", dict(lw=3.8, color=AMB_CORE), AMB),
         ("Ruisseau busé (souterrain)", dict(lw=3.6, ls=(0, (0.1, 2.0)), color=AMB_CORE), False),
         ("Axe d'écoulement dès 1 ha (LiDAR 2 m)", dict(lw=1.2, color=MID, alpha=0.8), False)]
lax = fig.add_axes([0, 0, 1, bh], facecolor="none"); lax.set_axis_off(); lax.set_xlim(0, 1); lax.set_ylim(0, bh)
for i, (t, kw, gl) in enumerate(items):
    xx = lx + (i % 2) * 0.47; yy_ = ly - (i // 2) * 0.022
    if gl:
        for w, al in ((kw["lw"] * 5, 0.10), (kw["lw"] * 2.5, 0.30)):
            lax.plot([xx, xx + 0.06], [yy_, yy_], color=gl, lw=w, alpha=al, solid_capstyle="round")
    k = dict(color=CORE); k.update(kw)
    lax.plot([xx, xx + 0.06], [yy_, yy_], solid_capstyle="round", dash_capstyle="round", **k)
    lax.text(xx + 0.08, yy_, t, fontsize=19, color="white", alpha=0.85, va="center")

# échelle + nord
sx = 0.70; sy = bh - 0.112
m_per_ax = (X1 - X0)                                   # 1.0 de largeur figure = largeur carte
L500 = 500 / m_per_ax
lax.plot([sx, sx + L500], [sy, sy], color="white", lw=2.5)
for t_, xx in (("0", sx), ("250", sx + L500 / 2), ("500 m", sx + L500)):
    lax.plot([xx, xx], [sy - 0.003, sy + 0.003], color="white", lw=2)
    lax.text(xx, sy + 0.008, t_, fontsize=15, color="white", alpha=0.7, ha="center")
lax.annotate("", xy=(0.93, bh - 0.025), xytext=(0.93, bh - 0.07), arrowprops=dict(arrowstyle="-|>", color="white", lw=2.5, mutation_scale=30))
lax.text(0.93, bh - 0.085, "N", color="white", fontsize=22, ha="center", fontweight="bold")
fig.text(0.94, 0.008, "Photographie aérienne IGN BD ORTHO® · Cours d'eau IGN BD TOPO® & © OpenStreetMap · "
         "Axes d'écoulement calculés sur LiDAR HD (IGN) · Les petits rus n'ont pas de nom officiel", fontsize=11, color="white", alpha=0.45, ha="right")

fig.savefig(OUT + ".png", dpi=DPI, facecolor=INK)
fig.savefig(OUT + ".pdf", facecolor=INK)
im = Image.open(OUT + ".png").convert("RGB"); print("ok", im.size)
im.resize((1600, int(1600 * im.size[1] / im.size[0])), Image.LANCZOS).save(OUT + "_apercu.jpg", quality=88)
