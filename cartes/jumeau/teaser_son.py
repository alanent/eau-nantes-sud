"""La bande-son du teaser : musique composée et calculée ici (aucun échantillon, aucun droit), voix posée dessus, mixage.

  .venv/bin/python -I cartes/jumeau/teaser_son.py cartes/jumeau/teaser_voix <sortie.wav>      (écrit aussi les sous-titres, <sortie.srt>)

Le dossier contient une prise par phrase (01.wav à 20.wav). 120 à la minute : une image de film toutes les 0,04 s, un temps toutes les 0,5 s, une mesure toutes les 2 s.
Ré mineur. Un motif de deux notes en suspens (sensible, puis tierce) revient à chaque « Et si » et ne trouve sa note d'arrivée qu'à 93 s, en ré majeur.
"""
import sys, os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly

SR, D = 48000, 100.0
N = int(SR * D)
CORPS = .55      # combien de grave on ajoute à la voix
rng = np.random.default_rng(15)
# Début de chaque phrase, en secondes dans le film.
VOIX = {"01": 1.7, "02": 5.0, "03": 11.1, "04": 14.7, "05": 18.6, "06": 22.05, "07": 34.6, "08": 38.6, "09": 42.1, "10": 48.35, "11": 52.7, "12": 56.35, "13": 59.35, "14": 62.4, "15": 67.4, "16": 71.15, "17": 74.25, "18": 77.0, "19": 85.7, "20": 90.5}
TEXTES = {"01": "Un point. Un seul.", "02": "Il en a fallu plus de huit cents millions.", "03": "Et Nantes est apparue.", "04": "Ses arbres, placés un par un.", "05": "Les trams passent à leur heure.", "06": "Cette ville, vous la tenez debout.", "07": "Sous les façades, l'âge des murs.", "08": "Sous les rues, la chaleur.", "09": "Et la Loire respire. De cinq mètres, ce jour-là.", "10": "À cette ville, on peut poser des questions.", "11": "Et si la Loire débordait ?", "12": "Et si le pont de Cheviré fermait ?", "13": "Et si la tempête revenait ?", "14": "Et si une manifestation dégénérait ?", "15": "Et si on construisait ici ?", "16": "Ici, même le passé se rejoue.", "17": "L'incendie de Saint-Donatien.", "18": "Et le jour où Nantes s'est arrêtée.", "19": "La ville s'est tue. Les données, non.", "20": "Le code est ouvert. La prochaine question est la vôtre."}


def hz(n):
    """Nom de note (« D3 », « Bb2 ») vers hertz."""
    p = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[n[0]]; r = n[1:]
    if r[0] in "#b": p += 1 if r[0] == "#" else -1; r = r[1:]
    return 440 * 2 ** ((p + 12 * (int(r) + 1) - 69) / 12)


def filtre(x, f, genre="low", ordre=2):
    f = np.clip(np.atleast_1d(f) / (SR / 2), 1e-4, .98); return sosfilt(butter(ordre, f if len(f) > 1 else f[0], genre, output="sos"), x, axis=0)


def scie(f, n, vib=0., phase=0.):
    """Dent de scie sans repliement audible (correction polyblep)."""
    t = np.arange(n) / SR; k = f * (1 + vib * np.sin(2 * np.pi * (4.6 + phase) * t + 7 * phase)) / SR; p = (np.cumsum(k) + phase) % 1; y = 2 * p - 1
    a = p < k; b = p > 1 - k; q = p[a] / k[a]; y[a] -= q + q - q * q - 1; q = (p[b] - 1) / k[b]; y[b] -= q * q + q + q + 1
    return y


def env(n, att, rel, tenue=1., courbe=2.):
    e = np.full(n, tenue); a, r = min(int(att * SR), n), min(int(rel * SR), n); e[:a] *= np.linspace(0, 1, a) ** (1 / 1.4); e[n - r:] *= np.linspace(1, 0, r) ** courbe; return e


def stereo(m, pan=0.):
    a = (pan + 1) * np.pi / 4; return np.stack([m * np.cos(a), m * np.sin(a)], 1) * 1.2


class Piste:
    dec = 0.      # décalage des mesures qui suivent : la partition garde ses temps d'origine quand une scène s'allonge
    def __init__(self): self.x = np.zeros((N + 6 * SR, 2))
    def pose(self, t, s, g=1.):
        i = int(round((t + Piste.dec) * SR)); s = s if s.ndim == 2 else stereo(s); j = min(len(self.x), i + len(s))
        if i < 0: s, i = s[-i:], 0
        if j > i: self.x[i:j] += g * s[:j - i]


# ---------------------------------------------------------------- les instruments
def cordes(notes, d, att=.35, rel=.6, clair=2600, voix=7, large=.8):
    n = int(d * SR); o = np.zeros((n, 2))
    for note in notes:
        f = hz(note) if isinstance(note, str) else note
        for k in range(voix):
            u = (k / (voix - 1) - .5) * 2; o += stereo(scie(f * 2 ** (u * 11 / 1200 + rng.normal(0, 2) / 1200), n, .0022, rng.random()), u * large)
    o = filtre(filtre(o, clair), 90, "high"); return o * env(n, att, rel)[:, None] / (voix * len(notes)) ** .5 * .5


def coup_archet(note, d=.24, g=1.):
    n = int((d + .12) * SR); f = hz(note); o = np.zeros((n, 2))
    for k in range(4): u = k / 1.5 - 1; o += stereo(scie(f * 2 ** (u * 8 / 1200), n, 0, rng.random()), u * .7)
    e = np.exp(-np.arange(n) / SR / (d * .55)) * np.minimum(1, np.arange(n) / (.008 * SR)); return filtre(o, 3400) * e[:, None] * .34 * g


def cuivres(notes, d, eclat=1., att=.05, rel=.5):
    """Le son s'ouvre quand il grandit, comme un vrai pupitre."""
    n = int(d * SR); o = np.zeros((n, 2)); t = np.arange(n) / SR; ouv = np.minimum(1, t / (att * 3)) * np.exp(-t / (d * 1.1))
    for note in notes:
        f = hz(note)
        for k in range(5): u = k / 2 - 1; o += stereo(scie(f * 2 ** (u * 7 / 1200), n, .003 * (t > .4).max(), rng.random()), u * .55)
    sombre, vif = filtre(o, 520), filtre(o, 3000 * eclat); return np.tanh((sombre + vif * (ouv ** 1.5)[:, None] * .9) * .32) * env(n, att, rel)[:, None]


def choeur(notes, d, att=1.2, rel=1.4):
    n = int(d * SR); o = np.zeros((n, 2))
    for note in notes:
        for k in range(8): u = k / 3.5 - 1; o += stereo(scie(hz(note) * 2 ** (u * 16 / 1200), n, .005, rng.random()), u)
    s = sum(g * filtre(o, [c * .86, c * 1.16], "band") for c, g in ((640, 1.), (1080, .7), (2650, .22), (3300, .12))); return s * env(n, att, rel)[:, None] * .22


def tambour(f=62, d=1.1, dur=1.):
    n = int(d * SR); t = np.arange(n) / SR; p = 2 * np.pi * np.cumsum(f * (1 + 1.9 * np.exp(-t / .028))) / SR
    peau = np.sin(p) * np.exp(-t / (.30 * dur)); bois = filtre(rng.normal(0, 1, n), [180, 2100], "band") * np.exp(-t / .035); return np.tanh((peau * 1.5 + bois * .8) * 1.3) * .8


def grosse_caisse(d=.5):
    n = int(d * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * np.cumsum(47 + 130 * np.exp(-t / .022)) / SR) * np.exp(-t / .16) + filtre(rng.normal(0, 1, n), 5000, "high") * np.exp(-t / .004) * .12


def impact(d=4.5, f0=78, f1=29):
    """Le grand coup : chute grave, peaux, souffle."""
    n = int(d * SR); t = np.arange(n) / SR; sub = np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / .22)) / SR) * np.exp(-t / 1.15); o = stereo(np.tanh(sub * 1.6) * .95)
    for k in range(5): b = tambour(48 + 9 * k, 1.8, 1.7); j = int(rng.random() * .012 * SR); b = b[:n - j]; o[j:j + len(b)] += stereo(b, rng.uniform(-.7, .7)) * .30
    s = rng.normal(0, 1, (n, 2)); o += filtre(s, [300, 6500], "band") * np.exp(-t / .55)[:, None] * .22; return o


def braam(note="D1", d=3.2):
    n = int(d * SR); t = np.arange(n) / SR; o = np.zeros((n, 2)); f = hz(note)
    for m, g in ((1, 1.), (2, .9), (3, .35), (4, .4)):
        for k in range(5): u = k / 2 - 1; o += g * stereo(scie(f * m * 2 ** (u * 13 / 1200), n, 0, rng.random()), u * .8)
    o = np.tanh(o * .42); return (filtre(o, 260) + filtre(o, 1700) * np.exp(-t / .75)[:, None] * .55) * env(n, .03, 1.3)[:, None] * .62


def montee(d, f0=300, f1=7000, ton=None):
    n = int(d * SR); u = np.linspace(0, 1, n); b = rng.normal(0, 1, (n, 2)); F = [f0 * (f1 / f0) ** x for x in (0, .25, .5, .75, 1)]; B = [filtre(b, [f * .7, min(f * 1.5, 20000)], "band") for f in F]; o = np.zeros((n, 2))
    for i, c in enumerate(B): o += c * np.maximum(0, 1 - np.abs(u * 4 - i))[:, None]
    if ton: o += stereo(sum(scie(hz(ton) * 2 ** (u * 1. + k / 1200 * 9), n) if False else np.sin(2 * np.pi * np.cumsum(hz(ton) * 2 ** (u + k * 9 / 1200)) / SR) for k in range(-1, 2))) * .25
    return o * (u ** 2.6)[:, None] * .55


def verre(note, d=5.):
    n = int(d * SR); t = np.arange(n) / SR; f = hz(note); o = np.zeros((n, 2))
    for m, g, q in ((1, 1., 1.9), (2.756, .38, .9), (5.404, .18, .42), (8.93, .08, .2)): o += stereo(np.sin(2 * np.pi * f * m * t + rng.random()) * np.exp(-t / q) * g, rng.uniform(-.5, .5))
    return o * np.minimum(1, t / .003)[:, None] * .22


def piano(note, d=4., g=1.):
    n = int(d * SR); t = np.arange(n) / SR; f = hz(note); o = np.zeros(n)
    for k in range(1, 11): fk = f * k * np.sqrt(1 + .0004 * k * k); o += (np.sin(2 * np.pi * fk * t) + .7 * np.sin(2 * np.pi * fk * 1.0006 * t)) * np.exp(-t * (.7 + .38 * k)) / k ** 1.45 if fk < 12000 else 0
    return (o + filtre(rng.normal(0, 1, n), 900) * np.exp(-t / .012) * .35) * np.minimum(1, t / .004) * .30 * g


def basse(note, d=.23, clair=900):
    n = int(d * SR); t = np.arange(n) / SR; s = scie(hz(note), n) + scie(hz(note) * 1.006, n, 0, .4); return np.tanh((filtre(s, 220) + filtre(s, clair) * np.exp(-t / .07)) * .7) * env(n, .003, .05) * .5


def salle(d=3.4, clair=5200):
    n = int(d * SR); t = np.arange(n) / SR; r = rng.normal(0, 1, (n, 2)); r = filtre(r, clair) * .75 * np.exp(-t / (d / 6.2))[:, None] + filtre(r, 1200) * .7 * np.exp(-t / (d / 4.6))[:, None]; r[:int(.018 * SR)] = 0; return r / np.sqrt((r ** 2).sum(0))


# ---------------------------------------------------------------- la partition
def musique():
    Piste.dec = 0.
    sec, eau, grave = Piste(), Piste(), Piste()      # sec : percussions et basses ; eau : tout ce qui baigne dans la salle ; grave : jamais de salle
    ACC = {"Dm": (["D2", "A2", "D3", "F3", "A3"], ["D4", "F4", "A4"]), "Bb": (["Bb1", "F2", "Bb2", "D3", "F3"], ["D4", "F4", "Bb4"]), "F": (["F2", "C3", "F3", "A3"], ["C4", "F4", "A4"]), "C": (["C2", "G2", "C3", "E3", "G3"], ["C4", "E4", "G4"]), "Gm": (["G1", "D2", "G2", "Bb2", "D3"], ["D4", "G4", "Bb4"]), "A": (["A1", "E2", "A2", "C#3", "E3"], ["C#4", "E4", "A4"])}
    # 0-10 : le point, puis la pluie de points
    eau.pose(1.0, verre("A6")); grave.pose(4.0, stereo(np.sin(2 * np.pi * hz("D1") * np.arange(6 * SR) / SR) * np.linspace(0, 1, 6 * SR) ** 1.6) * .42)
    t, k = 4.0, 0
    while t < 9.9:
        u = (t - 4) / 6; n = int(.03 * SR); c = np.sin(2 * np.pi * rng.choice([2349, 3520, 4699, 7040]) * np.arange(n) / SR) * np.exp(-np.arange(n) / SR / .004); eau.pose(t, stereo(c, rng.uniform(-1, 1)), .05 + .11 * u * rng.random()); t += max(.5 * .5 ** (u * 5.2), .018) * (1 if u < .5 else rng.uniform(.6, 1.4))
    for i in range(24): eau.pose(7 + i * .125, coup_archet(["D3", "D4", "A3", "D4"][i % 4]), .15 + .8 * i / 24)
    eau.pose(6.0, cordes(["D3", "A3"], 4.1, 3.6, .08, 1800), .9); eau.pose(7.0, montee(3.0, ton="D4"), .55)
    # 10-28 : la ville
    grave.pose(10, impact()); eau.pose(10, braam("D1", 3.6), .8); eau.pose(10, cuivres(["D3", "A3", "D4", "F4"], 3.2), .8)
    suite = [(10, "Dm", 4), (14, "Bb", 4), (18, "F", 2), (20, "C", 2), (22, "Bb", 2), (24, "F", 2), (26, "C", 2), (28, "Dm", 2), (30, "Bb", 2), (32, "C", 2)]
    for t, a, d in suite:
        b, h = ACC[a]; fort = .75 if t < 14 else .55 if t < 18 else .75 if t < 22 else 1.15; eau.pose(t, cordes(b + h, d + .5, .25, .7, 2200 if t < 22 else 3600), fort); grave.pose(t, stereo(np.sin(2 * np.pi * hz(b[0]) * np.arange(int(d * SR)) / SR) * env(int(d * SR), .05, .3)), .30)
        if t >= 14:
            arp = [h[0], h[1], h[2], h[1], h[0], h[2], h[1], h[2]]
            for i in range(int(d * 4)): eau.pose(t + i * .25, coup_archet(arp[i % 8], .2, 1. if i % 4 == 0 else .7), .6 if t < 22 else .85)
    for i in range(16): t = 18 + i * .25; sec.pose(t, tambour([70, 92, 92, 78][i % 4], .5, .5), [.5, .16, .22, .3][i % 4])
    eau.pose(22, choeur(["D4", "F4", "Bb4"], 2.3, .8, .5), 1.); eau.pose(24, choeur(["C4", "F4", "A4", "C5"], 2.3, .4, .5), 1.15); eau.pose(26, choeur(["C4", "E4", "G4", "C5"], 2.3, .4, .5), 1.1); eau.pose(28, choeur(["D4", "F4", "A4", "D5"], 2.3, .4, .5), 1.2); eau.pose(30, choeur(["D4", "F4", "Bb4", "D5"], 2.3, .4, .5), 1.2); eau.pose(32, choeur(["C4", "E4", "G4", "D5"], 2.6, .4, .8), 1.25)
    for t, n, d in ((22, "F4", 1), (23, "D4", 1), (24, "A4", 1.5), (25.5, "C5", 1.5), (27, "D5", 1.5), (28.5, "F5", 1.5), (30, "Bb4", 1), (31, "D5", 1), (32, "G4", 1), (33, "D5", 1.2)): eau.pose(t, cuivres([n, n[:-1] + str(int(n[-1]) - 1)], d + .35, .8, .09, .3), .62)
    grave.pose(22, impact(3.2, 66, 33), .55); eau.pose(20.6, montee(1.4), .3)
    # 24-34 : quatre lieux qu'on a le temps de voir, un coup chacun ; quatre plus brefs ; puis la mosaïque sur le grand coup
    for i, t in enumerate((24, 25.5, 27, 28.5)): grave.pose(t, impact(1.9, 74 + 3 * i, 36), .6 + .06 * i); sec.pose(t, tambour(64 + 4 * i, .8, .9), .8)
    for i in range(12): sec.pose(24 + i * .5, tambour([72, 94, 84][i % 3], .5, .5), .26)
    for i in range(4): sec.pose(30 + .5 * i, stereo(tambour(66 + 6 * i, .5, .6), .5 * (-1) ** i), .8); eau.pose(30 + .5 * i, cuivres([["F4", "G4", "Bb4", "C5"][i]], .5, 1.2, .01, .15), .5)
    eau.pose(30.6, montee(1.4, 400, 9000), .5); grave.pose(32, impact(3.4, 80, 30), .95); eau.pose(32, braam("C1", 2.2), .55); eau.pose(32.6, montee(1.3, 200, 3200), .4)
    for i in range(12): sec.pose(32 + .035 * i, stereo(filtre(rng.normal(0, 1, 1400), [1800, 8000], "band") * np.exp(-np.arange(1400) / 160), rng.uniform(-.8, .8)), .10)
    Piste.dec = 6.
    # 28-42 (34-48 dans le film) : les données, du froid qui accélère ; à 36, la marée monte pendant deux mesures
    for m, a in enumerate(["D2", "D2", "Bb1", "Bb1", "G1", "G1", "A1"]):
        for i in range(16): sec.pose(28 + 2 * m + i * .125, stereo(basse(a if i % 8 not in (3, 6) else a[:-1] + str(int(a[-1]) + 1), .12, 700 + 260 * m + 90 * (i % 4))), (.75 if i % 4 == 0 else .48) * (1 + .05 * m))
        for i in range(8 if m > 5 else 4 if m < 4 else 0): sec.pose(28 + 2 * m + i * (.5 if m < 4 else .25), stereo(grosse_caisse()), .62 if m else .5)
    for t in (28, 30.2, 32, 36): grave.pose(t, impact(1.8, 90, 38), .42); eau.pose(t, stereo(tambour(110, .7)), .3)
    eau.pose(28, cordes(["D3", "A3", "E4"], 4.3, .8, .6, 1500), .55); eau.pose(32, cordes(["Bb2", "F3", "C4"], 4.3, .8, .6, 1300), .6); eau.pose(36, cordes(["G2", "D3", "Bb3", "D4"], 4.2, 1.6, .2, 1500), .9); eau.pose(36, choeur(["G3", "Bb3", "D4", "G4"], 4.2, 2.6, .2), 1.)
    houle = filtre(rng.normal(0, 1, (int(4.2 * SR), 2)), [180, 1400], "band"); u = np.linspace(0, 1, len(houle)); eau.pose(36, houle * (u ** 1.3 * (.6 + .4 * np.sin(2 * np.pi * 1.6 * u * 2 - 1.5)) * np.minimum(1, (1 - u) / .05))[:, None], .30)      # l'eau qui monte : un souffle
    for i, x in enumerate(["G3", "A3", "Bb3", "C4", "D4", "F4", "G4", "A4"]): eau.pose(36 + i * .5, cordes([x], .8, .12, .3, 2000 + 200 * i, 5, .4), .45 + .06 * i)
    eau.pose(40, cordes(["A2", "E3", "C#4", "G4", "Bb4"], 2., .3, .01, 4200), 1.)
    for i in range(16): eau.pose(40 + i * .125, coup_archet(["C#4", "E4", "G4", "Bb4"][i % 4], .12, .9 + i / 40), .75); sec.pose(40 + i * .125, tambour(84 + 3 * i, .4, .4), .10 + .035 * i)
    eau.pose(39, montee(3., 250, 9000, "A4"), .9)
    Piste.dec = 8.
    # 43,8 : le clic, seul dans le silence
    n = int(.05 * SR); c = filtre(rng.normal(0, 1, n), [1500, 7000], "band") * np.exp(-np.arange(n) / SR / .0035); sec.pose(43.8, stereo(c), .75); sec.pose(43.86, stereo(c[::-1] * 0 + c), .32)
    # 44-57 : les questions. Le motif en suspens monte d'un cran chaque fois
    motif = [(44, "Dm", ("E4", "F4"), 4), (48, "Bb", ("F4", "G4"), 3), (51, "Gm", ("G4", "A4"), 3)]
    for t, a, (x, y), d in motif:
        b, h = ACC[a]; grave.pose(t, impact(3.4), 1. if t == 44 else .72); eau.pose(t, braam({"Dm": "D1", "Bb": "Bb0", "Gm": "G0"}[a], 2.8), 1. if t == 44 else .85); eau.pose(t, cordes(b + h, d + .3, .06, .4, 3000 + 300 * (t - 44)), .9)
        eau.pose(t + .02, cuivres([x, x[:-1] + "3"], .95, 1.1, .03, .12), .95); eau.pose(t + 1., cuivres([y, y[:-1] + "3"], d - .9, 1.1, .03, .7), .95)
        for i in range(d * 8): eau.pose(t + i * .125, coup_archet([h[0], h[2], h[1], h[2]][i % 4], .1, 1. if i % 4 == 0 else .55), .62)
        for i in range(d * 4):
            if i % 4 in (0, 3) or i % 8 == 6: sec.pose(t + i * .25, stereo(tambour(58 if i % 4 == 0 else 74, .9, .9), rng.uniform(-.4, .4)), .85 if i % 4 == 0 else .55)
        for i in range(d * 2): sec.pose(t + i * .5, stereo(grosse_caisse()), .55)
    for t in (47.2, 50.3, 53.3): eau.pose(t, montee(.7 + (t < 48) * .1, 500, 8000), .4)
    eau.pose(51.6, montee(2.3, 180, 2600), .8)      # la rafale
    # 54-59 (62-67 dans le film) : la foule. Une marche régulière, un arrêt net, puis tout s'éparpille ; ni cri ni sirène
    grave.pose(54, impact(2., 70, 36), .45)
    for i in range(6): sec.pose(54 + i * .25, stereo(filtre(rng.normal(0, 1, int(.09 * SR)), [250, 1100], "band") * np.exp(-np.arange(int(.09 * SR)) / SR / .02), .4 * (-1) ** i), .30); sec.pose(54 + i * .25, stereo(basse("D2", .16, 620)), .5)
    eau.pose(54, cordes(["A3", "A2"], 1.5, .12, .05, 1700, 5, .3), .9); grave.pose(55.5, impact(3.6, 96, 28), 1.); eau.pose(55.5, braam("Eb1", 3.2), .9); eau.pose(55.5, cordes(["Eb2", "A2", "Eb3", "Bb3", "E4"], 3.4, .05, .1, 3600), 1.)
    for i in range(28): u = i / 28; eau.pose(55.5 + i * .125, coup_archet(["E4", "Bb4", "Eb4", "A4", "F4", "B4"][i % 6], .1, .7 + .5 * u), .55 + .4 * u); sec.pose(55.5 + i * .125, stereo(tambour([60, 96, 82, 104][i % 4], .6, .6), rng.uniform(-.8, .8)), .30 + .45 * u)
    eau.pose(56.8, montee(2.2, 260, 9000, "A3"), .8)
    Piste.dec = 10.
    # 57-61 : le sommet
    for t, a, (x, y) in ((57, "Dm", ("A4", "Bb4")), (59, "Bb", ("Bb4", "C5"))):
        b, h = ACC[a]; grave.pose(t, impact(3.6), 1.05); eau.pose(t, braam("D1" if a == "Dm" else "Bb0", 2.4), 1.); eau.pose(t, cordes(b + h, 2.3, .05, .3, 4600), 1.15); eau.pose(t, choeur(h + [h[0][:-1] + "5"], 2.3, .15, .3), 1.); eau.pose(t + .02, cuivres([x, x[:-1] + "3", h[0]], .95, 1.3, .03, .12), 1.05); eau.pose(t + 1, cuivres([y, y[:-1] + "3" if y[-1] == "4" else "C4", h[1]], 1.1, 1.3, .03, .2), 1.05)
        for i in range(16): eau.pose(t + i * .125, coup_archet([h[0], h[2], h[1], h[2]][i % 4], .1), .75); sec.pose(t + i * .125, stereo(tambour([56, 88, 76, 88][i % 4], .8, .8), .5 * (-1) ** i), [.95, .25, .5, .3][i % 4])
        for i in range(4): sec.pose(t + i * .5, stereo(grosse_caisse()), .65)
    # 61-66 : le feu, retenu
    grave.pose(61, impact(4.5, 80, 27), .8); eau.pose(61, cordes(["D2", "A2", "D3", "E3"], 5.3, 1.1, 1., 750), 1.); grave.pose(61, stereo(np.sin(2 * np.pi * hz("D1") * np.arange(int(5 * SR)) / SR) * env(int(5 * SR), 1.2, .6)), .30)
    for t, x in ((61.2, "A4"), (63.5, "F4"), (65.2, "E4")): eau.pose(t, stereo(piano(x)), .8)
    # 66-73 : la ville tourne encore, l'horloge avance, et tout se resserre jusqu'à midi
    tic = lambda f: stereo(filtre(rng.normal(0, 1, 2400), [f, f * 2.2], "band") * np.exp(-np.arange(2400) / 210), .25)
    for i in range(14): sec.pose(66 + i * .5, tic(2600 if i % 2 else 1900), .34 + .02 * i)
    for i in range(56): u = i / 56; eau.pose(66 + i * .125, coup_archet((["D4", "F4", "A4", "F4"] if i < 32 else ["C#4", "E4", "A4", "E4"])[i % 4], .11, .6 + .5 * u), .30 + .65 * u)
    for i in range(14): sec.pose(66 + i * .5, stereo(basse("D2" if i < 8 else "A1", .3, 420 + 45 * i)), .40 + .03 * i)
    for i in range(6): sec.pose(70 + i * .5, stereo(grosse_caisse()), .35 + .05 * i)
    eau.pose(66, cordes(["D3", "A3", "E4"], 4.2, 1.6, .4, 1100), .65); eau.pose(70, cordes(["A2", "E3", "C#4", "G4"], 3., .6, .01, 3200), .95); eau.pose(70.2, montee(2.8, 260, 9000, "A4"), .85)
    for i in range(12): sec.pose(71.5 + i * .125, tambour(76 + 4 * i, .4, .5), .12 + .05 * i)
    # 73-80 : midi. Un coup, puis presque rien : un souffle grave et trois notes
    grave.pose(73, impact(6.5, 92, 26), 1.25); eau.pose(73, braam("D1", 2.2), .9)
    grave.pose(74.5, stereo(np.sin(2 * np.pi * hz("D1") * np.arange(int(5.4 * SR)) / SR) * env(int(5.4 * SR), 1.5, 1.6)), .16)
    for t, x in ((74.6, "D5"), (77.4, "A4"), (79.0, "E4")): eau.pose(t, stereo(piano(x, 4., .8)), .5)
    eau.pose(75.0, verre("A6"), .35)
    # 80-88 : la réponse, en majeur
    eau.pose(80, cordes(["G2", "D3", "G3", "B3", "E4"], 3.2, .8, .5, 1900), .8); eau.pose(83, cordes(["D2", "A2", "D3", "F#3", "A3", "D4"], 7., .12, 4.6, 2300), .85); eau.pose(83, choeur(["D4", "F#4", "A4"], 6.4, .3, 4.), .6); eau.pose(87., stereo(piano("F#4", 4)), .3); eau.pose(81, stereo(piano("E4", 4)), .6); eau.pose(82, stereo(piano("F#4", 4)), .7); eau.pose(83, stereo(piano("D4", 5)), .8); eau.pose(84.5, stereo(piano("A4", 4)), .35); eau.pose(85.5, stereo(piano("D5", 3)), .28)
    eau.pose(83, verre("A6")); eau.pose(83.02, verre("D7"), .5); grave.pose(83, impact(3.2, 55, 36), .5)
    s = eau.x[:, :]; r = salle(); mouille = np.stack([fftconvolve(s[:, c], r[:, c])[:len(s)] for c in (0, 1)], 1); m = sec.x + .85 * grave.x + .62 * s + .46 * mouille + .10 * np.stack([fftconvolve(sec.x[:, c], r[:, c])[:len(s)] for c in (0, 1)], 1); m = m[:N]
    t = np.arange(N) / SR; coupe = np.ones(N); a, b = int(48 * SR), int(51.78 * SR); coupe[a - int(.02 * SR):a] = np.linspace(1, 0, int(.02 * SR)); coupe[a:b] = 0; coupe[int(98.2 * SR):] *= np.linspace(1, 0, N - int(98.2 * SR)) ** 1.3
    return filtre(m, 26, "high") * coupe[:, None]


def les_voix(dossier):
    """Chaque prise : silences coupés, grave un peu plus présent, dynamique tenue, une petite pièce autour. Nue de 48 à 52 s."""
    v = np.zeros((N + SR * 2, 2)); fins = {}
    for k, t in VOIX.items():
        p = os.path.join(dossier, k + ".wav")
        if not os.path.exists(p): continue
        sr, x = wavfile.read(p); x = x.astype(float) / (32768 if x.dtype == np.int16 else 2147483648 if x.dtype == np.int32 else 1); x = x if x.ndim == 1 else x.mean(1); g = np.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g)
        e = np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, "same")); la = np.flatnonzero(e > .03 * e.max()); x = x[max(0, la[0] - 960):la[-1] + 5000]; x[:480] *= np.linspace(0, 1, 480); x[-3000:] *= np.linspace(1, 0, 3000)
        x = filtre(x, 65, "high"); x = x + CORPS * filtre(x, [90, 210], "band") + .35 * filtre(x, 3200, "high"); e = np.sqrt(np.convolve(x ** 2, np.ones(2400) / 2400, "same")) + 1e-4; x = x * (e / np.percentile(e, 85)) ** -.45; x /= np.sqrt((x[e > .2 * e.max()] ** 2).mean()); x = np.tanh(x * .42) * .36
        i = int(t * SR); s = stereo(x) / 1.2 * 1.41; j = min(len(v), i + len(s)); v[i:j] += s[:j - i]; fins[k] = round(t + len(x) / SR, 2)
    r = salle(1.1, 4200); w = np.stack([fftconvolve(v[:, c], r[:, c])[:len(v)] for c in (0, 1)], 1); return (v + .07 * w)[:N], fins


def mixe(m, dossier, sortie):
    """Pose la voix sur la musique, règle les niveaux, écrit le son et les sous-titres."""
    m = np.tanh(m / np.percentile(np.abs(m), 99.7) * .95) * .72; v, fins = les_voix(dossier); L = list(VOIX)
    for a, b in zip(L, L[1:]):
        if a in fins and fins[a] > VOIX[b] - .12: print("attention : la phrase", a, "finit à", fins[a], "et", b, "commence à", VOIX[b])
    e = np.sqrt(fftconvolve((v ** 2).mean(1), np.hanning(9600) / np.hanning(9600).sum(), "same").clip(0)); e = np.maximum(e, np.concatenate([e[int(.16 * SR):], np.zeros(int(.16 * SR))]))      # la musique s'efface juste avant la phrase, surtout là où se tient la voix
    milieu = sosfiltfilt(butter(2, [300, 3800], "band", fs=SR, output="sos"), m, axis=0); reste, milieu = (m - milieu) * (1 / (1 + 12 * e))[:, None], milieu * (1 / (1 + 38 * e))[:, None]
    vm, force = sosfiltfilt(butter(2, [300, 3800], "band", fs=SR, output="sos"), 1.12 * v, axis=0), lambda x: np.sqrt((x ** 2).mean()) + 1e-9; plus = np.ones(N)
    for k, b in fins.items():      # chaque phrase domine la musique d'au moins 9 dB, là où l'oreille comprend les mots
        i, j, r = int(VOIX[k] * SR), int(b * SR), int(.14 * SR); g = min(1, force(vm[i:j]) / force(milieu[i:j]) / 2.82); c = np.ones(N); c[i:j] = g; c[i - r:i] = np.linspace(1, g, r); c[j:j + r * 2] = np.linspace(g, 1, r * 2); plus = np.minimum(plus, c)
    mix = reste * np.sqrt(plus)[:, None] + milieu * plus[:, None] + 1.12 * v; mix /= max(1, np.abs(mix).max() / .97)
    for f, x in ((sortie, mix), (sortie.replace(".wav", "_musique.wav"), m)): wavfile.write(f, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))
    h = lambda t: f"00:{int(t) // 60:02d}:{t % 60:06.3f}".replace(".", ",")
    with open(sortie.replace(".wav", ".srt"), "w", encoding="utf8") as f:
        for i, k in enumerate(k for k in L if k in fins): f.write(f"{i + 1}\n{h(VOIX[k])} --> {h(max(fins[k] - .1, VOIX[k] + 1.4))}\n{TEXTES[k]}\n\n")
    print("fins de phrase :", fins); print("niveau par seconde :", " ".join(str(int(20 * np.log10(np.sqrt((mix[i * SR:(i + 1) * SR] ** 2).mean()) + 1e-6))) for i in range(int(D))))


if __name__ == "__main__": mixe(musique(), *sys.argv[1:3])
