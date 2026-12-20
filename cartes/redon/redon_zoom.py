"""Zoom sur Saint-Jean-la-Poterie : les Bandes d'en Haut et le marais de l'Arz et de l'Oust, en été et en hiver (A3 paysage) :

    ZONE=redon_bandes RES=1 python telechargement/donnees_lf.py fin lieux    ->  data/redon_bandes/ (relief, surface et CoSIA LiDAR au pas de 1 m)
    python cartes/redon/redon_zoom.py                    ->  out/france/redon_bandes_ete_hiver_A3.png, .pdf, _apercu.jpg
    ZONE=redon_large RES=2 python telechargement/donnees_lf.py fin lieux     ->  data/redon_large/ (au pas de 2 m)
    ZOOM=large python cartes/redon/redon_zoom.py         ->  out/france/redon_large_ete_hiver_A3... : le même zoom, élargi à 12 × 10,6 km
                                                                         (l'Arz en amont, Saint-Vincent-sur-Oust, Redon en entier, le marais vers Rieux)

Le même modèle que simulation/redon/redon_eau.py, au pas de 1 m sur un cadre de 5 × 4,4 km :
  - le niveau de l'eau est celui du grand modèle (surface tendue entre les quatre stations le long des vallées), rééchantillonné au mètre ;
  - une case de 1 m est en eau si son sol est sous ce niveau et si elle est reliée au lit des rivières, ou au cœur de l'eau du grand
    modèle (plus de 30 cm d'eau à 5 m) : les levées, les chemins et les talus de 1 à 3 m de large comptent désormais ;
  - le marais des Bandes (le fond plat sous 4,5 m NGF, à moins de 900 m des Bandes d'en Haut) : le nombre de jours par an où l'eau le
    recouvre à moitié, de 2006 à 2026. Avant novembre 2020 (Île aux Pies) et 2021 (Rieux), le niveau de ces deux stations est estimé
    par régression sur Redon et Avessac, mesurées depuis 2005.
Variables : DPI (300).
"""
import json, os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.font_manager import FontProperties
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import shape, box, Point, LineString
from shapely.ops import linemerge, unary_union
sys.path.insert(0, "simulation/redon")
import redon_eau as M

CADRES = {"bandes": dict(don="data/redon_bandes", cadre=(314700, 6737900, 319700, 6742300), res=1, fichier="redon_bandes", echelle=500, esp=380, lieu_t=6, riv_t=8.5,
                         titre="Saint-Jean-la-Poterie : les Bandes d'en Haut, l'été et l'hiver",
                         sous="Au pied des Bandes d'en Haut, le marais où l'Arz rejoint l'Oust, entre le bourg, Saint-Perreux et Redon. Le même modèle que la carte de Redon, "
                              "sur le relief LiDAR HD au pas de 1 m.", grands=None),
          "large": dict(don="data/redon_large", cadre=(310000, 6735300, 322000, 6745900), res=2, fichier="redon_large", echelle=1000, esp=1000, lieu_t=5.4, riv_t=8, bandes_g=True, marge=1100,
                        titre="Autour des Bandes d'en Haut : l'Arz, l'Oust et la Vilaine, l'été et l'hiver",
                        sous="De Saint-Vincent-sur-Oust aux marais vers Rieux, d'Allaire à Redon : les Bandes d'en Haut dans leurs vallées. Le même modèle que la carte de Redon, "
                             "sur le relief LiDAR HD au pas de 2 m.",
                        grands=[("Redon", 318617, 6740094), ("Saint-Jean-la-Poterie", 315347, 6738747), ("Saint-Perreux", 317047, 6742099), ("Saint-Vincent-sur-Oust", 314276, 6745853),
                                ("Saint-Nicolas-de-Redon", 319705, 6739111), ("Allaire", 312620, 6739037)]),
          "grand": dict(don="data/redon_grand", cadre=(311400, 6735000, 325800, 6745180), res=2, fichier="redon_grand", echelle=1000, esp=1000, lieu_t=5.4, riv_t=8,
                        bandes_g=True, marge=1100, titre="Le grand Redon : l'Oust, la Vilaine et leurs marais, l'été et l'hiver",
                        sous="Redon au centre, de Saint-Jean-la-Poterie à Sainte-Marie, des Bandes d'en Haut aux marais de Saint-Nicolas. Le même modèle que la carte "
                             "de Redon, sur le relief LiDAR HD au pas de 2 m (cartes/redon/redon_3d.py, CADRE3D=grand).",
                        grands=[("Redon", 318617, 6740094), ("Saint-Jean-la-Poterie", 315347, 6738747), ("Saint-Perreux", 317047, 6742099),
                                ("Saint-Nicolas-de-Redon", 319705, 6739111), ("Allaire", 312620, 6739037), ("Sainte-Marie", 325142, 6744531)])}
ZC = CADRES[os.environ.get("ZOOM", "bandes")]; RES = ZC["res"]
D1 = ZC["don"]; XA, YA, XB, YB = ZC["cadre"]; TR1 = from_origin(XA, YB, RES, RES); CADRE = box(XA, YA, XB, YB)
Z1 = np.load(f"{D1}/mnt_{RES}m.npy").astype("f4"); H1, W1 = Z1.shape; A1 = RES * RES / 1e4   # ha par case
I0, J0, H5, W5 = (M.YB - YB) // 5, (XA - M.XA) // 5, (YB - YA) // 5, (XB - XA) // 5
crop = lambda a: a[I0:I0 + H5, J0:J0 + W5]
up = lambda a, o=1: ndimage.zoom(a, (H1 / a.shape[0], W1 / a.shape[1]), order=o)[:H1, :W1]
BANDES = (315765, 6740981)                                               # les Bandes d'en Haut (le lieu-dit, géocodeur de l'IGN)

# ---------- le lit et le modèle au mètre ----------
LIT1 = rasterize([(shape(f["geometry"]), 1) for f in M.SURF] + [(shape(f["geometry"]).buffer(4), 1) for f in M.TRON], (H1, W1), transform=TR1, dtype="u1").astype(bool)
PLANS1 = rasterize([(shape(f["geometry"]), 1) for f in M.geo(f"{M.D}/surfaces_hydro.geojson") if f["geometry"]], (H1, W1), transform=TR1, dtype="u1").astype(bool) & ~LIT1
def inonde1(niv):
    h5, zw5 = M.inonde(niv); zw1 = up(crop(zw5).astype("f4"))
    coeur = ndimage.binary_erosion(up((np.nan_to_num(crop(h5), nan=-1) > 0.3).astype("u1"), 0).astype(bool), iterations=6 // RES)
    graine = LIT1 | coeur; lab, n = ndimage.label((Z1 < zw1) | graine, M.STRUCT)
    garde = np.zeros(n + 1, bool); garde[np.unique(lab[graine])] = True; garde[0] = False
    return np.where(garde[lab], np.maximum(zw1 - Z1, 0), np.nan).astype("f4"), zw1
R = {n_: inonde1(s_)[0] for n_, s_ in M.SCEN.items()}
ha = {n_: float(np.isfinite(h).sum() * A1) for n_, h in R.items()}; M.log("zoom", {k: round(v) for k, v in ha.items()}, "ha")

# ---------- les bâtiments du cadre ----------
BAT = [shape(f["geometry"]) for f in M.BAT if shape(f["geometry"]).intersects(CADRE)]
BID = rasterize([(g, k + 1) for k, g in enumerate(BAT)], (H1, W1), transform=TR1, dtype="i4", all_touched=True)
def touches(h, s=0.0): return set(np.unique(BID[(np.nan_to_num(h, nan=-1) > s) & (BID > 0)]).tolist()) - {0}
TB = {n_: touches(h) for n_, h in R.items()}; M.log("bâtiments touchés", {k: len(v) for k, v in TB.items()}, "sur", len(BAT))

# ---------- le marais des Bandes : combien de jours par an sous l'eau ----------
Q = 4 // RES; yy, xx = np.mgrid[0:H1:Q, 0:W1:Q]; d_ = np.hypot(XA + xx * RES - BANDES[0], YB - yy * RES - BANDES[1])
MAR = np.zeros((H1, W1), bool); MAR[::Q, ::Q] = (Z1[::Q, ::Q] < 4.5) & (d_ < 900); MAR = ndimage.binary_dilation(MAR, np.ones((Q, Q), bool))
MAR &= Z1 < 4.5; MAR &= ~LIT1
MAR &= np.hypot(*np.meshgrid(XA + (np.arange(W1) + 0.5) * RES - BANDES[0], YB - (np.arange(H1) + 0.5) * RES - BANDES[1])) < 900   # au même cercle, quel que soit le pas
zm = float(np.median(Z1[MAR])); cy, cx = [float(v) for v in ndimage.center_of_mass(MAR)]
pi, pj = int((M.YB - (YB - cy * RES)) / 5), int((XA + cx * RES - M.XA) / 5); wk = {k: float(M.POIDS[k][pi, pj]) for k in M.ST}
NV = M.NIV.copy()
for k in ("ile_aux_pies", "rieux"):                                     # les années sans mesure : estimées sur Redon et Avessac
    ok = NV[[k, "redon", "avessac"]].dropna(); A = np.c_[ok["redon"], ok["avessac"], np.ones(len(ok))]; c_ = np.linalg.lstsq(A, ok[k], rcond=None)[0]
    est = NV["redon"] * c_[0] + NV["avessac"] * c_[1] + c_[2]; NV[k] = NV[k].fillna(est)
    M.log(k, "estimé : écart type", round(float(np.std(A @ c_ - ok[k])), 2), "m")
NV = NV["2005-09-01":"2026-08-31"].dropna(); LOC = sum(wk[k] * NV[k] for k in M.ST)   # le niveau de l'eau au marais des Bandes
EAU_J = LOC > zm; AN = pd.Series(M.an_hydro(NV.index), index=NV.index)
JOURS = EAU_J.groupby(AN).sum().loc[2006:2026]; NJ = JOURS.groupby(level=0).size()
MOIS_J = EAU_J.groupby(NV.index.month).mean() * NV.index.to_series().groupby(NV.index.month).size() / len(JOURS)
M.log(f"marais des Bandes : {MAR.sum() * A1:.0f} ha, sol médian {zm:.2f} m ; jours sous l'eau par an : médiane {JOURS.median():.0f}", dict(JOURS))
part = {n_: float(np.isfinite(R[n_][MAR]).mean()) for n_ in R}; M.log("part du marais en eau", part)

# ---------- le fond au mètre ----------
cos = np.load(f"{D1}/cosia_{RES}m.npy"); nom = M.CLS[cos]
rpg = rasterize([(shape(f["geometry"]), int(f["properties"]["code_group"])) for f in M.geo(f"{M.D}/rpg.geojson")
                 if f["geometry"] and str(f["properties"].get("code_group", "")).isdigit() and shape(f["geometry"]).intersects(CADRE)], (H1, W1), transform=TR1, dtype="u1")
nom[np.isin(rpg, (17, 18, 19)) & np.isin(nom, ("cultures", "nu", "landes"))] = "prairies"
nom[np.isin(rpg, (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 14, 15, 16, 24, 25, 26)) & (nom == "prairies")] = "cultures"
FOND = np.zeros((H1, W1, 3), "f4")
for m_, c_ in M.COUL.items(): FOND[nom == m_] = M.rgb(c_)
del nom, cos, rpg
zs = ndimage.gaussian_filter(Z1, 1.5 / RES); gy, gx = np.gradient(zs * 2.5, float(RES)); az, al = np.radians(315), np.radians(40)
sl = np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gx, gy); hs = np.sin(al) * np.cos(sl) + np.cos(al) * np.sin(sl) * np.cos(az - asp)
del gx, gy, sl, asp
HS = np.clip((hs - np.median(hs)) / 0.35 * 0.16 + 1.0, 0.70, 1.12).astype("f4")[..., None]; del hs
FOND = np.clip(FOND * HS, 0, 1)
def peindre(h):
    im = FOND.copy(); ok = np.isfinite(h); prof = np.clip(np.nan_to_num(h[ok]) / 2.0, 0, 1) ** 0.7
    c_ = M.rgb("#b9d7f2")[None] * (1 - prof[:, None]) + M.rgb("#3f7fd0")[None] * prof[:, None]
    im[ok] = im[ok] * 0.10 + c_ * 0.90 * HS[ok] ** 0.25; im[LIT1 | PLANS1] = M.EAU_P; return im

# ---------- les cours d'eau : les fossés en filets, les rivières nommées ----------
TRS = [f for f in M.geo(f"{M.D}/troncons_hydro.geojson") if f["geometry"] and shape(f["geometry"]).intersects(CADRE)]
FOSSES = [np.asarray(g.coords)[:, :2] for f in TRS if f["properties"].get("nature") in ("Ecoulement naturel", "Canal")
          for g in getattr(shape(f["geometry"]).intersection(CADRE), "geoms", [shape(f["geometry"]).intersection(CADRE)]) if g.geom_type == "LineString"]
GROUPES = {"l'Oust": ("l'Oust", "Rivière l'Oust"), "l'Arz": ("l'Arz",), "la Vilaine": ("la Vilaine", "Fleuve la Vilaine"),
           "canal de Nantes à Brest": ("Canal de Nantes à Brest",), "ruisseau de l'Orgeraie": ("Ruisseau de l'Orgeraie",), "l'Isac": ("l'Isac",)}
def place(noms, n_lab=1):                                               # le milieu du plus long morceau dans le cadre, et l'angle du trait autour
    g = linemerge(unary_union([shape(f["geometry"]) for f in TRS if f["properties"].get("cpx_toponyme_de_cours_d_eau") in noms]).intersection(CADRE.buffer(-250)))
    L = sorted(getattr(g, "geoms", [g]), key=lambda l: -l.length)
    out = []
    for l in L[:n_lab]:
        if l.is_empty or l.length < 300: continue
        a, b = l.interpolate(0.5 * l.length - 120), l.interpolate(0.5 * l.length + 120); p = l.interpolate(0.5 * l.length)
        ang = np.degrees(np.arctan2(b.y - a.y, b.x - a.x)); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
        out.append((p.x, p.y, ang))
    return out
LIEUX = [(f["properties"]["toponyme"], *f["geometry"]["coordinates"]) for f in M.geo(f"{D1}/lieux_dits.geojson") if f["properties"].get("toponyme")]
GRANDS = {"Saint-Jean-la-Poterie", "Redon", "Saint-Perreux"}
if ZC["grands"]:                                                         # le cadre élargi : les bourgs à leur mairie, les lieux-dits de même nom écartés
    GRANDS = {n for n, _, _ in ZC["grands"]}; LIEUX = ZC["grands"] + [l for l in LIEUX if l[0] not in GRANDS]

if __name__ == "__main__":
    # ---------- l'affiche ----------
    DPI = int(os.environ.get("DPI", 300)); MMp = 1 / 25.4; LW, LH = 420, 297
    fig = plt.figure(figsize=(LW * MMp, LH * MMp), dpi=DPI, facecolor=M.PAPIER)
    P = "data/france/polices/avenir_"; pol = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
    def txt(x, y, s, st="regular", t=8, c=M.ENCRE, **kw): return fig.text(x / LW, 1 - y / LH, s, fontproperties=pol(st, t), color=c, **{"va": "baseline", **kw})
    halo = lambda w=2.2, a=0.8: [pe.withStroke(linewidth=w, foreground=(1, 1, 1, a))]
    txt(14, 22, ZC["titre"], "demi", 25); txt(14, 31.5, ZC["sous"], "regular", 10.5, M.GRIS)
    MW = 190; MH = MW * (YB - YA) / (XB - XA); MY = 40; ext = (XA, XB, YA, YB)
    def carte(x0, n_, titre, sous):
        ax = fig.add_axes([x0 / LW, 1 - (MY + MH) / LH, MW / LW, MH / LH]); ax.imshow(peindre(R[n_]), extent=ext, interpolation="antialiased")
        ax.add_collection(LineCollection(FOSSES, colors="#2f6fc8", linewidths=0.35, alpha=0.75))
        if n_ == "ete":
            ax.contour(np.flipud(ndimage.gaussian_filter(np.isfinite(R["hiver"]).astype("f4")[::Q, ::Q], 4)), [0.5], extent=ext, colors=["#3f7fd0"], linewidths=0.8, linestyles=[(0, (3, 2))])
        else:
            tb = [BAT[k - 1] for k in TB[n_]]
            ax.add_collection(PolyCollection([np.asarray(g.exterior.coords)[:, :2] for b in tb for g in getattr(b, "geoms", [b])], facecolors="none", edgecolors="#c8442f", linewidths=0.7))
        for g_, noms in GROUPES.items():
            for x, y, a in place(noms, 2 if g_ in ("l'Oust", "canal de Nantes à Brest") else 1):
                ax.text(x, y, g_, rotation=a, rotation_mode="anchor", ha="center", va="center", fontproperties=pol("italique", ZC["riv_t"] if "ruisseau" not in g_ else 7), color="#0b3470", path_effects=halo(2, 0.75))
        vus = []
        for t_, x, y in sorted(LIEUX, key=lambda l: l[0] not in GRANDS):
            g = t_ in GRANDS; m_ = 20 if g else 150
            if not (XA + m_ < x < XB - (900 if g else ZC.get("marge", 400)) and YA + m_ < y < YB - m_) or any(np.hypot(x - u, y - v) < ZC["esp"] for u, v in vus) \
                    or np.hypot(x - BANDES[0], y - BANDES[1]) < 520 * ZC["esp"] / 380: continue
            vus.append((x, y))
            ax.plot(x, y, "o", ms=2.4 if g else 1.3, mfc=M.ENCRE if g else "#56606a", mec="white", mew=0.4)
            ax.annotate(t_, (x, y), xytext=(3, -8 if g and y > YB - 300 else 2), textcoords="offset points", fontproperties=pol("demi" if g else "regular", 9.5 if g else ZC["lieu_t"]), color=M.ENCRE if g else "#4a535c", path_effects=halo())
        ax.plot(*BANDES, marker="*", ms=10, mfc="#c8442f", mec="white", mew=0.7)
        ax.annotate("les Bandes\nd'en Haut", BANDES, xytext=(-7, -3) if ZC.get("bandes_g") else (7, -3), ha="right" if ZC.get("bandes_g") else "left", va="top", textcoords="offset points", fontproperties=pol("demi", 10), color="#a0321f", path_effects=halo(2.6, 0.9), linespacing=0.95)
        ax.set_xlim(XA, XB); ax.set_ylim(YA, YB); ax.set_axis_off()
        txt(x0, MY - 2.5, titre, "demi", 14); txt(x0 + MW, MY - 2.5, sous, "medium", 9, M.GRIS, ha="right"); return ax
    niv_l = lambda s: sum(wk[k] * s[k] for k in M.ST)
    a1 = carte(14, "ete", "En été", f"l'eau au marais : {niv_l(M.ETE):.2f} m NGF · {ha['ete']:.0f} ha d'eau")
    a2 = carte(14 + MW + 6, "hiver", "En hiver", f"la crue de chaque hiver : {niv_l(M.HIVER):.2f} m NGF · {ha['hiver']:.0f} ha d'eau")
    e_ = ZC["echelle"]; u_ = (XB - XA) / 20
    a1.plot([XA + u_, XA + u_ + e_], [YA + 0.8 * u_] * 2, color=M.ENCRE, lw=1.2, solid_capstyle="butt")
    a1.text(XA + u_ + e_ / 2, YA + 1.04 * u_, f"{e_} m" if e_ < 1000 else f"{e_ // 1000} km", ha="center", fontproperties=pol("medium", 7), color=M.ENCRE, path_effects=halo())

    # ---------- le bas : jours d'eau par an au marais des Bandes, chiffres, légende ----------
    BY = MY + MH + 10
    ax = fig.add_axes([24 / LW, 1 - (LH - 19) / LH, 150 / LW, (LH - 19 - BY - 7) / LH], facecolor=M.PAPIER)
    c_ = ["#3f7fd0" if a_ != 2025 else "#1c58b5" for a_ in JOURS.index]
    ax.bar(JOURS.index, JOURS.values, color=c_, width=0.72); ax.axhline(JOURS.median(), color="#c8442f", lw=0.6, ls=(0, (2, 2)))
    ax.text(2015.6, JOURS.median() + 1.5, f"médiane : {JOURS.median():.0f} jours", fontproperties=pol("medium", 7), color="#c8442f")
    for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
    for s_ in ("left", "bottom"): ax.spines[s_].set_color(M.GRIS); ax.spines[s_].set_linewidth(0.5)
    ax.tick_params(colors=M.GRIS, labelsize=7, length=2, width=0.5); ax.set_xticks(JOURS.index[::2]); ax.set_xticklabels([f"{a_ - 1}-{str(a_)[2:]}" for a_ in JOURS.index[::2]])
    for l_ in ax.get_xticklabels() + ax.get_yticklabels(): l_.set_fontproperties(pol("regular", 6.5))
    ax.set_ylabel("jours", fontproperties=pol("regular", 7), color=M.GRIS); ax.set_xlim(JOURS.index[0] - 0.6, JOURS.index[-1] + 0.6)
    txt(24, BY + 2, "Le marais des Bandes sous l'eau : nombre de jours par hiver", "demi", 9.5)
    # les mois
    bx = fig.add_axes([186 / LW, 1 - (LH - 19) / LH, 42 / LW, (LH - 19 - BY - 7) / LH], facecolor=M.PAPIER)
    ordre = [9, 10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8]; bx.bar(range(12), [MOIS_J.get(m, 0) for m in ordre], color="#3f7fd0", width=0.7)
    bx.set_ylabel("jours", fontproperties=pol("regular", 7), color=M.GRIS); bx.set_xticks(range(12)); bx.set_xticklabels(list("SONDJFMAMJJA")); [s_.set_visible(False) for k, s_ in bx.spines.items() if k in ("top", "right")]
    for k in ("left", "bottom"): bx.spines[k].set_color(M.GRIS); bx.spines[k].set_linewidth(0.5)
    bx.tick_params(colors=M.GRIS, labelsize=6.5, length=2, width=0.5); [l_.set_fontproperties(pol("regular", 6.5)) for l_ in bx.get_xticklabels() + bx.get_yticklabels()]
    txt(186, BY + 2, "par mois, en moyenne", "demi", 9.5)

    X2 = 240; y = BY + 2; txt(X2, y, "Ce que l'hiver change ici", "demi", 9.5)
    L = [(f"{100 * part['ete']:.0f} à {100 * part['hiver']:.0f} %", f"du marais des Bandes ({MAR.sum() * A1:.0f} ha, sol à {zm:.1f} m NGF) sous l'eau, de l'été à la crue de chaque hiver."),
         (f"+{niv_l(M.HIVER) - niv_l(M.ETE):.2f} m", f"pour l'eau au pied du coteau : {niv_l(M.ETE):.2f} m en août, {niv_l(M.HIVER):.2f} m un hiver sur deux, {niv_l(M.C25):.2f} m en janvier 2025."),
         (f"{JOURS.median():.0f} jours", f"par an, en médiane, le marais est à moitié sous l'eau ; de {JOURS.min():.0f} à {JOURS.max():.0f} jours selon l'hiver, de 2006 à 2026."),
         (f"{len(TB['hiver'])} / {len(TB['2025'])}", f"bâtiments (sur {len(BAT)}) ont l'eau au pied un hiver sur deux / en janvier 2025 ; à 17 m, les Bandes d'en Haut restent au sec.")]
    for a_, b_ in L:
        y += 8.4; txt(X2, y, a_, "demi", 12, M.COURS); txt(X2 + 30, y, b_, "regular", 7.4, M.ENCRE, wrap=True)
    y += 9
    def pastille(x, y, c, s, ec="none"):
        fig.patches.append(matplotlib.patches.Rectangle((x / LW, 1 - (y + 0.4) / LH), 5 / LW, 3.2 / LH, transform=fig.transFigure, facecolor=c, edgecolor=ec, lw=0.7))
        txt(x + 6.5, y + 0.3, s, "regular", 7, M.ENCRE)
    pastille(X2, y - 2.6, "#2f6fc8", "rivières, canal"); pastille(X2 + 32, y - 2.6, "#b9d7f2", "eau mince"); pastille(X2 + 56, y - 2.6, "#3f7fd0", "2 m d'eau et plus")
    fig.lines.append(matplotlib.lines.Line2D([(X2 + 94) / LW, (X2 + 99) / LW], [1 - (y - 1) / LH] * 2, transform=fig.transFigure, color="#2f6fc8", lw=0.5))
    txt(X2 + 100.5, y + 0.3, "fossés", "regular", 7, M.ENCRE)
    fig.lines.append(matplotlib.lines.Line2D([(X2 + 116) / LW, (X2 + 121) / LW], [1 - (y - 1) / LH] * 2, transform=fig.transFigure, color="#3f7fd0", lw=0.8, ls=(0, (3, 2))))
    txt(X2 + 122.5, y + 0.3, "l'eau de l'hiver", "regular", 7, M.ENCRE)
    y += 5.5; pastille(X2, y - 2.6, M.COUL["prairies"], "prairies"); pastille(X2 + 26, y - 2.6, M.COUL["cultures"], "cultures"); pastille(X2 + 52, y - 2.6, M.COUL["arbres"], "bois")
    pastille(X2 + 72, y - 2.6, M.COUL["bati"], "bâti"); pastille(X2 + 90, y - 2.6, "none", "l'eau au pied", ec="#c8442f")
    txt(X2, LH - 13, f"Été : médiane des niveaux d'août ; hiver : médiane des maxima annuels. Le niveau vient des stations de Redon, Avessac, Rieux et l'Île aux Pies, "
        f"tendu le long des vallées ; une case n'est en eau que si elle est reliée à la rivière. Modèle statique, ni PPRI ni Vigicrues.", "regular", 6.2, M.GRIS, wrap=True)
    txt(14, LH - 6, "Sources : IGN (LiDAR HD, CoSIA, BD TOPO, géocodage), ASP (RPG), Hub'Eau (SCHAPI, DREAL Bretagne, Institut d'aménagement de la Vilaine). Licence Ouverte. "
        "Niveaux en mètres NGF.", "regular", 6.2, M.GRIS)
    F_ = f"out/france/{ZC['fichier']}_ete_hiver_A3"
    for e_ in ("png", "pdf"): fig.savefig(f"{F_}.{e_}", dpi=DPI, facecolor=M.PAPIER)
    from PIL import Image; Image.MAX_IMAGE_PIXELS = None
    im = Image.open(f"{F_}.png"); im.thumbnail((2400, 2400)); im.convert("RGB").save(f"{F_}_apercu.jpg", quality=88)
    json.dump(dict(ha=ha, part_marais=part, marais_ha=float(MAR.sum() * A1), sol_marais=zm, jours=JOURS.to_dict(), batiments={k: len(v) for k, v in TB.items()}),
              open(f"{D1}/eau_stats.json", "w"), indent=1)
    M.log(f"{F_}.png, .pdf, _apercu.jpg")
