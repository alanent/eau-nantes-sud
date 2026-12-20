"""Affiche 50 × 70 cm « La Blordière » en relief : habillage du rendu Blender (cartes/nantes/vue_3d_blordiere.py).

    python cartes/nantes/affiche_blordiere_3d.py [apercu]      -> out/affiche_blordiere_eau_3d.png / .pdf / _apercu.jpg
    FEUILLE=A3 python cartes/nantes/affiche_blordiere_3d.py    -> out/affiche_blordiere_eau_3d_A3.* : la même affiche en 29,7 × 42 cm,
                                                            ses textes et son encart grossis d'un quart (réduits de 40 %, ils seraient trop petits)
    (« apercu » : habille le rendu d'essai out/_3d_blordiere_apercu.png, sans PDF)

Le rendu occupe toute l'affiche. Les noms de lieux sont posés à plat par-dessus (positions calculées par Blender),
et le titre tient dans un petit encart crème légèrement transparent, dans le coin bas gauche.
"""
import json, os, sys, textwrap
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import matplotlib.patheffects as pe
from matplotlib.patches import FancyBboxPatch
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
for f in ("/System/Library/Fonts/Avenir Next.ttc", "/System/Library/Fonts/Supplemental/Didot.ttc"): fm.fontManager.addfont(f)
DIDOT = fm.FontProperties(fname="/System/Library/Fonts/Supplemental/Didot.ttc")
AV = lambda w="medium": fm.FontProperties(family="Avenir Next", weight=w)
BLEU_H, TXT, TXT2, PAPER = "#162a99", "#1c2233", "#3a3f52", (0.957, 0.941, 0.906)
sp = lambda s, n=1: (" " * n).join(s)
APERCU = "apercu" in sys.argv
A3 = os.environ.get("FEUILLE") == "A3"
PW, PH = 50.0, (50.0 * 2 ** 0.5 if A3 else 70.0)             # la mise en page en cm de l'affiche ; en A3, les proportions de la feuille (√2)
K = 1.25 if A3 else 1.0                                      # en A3 : textes, traits et encart grossis d'un quart
DPI = 110 if APERCU else (3508 / (PW / 2.54) if A3 else 300) # en A3 : 3508 × 4961 px, 300 ppp sur la feuille
P = json.load(open("out/_3d_blordiere.json"))
im = np.asarray(Image.open("out/_3d_blordiere" + ("_apercu" if APERCU else "") + ".png").convert("RGB"))
RW = im.shape[1]; c0 = max(0, int(round((RW - im.shape[0] * PW / PH) / 2)))   # le rendu rogné sur les côtés aux proportions de la feuille
im = im[:, c0:RW - c0]; U = lambda u: (u * RW - c0) / (RW - 2 * c0)
fig = plt.figure(figsize=(PW / 2.54, PH / 2.54), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im, aspect="auto"); ax.set_axis_off()
X = lambda cm: cm / PW
Y = lambda cm: cm / PH
PX0, PY0 = 1.2, 1.2; PX1, PY1 = PX0 + 14.4 * K, PY0 + 10.8 * K   # encart (cm)
for e in P["labels"]:                                        # noms de lieux, à plat
    u = U(e["u"])
    if not (0.03 < u < 0.97 and 0.02 < e["v"] < 0.975) or (X(PX0 - 2 * K) < u < X(PX1 + 2.5 * K) and e["v"] < Y(PY1 + 0.6 * K)): continue
    t = fig.text(u, e["v"], sp(e["n"], 4 if e["fort"] else 2), fontproperties=AV("demibold"), fontsize=(13 if e["fort"] else 7.4) * K,
                 color=TXT if e["fort"] else TXT2, ha="center", va="center")
    t.set_path_effects([pe.withStroke(linewidth=(3.4 if e["fort"] else 2.6) * K, foreground=PAPER, alpha=0.88)])
fig.add_artist(FancyBboxPatch((X(PX0), Y(PY0)), X(PX1 - PX0), Y(PY1 - PY0), boxstyle="square,pad=0", fc=(*PAPER, 0.90), ec=BLEU_H, lw=0.7 * K,
                              transform=fig.transFigure))
tx, tr_ = PX0 + 1.0 * K, PX1 - 1.0 * K
fig.text(X(tx), Y(PY1 - 1.15 * K), sp("REZÉ · LA CIRCULATION DE L’EAU", 4), fontproperties=AV("demibold"), fontsize=7.4 * K, color=BLEU_H, va="baseline")
fig.text(X(tx) - 0.001, Y(PY1 - 3.75 * K), "La Blordière", fontproperties=DIDOT, fontsize=56 * K, color=BLEU_H, va="baseline")
fig.add_artist(plt.Line2D([X(tx), X(tr_)], [Y(PY1 - 4.55 * K), Y(PY1 - 4.55 * K)], color=BLEU_H, lw=0.6 * K))
fig.text(X(tx), Y(PY1 - 4.95 * K), "\n".join(textwrap.wrap(
         "Chaque trait est un chemin que prend la pluie quand elle ruisselle. Les plus fins naissent dès 100 m² : un toit, une cour. "
         "Ils contournent les maisons, suivent les rues, se rejoignent, et l’eau gagne le Jaunais et l’Ilette, puis la Sèvre Nantaise.", 72)),
         fontproperties=DIDOT, fontsize=10.4 * K, color=TXT, va="top", linespacing=1.4)
fig.text(X(tx), Y(PY0 + 0.6 * K), "\n".join(textwrap.wrap(
         f"Vue depuis le sud. Relief LiDAR HD de l'IGN au pas de 1 m, hauteurs ×{P['exag']:g}. Écoulements : méthode D8, bâtiments pris comme "
         "obstacles, sans le réseau pluvial. Bâtiments, rues, cours d'eau : IGN BD TOPO.", 122)),
         fontproperties=AV("regular"), fontsize=5.8 * K, color=TXT2, va="bottom", linespacing=1.45)
out = "out/affiche_blordiere_eau_3d" + ("_A3" if A3 else "")
fig.savefig(out + ".png", dpi=DPI)
r = Image.open(out + ".png").convert("RGB")
if A3 and not APERCU: r.save(out + ".png", dpi=(300, 300))      # la feuille, à 300 ppp
if not APERCU: r.save(out + ".pdf", resolution=300 if A3 else DPI, quality=92)
r.resize((1500, round(1500 * r.size[1] / r.size[0])), Image.LANCZOS).save(out + "_apercu.jpg", quality=90); print("ok", r.size)
