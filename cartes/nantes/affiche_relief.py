"""Affiches « Les chemins de l'eau », version relief : une seule couleur pour l'eau.

Fond : photo aérienne assombrie × ombrage du MNS LiDAR (bâti, arbres) avec ombres portées
× ombrage du relief (MNT). Par-dessus, seulement les écoulements calculés sur le LiDAR,
de plus en plus épais et lumineux à mesure que l'eau se rassemble, et le nom des cours d'eau.

    python cartes/nantes/affiche_relief.py blordiere | reze | sud_loire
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
from scipy import ndimage
from shapely.geometry import shape, box, LineString
from shapely.ops import linemerge, unary_union

Image.MAX_IMAGE_PIXELS = None
fm.fontManager.addfont("/System/Library/Fonts/Avenir Next.ttc")
plt.rcParams["font.family"] = "Avenir Next"

INK = "#070d18"
WATER = np.array([0.00, 1.00, 0.84])            # l'eau : turquoise vif
WATER_CORE = np.array([0.82, 1.00, 0.96])
PERM, PERM_CORE = "#3b82f6", "#dbeafe"          # eau permanente : bleu
AMB, AMB_CORE = "#f59e0b", "#fde68a"            # ruisseau temporaire : ambre
EX = json.load(open("data/ext/meta.json"))["bbox_l93"]

ZONES = {
    "blordiere": dict(
        size_cm=(50, 70), bbox=(355800, 6683520, 358200, 6686880), mns_bbox=(355800, 6683500, 358200, 6686900), mns_res=0.5,
        ortho=("data/blordiere/ortho_30cm.jpg", (355800, 6683500, 358200, 6686900)),
        talwegs="data/blordiere/talwegs_2m.geojson", tal_min=0.01, lw=1.0, label_rus=True,
        title="LA BLORDIÈRE", sub="REZÉ  ·  LES CHEMINS DE L'EAU", scalebar=(500, "m"), out="out/relief_blordiere",
        lab=dict(perm=17, temp=14, rus=11.5)),
    "reze": dict(
        size_cm=(50, 70), bbox=(351600, 6679900, 358600, 6689700), mns_bbox=(351600, 6679900, 358600, 6689700), mns_res=1.0,
        ortho=("data/ext/ortho_1m.jpg", EX),
        talwegs="data/reze_fin/talwegs_2m.geojson", tal_min=0.01, lw=0.62, label_rus=False,
        title="REZÉ", sub="LES CHEMINS DE L'EAU", scalebar=(1, "km"), out="out/relief_reze",
        lab=dict(perm=14, temp=12.5, big=18)),
    "sud_loire": dict(
        size_cm=(100, 70), bbox=(346000, 6678400, 362000, 6689600), mns_bbox=(346000, 6678400, 362000, 6689600), mns_res=2.0,
        ortho=("data/ext/ortho_1m.jpg", EX),
        talwegs="data/ext/talwegs.geojson", tal_min=0.03, lw=0.6, label_rus=False,
        title="NANTES SUD-LOIRE", sub="LES CHEMINS DE L'EAU", scalebar=(2, "km"), out="out/relief_sud_loire",
        lab=dict(perm=14, temp=12.5, big=24)),
    "grand": dict(                                                  # Sud-Loire agrandie de 5 km de chaque côté
        size_cm=(100, 70), bbox=(341000, 6675100, 367000, 6693300), mns_bbox=(341000, 6673400, 367000, 6694600), mns_res=2.0,
        data="data/grand", ortho=("data/grand/ortho_2m.jpg", (341000, 6673400, 367000, 6694600)),
        talwegs="data/grand/talwegs.geojson", tal_min=0.04, lw=0.5, label_rus=False,
        title="NANTES SUD-LOIRE", sub="GRANDE VUE  ·  LES CHEMINS DE L'EAU", scalebar=(2, "km"), out="out/relief_grand",
        lab=dict(perm=13, temp=11.5, big=26)),
}
ZN = sys.argv[1] if len(sys.argv) > 1 else "blordiere"
Z = ZONES[ZN]
DD = Z.get("data", "data/ext")                                       # dossier des données de la zone
EXZ = json.load(open(f"{DD}/meta.json"))["bbox_l93"]
X0, Y0, X1, Y1 = Z["bbox"]
B = box(X0, Y0, X1, Y1)
W_CM, H_CM = Z["size_cm"]
W_IN, H_IN, DPI = W_CM / 2.54, H_CM / 2.54, 300
MPP = (X1 - X0) / (W_IN * 72)                    # mètres par point typographique
S = Z["lw"]

# =============== fond en relief
print("fond…")
mx0, my0, mx1, my1 = Z["mns_bbox"]; res = Z["mns_res"]
mns = np.load(f"data/mns/{ZN}.npy").astype("f4")
H, W = mns.shape

# photo aérienne recalée sur la grille du MNS
op, (ox0, oy0, ox1, oy1) = Z["ortho"]
im = Image.open(op); sx_ = im.size[0] / (ox1 - ox0); sy_ = im.size[1] / (oy1 - oy0)
im = im.crop((int((mx0 - ox0) * sx_), int((oy1 - my1) * sy_), int((mx1 - ox0) * sx_), int((oy1 - my0) * sy_))).resize((W, H), Image.LANCZOS)
rgb = np.asarray(im).astype("f4") / 255; del im

def hillshade(z, cell, az=315, alt=40, exag=1.0):
    gy, gx = np.gradient(z * exag, cell)
    slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
    az, alt = np.radians(az), np.radians(alt)
    return np.clip(np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect), 0, 1)

# volume du bâti et des arbres : ombrage multi-directionnel
hs = 0.55 * hillshade(mns, res, 315, 40) + 0.25 * hillshade(mns, res, 270, 50) + 0.20 * hillshade(mns, res, 0, 55)
# ombres portées (soleil au nord-ouest, 32° de hauteur)
tanel, step = np.tan(np.radians(32)), res * np.sqrt(2)
sh = np.zeros_like(mns, dtype=bool)
kmax = int(min(45, (mns.max() - mns.min())) / (step * tanel)) + 1
for k in range(1, kmax):
    src = np.full_like(mns, -1e9); src[k:, k:] = mns[:-k, :-k]
    sh |= (src - mns) > k * step * tanel
shadow = 1 - 0.55 * ndimage.gaussian_filter(sh.astype("f4"), 1.2 / res if res < 1 else 0.8)
del sh
# grand relief (MNT lissé, exagéré) : coteaux et vallons
r0, c0 = int((EXZ[3] - my1) / 2), int((mx0 - EXZ[0]) / 2)
mnt = np.load(f"{DD}/mnt_2m.npy", mmap_mode="r")[r0:r0 + int((my1 - my0) / 2), c0:c0 + int((mx1 - mx0) / 2)].astype("f4")
mnt = ndimage.gaussian_filter(mnt, 6)
ths = hillshade(mnt, 2.0, 315, 35, exag=6.0)
ths = np.asarray(Image.fromarray(ths).resize((W, H), Image.BILINEAR))
del mnt

g = rgb.mean(-1, keepdims=True)
base = 0.25 * rgb + 0.75 * g                                    # désaturation
base = np.clip((base - 0.45) * 1.25 + 0.45, 0, 1)
base *= (0.22 + 1.0 * hs)[..., None] * shadow[..., None]         # volume fin (bâti, arbres)
base *= (0.50 + 0.75 * ths)[..., None]                           # grand relief (coteaux, vallons)
base = base ** 1.05 * np.array([0.46, 0.51, 0.62], dtype="f4")   # fond sombre : l'eau en éclair   # étalonnage froid
import os
ECLAIR = bool(os.environ.get("ECLAIR"))
if ECLAIR: Z["out"] += "_eclair"
if os.environ.get("BASEONLY"):
    Image.fromarray((np.clip(base, 0, 1) * 255).astype("uint8")).save(f"out/_base_{ZN}.jpg", quality=85); sys.exit()
# eau à sa vraie largeur : segmentation CoSIA (IGN) de la photo aérienne
eau = np.load(f"data/cosia/{ZN}_eau.npy")[:H, :W].astype(bool)
lab_, n_ = ndimage.label(eau)
sizes = ndimage.sum(eau, lab_, np.arange(1, n_ + 1))
eau = np.isin(lab_, np.nonzero(sizes * res * res >= 30)[0] + 1)   # on ignore piscines et reflets < 30 m²
eau = ndimage.binary_closing(eau, iterations=max(2, int(round(5 / res)))) | eau; del lab_   # referme les jointures de tuiles
eau = ndimage.gaussian_filter(eau.astype("f4"), max(0.8, 1.0 / res)) > 0.5          # berges lissées
m = eau.astype("f4")
near = ndimage.gaussian_filter(m, max(1.5, 4 / res)); far = ndimage.gaussian_filter(m, max(3, 16 / res))
edge = ndimage.gaussian_filter(m - ndimage.binary_erosion(eau, iterations=max(1, int(round(1.2 / res)))).astype("f4"), 0.6)
deep = (WATER * 0.50).astype("f4"); bright = WATER.astype("f4")                         # même lumière que les écoulements
base += (bright * (0.20 * far + 0.28 * near)[..., None]) * (1 - m)[..., None]           # halo sur les berges
dist = ndimage.distance_transform_edt(eau) * res                                          # m depuis la berge
k = np.exp(-dist / 12.0)[..., None]                                                       # clair au bord, profond au milieu
if ECLAIR:   # eau segmentée dans la même surbrillance que les écoulements : halo turquoise, cœur blanc
    base += (bright * (0.35 * far + 0.45 * near)[..., None]) * (1 - m)[..., None]
    c = np.clip(1 - np.exp(-dist / 18.0), 0, 1)[..., None] ** 0.8
    water = (WATER * 0.95).astype("f4") * (1 - c) + WATER_CORE.astype("f4") * (0.55 + 0.4 * c) * c + 0.10 * base
else:
    water = deep * (1 - k) + (WATER * 0.8).astype("f4") * k + 0.30 * base
base = base * (1 - m[..., None]) + water * m[..., None]; del dist, k, water
base = base * (1 - 0.85 * edge[..., None]) + WATER_CORE.astype("f4") * 0.85 * edge[..., None]
del m, near, far, edge, eau
yy, xx = np.mgrid[0:H, 0:W].astype("f4")
rv = np.hypot((xx / W - 0.5) * 1.1, (yy / H - 0.42) * 1.0)
base *= (1 - 0.45 * np.clip(rv - 0.35, 0, 1) ** 1.3)[..., None]
base = np.clip(base, 0, 1)
del rgb, g, hs, shadow, ths, yy, xx, rv

fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI, facecolor=INK)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
ax.imshow(base, extent=(mx0, mx1, my0, my1), interpolation="lanczos", zorder=0)
del base

# =============== données
BB = B.buffer(300)
NORM = {"L'Erdre/Canal de Nantes à Brest": "L'Erdre"}
def nom(f):
    n = f["properties"].get("nom"); return NORM.get(n, n)
tr = [f for f in json.load(open(f"{DD}/troncons_nommes.geojson"))["features"] if f["geometry"] and shape(f["geometry"]).intersects(BB)]
osm = [f for f in json.load(open(f"{DD}/osm_complements.geojson"))["features"] if shape(f["geometry"]).intersects(BB)]
surf = [f for f in json.load(open(f"{DD}/surfaces_hydro.geojson"))["features"] if f["geometry"] and shape(f["geometry"]).intersects(BB)]
tal = [f for f in json.load(open(Z["talwegs"]))["features"] if shape(f["geometry"]).intersects(BB)]

def lines_of(geom):
    g_ = shape(geom)
    return [np.asarray(L.coords)[:, :2] for L in (g_.geoms if g_.geom_type == "MultiLineString" else [g_])]


# =============== écoulements : une couleur, épaisseur et éclat selon la surface drainée
print("écoulements…")
# pas de lignes à travers les grands plans d'eau (Loire, Sèvre) : on les lit sur la photo
from shapely.prepared import prep
big_water = unary_union([q for f in surf for q in [shape(f["geometry"]).buffer(0)] if q.area > 30000]).buffer(-6)
pw = prep(big_water)
def clip_water(coords):
    L = LineString(coords)
    if not pw.intersects(L): return [np.asarray(coords)]
    d = L.difference(big_water)
    return [np.asarray(q.coords) for q in getattr(d, "geoms", [d]) if q.geom_type == "LineString" and q.length > 20]
# cours d'eau identifiés (BD TOPO, OSM) : même ligne organique que l'écoulement, juste plus lumineuse
ident_lines = [LineString(xy) for f in tr + osm for xy in lines_of(f["geometry"]) if len(xy) > 1]
ident = unary_union(ident_lines).buffer(max(9.0, 2.5 * res)) if ident_lines else None
pid = prep(ident) if ident is not None else None
def split_ident(pc):
    Lc = LineString(pc)
    if pid is None or not pid.intersects(Lc): return [(pc, False)]
    out = []
    for g_, flag in ((Lc.intersection(ident), True), (Lc.difference(ident), False)):
        for q in getattr(g_, "geoms", [g_]):
            if q.geom_type == "LineString" and q.length > 4: out.append((np.asarray(q.coords), flag))
    return out
segs, lw_, al_, idf = [], [], [], []
for f in sorted(tal, key=lambda f: f["properties"]["km2"]):
    km2 = f["properties"]["km2"]
    if km2 < Z["tal_min"]: continue
    pieces = clip_water(f["geometry"]["coordinates"])
    if not pieces: continue
    lk = np.log10(max(km2, 1e-4) / 0.01)                     # 0 à 1 ha, 2 à 1 km², 4 à 100 km²
    t = np.clip(lk / 2, 0, 1)
    for pc0 in pieces:
        for pc, flag in split_ident(pc0):
            segs.append(pc); idf.append(flag)
            lw_.append(S * (0.45 + 0.95 * np.clip(lk, 0, 4.2) ** 1.1))
            al_.append(0.30 + 0.55 * t)
lw_, al_, idf = np.array(lw_), np.array(al_), np.array(idf)
# aucun traitement particulier pour les cours d'eau identifiés : un seul réseau organique
def rgba(c, a): return np.column_stack([np.tile(c, (len(a), 1)), a])
for mult, amul in ((7, 0.07), (3.4, 0.18), (1.9, 0.42)):           # halo turquoise
    ax.add_collection(LineCollection(segs, linewidths=lw_ * mult, colors=rgba(WATER, np.clip(al_ * amul, 0, 1)),
                                     zorder=2, capstyle="round", joinstyle="round"))
wmix = np.clip(0.65 + 0.35 * al_, 0, 1)[:, None]     # cœur blanc : éclair
core = WATER[None, :] * (1 - wmix) + WATER_CORE[None, :] * wmix   # cœur plus blanc en aval et sur les cours d'eau
ax.add_collection(LineCollection(segs, linewidths=lw_, colors=np.column_stack([core, np.clip(0.75 + 0.25 * al_, 0, 1)]), zorder=3,
                                 capstyle="round", joinstyle="round"))
print("segments identifiés :", int(idf.sum()), "/", len(idf))
import os
TEXTURE = bool(os.environ.get("TEXTURE"))                       # texture pour la vue 3D : noms drapés, sans habillage

# =============== noms des cours d'eau (permanents en capitales, temporaires en italique)
BIG = {"La Loire", "La Sèvre Nantaise", "L'Erdre"}
inner = B.buffer(-60 * MPP)
bottom_mask = box(X0, Y0, X1, Y0 + (Y1 - Y0) * (0.20 if W_CM < H_CM else 0.24))   # zone du titre et de la légende
placed = [] if TEXTURE else [bottom_mask]
if not TEXTURE:                                                   # emplacement de la mini-carte (haut droite)
    _mw = (12.0 if W_CM < H_CM else 17.0) / W_CM; _mh = _mw * W_CM / H_CM * 0.8
    _fx0, _fy1 = 1 - 3.2 / W_CM - _mw - 0.01, 1 - 2.2 / H_CM + 0.02
    placed.append(box(X0 + _fx0 * (X1 - X0), Y0 + (_fy1 - _mh - 0.03) * (Y1 - Y0), X1, Y1))
def spaced(t): return "  ".join(" ".join(w) for w in t.upper().split(" "))

def place(L, txt, fs, frs, off_pt, fit=1.05, **kw):
    fs = fs * (2.0 if TEXTURE else 1)
    tl = len(txt) * 0.6 * fs * MPP
    if L.length < tl * fit: return False
    for fr in frs:
        s = float(np.clip(L.length * fr, tl / 2, max(L.length - tl / 2, tl / 2)))
        pnt = L.interpolate(s)
        a_ = L.interpolate(max(s - tl / 2, 0)); b_ = L.interpolate(min(s + tl / 2, L.length))
        ang = np.degrees(np.arctan2(b_.y - a_.y, b_.x - a_.x))  # noms le long du cours d'eau
        ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
        rad = np.radians(ang); off = off_pt * MPP
        nx, ny = -np.sin(rad) * off, np.cos(rad) * off
        c_ = (pnt.x + nx - np.sin(rad) * fs * MPP * 0.45, pnt.y + ny + np.cos(rad) * fs * MPP * 0.45)
        dx, dy = np.cos(rad) * tl / 2, np.sin(rad) * tl / 2
        fp = LineString([(c_[0] - dx, c_[1] - dy), (c_[0] + dx, c_[1] + dy)]).buffer(fs * MPP * 0.75)
        if not inner.contains(fp) or any(fp.intersects(q) for q in placed): continue
        placed.append(fp)
        ax.text(pnt.x + nx, pnt.y + ny, txt, rotation=ang, rotation_mode="anchor", ha="center", va="bottom",
                fontsize=fs, zorder=12, transform_rotates_text=True, **kw)
        return True
    return False

named, votes = {}, {}
for f in tr:
    if nom(f):
        votes.setdefault(nom(f), []).append(f["properties"].get("persistance") == "Permanent")
for f in osm:
    if nom(f):
        votes.setdefault(nom(f), []).append(f["properties"].get("waterway") in ("river", "canal"))
for f in tr + osm:
    if nom(f) and f["properties"].get("type_de_bras") != "Secondaire":   # bras principal seulement
        for xy in lines_of(f["geometry"]):
            named.setdefault(nom(f), []).append(LineString(xy))
named_src = {}                                                    # tracés par source : évite les coupures entre BD TOPO et OSM
for src_, fs_ in (("bdtopo", tr), ("osm", osm)):
    for f in fs_:
        if nom(f):
            for xy in lines_of(f["geometry"]):
                named_src.setdefault((nom(f), src_), []).append(LineString(xy))
halo = [pe.withStroke(linewidth=5, foreground=INK, alpha=0.88)]
LABEL_C = "#6fffe6"                                               # couleur de l'eau, éclaircie
lab = Z["lab"]
order = sorted(named, key=lambda n: (n not in BIG, -unary_union(named[n]).length))
nlab = 0; unplaced = []
for n in order:
    u = unary_union(named[n]).intersection(inner)
    if u.is_empty: continue
    m = linemerge(u) if u.geom_type == "MultiLineString" else u
    parts = [q for q in (m.geoms if hasattr(m, "geoms") else [m]) if q.geom_type == "LineString"]
    for src_ in ("bdtopo", "osm"):
        if (n, src_) in named_src:
            us = unary_union(named_src[(n, src_)]).intersection(inner)
            ms = linemerge(us) if us.geom_type == "MultiLineString" else us
            parts += [q for q in getattr(ms, "geoms", [ms]) if q.geom_type == "LineString"]
    parts = sorted(parts, key=lambda q: -q.length)
    perm = np.mean(votes.get(n, [True])) >= 0.5
    if n in BIG and "big" in lab: fs = lab["big"]
    else: fs = lab["perm"] if perm else lab["temp"]
    if perm:
        txt, kw = spaced(n), dict(color=LABEL_C, fontweight="demibold", alpha=0.95, path_effects=halo)
    else:
        txt, kw = n, dict(color=LABEL_C, style="italic", fontweight="medium", alpha=0.95, path_effects=halo)
    done = 0
    for L in parts[:4]:
        frs = [0.25, 0.75] if L.length > 9000 * (MPP / 5) else [0.5, 0.35, 0.65, 0.2, 0.8]
        for fr in frs:
            ok = place(L, txt, fs, [fr, fr - 0.07, fr + 0.07], 9, **kw) or \
                 (perm and place(L, n.upper(), fs, [fr, fr - 0.07, fr + 0.07], 9, **kw))
            done += ok
            if ok and len(frs) > 2: break
        if done and L.length < 4000 * (MPP / 5): break
    if not done:                                                   # petit ru : on accepte un nom plus long que le tracé rectiligne
        for L in parts[:3]:
            if place(L, txt if not perm else n, fs * 0.9, [0.5, 0.35, 0.65, 0.2, 0.8], 9, fit=0.55, **kw): done = 1; break
    if not done: unplaced.append(n)
    nlab += done
print("étiquettes :", nlab, "| non placés :", unplaced)

if Z["label_rus"]:                                               # rus sans nom (échelle quartier)
    short = {"La Sèvre Nantaise": "la Sèvre", "L'Ilette": "l'Ilette", "Ruisseau du Jaunais": "le Jaunais"}
    recv = {n: unary_union(v) for n, v in named.items()}
    unn = unary_union([LineString(xy) for f in tr if not nom(f) for xy in lines_of(f["geometry"])])
    comps = list(unn.geoms) if hasattr(unn, "geoms") else [unn]
    groups_, used = [], set()
    for i, c in enumerate(comps):
        if i in used: continue
        grp = [c]; used.add(i); changed = True
        while changed:
            changed = False; gu = unary_union(grp).buffer(3)
            for j, d in enumerate(comps):
                if j not in used and gu.intersects(d): grp.append(d); used.add(j); changed = True
        groups_.append(unary_union(grp))
    k = 0
    for gg in sorted(groups_, key=lambda g_: -g_.length):
        gi = gg.intersection(inner)
        if gi.is_empty or gi.length < 120: continue
        mg = linemerge(gi) if gi.geom_type == "MultiLineString" else gi
        L = max(mg.geoms, key=lambda q: q.length) if hasattr(mg, "geoms") else mg
        dest = min(recv.items(), key=lambda kv: kv[1].distance(gg)); dd = dest[1].distance(gg)
        if dest[0] == "Ruisseau du Jaunais" and dd < 5: continue
        kw = dict(color=LABEL_C, style="italic", alpha=0.85, path_effects=halo)
        txt = "ru sans nom" + (f" · vers {short.get(dest[0], dest[0])}" if dd < 40 else "")
        k += place(L, txt, lab["rus"], [0.5, 0.35, 0.65], 8, fit=0.55, **kw) or place(L, "ru sans nom", lab["rus"], [0.5, 0.3, 0.7], 8, fit=0.45, **kw)
    print("rus sans nom :", k)

ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1)
if TEXTURE:
    fig.savefig(f"out/_texture_{ZN}{'_eclair' if ECLAIR else ''}.png", dpi=DPI, facecolor=INK); sys.exit()

# =============== habillage : titre en bas à gauche, légende minimale en bas à droite
lax = fig.add_axes([0, 0, 1, 1], facecolor="none"); lax.set_axis_off(); lax.set_xlim(0, 1); lax.set_ylim(0, 1); lax.set_zorder(30)
port = W_CM < H_CM
fade = 0.26 if port else 0.32
yy_ = np.linspace(0, fade, 512)[:, None]; grad = np.clip((fade - yy_) / (fade * 0.65), 0, 1) ** 1.4
lax.imshow(np.dstack([np.full((512, 1, 3), matplotlib.colors.to_rgb(INK)), grad[:, :, None] * 0.96]),
           extent=(0, 1, 0, fade), aspect="auto", origin="lower", zorder=0)
lax.set_xlim(0, 1); lax.set_ylim(0, 1)
u = 1 / H_CM                                                     # 1 cm vertical
ux = 1 / W_CM
mx_ = 3.2 * ux                                                   # marge 3,2 cm
title_fs = (100 if len(Z["title"]) <= 6 else 84) if port else 120
TITLE = " ".join(" ".join(w) for w in Z["title"].split(" "))   # capitales légèrement espacées
lax.text(mx_ - 0.003, 6.3 * u, TITLE, fontsize=title_fs, fontweight="bold", color="white", va="baseline", ha="left")
lax.text(mx_, 4.5 * u, "  ".join(" ".join(w) for w in Z["sub"].split(" ")), fontsize=22 if port else 26, color="white",
         alpha=0.75, va="baseline")
lat, lon = Transformer.from_crs(2154, 4326).transform((X0 + X1) / 2, (Y0 + Y1) / 2)
lax.text(mx_, 3.4 * u, f"{lat:.4f}° N  ·  {abs(lon):.4f}° O", fontsize=14, color="white", alpha=0.45, va="baseline")

# légende minimale, en bas à droite
rx = 1 - mx_                                                     # bord droit
SW = 2.4 * ux                                                    # longueur des échantillons
lx_ = rx - 11.5 * ux
rows = [("Eau libre (photo aérienne, CoSIA)", "eau"), ("Écoulement de la pluie", "flow")]
for i, (txt_, kind) in enumerate(rows):
    yl = (6.9 - i * 1.25) * u
    xs = [lx_, lx_ + SW]
    if kind == "eau":
        lax.add_patch(plt.Rectangle((lx_, yl - 0.32 * u), SW, 0.64 * u, fc=tuple(WATER * 0.55), ec=tuple(WATER_CORE), lw=1.4))
    else:
        n_ = 30
        for k_ in range(n_):
            t = k_ / (n_ - 1); a = 0.22 + 0.55 * t
            if kind == "ident": a = max(a, 0.55) + 0.25
            wm = min(0.65 + 0.35 * a + (0.2 if kind == "ident" else 0), 1)
            x0_, x1_ = lx_ + SW * k_ / n_, lx_ + SW * (k_ + 1) / n_
            lax.plot([x0_, x1_], [yl, yl], color=WATER, lw=(0.7 + 4.5 * t) * 2.6, alpha=min(a * 0.25 * (1.5 if kind == "ident" else 1), 1), solid_capstyle="butt")
            lax.plot([x0_, x1_], [yl, yl], color=WATER * (1 - wm) + WATER_CORE * wm, lw=0.7 + 4.5 * t,
                     alpha=min(0.35 + 0.5 * a, 1), solid_capstyle="butt")
    lax.text(lx_ + SW + 0.8 * ux, yl, txt_, fontsize=15, color="white", alpha=0.88, va="center")
lax.text(lx_ + SW + 0.8 * ux, (6.9 - 1 * 1.25 - 0.6) * u, "du filet à la rivière, calculé sur le LiDAR", fontsize=11,
         color="white", alpha=0.5, va="center", style="italic")
# mini-carte de localisation, en haut à droite
import sys as _s; _s.path.insert(0, "cartes/nantes")
from minicarte import minicarte
mw = (12.0 if port else 17.0) * ux
minicarte(fig, [1 - mx_ - mw, 1 - 2.2 * u - mw * W_CM / H_CM * 0.8, mw, mw * W_CM / H_CM * 0.8], (X0, Y0, X1, Y1),
          tuple(WATER), ink=INK, label_fs=9 if port else 11)
# échelle
v, unit = Z["scalebar"]; meters = v * (1000 if unit == "km" else 1)
Ls = meters / (X1 - X0)
sy = 2.1 * u
lax.plot([rx - Ls, rx], [sy, sy], color="white", lw=1.8, alpha=0.85, solid_capstyle="butt")
for t_, xx in (("0", rx - Ls), (f"{v} {unit}", rx)):
    lax.plot([xx, xx], [sy - 0.15 * u, sy + 0.15 * u], color="white", lw=1.6, alpha=0.85)
lax.text(rx - Ls / 2, sy + 0.35 * u, f"{v} {unit}", fontsize=12.5, color="white", alpha=0.65, ha="center")
# nord
nx_ = rx - Ls - 1.6 * ux
lax.annotate("", xy=(nx_, sy + 1.0 * u), xytext=(nx_, sy - 0.2 * u),
             arrowprops=dict(arrowstyle="-|>", color="white", lw=1.6, mutation_scale=16, alpha=0.85))
lax.text(nx_, sy - 0.65 * u, "N", fontsize=12.5, color="white", alpha=0.75, ha="center", fontweight="bold")
lax.text(rx, 1.1 * u, "Photographie aérienne IGN BD ORTHO® · Eau : CoSIA IGN · Relief et écoulements : LiDAR HD IGN · "
         "Cours d'eau : BD TOPO® IGN & © OpenStreetMap", fontsize=9.5, color="white", alpha=0.38, ha="right")

OUT = Z["out"]
fig.savefig(OUT + ".png", dpi=DPI, facecolor=INK)
fig.savefig(OUT + ".pdf", facecolor=INK, dpi=DPI)
im = Image.open(OUT + ".png").convert("RGB"); print("ok", im.size)
im.resize((1600, int(1600 * im.size[1] / im.size[0])), Image.LANCZOS).save(OUT + "_apercu.jpg", quality=88)
