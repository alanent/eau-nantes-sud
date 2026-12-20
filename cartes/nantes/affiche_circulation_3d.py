"""Habillage de la vue en relief « La circulation de l'eau » (rendu Blender de cartes/nantes/vue_3d_circulation.py).

    python cartes/nantes/affiche_circulation_3d.py [plein]  ->  out/affiche_circulation_eau_3d[_plein].png / .pdf / _apercu.jpg   (70 × 50 cm, 300 dpi)
    « plein » : rendu plein cadre (Blender avec l'argument plein) ; la carte remplit toute l'affiche, titre et textes dans un panneau crème légèrement transparent.
"""
import json, sys
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
for f in ("/System/Library/Fonts/Avenir Next.ttc", "/System/Library/Fonts/Supplemental/Didot.ttc"): fm.fontManager.addfont(f)
DIDOT = fm.FontProperties(fname="/System/Library/Fonts/Supplemental/Didot.ttc")
AV = lambda w="medium": fm.FontProperties(family="Avenir Next", weight=w)
BLEU_H, TXT, TXT2 = "#162a99", "#1c2233", "#3a3f52"
sp = lambda s, n=1: (" " * n).join(s)
PW, PH, DPI = 70.0, 50.0, 300
P = json.load(open("out/_3d_circulation.json"))
PLEIN = "plein" in sys.argv
im = np.asarray(Image.open("out/_3d_circulation" + ("_plein" if PLEIN else "") + ".png").convert("RGB"))
if PLEIN:                                                    # l'étiquette « Lac de Grand-Lieu » de la texture tombe sous le panneau : on la recouvre du bleu du lac
    im = im.copy(); k = im.shape[1] / 2100
    x0, x1, y0, y1 = int(60 * k), int(440 * k), int(1348 * k), int(1394 * k)
    im[y0:y1, x0:x1] = np.median(im[y0 - 40:y0 - 5, x0:x1].reshape(-1, 3), axis=0).astype(im.dtype)
fig = plt.figure(figsize=(PW / 2.54, PH / 2.54), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im, aspect="auto"); ax.set_axis_off()
X = lambda cm: cm / PW
Y = lambda cm: cm / PH
if PLEIN:
    import textwrap
    from matplotlib.patches import FancyBboxPatch
    PX0, PX1, PY0, PY1 = 1.1, 13.1, 1.1, 10.0                 # petit panneau crème dans le coin bas gauche, sur Grand-Lieu (cm)
    fig.add_artist(FancyBboxPatch((X(PX0), Y(PY0)), X(PX1 - PX0), Y(PY1 - PY0), boxstyle="square,pad=0", fc=(0.957, 0.941, 0.906, 0.90),
                                  ec=BLEU_H, lw=0.7, transform=fig.transFigure))
    tx = PX0 + 0.9; tr_ = PX1 - 0.9
    fig.text(X(tx), Y(9.05), sp("DE LA LOIRE À GRAND-LIEU", 4), fontproperties=AV("demibold"), fontsize=7, color=BLEU_H, va="baseline")
    fig.text(X(tr_), Y(9.05), sp(f"RELIEF ×{P['exag']:g}", 4), fontproperties=AV("demibold"), fontsize=7, color=BLEU_H, ha="right", va="baseline")
    fig.text(X(tx) - 0.001, Y(6.15), "La circulation\nde l’eau", fontproperties=DIDOT, fontsize=37, color=BLEU_H, va="baseline", linespacing=1.02)
    fig.add_artist(plt.Line2D([X(tx), X(tr_)], [Y(5.55), Y(5.55)], color=BLEU_H, lw=0.6))
    fig.text(X(tx), Y(5.20), "\n".join(textwrap.wrap(
             "Chaque trait est un chemin que prend la pluie quand elle ruisselle. Les plus fins naissent dès 1 000 m² de terrain. "
             "Ils se rejoignent, le trait s’affirme, et l’eau gagne les ruisseaux, la Sèvre, l’Acheneau ou le lac de Grand-Lieu, et enfin la Loire.", 60)),
             fontproperties=DIDOT, fontsize=9.2, color=TXT, va="top", linespacing=1.4)
    fig.text(X(tx), Y(1.55), "\n".join(textwrap.wrap("Vue depuis le sud. Écoulements calculés sur le LiDAR HD de l'IGN (pas de 4 m, méthode D8), sol nu, "
             "sans le réseau pluvial. Cours d'eau et plans d'eau : IGN BD TOPO.", 92)), fontproperties=AV("regular"), fontsize=5.4, color=TXT2, va="bottom", linespacing=1.45)
else:
    fig.text(X(3.0), Y(45.9), sp("DE LA LOIRE À GRAND-LIEU", 4), fontproperties=AV("demibold"), fontsize=11, color=BLEU_H, va="baseline")
    fig.text(X(3.0) - 0.001, Y(42.1), "La circulation de l’eau", fontproperties=DIDOT, fontsize=74, color=BLEU_H, va="baseline")
    fig.text(X(3.0), Y(40.5), sp("RIVIÈRES · RUISSEAUX · CHEMINS DE LA PLUIE", 4), fontproperties=AV("medium"), fontsize=11, color=BLEU_H, va="baseline")
    fig.text(X(67.0), Y(45.9), sp(f"RELIEF EXAGÉRÉ ×{P['exag']:g}", 4), fontproperties=AV("demibold"), fontsize=11, color=BLEU_H, ha="right", va="baseline")
    fig.text(X(67.0), Y(44.75), "Vue depuis le sud, lumière du nord-ouest", fontproperties=AV("medium"), fontsize=9, color=TXT, ha="right", va="baseline")
    fig.text(X(67.0), Y(42.6),
             "Chaque trait est un chemin que prend la pluie quand elle ruisselle.\n"
             "Les plus fins naissent dès 1 000 m² de terrain. Ils se rejoignent, le trait\n"
             "s’affirme, et l’eau gagne les ruisseaux, la Sèvre, l’Acheneau\nou le lac de Grand-Lieu, et enfin la Loire.",
             fontproperties=DIDOT, fontsize=11.5, color=TXT, ha="right", va="top", linespacing=1.4)
    fig.text(X(3.0), Y(1.55), "Écoulements calculés sur le relief LiDAR HD de l'IGN (pas de 4 m, méthode D8), sol nu : les caniveaux, avaloirs et tuyaux du réseau pluvial ne sont pas représentés.   "
             f"Cours d'eau et plans d'eau : IGN BD TOPO.   Emprise 26 × 21,2 km ; les hauteurs sont multipliées par {P['exag']:g} pour lire le relief.",
             fontproperties=AV("regular"), fontsize=7, color=TXT2, va="center")

out = "out/affiche_circulation_eau_3d" + ("_plein" if PLEIN else "")
fig.savefig(out + ".png", dpi=DPI)
r = Image.open(out + ".png").convert("RGB"); r.save(out + ".pdf", resolution=DPI, quality=92)
r.resize((2100, 1500), Image.LANCZOS).save(out + "_apercu.jpg", quality=90); print("ok", r.size)
