"""La bande-son du deuxième film, « du platane à la métropole » (film_arbre.py), version sobre du 31 décembre 2026 : un fond discret, sans air à retenir. Un piano posé (quatre noires par mesure), une nappe de cordes, une contrebasse, et par endroits un pouls de cordes pincées.
Tout est composé et calculé ici, graine fixe : aucun échantillon extérieur, aucun air existant. (La première version, à cuivres et à platines, n'a pas plu : elle est gardée dans data/jumeau/atelier/film2/film_arbre_son_v1.py. Un thème chantant a été écarté aussi : le sujet est sérieux.)

  G="python3 -I data/jumeau/atelier/garde.py seul"
  $G .venv/bin/python -I cartes/jumeau/film_arbre_son.py [sortie.wav]      par défaut data/jumeau/atelier/film2/son_final.wav ; environ une minute
  … --ecoute       ajoute la transcription du mélange fini (Parakeet, déjà sur le Mac)
  … --pistes       écrit aussi la musique, la voix et les bruitages seuls, à côté (<sortie>_musique.wav…)

Écrit aussi, à côté de la sortie : <sortie>.srt (sous-titres), accents.json (les moments sur lesquels l'image se cale) et <sortie>_mesures.json.
Le minutage vient de film_arbre.py ; la PARTITION est écrite mesure par mesure (44 mesures de 2,4 s, en ré majeur, 100 à la noire). Si un plan se déplace, le programme s'arrête et dit lequel.
La forme : l'arbre, deux notes par mesure (0 à 2) ; la ville autour, le piano s'installe (3, 4) ; le fond complet, du titre aux couches (5 à 21) ; les îlots de chaleur, sans le pouls (22 à 24) ; « on peut tout essayer », presque rien (25, 26) ;
la crue, plus grave, avec un battement sourd (27 à 30) ; le bouchon vaseux, dépouillé (31 à 35) ; l'immeuble (36 à 38) ; le platane, deux notes (39) ; la fin (40 à 43).
Règle du film : la musique ne s'arrête jamais net : elle s'allège. Elle reste loin derrière la voix.
"""
import importlib.util, json, os, subprocess, sys
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d
from scipy.signal import butter, fftconvolve, lfilter, resample_poly, sosfilt, sosfiltfilt
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(os.path.dirname(ICI)); VOIX = os.path.join(ICI, "film_arbre_voix"); ATELIER = os.path.join(RACINE, "data", "jumeau", "atelier", "film2")


def module(n, f=None): s = importlib.util.spec_from_file_location(n, f or os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


F = module("film_arbre"); SR, BPM = 48000, 100.; PAS = 60 / BPM / 4; MES = 16 * PAS; D = F.D; N = int(round(SR * D)); SWING = 0.; R = np.random.default_rng(20261230)      # un pas = une double croche = 0,15 s
QUEUE = 2 * SR; T = F.DEBUT; assert abs(F.MESURE - MES) < 1e-9 and F.IPS == 25
# la partition compte sur ces places ; (plan, mesure, pas)
# la partition compte sur ces places ; (plan, mesure, pas)
CADRE = [("arbre", 0, 0), ("copie", 3, 0), ("titre", 5, 0), ("laser", 6, 0), ("donnees", 8, 0), ("tram", 10, 0), ("histoire", 11, 0), ("graslin", 15, 0), ("cigale", 16, 0), ("pommeraye", 16, 8), ("communes", 17, 0), ("carte", 18, 0), ("plonge", 18, 4), ("epoque", 19, 0), ("chauffage", 20, 0), ("ppri", 21, 0),
         ("ilots", 22, 0), ("essayer", 25, 0), ("crue", 27, 0), ("bouchon", 31, 0), ("immeuble", 36, 0), ("platane", 39, 0), ("fin", 40, 0), ("jouer", 42, 0)]; NM = round(D / MES)
assert [c[0] for c in CADRE] == list(F.PLAN) and NM == 44, "les plans ont changé : revoir la partition"
for _n, _m, _p in CADRE: assert abs(T[_n] - _m * MES - _p * PAS) < 1e-6, f"« {_n} » a bougé ({T[_n]} s) : revoir la partition"


# ---------------------------------------------------------------- la voix : où tombe chaque phrase
GROUPES = F.GROUPES      # par phrase, les groupes de mots [début, fin, instant à poser] ; seuls les silences entre groupes bougent
POSE = {}


def place(n):
    """Instant du film où tombe l'accent de chaque groupe : celui du conducteur s'il est donné, sinon la double croche la plus proche, sans jamais serrer deux groupes ni sortir de la séquence."""
    G = GROUPES[n]; a, z = F.SEQ[n]; P = POSE.get(n) or F.APPUIS.get(n)
    if P: assert len(P) == len(G), n; return [float(p) for p in P]
    P, fin = [], a + .02
    for i, (d, f, x) in enumerate(G):
        t = F.VOIX[n] + x; trou = d - G[i - 1][1] if i else 0; bas = fin + (min(.14, trou) if i else 0); C = [q * PAS + (SWING * PAS if q % 2 else 0) for q in range(int(t / PAS) - 2, int(t / PAS) + 4)]; C = [c for c in C if c - x + d >= bas and c - x + f <= z] or [max(t, bas + x - d)]; P.append(min(C, key=lambda c: abs(c - t))); fin = P[-1] - x + f
    return P


PLACES = {n: place(n) for n in F.VOIX}; PHRASES = {n: (PLACES[n][0] + G[0][0] - G[0][2], PLACES[n][-1] + G[-1][1] - G[-1][2]) for n, G in GROUPES.items()}
PRISES = [(a, z) for a, z, _, _ in F.prises_de_parole()]      # la musique ne recule que pendant une prise de parole, pas pendant les silences d'une phrase dite en plusieurs fois
MOTS = [(P[i] + g[0] - g[2], P[i] + g[1] - g[2]) for n, G in GROUPES.items() for P in [PLACES[n]] for i, g in enumerate(G)]      # quand la voix parle vraiment
parle = lambda a, z: any(a < f - .04 and z > d + .04 for d, f in MOTS)
TROUS = [(n, PLACES[n][i] + G[i][1] - G[i][2], PLACES[n][i + 1] + G[i + 1][0] - G[i + 1][2]) for n, G in GROUPES.items() for i in range(len(G) - 1)]


# ---------------------------------------------------------------- les outils
hz = lambda m: 440. * 2 ** ((m - 69) / 12)
tt = lambda n: np.arange(n) / SR
db = lambda x: 10 ** (x / 20)
def fil(x, bas=None, haut=None, o=2, ax=0):
    """garde ce qui est entre bas et haut (Hz)"""
    if bas: x = sosfilt(butter(o, bas, "high", fs=SR, output="sos"), x, axis=ax)
    if haut: x = sosfilt(butter(o, haut, "low", fs=SR, output="sos"), x, axis=ax)
    return x
def cloche(x, f, g, q=1.):
    """bosse ou creux de g dB autour de f"""
    A = 10 ** (g / 40); w = 2 * np.pi * f / SR; a = np.sin(w) / 2 / q
    b0 = np.array([1 + a * A, -2 * np.cos(w), 1 - a * A]); a0 = np.array([1 + a / A, -2 * np.cos(w), 1 - a / A]); return lfilter(b0 / a0[0], a0 / a0[0], x, axis=0)
sature = lambda x, g: np.tanh(g * x) / np.tanh(g)
def chaud(x, g):
    """saturation douce, calculée quatre fois plus finement pour ne pas créer de sifflements"""
    y = np.empty_like(x); b, m = 2 * SR, 256      # par morceaux de 2 s qui se recouvrent, pour rester léger en mémoire
    for i in range(0, len(x), b):
        a = max(0, i - m); z = resample_poly(x[a:i + b + m], 4, 1, axis=0); z = np.tanh(g * z + .12 * g) - np.tanh(.12 * g); z = resample_poly(z, 1, 4, axis=0); n = min(b, len(x) - i); y[i:i + n] = z[i - a:i - a + n]
    return fil(y / np.tanh(g), 18)
def bord(x, a=.001, z=.004):
    a, z = max(2, int(a * SR)), max(2, int(z * SR)); x = x.copy(); x[:a] *= np.linspace(0, 1, a); x[-z:] *= np.linspace(1, 0, z); return x
def quand(m, p): return m * MES + p * PAS + (SWING * PAS if p == int(p) and int(p) % 2 else 0)
class Piste:
    def __init__(s): s.x = np.zeros((N + QUEUE, 2), np.float32)
    def pose(s, x, t, g=1., pan=0.):
        if x.ndim == 1: a = (pan + 1) * np.pi / 4; x = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.414 ** .5
        i = int(round(t * SR)); x = x[max(0, -i):]; i = max(0, i); j = min(len(s.x), i + len(x)); s.x[i:j] += (g * x[:j - i]).astype(np.float32)
def salle(duree, clair, pre=.004, graine=1, n0=9):
    """réponse d'une pièce : quelques échos proches puis une queue diffuse dont les aigus meurent plus vite"""
    r = np.random.default_rng(graine); n = int(duree * 1.3 * SR); t = tt(n); y = np.zeros((n, 2))
    for lo, hi, k in ((120, 500, 1.), (500, 2500, .85), (2500, clair, .5)): y += fil(r.standard_normal((n, 2)), lo, hi) * np.exp(-6.9 * t / (duree * k))[:, None]
    y *= np.minimum(1, t / .006)[:, None] * .5
    for i in range(n0): y[int((.003 + .028 * r.random()) * SR), r.integers(2)] += r.choice([-1, 1]) * (3.2 - .2 * i)
    y = np.vstack([np.zeros((int(pre * SR), 2)), y]); return y / np.sqrt((y ** 2).sum() / 2)
def avec(x, ir, g): return x + g * fftconvolve(x, ir, axes=0)[:len(x)]


# batterie : chaque coup est recalculé, aucun n'est identique au précédent
def humain(e=.0022): return float(np.clip(R.normal(0, e), -2 * e, 2 * e))
def compresse(x, seuil, taux, att, rel, cle=None):
    """gain en dB calculé toutes les 2 ms"""
    k = np.abs(x if cle is None else cle).max(1); b = SR // 500; n = -(-len(k) // b); e = np.sqrt((np.pad(k, (0, n * b - len(k))).reshape(n, b) ** 2).mean(1)); e = 20 * np.log10(e + 1e-6); g = np.zeros(n); c = 0.; ca, cr = np.exp(-.002 / att), np.exp(-.002 / rel)
    for i in range(n): v = -max(0, e[i] - seuil) * (1 - 1 / taux); z = ca if v < c else cr; c = z * c + (1 - z) * v; g[i] = c
    return db(np.interp(np.arange(len(k)), np.arange(n) * b + b / 2, g))


# ---------------------------------------------------------------- les instruments : tous additifs, donc justes, et doux
def partiels(f, n, L_, amp, tenue, inh=0., desac=0.):
    """Somme de partiels : amp(k) leur force, tenue(k) leur durée de vie en secondes ; desac : deux cordes un peu désaccordées (en cents)."""
    q = tt(n); y = np.zeros(n)
    for k in range(1, L_ + 1):
        fk = f * k * np.sqrt(1 + inh * k * k)
        if fk > 9500: break
        e = amp(k) * np.exp(-q / tenue(k)); p = R.uniform(0, 6.283)
        y += e * np.sin(2 * np.pi * fk * q + p) if not desac else .5 * e * (np.sin(2 * np.pi * fk * 2 ** (desac / 1200) * q + p) + np.sin(2 * np.pi * fk * 2 ** (-desac / 1200) * q + p + .7))
    return y
def piano(m, d, v=.7):
    """Piano feutré : marteau doux, aigus qui s'éteignent vite, deux cordes par note."""
    f = hz(m); t0 = float(np.clip(2.6 * (220 / f) ** .55, .5, 4.5)); n = int((d + .35) * SR); y = partiels(f, n, 14, lambda k: k ** -1.25 * np.exp(-(k - 1) / (2.2 + 5 * v)), lambda k: t0 / (1 + .32 * (k - 1)), 3.5e-4, .9)
    q = tt(n); y *= .35 + .65 * np.exp(-q / (t0 * .22)); c = int(.012 * SR); y[:c] += .05 * v * fil(R.standard_normal(c), 200, 2200) * np.hanning(2 * c)[c:]      # deux vitesses d'extinction ; le feutre du marteau
    r = int(.30 * SR); y[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2; return bord(fil(y, None, 2600 + 3800 * v, 1) * v, .004, .01)
def pincee(m, v=.5):
    """Corde pincée (pizzicato) : ronde, courte."""
    f = hz(m); n = int(.55 * SR); y = partiels(f, n, 9, lambda k: k ** -1.5, lambda k: .26 / k ** .7); return bord(fil(y, 120, 3200, 1) * v, .003, .06)
def contrebasse(m, d, v=.7):
    f = hz(m); n = int((d + .25) * SR); y = partiels(f, n, 6, lambda k: (1., .55, .22, .1, .05, .03)[k - 1], lambda k: 1.3 / k ** .8); r = int(.2 * SR); y[-r:] *= np.linspace(1, 0, r); return bord(fil(y, 32, 900, 1) * v, .008, .02)
def nappe(notes, d, v=.4, monte=.7, tombe=1.0):
    """Nappe de cordes : par note, trois voix un peu désaccordées, attaque lente ; rend la stéréo."""
    n = int((d + tombe) * SR); q = tt(n); y = np.zeros((n, 2))
    for i, m in enumerate(notes):
        for c, pan in ((-6., -.6), (0., 0.), (7., .6)):
            f = hz(m) * 2 ** (c / 1200); s = np.zeros(n); vib = 1 + .0025 * np.sin(2 * np.pi * (4.6 + .4 * i) * q + R.uniform(0, 6))
            ph = 2 * np.pi * f * np.cumsum(vib) / SR
            for k in range(1, 11):
                if f * k > 4200: break
                s += np.sin(k * ph + R.uniform(0, 6)) / k ** 1.6
            a = (pan + 1) * np.pi / 4; y += np.stack([s * np.cos(a), s * np.sin(a)], 1)
    e = np.minimum(1, q / monte) ** 1.5 * np.clip((n / SR - q) / tombe, 0, 1) ** 1.5; return fil(y * e[:, None] * v / (3 * len(notes)) ** .5, 140, 2400, 1)
def pied(v=.5):
    """Grosse caisse feutrée : un battement, pas un coup."""
    n = int(.3 * SR); q = tt(n); f = 46 + 50 * np.exp(-q / .03); return bord(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-q / .11) * v, .004, .03)


# ---------------------------------------------------------------- la partition : un fond, pas un air
# Demande du 31 décembre 2026 : « un sujet sérieux », « une présentation simple et professionnelle ». Donc ni thème chantant, ni jeu de timbres, ni percussion : un piano posé, une nappe de cordes, une contrebasse, et par endroits un pouls de cordes pincées.
PNO, PIZ, NAP, BAS, PER, EFF = (Piste() for _ in range(6))
# les accords : (basse, [quatre notes du milieu])
ACC = {"D": (38, [57, 62, 66, 69]), "Bm": (35, [54, 59, 62, 66]), "G": (31, [55, 59, 62, 67]), "A": (33, [57, 61, 64, 69]), "As": (33, [57, 62, 64, 69]), "Em": (40, [52, 59, 64, 67])}
SUITE = ["D", "Bm", "G", "A", "As",   "D", "Bm", "G", "A",   "D", "Bm", "G",   "Em", "Bm", "G",   "A",   "Bm", "G", "A",   "D", "Bm", "G",   "Em", "G", "A",   "Bm", "A",   "Bm", "G", "Em", "A",   "G", "D", "Em", "Bm", "A",   "D", "Bm", "Em",   "G",   "D", "Bm", "G", "A"]; assert len(SUITE) == NM
NOIRES = ([(0, 0), (4, 2), (8, 1), (12, 2)], [(0, 1), (4, 2), (8, 3), (12, 2)])      # le piano : quatre noires par mesure, (pas, rang de la note dans l'accord) ; une mesure sur deux monte un peu plus haut
#        piano (0 rien ; sinon sa force), nappe, basse, pouls de cordes pincées, genre (0 plein, 1 deux notes seulement, 2 grave : la crue, 3 dépouillé : deux blanches)
FORME = {m: (.8, .5, 0, 0, 1) for m in range(0, 3)}
FORME.update({3: (.7, .7, .8, 0, 0), 4: (.8, .85, .9, 0, 0)}); FORME.update({m: (1, 1, 1, 1, 0) for m in range(5, 22)}); FORME.update({m: (.85, 1, 1, 0, 0) for m in range(22, 25)})
FORME.update({25: (.7, .8, 0, 0, 1), 26: (.7, .8, 0, 0, 1)}); FORME.update({m: (.9, 1, 1, 1, 2) for m in range(27, 31)}); FORME.update({m: (.75, .8, .9, 0, 3) for m in range(31, 36)})
FORME.update({36: (1, 1, 1, 1, 0), 37: (.9, 1, 1, 0, 0), 38: (.9, 1, 1, 0, 0), 39: (.8, .5, 0, 0, 1)}); FORME.update({m: (1, 1, 1, 1, 0) for m in range(40, 43)}); FORME[43] = (1, 1, 1, 0, 3)
DERNIER = (NM - 1) * MES + 8 * PAS      # le dernier accord


for m in range(NM):
    bas_, mil = ACC[SUITE[m]]; pn, nap, bas, pls, genre = FORME[m]; fin = m == NM - 1
    N_ = [(0, 2), (8, 3)] if genre == 1 else [(0, 1), (8, 2)] if genre == 3 else NOIRES[m % 2]
    for p, r in N_ if not fin else [(0, 1), (4, 2)]:
        d = 7.5 if genre in (1, 3) else 3.6; v = pn * (.50 if p == 0 else .40 if p == 8 else .34) * R.uniform(.93, 1.05); PNO.pose(piano(mil[r] - (12 if genre == 2 and p == 0 else 0), d * PAS, v), quand(m, p) + humain(.004), .9, -.2 + .12 * r)
    if nap: NAP.pose(nappe([bas_ + 24, mil[1], mil[2], mil[3]], MES * (.5 if fin else 1.), .5 * nap, .9 if m in (0, 3, 25, 31, 39) else .5), quand(m, 0) - .12)
    if bas:
        if genre == 2: [BAS.pose(contrebasse(bas_ + (0 if p == 0 else 7), 7 * PAS, bas * (.7 if p == 0 else .55)), quand(m, p) + humain()) for p in (0, 8)]      # la crue : deux appuis graves par mesure
        else: BAS.pose(contrebasse(bas_, (7 if fin else 14) * PAS, bas * .64), quand(m, 0) + humain())
    if genre == 2: [PER.pose(pied(v), quand(m, p)) for p, v in ((0, .42), (8, .34))]      # un battement sourd, à peine : le seul du film
    if pls:
        for p in range(0, 16, 2): PIZ.pose(pincee(mil[0] if p % 4 == 0 else mil[1], .26 if p % 8 == 0 else .2 if p % 4 == 0 else .15), quand(m, p) + humain(.003), 1., .3)
# le dernier accord : ré majeur, égrené, et on le laisse sonner
for i, n in enumerate((38, 50, 57, 62, 66, 69)): PNO.pose(piano(n, 3.2, .52), DERNIER + .03 * i, 1., -.3 + .12 * i)
BAS.pose(contrebasse(38, 2.6, .66), DERNIER)
SOBRES = set(F.SOBRES)

# ---------------------------------------------------------------- les bruitages : ils suivent les passages du conducteur, bas, et rien sur l'incendie ni la foule
BRU = Piste()
def souffle(t, d=.45, f=(700, 3200), de=0., vers=0., g=.5):
    """un passage d'air dont le plus fort tombe sur t ; de et vers : d'où il part et où il va (-1 à gauche, 1 à droite)"""
    n = int(2 * d * SR); u = np.linspace(-1, 1, n); e = np.where(u < 0, np.clip(1 + u, 0, 1) ** 2.2, np.clip(1 - u, 0, 1) ** 3); y = np.zeros(n); b = R.standard_normal(n); C = np.geomspace(f[0], f[1], 6)
    for i, c in enumerate(C): y += fil(b, c / 1.35, c * 1.35) * np.exp(-((u + .5 - i / 5) / .45) ** 2)
    a = (de + (vers - de) * (u + 1) / 2 + 1) * np.pi / 4; BRU.pose(np.stack([y * np.cos(a), y * np.sin(a)], 1) * e[:, None], t - d, g)
def laser(t, d=.7, g=.16):
    """la ville passe en points : une pluie de grains très fins"""
    n = int(d * SR); y = np.zeros((n + SR // 5, 2))
    for i in range(70): u = R.random() ** .8; j = int(u * n); k = int(R.uniform(.012, .04) * SR); q = tt(k); a = R.uniform(0, np.pi / 2); s = np.sin(2 * np.pi * (2400 + 4200 * u * R.uniform(.7, 1.2)) * q) * np.exp(-q / .007) * R.uniform(.3, 1); y[j:j + k] += np.stack([s * np.cos(a), s * np.sin(a)], 1)
    BRU.pose(y, t, g)
def clic(t, g=1.1):
    for dt, f, v in ((0, 2300, 1.), (.075, 1700, .55)): n = int(.03 * SR); q = tt(n); BRU.pose(bord((np.sin(2 * np.pi * f * q) * np.exp(-q / .0025) + .5 * fil(R.standard_normal(n), 1500, 8000) * np.exp(-q / .0015)) * v, .0003, .005), t + dt, g)
def verre(t, f, tenue, g=.3, pan=0.):
    n = int(tenue * 3 * SR); q = tt(n); BRU.pose(bord(sum(a * np.sin(2 * np.pi * f * k * q + R.uniform(0, 6)) * np.exp(-q * k ** .7 / tenue) for k, a in ((1, 1.), (2.32, .45), (4.25, .22), (6.63, .08))), .001, .05), t, g, pan)
def bois(t, m, g=.4, pan=0.): n = int(.35 * SR); q = tt(n); BRU.pose(bord(np.sin(2 * np.pi * hz(m) * q) * np.exp(-q / .07) + .3 * np.sin(2 * np.pi * hz(m) * 4 * q) * np.exp(-q / .015), .0008, .05), t, g, pan)
def clapot(a, z, g=.05):
    n = int((z - a) * SR); q = tt(n); y = fil(R.standard_normal((n, 2)), 250, 1500); v = .55 + .45 * np.sin(2 * np.pi * .42 * q + np.sin(2 * np.pi * .17 * q))[:, None] * [[1., .8]]; e = np.clip(np.minimum(q / .8, (n / SR - q) / .8), 0, 1)[:, None]; BRU.pose(y * v * e, a, g)


for n, (e, q) in F.ENTREES.items():
    t = T[n]
    if n in SOBRES: continue
    if e == "file": s = q.get("sens", "g"); w = .8; souffle(t, .32, (600, 3600), w if s == "g" else -w, -w if s == "g" else w, .3)
    elif e == "plonge": souffle(t, .42, (300, 2600), 0, 0, .32)
    elif e == "balaye": souffle(t, .6, (400, 2200), -.5, .5, .22)
    elif e == "trait": souffle(t, .28, (1500, 5200), -.6, .6, .18)
    elif e == "fondu": souffle(t, .7, (350, 1500), 0, 0, .12)
clic(T["arbre"] + F.CLIC, .8); laser(T["laser"] - .1, g=.11); laser(T["donnees"] - .2, g=.11); souffle(T["copie"] + 2.6, 1.1, (250, 1400), -.3, .3, .14)      # le clic sur l'arbre, les deux passages du laser, et l'air du grand recul
clapot(T["essayer"] + .2, F.FIN["essayer"], .04); clapot(T["crue"] + .5, F.FIN["crue"], .04); clapot(T["bouchon"] + .3, F.FIN["bouchon"] - .2, .03)

# ---------------------------------------------------------------- la musique : chaque famille dans sa pièce, puis l'ensemble

def vide(p): x = p.x; p.x = None; return x


def recule(x, mil, cot, g=0., aigu=0.):
    if aigu: x = x + masque * (db(aigu) - 1) * fil(x, 4500, o=1)      # les cymbales laissent passer les s et les ch
    m, s = x.mean(1, keepdims=True), (x[:, :1] - x[:, 1:]) / 2; m2, s2 = cloche(m, 1700, mil, .55) * db(g), cloche(s, 1700, cot, .55) * db(g); m, s = m + masque * (m2 - m), s + masque * (s2 - s); return np.hstack([m + s, m - s])


masque = np.zeros(N + QUEUE)
for a, z in PRISES: masque[int((a - .12) * SR):int((z + .05) * SR)] = 1
masque = np.clip(sosfiltfilt(butter(1, 6, fs=SR, output="sos"), masque), 0, 1)[:, None]

RELIEF = [(0, 4.), (3, 2.), (5, 0.), (22, 1.), (25, 3.5), (27, 0.), (31, 2.5), (36, 0.), (39, 4.), (40, .5), (44, .5)]      # niveau de chaque passage, en dB, à partir de la mesure indiquée
NIV = {"piano": 0., "nappe": 0., "pincees": 0., "basse": 0., "percussion": 0., "bruitages": 0.}; NIV.update(json.loads(os.environ.get("NIV_A", "{}")))
MUSIQUE_LUFS = -19.5      # la force de la musique seule, avant que la voix ne la fasse reculer


def musique():
    S1, S2 = salle(1.5, 6500, .018, graine=6), salle(.5, 7500, graine=4)
    pno = avec(cloche(fil(vide(PNO), 70), 320, -1.5, .8), S1, .22) * db(NIV["piano"]); piz = avec(vide(PIZ), S1, .22) * db(NIV["pincees"]); nap = avec(vide(NAP), S1, .3) * db(NIV["nappe"])
    b = vide(BAS)[:, :1]; b = b * compresse(b, -18, 2.5, .012, .15)[:, None]; g = fil(np.tanh(6 * fil(b, 60, 700)), 220, 800, 2) * .25; b = np.repeat(b + g, 2, 1) * db(NIV["basse"])      # un peu de grain : la basse s'entend aussi sur un téléphone
    per = avec(vide(PER), S2, .12) * db(NIV["percussion"])
    P = {"melodie": (recule(pno, -3, -1) * .5 + recule(piz, -3, 0) * .34 + recule(nap, -4, -1) * .42).astype(np.float32), "basse": (b * .5).astype(np.float32), "batterie": (recule(per, -1, 0, aigu=-3.) * .42).astype(np.float32),
         "effets": (vide(EFF) * .3).astype(np.float32), "bruitages": (avec(vide(BRU), salle(.4, 7000, graine=10), .1) * .3 * db(NIV["bruitages"])).astype(np.float32)}; del pno, piz, nap, b, per
    arr = np.zeros(N + QUEUE)
    for m, v in RELIEF: arr[int(m * MES * SR):] = db(v)
    arr = np.convolve(arr, np.ones(SR // 2) / (SR // 2), "same"); arr[-SR:] = arr[-SR - 1]; P = {k: (x * arr[:, None].astype(np.float32))[:N] for k, x in P.items()}
    s = sum(x for k, x in P.items() if k != "bruitages").astype(float); g = db(MUSIQUE_LUFS - lufs(s)); k = compresse(s * g, -16, 1.6, .03, .25, fil(s * g, 90)); _, l = plafonne(s * g * k[:, None], db(-1.5)); g = (g * k * l)[:, None].astype(np.float32); return {n: x * g for n, x in P.items()}


# ---------------------------------------------------------------- le mélange
RECUL = {"batterie": -3., "basse": -2., "melodie": -5., "effets": -3., "bruitages": -4.}      # de combien chaque piste recule quand la voix parle (dB)
en_db = lambda x: 20 * np.log10(np.maximum(x, 1e-9)); NUES = ("essayer", "platane", "jouer")      # phrases à nu : une vraie salle autour
def pondere(x):      # filtre K de la norme BS.1770, à 48 kHz
    x = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0); return lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], x, axis=0)
def lufs(x):
    y = pondere(x if x.ndim > 1 else np.stack([x, x], 1)); w, h = int(.4 * SR), int(.1 * SR); y = np.pad(y, ((0, max(0, w + h - len(y))), (0, 0))); c = np.r_[0, np.cumsum((y ** 2).sum(1))]; e = np.array([(c[i + w] - c[i]) / w for i in range(0, len(y) - w, h)]) + 1e-12; L_ = -.691 + 10 * np.log10(e); m = e[L_ > -70]
    if not len(m): return -99.
    s = -.691 + 10 * np.log10(m.mean()) - 10; return float(-.691 + 10 * np.log10(m[-.691 + 10 * np.log10(m) > s].mean()))
def plafonne(x, haut):
    L_ = int(.003 * SR); p = np.concatenate([np.abs(resample_poly(x[max(0, i - 256):i + SR + 256], 4, 1, axis=0)[4 * min(i, 256):][:4 * min(SR, len(x) - i)]).max(1) for i in range(0, len(x), SR)]).reshape(-1, 4).max(1); h = minimum_filter1d(np.minimum(1, haut / np.maximum(p, 1e-9)), 2 * L_ + 1); k = float(np.exp(-1 / (.07 * SR))); o = np.empty(len(h)); z = 1.
    for i, w in enumerate(h.tolist()): z = min(w, 1 - (1 - z) * k); o[i] = z
    w = np.hanning(2 * L_ + 1); g = np.convolve(np.pad(o, L_, mode="edge"), w / w.sum(), "valid"); return x * g[:, None], g
def tasse(x, seuil, taux, att, rel):
    p = 48; n = -(-len(x) // p); e = np.sqrt((np.pad(x, (0, n * p - len(x))).reshape(n, p) ** 2).mean(1)); y = np.zeros(n); c = 0.; ka, kr = np.exp(-.001 / att), np.exp(-.001 / rel)
    for i, z in enumerate(e.tolist()): k = ka if z > c else kr; c = k * c + (1 - k) * z; y[i] = c
    return db(-np.maximum(0, en_db(np.interp(np.arange(len(x)), np.arange(n) * p, y)) - seuil) * (1 - 1 / taux))
def echo(d, haut, graine): r = np.random.default_rng(graine); n = int(d * SR); t = np.arange(n) / SR; x = fil(r.standard_normal((n, 2)) * np.exp(-6.9 * t / d)[:, None], 350, haut); x[:int(.012 * SR)] = 0; return x / np.sqrt((x ** 2).sum(0))


def voix():
    """La voix, posée sur la grille. Peu de traitement : elle doit rester douce. Toutes les phrases au même niveau ; seuls les silences entre groupes de mots bougent."""
    def traite(s): s = fil(s, 75); s = cloche(cloche(cloche(s, 240, -1.5, 1.), 2800, 1.5, .7), 7000, -1., 1.2); s = s * db(16); s = s * tasse(s, -18, 2.8, .006, .12); return .86 * np.tanh(.95 * s) / np.tanh(.95)
    sec, long = np.zeros(N), np.zeros(N); X = {}
    for n in GROUPES: sr, x = wavfile.read(os.path.join(VOIX, n + ".wav")); assert sr == SR; X[n] = x.astype(float) / 32768
    G = GROUPES; P = PLACES
    for n, x in X.items():
        y = traite(np.pad(x, (0, SR // 10))); g = db(-13.2 - lufs(y)); y = y * g; k = int(.006 * SR); niv[n] = round(float(en_db(g)), 1)
        for (a, z, f), t in zip(G[n], P[n]):
            i, e = int(a * SR), int(z * SR); w = y[i:e].copy(); w[:k] *= np.linspace(0, 1, k); w[-k:] *= np.linspace(1, 0, k); j = int(round((t - f + a) * SR)); w = w[:N - j]; sec[j:j + len(w)] += w
            if n in NUES: long[j:j + len(w)] += w
    st = lambda s: np.stack([s, s], 1); return st(sec) + db(-17) * fftconvolve(st(sec), echo(.35, 6000, 1), axes=0)[:N] + db(-15) * fftconvolve(st(long), echo(1.1, 5000, 2), axes=0)[:N]


def efface():
    """0 quand la voix se tait, 1 quand elle parle ; descend juste avant la phrase, remonte après, et reste en place entre deux groupes de mots : rien ne respire au rythme des syllabes."""
    e = np.zeros(N); t = np.arange(N) / SR
    for a, z in PRISES: i, j = max(0, int((a - .2) * SR)), min(N, int((z + .4) * SR)); e[i:j] = np.maximum(e[i:j], np.interp(t[i:j], [a - .13, a + .03, z - .10, z + .32], [0, 1, 1, 0], 0, 0))
    return (.5 - .5 * np.cos(np.pi * e))[:, None]


# ---------------------------------------------------------------- mesures et fichiers à côté
def ebu(f):
    t = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", f, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr.split("Summary:")[1]; c = lambda k: float(t.split(k)[1].split()[0]); return {"lufs": c("I:"), "crete_vraie_dbtp": c("Peak:"), "etendue_lu": c("LRA:")}


def rapports(vx, mu):
    """Voix contre musique, dans le mélange fini, par phrase et par bande, en dB, là où la voix sonne."""
    J = {}
    for n, (a, z) in PHRASES.items():
        i, j = int(a * SR), int(z * SR); w = int(.02 * SR); J[n] = {}
        for lo, hi in ((300, 1000), (1000, 2000), (2000, 4000), (4000, 8000)):
            s = butter(3, (lo, hi), "band", fs=SR, output="sos"); X, M = [sosfiltfilt(s, y[max(0, i - SR // 4):j + SR // 4].mean(1))[SR // 4:][:j - i] for y in (vx, mu)]; k = len(X) // w; X, M = [(y[:k * w].reshape(k, w) ** 2).mean(1) + 1e-12 for y in (X, M)]; ok = X > X.max() * 10 ** -2.5; J[n][f"{lo}-{hi}"] = round(float(10 * np.log10(X[ok].mean() / M[ok].mean())), 1)
    return J


def attaque(x, t):
    """(instant où le coup part vraiment, saut de niveau en dB) dans la musique finie"""
    i = int((t - .12) * SR) if t > .12 else 0; y = x[i:int((t + .16) * SR)]; h = SR // 1000; k = len(y) // h; e = np.sqrt((y[:k * h].reshape(k, h) ** 2).mean(1)) + 1e-5; q = int(round(t * SR - i)) // h; l = 20 * np.log10(np.convolve(e, np.ones(4) / 4, "same")); f = range(max(4, q - 10), min(k - 8, q + 40)); j = max(f, key=lambda j: l[j + 3] - l[j - 3]); a = np.sqrt((e[max(0, q - 100):max(1, q - 8)] ** 2).mean()); return round((i + j * h) / SR, 3), round(float(20 * np.log10(np.sqrt((e[q:q + 80] ** 2).mean()) / a)), 1)


def accents(mu):
    """accents.json : ce sur quoi l'image peut se caler, en secondes du film et en images (25 par seconde)."""
    x = mu.mean(1); L_ = [(5 * MES, "titre", 1., "le fond complet entre : le titre"), (27 * MES, "crue", .8, "la crue : le battement sourd entre"), (39 * MES, "platane", .6, "deux notes : retour à l'arbre"), (40 * MES, "fin", .9, "le fond complet revient"), (DERNIER, "jouer", 1., "dernier accord")]; C = []
    for t, n, f, d in L_: a, s = attaque(x, t); C.append({"t": round(t, 3), "image": round(t * F.IPS, 2), "plan": n, "force": f, "fort": f >= .65 and n not in SOBRES, "entend_a": a, "saut_db": s, "effet_permis": n not in SOBRES, "quoi": d})
    return {"lire": "Écrit par film_arbre_son.py. t : temps exact, sur la grille ; image : numéro à 25 images par seconde ; entend_a : instant mesuré de l'attaque dans la musique finie. La musique ne s'arrête jamais net : pas de silences à caler.",
            "duree": D, "ips": F.IPS, "temps": F.TEMPS, "mesure": MES, "accents": C, "platines": [], "silences": [], "grands_moments": {"titre": 5 * MES, "crue": 27 * MES, "platane": 39 * MES, "fin": 40 * MES, "dernier_accord": DERNIER}, "voix": {n: [round(a, 3), round(z, 3)] for n, (a, z) in PHRASES.items()}, "paroles": [[round(a, 3), round(z, 3)] for a, z in PRISES]}


def ressemble(mu):
    """Ressemblance de chaque mesure avec la suivante (1 = identiques) : énergie par bande et par tranche de 25 ms."""
    x = mu.mean(1); n = int(MES * SR); w = SR // 40; Q = []
    for m in range(NM):
        y = x[m * n:(m + 1) * n]; S_ = np.abs(np.fft.rfft(y[:len(y) // w * w].reshape(-1, w) * np.hanning(w))); f = np.fft.rfftfreq(w, 1 / SR); b = np.geomspace(40, 12000, 15); E = np.log(np.stack([S_[:, (f >= a) & (f < z)].sum(1) if ((f >= a) & (f < z)).any() else S_[:, 1] for a, z in zip(b, b[1:])], 1) + 1e-2); Q.append((E - E.mean(0)).ravel())
    return [round(float(a @ b / np.sqrt((a @ a) * (b @ b) + 1e-9)), 2) for a, b in zip(Q, Q[1:])]


def heure(t): return f"00:{int(t) // 60:02d}:{t % 60:06.3f}".replace(".", ",")


if __name__ == "__main__":
    A_ = [a for a in sys.argv[1:] if not a.startswith("--")]; sortie = A_[0] if A_ else os.path.join(ATELIER, "son_final.wav"); base = sortie[:-4]; niv = {}; dossier = os.path.dirname(os.path.abspath(sortie))
    M = musique(); e = efface(); bru = M["bruitages"].copy(); mu = sum(x * db(RECUL[k] * e) for k, x in M.items()); M.clear()
    m = mu.mean(1, keepdims=True); c = m
    for f, g, q in ((210, -1., .9), (500, -1., .8), (1700, -2., .8), (3100, -2.5, .7)): c = cloche(c, f, g, q)
    mu = mu + e * (c - m); vx = voix(); fin = np.ones(N); k = int(.03 * SR); k = int(.5 * SR); fin[-k:] = np.cos(np.linspace(0, np.pi / 2, k)) ** 2; fin[:48] = np.linspace(0, 1, 48); mu, vx = mu * fin[:, None], vx * fin[:, None]; g = 1.      # au centre, la place exacte des consonnes
    for _ in range(3): y, l = plafonne((mu + vx) * g, db(-1.6)); g *= db(-15. - lufs(y))
    y, l = plafonne((mu + vx) * g, db(-1.6)); G = (g * l)[:, None]; ecrit = lambda f, x: wavfile.write(f, SR, np.round(x * 32767 + np.random.default_rng(3).triangular(-1, 0, 1, x.shape)).clip(-32768, 32767).astype(np.int16)); ecrit(sortie, y); vx, mu = vx * G, mu * G
    if "--pistes" in sys.argv: ecrit(base + "_musique.wav", mu); ecrit(base + "_voix.wav", vx); ecrit(base + "_bruitages.wav", bru * G)
    TX = {q["nom"]: q for q in F.textes()["phrases"]}; json.dump(accents(mu), open(os.path.join(dossier, "accents.json"), "w"), ensure_ascii=False, indent=1)
    S_ = [(a, z, x) for a, z, _, x in F.prises_de_parole()]
    with open(base + ".srt", "w", encoding="utf8") as f:
        for i, (a, z, x) in enumerate(S_): f.write(f"{i + 1}\n{heure(a)} --> {heure(min(max(z + .15, a + 1.2), S_[i + 1][0] - .04 if i + 1 < len(S_) else D))}\n{x}\n\n")
    K = pondere(y); Km = pondere(mu); n5 = SR // 2; nv = lambda K, a, z: round(float(-.691 + 10 * np.log10((K[int(a * SR):int(z * SR)] ** 2).sum(1).mean() + 1e-9)), 1); s = ressemble(mu)
    J = {"duree": len(y) / SR, **ebu(sortie), "plafond_db": round(float(en_db(l.min())), 1), "plafond_part_1db": round(float(100 * (l < .891).mean()), 1), "phrases": {n: {"de": round(a, 2), "a": round(z, 2), "decalage": round(a - F.VOIX[n], 3), "voix_lufs": round(lufs(vx[int(a * SR):int(z * SR)]), 1), "musique_lufs": round(lufs(mu[int(a * SR):int(z * SR)]), 1)} for n, (a, z) in PHRASES.items()}, "rapports": rapports(vx, mu), "gain_phrases": niv,
         "musique_par_mesure": [nv(Km, i * MES, (i + 1) * MES) for i in range(NM)], "mesures_voisines": s, "repli_mono_db": round(lufs(np.repeat(y.mean(1)[:, None], 2, 1)) - lufs(y), 1), "fin_db": round(float(en_db(np.abs(y[-480:]).max())), 1)}
    if "--ecoute" in sys.argv:
        del K, Km; O = module("m", os.path.join(os.path.dirname(ATELIER), "film", "son", "voix", "outils", "mesures.py")).Oreille(); J["entendu"] = {}; J["musique_seule"] = []
        for n, (a, z) in PHRASES.items(): i, j = max(0, int((a - .15) * SR)), int((z + .1) * SR); J["entendu"][n] = {"ecrit": TX[n]["texte"], "melange": O(SR, y[i:j].mean(1))[0], "musique_plus_4dB": O(SR, (vx[i:j] + mu[i:j] * db(4)).mean(1))[0]}
        for a in range(0, int(D), 25): J["musique_seule"].append(O(SR, mu[a * SR:(a + 25) * SR].mean(1).astype(float))[0]); J.setdefault("film_entier", []).append(O(SR, y[a * SR:(a + 27) * SR].mean(1))[0])
    json.dump(J, open(base + "_mesures.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(J, ensure_ascii=False))