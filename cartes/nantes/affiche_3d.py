"""Habillage de la vue inclinée (rendu Blender de cartes/nantes/vue_3d.py) : titre, légende, mini-carte.
Les noms des cours d'eau sont drapés sur le relief (texture produite par affiche_relief.py avec TEXTURE=1).
    python cartes/nantes/affiche_3d.py <zone>   ->  out/relief3d_<zone>.png / .pdf / _apercu.jpg
"""
import sys
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from PIL import Image
sys.path.insert(0, "cartes/nantes")
from minicarte import minicarte

Image.MAX_IMAGE_PIXELS = None
fm.fontManager.addfont("/System/Library/Fonts/Avenir Next.ttc")
plt.rcParams["font.family"] = "Avenir Next"
INK = "#070d18"
WATER = np.array([0.00, 1.00, 0.84]); WATER_CORE = np.array([0.82, 1.00, 0.96])
ZONES = {
    "blordiere": dict(size=(50, 70), title="LA BLORDIÈRE", sub="REZÉ  ·  LES CHEMINS DE L'EAU", exag=3,
                      bbox=(355800, 6683520, 358200, 6686880)),
    "reze": dict(size=(50, 70), title="REZÉ", sub="LES CHEMINS DE L'EAU", exag=5, bbox=(351600, 6679900, 358600, 6689700)),
    "sud_loire": dict(size=(100, 70), title="NANTES SUD-LOIRE", sub="LES CHEMINS DE L'EAU", exag=9,
                      bbox=(346000, 6678400, 362000, 6689600)),
    "grand": dict(size=(100, 70), title="NANTES SUD-LOIRE", sub="GRANDE VUE  ·  LES CHEMINS DE L'EAU", exag=10,
                  bbox=(341000, 6675100, 367000, 6693300)),
}
ZN = sys.argv[1] if len(sys.argv) > 1 else "sud_loire"
Z = ZONES[ZN]
W_CM, H_CM = Z["size"]; DPI = 300
W_IN, H_IN = W_CM / 2.54, H_CM / 2.54
port = W_CM < H_CM

img = np.asarray(Image.open(f"out/_3d_{ZN}.png").convert("RGB"))
fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI, facecolor=INK)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
ax.imshow(img, extent=(0, 1, 0, 1), aspect="auto", interpolation="lanczos")
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
u, ux = 1 / H_CM, 1 / W_CM
mx_ = 3.2 * ux

title_fs = (100 if len(Z["title"]) <= 6 else 84) if port else 120
TITLE = " ".join(" ".join(w) for w in Z["title"].split(" "))
ax.text(mx_ - 0.002, 6.3 * u, TITLE, fontsize=title_fs, fontweight="bold", color="white", va="baseline")
ax.text(mx_, 4.5 * u, "  ".join(" ".join(w) for w in Z["sub"].split(" ")) + f"   ·   R E L I E F   × {Z['exag']}",
        fontsize=22 if port else 26, color="white", alpha=0.75)
ax.text(mx_, 3.4 * u, "vue depuis le sud", fontsize=14, color="white", alpha=0.45)

rx = 1 - mx_; SW = 2.4 * ux; lx_ = rx - 11.5 * ux
rows = [("Eau libre (photo aérienne, CoSIA)", "eau"), ("Écoulement de la pluie", "flow")]
for i, (t_, kind) in enumerate(rows):
    yl = (6.9 - i * 1.25) * u
    if kind == "eau":
        ax.add_patch(plt.Rectangle((lx_, yl - 0.32 * u), SW, 0.64 * u, fc=tuple(WATER * 0.55), ec=tuple(WATER_CORE), lw=1.4))
    else:
        for k_ in range(30):
            t = k_ / 29; a = 0.30 + 0.55 * t
            if kind == "ident": a = max(a, 0.55) + 0.25
            wm = min(0.65 + 0.35 * a + (0.2 if kind == "ident" else 0), 1)
            x0_, x1_ = lx_ + SW * k_ / 30, lx_ + SW * (k_ + 1) / 30
            ax.plot([x0_, x1_], [yl, yl], color=WATER, lw=(0.7 + 4.5 * t) * 2.6, alpha=min(a * 0.32, 1), solid_capstyle="butt")
            ax.plot([x0_, x1_], [yl, yl], color=WATER * (1 - wm) + WATER_CORE * wm, lw=0.7 + 4.5 * t,
                    alpha=min(0.55 + 0.45 * a, 1), solid_capstyle="butt")
    ax.text(lx_ + SW + 0.8 * ux, yl, t_, fontsize=15, color="white", alpha=0.88, va="center")
ax.text(lx_ + SW + 0.8 * ux, (6.9 - 1 * 1.25 - 0.6) * u, "du filet à la rivière, calculé sur le LiDAR", fontsize=11,
        color="white", alpha=0.5, va="center", style="italic")
ax.text(rx, 1.6 * u, "Photographie aérienne IGN BD ORTHO® · Eau : CoSIA IGN · Relief et écoulements : LiDAR HD IGN · "
        "Cours d'eau : BD TOPO® IGN & © OpenStreetMap · Rendu 3D Blender", fontsize=9.5, color="white", alpha=0.38, ha="right")

mw = (12.0 if port else 17.0) * ux
minicarte(fig, [1 - mx_ - mw, 1 - 2.2 * u - mw * W_CM / H_CM * 0.8, mw, mw * W_CM / H_CM * 0.8], Z["bbox"],
          tuple(WATER), ink=INK, label_fs=9 if port else 11)

OUT = f"out/relief3d_{ZN}"
fig.savefig(OUT + ".png", dpi=DPI, facecolor=INK)
fig.savefig(OUT + ".pdf", dpi=DPI, facecolor=INK)
im = Image.open(OUT + ".png").convert("RGB"); print("ok", im.size)
im.resize((1600, int(1600 * im.size[1] / im.size[0])), Image.LANCZOS).save(OUT + "_apercu.jpg", quality=88)
