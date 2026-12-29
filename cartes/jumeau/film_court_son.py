"""La bande-son du film court : une musique légère, composée et calculée ici (aucun échantillon, aucun droit), et la voix posée dessus.

  .venv/bin/python -I cartes/jumeau/film_court_son.py cartes/jumeau/film_court_voix <sortie.wav>      (écrit aussi les sous-titres, <sortie.srt>)

Do majeur, 120 à la minute : cordes pincées, marimba, claquements de doigts, contrebasse. Pendant la liste des données, chaque nom qui s'affiche joue une note.
"""
import importlib.util, os, sys
import numpy as np
from scipy.signal import fftconvolve, lfilter
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); _s = importlib.util.spec_from_file_location("teaser_son", os.path.join(ICI, "teaser_son.py")); T = importlib.util.module_from_spec(_s); _s.loader.exec_module(T)
SR, D = T.SR, 60.0; T.D, T.N, T.CORPS = D, int(SR * D), .18; rng = np.random.default_rng(3)
T.VOIX = {"01": .55, "02": 2.35, "03": 5.2, "04": 11.1, "05": 15.7, "06": 21.3, "07": 25.0, "08": 28.9, "09": 32.9, "10": 41.0, "11": 54.9}
T.TEXTES = {"01": "Ça, c'est Nantes.", "02": "Enfin… presque.", "03": "Huit cents millions de points laser plus tard, la ville est là. Avec ses arbres.", "04": "Les trams sont toujours à l'heure. C'est l'avantage.", "05": "Il y a des lieux que vous connaissez.", "06": "Et on peut même entrer.",
            "07": "La Loire monte et descend, comme en vrai.", "08": "On prend un peu de hauteur ?", "09": "Vingt-quatre communes, et toutes ces données, ouvertes à tous.", "10": "Et puis on essaie des choses. Pour voir ce que ça change.", "11": "Le code est ouvert. Servez-vous !"}
NOMS, T0, PAS = 70, 33.4, .05      # la liste : combien de noms, quand le premier arrive, combien de secondes entre deux


def pince(note, d=1.1, clair=.5, g=1.):
    """Corde pincée (Karplus-Strong)."""
    f = T.hz(note); n = int(d * SR); p = int(SR / f); x = np.zeros(n); b = rng.uniform(-1, 1, p); x[:p] = np.convolve(b, np.ones(3) / 3, "same") * (1 - clair) + b * clair; a = np.zeros(p + 2); a[0] = 1; a[p] = -.4985; a[p + 1] = -.4985
    y = lfilter([1], a, x); return T.filtre(y, 4200) * T.env(n, .001, .25) * .34 * g


def marimba(note, d=.9, g=1.):
    n = int(d * SR); t = np.arange(n) / SR; f = T.hz(note); return (np.sin(2 * np.pi * f * t) * np.exp(-t / .24) + .28 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / .05) + .08 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / .02)) * np.minimum(1, t / .002) * T.env(n, .001, .2) * .4 * g


def doigts(g=1.): n = int(.16 * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, n); return (T.filtre(x, [1500, 3400], "band") * np.exp(-t / .016) + .5 * T.filtre(x, [2200, 5200], "band") * np.exp(-((t - .011) / .006) ** 2)) * .75 * g
def mains(g=1.): n = int(.3 * SR); t = np.arange(n) / SR; x = T.filtre(rng.normal(0, 1, n), [900, 3800], "band"); return x * sum(np.where(t >= q, np.exp(-(t - q) / (.012 if q < .02 else .06)), 0) for q in (0, .010, .021)) * .34 * g
def grelot(g=1.): n = int(.07 * SR); t = np.arange(n) / SR; return T.filtre(rng.normal(0, 1, n), 6500, "high") * np.sin(np.pi * np.minimum(1, t / .07)) ** 2 * .16 * g
def pied(g=1.): n = int(.26 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (52 * t + 60 * .022 * (1 - np.exp(-t / .022)))) * np.exp(-t / .085) * .8 * g


def contrebasse(note, d=.42, g=1.):
    n = int(d * SR); t = np.arange(n) / SR; f = T.hz(note); return (np.sin(2 * np.pi * f * t) + .42 * np.sin(4 * np.pi * f * t) * np.exp(-t / .16) + .16 * np.sin(6 * np.pi * f * t) * np.exp(-t / .07)) * np.exp(-t / .5) * T.env(n, .006, .07) * .52 * g


def souffle(d=.6, sens=1, g=1.):
    """Le passage d'un plan à l'autre."""
    n = int(d * SR); u = np.linspace(0, 1, n); x = rng.normal(0, 1, n); e = np.exp(-((u - .62) / .2) ** 2); y = T.filtre(x, [350, 1500], "band") * (1 - u) + T.filtre(x, [1200, 5200], "band") * u; p = sens * (2 * u - 1) * .8; a = (p + 1) * np.pi / 4; return np.stack([y * e * np.cos(a), y * e * np.sin(a)], 1) * .55 * g


ACCORDS = [("C", ["C4", "E4", "G4", "D5"], "C2"), ("Am", ["A3", "C4", "E4", "G4"], "A1"), ("F", ["A3", "C4", "F4", "G4"], "F1"), ("G", ["B3", "D4", "G4", "A4"], "G1")]
AIR = [["G5", None, "E5", None, "G5", "A5", None, "E5"], ["C5", None, "D5", None, "E5", None, None, None], ["A5", None, "G5", None, "F5", "E5", None, "C5"], ["D5", None, "E5", None, "D5", None, "G4", None]]      # huit croches par mesure


def musique():
    sec, eau = T.Piste(), T.Piste(); rythme = []
    def mesure(t, k, cordes=1., air=0., bat=1., basse=1., fin=9e9):
        _, c, b = ACCORDS[k % 4]
        for i in range(8):
            q = t + i * .25 + (.03 if i % 2 else 0)      # un peu de balancement
            if q >= fin: break
            if cordes: eau.pose(q, T.stereo(pince(c[[0, 2, 1, 3, 0, 2, 3, 1][i]], g=1. if i % 4 == 0 else .7), -.35), .62 * cordes)
            if cordes and i in (2, 5): [eau.pose(q + .012 * j, T.stereo(pince(n, .5, .8, .5), .3), .5 * cordes) for j, n in enumerate(c)]
            if air and AIR[k % 4][i]: eau.pose(q, T.stereo(marimba(AIR[k % 4][i]), .25), .55 * air)
            if bat: sec.pose(q, T.stereo(grelot(1. if i % 2 else .55), .4), .8 * bat)
            if basse and i in (0, 3, 6): sec.pose(q, contrebasse(b if i != 6 else c[2][0] + "2", .42 if i else .6), .62 * basse)
        if bat:
            for i in (0, 1.0, 1.75):
                if t + i < fin: sec.pose(t + i, pied(1. if i == 0 else .7), .62 * bat)
            for i in (.5, 1.5):
                if t + i < fin: sec.pose(t + i, doigts(), .8 * bat)
    # 0 à 2,7 s : quelques cordes, tranquille
    mesure(0, 0, 1., 0, 0, 0, 2.4)
    # 2,7 à 7 s : les points laser, une pluie de petites notes
    penta = ["C5", "D5", "E5", "G5", "A5", "C6", "D6", "E6", "G6"]
    for i in range(44): t = 2.75 + 4.1 * (i / 44); eau.pose(t + rng.uniform(0, .05), T.stereo(marimba(penta[int(rng.integers(0, 9))], .5), rng.uniform(-.8, .8)), .10 + .10 * np.sin(np.pi * i / 44))
    eau.pose(2.7, T.cordes(["C3", "G3", "D4"], 4.4, 1.2, .5, 1000), .28); eau.pose(5.9, souffle(1.3, 1), .5)
    # 7 à 24 s : la balade
    for k in range(4): mesure(7 + 2 * k, k, 1., 1. if k > 1 else 0, .85)
    for k in range(4): mesure(15 + 2 * k, k, 1., .9, 1.)
    mesure(23, 0, 1., 0, .8, 1., 23.99)
    for i in range(6): sec.pose(15 + 1.5 * i, T.stereo(mains(), 0), .55); eau.pose(15 + 1.5 * i - .38, souffle(.6, 1 if i % 2 else -1), .55)
    # 24 à 28,5 s : la Loire monte, les notes aussi
    eau.pose(23.6, souffle(.7, 0), .5); eau.pose(24, T.cordes(["F2", "C3", "A3", "E4"], 4.9, 1.1, .9, 1300), .42)
    for i, n in enumerate(["F4", "A4", "C5", "E5", "A4", "C5", "E5", "G5", "C5", "E5", "G5", "A5", "E5", "G5", "A5", "C6", "G5", "A5"]): eau.pose(24.25 + .25 * i, T.stereo(marimba(n, 1.), .5 * np.sin(i)), .34)
    # 28,5 à 33 s : on monte
    eau.pose(28.4, T.cordes(["G2", "D3", "B3", "D4", "A4"], 5.2, 2.6, .5, 2400), .5); eau.pose(28.6, T.montee(4.5, 240, 5200, "G4"), .22)
    for i in range(16): eau.pose(29 + .25 * i, T.stereo(pince(["G4", "B4", "D5", "G5"][i % 4], .6, .6), .4 * (-1) ** i), .2 + .02 * i)
    # 33 à 38,7 s : la liste, une note par nom
    eau.pose(33, T.cordes(["C3", "G3", "E4", "B4"], 3., .15, .8, 1700), .45); eau.pose(36, T.cordes(["A2", "E3", "C4", "G4"], 2.9, .3, .4, 1700), .42); sec.pose(33, contrebasse("C2", .9), .6); sec.pose(36, contrebasse("A1", .9), .6)
    gamme = ["C5", "D5", "E5", "G5", "A5", "C6", "D6", "E6"]
    for i in range(NOMS): eau.pose(T0 + PAS * i, T.stereo(marimba(gamme[(i * 3 + i // 8) % 8], .45), -.8 + 1.6 * (i // 18) / 3), .15 if i % 4 else .24)
    for i in range(10): sec.pose(33.5 + .5 * i, doigts(), .45)
    # 38,7 à 54 s : on redescend, et on essaie
    eau.pose(38.5, souffle(2.2, 0), .8); sec.pose(41, T.stereo(mains(), 0), .7)
    for k in range(6): mesure(41 + 2 * k, k, 1., 0 if k == 0 else 1., 1.)
    mesure(53, 2, 1., 0, .8, 1., 54.4)
    for t, s in ((43.5, 1), (46.7, -1), (50.3, 1), (54.5, -1)): eau.pose(t - .3, souffle(.8, s), .6)
    # 54,4 à 60 s : au revoir
    eau.pose(54.5, T.cordes(["G2", "D3", "B3", "F4"], 2.6, .5, .3, 1500), .34)
    for t, n in ((57.25, "G5"), (57.5, "A5"), (57.75, "B5"), (58., "C6")): eau.pose(t, T.stereo(marimba(n, 1.4), .2), .55)
    [eau.pose(58 + .03 * j, T.stereo(pince(n, 2., .5), -.2), .6) for j, n in enumerate(["C3", "G3", "C4", "E4", "G4", "D5"])]; sec.pose(58, contrebasse("C2", 1.4), .7); sec.pose(58, pied(), .5); sec.pose(58.5, T.stereo(doigts(), 0), .6)
    r = T.salle(1.3, 5200); s = eau.x; m = sec.x + s + .22 * np.stack([fftconvolve(s[:, c], r[:, c])[:len(s)] for c in (0, 1)], 1); m = m[:T.N]; k = int(59.2 * SR); m[k:] *= np.linspace(1, 0, T.N - k)[:, None] ** 1.2; return T.filtre(m, 32, "high")


if __name__ == "__main__": T.mixe(musique(), *sys.argv[1:3])
