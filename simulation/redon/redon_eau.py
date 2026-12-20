"""L'eau de Redon et de Saint-Jean-la-Poterie, de l'été à l'hiver : jusqu'où montent la Vilaine et l'Oust dans leurs marais.

    ZONE=redon python telechargement/donnees_lf.py mnt cosia wfs rpg batiments communes lieux   ->  data/redon/ (relief LiDAR HD à 5 m, CoSIA, BD TOPO, RPG)
    python simulation/redon/redon_niveaux.py                                                        ->  data/redon/niveaux.json (hauteurs d'eau depuis 2005)
    python simulation/redon/redon_eau.py                                                            ->  out/france/redon_ete_hiver_A3.png et .pdf

Le modèle : une surface d'eau tendue entre quatre stations, puis le relief.
  1. À chaque station (la Vilaine à Avessac, à Redon et à Rieux ; l'Oust à l'Île aux Pies), un niveau d'eau en m NGF, tiré des
     mesures quotidiennes de Hub'Eau : la médiane des jours d'août pour l'été ; pour l'hiver, la médiane des maxima annuels, la
     crue qu'un hiver sur deux atteint ou dépasse.
  2. Entre les stations, le niveau est interpolé selon la distance parcourue dans la vallée, et non à vol d'oiseau : l'eau de
     l'Oust ne prend pas le niveau de la Vilaine d'Avessac à travers la colline. Cette distance est un plus court chemin sur une
     grille de 25 m, qui coûte 1 dans le fond des vallées (sous 12 m NGF) et 40 sur les coteaux. Poids : 1 / (d + 300 m)².
  3. Une case de 5 m est en eau si son sol (LiDAR HD de l'IGN) est sous ce niveau ET si elle est reliée au lit de la Vilaine, de
     l'Oust, de l'Arz, de l'Isac ou du canal par d'autres cases en eau : une prairie basse derrière une digue reste sèche.
     La hauteur d'eau est la différence entre le niveau et le sol.
C'est un modèle « statique » : il donne l'étendue d'un niveau atteint, pas la durée de la crue, ni l'eau de pluie qui stagne
dans les prés. Il ne remplace ni le plan de prévention du risque inondation, ni Vigicrues.
Le calcul est gardé dans data/redon/eau.npz (REFAIRE=1 pour le refaire). Variables : DPI (300).
"""
import json, os, time
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import shape
from skimage.graph import MCP_Geometric

t0 = time.time(); D = "data/redon"; os.makedirs("out/france", exist_ok=True)
XA, YA, XB, YB = 308000, 6731000, 326000, 6748000; PAS = 5; TR = from_origin(XA, YB, PAS, PAS)
Z = np.load(f"{D}/mnt_5m.npy").astype("f4"); H, W = Z.shape
N = json.load(open(f"{D}/niveaux.json")); ST = list(N)                  # avessac, ile_aux_pies, redon, rieux
NIV = pd.DataFrame({k: pd.Series(s["h"]) for k, s in N.items()}); NIV.index = pd.to_datetime(NIV.index); NIV = NIV.sort_index().asfreq("D")
log = lambda *a: print(f"[{time.time() - t0:5.0f} s]", *a, flush=True)
ij = lambda x, y: (int((YB - y) / PAS), int((x - XA) / PAS))

# ---------- les niveaux des scénarios ----------
def an_hydro(ix): return np.where(ix.month >= 9, ix.year + 1, ix.year)   # l'année hydrologique, de septembre à août
def max_annuels(s):
    s = s.dropna(); g = s.groupby(an_hydro(s.index)); n = g.apply(lambda v: ((v.index.month <= 3) | (v.index.month >= 12)).sum())
    return g.max()[n >= 100]                                             # seulement les hivers (décembre à mars) mesurés à plus de 80 %
ETE = {k: float(NIV[k][NIV.index.month == 8].median()) for k in ST}
HIVER = {k: float(max_annuels(NIV[k]).median()) for k in ST}
J25 = NIV["redon"]["2025-01-01":"2025-02-28"].idxmax(); C25 = {k: float(NIV[k][J25 - pd.Timedelta(days=1):J25 + pd.Timedelta(days=1)].max()) for k in ST}
SCEN = {"ete": ETE, "hiver": HIVER, "2025": C25}
for n_, s_ in SCEN.items(): log(n_, {k: round(v, 2) for k, v in s_.items()})

# ---------- le lit des rivières : les cases toujours en eau, d'où part l'inondation ----------
def geo(f): return json.load(open(f))["features"]
SURF = [f for f in geo(f"{D}/surfaces_hydro.geojson") if f["geometry"] and f["properties"].get("nature") in ("Ecoulement naturel", "Canal", "Ecoulement canalisé")]
GRANDS = ("la Vilaine", "Rivière l'Oust", "l'Oust", "l'Arz", "Cours de Arz", "l'Isac", "Canal de Nantes à Brest", "l'Oust/Canal de Nantes à Brest", "Bras de Mélétant")
TRON = [f for f in geo(f"{D}/troncons_hydro.geojson") if f["geometry"] and f["properties"].get("cpx_toponyme_de_cours_d_eau") in GRANDS]
LIT = rasterize([(shape(f["geometry"]), 1) for f in SURF] + [(shape(f["geometry"]).buffer(6), 1) for f in TRON], (H, W), transform=TR, dtype="u1").astype(bool)
PLANS = rasterize([(shape(f["geometry"]), 1) for f in geo(f"{D}/surfaces_hydro.geojson") if f["geometry"]], (H, W), transform=TR, dtype="u1").astype(bool) & ~LIT
log(f"lit des rivières : {LIT.sum() * PAS * PAS / 1e4:.0f} ha ; autres plans d'eau : {PLANS.sum() * PAS * PAS / 1e4:.0f} ha")

# ---------- la distance dans la vallée, de chaque station ----------
F = 5; Zg = Z[:H // F * F, :W // F * F].reshape(H // F, F, W // F, F).min((1, 3))
COUT = np.where(Zg < 12, 1.0, 40.0)
DIST = {}
for k in ST:
    i, j = ij(N[k]["x"], N[k]["y"]); i, j = min(i // F, Zg.shape[0] - 1), min(j // F, Zg.shape[1] - 1)
    d_, _ = MCP_Geometric(COUT).find_costs([(i, j)]); DIST[k] = ndimage.zoom(d_ * PAS * F, (H / d_.shape[0], W / d_.shape[1]), order=1)[:H, :W].astype("f4")
POIDS = {k: 1 / (DIST[k] + 300) ** 2 for k in ST}; SP = sum(POIDS.values())
for k in ST: POIDS[k] /= SP
log("distances dans la vallée")

def niveau(niv): return sum(POIDS[k] * niv[k] for k in ST)               # la surface de l'eau, m NGF
STRUCT = np.ones((3, 3), bool)
def inonde(niv, z=Z, lit=LIT):
    zw = niveau(niv); sous = (z < zw) | lit
    lab, n = ndimage.label(sous, STRUCT); garde = np.zeros(n + 1, bool); garde[np.unique(lab[lit])] = True; garde[0] = False
    eau = garde[lab]; return np.where(eau, np.maximum(zw - z, 0.0), np.nan).astype("f4"), zw

# ---------- les bâtiments ----------
BAT = [f for f in geo(f"{D}/batiments.geojson") if f["geometry"]]
BAT_ID = rasterize([(shape(f["geometry"]), k + 1) for k, f in enumerate(BAT)], (H, W), transform=TR, dtype="i4", all_touched=True)
def batiments_touches(h, seuil=0.0):
    t_ = BAT_ID[(np.nan_to_num(h, nan=-1) > seuil) & (BAT_ID > 0)]; return len(np.unique(t_))

# ---------- le fond : l'occupation du sol, peinte en aplats clairs, sous un relief ombré ----------
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], "f4") / 255
PAPIER, ENCRE, GRIS, COURS = "#f6f3ec", "#1c2733", "#56606a", "#1c58b5"
COUL = {"cultures": "#f4eed6", "prairies": "#dfe8c2", "arbres": "#bcd4a6", "landes": "#e4dcb0", "nu": "#e6e0d3", "route": "#d9d3c9", "bati": "#a59c92"}
cos = np.load(f"{D}/cosia_5m.npy")
CLS = np.full(256, "cultures", object)
for c_, m_ in {0: "bati", 1: "prairies", 2: "route", 3: "route", 4: "nu", 5: "prairies", 7: "arbres", 8: "arbres", 9: "landes", 10: "cultures",
               11: "prairies", 12: "cultures", 13: "cultures", 14: "route", 15: "landes"}.items(): CLS[c_] = m_
rpg = rasterize([(shape(f["geometry"]), int(f["properties"]["code_group"])) for f in geo(f"{D}/rpg.geojson")
                 if f["geometry"] and str(f["properties"].get("code_group", "")).isdigit()], (H, W), transform=TR, dtype="u1")
nom = CLS[cos]; nom[np.isin(rpg, (17, 18, 19)) & np.isin(nom, ("cultures", "nu", "landes"))] = "prairies"   # prairies permanentes et temporaires du RPG
nom[np.isin(rpg, (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 14, 15, 16, 24, 25, 26)) & (nom == "prairies")] = "cultures"
FOND = np.zeros((H, W, 3), "f4")
for m_, c_ in COUL.items(): FOND[nom == m_] = rgb(c_)
# le relief ombré : soleil de nord-ouest, relief grossi 3 fois (les coteaux de la vallée sont bas), mêlé à un ombrage doux
zs = ndimage.gaussian_filter(Z, 1.2); gy, gx = np.gradient(zs * 3, PAS); az, al = np.radians(315), np.radians(40)
sl = np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gx, gy)
hs = np.sin(al) * np.cos(sl) + np.cos(al) * np.sin(sl) * np.cos(az - asp)
hs = np.clip((hs - hs.mean()) / 0.35 * 0.16 + 1.0, 0.72, 1.12)[..., None]
FOND = np.clip(FOND * hs, 0, 1)
EAU_P = rgb("#2f6fc8")                                                # le lit des rivières et les plans d'eau, en été

def peindre(h, base=None):
    im = FOND.copy(); ok = np.isfinite(h)
    prof = np.clip(np.nan_to_num(h) / 2.5, 0, 1) ** 0.7                # de l'eau mince (bleu clair) à 2,5 m d'eau (bleu soutenu)
    c_ = rgb("#b9d7f2")[None] * (1 - prof[ok, None]) + rgb("#3f7fd0")[None] * prof[ok, None]
    im[ok] = im[ok] * 0.10 + c_ * 0.90 * hs[ok]  ** 0.25
    im[LIT | PLANS] = EAU_P; return im

if __name__ == "__main__":
    fc = f"{D}/eau.npz"
    if os.path.exists(fc) and not os.environ.get("REFAIRE"): R = dict(np.load(fc))
    else:
        R = {}
        for n_, s_ in SCEN.items(): R[n_], _ = inonde(s_); log(n_, f"{np.isfinite(R[n_]).sum() * PAS * PAS / 1e4:.0f} ha en eau")
        np.savez_compressed(fc, **R)
    STAT = {n_: dict(ha=float(np.isfinite(R[n_]).sum() * PAS * PAS / 1e4), bat=batiments_touches(R[n_]),
                     bat30=batiments_touches(R[n_], 0.3), hmoy=float(np.nanmean(R[n_]))) for n_ in R}
    for n_, s_ in STAT.items(): log(n_, s_)
    json.dump(dict(scenarios=SCEN, stats=STAT, jour_2025=str(J25.date())), open(f"{D}/eau_stats.json", "w"), ensure_ascii=False, indent=1)


    # ---------- l'affiche, A3 paysage ----------
    DPI = int(os.environ.get("DPI", 300)); MM = 1 / 25.4; LW, LH = 420, 297
    fig = plt.figure(figsize=(LW * MM, LH * MM), dpi=DPI, facecolor=PAPIER)
    P = "data/france/polices/avenir_"; pol = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
    def txt(x, y, s, st="regular", t=8, c=ENCRE, **kw): return fig.text(x / LW, 1 - y / LH, s, fontproperties=pol(st, t), color=c, **{"va": "baseline", **kw})
    txt(14, 22, "Redon et Saint-Jean-la-Poterie : l'eau de l'été, l'eau de l'hiver", "demi", 25)
    txt(14, 31.5, "Jusqu'où la Vilaine et l'Oust montent dans leurs marais, d'août à la crue de chaque hiver. Modèle sur le relief LiDAR HD de l'IGN "
        "(cases de 5 m) et vingt ans de hauteurs d'eau mesurées à quatre stations.", "regular", 10.5, GRIS)

    MW, MH = 186, 186 * (YB - YA) / (XB - XA); MY = 40
    ext = (XA, XB, YA, YB)
    COMM = [("Redon", 318617, 6740094, 1), ("Saint-Jean-\nla-Poterie", 315347, 6738747, 1), ("Rieux", 316492, 6734342, 0), ("Saint-Nicolas-\nde-Redon", 319705, 6739111, 0),
            ("Bains-sur-Oust", 319914, 6746101, 0), ("Saint-Perreux", 317047, 6742099, 0), ("Saint-Vincent-\nsur-Oust", 314276, 6745853, 0), ("Allaire", 312620, 6739037, 0),
            ("Avessac", 325761, 6740061, 0), ("Fégréac", 321275, 6732721, 0), ("Sainte-Marie", 325142, 6744531, 0), ("Saint-Jacut-\nles-Pins", 309025, 6744528, 0)]
    RIV = [("la Vilaine", 323300, 6741050, -18), ("la Vilaine", 316500, 6736350, 50), ("l'Oust", 315200, 6744600, -40), ("l'Arz", 310800, 6741400, 10),
           ("l'Isac", 322800, 6735900, 15), ("canal de Nantes à Brest", 319300, 6743400, 70)]
    hiver_contour = np.isfinite(R["hiver"]).astype("f4")

    def carte(x0, h, titre, sous, contour=False):
        ax = fig.add_axes([x0 / LW, 1 - (MY + MH) / LH, MW / LW, MH / LH]); ax.imshow(peindre(h), extent=ext, interpolation="antialiased")
        if contour:
            ax.contour(np.flipud(ndimage.gaussian_filter(hiver_contour, 2)), [0.5], extent=ext, colors=["#3f7fd0"], linewidths=0.7, linestyles=[(0, (3, 2))])
        for n_, x, y, g in COMM:
            ax.plot(x, y, "o", ms=2.6 if g else 1.8, mfc=ENCRE, mec="white", mew=0.6); dr = x > XB - 2500   # près du bord droit : le nom à gauche du point
            ax.annotate(n_, (x, y), xytext=(-4 if dr else 4, 3), ha="right" if dr else "left", textcoords="offset points", fontproperties=pol("demi" if g else "medium", 8.5 if g else 6.8), color=ENCRE,
                        path_effects=[matplotlib.patheffects.withStroke(linewidth=2.2, foreground=(1, 1, 1, 0.8))], linespacing=0.95)
        for n_, x, y, a in RIV:
            ax.text(x, y, n_, rotation=a, fontproperties=pol("italique", 7.5), color="#0b3470", ha="center", va="center",
                    path_effects=[matplotlib.patheffects.withStroke(linewidth=2, foreground=(1, 1, 1, 0.7))])
        for k in ST:
            ax.plot(N[k]["x"], N[k]["y"], marker="v" if True else "o", ms=4.5, mfc="#c8442f", mec="white", mew=0.6)
        ax.set_xlim(XA, XB); ax.set_ylim(YA, YB); ax.set_axis_off()
        txt(x0, MY - 2.5, titre, "demi", 14); txt(x0 + MW, MY - 2.5, sous, "medium", 9, GRIS, ha="right")
        return ax
    import matplotlib.patheffects
    st_, sh_ = STAT["ete"], STAT["hiver"]
    a1 = carte(14, R["ete"], "En été", f"niveau d'août : {ETE['redon']:.2f} m à Redon · {st_['ha']:.0f} ha d'eau", contour=True)
    a2 = carte(14 + MW + 6, R["hiver"], "En hiver", f"la crue de chaque hiver : {HIVER['redon']:.2f} m à Redon · {sh_['ha']:.0f} ha d'eau")
    # l'échelle et le nord, sur la carte d'été
    a1.plot([XA + 800, XA + 2800], [YA + 700] * 2, color=ENCRE, lw=1.2, solid_capstyle="butt"); a1.text(XA + 1800, YA + 900, "2 km", ha="center", fontproperties=pol("medium", 7), color=ENCRE)
    # les stations, nommées sur la carte d'hiver avec leur niveau
    for k, (dx, dy, ha) in {"avessac": (-5, -11, "right"), "ile_aux_pies": (6, 2, "left"), "redon": (6, -11, "left"), "rieux": (6, -3, "left")}.items():
        a2.annotate(f"{HIVER[k]:.2f} m", (N[k]["x"], N[k]["y"]), xytext=(dx, dy), textcoords="offset points", ha=ha, fontproperties=pol("demi", 7.5), color="#a0321f",
                    path_effects=[matplotlib.patheffects.withStroke(linewidth=2.2, foreground="white")])
        a1.annotate(f"{ETE[k]:.2f} m", (N[k]["x"], N[k]["y"]), xytext=(dx, dy), textcoords="offset points", ha=ha, fontproperties=pol("demi", 7.5), color="#a0321f",
                    path_effects=[matplotlib.patheffects.withStroke(linewidth=2.2, foreground="white")])

    # ---------- le bandeau du bas : l'année de l'eau à Redon, la légende, les chiffres ----------
    BY = MY + MH + 9
    ax = fig.add_axes([24 / LW, 1 - (LH - 19) / LH, 196 / LW, (LH - 19 - BY - 7) / LH], facecolor=PAPIER)
    jours = pd.date_range("2023-09-01", "2024-08-31")                     # une année hydrologique quelconque (366 jours), pour l'axe
    def cycle(k):
        s = NIV[k].dropna(); doy = ((s.index - pd.to_datetime(np.where(s.index.month >= 9, s.index.year, s.index.year - 1).astype(str) + "-09-01")).days)
        g = s.groupby(doy); return g.quantile(0.1).reindex(range(366)), g.median().reindex(range(366)), g.quantile(0.9).reindex(range(366))
    for k, c_, lab in (("avessac", "#7a8ea6", "la Vilaine à Avessac"), ("redon", COURS, "la Vilaine à Redon")):
        q1, q5, q9 = (v.rolling(9, center=True, min_periods=1).mean() for v in cycle(k))
        ax.fill_between(jours, q1, q9, color=c_, alpha=0.13, lw=0); ax.plot(jours, q5, color=c_, lw=1.6, label=f"{lab}, médiane 2005-2026")
    s25 = NIV["redon"]["2024-09-01":"2025-08-31"]; ax.plot(jours[:len(s25)], s25.values, color=ENCRE, lw=0.6, alpha=0.8, label="Redon, de septembre 2024 à août 2025")
    for v, n_, c_ in ((ETE["redon"], "été", "#c8442f"), (HIVER["redon"], "crue de chaque hiver", "#c8442f")):
        bas = n_ == "été"; ax.axhline(v, color=c_, lw=0.6, ls=(0, (2, 2)))
        ax.text(jours[-1], v + (-0.07 if bas else 0.05), f"{n_} à Redon : {v:.2f} m", ha="right", va="top" if bas else "bottom", fontproperties=pol("medium", 7), color=c_)
    ax.set_ylim(1.6, 6.6); ax.set_xlim(jours[0], jours[-1])
    import matplotlib.dates as mdates
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonthday=15)); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, p: "sept oct nov déc janv févr mars avr mai juin juil août".split()[mdates.num2date(v).month - 9 if mdates.num2date(v).month >= 9 else mdates.num2date(v).month + 3]))
    for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
    for s_ in ("left", "bottom"): ax.spines[s_].set_color(GRIS); ax.spines[s_].set_linewidth(0.5)
    ax.tick_params(colors=GRIS, labelsize=7, length=2, width=0.5)
    for l_ in ax.get_xticklabels() + ax.get_yticklabels(): l_.set_fontproperties(pol("regular", 7))
    ax.set_ylabel("niveau de l'eau, m NGF", fontproperties=pol("regular", 7), color=GRIS)
    lg = ax.legend(loc="upper left", frameon=False, prop=pol("regular", 6.8), bbox_to_anchor=(0.01, 1.02)); [t.set_color(ENCRE) for t in lg.get_texts()]
    txt(24, BY + 2, "L'année de l'eau, jour par jour (la bande : 8 années sur 10)", "demi", 9.5)
    ax.annotate(f"janvier 2025 : {C25['redon']:.2f} m", (J25 - pd.Timedelta(days=366), C25["redon"]), xytext=(8, -2), textcoords="offset points",
                fontproperties=pol("medium", 7), color=ENCRE, va="center")

    # les chiffres et la légende
    X2 = 236; y = BY + 2
    txt(X2, y, "Ce que l'hiver ajoute", "demi", 9.5)
    L = [(f"{sh_['ha'] - st_['ha']:.0f} ha", f"de prés, de marais et de berges passent sous l'eau, {sh_['ha'] / st_['ha']:.0f} fois la surface de l'été."),
         (f"+{HIVER['redon'] - ETE['redon']:.2f} m", f"à Redon ; +{HIVER['avessac'] - ETE['avessac']:.2f} m à Avessac et +{HIVER['ile_aux_pies'] - ETE['ile_aux_pies']:.2f} m sur l'Oust à l'Île aux Pies."),
         (f"{sh_['bat']}", f"bâtiments ont de l'eau à leur pied ({sh_['bat30']} sous plus de 30 cm), sur les {len(BAT):,} du cadre.".replace(",", " ")),
         (f"{STAT['2025']['ha']:.0f} ha", f"en janvier 2025 ({C25['redon']:.2f} m à Redon, la plus haute de la série) ; {STAT['2025']['bat']} bâtiments touchés.")]
    for a_, b_ in L:
        y += 8.6; txt(X2, y, a_, "demi", 12, COURS); txt(X2 + 25, y, b_, "regular", 7.6, ENCRE, wrap=True)
    # légende des couleurs
    y += 10; lx = X2
    def pastille(x, y, c, s):
        fig.patches.append(matplotlib.patches.Rectangle((x / LW, 1 - (y + 0.4) / LH), 5 / LW, 3.2 / LH, transform=fig.transFigure, facecolor=c, edgecolor="none"))
        txt(x + 6.5, y + 0.3, s, "regular", 7, ENCRE)
    pastille(lx, y - 2.6, "#2f6fc8", "lit des rivières, étangs"); pastille(lx + 44, y - 2.6, "#b9d7f2", "eau mince"); pastille(lx + 70, y - 2.6, "#3f7fd0", "2,5 m d'eau et plus")
    y += 5.5; pastille(lx, y - 2.6, COUL["prairies"], "prairies"); pastille(lx + 26, y - 2.6, COUL["cultures"], "cultures"); pastille(lx + 52, y - 2.6, COUL["arbres"], "bois")
    pastille(lx + 72, y - 2.6, COUL["bati"], "bâti")
    fig.lines.append(matplotlib.lines.Line2D([(lx + 100) / LW, (lx + 105) / LW], [1 - (y - 1) / LH] * 2, transform=fig.transFigure, color="#3f7fd0", lw=0.8, ls=(0, (3, 2))))
    txt(lx + 106.5, y + 0.3, "l'eau de l'hiver", "regular", 7, ENCRE)
    fig.lines.append(matplotlib.lines.Line2D([(lx + 126) / LW], [1 - (y - 1.1) / LH], transform=fig.transFigure, marker="v", ms=4.5, mfc="#c8442f", mec="white", mew=0.6))
    txt(lx + 128.5, y + 0.3, "station", "regular", 7, ENCRE)
    txt(X2, LH - 13, "Été : médiane des niveaux d'août. Hiver : médiane des maxima de chaque année (atteinte ou dépassée un hiver sur deux). Entre les stations, le niveau suit "
        "la vallée ; une case n'est en eau que si elle est reliée à la rivière. Modèle statique, ni PPRI ni Vigicrues.", "regular", 6.2, GRIS, wrap=True)
    txt(14, LH - 6, "Sources : IGN (LiDAR HD, CoSIA, BD TOPO), ASP (RPG), Hub'Eau (SCHAPI, DREAL Bretagne, Institut d'aménagement de la Vilaine). Licence Ouverte. "
        "Niveaux en mètres NGF ; Avessac et Rieux calés sur Redon par leurs basses eaux d'été.", "regular", 6.2, GRIS)
    for e_ in ("png", "pdf"): fig.savefig(f"out/france/redon_ete_hiver_A3.{e_}", dpi=DPI, facecolor=PAPIER)
    Image = __import__("PIL.Image").Image; Image.MAX_IMAGE_PIXELS = None
    im = Image.open("out/france/redon_ete_hiver_A3.png"); im.thumbnail((2400, 2400)); im.convert("RGB").save("out/france/redon_ete_hiver_A3_apercu.jpg", quality=88)
    log("out/france/redon_ete_hiver_A3.png, .pdf, _apercu.jpg")
