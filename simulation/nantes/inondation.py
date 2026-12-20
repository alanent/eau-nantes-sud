"""Simulation d'inondation 2D de Nantes Sud-Loire : marée + crue de la Loire + crue de la Sèvre + pluie.

    python simulation/nantes/inondation.py <scenario> [--dx20]     ->  data/crues/sim_<scenario>.npz

Modèle « inertiel local » (Bates et al. 2010, de Almeida et al. 2012), le schéma de LISFLOOD-FP :
eaux peu profondes 2D sans le terme d'advection, sur le LiDAR HD à 10 m.
  - la Loire est une condition de niveau imposé : marée observée à Nantes (Vigicrues / Hub'Eau),
    amortie et rehaussée par la crue, avec une pente le long du fleuve ;
  - la Sèvre Nantaise entre par la limite est avec un hydrogramme de débit ;
  - la pluie tombe partout ; une partie s'infiltre sur les sols perméables (capacité qui baisse
    à mesure que le sol se sature), le réseau pluvial évacue une partie de l'eau des surfaces
    imperméables tant que ses exutoires ne sont pas noyés par la Loire ;
  - le bâti (CoSIA) freine l'écoulement (rugosité de Manning plus forte).
Scénarios (dictionnaire SCEN) : s1 grande marée + tempête, s2 pluies + grande marée, s3 crue type 1910,
s4 crue 1910 + mer +1 m (constante) + tempête, s5 40 jours d'hiver extrême, s6 mousson record (Cherrapunji)
sur 40 jours, s7 = s6 + mer +1 m transmise à Nantes par le modèle 1D de l'estuaire (simulation/nantes/estuaire_1d.py).
Les scénarios de 40 jours enregistrent une image toutes les 3 h (sinon toutes les heures). Voir docs/MODELE_INONDATION.md.
Limites : pas de bathymétrie (lit de la Loire remplacé par le niveau imposé), pas de buses sous
les remblais ni de digues/clapets décrits à part, pluie uniforme. C'est un outil de scénario, pas un PPRI.
"""
import sys, json, time, numpy as np
from numba import njit, prange

G = 9.81
SC = sys.argv[1] if len(sys.argv) > 1 else "s2"
g_ = np.load("data/crues/grille.npz")
z = g_["z"].astype("f8"); loire = g_["loire"]; imp = g_["imp"].astype("f8"); bati = g_["bati"].astype("f8")
sevre = g_["sevre"]; DX = float(g_["dx"]); X0, Y0, X1, Y1 = g_["bbox"]
vr, vc = g_["vertou"]; ar, ac = g_["anne"]
if "--dx20" in sys.argv:                          # version rapide pour les essais
    def co(a, f=np.mean): H_, W_ = a.shape; return f(a[:H_ // 2 * 2, :W_ // 2 * 2].reshape(H_ // 2, 2, W_ // 2, 2), axis=(1, 3))
    z = co(z); imp = co(imp); bati = co(bati); loire = co(loire.astype("f4")) > 0.5; sevre = co(sevre.astype("f4"), np.max) > 0
    DX *= 2; vr, vc, ar, ac = vr // 2, vc // 2, ar // 2, ac // 2
H, W = z.shape
nman = 0.035 + 0.10 * bati                        # Manning : prairies/rus ~0.035, quartiers bâtis jusqu'à ~0.135
border = np.zeros((H, W), bool); border[[0, -1], :] = True; border[:, [0, -1]] = True
sink = border & ~loire & ~sevre                   # l'eau qui quitte le domaine (vers Grand-Lieu, etc.)
xc = X0 + (np.arange(W) + 0.5) * DX
X_ANNE = X0 + (ac + 0.5) * DX

# ---------------- forçages
tide = np.loadtxt("data/crues/loire_anne_bretagne_H.csv", delimiter=",", skiprows=1, dtype=str)
tt = np.array([np.datetime64(s[:19]) for s in tide[:, 0]]); th = tide[:, 1].astype(float) / 1000 - 3.21   # m NGF
i_max = int(np.argmax(th))                                         # plus forte marée du mois : vives-eaux
t_rel = (tt - tt[i_max]).astype("timedelta64[s]").astype(float) / 3600
TIDE_T, TIDE_Z = t_rel, th
tide_mean = float(np.mean(th))

def maree(t_h, decal):                             # marée observée, pleine mer de vives-eaux placée à t = decal
    if SC in LONGS:                                # 40 jours : on répète le mois observé (cycle lunaire 29,53 j)
        return np.interp(t_h - decal, TIDE_T, TIDE_Z, period=29.53 * 24)
    return np.interp(t_h - decal, TIDE_T, TIDE_Z, left=TIDE_Z[0], right=TIDE_Z[-1])

def bosse(t_h, t0, monte, descend):                # hydrogramme lisse 0 -> 1 -> 0
    a = np.clip((t_h - (t0 - monte)) / monte, 0, 1); b = np.clip(1 - (t_h - t0) / descend, 0, 1)
    return np.where(t_h < t0, 0.5 - 0.5 * np.cos(np.pi * a), 0.5 - 0.5 * np.cos(np.pi * b))

DUR = 120.0                                        # h simulées (5 jours)
SCEN = {
    # niveau moyen de la Loire à Nantes (crue), amortissement de la marée, surcote, Sèvre (m3/s), pluie (mm / jour)
    "s1": dict(titre="Grande marée et tempête", loire_moy=0.9, loire_pic=0.9, amort=1.0, surcote=0.8,
               sevre_base=15, sevre_pic=80, pluie=[5, 35, 25, 5, 0]),
    "s2": dict(titre="Pluies de plusieurs jours et grande marée", loire_moy=1.5, loire_pic=3.2, amort=0.7, surcote=0.3,
               sevre_base=40, sevre_pic=320, pluie=[25, 30, 60, 25, 10]),
    "s3": dict(titre="Crue type 1910, pluies et vives-eaux", loire_moy=2.0, loire_pic=6.4, amort=0.35, surcote=0.4,
               sevre_base=60, sevre_pic=480, pluie=[30, 40, 70, 30, 10]),
    "s4": dict(titre="Catastrophe : crue 1910, mer +1 m et tempête", loire_moy=2.0, loire_pic=6.4, amort=0.35, surcote=1.5,
               mer=1.0, sevre_base=70, sevre_pic=700, pluie=[40, 50, 90, 50, 20]),
    "cal": dict(titre="Calage Sèvre (débit en paliers, Loire basse)", loire_moy=0.9, loire_pic=0.9, amort=0.0,
                surcote=0.0, sevre_base=20, sevre_pic=600, pluie=[0, 0, 0, 0, 0]),
    # 40 jours de perturbations atlantiques à la chaîne (hiver extrême) : le sol se sature, la Sèvre
    # réagit à chaque épisode, la Loire monte lentement (tout le bassin est arrosé) jusqu'au niveau de 1910
    "s5": dict(titre="40 jours de pluie : hiver extrême", loire_moy=1.6, loire_pic=6.8, amort=0.35, surcote=0.5,
               sevre_base=25, sevre_pic=520,
               pluie=[6, 12, 18, 4, 9, 22, 14,  3, 8, 26, 35, 12, 6, 10,  15, 28, 44, 20, 7, 3, 5,
                      12, 30, 55, 38, 16, 8, 4,  6, 10, 4, 2, 8, 12, 5, 3, 2, 6, 4, 3]),
    # mousson du Meghalaya (Cherrapunji / Mawsynram, l'amont des inondations de Sylhet au Bangladesh) transposée
    # sur Nantes : ~5 m de pluie en 40 jours, jour record à 1 000 mm (Mawsynram, 17 juin 2022)
    "s6": dict(titre="Mousson record (type Cherrapunji) sur 40 jours", loire_moy=1.8, loire_pic=8.6, amort=0.35, surcote=0.6,
               sevre_base=40, sevre_pic=2500, t_pic=30, t_sur=24,
               pluie=[40, 85, 120, 60, 150, 210, 90,  180, 260, 320, 140, 70, 30, 20,  15, 25, 60, 110, 45,
                      90, 160, 280, 520, 1000, 410, 180, 80,  60, 40, 90, 140, 70, 30, 15, 50, 85, 40, 20, 10, 5]),
}
# 2100 : la même mousson, avec une mer montée de 1 m. Le report à Nantes vient du modèle 1D de l'estuaire
# (simulation/nantes/estuaire_1d.py -> data/estuaire/transfert_mer.json) : il dépend de la force de la crue.
SCEN["s7"] = dict(SCEN["s6"], titre="2100 : mousson record et mer +1 m", mer_1d=1.0)
LONGS = ("s5", "s6", "s7")
S = SCEN[SC]
if SC == "cal": DUR = 96.0
if SC in LONGS: DUR = 24.0 * len(S["pluie"])
T_PIC = S.get("t_pic", 31) * 24.0 if SC in LONGS else 72.0          # pic de la crue de la Loire (h)

def niveau_loire(t_h):
    """niveau à Nantes (m NGF) : moyenne de crue + marée amortie + surcote de tempête"""
    crue = S["loire_moy"] + (S["loire_pic"] - S["loire_moy"]) * (bosse(t_h, T_PIC, 20 * 24.0, 9 * 24.0) if SC in LONGS else bosse(t_h, 72.0, 48.0, 60.0))
    a = S["amort"] * (1 - 0.6 * np.clip((crue - 2.0) / 4.0, 0, 1)) if SC != "s1" else 1.0   # la crue écrase la marée
    m = maree(t_h, T_PIC + 0.25) - tide_mean
    sur = S["surcote"] * bosse(t_h, S.get("t_sur", 27) * 24.0 if SC in LONGS else 72.0, 18.0, 18.0)
    if S.get("mer_1d"): return crue + a * m + sur + report_mer(crue, a * m)
    return crue + a * m + sur + S.get("mer", 0.0)          # hausse du niveau marin (constante)

if S.get("mer_1d"):
    _T = json.load(open("data/estuaire/transfert_mer.json"))["table"]
    _C = json.load(open("data/estuaire/transfert_mer.json"))["calage"]
    _IX = np.array([r["mer+0"]["moy"] for r in _T])               # niveau moyen à Nantes (mer actuelle) : force de la crue
    _IX = _IX + (_C["nantes_obs"]["moy"] - _C["nantes_sim"]["moy"])  # recalé sur le niveau moyen observé (biais 1D ~0,3 m)
    _DM, _DP, _DB = (np.array([r[k] for r in _T]) * S["mer_1d"] for k in ("d_moy", "d_pm", "d_bm"))
    _MP, _MB = float((TIDE_Z - tide_mean).max()), float((TIDE_Z - tide_mean).min())
def report_mer(crue, m):
    """hausse du niveau à Nantes due à la mer plus haute : +d_moy en moyenne, +d_pm à pleine mer de vives-eaux,
    +d_bm à basse mer, interpolés selon la force de la crue (niveau moyen de la Loire) et la phase de la marée"""
    dm = np.interp(crue, _IX, _DM); dp = np.interp(crue, _IX, _DP); db = np.interp(crue, _IX, _DB)
    am = S["amort"] * (1 - 0.6 * np.clip((crue - 2.0) / 4.0, 0, 1))
    pos = m >= 0; f = np.clip(m / (am * np.where(pos, _MP, _MB) + 1e-9), 0, 1)
    return dm + np.where(pos, dp - dm, db - dm) * f

def pente_loire(t_h):                              # pente de la ligne d'eau (m/km), plus forte en crue
    return 0.015 + 0.035 * np.clip((niveau_loire(t_h) - 3.0) / 4.0, 0, 1)

def q_sevre(t_h):
    if SC in LONGS: return float(np.interp(t_h, QS5_T, QS5_Q))
    if SC == "cal": return S["sevre_base"] + (S["sevre_pic"] - S["sevre_base"]) * np.floor(t_h / 12.0) / 7.0
    return S["sevre_base"] + (S["sevre_pic"] - S["sevre_base"]) * bosse(t_h, 70.0, 40.0, 50.0)

PJ = np.array(S["pluie"], float)                   # mm/jour, jour par jour
def pluie_mmh(t_h):                                # averses : 2 pics par jour sur le fond journalier
    j = min(int(t_h // 24), len(PJ) - 1); hh = t_h % 24
    forme = 0.55 + 0.9 * np.exp(-((hh - 7) / 2.5) ** 2) + 1.3 * np.exp(-((hh - 17) / 2.0) ** 2)
    return PJ[j] / 24.0 * forme / 1.083          # moyenne de forme ≈ 1.083 -> cumul journalier respecté

if SC in LONGS:                                    # Sèvre : réponse rapide (pic ~1,5 j) + lente (nappe, ~10 j) à la pluie
    QS5_T = np.arange(0, DUR + 1, 1.0); r = np.array([pluie_mmh(x) for x in QS5_T])
    k1 = QS5_T[:240] ** 2 * np.exp(-QS5_T[:240] / 14.0); k1 /= k1.sum()
    k2 = np.exp(-QS5_T[:900] / 240.0); k2 /= k2.sum()
    f1 = np.convolve(r, k1)[:len(r)]; f2 = np.convolve(r, k2)[:len(r)]
    rep_ = 0.6 * f1 / f1.max() + 0.4 * f2 / f2.max(); rep_ /= rep_.max()
    QS5_Q = S["sevre_base"] + (S["sevre_pic"] - S["sevre_base"]) * rep_

# ---------------- noyau numérique
@njit(parallel=True, fastmath=True, cache=True)
def flux(h, z, qx, qy, nman, dt, dx):
    H, W = h.shape
    for i in prange(H):
        for j in range(1, W):
            e0 = z[i, j - 1] + h[i, j - 1]; e1 = z[i, j] + h[i, j]
            hf = max(e0, e1) - max(z[i, j - 1], z[i, j])
            if hf > 1e-3:
                n = 0.5 * (nman[i, j - 1] + nman[i, j])
                q = qx[i, j]; q = (q - G * hf * dt * (e1 - e0) / dx) / (1 + G * dt * n * n * abs(q) / hf ** (7 / 3))
                qmax = hf * np.sqrt(G * hf)                         # bridage au régime critique (stabilité)
                qx[i, j] = min(max(q, -qmax), qmax)
            else:
                qx[i, j] = 0.0
    for i in prange(1, H):
        for j in range(W):
            e0 = z[i - 1, j] + h[i - 1, j]; e1 = z[i, j] + h[i, j]
            hf = max(e0, e1) - max(z[i - 1, j], z[i, j])
            if hf > 1e-3:
                n = 0.5 * (nman[i - 1, j] + nman[i, j])
                q = qy[i, j]; q = (q - G * hf * dt * (e1 - e0) / dx) / (1 + G * dt * n * n * abs(q) / hf ** (7 / 3))
                qmax = hf * np.sqrt(G * hf)
                qy[i, j] = min(max(q, -qmax), qmax)
            else:
                qy[i, j] = 0.0

@njit(parallel=True, fastmath=True, cache=True)
def masse(h, qx, qy, dt, dx, rain, imp, F, fmax0, fmin, Fcap, drain, hmax, tmax, t):
    H, W = h.shape
    hm = 0.0
    for i in prange(H):
        for j in range(W):
            dq = 0.0
            if j > 0: dq += qx[i, j]
            if j < W - 1: dq -= qx[i, j + 1]
            if i > 0: dq += qy[i, j]
            if i < H - 1: dq -= qy[i + 1, j]
            v = h[i, j] + dt * (dq / dx + rain)
            # infiltration sur la part perméable, capacité décroissante quand le sol se remplit
            cap = fmin + (fmax0 - fmin) * max(0.0, 1.0 - F[i, j] / Fcap)
            inf = min(max(v, 0.0), cap * (1.0 - imp[i, j]) * dt)
            F[i, j] += inf; v -= inf
            # réseau pluvial sur la part imperméable (lame mince seulement)
            if v > 0.0 and v < 0.3:
                d = min(v, drain * imp[i, j] * dt); v -= d
            if v < 0.0: v = 0.0
            h[i, j] = v
            if v > hmax[i, j]:
                hmax[i, j] = v; tmax[i, j] = t
    return 0.0

@njit(parallel=True, cache=True)
def hmax_of(h):
    m = 0.0
    for i in range(h.shape[0]):
        for j in range(h.shape[1]):
            if h[i, j] > m: m = h[i, j]
    return m

# ---------------- simulation
h = np.zeros((H, W)); qx = np.zeros((H, W + 1)); qy = np.zeros((H + 1, W))
F = np.zeros((H, W)); hmax = np.zeros((H, W)); tmax = np.zeros((H, W), "f4")
lr, lc = np.nonzero(loire); lz = z[lr, lc]; lx = xc[lc]
sr, sc_ = np.nonzero(sevre)
SAVE = 3.0 if SC in LONGS else 1.0                  # h entre deux images
frames, series = [], []
t = 0.0; nxt = 0.0; step = 0; t0w = time.time()
# paramètres de pertes (m/s)
FMAX0, FMIN, FCAP = 12e-3 / 3600, 1.0e-3 / 3600, 0.060    # 12 mm/h sol sec -> 1 mm/h saturé, 60 mm de réserve
DRAIN0 = 10e-3 / 3600                                       # pluvial : ~10 mm/h sur surfaces imperméables
while t < DUR * 3600:
    th_ = t / 3600
    eta = niveau_loire(th_) + pente_loire(th_) * (lx - X_ANNE) / 1000.0   # plus haut vers l'amont (est)
    h[lr, lc] = np.maximum(eta - lz, 0.0)
    hm = max(hmax_of(h), 0.5)
    dt = min(0.7 * DX / np.sqrt(G * hm), 10.0)
    flux(h, z, qx, qy, nman, dt, DX)
    qs = q_sevre(th_) / (len(sr) * DX * DX)
    rain = pluie_mmh(th_) / 1000 / 3600
    drain = DRAIN0 * float(np.clip(1 - (niveau_loire(th_) - 3.5) / 2.0, 0, 1))   # exutoires noyés quand la Loire monte
    masse(h, qx, qy, dt, DX, rain, imp, F, FMAX0, FMIN, FCAP, drain, hmax, tmax, np.float32(th_))
    h[sr, sc_] += qs * dt
    h[sink] = 0.0
    t += dt; step += 1
    if t >= nxt * 3600:
        frames.append(np.round(np.minimum(h, 60) * 100).astype("u2"))
        series.append((th_, float(niveau_loire(th_)), float(z[vr, vc] + h[vr, vc]), float(q_sevre(th_)),
                       float(pluie_mmh(th_)), float(((h > 0.1) & ~loire).sum() * DX * DX / 1e6)))
        if int(nxt) % (24 if SC in LONGS else 6) == 0:
            print(f"t={th_:6.1f} h  Loire={series[-1][1]:5.2f}  Vertou={series[-1][2]:5.2f} m NGF  Sèvre={series[-1][3]:4.0f} m3/s"
                  f"  pluie={series[-1][4]:4.1f} mm/h  inondé={series[-1][5]:6.2f} km2  dt={dt:4.2f}s  ({time.time() - t0w:5.0f}s)", flush=True)
        nxt += SAVE
np.savez_compressed(f"data/crues/sim_{SC}{'_20' if '--dx20' in sys.argv else ''}.npz", frames=np.array(frames), hmax=hmax.astype("f4"),
                    tmax=tmax, series=np.array(series), z=z.astype("f4"), loire=loire, dx=DX, bbox=np.array([X0, Y0, X1, Y1]),
                    titre=S["titre"], pluie=np.array(S["pluie"]))
print("ok", SC, step, "pas", round(time.time() - t0w), "s")
