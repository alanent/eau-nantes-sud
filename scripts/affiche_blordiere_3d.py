"""Affiche 50 × 70 cm « La Blordière » en relief : habillage du rendu Blender (scripts/vue_3d_blordiere.py).

    python scripts/affiche_blordiere_3d.py [apercu]      -> out/affiche_blordiere_eau_3d.png / .pdf / _apercu.jpg
    (« apercu » : habille le rendu d'essai out/_3d_blordiere_apercu.png, sans PDF)

Le rendu occupe toute l'affiche. Les noms de lieux sont posés à plat par-dessus (positions calculées par Blender),
et le titre tient dans un petit encart crème légèrement transparent, dans le coin bas gauche.
"""
import json, sys, textwrap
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
PW, PH, DPI = 50.0, 70.0, 110 if APERCU else 300
P = json.load(open("out/_3d_blordiere.json"))
im = np.asarray(Image.open("out/_3d_blordiere" + ("_apercu" if APERCU else "") + ".png").convert("RGB"))
fig = plt.figure(figsize=(PW / 2.54, PH / 2.54), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im, aspect="auto"); ax.set_axis_off()
X = lambda cm: cm / PW
Y = lambda cm: cm / PH
PX0, PX1, PY0, PY1 = 1.2, 15.6, 1.2, 12.0                   # encart (cm)
for e in P["labels"]:                                        # noms de lieux, à plat
    if not (0.03 < e["u"] < 0.97 and 0.02 < e["v"] < 0.975) or (X(PX0 - 2) < e["u"] < X(PX1 + 2.5) and e["v"] < Y(PY1 + 0.6)): continue
    t = fig.text(e["u"], e["v"], sp(e["n"], 4 if e["fort"] else 2), fontproperties=AV("demibold"), fontsize=13 if e["fort"] else 7.4,
                 color=TXT if e["fort"] else TXT2, ha="center", va="center")
    t.set_path_effects([pe.withStroke(linewidth=3.4 if e["fort"] else 2.6, foreground=PAPER, alpha=0.88)])
fig.add_artist(FancyBboxPatch((X(PX0), Y(PY0)), X(PX1 - PX0), Y(PY1 - PY0), boxstyle="square,pad=0", fc=(*PAPER, 0.90), ec=BLEU_H, lw=0.7,
                              transform=fig.transFigure))
tx, tr_ = PX0 + 1.0, PX1 - 1.0
fig.text(X(tx), Y(PY1 - 1.15), sp("REZÉ · LA CIRCULATION DE L’EAU", 4), fontproperties=AV("demibold"), fontsize=7.4, color=BLEU_H, va="baseline")
fig.text(X(tx) - 0.001, Y(PY1 - 3.75), "La Blordière", fontproperties=DIDOT, fontsize=56, color=BLEU_H, va="baseline")
fig.add_artist(plt.Line2D([X(tx), X(tr_)], [Y(PY1 - 4.55), Y(PY1 - 4.55)], color=BLEU_H, lw=0.6))
fig.text(X(tx), Y(PY1 - 4.95), "\n".join(textwrap.wrap(
         "Chaque trait est un chemin que prend la pluie quand elle ruisselle. Les plus fins naissent dès 100 m² : un toit, une cour. "
         "Ils contournent les maisons, suivent les rues, se rejoignent, et l’eau gagne le Jaunais et l’Ilette, puis la Sèvre Nantaise.", 72)),
         fontproperties=DIDOT, fontsize=10.4, color=TXT, va="top", linespacing=1.4)
fig.text(X(tx), Y(PY0 + 0.6), "\n".join(textwrap.wrap(
         f"Vue depuis le sud. Relief LiDAR HD de l'IGN au pas de 1 m, hauteurs ×{P['exag']:g}. Écoulements : méthode D8, bâtiments pris comme "
         "obstacles, sans le réseau pluvial. Bâtiments, rues, cours d'eau : IGN BD TOPO.", 122)),
         fontproperties=AV("regular"), fontsize=5.8, color=TXT2, va="bottom", linespacing=1.45)
out = "out/affiche_blordiere_eau_3d"
fig.savefig(out + ".png", dpi=DPI)
r = Image.open(out + ".png").convert("RGB")
if not APERCU: r.save(out + ".pdf", resolution=DPI, quality=92)
r.resize((1500, 2100), Image.LANCZOS).save(out + "_apercu.jpg", quality=90); print("ok", r.size)
