"""L'affiche de la vue 3D (cartes/redon/redon_3d.py affiche) : la vue de Blender posée sur le papier, les noms des bourgs, des lieux-dits et des rivières,
et dans le bandeau du bas le titre, le texte, la légende. CADRE3D=bandes : out/france/redon_bandes_3d_A3.* ; CADRE3D=grand : redon_grand_3d_A1.*
La mise en page est tracée en millimètres d'A3 (420 × 297) ; en A1, la feuille est deux fois plus grande et tout (lettres, traits) grossi d'autant (F)."""
import json, os, textwrap
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
from PIL import Image
from shapely.geometry import shape, box
from shapely.ops import linemerge, unary_union

from redon_3d_cadres import C3, NOM3D
VD = C3["vd"]; GRAND = NOM3D == "grand"; ESSAI = bool(os.environ.get("ESSAI")); suf = "_essai" if ESSAI else ""
V = Image.open(f"{VD}/vue{suf}.png").convert("RGBA"); REP = json.load(open(f"{VD}/reperes{suf}.json")); ST = json.load(open(f"{VD}/stats.json"))
SC = json.load(open(f"{VD}/scene.json")); D = json.load(open(f"{VD}/donnees.json")); XA, YA, XB, YB = D["cadre"]
PAPIER, ENCRE, GRIS, BLEU = "#f6f3ec", "#1c2733", "#56606a", "#1c58b5"
BLEU_ETE, BLEUS, ROUGE, BORD25 = "#2f6fc8", ["#cfe6f7", "#a2ccef", "#70a9e3"], "#c8442f", "#a8402a"
F = 841 / 420 if C3["feuille"] == "A1" else 1.0                       # la feuille A1, deux fois l'A3
P = "data/france/polices/avenir_"; pol = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t * F)
LW, LH = 420, 297; MM = 1 / 25.4; DPI = (60 if ESSAI else 200) if F > 1 else (100 if ESSAI else 300)
fig = plt.figure(figsize=(LW * F * MM, LH * F * MM), dpi=DPI, facecolor=PAPIER)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, LW); ax.set_ylim(0, LH); ax.axis("off")
ax.imshow(np.asarray(V), extent=(0, LW, 0, LH), interpolation="lanczos", zorder=1)
im = lambda u, v: (u * LW, (1 - v) * LH)                                 # une place sur l'image (fractions) vers des mm sur la feuille
halo = lambda w=2.2, c="white": [pe.withStroke(linewidth=w * F, foreground=c, alpha=0.9)]
sinp = np.sin(np.radians(SC["plongee"]))

# ---------- les noms ----------
pris = []
def libre(x, y, w, h):
    if any(abs(x - a) < (w + c) / 2 + 2 and abs(y - b) < (h + d) / 2 + 1.5 for a, b, c, d in pris): return False
    pris.append((x, y, w, h)); return True
bx, by = im(*REP["bandes"])
ax.plot(bx, by, marker="*", ms=13 * F, color=ROUGE, mec="white", mew=1.2 * F, zorder=6)
ax.text(bx + 3.5, by + 0.4, "les Bandes d'en Haut", fontproperties=pol("demi", 10.5), color=ENCRE, va="center", zorder=6, path_effects=halo(3))
pris.append((bx + 22, by, 42, 6))
grands = set(ST["grands"]); L_ = {t: (u, v) for t, u, v in REP["lieux"]}
for t in sorted(grands, key=lambda t: t != "Redon"):
    if t not in L_: continue
    x, y = im(*L_[t]); fs = 13 if t == "Redon" else 10
    w = len(t) * fs * 0.21;
    if not libre(x, y, w, fs * 0.4): continue
    ax.text(x, y, t, fontproperties=pol("demi", fs), color=ENCRE, ha="center", va="center", zorder=6, path_effects=halo(3.2))
# les rivières : le nom le long du trait, l'angle vu de biais (le nord-sud écrasé par la plongée)
riv = list(REP["rivieres"])
TR = [f for f in json.load(open("data/redon/troncons_hydro.geojson"))["features"] if f["geometry"] and f["properties"].get("cpx_toponyme_de_cours_d_eau") == "l'Arz"]
g = linemerge(unary_union([shape(f["geometry"]) for f in TR]).intersection(box(XA + 300, YA + 300, XB - 300, YB - 300)))
if not g.is_empty:
    l = max(getattr(g, "geoms", [g]), key=lambda l: l.length); p = l.interpolate(0.5 * l.length); a = l.interpolate(0.5 * l.length - 120); b = l.interpolate(0.5 * l.length + 120)
    ang = np.degrees(np.arctan2(b.y - a.y, b.x - a.x)); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
    u0 = REP["echelle"][0]; k = (REP["echelle"][1][0] - u0[0]) / 1000                           # fraction de largeur par mètre
    riv.append(("l'Arz", u0[0] + (p.x - (XA + XB) / 2) * k, None, ang, p.y))
vus = set()
for r_ in riv:
    t, u, v, ang = r_[:4]
    if v is None: v = REP["echelle"][0][1] - (r_[4] - (YA + YB) / 2) * k * sinp * LW / LH
    if t in vus and t != "l'Oust": continue
    x, y = im(u, v); a_ = np.degrees(np.arctan2(np.sin(np.radians(ang)) * sinp * 1.0, np.cos(np.radians(ang))))
    nom = t; fs = 8 if t.startswith(("canal", "ruisseau")) else 11
    lg = len(nom) * fs * 0.19; ca, sa = abs(np.cos(np.radians(a_))), abs(np.sin(np.radians(a_)))   # sa place, la boîte du nom tourné
    if not libre(x, y + 2.2, lg * ca + 3 * sa, lg * sa + 3 * ca): continue
    vus.add(t)
    ax.text(x, y + 2.2, nom, fontproperties=pol("demi_italique", fs), color=BLEU, ha="center", va="center",
            rotation=a_, rotation_mode="anchor", zorder=6, path_effects=halo(2.8))

# les lieux-dits proches des Bandes : les plus près d'abord, sans se toucher
CENTRE, N_MAX, D_MAX = ((318617, 6740094), 34, 8000) if GRAND else (ST["bandes"], 14, 2600)   # le grand Redon : autour de la ville, plus nombreux
pres = sorted([(np.hypot(X - CENTRE[0], Y - CENTRE[1]), t) for t, X, Y in ST["lieux"] if t not in grands and not t.startswith("Résidence")])
n = 0
for d_, t in pres:
    if n >= N_MAX or d_ > D_MAX: break
    x, y = im(*L_[t]); w = len(t) * 1.25 + 3
    if y < LH * (1 - REP["bas"]) + 14 or not libre(x + w / 2, y, w, 3.2): continue
    ax.plot(x, y, "o", ms=2.2 * F, color=ENCRE, mec="white", mew=0.6 * F, zorder=6)
    ax.text(x + 1.2, y + 0.3, t, fontproperties=pol("medium", 6.8), color=ENCRE, va="center", zorder=6, path_effects=halo(2.2)); n += 1
# ---------- le nord, l'échelle (vraie de gauche à droite seulement : la vue est sans perspective) ----------
ax.annotate("", xy=(12, LH - 9), xytext=(12, LH - 19), arrowprops=dict(arrowstyle="-|>", color=ENCRE, lw=1.1 * F, mutation_scale=9 * F), zorder=7)
ax.text(12, LH - 6.5, "N", fontproperties=pol("demi", 9), color=ENCRE, ha="center", zorder=7)
EK = 2 if GRAND else 1                                               # l'échelle : 2 km pour le grand Redon
km = (REP["echelle"][1][0] - REP["echelle"][0][0]) * LW; y0 = LH * (1 - REP["bas"]) - 5; x0 = LW - 14 - km * EK
for i_ in range(2): ax.add_patch(Rectangle((x0 + i_ * km * EK / 2, y0), km * EK / 2, 1.1, color=ENCRE if i_ == 0 else "white", ec=ENCRE, lw=0.5 * F, zorder=7))
for f_, t in ((0, "0"), (0.5, f"{EK / 2:g} km" if GRAND else "500 m"), (1, f"{EK} km")): ax.text(x0 + f_ * km * EK, y0 + 2.4, t, fontproperties=pol("medium", 6.5), color=ENCRE, ha="center", zorder=7)

# ---------- le bandeau du bas ----------
top = LH * (1 - REP["bas"]) - 6; X0 = 16
ax.text(X0, top, "Le grand Redon" if GRAND else "Les Bandes d'en Haut", fontproperties=pol("demi", 22), color=ENCRE, va="top")
ax.text(X0, top - 10, "l'eau de l'été, l'eau de l'hiver", fontproperties=pol("medium", 14), color=BLEU_ETE, va="top")
txt = (f"À Saint-Jean-la-Poterie, au pied des Bandes d'en Haut, l'Arz rejoint l'Oust, puis l'Oust la Vilaine à Redon. L'été, l'eau reste dans son lit, "
       f"à {ST['niv'][0]:.2f} m. Un hiver sur deux, elle monte à {ST['niv'][1]:.2f} m et couvre {ST['ha_hiver']:.0f} ha de plus dans ce cadre : "
       f"le marais des Bandes est sous l'eau à {100 * ST['part']['hiver']:.0f} %, {ST['jours']:.0f} jours par an en médiane (jusqu'à {ST['jours_max']:.0f}). "
       f"En janvier 2025, elle est montée à {ST['niv'][2]:.2f} m.")
if GRAND:
    nr = ST["niv_redon"]
    txt = (f"Redon est née au confluent de l'Oust et de la Vilaine, au milieu des marais. L'été, la Vilaine reste dans son lit, à {nr[0]:.2f} m à Redon. "
           f"Un hiver sur deux, elle monte à {nr[1]:.2f} m : l'eau couvre {ST['ha_hiver']:.0f} ha de plus dans ce cadre, les prairies basses de l'Oust, de l'Arz "
           f"et de la Vilaine, et {ST['bat_hiver']} bâtiments ont l'eau au pied. En janvier 2025, elle est montée à {nr[2]:.2f} m à Redon : "
           f"{ST['ha_25']:.0f} ha sous l'eau et {ST['bat_25']} bâtiments touchés.")
ax.text(X0, top - 17, "\n".join(textwrap.wrap(txt, 112)), fontproperties=pol("regular", 6.8), color=ENCRE, va="top", linespacing=1.3)
# la légende, en deux colonnes
LX = 170; ly = top - 6; pas = 5.6
def case(x, y, c, ec=None): ax.add_patch(Rectangle((x, y - 1.7), 7, 3.4, color=c, ec=ec or c, lw=0.4 * F))
ax.text(LX, ly + 3, "L'EAU", fontproperties=pol("demi", 6.6), color=GRIS)
case(LX, ly - 3, BLEU_ETE); ax.text(LX + 9.5, ly - 3, f"l'été : les rivières, le canal, les étangs  ·  {ST['ha_ete']:.0f} ha", fontproperties=pol("medium", 7.2), color=ENCRE, va="center")
for i_, c in enumerate(BLEUS): ax.add_patch(Rectangle((LX + i_ * 7, ly - 3 - pas - 1.7), 7, 3.4, color=c, lw=0))
ax.text(LX + 23.5, ly - 3 - pas, f"un hiver sur deux, en plus  ·  {ST['ha_hiver']:.0f} ha", fontproperties=pol("medium", 7.2), color=ENCRE, va="center")
for i_, (t, h_) in enumerate(zip(("< 50 cm", "50 cm à 1 m", "> 1 m"), ST["ha_cl"])):
    ax.text(LX + 23.5 + i_ * 20, ly - 3 - 2 * pas + 1.2, f"{t}\n{h_:.0f} ha", fontproperties=pol("regular", 6.2), color=GRIS, va="center", linespacing=1.25)
ax.plot([LX, LX + 7], [ly - 3 - 3 * pas] * 2, color=BORD25, lw=1.6 * F)
ax.text(LX + 9.5, ly - 3 - 3 * pas, f"jusqu'où la crue de janvier 2025 est montée  ·  {ST['ha_25']:.0f} ha", fontproperties=pol("medium", 7.2), color=ENCRE, va="center")
LX2 = 300
ax.text(LX2, ly + 3, "LE PAYS", fontproperties=pol("demi", 6.6), color=GRIS)
items = [("#56606e", f"maisons ({ST['bat']} bâtiments de la BD TOPO)"), (ROUGE, f"l'eau à leur pied un hiver sur deux : {ST['bat_hiver']}"),
         ("#ecd88f", "cultures"), ("#a9cf80", "prairies"), ("#4f8a3c", "arbres et haies, un par houppier du LiDAR")]
for i_, (c, t) in enumerate(items):
    yy = ly - 3 - i_ * pas * 0.82; case(LX2, yy, c); ax.text(LX2 + 9.5, yy, t, fontproperties=pol("medium", 7.0), color=ENCRE, va="center")
# la note et les sources
note = ("Vue du sud, de biais et sans perspective : 1 km de gauche à droite fait {:.0f} mm. Le relief est grossi 4 fois, arbres et maisons 1,5 fois. "
        "L'été : médiane des niveaux d'août ; un hiver sur deux : médiane des maxima annuels. Le niveau vient des stations de Redon, Avessac, Rieux et l'Île aux Pies, "
        "tendu le long des vallées sur le relief LiDAR HD au pas de 2 m ; une case n'est en eau que si elle est reliée à la rivière. Modèle statique, ni PPRI ni Vigicrues.").format(km * F)
ax.text(X0, 12.5, "\n".join(textwrap.wrap(note, 250)), fontproperties=pol("regular", 5.4), color=GRIS, va="top", linespacing=1.25)
ax.text(X0, 2.5, "Relief, arbres : IGN LiDAR HD · Bâtiments, cours d'eau : IGN BD TOPO · Occupation du sol : IGN CoSIA, ASP RPG · Niveaux : Hub'Eau · Rendu 3D : Blender (Cycles)",
        fontproperties=pol("regular", 5.4), color=GRIS)

out = f"out/france/{C3['sortie']}{suf}"
fig.savefig(f"{out}.png", dpi=DPI, facecolor=PAPIER)
if not ESSAI: fig.savefig(f"{out}.pdf", dpi=DPI, facecolor=PAPIER)
Image.open(f"{out}.png").convert("RGB").resize((2400, int(2400 * LH / LW)), Image.LANCZOS).save(f"{out}_apercu.jpg", quality=90)
print("ok", out)
