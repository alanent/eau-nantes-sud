"""L'eau de Quimper, de l'été à la crue : jusqu'où montent l'Odet, le Steïr et le Jet dans la ville.

    ZONE=quimper python telechargement/donnees_lf.py mnt cosia wfs rpg        ->  data/quimper/ (relief LiDAR HD à 5 m, CoSIA, BD TOPO, RPG ; le bassin de l'Odet)
    ZONE=quimper_app python telechargement/donnees_lf.py lieux batiments       ->  data/quimper_app/ (les noms et les bâtiments du cadre)
    python simulation/quimper/quimper_niveaux.py                                   ->  data/quimper/niveaux.json (hauteurs d'eau aux quatre stations)
    python app/scripts/app_lieu.py quimper                ->  app/site/quimper/ (la page de l'application)

Le cadre : 15 × 12 km autour de Quimper (Lambert-93 165000–180000 × 6783000–6795000), au pas de 5 m.

Le modèle, fait pour des rivières en pente (à Redon, les marais sont plats ; ici, l'Odet descend de 8 m entre Tréodet et la mer) :
  1. Le lit des rivières (surfaces de la BD TOPO, l'Odet, le Steïr, le Jet et leurs ruisseaux principaux) porte l'eau des basses eaux :
     son altitude LiDAR, lissée vers le bas sur 45 m (les ponts, les berges mal vues), est la « surface de l'été ».
  2. Chaque case prend la surface de l'été du point de lit le plus proche (la « base ») ; sa hauteur au-dessus est la HAND
     (height above nearest drainage).
  3. À chaque station, la montée de l'eau au-dessus de la médiane des jours d'août ; entre les stations, cette montée est
     interpolée selon la distance parcourue dans la vallée (un plus court chemin qui coûte 1 au fond des vallées, à moins de 8 m
     au-dessus du lit, et 40 sur les coteaux), poids 1 / (d + 300 m)². Un « fond » de montée nulle, à 2 km de tout, l'éteint
     dans les ruisseaux loin des stations. Dans l'estuaire (base sous 3 m NGF), l'eau monte au moins à la pleine mer de Locmaria.
  4. Une case est en eau si la base plus la montée dépasse son sol ET si elle est reliée au lit par d'autres cases en eau. Dans la
     ville, les murs des quais (le point le plus haut du LiDAR à 2 m, à 3 m autour) font barrage ; la marée n'entre que par l'Odet,
     le Steïr et le Jet, pas par les petits ruisseaux de l'estuaire (leurs clapets).
Les scénarios : l'été (médiane d'août), l'hiver ordinaire (la crue qu'un hiver sur deux atteint), la crue du 21 janvier 2026
(la plus haute mesurée au Moulin Vert, la deuxième à Tréodet). C'est un modèle statique : ni la durée, ni les débordements par
les réseaux, ni les batardeaux et murets démontables posés pendant les crues ; il exagère sans doute l'eau derrière les quais de Locmaria. À Locmaria, l'eau suit la marée : la montée y est celle des pleines mers.
"""
import json, os, time
import numpy as np, pandas as pd
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import shape
from skimage.graph import MCP_Geometric

t0 = time.time(); D, DA = "data/quimper", "data/quimper_app"
XA, YA, XB, YB = 165000, 6783000, 180000, 6795000; PAS = 5; TR = from_origin(XA, YB, PAS, PAS)
log = lambda *a: print(f"[{time.time() - t0:5.0f} s]", *a, flush=True)
QX0, QY1 = 153500, 6810400                                            # le coin nord-ouest du cadre de data/quimper
r0, c0 = (QY1 - YB) // PAS, (XA - QX0) // PAS; H, W = (YB - YA) // PAS, (XB - XA) // PAS
Z = np.array(np.load(f"{D}/mnt_5m.npy", mmap_mode="r")[r0:r0 + H, c0:c0 + W], "f4")
N = json.load(open(f"{D}/niveaux.json")); ST = list(N)                  # treodet, kerjean, moulin_vert, locmaria
NIV = pd.DataFrame({k: pd.Series(s["h"]) for k, s in N.items()}); NIV.index = pd.to_datetime(NIV.index); NIV = NIV.sort_index().asfreq("D")
ij = lambda x, y: (int((YB - y) / PAS), int((x - XA) / PAS))

# ---------- les scénarios : hauteurs aux échelles ----------
def an_hydro(ix): return np.where(ix.month >= 9, ix.year + 1, ix.year)
def max_annuels(s):
    s = s.dropna(); g = s.groupby(an_hydro(s.index)); n = g.apply(lambda v: ((v.index.month <= 3) | (v.index.month >= 12)).sum())
    return g.max()[n >= 100]
ETE = {k: float(NIV[k][NIV.index.month == 8].median()) for k in ST}
HIVER = {k: float(max_annuels(NIV[k]).median()) for k in ST}
J26 = pd.Timestamp("2026-01-21"); C26 = {k: float(NIV[k][J26 - pd.Timedelta(days=1):J26 + pd.Timedelta(days=1)].max()) for k in ST}
SCEN = {"ete": ETE, "hiver": HIVER, "2026": C26}
for n_, s_ in SCEN.items(): log(n_, {k: round(v, 2) for k, v in s_.items()})

# ---------- le lit ----------
def geo(f): return json.load(open(f))["features"]
SURF = [f for f in geo(f"{D}/surfaces_hydro.geojson") if f["geometry"] and f["properties"].get("nature") in ("Ecoulement naturel", "Estuaire", "Ecoulement canalisé")]
GRANDS = ("l'Odet", "le Steïr", "le Jet", "Ruisseau du Lendu", "le Mur/Ruisseau du Mur", "le Mur", "Ruisseau du Mur", "le Keriner", "le Keriner/Ruisseau de Keriner",
          "Ruisseau de l'Anse de Saint-Cadou", "Ruisseau du Roudaou", "le Langelin", "Ruisseau de Langelin")
TRON = [f for f in geo(f"{D}/troncons_hydro.geojson") if f["geometry"] and f["properties"].get("cpx_toponyme_de_cours_d_eau") in GRANDS]
LIT = rasterize([(shape(f["geometry"]), 1) for f in SURF] + [(shape(f["geometry"]).buffer(4), 1) for f in TRON], (H, W), transform=TR, dtype="u1").astype(bool)
PLANS = rasterize([(shape(f["geometry"]), 1) for f in geo(f"{D}/surfaces_hydro.geojson") if f["geometry"] and f["properties"].get("nature") not in
                   ("Réservoir-bassin d'orage", "Inconnue")], (H, W), transform=TR, dtype="u1").astype(bool) & ~LIT
log(f"lit : {LIT.sum() * PAS * PAS / 1e4:.0f} ha ; autres plans d'eau : {PLANS.sum() * PAS * PAS / 1e4:.0f} ha")

# ---------- la base : la surface de l'été du point de lit le plus proche ----------
zl = np.where(LIT, Z, np.inf); zl = ndimage.minimum_filter(zl, 9)          # l'eau la plus basse à 20 m autour : ni pont, ni berge
zl = np.where(LIT & np.isfinite(zl), zl, np.nan)
_, (ii, jj) = ndimage.distance_transform_edt(~LIT, return_indices=True)
BASE = zl[ii, jj].astype("f4"); BASE = np.where(np.isfinite(BASE), BASE, Z)
HAND = Z - BASE
log("base et HAND")

# ---------- les poids des stations, par la distance dans la vallée ----------
D0 = 2000.0                                                            # le « fond » : une station fictive à 2 km de tout, où l'eau ne monte pas
F = 5; Hg = HAND[:H // F * F, :W // F * F].reshape(H // F, F, W // F, F).min((1, 3))
COUT = np.where(Hg < 8, 1.0, 40.0); DIST = {}
for k in ST:
    i, j = ij(N[k]["x"], N[k]["y"]); i, j = min(i // F, Hg.shape[0] - 1), min(j // F, Hg.shape[1] - 1)
    d_, _ = MCP_Geometric(COUT).find_costs([(i, j)]); DIST[k] = ndimage.zoom(d_ * PAS * F, (H / d_.shape[0], W / d_.shape[1]), order=1)[:H, :W].astype("f4")
POIDS = {k: 1 / (DIST[k] + 300) ** 2 for k in ST}; SP = sum(POIDS.values()) + 1 / (D0 + 300) ** 2   # loin des stations, la montée s'éteint
for k in ST: POIDS[k] /= SP
log("distances dans la vallée")

REF = ETE                                                              # la montée se compte depuis l'été
MAREE, ZERO_MAREE, BAS_MAREE = "locmaria", float(N["locmaria"]["zero_echelle"]), 3.0   # l'estuaire (base sous 3 m NGF) suit la pleine mer de Locmaria
def niveau(niv):
    zw = BASE + sum(POIDS[k] * (niv[k] - REF[k]) for k in ST)
    return np.where(BASE < BAS_MAREE, np.maximum(zw, niv[MAREE] + ZERO_MAREE), zw)
# les murs des quais : là où la ville a son LiDAR au pas de 2 m (data/quimper_ville), le point le plus haut à 3 m autour fait barrage
z2 = np.load("data/quimper_ville/mnt_2m.npy"); X2, Y2 = 167100, 6793130; m2 = ndimage.maximum_filter(z2, 3)
ii_, jj_ = np.mgrid[0:H, 0:W]; r_ = ((Y2 - (YB - (ii_ + .5) * PAS)) / 2).astype(int); c_ = ((XA + (jj_ + .5) * PAS - X2) / 2).astype(int)
ok_ = (r_ >= 0) & (r_ < z2.shape[0]) & (c_ >= 0) & (c_ < z2.shape[1])
ZC = Z.copy(); ZC[ok_] = np.maximum(Z[ok_], m2[r_[ok_], c_[ok_]]); del z2, m2, ii_, jj_, r_, c_, ok_
# l'eau part du lit ; mais la marée n'entre que par l'Odet, le Steïr et le Jet (les petits ruisseaux de l'estuaire ont leurs clapets)
PRINC = rasterize([(shape(f["geometry"]), 1) for f in SURF] + [(shape(f["geometry"]).buffer(4), 1) for f in TRON
                   if f["properties"]["cpx_toponyme_de_cours_d_eau"] in ("l'Odet", "le Steïr", "le Jet")], (H, W), transform=TR, dtype="u1").astype(bool)
SOURCE = LIT & ~(~PRINC & (BASE < BAS_MAREE))
STRUCT = np.ones((3, 3), bool)
def inonde(niv, z=Z, lit=SOURCE):
    zw = niveau(niv); sous = (ZC < zw) | lit
    lab, n = ndimage.label(sous, STRUCT); garde = np.zeros(n + 1, bool); garde[np.unique(lab[lit])] = True; garde[0] = False
    eau = garde[lab]; return np.where(eau, np.maximum(zw - z, 0.0), np.nan).astype("f4"), zw

# ---------- les bâtiments ----------
BAT = [f for f in geo(f"{DA}/batiments.geojson") if f["geometry"]]
BAT_ID = rasterize([(shape(f["geometry"]), k + 1) for k, f in enumerate(BAT)], (H, W), transform=TR, dtype="i4", all_touched=True)

# ---------- le fond : l'occupation du sol en aplats clairs (comme Redon) ----------
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], "f4") / 255
COUL = {"cultures": "#f4eed6", "prairies": "#dfe8c2", "arbres": "#bcd4a6", "landes": "#e4dcb0", "nu": "#e6e0d3", "route": "#d9d3c9", "bati": "#a59c92"}
cos = np.array(np.load(f"{D}/cosia_5m.npy", mmap_mode="r")[r0:r0 + H, c0:c0 + W])
CLS = np.full(256, "cultures", object)
for c_, m_ in {0: "bati", 1: "prairies", 2: "route", 3: "route", 4: "nu", 5: "prairies", 7: "arbres", 8: "arbres", 9: "landes", 10: "cultures",
               11: "prairies", 12: "cultures", 13: "cultures", 14: "route", 15: "landes"}.items(): CLS[c_] = m_
from shapely.geometry import box
CB = box(XA, YA, XB, YB)
rpg = rasterize([(shape(f["geometry"]), int(f["properties"]["code_group"])) for f in geo(f"{D}/rpg.geojson")
                 if f["geometry"] and str(f["properties"].get("code_group", "")).isdigit() and shape(f["geometry"]).intersects(CB)], (H, W), transform=TR, dtype="u1")
nom = CLS[cos]; nom[np.isin(rpg, (17, 18, 19)) & np.isin(nom, ("cultures", "nu", "landes"))] = "prairies"
nom[np.isin(rpg, (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 14, 15, 16, 24, 25, 26)) & (nom == "prairies")] = "cultures"
FOND = np.zeros((H, W, 3), "f4")
for m_, c_ in COUL.items(): FOND[nom == m_] = rgb(c_)
MER = np.array(np.load(f"{D}/mer_5m.npy", mmap_mode="r")[r0:r0 + H, c0:c0 + W]).astype(bool)
FOND[MER] = rgb("#cfe2f3")
hs = np.ones((H, W, 1), "f4")                                         # la page ombre le relief elle-même
log("fond")

if __name__ == "__main__":
    fc = f"{D}/eau.npz"; R = {}
    for n_, s_ in SCEN.items(): R[n_], _ = inonde(s_); log(n_, f"{np.isfinite(R[n_]).sum() * PAS * PAS / 1e4:.0f} ha en eau")
    np.savez_compressed(fc, **R)
