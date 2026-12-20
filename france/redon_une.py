"""Une seule carte pour l'été et l'hiver autour des Bandes d'en Haut (A3 paysage) :

    PYTHONPATH=france python france/redon_une.py      ->  france/out/redon_large_une_carte_A3.png, .pdf, _apercu.jpg

Le cadre élargi de france/redon_zoom.py (ZOOM=large, 12 × 10,6 km, relief LiDAR au pas de 2 m). Sur la même carte :
  - l'eau de l'été (lit des rivières, canal, plans d'eau, et ce que le niveau d'août recouvre) en bleu soutenu ;
  - ce que la crue de chaque hiver ajoute, en trois teintes de bleu clair selon la hauteur d'eau (moins de 50 cm, 50 cm à 1 m, plus de 1 m) ;
  - la limite de la crue de janvier 2025 en tirets.
Une coupe, des Bandes d'en Haut à Redon, montre le sol et les deux niveaux de l'eau. Variables : DPI (300).
"""
import os, textwrap
os.environ.setdefault("ZOOM", "large")
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.collections import LineCollection
from matplotlib.colors import ListedColormap
from matplotlib.font_manager import FontProperties
from scipy import ndimage
import redon_zoom as Zm
M = Zm.M
RES = Zm.RES; XA, YA, XB, YB = Zm.XA, Zm.YA, Zm.XB, Zm.YB

H_E, ZW_E = Zm.inonde1(M.ETE); H_H, ZW_H = Zm.inonde1(M.HIVER); H_25 = Zm.R["2025"]
ETE = np.isfinite(H_E) | Zm.LIT1 | Zm.PLANS1
# l'eau d'hiver, nettoyée : sans les grains de quelques cases, ni les trous d'îlots minuscules (moins de 0,3 ha)
px_min = int(0.3e4 / RES ** 2)
def nettoie(m):
    m = ndimage.binary_closing(ndimage.binary_opening(m, iterations=1), iterations=2)
    lab, n = ndimage.label(m); t_ = np.bincount(lab.ravel()); t_[0] = 0; m = (t_ >= px_min)[lab]
    lab, n = ndimage.label(~m); t_ = np.bincount(lab.ravel()); petit = t_ < px_min; petit[0] = False; return m | petit[lab]
HIV = nettoie(np.isfinite(H_H)) | ETE; AJOUT = HIV & ~ETE
PROF = ndimage.gaussian_filter(np.nan_to_num(H_H), 1.5)                  # la hauteur d'eau lissée : des bandes de teinte sans grain
CL = np.digitize(PROF, [0.5, 1.0])                                       # 0 : moins de 50 cm, 1 : 50 cm à 1 m, 2 : plus de 1 m
BLEU_ETE = "#1d4a9c"; BLEUS = ["#cfe3f6", "#9cc4ea", "#679cd8"]; BORD = "#4f86c9"

# le fond : les teintes du sol adoucies (mêlées au papier, moins saturées) pour que les bleus ressortent
pap = M.rgb(M.PAPIER); f_ = Zm.FOND / np.maximum(Zm.HS, 1e-3)              # le fond sans son ombrage, qu'on refait plus lisible
gris = f_.mean(-1, keepdims=True); f_ = (f_ * 0.62 + gris * 0.38) * 0.78 + pap * 0.22
# le relief : deux lumières (nord-ouest et ouest), relief grossi 3 fois, adouci sur 3 cases
zs = ndimage.gaussian_filter(Zm.Z1, 1.5); gy, gx = np.gradient(zs * 3.0, float(RES)); sl = np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gx, gy); del gx, gy
hs = sum(w * (np.sin(np.radians(35)) * np.cos(sl) + np.cos(np.radians(35)) * np.sin(sl) * np.cos(np.radians(a) - asp)) for a, w in ((315, 0.7), (270, 0.3)))
del sl, asp; hs = np.clip((hs - np.median(hs)) / 0.30 * 0.17 + 1.0, 0.70, 1.10).astype("f4")[..., None]
im = np.clip(f_ * hs, 0, 1)
for k, c in enumerate(BLEUS):
    s_ = AJOUT & (CL == k); im[s_] = M.rgb(c) * (0.94 + 0.06 * hs[s_])     # l'eau d'hiver : un aplat, le relief à peine visible dessous
im[ETE] = M.rgb(BLEU_ETE)
ha_e, ha_a = ETE.sum() * Zm.A1, AJOUT.sum() * Zm.A1; ha_cl = [(AJOUT & (CL == k)).sum() * Zm.A1 for k in range(3)]
ha_25 = np.isfinite(H_25).sum() * Zm.A1
M.log(f"été {ha_e:.0f} ha ; l'hiver ajoute {ha_a:.0f} ha :", [round(v) for v in ha_cl])

# ---------- la coupe : des Bandes d'en Haut au coteau de Redon ----------
A, B = (Zm.BANDES[0] - 250, Zm.BANDES[1] + 60), (318350, 6740250)
n = int(np.hypot(B[0] - A[0], B[1] - A[1]) / RES); t_ = np.linspace(0, 1, n)
xs, ys = A[0] + t_ * (B[0] - A[0]), A[1] + t_ * (B[1] - A[1]); ii, jj = ((YB - ys) / RES).astype(int), ((xs - XA) / RES).astype(int)
dist = t_ * np.hypot(B[0] - A[0], B[1] - A[1]); sol = ndimage.median_filter(Zm.Z1[ii, jj], 5)
e_ok = np.isfinite(H_E[ii, jj]) | Zm.LIT1[ii, jj]; h_ok = np.isfinite(H_H[ii, jj])
niv_e, niv_h = ZW_E[ii, jj], ZW_H[ii, jj]

DPI = int(os.environ.get("DPI", 300)); MMp = 1 / 25.4; LW, LH = 420, 297
fig = plt.figure(figsize=(LW * MMp, LH * MMp), dpi=DPI, facecolor=M.PAPIER)
P = "france/data/polices/avenir_"; pol = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
def txt(x, y, s, st="regular", t=8, c=M.ENCRE, **kw): return fig.text(x / LW, 1 - y / LH, s, fontproperties=pol(st, t), color=c, **{"va": "baseline", **kw})
halo = lambda w=2.2, a=0.8: [pe.withStroke(linewidth=w, foreground=(1, 1, 1, a))]

MH = LH - 2 * 10; MW = MH * (XB - XA) / (YB - YA); MX, MY = 10, 10
ax = fig.add_axes([MX / LW, 1 - (MY + MH) / LH, MW / LW, MH / LH]); ext = (XA, XB, YA, YB)
ax.imshow(im, extent=ext, interpolation="antialiased")
ax.contour(np.flipud(ndimage.gaussian_filter(HIV.astype("f4")[::2, ::2], 1.0)), [0.5], extent=ext, colors=[BORD], linewidths=0.45)   # le bord de l'eau d'hiver
ax.add_collection(LineCollection(Zm.FOSSES, colors=BLEU_ETE, linewidths=0.28, alpha=0.65))
Q = 4 // RES
ax.contour(np.flipud(ndimage.gaussian_filter(np.isfinite(H_25).astype("f4")[::Q, ::Q], 3)), [0.5], extent=ext, colors=["#b0462c"], linewidths=0.9, linestyles=[(0, (5, 3))])
for g_, noms in Zm.GROUPES.items():
    for x, y, a in Zm.place(noms, 2 if g_ in ("l'Oust", "canal de Nantes à Brest") else 1):
        ax.text(x, y, g_, rotation=a, rotation_mode="anchor", ha="center", va="center", fontproperties=pol("italique", 9.5), color="#0b3470", path_effects=halo(2.2, 0.85))
vus = []
for t0, x, y in sorted(Zm.LIEUX, key=lambda l: l[0] not in Zm.GRANDS):   # les bourgs, et quelques hameaux seulement
    g = t0 in Zm.GRANDS; m_ = 20 if g else 300
    if not (XA + m_ < x < XB - (900 if g else 1300) and YA + m_ < y < YB - m_) or any(np.hypot(x - u, y - v) < (900 if g else 1700) for u, v in vus) \
            or np.hypot(x - Zm.BANDES[0], y - Zm.BANDES[1]) < 1400: continue
    vus.append((x, y)); ax.plot(x, y, "o", ms=3 if g else 1.5, mfc=M.ENCRE if g else "#6b737b", mec="white", mew=0.5)
    ax.annotate(t0, (x, y), xytext=(3.5, -10 if g and y > YB - 300 else 2.5), textcoords="offset points", fontproperties=pol("demi" if g else "regular", 11 if g else 6.3),
                color=M.ENCRE if g else "#59626b", path_effects=halo(2.4, 0.85))
ax.plot([A[0], B[0]], [A[1], B[1]], color=M.ENCRE, lw=0.8, ls=(0, (1, 1.6)))
for p_, l_ in ((A, "A"), (B, "B")):
    ax.text(*p_, l_, ha="center", va="center", fontproperties=pol("demi", 7), color="white", bbox=dict(boxstyle="circle,pad=0.22", fc=M.ENCRE, ec="white", lw=0.6))
ax.plot(*Zm.BANDES, marker="*", ms=13, mfc="#c8442f", mec="white", mew=0.8)
ax.annotate("les Bandes d'en Haut", Zm.BANDES, xytext=(0, 9), ha="center", textcoords="offset points", fontproperties=pol("demi", 11.5), color="#a0321f", path_effects=halo(3, 0.9))
u_ = (XB - XA) / 24
for k in range(4): ax.add_patch(matplotlib.patches.Rectangle((XA + u_ + k * 250, YA + 0.8 * u_ - 18), 250, 36, fc=M.ENCRE if k % 2 == 0 else "white", ec=M.ENCRE, lw=0.5))
for v in (0, 500, 1000): ax.text(XA + u_ + v, YA + 0.8 * u_ + 70, f"{v} m" if v < 1000 else "1 km", ha="center", fontproperties=pol("medium", 6.8), color=M.ENCRE, path_effects=halo())
ax.annotate("", xy=(XB - u_, YA + 2.6 * u_), xytext=(XB - u_, YA + 1.4 * u_), arrowprops=dict(arrowstyle="-|>", color=M.ENCRE, lw=0.8))
ax.text(XB - u_, YA + 2.75 * u_, "N", ha="center", fontproperties=pol("demi", 8), color=M.ENCRE, path_effects=halo())
ax.set_xlim(XA, XB); ax.set_ylim(YA, YB); ax.set_axis_off()

# ---------- la colonne de droite : titre, légende ----------
X = MX + MW + 9; RW = LW - X - 10; XR = X + RW
txt(X, 21, "L'eau de l'été,", "demi", 22); txt(X, 30, "l'eau de l'hiver", "demi", 22)
txt(X, 37.5, "autour des Bandes d'en Haut, Saint-Jean-la-Poterie", "medium", 9, M.GRIS)
def filet(y): fig.lines.append(matplotlib.lines.Line2D([X / LW, XR / LW], [1 - y / LH] * 2, transform=fig.transFigure, color="#cfc8bb", lw=0.5))
def rect(x, y, w, h, c, ec="none", lw=0): fig.patches.append(matplotlib.patches.Rectangle((x / LW, 1 - (y + h) / LH), w / LW, h / LH, transform=fig.transFigure, fc=c, ec=ec, lw=lw))
def trait(x, y, w, c, lw, ls="solid"): fig.lines.append(matplotlib.lines.Line2D([x / LW, (x + w) / LW], [1 - y / LH] * 2, transform=fig.transFigure, color=c, lw=lw, ls=ls))
num = lambda v: f"{v:,.0f} ha".replace(",", "\u202f")
filet(43); y = 50.5
rect(X, y - 4.3, 11, 6, BLEU_ETE)
txt(X + 14, y - 0.6, "L'eau de l'été", "demi", 9.5); txt(X + 14, y + 3.6, "rivières, canal, étangs : toujours là, même en août", "regular", 7, M.GRIS)
txt(XR, y - 0.6, num(ha_e), "demi", 9.5, BLEU_ETE, ha="right"); y += 12
txt(X, y, "Ce que la crue de chaque hiver ajoute", "demi", 9.5); txt(XR, y, num(ha_a), "demi", 9.5, BORD, ha="right"); y += 3
cw = RW / 3
for k, (c, l_) in enumerate(zip(BLEUS, ("moins de 50 cm", "50 cm à 1 m", "plus de 1 m"))):
    rect(X + k * cw, y, cw, 6, c, ec=BORD, lw=0.4)
    txt(X + (k + 0.5) * cw, y + 10, l_, "medium", 7.2, M.ENCRE, ha="center"); txt(X + (k + 0.5) * cw, y + 13.6, num(ha_cl[k]), "regular", 6.8, M.GRIS, ha="center")
txt(X, y + 18.5, "hauteur d'eau atteinte ou dépassée un hiver sur deux", "regular", 6.8, M.GRIS); y += 26
trait(X, y - 1.3, 11, "#b0462c", 1.1, (0, (5, 3)))
txt(X + 14, y - 0.4, "La crue de janvier 2025", "demi", 9.5); txt(X + 14, y + 3.8, "jusqu'où l'eau est montée, la plus haute depuis 2005", "regular", 7, M.GRIS)
txt(XR, y - 0.4, num(ha_25), "demi", 9.5, "#b0462c", ha="right"); y += 11
trait(X, y - 1.3, 11, BLEU_ETE, 0.5); txt(X + 14, y - 0.4, "fossés du marais", "regular", 7.5)
fig.lines.append(matplotlib.lines.Line2D([(X + 43) / LW], [1 - (y - 1.4) / LH], transform=fig.transFigure, marker="*", ms=8, mfc="#c8442f", mec="white", mew=0.5))
txt(X + 47, y - 0.4, "les Bandes d'en Haut", "regular", 7.5); y += 6
filet(y); y += 8

# la coupe
txt(X, y, "En coupe, de A à B", "demi", 9.5); y += 2
cx = fig.add_axes([(X + 6) / LW, 1 - (y + 44) / LH, (RW - 6) / LW, 42 / LH], facecolor=M.PAPIER)
base = 0.0
cx.fill_between(dist, base, sol, color="#e4dccb", lw=0, zorder=2); cx.plot(dist, sol, color="#8a7652", lw=0.7, zorder=3)
cx.fill_between(dist, sol, np.where(h_ok, niv_h, sol), where=h_ok & (niv_h > sol), color=BLEUS[2], lw=0, zorder=1)
cx.fill_between(dist, np.minimum(sol, niv_e) - 1.5, niv_e, where=e_ok, color=BLEU_ETE, lw=0, zorder=2.5)   # le lit : le LiDAR voit la surface de l'eau, le fond (1,5 m) est figuré
niv_l = lambda s: sum(Zm.wk[k] * s[k] for k in M.ST)
vh, ve = niv_l(M.HIVER), niv_l(M.ETE)                                   # les niveaux au marais des Bandes, comme dans les chiffres
cx.axhline(vh, color=BORD, lw=0.7, ls=(0, (3, 2)), zorder=0.5); cx.axhline(ve, color=BLEU_ETE, lw=0.7, ls=(0, (3, 2)), zorder=0.5)
cx.text(dist[-1] * 0.99, vh + 0.25, f"hiver : {vh:.2f} m", ha="right", fontproperties=pol("demi", 7.5), color=BORD, zorder=5)
cx.text(dist[-1] * 0.99, ve - 0.25, f"été : {ve:.2f} m", ha="right", va="top", fontproperties=pol("demi", 7.5), color=BLEU_ETE, zorder=5)
cx.set_ylim(0, 8); cx.set_xlim(0, dist[-1])
for s_ in ("top", "right"): cx.spines[s_].set_visible(False)
for s_ in ("left", "bottom"): cx.spines[s_].set_color(M.GRIS); cx.spines[s_].set_linewidth(0.5)
cx.tick_params(colors=M.GRIS, length=2, width=0.5)
cx.set_xticks(np.arange(0, dist[-1], 500)); cx.set_xticklabels([f"{v / 1000:g} km" for v in np.arange(0, dist[-1], 500)])
for l_ in cx.get_xticklabels() + cx.get_yticklabels(): l_.set_fontproperties(pol("regular", 6.5))
cx.set_ylabel("m NGF", fontproperties=pol("regular", 7), color=M.GRIS)
cx.text(0, 7.75, "A · les Bandes d'en Haut", fontproperties=pol("demi", 7), color=M.ENCRE, va="top")
cx.text(dist[-1], 7.75, "Redon · B", ha="right", fontproperties=pol("demi", 7), color=M.ENCRE, va="top")
cx.text(np.mean(dist[h_ok]) if h_ok.any() else 0, vh + 1.0, "le marais, l'Oust et le canal", ha="center", fontproperties=pol("italique", 7), color="#0b3470")
y += 52; filet(y); y += 8

for a_, b_ in ((f"+{niv_l(M.HIVER) - niv_l(M.ETE):.2f} m", f"de l'été ({niv_l(M.ETE):.2f} m) à la crue de chaque hiver ({niv_l(M.HIVER):.2f} m), au pied du coteau ; {niv_l(M.C25):.2f} m en janvier 2025."),
               (f"{Zm.JOURS.median():.0f} jours", f"par an, en médiane, le marais des Bandes est à moitié sous l'eau (de 0 à {Zm.JOURS.max():.0f} jours selon l'hiver, toujours de décembre à mars)."),
               (f"{len(Zm.TB['hiver'])} / {len(Zm.TB['2025'])}", "bâtiments ont l'eau au pied un hiver sur deux / en janvier 2025. Les Bandes d'en Haut, à 17 m, restent au sec.")):
    txt(X, y, a_, "demi", 12, M.COURS); y += 4.4
    for l_ in textwrap.wrap(b_, 64): txt(X, y, l_, "regular", 7.2, M.ENCRE); y += 3.3
    y += 4.2
y = LH - 26
for l_ in textwrap.wrap("Été : médiane des niveaux d'août ; hiver : médiane des maxima annuels (un hiver sur deux). Le niveau vient des stations de Redon, "
                        "Avessac, Rieux et l'Île aux Pies, tendu le long des vallées, sur le relief LiDAR HD au pas de 2 m ; une case n'est en eau que si elle "
                        "est reliée à la rivière. Dans la coupe, le fond du lit est figuré. Modèle statique, ni PPRI ni Vigicrues.", 74):
    txt(X, y, l_, "regular", 6.2, M.GRIS); y += 2.7
txt(X, LH - 5, "IGN (LiDAR HD, CoSIA, BD TOPO), ASP (RPG), Hub'Eau. Licence Ouverte.", "regular", 6.2, M.GRIS)
F_ = "france/out/redon_large_une_carte_A3"
for e_ in ("png", "pdf"): fig.savefig(f"{F_}.{e_}", dpi=DPI, facecolor=M.PAPIER)
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
i_ = Image.open(f"{F_}.png"); i_.thumbnail((2400, 2400)); i_.convert("RGB").save(f"{F_}_apercu.jpg", quality=88)
M.log(f"{F_}.png, .pdf, _apercu.jpg")
