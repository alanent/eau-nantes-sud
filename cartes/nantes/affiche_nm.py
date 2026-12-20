"""Affiches claires « Les chemins de l'eau » à l'échelle de Nantes Métropole, à plat et en relief.

    python cartes/nantes/affiche_nm.py <zone>             -> out/nm_<zone>.png / .pdf / _apercu.jpg     (affiche à plat)
    TEXTURE=1 python cartes/nantes/affiche_nm.py <zone>   -> out/_texture_nm_<zone>.png                 (carte nue, drapée sur le relief)
    Blender -b --factory-startup -P cartes/nantes/vue_3d.py -- nm_<zone>                                -> out/_3d_nm_<zone>.png
    python cartes/nantes/affiche_nm.py <zone> 3d          -> out/nm_<zone>_3d.png / .pdf / _apercu.jpg  (habillage de la vue en relief)

Zones : nm (la métropole entière), loire, sevre, erdre.
Fond : relief LiDAR HD ombré sur papier clair, bâti BD TOPO en gris. Eau : surfaces en bleu clair, cours d'eau en bleu
(trait plein = permanent, tirets = temporaire), axes de ruissellement calculés sur le LiDAR en bleu fin.
La distinction ne repose jamais sur la couleur seule : style de trait et épaisseur.
"""
import json, os, sys
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import matplotlib.font_manager as fm
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter
from shapely.geometry import shape, box
from shapely.ops import linemerge, unary_union

Image.MAX_IMAGE_PIXELS = None
fm.fontManager.addfont("/System/Library/Fonts/Avenir Next.ttc"); plt.rcParams["font.family"] = "Avenir Next"
D = "data/nm"; EX = json.load(open(f"{D}/meta.json"))["bbox_l93"]
PAPIER = "#f5f2ea"; ENCRE = "#1c2733"; EAU = "#a9cdf0"; RIVE = "#2f6fc4"; COURS = "#1f5fbf"; AXE = "#5b9be6"; BATI = np.array([0.74, 0.72, 0.69])
ZONES = {   # emprise L93, format (cm), pas du fond (m), surface drainée minimale des axes (km²), exagération du relief ombré
    "nm":    dict(bbox=(328000, 6676200, 371200, 6705000), size=(75, 50), pas=4, tal=0.30, k=1.0, titre="NANTES MÉTROPOLE", sous="LES CHEMINS DE L'EAU"),
    "loire": dict(bbox=(348000, 6684000, 362000, 6694000), size=(70, 50), pas=2, tal=0.03, k=1.5, titre="LA LOIRE À NANTES", sous="NANTES MÉTROPOLE  ·  LES CHEMINS DE L'EAU"),
    "sevre": dict(bbox=(355500, 6677500, 369500, 6687500), size=(70, 50), pas=2, tal=0.03, k=1.5, titre="LA SÈVRE NANTAISE", sous="NANTES MÉTROPOLE  ·  LES CHEMINS DE L'EAU"),
    "erdre": dict(bbox=(353000, 6691000, 363000, 6705000), size=(50, 70), pas=2, tal=0.03, k=1.5, titre="L'ERDRE", sous="NANTES MÉTROPOLE  ·  LES CHEMINS DE L'EAU"),
}
FOND = os.environ.get("FOND", "papier")     # papier (relief ombré) · ortho (photo aérienne IGN) · mixte (photo projetée sur le papier)
UNI = os.environ.get("TRAIT") == "uni"         # TRAIT=uni : un seul trait plein pour toute l'eau (rivières, temporaires, ruissellement), carte plus contrastée
MILIEUX = bool(os.environ.get("MILIEUX")) and FOND == "papier"      # MILIEUX=1 : forêts, zones humides et sols perméables teintés dans le fond
SUF = ("" if FOND == "papier" else "_" + FOND) + ("_milieux" if MILIEUX else "") + ("_uni" if UNI else ""); PHOTO = FOND == "ortho"
FORET, HUMIDE, PERMEABLE = np.array([0.60, 0.80, 0.55], "f4"), np.array([0.66, 0.86, 0.88], "f4"), np.array([0.95, 0.96, 0.76], "f4")
RUISS = bool(os.environ.get("RUISS"))          # RUISS=1 : eaux de ruissellement mises en avant (axes trois fois plus fins retenus, traits épaissis, liseré clair)
REVETU = np.array([0.66, 0.65, 0.68], "f4")                 # routes, parkings, sols revêtus : gris neutre, nettement plus sombre que les milieux naturels
if MILIEUX: BATI = np.array([0.43, 0.41, 0.44])             # bâtiments : gris foncé (naturel clair et coloré, artificiel gris et sombre : l'écart se lit aussi sans les teintes)
if UNI: COURS = AXE = RIVE = EAU = "#0f4aa8"          # toute l'eau du même bleu soutenu, surfaces comprises
if PHOTO: COURS, AXE, EAU, RIVE = ("#9fd2ff", "#9fd2ff", "#9fd2ff", "#9fd2ff") if UNI else ("#6fb8ff", "#bfe0ff", "#7fb6ee", "#d9ecff")     # sur la photo, plus sombre : bleus clairs cernés de sombre
ZN = sys.argv[1] if len(sys.argv) > 1 else "nm"; Z = ZONES[ZN]; PLEIN = "plein" in sys.argv[2:]; MODE3D = "3d" in sys.argv[2:] or PLEIN; TEXTURE = bool(os.environ.get("TEXTURE"))
X0, Y0, X1, Y1 = Z["bbox"]; W_CM, H_CM = Z["size"]; DPI = 300; K = Z["k"]; os.makedirs("out", exist_ok=True)
espace = lambda t: "  ".join(" ".join(w) for w in t.upper().split(" "))
halo = lambda w=2.5, c=None: [pe.withStroke(linewidth=w, foreground=c or ("#0b1a2b" if PHOTO else PAPIER))]

STYLE = {   # genre de nom -> style du texte
    "eau":     lambda t: dict(fontsize=t, style="italic", color=("#cfe6ff" if PHOTO else "#17498f"), path_effects=halo(3)),
    "nantes":  lambda t: dict(fontsize=t, weight="demibold", color=("#ffffff" if PHOTO else ENCRE), path_effects=halo(3)),
    "commune": lambda t: dict(fontsize=t, weight="medium", color=("#ffffff" if PHOTO else ENCRE), path_effects=halo(3)),
    "lieu":    lambda t: dict(fontsize=t, color=("#e8eef3" if PHOTO else "#3b4753"), path_effects=halo(2.5)),
    "cours":   lambda t: dict(fontsize=t, style="italic", weight="demibold", color=("#cfe6ff" if PHOTO else "#0c3a7c"), path_effects=halo(3.2)),
}

def cartouche(fig, clair_sur_image=False):
    """Titre, légende, échelle et sources, en bas à gauche."""
    CB, CT = ("#0b1a2b", "#f2f5f8") if PHOTO else (PAPIER, ENCRE)      # cartouche sombre sur la photo, clair sur le papier
    u = 1 / H_CM; ux = 1 / W_CM; a = fig.add_axes([0, 0, 1, 1]); a.set_axis_off(); a.set_xlim(0, 1); a.set_ylim(0, 1)
    x = 2.4 * ux; y = 2.2 * u; wbox = 25.5 * ux; hbox = 8.0 * u
    a.add_patch(Rectangle((x - 0.9 * ux, y - 0.9 * u), wbox, hbox, fc=CB, ec=CT, lw=0.6, alpha=0.93))
    a.text(x, y + 5.75 * u, espace(Z["titre"]), fontsize=30, weight="demibold", color=CT, va="baseline")
    a.text(x, y + 4.75 * u, espace(Z["sous"]), fontsize=11.5, color=(AXE if PHOTO else RIVE), weight="medium", va="baseline")
    yy = y + 3.75 * u; dx = 2.6 * ux
    lignes_leg = ((dict(color=COURS, lw=2.2), "Cours d'eau et chemins de la pluie"), (dict(color=COURS, lw=0.9), "Plus le trait est épais, plus il rassemble d'eau (BD TOPO et relief LiDAR)")) if UNI else (
        (dict(color=COURS, lw=2.2), "Cours d'eau permanent"), (dict(color=COURS, lw=1.6, ls=(0, (4, 2.2))), "Cours d'eau temporaire"),
        (dict(color=AXE, lw=0.9), "Axe de ruissellement : où la pluie se rassemble (calculé sur le relief LiDAR)"))
    for st, lab in lignes_leg:
        a.plot([x, x + dx], [yy, yy], solid_capstyle="round", **st); a.text(x + dx + 0.5 * ux, yy, lab, fontsize=9.5, color=CT, va="center"); yy -= 0.78 * u
    a.add_patch(Rectangle((x, yy - 0.22 * u), dx, 0.44 * u, fc=EAU, ec=RIVE, lw=0.7)); a.text(x + dx + 0.5 * ux, yy, "Fleuve, rivières, lacs et marais en eau", fontsize=9.5, color=CT, va="center")
    a.add_patch(Rectangle((x + 13.5 * ux, yy - 0.22 * u), 1.0 * ux, 0.44 * u, fc=BATI, ec="none")); a.text(x + 15.0 * ux, yy, "Bâtiments", fontsize=9.5, color=CT, va="center")
    if MILIEUX: a.add_patch(Rectangle((x + 17.6 * ux, yy - 0.22 * u), 1.0 * ux, 0.44 * u, fc=REVETU, ec="none")); a.text(x + 19.1 * ux, yy, "Routes, sols revêtus", fontsize=9.5, color=CT, va="center")
    if MILIEUX:
        yy -= 0.78 * u; xx = x
        for fc, hat, lab, dxl in ((FORET, "....", "Forêts, bois", 6.4), (HUMIDE, "-----", "Zones humides", 6.8), (PERMEABLE, None, "Prairies, cultures, sols perméables", 0)):
            a.add_patch(Rectangle((xx, yy - 0.22 * u), 1.6 * ux, 0.44 * u, fc=fc, ec="#5f6b63", lw=0.4, hatch=hat)); a.text(xx + 2.0 * ux, yy, lab, fontsize=9.5, color=CT, va="center"); xx += dxl * ux
    if not MODE3D:
        km = next(v for v in (5, 2, 1) if v * 1000 / (X1 - X0) < 0.12); L = km * 1000 / (X1 - X0); xs = x + wbox - 2.2 * ux - L; ys = y + 3.55 * u
        a.plot([xs, xs + L], [ys, ys], color=CT, lw=1.4); [a.plot([q, q], [ys, ys + 0.18 * u], color=CT, lw=1.4) for q in (xs, xs + L)]
        a.text(xs + L / 2, ys + 0.3 * u, f"{km} km", fontsize=9.5, color=CT, ha="center")
    a.text(x, y + 0.05 * u, "Sources : IGN LiDAR HD (relief), BD TOPO (eau, bâti)" + (", BD ORTHO (photo aérienne)" if FOND != "papier" else "") + (", CoSIA (sols)" if MILIEUX else "") + ", calcul des écoulements D8 au pas de 4 m. Carte indicative."
           + (f"  Relief exagéré {EXAG3D:g} fois." if MODE3D else ""), fontsize=7.6, color=("#aebccb" if PHOTO else "#55606b"), va="baseline")

def sauver(fig, nom):
    fig.savefig(f"out/{nom}.png", dpi=DPI, facecolor=fig.get_facecolor()); fig.savefig(f"out/{nom}.pdf", dpi=DPI, facecolor=fig.get_facecolor())
    im = Image.open(f"out/{nom}.png").convert("RGB"); im.thumbnail((2400, 2400)); im.save(f"out/{nom}_apercu.jpg", quality=88); print("ok", f"out/{nom}.png", flush=True)

# ------------------------------------------------------------------ habillage de la vue en relief
if MODE3D:
    EXAG3D = {"nm": 14, "loire": 8, "sevre": 8, "erdre": 8}[ZN]
    img = np.asarray(Image.open(f"out/_3d_nm_{ZN}{SUF}{'_plein' if PLEIN else ''}.png").convert("RGB"))
    fig = plt.figure(figsize=(W_CM / 2.54, H_CM / 2.54), dpi=DPI, facecolor=PAPIER); ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    ax.imshow(img, extent=(0, 1, 0, 1), aspect="auto", interpolation="lanczos"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    if PLEIN:    # noms posés à plat aux positions calculées par Blender ; ceux qui tombent sous le cartouche ou au bord sont omis
        from shapely.affinity import rotate
        G = 1.25; posés = []; faits = set(); CX, CY = (2.4 + 25.5) / W_CM, (2.2 + 8.0) / H_CM
        for l in sorted(json.load(open(f"out/_3d_nm_{ZN}{SUF}_plein.json")), key=lambda l: (l["g"] == "cours", -l["s"])):      # tri stable : les places candidates d'un cours d'eau restent dans l'ordre
            if l["g"] == "cours": l["s"] *= 1.28                    # noms des cours d'eau grossis : ils doivent se lire sur l'affiche entière
            u, v = l["u"], l["v"]; hl = len(l["t"]) * l["s"] * G * 0.0185; hh = l["s"] * G * 0.0353 * 0.62      # demi-longueur et demi-hauteur du texte (cm)
            if l["g"] == "eau" and u < CX and v < CY: u, v = CX + (hl + 0.8) / W_CM, max(v, 0.055)      # grand plan d'eau caché par le cartouche (lac de Grand-Lieu) : nom glissé à droite, sur l'eau visible
            if l["t"] in faits or not (0.03 < u < 0.97 and 0.03 < v < 0.965) or (u < CX + 0.01 and v < CY + 0.012): continue
            ang = np.degrees(np.arctan2((l["bv"] - l["av"]) * H_CM, (l["bu"] - l["au"]) * W_CM)); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
            r = rotate(box(u * W_CM - hl, v * H_CM - hh, u * W_CM + hl, v * H_CM + hh), ang).buffer(0.12)      # emprise réelle du texte, tournée
            if not box(0.8, 0.8, W_CM - 0.8, H_CM - 0.8).contains(r) or r.intersects(box(0, 0, CX * W_CM, CY * H_CM)) or any(r.intersects(q) for q in posés): continue
            ax.text(u, v, l["t"], ha="center", va="center", rotation=ang, rotation_mode="anchor", zorder=9, **STYLE[l["g"]](l["s"] * G)); posés.append(r); faits.add(l["t"])
        print(len(faits), "noms écrits, dont", sum(1 for l in json.load(open(f"out/_3d_nm_{ZN}{SUF}_plein.json")) if l["g"] == "cours" and l["t"] in faits) and len({l["t"] for l in json.load(open(f"out/_3d_nm_{ZN}{SUF}_plein.json")) if l["g"] == "cours" and l["t"] in faits}), "cours d'eau", flush=True)
    cartouche(fig); sauver(fig, f"nm_{ZN}{SUF}_{'plein' if PLEIN else '3d'}"); sys.exit()

# ------------------------------------------------------------------ fond : relief ombré sur papier, bâti
P = Z["pas"]; H, W = int((Y1 - Y0) / P), int((X1 - X0) / P); tr = from_origin(X0, Y1, P, P)
m2 = np.load(f"{D}/mnt_2m.npy", mmap_mode="r"); r0, c0, k = int((EX[3] - Y1) / 2), int((X0 - EX[0]) / 2), P // 2
z = np.empty((H, W), "f4")
for i in range(0, H, 500):
    b = np.array(m2[r0 + i * k:r0 + min(i + 500, H) * k, c0:c0 + W * k], "f4"); b[b < -50] = np.nan
    with np.errstate(all="ignore"): z[i:i + 500] = np.nanmean(b.reshape(-1, k, W, k), (1, 3)) if k > 1 else b
z = np.nan_to_num(z, nan=0.0); z = np.clip(z, -3, None)
def ombre(z, az, alt=45, ex=6.0):
    gy, gx = np.gradient(z * ex, P); a, e = np.radians(360 - az + 90), np.radians(alt)
    sl = np.pi / 2 - np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gy, gx)
    return np.sin(e) * np.sin(sl) + np.cos(e) * np.cos(sl) * np.cos(a - asp)
zs = gaussian_filter(z, 0.8)
hs = 0.6 * ombre(zs, 315) + 0.25 * ombre(zs, 270) + 0.15 * ombre(gaussian_filter(z, 6), 315, ex=10)      # éclairage du nord-ouest + modelé large
hs = np.clip((hs - np.sin(np.radians(45))) * 1.6, -0.5, 0.35)
papier = np.array(matplotlib.colors.to_rgb(PAPIER), "f4")
teinte = np.clip((z - 2) / 70, 0, 1)[..., None]                                # plus on monte, plus le papier est chaud
base = (papier * (1 - 0.10 * teinte) + np.array([0.02, 0.0, -0.03], "f4") * teinte) * (1 + (0.85 if UNI else 0.55) * hs[..., None])
del zs
if MILIEUX:
    # occupation du sol CoSIA (4 m) : 0 sol nu, 1 imperméable, 2 bâti, 3 eau, 4 arbres, 5 herbe, 6 cultures. Zones humides : OpenStreetMap + marais de la BD TOPO.
    co = np.load(f"{D}/cosia_4m.npy", mmap_mode="r"); yy_, xx_ = np.mgrid[0:H, 0:W]
    cl = np.asarray(co[np.clip(((EX[3] - (Y1 - (yy_ + 0.5) * P)) / 4).astype("i4"), 0, co.shape[0] - 1), np.clip(((X0 + (xx_ + 0.5) * P - EX[0]) / 4).astype("i4"), 0, co.shape[1] - 1)])
    zh = [shape(f["geometry"]) for f in json.load(open(f"{D}/zones_humides.geojson"))["features"]]
    zh += [shape(f["geometry"]).buffer(0) for f in json.load(open(f"{D}/surfaces_hydro.geojson"))["features"] if f["geometry"] and f["properties"].get("nature") == "Marais"]
    hum = rasterize([(g, 1) for g in zh if g.intersects(box(X0, Y0, X1, Y1))], out_shape=(H, W), transform=tr, dtype="uint8").astype(bool); del zh
    doux = lambda m: gaussian_filter(m.astype("f4"), 1.2)[..., None]
    q = max(1, int(round(4 / P)))                                        # motifs : la distinction ne repose pas sur la teinte seule
    points = ((yy_ // q) % 9 < 2) & (((xx_ // q) + 4 * ((yy_ // q) // 9 % 2)) % 9 < 2)       # forêts : semis de points
    traits = ((yy_ // q) % 11 < 2) & (((xx_ // q) + 9 * ((yy_ // q) // 11 % 2)) % 18 < 13)   # zones humides : tirets horizontaux
    del yy_, xx_
    per = doux(((cl == 0) | (cl == 5) | (cl == 6)) & ~hum); base = base * (1 - per) + base * PERMEABLE / papier * per
    fo = doux((cl == 4) & ~hum); base = base * (1 - fo) + base * FORET / papier * fo; base *= 1 - 0.30 * doux(points & (cl == 4) & ~hum)
    rv = doux(((cl == 1) | (cl == 2)) & ~hum); base = base * (1 - rv) + base * REVETU / papier * rv; del rv
    hu = doux(hum); base = base * (1 - hu) + base * HUMIDE / papier * hu; base = base * (1 - 0.55 * doux(traits & hum)) + np.array([0.20, 0.45, 0.62], "f4") * 0.55 * doux(traits & hum)
    del cl, hum, per, fo, hu, points, traits
bat = rasterize(((shape(f["geometry"]), 1) for f in json.load(open(f"{D}/batiments.geojson"))["features"]
                 if f["geometry"] and box(*shape(f["geometry"]).bounds).intersects(box(X0, Y0, X1, Y1))), out_shape=(H, W), transform=tr, dtype="uint8")
ba = gaussian_filter(bat.astype("f4"), 0.5)[..., None] * (0.85 if P <= 2 else 0.7); base = base * (1 - ba) + BATI.astype("f4") * (1 + 0.3 * hs[..., None]) * ba
base = np.clip(base, 0, 1); del bat, ba
if FOND != "papier":
    import io, urllib.request
    cache = f"{D}/ortho_{ZN}_{P}m.jpg"
    if not os.path.exists(cache):               # BD ORTHO par le WMS de la Géoplateforme, en dalles de 2 000 px
        o = np.zeros((H, W, 3), "u1")
        for i in range(0, H, 2000):
            for j in range(0, W, 2000):
                h_, w_ = min(2000, H - i), min(2000, W - j); bb = (X0 + j * P, Y1 - (i + h_) * P, X0 + (j + w_) * P, Y1 - i * P)
                u = ("https://data.geopf.fr/wms-r?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=ORTHOIMAGERY.ORTHOPHOTOS&STYLES=&CRS=EPSG:2154"
                     f"&BBOX={bb[0]},{bb[1]},{bb[2]},{bb[3]}&WIDTH={w_}&HEIGHT={h_}&FORMAT=image/jpeg")
                for essai in range(5):
                    try: o[i:i + h_, j:j + w_] = np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "etude-hydrologie-opendata"}), timeout=120).read())).convert("RGB")); break
                    except Exception as e: print("  nouvel essai", type(e).__name__, flush=True)
                else: raise RuntimeError(u)
        Image.fromarray(o).save(cache, quality=92); print("orthophoto", o.shape, flush=True)
    o = np.asarray(Image.open(cache).convert("RGB"), "f4") / 255
    if PHOTO: base = np.clip(np.clip(o ** 0.72 * 1.12, 0, 1) * (1 + 0.45 * hs[..., None]), 0, 1)      # photo éclaircie (prise de vue d'hiver), relief ombré par-dessus
    else: base = np.clip(base * (0.28 + 0.86 * o ** 0.5), 0, 1)                                         # photo projetée sur le papier : ses teintes colorent le relief
    del o
del hs

# ------------------------------------------------------------------ eau
BB = box(X0, Y0, X1, Y1)
surf = [shape(f["geometry"]).buffer(0) for f in json.load(open(f"{D}/surfaces_hydro.geojson"))["features"]
        if f["geometry"] and f["properties"].get("persistance") != "Intermittent" and shape(f["geometry"]).intersects(BB)]
eau = unary_union(surf).intersection(BB) if surf else None
tron = [f for f in json.load(open(f"{D}/troncons_hydro.geojson"))["features"] if f["geometry"] and shape(f["geometry"]).intersects(BB)]
TAL = Z["tal"] / 3 if RUISS else Z["tal"]
tal = [f for f in json.load(open(f"{D}/talwegs_4m.geojson"))["features"] if f["properties"]["km2"] >= TAL and shape(f["geometry"]).intersects(BB)]
print(ZN, "surfaces", len(surf), "tronçons", len(tron), "axes", len(tal), flush=True)
def lignes(g):
    if g.geom_type == "LineString": return [np.asarray(g.coords)[:, :2]]
    return [np.asarray(q.coords)[:, :2] for q in getattr(g, "geoms", []) if q.geom_type == "LineString"]
LARG = {"Entre 0 et 5 m": 0.9, "Entre 5 et 15 m": 1.4, "Entre 15 et 50 m": 1.9, "Plus de 50 m": 2.3}

fig = plt.figure(figsize=(W_CM / 2.54, H_CM / 2.54), dpi=DPI, facecolor=PAPIER); ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
ax.imshow(base, extent=(X0, X1, Y0, Y1), interpolation="lanczos", zorder=0); ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_aspect("auto")
# axes de ruissellement : plus ils drainent, plus ils sont épais
seg, lw = [], []
for f in tal:
    for c in lignes(shape(f["geometry"])): seg.append(c); lw.append((0.28 + 0.42 * np.log10(f["properties"]["km2"] / TAL)) * K * (1.35 if UNI else 1) * (1.7 if RUISS else 1))
if PHOTO: ax.add_collection(LineCollection(seg, colors="#0b2545", linewidths=np.clip(lw, 0.25, 2.2) + 0.7, alpha=0.45, capstyle="round", zorder=2))
if RUISS and not PHOTO: ax.add_collection(LineCollection(seg, colors=PAPIER, linewidths=np.clip(lw, 0.45, 3.4) + 0.9, alpha=0.75, capstyle="round", zorder=2))      # liseré clair : le trait se détache du gris de la ville comme du vert
ax.add_collection(LineCollection(seg, colors=AXE, linewidths=np.clip(lw, 0.45, 3.4) if RUISS else np.clip(lw, 0.25, 2.2), alpha=1 if UNI else 0.9, capstyle="round", zorder=2))
for perm in (False, True):
    seg, lw = [], []
    for f in tron:
        p = f["properties"]
        if (p.get("persistance") != "Intermittent") != perm or p.get("position_par_rapport_au_sol") == "-1": continue
        for c in lignes(shape(f["geometry"])): seg.append(c); lw.append(LARG.get(p.get("classe_de_largeur"), 0.9) * K * (1 if perm else 0.8))
    if not UNI or PHOTO: ax.add_collection(LineCollection(seg, colors="#0b2545" if PHOTO else PAPIER, linewidths=np.array(lw) + 1.1, capstyle="round", zorder=3, alpha=0.6 if PHOTO else 0.9))
    ax.add_collection(LineCollection(seg, colors=COURS, linewidths=lw, capstyle="round" if perm or UNI else "butt", linestyles="solid" if perm or UNI else (0, (4, 2.2)), zorder=4))
if eau is not None and not eau.is_empty:
    pa = []
    for g in getattr(eau, "geoms", [eau]):
        if g.geom_type != "Polygon": continue
        v, c = [], []
        for ring in [g.exterior] + list(g.interiors):
            xy = np.asarray(ring.coords)[:, :2]; v += list(xy); c += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
        pa.append(PathPatch(Path(v, c)))
    ax.add_collection(PatchCollection(pa, facecolor=EAU, edgecolor=RIVE, linewidths=0.45 * K, zorder=5, alpha=0.82 if PHOTO and not UNI else 1))

# ------------------------------------------------------------------ noms
def ecrire_noms(releve=None):
    """Noms des communes et des cours d'eau. Avec releve (une liste), rien n'est dessiné : chaque nom y est noté avec sa position
    et deux points qui donnent sa direction, pour être posé à plat sur la vue en relief (un texte drapé se déforme sur les pentes)."""
    G = 1.0
    def mot(x, y, txt, genre, taille, ang=0.0, a=None, b=None):
        if releve is not None: releve.append(dict(x=x, y=y, t=txt, g=genre, s=taille, a=a or [x - 100, y], b=b or [x + 100, y])); return
        ax.text(x, y, txt, ha="center", va="center", rotation=ang, rotation_mode="anchor", zorder=9 if genre != "cours" else 8, **STYLE[genre](taille))
    LAB = json.load(open("app/site/meta.json"))["labels"]; mx, my = 0.035 * (X1 - X0), 0.03 * (Y1 - Y0)
    for l in LAB:
        if not (X0 + mx < l["x"] < X1 - mx and Y0 + my < l["y"] < Y1 - my): continue
        if l["k"] == "eau": mot(l["x"], l["y"], l["n"], "eau", 15 * K ** 0.5)
        elif l["k"] == "commune": mot(l["x"], l["y"], espace(l["n"]), "nantes" if l["n"] == "Nantes" else "commune", (12.5 if l["n"] == "Nantes" else 8.8) * K ** 0.5)
        elif ZN != "nm": mot(l["x"], l["y"], l["n"], "lieu", 8.5)
    # petits cours d'eau nommés : le nom une fois, le long du plus long tronçon
    noms = {}
    for f in tron:
        n = f["properties"].get("cpx_toponyme_de_cours_d_eau")
        if n and f["properties"].get("position_par_rapport_au_sol") != "-1": noms.setdefault(n.split("|")[0].split("/")[0].strip(), []).append(shape(f["geometry"]))
    deja = [l["n"].lower() for l in LAB if l["k"] == "eau"]; pris = []
    for n, gs in sorted(noms.items(), key=lambda kv: -sum(g.length for g in kv[1])):
        g = unary_union(gs).intersection(BB.buffer(-max(mx, my)))
        if g.is_empty or g.length < (1200 if ZN == "nm" else 1800) or any(n.lower() in d or d in n.lower() for d in deja): continue
        m = linemerge(g) if g.geom_type != "LineString" else g; L = max(getattr(m, "geoms", [m]), key=lambda q: q.length)
        p, a, b = L.interpolate(0.5, True), L.interpolate(0.42, True), L.interpolate(0.58, True)
        if releve is not None and ZN == "nm":      # vue en relief : plusieurs places candidates le long du cours d'eau, l'habillage garde la première qui ne chevauche rien
            for t in (0.5, 0.32, 0.68, 0.2, 0.8):
                p, a, b = L.interpolate(t, True), L.interpolate(t - 0.06, True), L.interpolate(t + 0.06, True)
                mot(p.x, p.y, n, "cours", float(np.interp(g.length, [1200, 5000, 15000], [7.2, 8.8, 11.0])), 0, [a.x, a.y], [b.x, b.y])
            continue
        if any(abs(p.x - q[0]) < 0.034 * G * (X1 - X0) and abs(p.y - q[1]) < 0.013 * G * (Y1 - Y0) for q in pris): continue
        tn = float(np.interp(g.length, [1200, 5000, 15000], [6.6, 8.2, 10.5])) if ZN == "nm" else 7.6
        ang = np.degrees(np.arctan2((b.y - a.y) * H_CM / (Y1 - Y0), (b.x - a.x) * W_CM / (X1 - X0))); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
        mot(p.x, p.y, n, "cours", tn * K ** 0.5, ang, [a.x, a.y], [b.x, b.y]); pris.append((p.x, p.y))
if TEXTURE:
    # relief pour la vue 3D : pics parasites du LiDAR retirés, ponts et piles effacés sur l'eau (sinon ils se dressent une fois le relief exagéré)
    from scipy.ndimage import grey_opening, minimum_filter, uniform_filter
    n = max(3, int(round(30 / P)) | 1); op = grey_opening(z, size=(n, n)); z3 = np.where(z - op > 12, op, z)
    if eau is not None and not eau.is_empty:
        me = rasterize([(eau, 1)], out_shape=(H, W), transform=tr, dtype="uint8").astype(bool); n = int(round(64 / P)) | 1
        z3 = np.where(me, uniform_filter(minimum_filter(np.where(me, z3, 99), size=n), size=n // 2 | 1), z3)
    np.save(f"out/_mnt_nm_{ZN}{SUF}.npy", z3.astype("f4"))
    R = []; ecrire_noms(R); json.dump(R, open(f"out/_noms_nm_{ZN}{SUF}.json", "w"))          # noms à poser à plat sur le rendu (vue_3d.py calcule leur place à l'image)
    fig.savefig(f"out/_texture_nm_{ZN}{SUF}.png", dpi=DPI, facecolor=PAPIER); print("ok texture", len(R), "noms", flush=True); sys.exit()

ecrire_noms()
cartouche(fig); sauver(fig, f"nm_{ZN}{SUF}")
