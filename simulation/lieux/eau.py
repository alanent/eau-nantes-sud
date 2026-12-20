"""Le modèle d'eau générique des pages « lieu » (Quimperlé, Rennes, Brest) : jusqu'où monte l'eau des rivières, et celle de la mer.

    ZONE=quimperle python telechargement/donnees_lf.py mnt cosia wfs rpg batiments communes lieux   ->  data/quimperle/
    python simulation/lieux/niveaux.py quimperle                                                     ->  data/quimperle/niveaux.json
    LIEU=quimperle python simulation/lieux/eau.py                                                    ->  data/quimperle/eau.npz (les scénarios, pour contrôle)
    python app/scripts/app_lieu.py quimperle                                                         ->  app/site/quimperle/

Les lieux (cadre, stations, mer, rivières, crue de référence) sont dans simulation/lieux/lieux.py. Le modèle est celui de Quimper
(simulation/quimper/quimper_eau.py), pour des rivières en pente, avec une mer traitée à part :
  1. Le lit (surfaces de la BD TOPO et cours d'eau nommés) porte l'eau des basses eaux : son altitude LiDAR, la plus basse à 20 m
     autour (ni pont, ni berge), est la « surface de l'été ». Chaque case prend celle du point de lit le plus proche : la « base ».
  2. À chaque station de rivière, la montée de l'eau au-dessus de la médiane des jours d'août ; entre les stations, elle est répartie
     selon la distance parcourue dans la vallée (1 au fond des vallées, à moins de 8 m au-dessus du lit, 40 sur les coteaux),
     poids 1 / (d + 300 m)², avec un « fond » de montée nulle à 2 km de tout, qui l'éteint loin des stations. Elle ne vaut que le
     long des rivières principales (jaugées) : un affluent sans station reste à son niveau d'été. Une basse terre qui prendrait la
     surface d'été d'un ruisseau plus haut qu'elle prend celle du lit plus bas où elle s'égoutte.
  3. La rivière : une case est en eau si elle est sous la base plus la montée ET reliée au lit par d'autres cases en eau.
  4. La mer, s'il y en a une : son niveau est celui de la station de marée (son échelle plus son zéro, en m NGF) ; elle part de la mer
     du cadre (ce que le LiDAR ou CoSIA ne couvre pas, d'un seul tenant avec le bord) et du lit des rivières principales là où il est
     sous 3 m NGF (l'estuaire), et gagne les cases plus basses qu'elle qui la touchent. L'eau, c'est la rivière ou la mer.
Les scénarios : l'été (médiane d'août), l'hiver ordinaire (la médiane des maximums annuels), la crue de référence (le plus haut de
chaque station pendant l'épisode), cette crue + 1 m ; à Brest, en plus, un tsunami : la pleine mer ordinaire + 15 m. C'est un modèle
statique : ni la durée, ni les débordements par les réseaux, ni les digues qui cèdent, ni la vague elle-même (sa vitesse, sa
course sur la pente, sa remontée dans les vallées).
"""
import json, os, sys, time
import numpy as np, pandas as pd
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import box, shape
from skimage.graph import MCP_Geometric
sys.path.insert(0, "simulation/lieux")
from lieux import LIEUX

t0 = time.time(); LIEU = os.environ["LIEU"]; C = LIEUX[LIEU]; D = f"data/{LIEU}"
log = lambda *a: print(f"[{time.time() - t0:5.0f} s]", *a, flush=True)
XA, YA, XB, YB = C["cadre"]; PAS = 5; TR = from_origin(XA, YB, PAS, PAS); H, W = (YB - YA) // PAS, (XB - XA) // PAS
X0, _, _, Y1 = json.load(open(f"{D}/meta.json"))["bbox_l93"]; I0, J0 = (Y1 - YB) // PAS, (XA - X0) // PAS   # le cadre dans celui des données
lire = lambda f: np.array(np.load(f, mmap_mode="r")[I0:I0 + H, J0:J0 + W])
Z0 = lire(f"{D}/mnt_5m.npy").astype("f4"); assert Z0.shape == (H, W), Z0.shape
TROU = ~np.isfinite(Z0) | (Z0 < -50)                                   # sans relief : la mer, au large
Z = np.where(TROU, -20.0, Z0).astype("f4"); del Z0
N = json.load(open(f"{D}/niveaux.json")); ST = list(N)
NIV = pd.DataFrame({k: pd.Series(s["h"]) for k, s in N.items()}); NIV.index = pd.to_datetime(NIV.index); NIV = NIV.sort_index().asfreq("D")
ij = lambda x, y: (int((YB - y) / PAS), int((x - XA) / PAS))
MAREE = (C["maree"] or {}).get("station"); ZERO_MAREE = float(N[MAREE]["zero_echelle"]) if MAREE else None
SEULE_MAREE = MAREE is not None and len(ST) == 1                      # Brest : la station ne mesure que la mer

# ---------- les scénarios : hauteurs aux échelles ----------
def an_hydro(ix): return np.where(ix.month >= 9, ix.year + 1, ix.year)
def max_annuels(s):
    s = s.dropna(); g = s.groupby(an_hydro(s.index)); n = g.apply(lambda v: ((v.index.month <= 3) | (v.index.month >= 12)).sum())
    return g.max()[n >= 60]
ETE = {k: float(NIV[k][NIV.index.month == 8].median()) for k in ST}
HIVER = {k: float(max_annuels(NIV[k]).median()) for k in ST}
CRUE = {k: float(NIV[k][C["crue"][0]:C["crue"][1]].max()) for k in ST}
SCEN = {"ete": ETE, "hiver": HIVER, "crue": CRUE}                     # NOEUDS : les nœuds du curseur de la page
NOEUDS = [ETE, HIVER, CRUE, {k: v + 1.0 for k, v in CRUE.items()}]
if C.get("tsunami"):
    SCEN["tsunami"] = {k: v + C["tsunami"] for k, v in ETE.items()}; NOEUDS.append(SCEN["tsunami"])
for n_, s_ in SCEN.items(): log(n_, {k: round(v, 2) for k, v in s_.items()})

# ---------- le lit ----------
def geo(f): return json.load(open(f))["features"]
SURF = [f for f in geo(f"{D}/surfaces_hydro.geojson") if f["geometry"] and f["properties"].get("nature") in ("Ecoulement naturel", "Estuaire", "Ecoulement canalisé", "Canal")]
TRON = [f for f in geo(f"{D}/troncons_hydro.geojson") if f["geometry"] and f["properties"].get("cpx_toponyme_de_cours_d_eau")
        and f["properties"].get("persistance") != "Intermittent" and f["properties"].get("nature") != "Conduit buse"
        and str(f["properties"].get("position_par_rapport_au_sol")) not in ("-1", "Souterrain")]   # -1 : sous terre (busé, couvert)
LIT = rasterize([(shape(f["geometry"]), 1) for f in SURF] + [(shape(f["geometry"]).buffer(4), 1) for f in TRON], (H, W), transform=TR, dtype="u1").astype(bool)
PRINC = rasterize([(shape(f["geometry"]), 1) for f in SURF] + [(shape(f["geometry"]).buffer(4), 1) for f in TRON
                   if f["properties"]["cpx_toponyme_de_cours_d_eau"] in C["rivieres"]], (H, W), transform=TR, dtype="u1").astype(bool)
PLANS = rasterize([(shape(f["geometry"]), 1) for f in geo(f"{D}/surfaces_hydro.geojson") if f["geometry"] and f["properties"].get("nature") not in
                   ("Réservoir-bassin d'orage", "Inconnue")], (H, W), transform=TR, dtype="u1").astype(bool) & ~LIT

# ---------- la mer : sans relief ou sans occupation du sol, d'un seul tenant avec le bord du cadre ----------
cos = lire(f"{D}/cosia_5m.npy")
MER = np.zeros((H, W), bool)
if MAREE:
    m_ = TROU | (cos == 255); lab, _ = ndimage.label(m_)
    bord = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])); MER = np.isin(lab, bord[bord > 0]); del lab
LIT &= ~MER; PRINC &= ~MER; PLANS &= ~MER
log(f"lit : {LIT.sum() * PAS * PAS / 1e4:.0f} ha ; autres plans d'eau : {PLANS.sum() * PAS * PAS / 1e4:.0f} ha ; mer : {MER.sum() * PAS * PAS / 1e4:.0f} ha")

# ---------- la base : la surface de l'été du point de lit le plus proche ----------
zl = np.where(LIT, Z, np.inf); zl = ndimage.minimum_filter(zl, 9)
zl = np.where(LIT & np.isfinite(zl), zl, np.nan)
_, (ii, jj) = ndimage.distance_transform_edt(~LIT, return_indices=True)
BASE = zl[ii, jj].astype("f4"); BASE = np.where(np.isfinite(BASE), BASE, Z)
# la montée mesurée ne vaut que le long des rivières jaugées : là où le lit le plus proche est une rivière principale (adoucie sur 100 m) ;
# un affluent sans station (le Blosne à Rennes) reste à son niveau d'été
MONTEE = ndimage.gaussian_filter(PRINC[ii, jj].astype("f4"), 20); del ii, jj, zl
# en ville plate, une basse terre peut prendre la base d'un ruisseau plus haut qu'elle (le plus proche à vol d'oiseau) et se retrouver
# en eau dès l'été : elle prend alors celle du point de lit le plus proche qui est plus bas qu'elle (la rivière où elle s'égoutte)
from scipy.spatial import cKDTree
li, lj = np.nonzero(LIT); LV = BASE[li, lj]; ARBRE = cKDTree(np.c_[li, lj])
for _ in range(3):
    lab, _n = ndimage.label((Z < BASE) | LIT, np.ones((3, 3), bool)); g = np.zeros(_n + 1, bool); g[np.unique(lab[LIT])] = True; g[0] = False
    A = g[lab] & ~LIT & ~PLANS; del lab
    if not A.any(): break
    ai, aj = np.nonzero(A); _, ix = ARBRE.query(np.c_[ai, aj], k=min(256, len(LV)))
    L = LV[ix]; ok = L <= Z[ai, aj, None] - 0.02; pr = ok.argmax(1)
    BASE[ai, aj] = np.where(ok.any(1), L[np.arange(len(ai)), pr], Z[ai, aj])
    log(f"basses terres sous une base trop haute : {len(ai) * PAS * PAS / 1e4:.0f} ha, base abaissée")
HAND = Z - BASE
log("base et HAND")

# ---------- les poids des stations de rivière, par la distance dans la vallée ----------
D0 = 2000.0
RIV = [k for k in ST if not (SEULE_MAREE and k == MAREE)]
F = 5; Hg = HAND[:H // F * F, :W // F * F].reshape(H // F, F, W // F, F).min((1, 3))
COUT = np.where(Hg < 8, 1.0, 40.0); POIDS = {k: np.zeros((H, W), "f4") for k in ST}
if RIV:
    for k in RIV:
        i, j = ij(N[k]["x"], N[k]["y"]); i, j = min(max(i // F, 0), Hg.shape[0] - 1), min(max(j // F, 0), Hg.shape[1] - 1)
        d_, _ = MCP_Geometric(COUT).find_costs([(i, j)])
        POIDS[k] = (1 / (ndimage.zoom(d_ * PAS * F, (H / d_.shape[0], W / d_.shape[1]), order=1)[:H, :W] + 300) ** 2).astype("f4")
    SP = sum(POIDS[k] for k in RIV) + 1 / (D0 + 300) ** 2
    for k in RIV: POIDS[k] = POIDS[k] / SP * MONTEE                     # la page lit ces poids : la montée y est déjà éteinte hors des rivières jaugées
log("distances dans la vallée")

REF = ETE
BAS_MAREE = 3.0                                                       # l'estuaire : le lit des rivières principales sous 3 m NGF
SOURCE_MER = (MER | (PRINC & (BASE < BAS_MAREE))) if MAREE else None
BAS_PAGE = 1e4                                                        # pour la page : le niveau est partout au moins celui de la mer
STRUCT = np.ones((3, 3), bool)
def relie(sous, src):
    lab, n = ndimage.label(sous | src, STRUCT); garde = np.zeros(n + 1, bool); garde[np.unique(lab[src])] = True; garde[0] = False
    return garde[lab]
def niveau_riviere(niv): return BASE + sum(POIDS[k] * (niv[k] - REF[k]) for k in RIV) if RIV else BASE.copy()
SEUIL_MER = MAREE is not None                                        # app_lieu.py garde aussi, case par case, le pas où la mer l'atteint
def inonde(niv, z=Z, mer=False):
    zr = niveau_riviere(niv); eau = relie(Z < zr, LIT); m_ = np.zeros((H, W), bool)
    zw = np.where(eau, zr, -np.inf)                                     # le niveau de la rivière ne vaut que là où elle arrive
    if MAREE:
        sl = niv[MAREE] + ZERO_MAREE; m_ = relie(Z < sl, SOURCE_MER); eau |= m_; zw = np.where(m_, np.maximum(zw, sl), zw)
    eau &= ~MER; h = np.where(eau, np.maximum(zw - z, 0.0), np.nan).astype("f4")
    return (h, zw, m_ & ~MER) if mer else (h, zw)

# ---------- les bâtiments ----------
CB = box(XA, YA, XB, YB)
BAT = [f for f in geo(f"{D}/batiments.geojson") if f["geometry"] and shape(f["geometry"]).within(CB)]   # le service en rend aussi hors du cadre
BAT_ID = rasterize([(shape(f["geometry"]), k + 1) for k, f in enumerate(BAT)], (H, W), transform=TR, dtype="i4", all_touched=True)

# ---------- le fond : l'occupation du sol en aplats clairs ----------
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], "f4") / 255
COUL = {"cultures": "#f4eed6", "prairies": "#dfe8c2", "arbres": "#bcd4a6", "landes": "#e4dcb0", "nu": "#e6e0d3", "route": "#d9d3c9", "bati": "#a59c92"}
CLS = np.full(256, "cultures", object)
for c_, m_ in {0: "bati", 1: "prairies", 2: "route", 3: "route", 4: "nu", 5: "prairies", 7: "arbres", 8: "arbres", 9: "landes", 10: "cultures",
               11: "prairies", 12: "cultures", 13: "cultures", 14: "route", 15: "landes"}.items(): CLS[c_] = m_
rpg = rasterize([(shape(f["geometry"]), int(f["properties"]["code_group"])) for f in geo(f"{D}/rpg.geojson")
                 if f["geometry"] and str(f["properties"].get("code_group", "")).isdigit() and shape(f["geometry"]).intersects(CB)], (H, W), transform=TR, dtype="u1")
nom = CLS[cos]; nom[np.isin(rpg, (17, 18, 19)) & np.isin(nom, ("cultures", "nu", "landes"))] = "prairies"
nom[np.isin(rpg, (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 14, 15, 16, 24, 25, 26)) & (nom == "prairies")] = "cultures"
FOND = np.zeros((H, W, 3), "f4")
for m_, c_ in COUL.items(): FOND[nom == m_] = rgb(c_)
FOND[MER] = rgb("#cfe2f3"); del cos, rpg, nom
hs = np.ones((H, W, 1), "f4")                                         # la page ombre le relief elle-même
log("fond")

if __name__ == "__main__":
    R = {}
    for n_, s_ in SCEN.items(): R[n_], _ = inonde(s_); log(n_, f"{np.isfinite(R[n_]).sum() * PAS * PAS / 1e4:.0f} ha en eau")
    np.savez_compressed(f"{D}/eau.npz", **R)
