"""Modèle simple de la Loire à Nantes : le niveau, heure par heure, à partir du débit à Montjean et de la marée.

    python simulation/nantes/loire_modele.py        -> app/site/loire.json (lu par l'application) et un bilan du calage à l'écran

    niveau(t) = Zm(Q) + K(Q) × marée(t)

  marée(t) : la marée astronomique à Nantes, reconstituée pour n'importe quelle date à partir de 9 ondes
             (M2, S2, N2, K2, K1, O1, M4, MS4, MN4). Amplitudes et phases sont ajustées sur un mois de hauteurs
             mesurées toutes les 10 minutes au pont Anne de Bretagne (Hub'Eau, station M800001010), Loire basse.
             K2 ne se sépare pas de S2 en un mois : elle est déduite de S2 (rapport 0,27, même phase).
  Zm(Q)    : le niveau moyen, qui monte avec le débit Q de la Loire à Montjean (m³/s, valeur du jour).
  K(Q)     : la part de la marée qui subsiste : 1 en Loire basse, de moins en moins quand le fleuve grossit.

Zm et K sont calés sur la plus haute eau de chaque jour mesurée à Nantes depuis 1999 (HIXnJ, 7 300 jours).
Ce que le modèle ignore : les surcotes de tempête (vent, pression), le décalage exact entre Montjean et Nantes,
les apports de la Sèvre et de l'Erdre, et l'évolution du lit depuis 1999. L'écart type des écarts le chiffre.
"""
import csv, json, sys
import numpy as np
from scipy.optimize import least_squares

ZERO = -3.21                                   # zéro de l'échelle de Nantes, en m NGF
J2000 = np.datetime64("2000-01-01T12:00:00")
#        nom : (multiples de [15°·heure UT, s, h, p], constante en degrés)   s lune, h soleil, p périgée lunaire
ONDES = {"M2": ((2, -2, 2, 0), 0), "S2": ((2, 0, 0, 0), 0), "N2": ((2, -3, 2, 1), 0), "K2": ((2, 0, 2, 0), 0),
         "K1": ((1, 0, 1, 0), 90), "O1": ((1, -2, 1, 0), -90), "M4": ((4, -4, 4, 0), 0), "MS4": ((4, -2, 2, 0), 0), "MN4": ((4, -5, 4, 1), 0)}
NOMS = list(ONDES)

def arguments(t):
    """Argument astronomique V + u (radians) et facteur nodal f de chaque onde, aux instants t (datetime64, UTC)."""
    d = (t - J2000) / np.timedelta64(1, "D"); h_ut = ((t - t.astype("datetime64[D]")) / np.timedelta64(1, "s")) / 3600.0
    s = 218.3165 + 13.17639648 * d; h = 280.4661 + 0.98564736 * d; p = 83.3535 + 0.11140353 * d; N = np.radians(125.0445 - 0.05295377 * d)
    V, F = {}, {}
    for n, ((a, b, c, e), k) in ONDES.items(): V[n] = np.radians(a * 15.0 * h_ut + b * s + c * h + e * p + k)
    fm, um = 1 - 0.037 * np.cos(N), np.radians(-2.1) * np.sin(N)             # correction nodale (cycle de 18,6 ans)
    for n in NOMS: F[n] = np.ones_like(d)
    for n, k in (("M2", 1), ("N2", 1), ("MS4", 1), ("M4", 2), ("MN4", 2)): F[n] = fm ** k; V[n] = V[n] + k * um
    F["K2"] = 1.024 + 0.286 * np.cos(N); V["K2"] = V["K2"] - np.radians(17.7) * np.sin(N)
    F["K1"] = 1.006 + 0.115 * np.cos(N); V["K1"] = V["K1"] - np.radians(8.9) * np.sin(N)
    F["O1"] = 1.009 + 0.187 * np.cos(N); V["O1"] = V["O1"] + np.radians(10.8) * np.sin(N)
    return V, F

def maree(t, C):
    V, F = arguments(t); return sum(F[n] * C[n][0] * np.cos(V[n] - C[n][1]) for n in NOMS)

def lire(f, col=1, conv=float):
    r = list(csv.reader(open(f)))[1:]; return [a[0] for a in r], np.array([conv(a[col]) for a in r])

# ------------------------------------------------------------------ 1. les ondes de la marée à Nantes
T, Hh = [], []
for f in ("data/crues/loire_anne_bretagne_H.csv", "data/estuaire/M800001010_H.csv"):
    d, v = lire(f); T += [np.datetime64(x[:19].replace(" ", "T")) for x in d]; Hh += list(v / 1000 + ZERO)
T = np.array(T); Hh = np.array(Hh); _, i = np.unique(T, return_index=True); T, Hh = T[i], Hh[i]
V, F = arguments(T); libres = [n for n in NOMS if n != "K2"]
A = [np.ones(len(T))]
for n in libres:
    c, s_ = F[n] * np.cos(V[n]), F[n] * np.sin(V[n])
    if n == "S2": c, s_ = c + 0.27 * F["K2"] * np.cos(V["K2"]), s_ + 0.27 * F["K2"] * np.sin(V["K2"])   # K2 suit S2
    A += [c, s_]
x = np.linalg.lstsq(np.array(A).T, Hh, rcond=None)[0]
C = {n: (float(np.hypot(x[1 + 2 * k], x[2 + 2 * k])), float(np.arctan2(x[2 + 2 * k], x[1 + 2 * k]))) for k, n in enumerate(libres)}
C["K2"] = (0.27 * C["S2"][0], C["S2"][1])
res = Hh - x[0] - maree(T, C)
qd, qv = lire("data/estuaire/montjean_Q.csv"); Q_REF = float(np.median(qv) / 1000)
print(f"marée à Nantes : {len(T)} mesures du {T[0]} au {T[-1]}, Loire à {Q_REF:.0f} m³/s (médiane)")
print("  niveau moyen %.2f m NGF · écart type des écarts %.2f m" % (x[0], res.std()))
print("  " + " · ".join(f"{n} {C[n][0]:.2f} m" for n in NOMS))

# ------------------------------------------------------------------ 2. la plus haute marée de chaque jour depuis 1999
dh, hx = lire("data/historique/loire_nantes_h.csv"); hx = hx + ZERO
dq, q = lire("data/historique/loire_montjean_q.csv"); Qj = dict(zip(dq, q))
jours = np.array(dh, "datetime64[D]"); pas = np.arange(0, 1440, 10).astype("timedelta64[m]")
Mx = np.array([maree(j + pas, C).max() for j in jours])
ok = np.array([d in Qj and (str(np.datetime64(d) - 1) in Qj) for d in dh]) & (hx > -1) & (hx < 9)
Q0 = np.array([Qj.get(d, np.nan) for d in dh]); Q1 = np.array([Qj.get(str(np.datetime64(d) - 1), np.nan) for d in dh])

# ------------------------------------------------------------------ 3. calage de Zm(Q) et K(Q)
def modele(p, qk, m):                      # qk : débit en milliers de m³/s
    zm = p[0] + p[1] * qk + p[2] * qk ** 2 + p[3] * np.sqrt(qk); k = 1 / (1 + (qk / p[4]) ** p[5]); return zm + k * m
best = None
for lag, nom in ((0.0, "débit du jour"), (0.5, "moyenne du jour et de la veille"), (1.0, "débit de la veille")):
    qk = ((1 - lag) * Q0 + lag * Q1)[ok] / 1000
    r = least_squares(lambda p: modele(p, qk, Mx[ok]) - hx[ok], [1.0, 0.5, 0.0, 0.5, 4.0, 2.0], loss="soft_l1", f_scale=0.3,
                      bounds=([-5, -5, -1, -5, 0.5, 0.5], [5, 5, 1, 5, 30, 6]))
    e = modele(r.x, qk, Mx[ok]) - hx[ok]; print(f"  {nom:32s} écart type {e.std():.3f} m · médiane des écarts absolus {np.median(np.abs(e)):.3f} m")
    if best is None or e.std() < best[0]: best = (e.std(), lag, r.x, e, qk)
sd, LAG, P, e, qk = best
print(f"retenu : décalage {LAG} jour · {int(ok.sum())} jours · écart type {sd:.2f} m · 90 % des jours à moins de {np.percentile(np.abs(e), 90):.2f} m")
for a, b in ((0, 500), (500, 1500), (1500, 3000), (3000, 9000)):
    m = (qk * 1000 >= a) & (qk * 1000 < b)
    if m.sum(): print(f"  Loire {a:4d}–{b:4d} m³/s : {int(m.sum()):5d} jours · biais {e[m].mean():+.2f} m · écart type {e[m].std():.2f} m · marée conservée {1 / (1 + ((a + b) / 2000 / P[4]) ** P[5]):.2f}")
pire = np.argsort(-np.abs(e))[:6]; dd = np.array(dh)[ok]
print("  plus gros écarts :", ", ".join(f"{dd[i]} {e[i]:+.2f} m" for i in pire))
old = np.polyval([0.0374, 0.0889, 3.2773], qk) - hx[ok]
print(f"  pour comparaison, l'ancienne formule (débit seul) : écart type {old.std():.2f} m")

json.dump({"zero": ZERO, "q_ref": round(Q_REF), "lag": LAG, "sd": round(float(sd), 2), "p": [round(float(v), 5) for v in P],
           "ondes": {n: [round(C[n][0], 4), round(C[n][1], 4)] for n in NOMS},
           "arg": {n: [list(ONDES[n][0]), ONDES[n][1]] for n in NOMS}},
          open("app/site/loire.json", "w"), separators=(",", ":"))
print("app/site/loire.json écrit")
