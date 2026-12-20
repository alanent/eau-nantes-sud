"""Une année d'eau à Redon et Saint-Jean-la-Poterie, jour par jour, de septembre 2024 à août 2025 (avec la crue de janvier 2025) :

    python cartes/redon/redon_film.py      ->  out/france/redon_annee_2024_2025.mp4 (1920 × 1080, 12 images par seconde, une image par jour)

Le modèle de simulation/redon/redon_eau.py, appliqué chaque jour aux hauteurs maximales mesurées aux quatre stations (un jour sans mesure prend
la valeur de la veille). Variables : DEBUT, FIN (dates), FPS (12).
"""
import os, subprocess, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.font_manager import FontProperties
sys.path.insert(0, "simulation/redon")
import redon_eau as M

DEBUT, FIN, FPS = os.environ.get("DEBUT", "2024-09-01"), os.environ.get("FIN", "2025-08-31"), int(os.environ.get("FPS", 12))
J = pd.date_range(DEBUT, FIN); NIV = M.NIV.loc[DEBUT:FIN].reindex(J).ffill().bfill()
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
P = "data/france/polices/avenir_"; pol = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=M.PAPIER)
MW = 1080 * (M.XB - M.XA) / (M.YB - M.YA) / 1920
ax = fig.add_axes([0, 0, MW, 1]); ext = (M.XA, M.XB, M.YA, M.YB)
img = ax.imshow(M.peindre(np.full((M.H, M.W), np.nan, "f4"))[::2, ::2], extent=ext, interpolation="antialiased"); ax.set_axis_off()
halo = [pe.withStroke(linewidth=3, foreground=(1, 1, 1, 0.8))]
for n_, x, y in (("Redon", 318617, 6740094), ("Saint-Jean-la-Poterie", 315347, 6738747), ("Rieux", 316492, 6734342), ("Saint-Nicolas-de-Redon", 319705, 6739111),
                 ("Bains-sur-Oust", 319914, 6746101), ("Saint-Perreux", 317047, 6742099), ("Saint-Vincent-sur-Oust", 314276, 6745853), ("Allaire", 312620, 6739037),
                 ("Avessac", 325761, 6740061), ("Fégréac", 321275, 6732721)):
    dr = x > M.XB - 2500; ax.plot(x, y, "o", ms=4, mfc=M.ENCRE, mec="white", mew=0.8)
    ax.annotate(n_, (x, y), xytext=(-5 if dr else 5, 4), textcoords="offset points", ha="right" if dr else "left",
                fontproperties=pol("demi" if n_ in ("Redon", "Saint-Jean-la-Poterie") else "medium", 15 if n_ in ("Redon", "Saint-Jean-la-Poterie") else 11), color=M.ENCRE, path_effects=halo)
for k in M.ST: ax.plot(M.N[k]["x"], M.N[k]["y"], "v", ms=8, mfc="#c8442f", mec="white", mew=0.8)
NIVT = {k: ax.annotate("", (M.N[k]["x"], M.N[k]["y"]), xytext=(8, -4), textcoords="offset points", fontproperties=pol("demi", 12), color="#a0321f", path_effects=halo) for k in M.ST}
ax.set_xlim(M.XA, M.XB); ax.set_ylim(M.YA, M.YB)
X0 = MW + 0.025; t = lambda y, s, st, sz, c=M.ENCRE: fig.text(X0, y, s, fontproperties=pol(st, sz), color=c, va="baseline")
t(0.915, "L'eau à Redon", "demi", 34); t(0.875, "et Saint-Jean-la-Poterie", "demi", 24)
t(0.835, "la Vilaine et l'Oust, jour par jour", "regular", 15, M.GRIS)
DATE = t(0.72, "", "demi", 40, M.COURS); NIVR = t(0.66, "", "medium", 17)
HA = t(0.615, "", "medium", 17); BATS = t(0.57, "", "medium", 17)
cx = fig.add_axes([X0 + 0.02, 0.17, 1 - X0 - 0.045, 0.33], facecolor=M.PAPIER)
cx.plot(J, NIV["redon"], color=M.COURS, lw=1.8, label="la Vilaine à Redon"); cx.plot(J, NIV["avessac"], color="#7a8ea6", lw=1.1, label="la Vilaine à Avessac")
cx.plot(J, NIV["ile_aux_pies"], color="#5aa28c", lw=1.1, label="l'Oust à l'Île aux Pies")
CUR = cx.axvline(J[0], color="#c8442f", lw=1.4); PT, = cx.plot([J[0]], [NIV["redon"].iloc[0]], "o", ms=7, color="#c8442f")
cx.set_xlim(J[0], J[-1]); cx.set_ylim(1.8, max(6.6, NIV.max().max() + 0.3))
cx.set_xticks([d for d in J if d.day == 1]); cx.set_xticklabels([MOIS[d.month - 1][:4] + ("." if len(MOIS[d.month - 1]) > 4 else "") for d in J if d.day == 1])
for s_ in ("top", "right"): cx.spines[s_].set_visible(False)
cx.tick_params(colors=M.GRIS, labelsize=11); [l_.set_fontproperties(pol("regular", 11)) for l_ in cx.get_xticklabels() + cx.get_yticklabels()]
cx.set_ylabel("niveau de l'eau, m NGF", fontproperties=pol("regular", 12), color=M.GRIS)
cx.legend(loc="upper right", frameon=False, prop=pol("regular", 11))
fig.text(X0, 0.035, "Modèle : surface d'eau tendue entre les stations le long des vallées, sur le relief\nLiDAR HD de l'IGN (cases de 5 m). Hub'Eau, IGN. Ni PPRI ni Vigicrues.",
         fontproperties=pol("regular", 10), color=M.GRIS, va="baseline", linespacing=1.4)

out = "out/france/redon_annee_2024_2025.mp4"
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", out], stdin=subprocess.PIPE)
for n, d in enumerate(J):
    niv = {k: float(NIV[k].loc[d]) for k in M.ST}; h, _ = M.inonde(niv); im = M.peindre(h)[::2, ::2]
    img.set_data(im); ha = np.isfinite(h).sum() * M.PAS * M.PAS / 1e4
    for k in M.ST: NIVT[k].set_text(f"{niv[k]:.2f} m")
    DATE.set_text(f"{d.day} {MOIS[d.month - 1]} {d.year}"); NIVR.set_text(f"Redon : {niv['redon']:.2f} m NGF")
    HA.set_text(f"{ha:,.0f} ha sous l'eau".replace(",", " ")); BATS.set_text(f"{M.batiments_touches(h)} bâtiments ont l'eau à leur pied")
    CUR.set_xdata([d, d]); PT.set_data([d], [niv["redon"]])
    fig.canvas.draw(); fr = bytes(fig.canvas.buffer_rgba())
    for _ in range(1 if n < len(J) - 1 else FPS * 2): ff.stdin.write(fr)
    if n % 30 == 0: M.log(d.date(), f"{ha:.0f} ha")
ff.stdin.close(); ff.wait(); M.log(out)
