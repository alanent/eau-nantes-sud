"""Le marais des Bandes d'en Haut (Saint-Jean-la-Poterie), jour par jour, de septembre 2024 à août 2025 :

    PYTHONPATH=france python france/redon_zoom_film.py      ->  france/out/redon_bandes_annee_2024_2025.mp4 (1920 × 1080, 12 images par seconde)

Le modèle au mètre de france/redon_zoom.py, appliqué chaque jour aux hauteurs maximales mesurées aux quatre stations (un jour sans mesure
prend la valeur de la veille). L'image est peinte au pas de 4 m après le calcul au mètre. Variables : DEBUT, FIN (dates), FPS (12).
"""
import os, subprocess
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
import redon_zoom as Zm
M = Zm.M

DEBUT, FIN, FPS = os.environ.get("DEBUT", "2024-09-01"), os.environ.get("FIN", "2025-08-31"), int(os.environ.get("FPS", 12))
J = pd.date_range(DEBUT, FIN); NIV = M.NIV.loc[DEBUT:FIN].reindex(J).ffill().bfill()
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
P = "france/data/polices/avenir_"; pol = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
S = 4                                                                      # l'image peinte au pas de 4 m
F4, HS4, EAU4 = Zm.FOND[::S, ::S].copy(), Zm.HS[::S, ::S].copy(), (Zm.LIT1 | Zm.PLANS1)[::S, ::S].copy()
MAR4 = Zm.MAR[::S, ::S]
def peindre(h):
    im = F4.copy(); ok = np.isfinite(h); prof = np.clip(np.nan_to_num(h[ok]) / 2.0, 0, 1) ** 0.7
    c_ = M.rgb("#b9d7f2")[None] * (1 - prof[:, None]) + M.rgb("#3f7fd0")[None] * prof[:, None]
    im[ok] = im[ok] * 0.10 + c_ * 0.90 * HS4[ok] ** 0.25; im[EAU4] = M.EAU_P; return im

fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=M.PAPIER)
MW = 1080 * (Zm.XB - Zm.XA) / (Zm.YB - Zm.YA) / 1920
ax = fig.add_axes([0, 0, MW, 1]); ext = (Zm.XA, Zm.XB, Zm.YA, Zm.YB)
img = ax.imshow(F4, extent=ext, interpolation="antialiased"); ax.set_axis_off()
ax.add_collection(LineCollection(Zm.FOSSES, colors="#2f6fc8", linewidths=0.6, alpha=0.75))
halo = lambda w=3, a=0.8: [pe.withStroke(linewidth=w, foreground=(1, 1, 1, a))]
for g_, noms in Zm.GROUPES.items():
    for x, y, a in Zm.place(noms, 2 if g_ in ("l'Oust", "canal de Nantes à Brest") else 1):
        ax.text(x, y, g_, rotation=a, rotation_mode="anchor", ha="center", va="center", fontproperties=pol("italique", 14), color="#0b3470", path_effects=halo(2.5, 0.75))
for t_, x, y in Zm.LIEUX:
    if t_ in Zm.GRANDS and Zm.XA < x < Zm.XB - 300 and Zm.YA < y < Zm.YB:
        ax.plot(x, y, "o", ms=5, mfc=M.ENCRE, mec="white", mew=0.8)
        ax.annotate(t_, (x, y), xytext=(5, 4), textcoords="offset points", fontproperties=pol("demi", 16), color=M.ENCRE, path_effects=halo())
ax.plot(*Zm.BANDES, marker="*", ms=17, mfc="#c8442f", mec="white", mew=1)
ax.annotate("les Bandes\nd'en Haut", Zm.BANDES, xytext=(10, -5), ha="left", va="top", textcoords="offset points", fontproperties=pol("demi", 17), color="#a0321f",
            path_effects=halo(3.5, 0.9), linespacing=0.95)
ax.plot([Zm.XA + 250, Zm.XA + 750], [Zm.YA + 200] * 2, color=M.ENCRE, lw=2, solid_capstyle="butt")
ax.text(Zm.XA + 500, Zm.YA + 260, "500 m", ha="center", fontproperties=pol("medium", 12), color=M.ENCRE, path_effects=halo())
ax.set_xlim(Zm.XA, Zm.XB); ax.set_ylim(Zm.YA, Zm.YB)

X0 = MW + 0.022; t = lambda y, s, st, sz, c=M.ENCRE: fig.text(X0, y, s, fontproperties=pol(st, sz), color=c, va="baseline")
t(0.92, "Les Bandes d'en Haut", "demi", 31); t(0.88, "Saint-Jean-la-Poterie", "demi", 22)
t(0.843, "le marais de l'Arz et de l'Oust, jour par jour", "regular", 14, M.GRIS)
DATE = t(0.73, "", "demi", 36, M.COURS); NIVL = t(0.675, "", "medium", 16)
MARP = t(0.635, "", "medium", 16); HA = t(0.595, "", "medium", 16)
cx = fig.add_axes([X0 + 0.025, 0.16, 1 - X0 - 0.04, 0.34], facecolor=M.PAPIER)
LOC = sum(Zm.wk[k] * NIV[k] for k in M.ST)                               # le niveau de l'eau au marais des Bandes
cx.fill_between(J, Zm.zm, np.maximum(LOC, Zm.zm), color="#b9d7f2", lw=0)
cx.plot(J, LOC, color=M.COURS, lw=1.8, label="l'eau au marais des Bandes"); cx.axhline(Zm.zm, color="#8a6d3b", lw=1, ls=(0, (3, 2)))
cx.text(J[-1], Zm.zm + 0.06, f"sol du marais : {Zm.zm:.1f} m", ha="right", va="bottom", fontproperties=pol("medium", 11), color="#8a6d3b")
CUR = cx.axvline(J[0], color="#c8442f", lw=1.4); PT, = cx.plot([J[0]], [LOC.iloc[0]], "o", ms=7, color="#c8442f")
cx.set_xlim(J[0], J[-1]); cx.set_ylim(1.8, max(6.0, LOC.max() + 0.3))
cx.set_xticks([d for d in J if d.day == 1]); cx.set_xticklabels([MOIS[d.month - 1][:4] + ("." if len(MOIS[d.month - 1]) > 4 else "") for d in J if d.day == 1])
for s_ in ("top", "right"): cx.spines[s_].set_visible(False)
cx.tick_params(colors=M.GRIS, labelsize=11); [l_.set_fontproperties(pol("regular", 10.5)) for l_ in cx.get_xticklabels() + cx.get_yticklabels()]
cx.set_ylabel("niveau de l'eau, m NGF", fontproperties=pol("regular", 12), color=M.GRIS); cx.legend(loc="upper right", frameon=False, prop=pol("regular", 11))
fig.text(X0, 0.035, "Modèle : surface d'eau tendue entre les stations de Redon, Avessac,\nRieux et l'Île aux Pies, sur le relief LiDAR HD de l'IGN au pas de 1 m.\n"
         "Hub'Eau, IGN. Ni PPRI ni Vigicrues.", fontproperties=pol("regular", 10), color=M.GRIS, va="baseline", linespacing=1.4)

out = "france/out/redon_bandes_annee_2024_2025.mp4"
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", out], stdin=subprocess.PIPE)
for n, d in enumerate(J):
    niv = {k: float(NIV[k].loc[d]) for k in M.ST}; h, _ = Zm.inonde1(niv); h4 = h[::S, ::S]
    img.set_data(peindre(h4)); ha = np.isfinite(h).sum() / 1e4; pm = 100 * np.isfinite(h4[MAR4]).mean()
    DATE.set_text(f"{d.day} {MOIS[d.month - 1]} {d.year}"); NIVL.set_text(f"L'eau au pied du coteau : {LOC.loc[d]:.2f} m NGF")
    MARP.set_text(f"Le marais des Bandes : {pm:.0f} % sous l'eau"); HA.set_text(f"{ha:,.0f} ha d'eau dans le cadre".replace(",", " "))
    CUR.set_xdata([d, d]); PT.set_data([d], [LOC.loc[d]])
    fig.canvas.draw(); fr = bytes(fig.canvas.buffer_rgba())
    for _ in range(1 if n < len(J) - 1 else FPS * 2): ff.stdin.write(fr)
    if n % 30 == 0: M.log(d.date(), f"{ha:.0f} ha, marais {pm:.0f} %")
ff.stdin.close(); ff.wait(); M.log(out)
