"""La bande-son de « La chatière est ouverte » : musique originale, composée et calculée ici (aucun échantillon, aucun droit), et la voix posée dessus.

  .venv/bin/python -I cartes/jumeau/film_vivre_son.py cartes/jumeau/film_vivre_voix <sortie.wav>      (écrit aussi les sous-titres, <sortie.srt>)

Fa majeur, 120 à la minute : contrebasse à pas de chat, cordes pincées, marimba, doigts. Tout s'arrête quand l'œil s'ouvre ; une note par petite eau vidée, une dernière pour la gamelle.
Les instruments viennent de film_court_son.py et de teaser_son.py.
"""
import importlib.util, os, sys
import numpy as np
from scipy.signal import fftconvolve
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__))


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


F, V = module("film_court_son"), module("film_vivre"); T = F.T; SR, D = T.SR, 59.6; T.D, T.N, T.CORPS = D, int(SR * D), .18; rng = np.random.default_rng(11); pince, marimba, doigts, grelot, pied, contrebasse, souffle, st = F.pince, F.marimba, F.doigts, F.grelot, F.pied, F.contrebasse, F.souffle, T.stereo
T.VOIX = {"01": .45, "02": 5.5, "03": 9.3, "04": 13.55, "05": 16.3, "06": 21.45, "07": 25.75, "08": 30.7, "09": 33.7, "10": 36.75, "11": 37.75, "12": 40.1, "13": 45.4, "15": 50.35, "14": 55.6}
T.TEXTES = {"01": "Un chat, ça sait où faire la sieste.", "02": "L'ombre tourne ? Il tourne avec.", "03": "Nous, on a calculé. Sous les arbres : cinq heures d'ombre sur six.", "04": "Les toits, à treize heures ? Sans façon.", "05": "À gauche, notre calcul. À droite, le satellite. Presque jumeaux.", "06": "Cinq heures du matin. Encore tiède. Pratique, pour un chat.", "07": "La nuit, tous les chats sont gris. Les communes, pas longtemps.",
            "08": "Un moustique, passe encore. Mais un tigre…", "09": "On vide l'eau qui dort. Partout.", "10": "Même la gamelle ?", "11": "Même la gamelle.", "12": "Et pour boire ? Pas ici : c'est la Loire, avant le robinet.", "13": "On remonte. Le dioxyde d'azote, lui, descend.", "15": "Et les cambriolages enregistrés. Sans commentaire.", "14": "Le code est ouvert. La chatière aussi."}

ACCORDS = [["F3", "A3", "C4", "E4"], ["D3", "A3", "C4", "F4"], ["G3", "Bb3", "D4", "F4"], ["E3", "Bb3", "C4", "G4"]]
PAS = [["F1", "A1", "C2", "D2"], ["D2", "C2", "A1", "F1"], ["G1", "Bb1", "D2", "Bb1"], ["C2", "E2", "G1", "E1"]]      # la contrebasse marche, un pas par temps
AIR = [["A4", None, "C5", None, None, "D5", "C5", None], ["A4", None, "F4", None, "G4", "A4", None, None], ["Bb4", None, "D5", None, None, "F5", "D5", None], ["C5", None, "Bb4", None, "G4", None, "E4", None]]      # le motif du chat, en croches


def moustique(d):
    """Un petit zonzon qui traverse de gauche à droite, plus près au milieu."""
    n = int(d * SR); u = np.linspace(0, 1, n); f = 560 + 40 * np.sin(2 * np.pi * 1.7 * u * d) + 26 * np.sin(2 * np.pi * 4.3 * u * d) - 70 * u; p = 2 * np.pi * np.cumsum(f) / SR; y = sum(np.sin(k * p) / k ** 1.1 for k in range(1, 9)); y = T.filtre(y, [420, 5200], "band") * (.8 + .2 * np.sin(2 * np.pi * 23 * u * d)); e = np.sin(np.pi * u) ** 1.6; a = (np.clip(2.2 * u - 1.1, -1, 1) * .9 + 1) * np.pi / 4; return np.stack([y * e * np.cos(a), y * e * np.sin(a)], 1) * .2


def goutte(f0=520, g=1.): n = int(.16 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.6 * t / .16)) / SR) * np.exp(-t / .035) * np.minimum(1, t / .002) * .3 * g
def tinte(note, g=1.): return T.verre(note, 1.6) * g


def musique():
    sec, eau = T.Piste(), T.Piste()
    def mesure(t, k, cordes=0., air=0., marche=0., bat=0., fin=9e9):
        c, b = ACCORDS[k % 4], PAS[k % 4]
        for i in range(8):
            q = t + i * .25 + (.045 if i % 2 else 0)      # un balancement nonchalant
            if q >= fin: break
            if marche and i % 2 == 0: sec.pose(q, contrebasse(b[i // 2], .46), .62 * marche)
            if marche and i == 7: sec.pose(q, contrebasse(b[3], .16), .26 * marche)
            if cordes and i in (2, 5): [eau.pose(q + .014 * j, st(pince(n, .55, .7, .55), .32), .55 * cordes) for j, n in enumerate(c)]
            if cordes and i in (0, 3, 6): eau.pose(q, st(pince(c[[0, 2, 1][i // 3]], .9, .45, .8), -.35), .5 * cordes)
            if air and AIR[k % 4][i]: eau.pose(q, st(marimba(AIR[k % 4][i], 1.), .22), .6 * air)
            if bat: sec.pose(q, st(grelot(1. if i % 2 else .5), .42), .75 * bat)
            if bat and i in (2, 6): sec.pose(q, doigts(), .7 * bat)
            if bat and i in (0, 5): sec.pose(q, pied(1. if i == 0 else .6), .5 * bat)
    # 0 à 4 s : la sieste. Le motif, presque seul
    mesure(0, 0, 0, 1.); mesure(2, 1, .7, 1.); eau.pose(0, T.cordes(["F3", "C4"], 4.4, 1.2, 1., 900), .16); eau.pose(3.1, souffle(1.1, 1), .4); eau.pose(4, tinte("C6", .5))
    # 4 à 9 s : l'ombre tourne. La contrebasse à pas de chat, puis les cordes
    mesure(4, 0, 0, 0, 1.); mesure(6, 1, .55, 0, 1., .4); mesure(8, 2, .7, .7, 1., .6)
    # 9 à 20 s : la chaleur
    eau.pose(8.9, souffle(1.2, 1), .5); mesure(10, 3, .9, .7, 1., .8); mesure(12, 0, .9, 1., 1., .9); eau.pose(12.9, souffle(1.6, -1), .7); eau.pose(13.4, T.cordes(["F2", "C3", "A3", "E4"], 3.2, .8, 1.2, 1500), .3)
    for i, k in enumerate((1, 2, 3)): mesure(14 + 2 * i, k, 1., 1. if i != 1 else .5, 1., 1., 19.9)
    eau.pose(16.0, souffle(1.1, -1), .6); sec.pose(17.3, doigts(), .9); eau.pose(17.3, tinte("G5", .5)); eau.pose(19.0, souffle(.8, -1), .5)
    # 20 à 25 s : la nuit tombe, tout ralentit
    eau.pose(19.5, T.cordes(["D2", "A2", "F3", "C4", "E4"], 5.8, .9, 1.2, 1200), .42); eau.pose(21.3, souffle(1.1, 0), .4)
    for q, n in ((20, "A5"), (20.75, "F5"), (21.5, "E5"), (22, "C5"), (22.75, "D5"), (23.5, "A4"), (24.25, "C5"), (24.75, "F5")): eau.pose(q, st(marimba(n, 1.4), .4 * np.sin(q * 3)), .3)
    for q, n in ((20, "D2"), (21.5, "A1"), (22, "D2"), (23.5, "C2"), (24.5, "F1")): sec.pose(q, contrebasse(n, .8), .5)
    # 25 à 30 s : gris, puis un accord qui monte à chaque arrêt
    eau.pose(24.9, souffle(1.5, 1), .5)
    for i, q in enumerate((25.5, 26, 26.5, 27, 27.5, 28, 28.5, 29, 29.5)): sec.pose(q, contrebasse(["Bb1", "D2", "F1", "A1", "G1", "Bb1", "C2", "E1", "F1"][i], .4), .5); sec.pose(q + .295, st(grelot(), .4), .5)
    for (q, _), c in zip(V.ANNEES[1:], (("F4", "Bb4"), ("A4", "D5"), ("C5", "G5"))): [eau.pose(q + .08 * k, st(marimba(n, 1.2), .3 * np.sin(q * 7 + k)), .6) for k, n in enumerate(c)]; eau.pose(q, st(pince(c[0], .5, .6, .6), -.3), .4)
    eau.pose(28.9, T.cordes(["C3", "G3", "Bb3", "E4"], 1.9, .2, .9, 1500), .3); eau.pose(28.9, tinte("C6", .4))
    # 30 à 33 s : le zonzon. Quelques pas, puis plus rien
    eau.pose(29.9, moustique(4.6), .62); eau.pose(29.9, souffle(.8, 1), .35)
    for q, n in ((30.5, "F1"), (31, "A1"), (31.5, "C2"), (32, "D2"), (32.4, "E2")): sec.pose(q, contrebasse(n, .34), .5)
    sec.pose(V.OEIL, st(pince("E5", .5, .9), 0), .55); eau.pose(V.OEIL, tinte("E6", .22))
    # 35 à 39,4 s : les petites eaux
    for (q, _), n, f in zip(V.GESTES[:4], ["C4", "F4", "A4", "C5"], (330, 410, 500, 560)):
        eau.pose(q, st(marimba(n, 1.1, 1.1), -.5 + .35 * (q - 34.95) * 2), .7); eau.pose(q + .012, st(pince(n, .7, .6), .2), .45); sec.pose(q, contrebasse("F1" if q < 35.5 else "C2", .3), .5); eau.pose(q + .10, goutte(f), .45); sec.pose(q + .225, doigts(), .45)
    q = V.GESTES[4][0]; eau.pose(q, st(marimba("F5", 1.6, 1.2), 0), .8); eau.pose(q + .1, goutte(620), .5); [eau.pose(q + .03 * j, st(pince(n, 1.6, .5), -.2), .55) for j, n in enumerate(["F2", "C3", "A3", "C4", "E4", "A4"])]; sec.pose(q, contrebasse("F1", .9), .7)
    for i, n in enumerate(["A5", "C6", "D6", "F6"]): eau.pose(q + .5 + .125 * i, st(marimba(n, .8), .5 * (-1) ** i), .34)
    # 39,4 à 45 s : la Loire, les verres
    eau.pose(39.2, souffle(.9, 0), .5); eau.pose(39.4, T.cordes(["Bb1", "F2", "D3", "A3", "C4"], 6.6, .9, 1.2, 1500), .44)
    for i, n in enumerate(("F5", "C5", "A5")): eau.pose(40.5 + .09 * i, tinte(n, .75)); eau.pose(44.9 + .07 * i, tinte(n, .3))
    for q, n in ((40, "Bb1"), (41.5, "F2"), (42, "G1"), (43.5, "D2"), (44, "C2")): sec.pose(q, contrebasse(n, .8), .5)
    for q, n in ((42, "D5"), (42.75, "F5"), (43.5, "E5"), (44.25, "C5")): eau.pose(q, st(marimba(n, 1.3), .35), .28)
    # 45 à 49,6 s : on monte, la mélodie descend
    eau.pose(45.1, souffle(1.4, 1), .6); mesure(46, 1, .7, 0, 1., .7, 48.4); eau.pose(45.6, T.cordes(["D3", "A3", "C4", "F4"], 3.4, .7, .8, 1900), .3); mesure(48, 2, .5, 0, .8, .3, 49.6)
    for i, n in enumerate(["F6", "D6", "C6", "A5", "G5", "F5", "D5", "C5", "A4", "G4", "F4", "D4", "C4"]): eau.pose(45.95 + .085 * i, st(marimba(n, .9), .6 - .1 * i), .34)
    # 49,6 à 53,2 s : un accord tenu, rien d'autre
    eau.pose(49.3, T.cordes(["G2", "D3", "Bb3", "D4", "F4"], 5.2, 1.0, 1.3, 1100), .42); sec.pose(49.75, contrebasse("G1", 1.2), .4); eau.pose(49.2, souffle(1.3, 0), .4)
    # 53,2 à 59,6 s : le plongeon, le motif revient, le chat dort
    eau.pose(52.8, T.montee(2.1, 300, 4200, "C4"), .2); eau.pose(53.1, souffle(1.6, -1), .7); mesure(55, 0, 1., 1., 1., .9); mesure(57, 1, 1., 1., 1., .9, 58.4)
    [eau.pose(58.5 + .035 * j, st(pince(n, 1.1, .5), -.2), .65) for j, n in enumerate(["F2", "C3", "A3", "C4", "E4", "A4"])]; eau.pose(58.5, st(marimba("F5", 1.1, 1.2), .1), .7); eau.pose(58.62, tinte("F6", .3)); sec.pose(58.5, contrebasse("F1", 1.), .7); sec.pose(58.5, doigts(), .5)
    r = T.salle(1.3, 5000); s = eau.x; m = sec.x + s + .22 * np.stack([fftconvolve(s[:, c], r[:, c])[:len(s)] for c in (0, 1)], 1); m = m[:T.N]
    a, b = int((V.OEIL + .35) * SR), int(34.93 * SR); e = np.ones(T.N); e[a:b] = 0; k = int(.12 * SR); e[a - k:a] = np.linspace(1, 0, k); m = m * e[:, None]      # le silence : l'œil ouvert, puis la voix seule, jusqu'à la première eau
    m = m * calme()[:, None]; k = int(59.35 * SR); m[k:] *= np.linspace(1, 0, T.N - k)[:, None]; return T.filtre(m, 32, "high")


def calme():
    """Sous chaque phrase, la musique baisse d'avance de 5,5 dB, en plus de ce que fait T.mixe : la voix passe devant."""
    from scipy.io import wavfile
    e = np.ones(T.N); d = sys.argv[1] if len(sys.argv) > 2 else os.path.join(ICI, "film_vivre_voix"); p, q = int(.18 * SR), int(.35 * SR)
    for k, t in T.VOIX.items():
        sr, x = wavfile.read(os.path.join(d, k + ".wav")); i, j = int(t * SR), int((t + len(x) / sr) * SR); c = np.ones(T.N); c[i:j] = .53; c[max(0, i - p):i] = np.linspace(1, .53, p)[-min(p, i):]; f = min(q, T.N - j); c[j:j + f] = np.linspace(.53, 1, q)[:f]; e = np.minimum(e, c)
    return e


def separe(f):
    """Deux phrases se répondent de près (« Même la gamelle ? ») : un sous-titre s'efface quand le suivant arrive."""
    S = lambda h: sum(float(x.replace(",", ".")) * k for x, k in zip(h.split(":"), (3600, 60, 1))); B = [b.split("\n") for b in open(f, encoding="utf8").read().strip().split("\n\n")]
    for a, b in zip(B, B[1:]):
        de, fin = a[1].split(" --> "); suite = b[1].split(" --> ")[0]
        if S(fin) > S(suite) - .04: v = S(suite) - .04; a[1] = f"{de} --> 00:{int(v) // 60:02d}:{v % 60:06.3f}".replace(".", ",")
    open(f, "w", encoding="utf8").write("\n\n".join("\n".join(b) for b in B) + "\n")


if __name__ == "__main__": T.mixe(musique(), *sys.argv[1:3]); separe(sys.argv[2].replace(".wav", ".srt"))
