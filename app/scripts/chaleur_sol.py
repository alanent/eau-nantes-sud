"""Îlots de chaleur, étape 1 : la température d'une surface, heure par heure, d'après la météo mesurée.

Bilan de chaleur d'un sol en plein soleil : soleil reçu, rayonnement du ciel, vent, évaporation, chaleur stockée dans l'épaisseur.
Contrôle C1 de tests/simulation/canicule.json : la température de surface mesurée par Météo-France à Nantes-Bouguenais (champ TCHAUSSEE,
« sur herbe ou sur bitume » ; elle a l'allure de l'herbe).
Règle fixée avant de regarder un résultat : journée claire = au moins 85 % des heures de soleil possibles, juin à août.
Réglage sur 2020-2022 seulement. Essai 1, graine 1, avec du bitume : raté. Essai 2, avec de l'herbe : dix autres journées de 2023-2026, graine 3.

  .venv/bin/python -I app/scripts/chaleur_sol.py
"""
import csv, gzip, json, math, random, sys
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
RACINE = Path(__file__).resolve().parents[2]
SIG, PAS, NZ, CHAUFFE = 5.67e-8, 120, 24, 10          # pas de temps en secondes, couches, jours de mise en route
DZ = .01 * 1.12 ** np.arange(NZ)                      # couches de 1 cm en surface, plus épaisses dessous (1,2 m en tout)


def meteo():
    """Relevés horaires de Bouguenais (UTC). Le rayonnement est une somme sur l'heure écoulée, en J/cm²."""
    M = {}
    for f in ("previous-2020-2024", "latest-2025-2026"):
        for l in csv.DictReader(gzip.open(RACINE / f"data/jumeau/brut/vent/H_44_{f}.csv.gz", "rt"), delimiter=";"):
            if l["NUM_POSTE"].strip() != "44020001": continue
            v = lambda c: float(l[c]) if l[c].strip() else math.nan
            M[datetime.strptime(l["AAAAMMJJHH"], "%Y%m%d%H")] = (v("T"), v("U"), v("FF"), v("GLO") / .36, v("INS"), v("TCHAUSSEE"), v("RR1"))
    return M


def soleil(t, lat=47.15, lon=-1.61):
    """Hauteur du soleil (sinus) à un instant UTC."""
    j = t.timetuple().tm_yday + (t.hour + t.minute / 60) / 24; g = 2 * math.pi * (j - 1) / 365.25
    d = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g)
    e = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g))
    h = math.radians((t.hour * 60 + t.minute + e + 4 * lon) / 4 - 180); a = math.radians(lat)
    return math.sin(a) * math.sin(d) + math.cos(a) * math.cos(d) * math.cos(h)


def claires(M, ans):
    """Journées claires, avec tous les relevés utiles des dix jours d'avant."""
    L = []
    for a in ans:
        for n in range(92):
            j = datetime(a, 6, 1) + timedelta(n); H = [j + timedelta(hours=h) for h in range(1, 25)]
            if any(t not in M for t in H): continue
            possible = sum(soleil(t - timedelta(minutes=m)) > .05 for t in H for m in range(0, 60, 10)) * 10
            if sum(M[t][4] for t in H if M[t][4] == M[t][4]) < .85 * possible: continue
            if all(t in M and not any(map(math.isnan, M[t][:4])) for t in (j + timedelta(hours=h) for h in range(-24 * CHAUFFE - 1, 26))): L.append(j)
    return L


def forcages(M, jours):
    """Tableaux [heure, journée], de la mise en route jusqu'à minuit du jour voulu, et la part de ciel couvert estimée d'après le soleil reçu."""
    n = 24 * (CHAUFFE + 1) + 2; A = np.array([[M[j + timedelta(hours=h - 24 * CHAUFFE)][:4] for j in jours] for h in range(n)])
    pluie = np.array([sum(M[t][6] for t in (j - timedelta(hours=h) for h in range(720)) if t in M and M[t][6] == M[t][6]) for j in jours])
    clair = np.array([[np.mean([(lambda s: 1098 * s * math.exp(-.057 / s) if s > .02 else 0)(soleil(j + timedelta(hours=h - 24 * CHAUFFE, minutes=-m))) for m in (5, 15, 25, 35, 45, 55)]) for j in jours] for h in range(n)])
    c = np.where(clair > 150, np.clip(1 - A[..., 3] / np.maximum(clair, 1), 0, 1), np.nan)
    for k in range(c.shape[1]): ok = ~np.isnan(c[:, k]); c[:, k] = np.interp(np.arange(n), np.where(ok)[0], c[ok, k])
    return A, c, pluie


def calcule(A, c, pluie, P):
    """Température de surface à chaque heure du jour voulu : [heure 1 à 24, journée, réglage]. P : albédo, conductivité, capacité, convection a et b,
    évaporation (0 à 1), pluie sur 30 jours qui la rend entière (mm), part des échanges gardée quand la surface est plus froide que l'air."""
    alb, lam, cap, a, b, ev, plein, stable = [x[None, :] for x in P.T]; nj, np_ = A.shape[1], len(P)
    I = []
    for l, C in zip(lam[0], cap[0]):                   # conduction implicite : une matrice par réglage
        K = l / ((DZ[1:] + DZ[:-1]) / 2); m = np.zeros((NZ, NZ)); i = np.arange(NZ - 1)
        m[i, i] += K; m[i, i + 1] -= K; m[i + 1, i + 1] += K; m[i + 1, i] -= K; I.append(np.linalg.inv(np.eye(NZ) + PAS * m / (C * DZ)[:, None]))
    I = np.array(I); air = A[..., 0]; T = np.broadcast_to(air[:24 * CHAUFFE].mean(0) + 5, (np_, NZ, nj)).copy(); S = []
    Ts = lambda: T[:, 0].T
    for h in range(24 * (CHAUFFE + 1)):
        for q in range(3600 // PAS):
            f = (q + .5) * PAS / 3600; x = lambda v: v[h] * (1 - f) + v[h + 1] * f
            ta, u, ff = x(A[..., 0]), x(A[..., 1]), x(A[..., 2]); s = A[h, :, 3] * (.5 - f) + A[h + 1, :, 3] * (.5 + f) if f < .5 else A[h + 1, :, 3] * (1.5 - f) + A[h + 2, :, 3] * (f - .5)
            e = u / 100 * 6.112 * np.exp(17.62 * ta / (243.12 + ta)); w = 46.5 * e / (ta + 273.15); eps = 1 - (1 + w) * np.exp(-np.sqrt(1.2 + 3 * w)); cc = x(c); ciel = (eps * (1 - .8 * cc) + .8 * cc) * SIG * (ta + 273.15) ** 4
            t = Ts(); hc = (a + b * ff[:, None]) * np.where(t < ta[:, None], stable, 1); humide = ev * np.minimum(1, pluie[:, None] / plein); F = (1 - alb) * np.maximum(s, 0)[:, None] + .95 * (ciel[:, None] - SIG * (t + 273.15) ** 4) + hc * (ta[:, None] - t) - humide * hc / .66 * np.maximum(6.112 * np.exp(17.62 * t / (243.12 + t)) - e[:, None], 0)
            T[:, 0] += (F * PAS / (cap * DZ[0])).T; T = I @ T
        if h >= 24 * CHAUFFE: S.append(Ts().copy())
    return np.array(S)


def ecarts(M, jours, S):
    m = np.array([[M[j + timedelta(hours=h)][5] for j in jours] for h in range(1, 25)]); a = np.array([[M[j + timedelta(hours=h)][0] for j in jours] for h in range(1, 25)]); g = np.array([[M[j + timedelta(hours=h)][3] for j in jours] for h in range(1, 25)]) > 5
    f = lambda s, k: np.nanmean(np.abs(s - m)[k]); return m, g, f(a, g), f(a, ~g), np.array([(f(S[..., i], g), f(S[..., i], ~g)) for i in range(S.shape[2])])


if __name__ == "__main__":
    M = meteo(); R, E = claires(M, (2020, 2021, 2022)), claires(M, (2023, 2024, 2025, 2026)); vus = random.Random(1).sample(E, 10); test = sorted(random.Random(3).sample([j for j in E if j not in vus], 10))
    print(len(R), "journées claires pour régler,", len(E), "pour l'épreuve ; tirées :", *(j.strftime("%Y-%m-%d") for j in test))
    g = np.random.default_rng(1); bas, haut = np.array([.14, .08, .3e6, 2, 1, 0, 20, .1]), np.array([.28, .9, 2.2e6, 10, 5, .6, 90, 1]); P = g.uniform(bas, haut, (160, 8)); reg = sorted(random.Random(2).sample(R, min(16, len(R)))); F = forcages(M, reg)
    for tour in (.12, .05, 0):                          # au hasard, puis deux fois autour du meilleur
        *_, ad, an, e = ecarts(M, reg, calcule(*F, P)); b = int(np.argmin(np.maximum(e[:, 0] / 3, e[:, 1] / 2))); mieux, note = P[b], e[b]
        if tour: P = np.vstack([mieux, np.clip(mieux + g.normal(0, tour, (99, 8)) * (haut - bas), bas, haut)])
    print("réglage", np.round(mieux / [1, 1, 1e6, 1, 1, 1, 1, 1], 2), "écart jour, nuit", np.round(note, 2), "| recopier l'air", round(ad, 2), round(an, 2))
    S = calcule(*forcages(M, test), mieux[None]); m, jour, ad, an, e = ecarts(M, test, S); d = S[..., 0] - m
    print("ÉPREUVE jour %.2f K, nuit %.2f K | recopier l'air %.2f, %.2f | heures absentes %d sur 240" % (*e[0], ad, an, np.isnan(m).sum())); print("C1", "réussi" if e[0, 0] <= 3 and e[0, 1] <= 2 and e[0, 0] < ad and e[0, 1] < an else "RATÉ")
    print("biais par heure UTC", np.round(np.nanmean(d, 1), 1)); print("mesure par heure    ", np.round(np.nanmean(m, 1), 1)); print("jour par jour", np.round(np.nanmean(np.abs(d), 0), 1))
