"""La bande-son de « Nantes, jumeau numérique 3D » : musique originale, composée et calculée ici (aucun échantillon, aucun droit), et la voix posée devant.

  .venv/bin/python -I cartes/jumeau/film_pro_son.py cartes/jumeau/film_pro_voix <sortie.wav>      (écrit aussi les sous-titres, <sortie.srt>)

Ré majeur, 75 à la minute : piano, cordes tenues, un pouls grave et régulier. Chaque plan commence avec un accord : la partition se déduit du minutage de film_pro.py, l'image et la musique changent ensemble.
La musique se retire pour l'incendie, se tait une demi-seconde avant la crue, et le thème du début revient à la fin. Les instruments viennent de teaser_son.py et de film_court_son.py.
"""
import importlib.util, os, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__))


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


C, F = module("film_court_son"), module("film_pro"); T = C.T; SR, D = T.SR, F.D; T.D, T.N, T.CORPS = D, int(SR * D), .3; st = T.stereo; B = .8      # un temps
T.VOIX = F.VOIX; CHIFFRES = (("cent vingt-six", "126"), ("vingt-trois", "23"), ("deux mille huit", "2008"), ("Dix-huit communes sur vingt-quatre", "18 communes sur 24"), ("cinquante mille", "50 000"), ("dix minutes", "10 minutes"), ("plus de vingt.", "plus de 20."), ("deux mille quinze", "2015"), ("mille neuf cent dix", "1910"), ("cinq mille", "5 000"), ("cinq mètres", "5 mètres"))


def ecrit(t):
    for a, b in CHIFFRES: t = t.replace(a, b)
    return t


T.TEXTES = {f"{i + 1:02d}": ecrit(s[2]) for i, s in enumerate(F.SCENES)}
# accord : basse, notes du piano, notes des cordes
A = {"D": ("D2", ["D3", "A3", "E4", "F#4", "A4"], ["D3", "A3", "F#4"]), "Bm": ("B1", ["B2", "F#3", "D4", "E4", "A4"], ["B2", "F#3", "D4"]), "G": ("G1", ["G2", "D3", "B3", "D4", "A4"], ["G2", "D3", "B3"]), "A": ("A1", ["A2", "E3", "B3", "C#4", "E4"], ["A2", "E3", "C#4"]),
     "Em": ("E2", ["E3", "B3", "D4", "G4", "B4"], ["E3", "B3", "G4"]), "F#m": ("F#1", ["F#2", "C#3", "A3", "C#4", "E4"], ["F#2", "C#3", "A3"]), "Dw": ("D2", ["D3", "A3", "D4", "E4", "A4"], ["D2", "A2", "D3", "A3"])}
# plan : accords, force du piano, des cordes, du pouls, des notes claires
PARTITION = {"chateau": ("D Bm", .35, .9, 0, .5), "points": ("G D", .7, .8, .3, 1.), "rue": ("Bm A", .9, .7, .6, .6), "fiche": ("G D", .9, .6, .7, .5), "interieurs": ("Em A", .8, .7, .6, .5),
             "transports": ("D Bm", 1., .6, 1., .3), "direct": ("G A", .9, .6, 1., .3), "journee": ("Bm F#m", .7, .8, .6, .3), "loire": ("G D", .8, 1.1, .8, .8), "communes": ("Em A", 1., 1.2, 1., .9),
             "batiments": ("D Bm", .9, .5, .8, .5), "chauffage": ("G", .9, .5, .8, .5), "sols": ("Em", .9, .5, .8, .5), "regles": ("Bm A", .9, .6, .9, .5),
             "chaleur": ("Bm G", .8, .8, .7, .3), "eau": ("D A", .7, .8, .5, .6), "air": ("G D", .8, .7, .7, .4), "moustique": ("Em Bm", .7, .7, .7, .3), "cambriolages": ("F#m", .6, .7, .5, .2),
             "immeuble": ("Bm G", .7, .9, .9, .3), "foule": ("Em", .8, .9, 1., .3), "tempete": ("F#m Bm", .7, 1., 1., .2), "pont": ("G A", .8, .8, 1., .2), "incendie": ("Bm Em", 0, .55, 0, 0), "crue": ("Bm G Em", .45, 1.15, .45, .3),
             "sources": ("D A", .9, .8, .7, .8), "fin": ("G Dw", 1., 1.1, .3, 1.)}
MOTIF = [4, 1, 3, 2, 4, 2, 3, 1]      # les huit croches d'une mesure, dans les notes de l'accord


def pouls(g=1.): n = int(.5 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (46 * t + .9 * (1 - np.exp(-t / .03)))) * np.exp(-t / .13) * .75 * g


def musique():
    sec, eau = T.Piste(), T.Piste()
    for n, (acc, p, c, b, h) in PARTITION.items():
        t0, d = F.DEBUT[n], F.DUREE[n]; acc = acc.split(); k = len(acc); pas = round(d / k / .4) * .4      # les accords se partagent le plan, sur les croches
        for i, a in enumerate(acc):
            t = t0 + i * pas; q = (d - (k - 1) * pas) if i == k - 1 else pas; bas, pn, cd = A[a]; calme = n in ("chateau", "incendie", "crue")
            if c: eau.pose(t - .12, T.cordes(cd, q + .9, .55 if not calme else 1.2, .9, 1500 if n != "incendie" else 800, large=.9), .27 * c)
            if p:
                [eau.pose(t + .016 * j, st(T.piano(m, 4.), .3 * (j - 2) / 2), .50 * p) for j, m in enumerate(pn[:3])]
                for j in range(int(round(q / .4))):
                    if calme and j % 2: continue
                    if j: eau.pose(t + j * .4, st(T.piano(pn[MOTIF[j % 8]], 2.6), .35 * (-1) ** j), .30 * p * (1. if j % 4 == 0 else .72))
            if b:
                for j in range(int(round(q / .8))): sec.pose(t + j * .8, pouls(), .55 * b * (1 if j % 2 == 0 else .55))
                for j in range(int(round(q / .4))): sec.pose(t + j * .4, st(T.basse(bas, .34, 420), 0), .22 * b * (1 if j % 4 == 0 else .6))
            if h and i == 0: eau.pose(t, T.verre("A5", 3.), .34 * h); eau.pose(t + .8, T.verre("F#5" if a[0] in "DB" else "D5", 3.), .24 * h)
    # les grands moments : l'arrivée du titre, le recul sur les 24 communes, « Et si… ? », la crue, la fin
    eau.pose(F.DEBUT["communes"] - 1.2, T.montee(1.2, 260, 3000), .20); eau.pose(F.DEBUT["communes"], T.impact(4.), .26); eau.pose(F.DEBUT["immeuble"] - .8, T.montee(.8, 220, 1800), .14); eau.pose(F.DEBUT["immeuble"], T.impact(3.5), .30)
    eau.pose(F.DEBUT["crue"] + 1.6, T.cordes(["D3", "B3", "F#4"], F.DUREE["crue"] - 1.6, 2.6, 1.4, 2000), .24); eau.pose(F.DEBUT["fin"], T.verre("D6", 5.), .3); eau.pose(F.DEBUT["fin"], T.impact(4.), .2)
    # le trait qui pose l'information suivante : un souffle court
    for q in (F.P2["batiments"], F.DEBUT["chauffage"], F.DEBUT["sols"], F.DEBUT["regles"], F.P2["regles"], F.P2["chaleur"]): eau.pose(q - .35, C.souffle(.8, 1), .22)
    r = T.salle(2.6, 4600); s = eau.x; m = .7 * sec.x + s + .30 * np.stack([fftconvolve(s[:, i], r[:, i])[:len(s)] for i in (0, 1)], 1); m = m[:T.N]
    e = np.ones(T.N); i = lambda t: int(t * SR); a = F.DEBUT["crue"]; e[i(a - .08):i(a + .45)] = 0; k = int(.35 * SR); e[i(a - .08) - k:i(a - .08)] = np.linspace(1, 0, k); k = int(1.2 * SR); e[i(a + .45):i(a + .45) + k] = np.linspace(0, 1, k)      # une demi-seconde de silence avant la crue
    m *= (e * sous_la_voix())[:, None]; k = int(1.3 * SR); m[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5; return T.filtre(m, 34, "high")


def sous_la_voix():
    """La musique baisse avant chaque phrase et ne remonte que dans les vrais silences : on n'a jamais à tendre l'oreille."""
    e = np.ones(T.N); p, q = int(.22 * SR), int(.45 * SR); bas = .5
    for k, t in T.VOIX.items():
        f = os.path.join(sys.argv[1], k + ".wav")
        if not os.path.exists(f): continue
        sr, x = wavfile.read(f); i, j = int(t * SR), min(T.N, int((t + len(x) / sr) * SR)); c = np.ones(T.N); c[i:j] = bas; a = max(0, i - p); c[a:i] = np.linspace(1, bas, p)[p - (i - a):]; z = min(q, T.N - j); c[j:j + z] = np.linspace(bas, 1, q)[:z]; e = np.minimum(e, c)
    return e


_voix = T.les_voix


def devant(dossier): v, f = _voix(dossier); return 1.7 * v, f      # 4,6 dB de plus que dans les films précédents : ici la voix explique, la musique accompagne


T.les_voix = devant
if __name__ == "__main__": T.mixe(musique(), *sys.argv[1:3])
