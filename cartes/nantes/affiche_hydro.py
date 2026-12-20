"""Affiches « Les chemins de l'eau » : cours d'eau lumineux sur photo aérienne assombrie.

    python cartes/nantes/affiche_hydro.py blordiere     # 50 × 70 cm portrait, quartier de la Blordière
    python cartes/nantes/affiche_hydro.py sud_loire     # 100 × 70 cm paysage, toute la zone analysée (16 × 14 km)

Couleurs : cyan = cours d'eau permanent, ambre = ruisseau temporaire, pointillé ambre = busé,
bleu discret = axes d'écoulement calculés sur le LiDAR.
Pour une nouvelle zone (ex. Nantes Métropole), ajouter une entrée dans ZONES.
"""
import json, sys
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import matplotlib.font_manager as fm
from matplotlib.collections import LineCollection
from PIL import Image
from pyproj import Transformer
from shapely.geometry import shape, box, LineString
from shapely.ops import linemerge, unary_union

Image.MAX_IMAGE_PIXELS = None
fm.fontManager.addfont("/System/Library/Fonts/Avenir Next.ttc")
plt.rcParams["font.family"] = "Avenir Next"

GLOW = "#3b82f6"; CORE = "#eff6ff"; MID = "#93c5fd"; INK = "#0b1220"   # eau permanente : bleu franc
from matplotlib.colors import LinearSegmentedColormap
RUN = LinearSegmentedColormap.from_list("ruissellement", ["#134e4a", "#0f766e", "#14b8a6", "#2dd4bf", "#5eead4"])
RUN_GLOW = "#14b8a6"                                         # écoulement de la pluie : turquoise, s'éclaircit en aval
AMB = "#f59e0b"; AMB_CORE = "#fde68a"

ZONES = {
    "blordiere": dict(
        layout="band", size_cm=(50, 70), mapfrac=0.80, cy=6685200,
        bbox=json.load(open("data/blordiere/meta.json"))["bbox_l93"],
        ortho="data/blordiere/ortho_30cm.jpg", talwegs="data/blordiere/talwegs_2m.geojson", tal_min=0.01,
        tal_label="Écoulement de la pluie : du filet (1 ha) au vallon (1 km²)",
        lw=1.0, font=1.0, label_rus=True, scalebar=(500, "m"),
        labels={"L'Ilette": [0.35, 0.78], "Ruisseau du Jaunais": [0.5], "La Sèvre Nantaise": [0.45]},
        title="L A   B L O R D I È R E", subtitle="R E Z É   ·   L E S   C H E M I N S   D E   L ' E A U",
        out="out/affiche_blordiere"),
    "sud_loire": dict(
        layout="side", size_cm=(100, 70), mapfrac=0.80,
        bbox=json.load(open("data/ext/meta.json"))["bbox_l93"],
        ortho="data/ext/ortho_1m.jpg", talwegs="data/ext/talwegs.geojson", tal_min=0.03,
        tal_label="Écoulement de la pluie : du filet (3 ha) au vallon (1 km²)",
        lw=0.55, font=0.8, label_rus=False, scalebar=(2, "km"), labels={},
        title=["N A N T E S", "S U D - L O I R E"],
        subtitle="L E S   C H E M I N S   D E   L ' E A U",
        towns="Nantes · Rezé · Bouguenais · Saint-Sébastien-sur-Loire\nVertou · Basse-Goulaine · Saint-Aignan-Grandlieu",
        out="out/affiche_sud_loire"),
}
Z = ZONES[sys.argv[1] if len(sys.argv) > 1 else "blordiere"]
S, FS = Z["lw"], Z["font"]

# ---------------- cadrage
X0, Y0, X1, Y1 = Z["bbox"]
OX0, OY0, OX1, OY1 = X0, Y0, X1, Y1
W_CM, H_CM = Z["size_cm"]
W_IN, H_IN, DPI = W_CM / 2.54, H_CM / 2.54, 300
if Z["layout"] == "band":                                   # carte en haut, bandeau en bas
    map_rect = [0, 1 - Z["mapfrac"], 1, Z["mapfrac"]]
    _h = (X1 - X0) * (H_CM * Z["mapfrac"]) / W_CM
    Y0, Y1 = Z["cy"] - _h / 2, Z["cy"] + _h / 2
else:                                                       # carte à gauche, panneau à droite
    map_rect = [0, 0, Z["mapfrac"], 1]
    _w = (Y1 - Y0) * (W_CM * Z["mapfrac"]) / H_CM
    cx = (X0 + X1) / 2; X0, X1 = cx - _w / 2, cx + _w / 2
B = box(X0, Y0, X1, Y1)
MPP = (X1 - X0) / (W_IN * map_rect[2] * 72)                 # mètres par point typographique

fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI, facecolor=INK)
ax = fig.add_axes(map_rect); ax.set_axis_off()

# ---------------- photo : désaturée, assombrie, teinte froide, vignettage
print("photo…")
im = Image.open(Z["ortho"])
target_w = int(W_IN * map_rect[2] * DPI * 1.2)              # inutile de garder plus fin que l'impression
if im.size[0] > target_w * 1.3:
    im = im.resize((target_w, int(target_w * im.size[1] / im.size[0])), Image.LANCZOS)
a = np.asarray(im).astype("f4") / 255
g = a.mean(-1, keepdims=True)
a = 0.30 * a + 0.70 * g
a = np.clip((a - 0.5) * 1.15 + 0.5, 0, 1)
a = a * np.array([0.50, 0.56, 0.64], dtype="f4")
yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype("f4")
r = np.hypot((xx / a.shape[1] - 0.5) * 1.2, (yy / a.shape[0] - 0.45))
a *= (1 - 0.55 * np.clip(r - 0.25, 0, 1) ** 1.4)[..., None]
ax.imshow(a, extent=(OX0, OX1, OY0, OY1), interpolation="lanczos", zorder=0)
del a, xx, yy, r, g

# ---------------- données
NORM = {"L'Erdre/Canal de Nantes à Brest": "L'Erdre"}
def nom(f):
    n = f["properties"].get("nom"); return NORM.get(n, n)
BB = B.buffer(200)
tr = [f for f in json.load(open("data/ext/troncons_nommes.geojson"))["features"]
      if f["geometry"] and shape(f["geometry"]).intersects(BB)]
osm = [f for f in json.load(open("data/ext/osm_complements.geojson"))["features"]
       if shape(f["geometry"]).intersects(BB)]
surf = [f for f in json.load(open("data/ext/surfaces_hydro.geojson"))["features"]
        if f["geometry"] and shape(f["geometry"]).intersects(BB)]
tal = [f for f in json.load(open(Z["talwegs"]))["features"] if shape(f["geometry"]).intersects(BB)]


def glow_line(xy, core_w, color=GLOW, core=CORE, ls="-", z=5, strength=1.0):
    core_w *= S
    for w, al in ((core_w * 9, 0.05), (core_w * 5.5, 0.09), (core_w * 3, 0.18), (core_w * 1.8, 0.35)):
        ax.plot(xy[:, 0], xy[:, 1], color=color, lw=w, alpha=al * strength, solid_capstyle="round",
                solid_joinstyle="round", zorder=z)
    ax.plot(xy[:, 0], xy[:, 1], color=core, lw=core_w, ls=ls, solid_capstyle="round", dash_capstyle="round",
            solid_joinstyle="round", zorder=z + 1)


def lines_of(geom):
    g = shape(geom)
    return [np.asarray(L.coords)[:, :2] for L in (g.geoms if g.geom_type == "MultiLineString" else [g])]


# ---------------- axes d'écoulement (talwegs LiDAR)
print("réseau…")
def run_t(km2):                                             # 0 = filet de 1 ha … 1 = vallon de 1 km²
    return float(np.clip(np.log10(max(km2, 1e-4) / 0.01) / 2, 0, 1))
segs, lws, cols = [], [], []
for f in sorted(tal, key=lambda f: f["properties"]["km2"]):   # les axes majeurs par-dessus
    km2 = f["properties"]["km2"]
    if km2 < Z["tal_min"]: continue
    t = run_t(km2)
    segs.append(np.asarray(f["geometry"]["coordinates"]))
    lws.append((0.8 + 2.2 * t) * max(S, 0.75))
    c = list(RUN(0.15 + 0.85 * t)); c[3] = 0.5 + 0.4 * t; cols.append(c)
ax.add_collection(LineCollection(segs, linewidths=[w * 6 for w in lws], colors=RUN_GLOW, alpha=0.07, zorder=2, capstyle="round"))
ax.add_collection(LineCollection(segs, linewidths=[w * 2.6 for w in lws], colors=RUN_GLOW, alpha=0.16, zorder=2, capstyle="round"))
ax.add_collection(LineCollection(segs, linewidths=lws, colors=cols, zorder=3, capstyle="round", joinstyle="round"))

# ---------------- surfaces en eau
for f in surf:
    gg = shape(f["geometry"])
    for p in (gg.geoms if gg.geom_type == "MultiPolygon" else [gg]):
        x, y = p.exterior.xy
        for lw, al in ((26, 0.05), (12, 0.10), (5, 0.25)):
            ax.plot(x, y, color=GLOW, lw=lw * S, alpha=al, zorder=4)
        ax.fill(x, y, color="#172554", alpha=0.8, zorder=4, lw=0)
        ax.fill(x, y, color=GLOW, alpha=0.22, zorder=4, lw=0)
        ax.plot(x, y, color=MID, lw=1.6 * S, alpha=0.9, zorder=5)

# ---------------- cours d'eau
BIG = {"La Loire", "La Sèvre Nantaise", "L'Erdre"}
perm_votes = {}
for f in tr:
    p = f["properties"]
    under = str(p.get("position_par_rapport_au_sol")) == "-1"
    perm = p.get("persistance") == "Permanent"
    if nom(f): perm_votes.setdefault(nom(f), []).append(perm)
    for xy in lines_of(f["geometry"]):
        if under:
            ax.plot(xy[:, 0], xy[:, 1], color=AMB_CORE, lw=3.6 * S, ls=(0, (0.1, 2.0)), dash_capstyle="round", alpha=0.95, zorder=6)
            ax.plot(xy[:, 0], xy[:, 1], color=AMB, lw=14 * S, alpha=0.14, zorder=5)
        elif perm:
            glow_line(xy, 7.5 if nom(f) in BIG else 4.2, z=7)
        else:
            glow_line(xy, 3.8, color=AMB, core=AMB_CORE, z=6, strength=1.5)
for f in osm:                                               # tracés OSM absents de la BD TOPO
    river = f["properties"].get("waterway") in ("river", "canal")
    if nom(f): perm_votes.setdefault(nom(f), []).append(river)
    for xy in lines_of(f["geometry"]):
        if river: glow_line(xy, 7.5 if nom(f) in BIG else 4.2, z=7)
        else: glow_line(xy, 3.4, color=AMB, core=AMB_CORE, z=6, strength=1.4)
is_perm = {n: np.mean(v) >= 0.5 for n, v in perm_votes.items()}

# ---------------- noms le long du tracé, sans chevauchement
inner = B.buffer(-70 * MPP)
placed = []
def spaced(t): return "  ".join(" ".join(w) for w in t.upper().split(" "))

def place(L, txt, fs, frs, off_pt, fit=1.05, **kw):
    """Pose txt le long de L à la première fraction libre ; renvoie True si posé."""
    tl = len(txt) * 0.62 * fs * MPP                         # longueur approx. du texte (m)
    if L.length < tl * fit: return False
    for fr in frs:
        s = np.clip(L.length * fr, tl / 2, L.length - tl / 2); pnt = L.interpolate(s)
        a_ = L.interpolate(max(s - tl / 2, 0)); b_ = L.interpolate(min(s + tl / 2, L.length))
        ang = np.degrees(np.arctan2(b_.y - a_.y, b_.x - a_.x))
        ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
        off = off_pt * MPP
        nx, ny = -np.sin(np.radians(ang)) * off, np.cos(np.radians(ang)) * off
        dx, dy = np.cos(np.radians(ang)) * tl / 2, np.sin(np.radians(ang)) * tl / 2
        cx_, cy_ = pnt.x + nx + (-np.sin(np.radians(ang)) * fs * MPP * 0.5 if off else 0), pnt.y + ny + (np.cos(np.radians(ang)) * fs * MPP * 0.5 if off else 0)
        fp = LineString([(cx_ - dx, cy_ - dy), (cx_ + dx, cy_ + dy)]).buffer(fs * MPP * 0.75)
        if not inner.contains(fp) or any(fp.intersects(q) for q in placed): continue
        placed.append(fp)
        ax.text(pnt.x + nx, pnt.y + ny, txt, rotation=ang, rotation_mode="anchor", ha="center",
                va="bottom" if off else "center", fontsize=fs, zorder=12, transform_rotates_text=True, **kw)
        return True
    return False

named = {}
for f in tr + osm:
    if nom(f):
        for xy in lines_of(f["geometry"]):
            named.setdefault(nom(f), []).append(LineString(xy))
order = sorted(named, key=lambda n: (n not in BIG, -unary_union(named[n]).length))
for n in order:
    u = unary_union(named[n]).intersection(inner)
    if u.is_empty: continue
    m = linemerge(u) if u.geom_type == "MultiLineString" else u
    parts = sorted([q for q in (m.geoms if hasattr(m, "geoms") else [m]) if q.geom_type == "LineString"],
                   key=lambda q: -q.length)
    if not parts: continue
    big = n == "La Loire" or (n in BIG and S >= 1)
    fs = (19 if big else 15) if S >= 1 else (24 if n == "La Loire" else 15 if n in BIG else 11.5)
    col = "white" if is_perm.get(n, True) else AMB_CORE
    kw = dict(color=col, fontweight="demibold", alpha=0.95,
              path_effects=[pe.withStroke(linewidth=4, foreground=INK, alpha=0.55)])
    off = 0 if big else 22
    frs = Z["labels"].get(n)
    n_lab = 0
    for L in parts[:3]:                                      # plusieurs étiquettes pour les longs cours d'eau
        want = frs or ([0.25, 0.75] if L.length > 7000 and n_lab == 0 else [0.5, 0.35, 0.65, 0.2, 0.8])
        if frs:
            for fr in frs: n_lab += place(L, spaced(n), fs, [fr, fr - 0.1, fr + 0.1], off, **kw)
            break
        for fr in want:
            ok = place(L, spaced(n), fs, [fr, fr - 0.08, fr + 0.08], off, **kw) or \
                 place(L, n, fs, [fr, fr - 0.08, fr + 0.08], off, **kw)
            n_lab += ok
            if ok and L.length <= 7000: break
        if n_lab and L.length < 4000: break
print("cours d'eau nommés étiquetés :", sum(1 for _ in placed))

# ---------------- rus sans nom : étiquette descriptive (échelle quartier seulement)
if Z["label_rus"]:
    recv = {n: unary_union(v) for n, v in named.items()}
    short = {"La Sèvre Nantaise": "la Sèvre", "L'Ilette": "l'Ilette", "Ruisseau du Jaunais": "le Jaunais"}
    unn = [LineString(xy) for f in tr if not nom(f) and str(f["properties"].get("position_par_rapport_au_sol")) != "-1"
           for xy in lines_of(f["geometry"])]
    u = unary_union(unn)
    comps = list(u.geoms) if hasattr(u, "geoms") else [u]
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
        dest = min(recv.items(), key=lambda kv: kv[1].distance(gg)); dd = dest[1].distance(gg)
        if dest[0] == "Ruisseau du Jaunais" and dd < 5: continue
        txt = "ru temporaire" + (f" · vers {short.get(dest[0], dest[0])}" if dd < 40 else "")
        kw = dict(style="italic", color=AMB_CORE, alpha=0.95, path_effects=[pe.withStroke(linewidth=3.5, foreground=INK, alpha=0.6)])
        k += place(L, txt, 11.5, [0.5, 0.35, 0.65], 13, fit=0.55, **kw) or place(L, "ru temporaire", 11.5, [0.5, 0.3, 0.7], 13, fit=0.45, **kw)
    print("rus temporaires étiquetés :", k)

ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1)

# ---------------- habillage
lat, lon = Transformer.from_crs(2154, 4326).transform((X0 + X1) / 2, (Y0 + Y1) / 2)
coord = f"{lat:.4f}° N   ·   {abs(lon):.4f}° O"
items = [("Cours d'eau permanent", dict(lw=4.2), GLOW), ("Ruisseau temporaire", dict(lw=3.8, color=AMB_CORE), AMB),
         ("Ruisseau busé (souterrain)", dict(lw=3.6, ls=(0, (0.1, 2.0)), color=AMB_CORE), False),
         (Z["tal_label"], dict(lw=1.6, ramp=True), False)]
credits = ["Photographie aérienne IGN BD ORTHO® · Cours d'eau IGN BD TOPO® & © OpenStreetMap",
           "Axes d'écoulement calculés sur LiDAR HD (IGN) · Les petits rus n'ont pas de nom officiel"]
lax = fig.add_axes([0, 0, 1, 1], facecolor="none"); lax.set_axis_off(); lax.set_xlim(0, 1); lax.set_ylim(0, 1)
lax.set_zorder(30)
aspect = H_CM / W_CM                                        # 1 unité verticale = aspect × unité horizontale

def legend_item(xx, yy_, label, kw, gl, fs, L=0.06):
    gap = 0.02 if L >= 0.05 else 0.01
    if kw.get("ramp"):                                       # dégradé : du filet (amont) au vallon (aval)
        n_ = 24
        for i in range(n_):
            t = i / (n_ - 1)
            lax.plot([xx + L * i / n_, xx + L * (i + 1) / n_], [yy_, yy_], color=RUN(0.15 + 0.85 * t),
                     lw=0.9 + 3.2 * t, solid_capstyle="butt")
    else:
        if gl:
            for w, al in ((kw["lw"] * 5, 0.10), (kw["lw"] * 2.5, 0.30)):
                lax.plot([xx, xx + L], [yy_, yy_], color=gl, lw=w, alpha=al, solid_capstyle="round")
        k = dict(color=CORE); k.update(kw)
        lax.plot([xx, xx + L], [yy_, yy_], solid_capstyle="round", dash_capstyle="round", **k)
    lax.text(xx + L + gap, yy_, label, fontsize=fs, color="white", alpha=0.85, va="center")

def scalebar(sx, sy, width_frac_per_m, fs):
    v, unit = Z["scalebar"]; m = v * (1000 if unit == "km" else 1)
    Ls = m * width_frac_per_m
    lax.plot([sx, sx + Ls], [sy, sy], color="white", lw=2.5)
    for t_, xx in (("0", sx), (f"{v / 2:g}", sx + Ls / 2), (f"{v} {unit}", sx + Ls)):
        lax.plot([xx, xx], [sy - 0.003, sy + 0.003], color="white", lw=2)
        lax.text(xx, sy + 0.008, t_, fontsize=15, color="white", alpha=0.7, ha="center")

def north(x, ytop, ybot):
    lax.annotate("", xy=(x, ytop), xytext=(x, ybot), arrowprops=dict(arrowstyle="-|>", color="white", lw=2.5, mutation_scale=30))
    lax.text(x, ybot - 0.015, "N", color="white", fontsize=22, ha="center", fontweight="bold", va="top")

if Z["layout"] == "band":
    bh = 1 - Z["mapfrac"]
    grad = np.linspace(0, 1, 256)[:, None]
    gx = fig.add_axes([0, bh, 1, 0.07]); gx.set_axis_off(); gx.set_zorder(20)
    gx.imshow(np.dstack([np.full((256, 1, 3), matplotlib.colors.to_rgb(INK)), (grad ** 1.6)[:, :, None]]),
              aspect="auto", extent=(0, 1, 0, 1))
    lax.text(0.06, bh - 0.022, Z["title"], fontsize=92, fontweight="bold", color="white", va="top")
    lax.text(0.062, bh - 0.085, Z["subtitle"], fontsize=27, alpha=0.75, color="white", va="top")
    lax.text(0.062, bh - 0.108, coord, fontsize=20, alpha=0.5, color="white", va="top")
    for i, (t, kw, gl) in enumerate(items):
        legend_item(0.062 + (i % 2) * 0.47, bh - 0.140 - (i // 2) * 0.022, t, kw, gl, 19)
    scalebar(0.70, bh - 0.112, 1 / (X1 - X0), 15)
    north(0.955, bh - 0.025, bh - 0.07)
    lax.text(0.94, 0.008, "  ·  ".join(credits), fontsize=11, color="white", alpha=0.45, ha="right")
else:
    px = Z["mapfrac"]
    grad = np.linspace(0, 1, 256)[None, :]
    gx = fig.add_axes([px - 0.05, 0, 0.05, 1]); gx.set_axis_off(); gx.set_zorder(20)
    gx.imshow(np.dstack([np.full((1, 256, 3), matplotlib.colors.to_rgb(INK)), (grad ** 1.6)[:, :, None]]),
              aspect="auto", extent=(0, 1, 0, 1))
    lax.add_patch(plt.Rectangle((px, 0), 1 - px, 1, color=INK, zorder=0))
    tx = px + 0.018
    y = 0.93
    for line in Z["title"]:
        lax.text(tx, y, line, fontsize=54, fontweight="bold", color="white", va="top"); y -= 0.085
    lax.text(tx + 0.002, y - 0.005, Z["subtitle"], fontsize=19, alpha=0.75, color="white", va="top")
    lax.text(tx + 0.002, y - 0.045, Z["towns"], fontsize=14, alpha=0.6, color="white", va="top", linespacing=1.6)
    lax.text(tx + 0.002, y - 0.115, coord, fontsize=14, alpha=0.45, color="white", va="top")
    ly = y - 0.20
    for i, (t, kw, gl) in enumerate(items):
        legend_item(tx + 0.002, ly - i * 0.045, t.replace(" : ", " :\n"), kw, gl, 15, L=0.035)
    lax.text(tx + 0.002, ly - 4 * 0.045 + 0.005, "Les ruisseaux sans étiquette n'ont pas de nom officiel.",
             fontsize=12, style="italic", alpha=0.5, color="white", va="top")
    scalebar(tx + 0.002, 0.17, Z["mapfrac"] / (X1 - X0), 15)
    north(1 - 0.035, 0.24, 0.17)
    lax.text(tx + 0.002, 0.035, "\n".join(credits[0].split(" · ") + credits[1].split(" · ")[:1]),
             fontsize=10, color="white", alpha=0.4, va="bottom", linespacing=1.6)

OUT = Z["out"]
fig.savefig(OUT + ".png", dpi=DPI, facecolor=INK)
fig.savefig(OUT + ".pdf", facecolor=INK)
im = Image.open(OUT + ".png").convert("RGB"); print("ok", im.size)
im.resize((1600, int(1600 * im.size[1] / im.size[0])), Image.LANCZOS).save(OUT + "_apercu.jpg", quality=88)
