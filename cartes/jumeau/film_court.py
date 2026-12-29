"""Le film court, une balade d'une minute : les plans et la caméra. Écrit film_court.json, que filmer.mjs tourne.

  .venv/bin/python -I cartes/jumeau/film_court.py

Tous les plans suivent une même trajectoire, donnée en secondes du film. Deux plans voisins se recouvrent de quelques images avec la même caméra :
le montage (film_court_montage.py) passe de l'un à l'autre sans saut. Les scénarios défilent en images, sans être nommés ni comptés.
"""
import json, math, os
ICI = os.path.dirname(os.path.abspath(__file__)); IPS = 25; NUES = {"avion": False, "chaleur": False}
CLES = ("x", "z", "d", "yaw", "pitch", "loupe")
# (seconde, x, z, distance, cap, plongée, loupe) ; la distance avance en proportions, pour un zoom régulier.
BALADE = [(0, 1325, -1130, 190, -.36, .20, 1), (2.8, 1327, -1130, 225, -.16, .235, 1), (5.4, 1330, -1125, 430, .06, .34, 1), (8.2, 1180, -1040, 640, .26, .42, 1), (11.0, 915, -876, 260, .60, .42, 1), (15.2, 866, -852, 78, .94, .22, 1)]
LOIRE = [(24.0, -1100, 1075, 95, -2.6, .085, 3.4), (28.4, -1100, 1075, 95, -2.57, .085, 3.25), (29.6, -1070, 1040, 210, -2.35, .22, 1.9), (31.2, -800, 700, 2200, -1.5, .62, 1), (32.8, 0, 0, 16000, -.4, .95, 1), (34.2, 380, 300, 37000, -.05, 1.07, 1), (39.6, 400, 300, 40000, .03, 1.08, 1)]
ESSAIS = [(38.8, 398, 300, 39700, .021, 1.08, 1), (39.4, 400, 300, 39950, .028, 1.08, 1), (39.9, 420, 280, 32000, .02, 1.05, 1), (41.6, 1480, -330, 620, -.33, .28, 1), (43.6, 1430, -560, 900, -.12, .36, 1), (46.4, 1350, -1450, 470, -.02, .42, 1), (47.8, 1343, -1548, 175, -.11, .33, 1), (50.0, 1312, -1592, 300, .10, .55, 1), (51.6, 480, 180, 270, 1.95, .42, 1), (54.4, 402, 266, 155, 2.7, .28, 1), (55.8, 560, 20, 420, 3.9, .30, 1), (57.4, 850, -260, 640, 4.86, .17, 1), (62.0, 900, -300, 700, 5.0, .15, 1)]


def suit(T, t):
    """Courbe douce qui passe par les points (Hermite, pentes de Fritsch et Carlson : jamais de dépassement)."""
    t = min(max(t, T[0][0]), T[-1][0]); X = [p[0] for p in T]; k = max(0, min(len(T) - 2, sum(x <= t for x in X) - 1)); h = X[k + 1] - X[k]; u = (t - X[k]) / h; r = {}
    for j, c in enumerate(CLES):
        Y = [math.log(p[j + 1]) if c in ("d", "loupe") else p[j + 1] for p in T]; D = [(Y[i + 1] - Y[i]) / (X[i + 1] - X[i]) for i in range(len(T) - 1)]
        m = [D[0]] + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(D, D[1:])] + [D[-1] * .3]
        v = (2 * u ** 3 - 3 * u * u + 1) * Y[k] + (u ** 3 - 2 * u * u + u) * h * m[k] + (3 * u * u - 2 * u ** 3) * Y[k + 1] + (u ** 3 - u * u) * h * m[k + 1]; r[c] = round(math.exp(v) if c in ("d", "loupe") else v, 5)
    return r


def plan(nom, T, a, b, **q): n = round((b - a) * IPS); C = [suit(T, a + i / IPS) for i in range(n)]; return {"nom": nom, "debut": a, "s": n / IPS, "de": C[0], "cadres": C, "modes": NUES, **q}


ancien = {p["nom"]: p for p in json.load(open(os.path.join(ICI, "teaser.json")))}
MASQUE = "const t = u * %s, s = (a, b) => { const v = Math.min(1, Math.max(0, (t - a) / (b - a))); return v * v * (3 - 2 * v); }, c = document.getElementById('nuage'), o = s(2.75, 4.0), f = s(5.6, 7.3); c.style.webkitMaskImage = f > 0 ? `radial-gradient(circle at 50%% 56%%, transparent ${f * 118}%%, #000 ${f * 118 + 9}%%)` : `radial-gradient(circle at 50%% 56%%, #000 ${o * 118 - 9}%%, transparent ${o * 118}%%)`;"
MAREE = {"temps": "soleil", "maree": ancien["09b_maree"]["maree"], "h": 15.5}
lieu = lambda nom, neuf, **q: {**ancien[nom], "nom": neuf, "s": 1.9, **q}
CALME = ancien["14b_panique"]["chaque"].replace("if (vus >= 7 && !F.parti) { F.parti = true; b(/Déclencher/).click(); } ", "")      # la foule avance, sans mouvement de panique
assert "Déclencher" not in CALME
PLANS = [
    plan("A_balade", BALADE, 0, 15.2, h=17.4969, vite=2, chaque=MASQUE % 15.2, nuage={"t": [1, 1], "alpha": [0] * 5 + [1] * 15 + [0] * 12, "fond": [0] * 5 + [1] * 15 + [0] * 12, "point": 1.15}),
    lieu("Lf_lieu_unique", "B1_lu"), lieu("Lm_mairie", "B2_mairie"), lieu("Lh_graslin", "B3_graslin"), lieu("La_elephant", "B4_elephant"), lieu("Lj_cigale", "B5_cigale", avance=1.6), lieu("Le_pommeraye", "B6_pommeraye", avance=4),
    plan("C_loire", LOIRE, 24.0, 39.6, chaque="const v = Math.min(1, u * 15.6 / 5); window.maree(v < .75 ? v / .75 * .64 : .64 + (v - .75) / .25 * .36)", **MAREE),
    plan("D_crue", ESSAIS, 38.8, 44.0, si=ancien["11_crue"]["si"], h=10.5, chaque="window.curseur('#etsi input[type=range]', Math.round(46 + 27 * Math.min(1, Math.max(0, (u - .38) / .56))))"),
    plan("E_tempete", ESSAIS, 43.4, 47.2, si=ancien["13_tempete"]["si"], h=21.7, chaque=ancien["13_tempete"]["chaque"]),
    plan("F_foule", ESSAIS, 46.6, 50.8, **{**{k: ancien["14b_panique"][k] for k in ("si", "attend", "avant", "h")}, "chaque": CALME}),
    plan("G_immeuble", ESSAIS, 50.2, 55.0, **{k: ancien["16_immeuble"][k] for k in ("si", "attend", "souffle")}, h=[10.5, 17.6], chaque=ancien["16_immeuble"]["chaque"].replace("u / .5", "Math.max(0, u - .28) / .5")),
    plan("H_fin", ESSAIS, 54.4, 60.4, h=21.45)]

if __name__ == "__main__":
    json.dump(PLANS, open(os.path.join(ICI, "film_court.json"), "w"), ensure_ascii=False, separators=(",", ":")); print(sum(round(p["s"] * IPS) for p in PLANS), "images,", *(f"{p['nom']} {p['s']:g}" for p in PLANS))
