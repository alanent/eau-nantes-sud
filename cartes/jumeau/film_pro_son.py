"""La bande-son de « Nantes, jumeau numérique 3D » : la musique A, « cuivres », étendue à tout le film, les platines, les bruitages, et la voix posée devant.
Tout est composé et calculé ici, graine fixe : aucun échantillon extérieur, aucun air existant. Les scratchs sont faits avec notre voix de synthèse (film_pro_voix/mots/) et nos cuivres.

  G="python3 -I data/jumeau/atelier/garde.py seul"
  $G .venv/bin/python -I cartes/jumeau/film_pro_son.py [sortie.wav]      par défaut data/jumeau/atelier/film/son_final.wav ; environ une minute
  … --ecoute       ajoute la transcription du mélange fini (Parakeet, déjà sur le Mac)
  … --pistes       écrit aussi la musique, la voix et les bruitages seuls, à côté (<sortie>_musique.wav…)

Écrit aussi, à côté de la sortie : <sortie>.srt (sous-titres), accents.json (temps exacts des coups, des platines, des silences, pour caler les effets) et <sortie>_mesures.json.

Le minutage vient de film_pro.py : rien n'est recopié ici, sauf la PARTITION, écrite mesure par mesure (42 mesures de 2,4 s). Si une séquence se déplace, le programme s'arrête et dit laquelle.
100 à la minute, sol. Instruments, thème, batterie : ceux de l'extrait choisi (data/jumeau/atelier/film/son/musique_a.py), recopiés pour que ce programme se suffise ; un orgue doux en plus, pour les passages calmes.
Règle du film : ni bruitage, ni platine, ni cymbale sur l'incendie et sur la foule ; rien ne monte sur les cambriolages.
"""
import importlib.util, json, os, subprocess, sys
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d
from scipy.signal import butter, fftconvolve, lfilter, resample_poly, sosfilt, sosfiltfilt
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(os.path.dirname(ICI)); VOIX = os.path.join(ICI, "film_pro_voix"); ATELIER = os.path.join(RACINE, "data", "jumeau", "atelier", "film")


def module(n, f=None): s = importlib.util.spec_from_file_location(n, f or os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


F = module("film_pro"); SR, BPM = 48000, 100.; PAS = 60 / BPM / 4; MES = 16 * PAS; D = F.D; N = int(round(SR * D)); SWING = .15; R = np.random.default_rng(20261230)      # un pas = une double croche = 0,15 s
QUEUE = 2 * SR; T = F.DEBUT; assert abs(F.MESURE - MES) < 1e-9 and F.IPS == 25
# la partition compte sur ces places ; (plan, mesure, pas)
CADRE = [("chateau", 0, 0), ("relief", 1, 8), ("direct", 2, 0), ("points", 3, 0), ("rue", 4, 0), ("fiche", 5, 0), ("graslin", 6, 4), ("cigale", 7, 4), ("pommeraye", 7, 12), ("loire", 8, 4), ("trams", 8, 12), ("air_du_jour", 9, 4), ("alertes", 10, 8), ("tour_lu", 11, 8), ("journee", 12, 8), ("maree", 14, 0), ("communes", 16, 0), ("questions", 17, 0),
         ("epoque", 18, 0), ("energie", 19, 0), ("chauffage", 20, 0), ("sols", 21, 0), ("plu", 22, 0), ("ppri", 23, 0), ("chaleur", 24, 0), ("eau", 26, 0), ("air", 28, 0), ("moustique", 29, 8), ("cambriolages", 31, 0), ("etsi", 32, 0), ("immeuble", 33, 0), ("tempete", 33, 8), ("ilots", 34, 0), ("crue", 34, 8), ("incendie", 35, 4), ("foule", 36, 0), ("sources", 37, 0), ("code", 39, 0), ("jouer", 40, 0)]
assert [c[0] for c in CADRE] == list(F.PLAN) and round(D / MES) == 42, "les plans ont changé : revoir la partition"
for _n, _m, _p in CADRE: assert abs(T[_n] - _m * MES - _p * PAS) < 1e-6, f"« {_n} » a bougé ({T[_n]} s) : revoir la partition"


# ---------------------------------------------------------------- la voix : où tombe chaque phrase
GROUPES = json.load(open(os.path.join(VOIX, "groupes.json")))      # par phrase, les groupes de mots [début, fin, instant à poser] ; seuls les silences entre groupes bougent
POSE = {"communes": [16 * MES + 11 * PAS]}      # la phrase finit avant les trois marches de cuivres


def place(n):
    """Instant du film où tombe l'accent de chaque groupe : celui du conducteur s'il est donné, sinon la double croche la plus proche, sans jamais serrer deux groupes ni sortir de la séquence."""
    G = GROUPES[n]; a, z = F.SEQ[n]; P = POSE.get(n) or F.APPUIS.get(n)
    if P: assert len(P) == len(G), n; return [float(p) for p in P]
    P, fin = [], a + .02
    for i, (d, f, x) in enumerate(G):
        t = F.VOIX[n] + x; trou = d - G[i - 1][1] if i else 0; bas = fin + (min(.14, trou) if i else 0); C = [q * PAS + (SWING * PAS if q % 2 else 0) for q in range(int(t / PAS) - 2, int(t / PAS) + 4)]; C = [c for c in C if c - x + d >= bas and c - x + f <= z] or [max(t, bas + x - d)]; P.append(min(C, key=lambda c: abs(c - t))); fin = P[-1] - x + f
    return P


PLACES = {n: place(n) for n in F.VOIX}; PHRASES = {n: (PLACES[n][0] + G[0][0] - G[0][2], PLACES[n][-1] + G[-1][1] - G[-1][2]) for n, G in GROUPES.items()}
MOTS = [(P[i] + g[0] - g[2], P[i] + g[1] - g[2]) for n, G in GROUPES.items() for P in [PLACES[n]] for i, g in enumerate(G)]      # quand la voix parle vraiment
parle = lambda a, z: any(a < f - .04 and z > d + .04 for d, f in MOTS)
TROUS = [(n, PLACES[n][i] + G[i][1] - G[i][2], PLACES[n][i + 1] + G[i + 1][0] - G[i + 1][2]) for n, G in GROUPES.items() for i in range(len(G) - 1)]


# ---------------------------------------------------------------- les instruments de l'extrait A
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
def grosse(v):
    n = int(.34 * SR); t = tt(n); f = 53 + R.uniform(-.6, .6) + 105 * np.exp(-t / .016) + 40 * np.exp(-t / .055); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .105) * (1 - .25 * np.exp(-t / .003))
    y += .33 * fil(R.standard_normal(n), 1400, 5200) * np.exp(-t / .0045) + .22 * fil(R.standard_normal(n), 180, 700) * np.exp(-t / .02); return bord(sature(y * (.6 + .5 * v), 1.7), .0004, .05) * v
def claire(v):
    n = int(.32 * SR); t = tt(n); d = R.uniform(.97, 1.03); g = 1 + .16 * np.exp(-t / .012)
    corps = sum(a * np.sin(2 * np.pi * np.cumsum(f * d * g) / SR + R.uniform(0, 1)) * np.exp(-t / z) for f, a, z in ((192, 1., .062), (287, .55, .045), (421, .32, .03), (633, .16, .02)))
    b = R.standard_normal(n); timbre = fil(b, 1500, 9500) * (.75 * np.exp(-t / .016) + .5 * np.exp(-t / (.05 + .045 * v))) + .55 * fil(b, 450, 1700) * np.exp(-t / .035)
    clic = fil(R.standard_normal(n), 2500) * np.exp(-t / .0016); return bord(sature(.56 * corps + (.35 + .5 * v) * timbre + .55 * v * clic, 1.5), .0003, .06) * v
def fantome(v):
    n = int(.11 * SR); t = tt(n); y = .5 * np.sin(2 * np.pi * 205 * R.uniform(.97, 1.03) * t) * np.exp(-t / .025) + .6 * fil(R.standard_normal(n), 900, 5200) * np.exp(-t / .02); return bord(y, .0015, .03) * v
METAL = np.array([317.4, 465.1, 542.8, 811.6, 1153.2, 1489.7, 2087.3])
def cymbale(v, z, clair=8200, n=None):
    n = int(min(z * 5, 2.6) * SR); t = tt(n); p = METAL[:, None] * R.uniform(.985, 1.015, (7, 1)) * t * 2 * np.pi * 2.9 + R.uniform(0, 6, (7, 1)); m = np.sin(p + 1.7 * np.sin(p * 1.483)).sum(0) / 3
    y = fil(.55 * m + .8 * R.standard_normal(n), clair, 15500) * (.45 * np.exp(-t / .004) + np.exp(-t / z)); return bord(y, .0005, .02) * v
def tambourin(v):
    n = int(.13 * SR); t = tt(n); y = sum(np.sin(2 * np.pi * f * R.uniform(.98, 1.02) * t) * np.exp(-t / z) for f, z in ((6250, .03), (7900, .035), (9400, .03), (11300, .02))) * .25 + .5 * fil(R.standard_normal(n), 6500) * (np.exp(-t / .012) + .5 * np.exp(-((t - .028) / .006) ** 2)); return bord(y, .001, .02) * v
def eclat(v, z=.75):
    y = np.stack([cymbale(1, z, 3200), cymbale(1, z, 3600)], 1); return y * v
def humain(e=.0022): return float(np.clip(R.normal(0, e), -2 * e, 2 * e))
def compresse(x, seuil, taux, att, rel, cle=None):
    """gain en dB calculé toutes les 2 ms"""
    k = np.abs(x if cle is None else cle).max(1); b = SR // 500; n = -(-len(k) // b); e = np.sqrt((np.pad(k, (0, n * b - len(k))).reshape(n, b) ** 2).mean(1)); e = 20 * np.log10(e + 1e-6); g = np.zeros(n); c = 0.; ca, cr = np.exp(-.002 / att), np.exp(-.002 / rel)
    for i in range(n): v = -max(0, e[i] - seuil) * (1 - 1 / taux); z = ca if v < c else cr; c = z * c + (1 - z) * v; g[i] = c
    return db(np.interp(np.arange(len(k)), np.arange(n) * b + b / 2, g))
# basse : corde grave additive, harmoniques qui s'éteignent chacune à leur vitesse
def corde(m, d, v, de=None):
    n = int((d + .05) * SR); t = tt(n); f = np.full(n, hz(m))
    if de is not None: f = f * 2 ** ((de - m) / 12 * np.exp(-t / .035))
    ph = 2 * np.pi * np.cumsum(f) / SR; y = sum(np.sin(k * ph + .4 * k) * abs(np.sin(np.pi * k * .19)) / k ** (.75 + .35 * (1 - v)) * np.exp(-t * (1.6 + 1.5 * k)) for k in range(1, 23))
    y += .55 * np.sin(ph) * np.exp(-t * 1.5) + .12 * v * fil(R.standard_normal(n), 700, 2600) * np.exp(-t / .006); return bord(y, .003, .045) * v
# cuivres : le son s'ouvre avec le souffle, comme un vrai cuivre
FORM = lambda f: .55 + np.exp(-((f - 620) / 420) ** 2) + .8 * np.exp(-((f - 1350) / 600) ** 2) + .35 * np.exp(-((f - 2700) / 900) ** 2)
def souffleur(m, d, v, chute=0., gonfle=False, glisse=.7):
    n = int((d + .09 + (.16 if chute else 0)) * SR); t = tt(n); det = R.normal(0, .05); f = hz(m + det) * 2 ** (-glisse * R.uniform(.7, 1.3) / 12 * np.exp(-t / .022))
    f = f * (1 + .0035 * np.clip((t - .22) / .2, 0, 1) * np.sin(2 * np.pi * R.uniform(5, 5.8) * t + R.uniform(0, 6)) + .0012 * fil(R.standard_normal(n), None, 40) * 30 ** .5)
    if chute: f = f * 2 ** (-chute / 12 * np.clip((t - .45 * d) / (.55 * d + .16), 0, 1) ** 1.6)
    env = (np.clip(t / d, 0, 1) ** 1.7 * .9 + .1 if gonfle else (1 - np.exp(-t / .007)) * (.68 + .42 * np.exp(-t / .06))) * np.where(t < d, 1, np.exp(-(t - d) / (.07 if chute else .017)))
    ouv = 500 + (4300 * v) * np.clip(env, 0, 1.1) ** 1.3; ph = 2 * np.pi * np.cumsum(f) / SR + R.uniform(0, 6); y = np.zeros(n); f0 = hz(m)
    for k in range(1, int(min(13000 / f0, 60)) + 1): y += np.sin(k * ph + R.uniform(0, .5)) * FORM(k * f0) / k ** .55 / (1 + (k * f0 / ouv) ** 2.6)
    y = y * env * .16 + .05 * v * fil(R.standard_normal(n), 1200, 6000) * env * (.3 + np.exp(-t / .025)); return bord(y, .001, .012)
# guitare étouffée : cordes pincées (Karplus et Strong), la main posée dessus
def pince(m, d, v, etouffe):
    n = int(d * SR); T = SR / hz(m) - 1; k = int(T); r = T - k; s = .06 + .15 * etouffe; ret = np.convolve([1 - r, r], [s, 1 - 2 * s, s]) * (.996 - .2 * etouffe); e = R.standard_normal(k); e = np.convolve(e, [.4, .4, .2], "same"); e -= np.roll(e, int(k * .17)); x = np.zeros(n); x[:min(k, n)] = e[:n]
    return bord(lfilter([1], np.r_[1, np.zeros(k - 1), -ret], x), .0006, .01) * v
def gratte(notes, v, etouffe, bas_=True):
    n = int((.09 if etouffe > .5 else .15) * SR); y = np.zeros(n + 900)
    for i, m in enumerate(notes if bas_ else notes[::-1]): j = int(i * R.uniform(.003, .005) * SR); s = pince(m, n / SR, v * R.uniform(.8, 1.1), etouffe); y[j:j + n] += s
    return y
# platines
def hauteur(x):
    y = x[len(x) // 4:len(x) * 3 // 4]; a = fftconvolve(y, y[::-1])[len(y) - 1:]; i, j = SR // 150, SR // 75; return SR / (i + np.argmax(a[i:j] / np.arange(len(y), len(y) - len(a), -1)[i:j]))
def tranche(m, d, v=1.):
    """une syllabe hachée, amenée à la note voulue en la jouant plus vite, comme sur une platine ; bouclée sur ses périodes si elle est trop courte"""
    q = hz(m - 12) / F0; n = int(d * PAS * SR); per = SR / F0; L_ = int(per * max(1, int(len(AN) * .55 / per))); a = int(len(AN) * .3); p = np.arange(n) * q; p = np.where(p > a + L_, a + np.mod(p - a, L_), p); y = np.interp(p, np.arange(len(AN)), AN); return bord(fil(y, 250, 9000), .003, .012) * v
def platine(src, gestes, v=1.):
    """gestes : (durée en pas, départ, arrivée, coupes du curseur) ; positions de 0 à 1 dans le son. La vitesse de la main fait la hauteur, plus le frottement du saphir."""
    s = fil(src, 90, 11000); P, F = [], []
    for d, a, z, c in gestes:
        n = int(d * PAS * SR); u = np.linspace(0, 1, n, endpoint=False); P.append(a + (z - a) * (u - np.sin(2 * np.pi * u) / 2 / np.pi * .75)); F.append(np.ones(n) if not c else ((u * c) % 1 < .62).astype(float))
    p = np.concatenate(P) * (len(s) - 1); vit = np.abs(np.gradient(p)); k = int(.0012 * SR); f = np.convolve(np.concatenate(F), np.ones(k) / k, "same")
    y = np.interp(p, np.arange(len(s)), s) * np.clip(vit / .35, 0, 1) ** .5 + .035 * fil(R.standard_normal(len(p)), 1500, 7000) * np.clip(vit, 0, 3) ** .7; return bord(y * f, .002, .006) * v
# montée et impact
def montee(d, v):
    n = int(d * SR); u = np.linspace(0, 1, n); y = np.zeros((n, 2)); b = R.standard_normal((n, 2))
    for i, f in enumerate(np.geomspace(500, 9000, 9)): y += fil(b, f / 1.3, f * 1.3) * np.exp(-((u * 9 - i - .5) / 1.3) ** 2)[:, None]
    f = 180 * 2 ** (2.4 * u ** 1.5); y += .12 * np.sin(2 * np.pi * np.cumsum(f) / SR)[:, None] * (1 + .4 * np.sin(2 * np.pi * np.cumsum(5 + 14 * u) / SR))[:, None]; return y * (u ** 2)[:, None] * v
def impact(v):
    n = int(.9 * SR); t = tt(n); y = np.sin(2 * np.pi * np.cumsum(38 + 45 * np.exp(-t / .09)) / SR) * np.exp(-t / .24); return bord(sature(y, 1.4) + .25 * fil(R.standard_normal(n), 200, 1800) * np.exp(-t / .07), .002, .1) * v

# ---------------------------------------------------------------- la partition
# Motifs de batterie (grosse caisse, caisse claire, coups fantômes) : A pour le couplet, B pour la relance, C en demi-tempo ; les six premiers sont ceux de l'extrait.
A1 = ([(0, 1.), (3, .62), (10, .95)], [(4, 1.), (12, .97)], [(7, .3), (9, .24), (15, .28)])
A2 = ([(0, 1.), (7, .8), (9, .9)], [(4, .98), (13, 1.)], [(2, .2), (6, .26), (11, .3), (15, .22)])
A3 = ([(0, 1.), (6, .75), (8, .9), (11, .7)], [(4, 1.), (12, .97), (15, .5)], [(1, .22), (7, .3), (10, .26), (14, .24)])
B1 = ([(0, 1.), (2, .7), (7, .72), (10, .95)], [(4, 1.), (12, 1.)], [(5, .22), (9, .3), (11, .2), (15, .3)])
B3 = ([(0, 1.), (5, .72), (8, .85), (10, .9)], [(4, 1.), (12, 1.), (15, .55)], [(2, .24), (7, .3), (9, .2), (13, .3)])
B2 = ([(0, 1.), (3, .7), (6, .85), (11, .9)], [(4, 1.), (10, .6), (13, 1.)], [(1, .2), (7, .28), (9, .24), (15, .26)])
A4 = ([(0, 1.), (3, .6), (11, .9)], [(4, .95), (12, 1.), (14, .4)], [(6, .24), (9, .3), (10, .2)])
A5 = ([(0, 1.), (2, .6), (9, .9), (14, .7)], [(4, 1.), (12, .97)], [(1, .2), (7, .3), (10, .24), (15, .3)])
B4 = ([(0, 1.), (3, .72), (8, .9), (9, .6), (14, .8)], [(4, 1.), (12, 1.)], [(2, .22), (6, .3), (11, .28), (13, .24)])
C1 = ([(0, .9), (6, .55)], [(8, .85)], [(3, .2), (11, .26), (14, .2)])
C2 = ([(0, .9), (3, .5), (11, .7)], [(8, .85)], [(5, .22), (7, .2), (13, .26)])
C3 = ([(0, .9), (7, .7), (10, .75)], [(8, .85), (15, .4)], [(2, .2), (5, .26), (12, .22)])
C0 = ([(0, .8)], [(8, .7)], [])
# Lignes de basse : (pas, note, durée, force[, note d'où l'on glisse])
L = {"G": [(0, 31, 2.1, 1), (3, 31, .5, .5), (5, 43, .7, .8), (6, 41, 1., .8), (10, 35, 1.1, .85, 34), (11, 38, 1., .8), (14, 29, .9, .75), (15, 30, .8, .7)],
     "g": [(0, 31, 2.4, 1), (6, 43, .6, .8), (7, 43, .4, .45), (9, 38, .9, .85), (11, 41, 1., .75), (12, 40, .9, .7), (13, 38, .8, .8), (15, 35, .8, .75)],
     "C": [(0, 36, 2.1, 1), (3, 36, .5, .5), (5, 48, .7, .8), (6, 46, 1., .8), (10, 40, 1.1, .85, 39), (11, 43, 1., .8), (14, 36, .7, .7), (15, 37, .8, .7)],
     "k": [(0, 36, 1.4, 1), (2, 36, .5, .5), (4, 46, .7, .7), (7, 43, .9, .85), (8, 48, .7, .8), (11, 40, 1.1, .85, 39), (13, 43, .8, .8), (15, 35, .7, .7)],
     "c": [(0, 36, 2.4, 1), (6, 48, .6, .8), (7, 46, .9, .75), (9, 43, .9, .8)],
     "E": [(0, 28, 2.4, 1), (3, 40, .5, .7), (6, 38, .9, .8), (7, 40, .6, .6), (11, 32, 1., .85, 31), (13, 35, .9, .8), (15, 35, .8, .7)],
     "D": [(0, 38, 2.1, 1), (3, 38, .5, .5), (6, 36, .9, .8), (8, 38, .9, .8), (10, 40, .9, .8), (11, 41, .9, .8), (12, 42, .9, .9)]}
L.update({"G3": [(0, 31, 1.6, 1), (3, 43, .5, .7), (4, 41, .8, .75), (8, 31, 1.4, .9), (11, 34, .8, .7), (12, 35, 1., .85, 34), (14, 38, .8, .8)], "E2": [(0, 28, 1.6, 1), (3, 28, .5, .5), (5, 40, .8, .8), (8, 38, 1., .8), (10, 35, 1., .8), (13, 32, .9, .8, 31), (15, 33, .7, .7)],
          "C2": [(0, 36, 1.6, 1), (4, 43, .7, .8), (6, 46, 1., .8), (8, 48, .7, .8), (10, 46, .7, .7), (12, 43, .9, .8), (14, 40, .9, .8, 39)], "D2": [(0, 38, 1.6, 1), (3, 50, .5, .7), (5, 48, .8, .75), (8, 45, 1., .8), (10, 42, 1., .85, 41), (13, 38, .8, .8), (14, 36, .7, .7), (15, 33, .8, .8)],
          "lG": [(0, 31, 7., .8), (10, 38, 4., .7)], "lE": [(0, 28, 8., .8), (11, 35, 3.5, .7)], "lC": [(0, 36, 7., .8), (8, 43, 2.5, .6), (12, 40, 3.5, .7, 39)], "lD": [(0, 38, 6., .8), (7, 45, 2., .6), (10, 42, 2.5, .7), (14, 38, 1.6, .7)], "p": [(0, 28, 3., .9), (6, 28, 1., .6), (8, 28, 3., .8), (14, 31, 1.2, .7)]})
# Guitare : (pas, force, main posée ou non)
MOT = [(0, .35, 1.), (2, .9, .12), (3, .5, 1.), (5, .45, 1.), (6, .95, .1), (7, .5, 1.), (9, .45, 1.), (10, .35, 1.), (11, .8, .15), (13, .55, 1.), (14, .9, .12), (15, .4, 1.)]
MOT2 = [(0, .5, 1.), (1, .35, 1.), (3, .9, .12), (4, .45, 1.), (6, .5, 1.), (7, .85, .12), (9, .5, 1.), (10, .95, .1), (12, .4, 1.), (13, .5, 1.), (14, .45, 1.), (15, .8, .15)]
MOT3 = [(2, .45, 1.), (3, .8, .12), (6, .5, 1.), (9, .4, 1.), (10, .85, .12), (13, .45, 1.), (15, .5, 1.)]; MOT4 = [(4, .55, .3), (12, .5, .3), (15, .35, 1.)]
AG = {"G": [62, 65, 71, 74], "g": [62, 65, 71, 76], "C": [58, 64, 67, 74], "c": [60, 64, 70, 74], "E": [62, 68, 71, 79], "D": [60, 66, 69, 76]}
AC = {"G": [43, 59, 65, 69, 74], "C": [48, 58, 64, 67, 74], "C#": [49, 59, 65, 68, 75], "D": [50, 60, 66, 69, 76], "E": [52, 56, 62, 67, 71], "G6": [43, 59, 64, 69, 74, 79], "g": [43, 62, 65, 71, 77], "e": [52, 59, 62, 68, 74], "c": [48, 60, 64, 70, 76], "d": [50, 62, 66, 72, 78]}
OR = {"G": [55, 62, 65, 71], "E": [56, 62, 67, 71], "C": [55, 58, 64, 69], "D": [57, 60, 66, 69]}      # l'orgue
THEME = [(0, 67, 1.5), (2, 65, .7), (3, 67, 1.2), (6, 71, 1.5), (8, 74, 1.2), (10, 72, .7), (11, 71, 1.)]

# Les coups qui portent l'image : (mesure, pas, plan, force de 0 à 1, accord des cuivres ou rien, durée en pas, basse). La batterie du motif se tait à cet endroit : pas deux coups l'un sur l'autre.
COUPS = [(2, 0, "direct", .55, None, 0, 0), (3, 0, "points", .6, "C", .8, 0), (6, 4, "graslin", .7, "e", .9, 28), (7, 4, "cigale", .7, "C", .7, 36), (7, 12, "pommeraye", .8, None, 0, 38), (8, 4, "loire", .8, "G", 1.2, 31), (8, 12, "trams", .65, "g", .7, 31), (9, 4, "air_du_jour", .65, "E", .8, 28), (10, 8, "alertes", .7, "C", 1.2, 36), (11, 8, "tour_lu", .85, "G", 1.5, 31),
         (12, 8, "journee", .7, "G", 1., 31), (14, 0, "maree", .45, None, 0, 0), (16, 0, "communes", .6, "C", 1., 0), (18, 0, "epoque", 1., "G", 1.7, 0), (19, 0, "energie", .7, "E", .8, 0), (20, 0, "chauffage", .7, "C", .8, 0), (21, 0, "sols", .7, "D", .8, 0), (22, 0, "plu", .7, "g", .8, 0), (23, 0, "ppri", .7, "D", .8, 0), (24, 0, "chaleur", .55, "E", 1.6, 0), (28, 0, "air", .45, None, 0, 0), (29, 8, "moustique", .45, None, 0, 31),
         (33, 0, "immeuble", 1., "G", 1.7, 0), (33, 8, "tempete", .85, "g", 1., 31), (34, 0, "ilots", .95, "E", 1.2, 0), (34, 8, "crue", .95, "e", 1.5, 40), (35, 4, "incendie", .45, "c", .8, 36), (36, 0, "foule", .45, "D", .8, 0)]
SOBRES = {"incendie", "foule"}; FRAPPES = {(m, p) for m, p, *_ in COUPS}

G_, C_, H_, P_, E_, BAS, CUI, CUD, GUI, ORG, SCR, VOC, EFF = (Piste() for _ in range(13)); PLATINES, coups = [], []
dans = lambda t, d=.1: any(a - .02 < t + d and t < z for a, z in MOTS)


def batterie(m, gr, cl, fa, ouv=(), a=0, z=16, tam=False, h=1., aigu=True):
    for p, v in gr:
        if a <= p < z and (m, p) not in FRAPPES: t = quand(m, p) + humain(.0012); G_.pose(grosse(v), t); coups.append(t)
    for p, v in cl:
        if a <= p < z and (m, p) not in FRAPPES: C_.pose(claire(v * R.uniform(.96, 1.)), quand(m, p) + .007 + humain(.0015), 1., .04)      # la caisse claire un rien en arrière
    for p, v in fa:
        if a <= p < z: C_.pose(fantome(v * R.uniform(.85, 1.15)), quand(m, p) + .003 + humain(.003), 1., .1)
    for p in range(a, z):
        if not aigu: break
        if p in ouv: H_.pose(cymbale(.62 * h, .115, 7000), quand(m, p) + humain(), 1., .3)
        elif p % 2 == 0 or R.random() < .3: H_.pose(cymbale(h * (.74 if p % 4 == 2 else .55 if p % 2 == 0 else .27) * R.uniform(.85, 1.1), R.uniform(.02, .03)), quand(m, p) + humain(), 1., .3)
        if tam and (p % 4 == 2 or p % 8 == 7): P_.pose(tambourin(R.uniform(.75, 1.)), quand(m, p) + humain(.003), .5, -.45)


def basse(m, c, a=0, z=16, v=1.):
    for e in L[c]:
        if a <= e[0] < z and ((m, e[0]) not in FRAPPES or e[0] == 0): BAS.pose(corde(e[1], e[2] * PAS * .97, e[3] * v, *e[4:]), quand(m, e[0]) + .004 + humain(.002))


def guitare(m, c, motif, a=0, z=16, large=False, v0=1.):
    for p, v, e in motif:
        if a <= p < z:
            for cote in (-1, 1): GUI.pose(gratte(AG[c], v * v0 * (1 if cote < 0 or large else .45), e, p % 2 == 0), quand(m, p) + humain(.003) + (.009 if cote > 0 else 0), 1., .78 * cote)


def mesure_(m, bat=None, bas=None, gui=None, motif=None, b=(0, 16), l=(0, 16), g=(0, 16), large=False, vb=1., vg=1., **q):
    if bat: batterie(m, *bat, a=b[0], z=b[1], **q)
    if bas: basse(m, bas, *l, v=vb)
    if gui: guitare(m, gui, motif, *g, large, vg)


def cuivres(t, notes, d, v=1., ou=None, **q):
    ou = ou or (CUD if dans(t, min(.12, d * PAS)) else CUI)      # sous la voix, le pupitre discret
    if ou is CUD: v = min(v, .7)
    for i, m in enumerate(notes):
        for j in (0, 1): ou.pose(souffleur(m, d * PAS, v, **q), t + abs(R.normal(0, .0045)), .5 * v, np.clip((-.62 if j else .62) * (.5 + .5 * i / max(1, len(notes) - 1)) * (-1) ** i, -1, 1))


def theme(m, de=0, jusque=16, vers=0, v=1., bas=False):
    """le thème, ou un morceau : ses pas de « de » à « jusque », posés à partir du pas « vers »"""
    for p, n, d in THEME:
        if de <= p < jusque:
            t = quand(m, p - de + vers); cuivres(t, [n - 12, n, n - 24] + ([n + 12] if p in (6, 8) else [n - 5 if n != 71 else 65]), d, v, glisse=1.6 if p == 6 else .6)
            if bas: BAS.pose(corde(n - 36 if n - 36 > 30 else n - 24, d * PAS, .9), t + .003)


def reponse(m, *notes, v=.95):
    """réponse des cuivres : (pas, accord ou note(s), durée en pas, chute)"""
    for p, n, d, ch in notes: cuivres(quand(m, p), AC[n] if isinstance(n, str) else [n - 12, n, {71: 62, 74: 67}.get(n, n - 5)], d, v, chute=ch)


def orgue(m, c, p0=0, d=16, v=1., enfle=False):
    """un orgue doux, haut-parleur qui tourne lentement : la respiration du film"""
    n = int((d * PAS + .35) * SR); t = tt(n); y = np.zeros((n, 2)); tour = .5 + .5 * np.sin(2 * np.pi * .83 * t + .7)
    for m_ in OR[c]:
        for k, a in ((1, 1.), (2, .5), (3, .28), (4, .16), (6, .06)):
            s = a * np.sin(2 * np.pi * hz(m_) * k * t + R.uniform(0, 6) + .5 * np.sin(2 * np.pi * .83 * t)); y[:, 0] += s * (.7 + .3 * tour); y[:, 1] += s * (1. - .3 * tour)
    e = np.minimum(1, t / .09) * np.clip((n / SR - t) / .3, 0, 1); e = e * (t / t[-1]) ** 1.2 if enfle else e; ORG.pose(fil(y, 150, 3400) * e[:, None] * .09 * v, quand(m, p0))


def frotte(t, src, gestes, g=1., pan=.15, image=None):
    SCR.pose(platine(src, gestes), t, g, pan)
    if image: PLATINES.append({"t": round(t, 3), "fin": round(t + sum(x[0] for x in gestes) * PAS, 3), "plan": image, "gestes": [list(x[:3]) for x in gestes]})


def voc(m, *notes, v=.75):
    for i, (p, n, d) in enumerate(notes): VOC.pose(tranche(n, d), quand(m, p), v, .35 * (-1) ** i)


def coup(m, p, plan, force, accord, d, bas):
    """un temps fort de l'image : grosse caisse, caisse claire, cymbale, cuivres ; sur l'incendie et la foule, seulement l'orchestre, sans cymbale ni grondement"""
    t = quand(m, p); sobre = plan in SOBRES; sous = dans(t, .2); G_.pose(grosse(.7 if sobre else 1.), t); coups.append(t)
    if not sobre:
        if force >= .65 or p: C_.pose(claire(.6 + .4 * force), t + .002, 1., .04)
        E_.pose(eclat(force * (.6 if sous else .95), .35 + .4 * force), t)
        if force >= .8: EFF.pose(impact(.55 * force), t)
    if bas: BAS.pose(corde(bas, 1.6 * PAS, .7 if sobre else .95), t + .003)
    if accord:
        n = AC[accord] + ([79] if accord == "G" and force >= .8 else []); cuivres(t, n if not sobre else n[:4], d, (.5 if sobre else min(1.05, .75 + .33 * force)))


def roulement(m, a, z, de=.35, a_=1., pas=.5):
    P = np.arange(a, z - .01, pas)
    for i, p in enumerate(P): u = i / max(1, len(P) - 1); C_.pose(claire(de + (a_ - de) * u) if i % 2 == 0 or u > .5 else fantome(.6), m * MES + p * PAS, 1., .1 * (-1) ** i)


# ---- les sons des platines : la voix du film, et nos propres cuivres
def mot(f, a=0., z=None):
    sr, x = wavfile.read(os.path.join(VOIX, "mots", f + ".wav")); assert sr == SR; x = x.astype(float) / 32768; x = x[int(a * sr):int(z * sr) if z else None]; return bord(x / np.abs(x).max(), .003, .01)
NANTES = mot("nantes", .02, .44); AN = mot("nantes", .09, .24); ET_SI = mot("et_si", .02, .42); LOIRE = mot("la_loire", .03, .54); TRAMS = mot("les_trams", .02, .48); DIRECT = mot("en_direct", .02, .52); F0 = hauteur(AN)
_c = Piste.__new__(Piste); _c.x = np.zeros((SR, 2), np.float32); [_c.pose(souffleur(m, 1.6 * PAS, 1.), .002) for m in AC["G"][1:]]; COUP = _c.x[:int(.36 * SR)].mean(1).astype(float); COUP /= np.abs(COUP).max()
GESTE = [(.5, 0, .5, 0), (.5, .5, 0, 0), (.5, 0, .55, 2), (.5, .55, 0, 0), (1., 0, .62, 3), (1., .62, 0, 2)]      # le geste de film_pro_effets.py : l'image suit la main
RETOUR = [(.5, .1, .7, 0), (.5, .7, .1, 0), (.5, .1, .8, 2), (1.35, 1., 0, 0)]                                 # le retour du disque, juste avant une relance
BEBE = [(.5, 0, .5, 0), (.5, .5, 0, 0)]

# ---- 0 à 7 : l'accroche, puis on entre dans la ville
mesure_(0, ([(0, 1.), (3, .8), (6, .75), (8, .95)], [(4, 1.), (12, 1.), (14, .55), (15, .75)], [(7, .3), (9, .25), (11, .3)]), ouv=(10,)); theme(0, bas=True); E_.pose(eclat(.55), 0); E_.pose(eclat(.65, .5), quand(0, 4)); EFF.pose(impact(.6), quand(0, 4))
frotte(quand(0, 12), NANTES, GESTE, image="chateau")
mesure_(1, A1, "G", "G", MOT, h=.85)
mesure_(2, A2, "g", "g", MOT, ouv=(14,), h=.85); reponse(2, (8, "G", .8, 0), (11, "G", .7, 0), (12, "G", 1.8, 5)); voc(2, (9, 67, .8), (10, 71, .8)); frotte(quand(2, 14), NANTES, BEBE + [(1., 0, .7, 2)], .7, -.3)
mesure_(3, A3, "k", "C", MOT2, ouv=(2,), h=.85); reponse(3, (13, 72, .7, 0), (14, 70, .8, 0)); voc(3, (15, 74, .7))
mesure_(4, A4, "G3", "G", MOT2, b=(0, 13), h=.9); reponse(4, (13, "G", .6, 0)); roulement(4, 14, 16, .5, .85)
mesure_(5, A5, "E2", "E", MOT3, b=(0, 5), l=(0, 6), h=.8); batterie(5, *A1, a=11, z=16, h=.9); basse(5, "E", 11)      # un trou autour du clic
mesure_(6, A2, "E", "E", MOT, h=.9); reponse(6, (6, "e", .7, 0), (1, 71, .6, 0)); frotte(quand(6, 2), COUP, BEBE, .75, -.3)
mesure_(7, ([(0, 1.), (3, .7), (11, .8)], [(4, 1.), (12, 1.)], [(6, .28), (10, .25)]), "C2", "C", MOT2, l=(0, 8), g=(0, 9), h=1., ouv=(14,)); theme(7, 0, 7, 8, bas=True); voc(7, (3, 74, .7), (5, 70, .7), (6, 72, .8))
# ---- 8 à 16 : la ville en direct
mesure_(8, B1, "G", "G", MOT, tam=True, h=.9, ouv=(14,)); cuivres(quand(8, 7), AC["G"][1:], .6, .8)
mesure_(9, A1, "E2", "E", MOT2, tam=True, h=.9); reponse(9, (13, 71, .6, 0))
mesure_(10, B2, "C", "C", MOT, tam=True, h=.9)
mesure_(11, A3, "G3", "G", MOT3, b=(0, 5), h=.85); reponse(11, (4, "g", .6, 0), (6, "g", .7, 0)); roulement(11, 5, 8, .35, .8); batterie(11, *B1, a=8, tam=True, h=.95); frotte(quand(11, 9), NANTES, [(1., 0, .5, 0), (.5, .5, .1, 0), (.5, .1, .55, 2), (.5, .55, 0, 0), (.5, 0, .5, 2), (1., .5, .05, 3)], .9, .25); reponse(11, (14, "g", 1.2, 4))      # la tour LU, sans voix : l'orchestre a la place
mesure_(12, A4, "E2", "E", MOT2, b=(0, 4), l=(0, 4), g=(0, 4)); batterie(12, *B1, a=8, h=.9); basse(12, "G", 9); guitare(12, "G", MOT, 8); reponse(12, (0, "E", .8, 0), (2, "E", .7, 0), (3, "C#", .6, 0))      # au pas 4, tout s'arrête et le disque repart en arrière
mesure_(13, B4, "k", "C", MOT2, ouv=(6,), h=.9); voc(13, (12, 74, .7), (13, 70, .7), (15, 76, .8)); E_.pose(eclat(1., .25)[:int(.6 * SR)][::-1] * .35, 14 * MES - .6)
mesure_(14, C1, "lC", "c", MOT4, h=.7); orgue(14, "C", v=.8)
mesure_(15, A5, "D2", "D", MOT3, h=.9); orgue(15, "D", 0, 8, .8); frotte(quand(15, 6), LOIRE, [(1., 0, .45, 0), (.5, .45, 0, 0), (.5, 0, .5, 2)], .75, -.25)
for i, (p, n) in enumerate(((8, 62), (10, 64), (12, 66), (13, 67), (14, 69), (15, 71))): cuivres(quand(15, p), [n - 12, n, n + 12], .9 if p < 13 else .7, .62 + .07 * i)      # la marche monte avec l'eau
mesure_(16, A2, "c", "c", MOT2, b=(0, 11), g=(0, 11)); roulement(16, 12, 16, .4, .8)
for p in (12, 13.333, 14.667): G_.pose(grosse(.85), 16 * MES + p * PAS); coups.append(16 * MES + p * PAS)
for p, n, k, d in ((12, "C", 36, 1.), (13.333, "C#", 37, 1.), (14.667, "D", 38, 1.25)): cuivres(16 * MES + p * PAS, AC[n], d, 1., CUI); BAS.pose(corde(k, 1.2 * PAS, .95), 16 * MES + p * PAS)
[VOC.pose(tranche(n, .3), 16 * MES + p * PAS, .5 + .03 * i, .4 * (-1) ** i) for i, (p, n) in enumerate(((12.5, 69), (13, 71), (13.33, 71), (13.67, 74), (14, 74), (14.25, 76), (14.5, 76), (14.75, 78), (15, 78), (15.25, 79)))]; EFF.pose(montee(.6, .9), 17 * MES - .6)
# ---- 17 : la coupure ; 18 à 23 : première relance, une réponse par question, jamais la même
frotte(17 * MES + 13 * PAS, NANTES, RETOUR, .9, image="questions"); [C_.pose(claire(v), 17 * MES + p * PAS) for p, v in ((13.5, .45), (14, .6), (15, .85), (15.5, .95))]; EFF.pose(eclat(1., .3)[:int(.75 * SR)][::-1] * .45, 18 * MES - .75)
mesure_(18, B1, "G", "G", MOT, tam=True, ouv=(14,), large=True); reponse(18, (11, "G", .7, 0), (12, "G", .8, 0), (14, "G", 1.5, 5)); frotte(quand(18, 1), COUP, BEBE, .85, -.3)
mesure_(19, B2, "E", "E", MOT, tam=True, ouv=(10,), large=True); reponse(19, (10, 71, .7, 0), (11, 74, .6, 0), (12, 76, 1.4, 0), (14, 74, .7, 0), (15, 71, .6, 0))
mesure_(20, B3, "C2", "C", MOT2, tam=True, large=True); frotte(quand(20, 10), COUP, BEBE + [(.5, 0, .5, 2), (.5, .5, 0, 0), (1., 0, .7, 3)], .9, .3); reponse(20, (14, "C", .8, 0), (15, "C#", .7, 0))
mesure_(21, B4, "D2", "D", MOT, tam=True, ouv=(6,), large=True); reponse(21, (12, "D", .7, 0), (13, "C", .6, 0), (14, "D", 1.6, 0))
mesure_(22, B1, "G3", "g", MOT2, tam=True, ouv=(10,), large=True); theme(22, 6, 16, 9, v=.95); voc(22, (15, 79, .7))
mesure_(23, B2, "D", "D", MOT, b=(0, 13), tam=True, large=True, g=(0, 13)); cuivres(quand(23, 12), AC["D"], 3.7, .9, CUI, gonfle=True); [C_.pose(claire(v), 23 * MES + p * PAS) for p, v in ((13.5, .5), (14, .7), (15, .85), (15.5, .95))]
# ---- 24 à 31 : la respiration ; l'orgue tient, la batterie marche deux fois moins vite, la trompette rejoue le thème en grand
mesure_(24, C1, "lE", "E", MOT4, h=.75); orgue(24, "E")
mesure_(25, C2, "lC", "c", MOT3, h=.75); orgue(25, "C"); [cuivres(quand(25, p), [n], d, .5, CUI) for p, n, d in ((9, 67, 1.6), (11, 65, .8), (12, 67, 1.4), (14, 70, 2.4))]
orgue(26, "G", v=1.1); basse(26, "lG", v=.8); guitare(26, "g", MOT4, v0=.7)
mesure_(27, C0, "lD", "D", MOT4, aigu=False, vb=.9); batterie(27, [], [], [], a=8, h=.6); orgue(27, "D"); [cuivres(quand(27, p), [n], d, .5, CUI) for p, n, d in ((10, 74, 1.7), (12, 72, .8), (13, 71, 2.4))]
mesure_(28, C3, "E2", "E", MOT3, h=.85, vb=.9); orgue(28, "E", v=.8)
mesure_(29, A4, "C", "C", MOT3, h=.8); orgue(29, "C", 0, 8, .8); voc(29, (6, 70, .7), (7, 72, .7), v=.5)
mesure_(30, A5, "g", "g", MOT3, h=.85); voc(30, (12, 74, .7), (13, 71, .7), (15, 67, .8), v=.6); cuivres(quand(30, 14), AC["g"][1:], .7, .7)
mesure_(31, C0, "p", h=.6); orgue(31, "E", v=.6)      # les cambriolages : rien ne monte
# ---- 32 : « Et si ? » ; 33 à 36 : la grande relance, un accent par plan
t = quand(32, 0); G_.pose(grosse(1.), t); C_.pose(claire(1.), t); coups.append(t); E_.pose(eclat(.8), t); EFF.pose(impact(.5), t); BAS.pose(corde(28, 1.8 * PAS, 1.), t); cuivres(t, AC["E"], 1.1, 1.05)
frotte(quand(32, 8), ET_SI, GESTE, 1.05, image="etsi"); frotte(32 * MES + 13 * PAS, ET_SI, RETOUR, .85, -.2, image="etsi"); [C_.pose(claire(v), 32 * MES + p * PAS) for p, v in ((13, .4), (13.5, .5), (14, .65), (14.5, .75), (15, .9), (15.5, 1.))]; [G_.pose(grosse(.8), 32 * MES + p * PAS) for p in (13, 14.5)]; EFF.pose(eclat(1., .3)[:int(.75 * SR)][::-1] * .5, 33 * MES - .75); EFF.pose(montee(.5, .6), 33 * MES - .5)
mesure_(33, B1, "G", "G", MOT, tam=True, ouv=(14,), large=True); cuivres(quand(33, 3), AC["G"], .8, 1.); cuivres(quand(33, 6), AC["G"][1:] + [77], .9, 1.05); frotte(quand(33, 1), COUP, [(.5, 0, .6, 0), (.5, .6, 0, 0)], .85, -.3); reponse(33, (13, "G", .6, 0))
mesure_(34, B2, "E", "E", MOT2, tam=True, ouv=(14,), large=True); reponse(34, (4, "E", .6, 0), (6, "E", .6, 0), (14, "E", .6, 0), v=.7)
mesure_(35, B3, "C", "C", MOT2, tam=True, ouv=(6,), large=True); reponse(35, (1, "C", .6, 0), v=.7)
mesure_(36, B4, "D", "D", MOT, vb=.8, b=(0, 13), tam=True, large=True, g=(0, 14)); cuivres(quand(36, 8), AC["D"], 7.6, .8, CUI, gonfle=True); [C_.pose(claire(v), 36 * MES + p * PAS) for p, v in ((13.5, .55), (14, .7), (14.5, .65), (15, .85), (15.5, .95))]
# ---- 37 à 41 : d'où viennent les choses, et la fin
t = quand(37, 0); G_.pose(grosse(1.), t); C_.pose(claire(1.), t); coups.append(t); E_.pose(eclat(.8), t); EFF.pose(impact(.5), t); BAS.pose(corde(31, 1.8 * PAS, 1.), t); cuivres(t, AC["G"] + [79], 1.4, 1.05)
batterie(37, [(8, .8)], [], [(11, .2), (15, .25)], a=8, h=.85); basse(37, "g", 9); BAS.pose(corde(31, 1.5 * PAS, .9), quand(37, 8))
for i, (m, p, n) in enumerate(((37, 12, 67), (38, 0, 71), (38, 4, 74), (38, 8, 79))):      # un petit coup par mot, une bande de l'image à chaque fois, de gauche à droite
    t = quand(m, p); G_.pose(grosse(.75), t); coups.append(t); C_.pose(fantome(.9), t, 1., -.5 + .33 * i); cuivres(t, [n - 12, n], .45, .7, CUD); BAS.pose(corde((31, 35, 38, 43)[i], 2.6 * PAS, .85), t); BAS.pose(corde((31, 35, 38, 43)[i] + (0 if i == 3 else 12), .7 * PAS, .55), t + 3 * PAS); GUI.pose(gratte([n, n + 12], .9, .15), t, 1., -.75 + .5 * i)
batterie(38, [], [], [(2, .2), (6, .24), (11, .24)], h=.9); basse(38, "c", 9, 12); reponse(38, (12, "C", .7, 0), (13, "C#", .7, 0), (14, "D", 1.2, 0)); C_.pose(claire(.8), quand(38, 12)); C_.pose(claire(.6), quand(38, 15)); batterie(38, [(14, .8)], [], [], a=14, aigu=False)
mesure_(39, A1, "G3", "G", MOT3, h=.75, vb=.9); orgue(39, "G", v=.8); cuivres(quand(39, 14), AC["D"][1:], 1.2, .8)
t = quand(40, 0); G_.pose(grosse(1.), t); C_.pose(claire(1.), t); coups.append(t); E_.pose(eclat(.8), t); EFF.pose(impact(.5), t); BAS.pose(corde(31, 2.6 * PAS, 1.), t); cuivres(t, AC["G"] + [79], 1.5, 1.05)
frotte(40 * MES + 11.6 * PAS, NANTES, [(.4, 0, .5, 0), (.5, .5, 0, 0), (.5, 0, .5, 2), (.5, .5, 0, 2), (.5, 0, .6, 0), (.5, .6, 0, 0), (1.4, 0, 1., 0)], .95); batterie(40, [(14, .7)], [(12, .9), (13, .4), (14, .7), (15, .95)], [], a=12); EFF.pose(eclat(1., .25)[:int(.6 * SR)][::-1] * .35, 41 * MES - .6)
DERNIER = 41 * MES + 8 * PAS; mesure_(41, ([(0, 1.), (3, .8), (6, .85)], [(4, 1.), (7, .85)], [(1, .2), (5, .28)]), "G", "G", MOT, b=(0, 8), l=(0, 7), g=(0, 8), tam=True, large=True); theme(41, 0, 8); E_.pose(eclat(.75), quand(41, 0)); voc(41, (1, 74, .7), (4, 71, .8), (5, 74, .7), (7, 79, .8))
G_.pose(grosse(1.), DERNIER); C_.pose(claire(1.), DERNIER); coups.append(DERNIER); E_.pose(eclat(.85), DERNIER); EFF.pose(impact(.5), DERNIER); BAS.pose(corde(31, 2.4 * PAS, 1.), DERNIER); cuivres(DERNIER, AC["G6"], 2.1, 1.1, CUI)
for c in COUPS: coup(*c)
for i, (n, a, z) in enumerate(x for x in TROUS if x[0] in ("quotidien", "journee", "maree", "chaleur")):      # réponses brèves entre deux groupes de mots, jamais dessus
    t = np.ceil((a - .02) / PAS) * PAS; d = min(z - .04 - t, .17); m, p = int(t // MES), round(t % MES / PAS)
    if d < .06 or (m, p) in FRAPPES: continue
    if i % 2: VOC.pose(tranche((74, 71, 77)[i // 2 % 3], d / PAS), t, .7, .3 * (-1) ** (i // 2))
    else: cuivres(t, AC[{8: "G", 9: "E", 10: "C", 13: "C", 14: "C", 24: "E", 25: "C"}.get(m, "G")][2:], d / PAS, .7, CUI)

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


for n, p in F.PLAN.items():
    e, q = p["entree"]; t = T[n]; d = q.get("duree", .45)
    if n in SOBRES: continue
    if e == "file": s = q.get("sens", "g"); w = .8 if s in "gd" else 0; souffle(t, .32, (600, 3600), w if s == "g" else -w, -w if s == "g" else w, .42)
    elif e == "plonge": souffle(t, .42, (300, 2600), 0, 0, .45)
    elif e == "balaye": souffle(t, .6, (400, 2200), -.5, .5, .3)
    elif e == "trait": souffle(t, .28, (1500, 5200), -.6, .6, .26)
    elif e == "fondu": souffle(t, .7, (350, 1500), 0, 0, .16)
    elif e == "laser": laser(t - .1)
    for k, a, q in p["accents"]:
        u = t + k * F.TEMPS
        if a == "clic": clic(u)
        elif a == "trait_au_milieu": souffle(u + .3, .45, (900, 3800), -.6, .6, .26)
        elif a == "verre_1": verre(u, 1320, .55, .10, -.4)
        elif a == "verre_2": verre(u, 880, .16, .11, .4)
        elif a == "barres": bois(u, 79, .22, -.3); bois(u + 2 * PAS, 67, .24, .3)
        elif a == "annee": bois(u, {2022: 71, 2024: 74, 2026: 79}[q["an"]], .22, {2022: -.4, 2024: 0., 2026: .4}[q["an"]])
        elif a == "bandes": pass      # la coupure suffit
clapot(T["maree"] + .2, F.FIN["maree"], .05); clapot(T["eau"] + .2, F.FIN["eau"], .04)

# ---------------------------------------------------------------- la musique : mêmes réglages que l'extrait, puis les coupures
def vide(p): x = p.x; p.x = None; return x


def recule(x, mil, cot, g=0., aigu=0.):
    if aigu: x = x + masque * (db(aigu) - 1) * fil(x, 4500, o=1)      # les cymbales laissent passer les s et les ch
    m, s = x.mean(1, keepdims=True), (x[:, :1] - x[:, 1:]) / 2; m2, s2 = cloche(m, 1700, mil, .55) * db(g), cloche(s, 1700, cot, .55) * db(g); m, s = m + masque * (m2 - m), s + masque * (s2 - s); return np.hstack([m + s, m - s])


masque = np.zeros(N + QUEUE)
for a, z in PHRASES.values(): masque[int((a - .12) * SR):int((z + .05) * SR)] = 1
masque = np.clip(sosfiltfilt(butter(1, 6, fs=SR, output="sos"), masque), 0, 1)[:, None]
COUPURES = [(17 * MES, 17 * MES + 12.9 * PAS, .006), (12 * MES + 4 * PAS, 12 * MES + 7.94 * PAS, .006), (32 * MES + 2 * PAS, 32 * MES + 7.94 * PAS, .1), (37 * MES + 1.6 * PAS, 37 * MES + 7.94 * PAS, .1), (40 * MES + 3.2 * PAS, 40 * MES + 11.5 * PAS, .11), (DERNIER + .62, D + 9, .11)]      # même les échos s'arrêtent ; seul le craquement du disque continue
RELIEF = [(0, 0.), (1, -2.2), (5, -2.4), (7, -1.2), (8, -1.4), (14, -2.6), (15, -1.4), (16, -.4), (18, .3), (24, -2.4), (26, -3.), (27, -2.4), (28, -1.8), (31, -3.), (32, 0.), (33, 1.8), (33.5, .4), (35.25, -1.2), (36.25, .6), (36.5, 1.), (37, 0.), (38, -.8), (39, -2.2), (40, 0.), (42, 0.)]      # niveau de chaque passage, en dB, à partir de la mesure indiquée
NIV = {"batterie": 0., "basse": -.5, "cuivres": 7., "guitare": 4., "orgue": 0., "scratch": 3., "voix": 5., "effets": 0., "bruitages": 0.}; NIV.update(json.loads(os.environ.get("NIV_A", "{}")))


def musique():
    E = vide(E_); bat = avec(vide(G_), salle(.22, 5000, graine=3), .05) + avec(.76 * vide(C_) + .62 * vide(H_) + .46 * vide(P_), salle(.34, 9500, graine=4), .17) + .2 * E
    para = chaud(bat, 1.8); para *= compresse(para, -30, 6, .004, .09)[:, None]      # compression parallèle : le grain des vieux breaks sans écraser les attaques
    bat = cloche(fil(chaud(bat + para, .75), 32, 13500, 1), 420, -2, .8); bat = cloche(bat, 5200, -1., .45); del para
    b = vide(BAS)[:, :1] * .5; creux = np.ones(len(b))
    for t in coups: i = int(t * SR); n = min(int(.13 * SR), len(b) - i); creux[i:i + n] = np.minimum(creux[i:i + n], 1 - .5 * np.exp(-tt(n) / .04) * np.minimum(1, tt(n) / .005))      # la basse s'efface sous la grosse caisse
    b = fil(chaud(b * compresse(b, -16, 3, .01, .12)[:, None], 1.9), 34, 3200); b = cloche(b, 95, 1.5, .9); grain = fil(np.tanh(9 * fil(b, 60, 900)), 240, 850, 3); grain = np.repeat(.65 * grain * creux[:, None], 2, 1); b = np.repeat(b * creux[:, None], 2, 1)      # le grain : ce qui fait entendre la basse sur un téléphone
    P = {"batterie": (recule(bat, -2.5, -1, aigu=-4.5) * .5 * db(NIV["batterie"])).astype(np.float32), "basse": ((b + grain * (1 - .45 * masque)) * .5 * db(NIV["basse"])).astype(np.float32)}; del bat, b, grain
    cui = chaud(vide(CUI) * .55 + vide(CUD) * .4, 1.35); cui = cloche(cloche(fil(cui, 90), 3000, 1.5, .8), 380, -1.5, .8); cui = avec(cui, salle(.85, 7500, .014, graine=6), .16); cui *= compresse(cui, -14, 2.5, .012, .12)[:, None]
    gui = fil(vide(GUI), 260, 6200); gui = cloche(cloche(gui, 1900, 1.5, 1.), 420, -1.5, 1); gui = chaud(gui * .5, 1.4); org = avec(chaud(vide(ORG), 1.2), salle(1.2, 5000, .02, graine=7), .2)
    P["melodie"] = (recule(cui, -4, -1, -.5) * .5 * db(NIV["cuivres"]) + recule(gui, -5, 0, 0) * .3 * db(NIV["guitare"]) + recule(org, -5, -1, -.5) * .5 * db(NIV["orgue"])).astype(np.float32); del cui, gui, org
    scr = cloche(avec(chaud(.6 * vide(SCR), 1.6), salle(.3, 8000, graine=8), .12), 1700, 2, .8); v = avec(chaud(.6 * vide(VOC), 1.3), salle(.6, 8000, .012, graine=9), .22); n8 = int(1.5 * PAS * SR); ech = np.zeros_like(v); ech[n8:, ::-1] = v[:-n8] * .3; v = v + fil(ech, 500, 5000)
    k = int(330 * D / 28.6); cr = np.zeros((N + QUEUE, 2)); i = R.integers(0, N, k); cr[i, R.integers(0, 2, k)] = R.standard_normal(k) * R.random(k) ** 3; cr = fil(np.clip(cr, -1, 1), 900, 5000) * .14 + .0009 * fil(R.standard_normal(cr.shape), 300, 6000)      # craquement, seul présent dans les silences
    P["effets"] = (scr * .4 * db(NIV["scratch"]) + v * .35 * db(NIV["voix"]) + vide(EFF) * .3 * db(NIV["effets"])).astype(np.float32); P["bruitages"] = (avec(vide(BRU), salle(.4, 7000, graine=10), .1) * .3 * db(NIV["bruitages"])).astype(np.float32); del scr, v
    g = np.ones(N + QUEUE); r = int(.006 * SR)
    for a, z, q in COUPURES: i, j, q = int(a * SR), min(int(z * SR), len(g)), int(q * SR); j = max(j, i + q); g[i:j] = 0; g[i:i + q] = np.cos(np.linspace(0, np.pi / 2, q)) ** 2; k = min(r, j - i - q); g[j - k:j] = np.linspace(0, 1, k) if z < D else 0
    arr = np.zeros(N + QUEUE)
    for m, v in RELIEF: arr[int(m * MES * SR):] = db(v)
    for m, p, n, *_ in COUPS:
        if m in (33, 34, 35) and n not in SOBRES and (m, p) != (33, 0): i = int(quand(m, p) * SR); arr[i - 960:i + 8640] *= db(1.6)      # chaque plan bref de la grande relance se détache
    arr = np.convolve(arr, np.ones(1920) / 1920, "same"); P = {k: x * (g * arr)[:, None].astype(np.float32) for k, x in P.items()}
    s = sum(P.values()); z = 12 * MES + 4 * PAS; n = int(4 * PAS * SR); u = np.linspace(0, 1, n); vit = 1.4 + 3.2 * u ** 1.5; q = z * SR - np.cumsum(vit); src = s[int((z - 3) * SR):int(z * SR)].astype(float); q -= int((z - 3) * SR); w = np.stack([np.interp(q, np.arange(len(src)), src[:, c]) for c in (0, 1)], 1); w = fil(w, 180, 7000) * (np.minimum(1, u / .02) * np.clip((1 - u) / .25, 0, 1) ** .6)[:, None] * .8; i = int(z * SR); P["effets"][i:i + n] += w.astype(np.float32); PLATINES.append({"t": round(z, 3), "fin": round(z + 4 * PAS, 3), "plan": "journee", "gestes": [[4, 1, 0]]})      # le disque repart vraiment en arrière : c'est notre propre musique, relue à l'envers et de plus en plus vite
    P["effets"] += (cr * .25).astype(np.float32); P = {k: x[:N] for k, x in P.items()}
    s = sum(P.values()).astype(float); k = compresse(s, -17, 1.8, .02, .16, fil(s, 90)) * db(1.5); _, l = plafonne(s * k[:, None], db(-1.4)); g = (k * l)[:, None].astype(np.float32); return {n: x * g for n, x in P.items()}


# ---------------------------------------------------------------- le mélange : les réglages de l'extrait
RECUL = {"batterie": -1., "basse": -1., "melodie": -2.5, "effets": -2., "bruitages": -3.}      # de combien chaque piste recule quand la voix parle (dB)
en_db = lambda x: 20 * np.log10(np.maximum(x, 1e-9)); NUES = ("questions", "jouer", "etsi")      # phrases à nu : une vraie salle autour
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
ETSI = 32 * MES + 4 * PAS      # « Et si ? » : la deuxième syllabe tombe sur le deuxième temps, entre le coup et les platines


def voix():
    """La voix, posée sur la grille, un peu tassée, éclaircie ; toutes les phrases au même niveau. Seuls les silences entre groupes de mots bougent."""
    def traite(s): s = fil(s, 80); s = cloche(cloche(cloche(s, 260, -2., 1.), 3000, 3.5, .7), 5200, 1.5, 1.); h = fil(s, 8000, o=1); s = (s + (db(2.5) - 1) * h) * db(16); s = s * tasse(s, -16, 3., .004, .09); return .82 * np.tanh(1.15 * s) / np.tanh(1.15)
    sec, long = np.zeros(N), np.zeros(N); X = {}
    for n in GROUPES: sr, x = wavfile.read(os.path.join(VOIX, n + ".wav")); assert sr == SR; X[n] = x.astype(float) / 32768
    u = lambda x: np.arange(len(x)) / SR; k = 1.04      # la voix du film est 4 % plus rapide que celle de l'extrait : les deux corrections se déplacent d'autant
    X["ouverture"] *= db(np.interp(u(X["ouverture"]), [.045 / k, .055 / k, .125 / k, .155 / k], [0, -10, -10, 0]))      # le V de « Voici », adouci : sinon la compression en fait un F
    X["quotidien"] *= db(np.interp(u(X["quotidien"]), [4.566 / k, 4.569 / k, 4.574 / k, 4.577 / k], [0, -6, -6, 0]))      # le K de « qu'il est », qui claquait plus fort que les voyelles
    X["etsi"] = ET_SI * .5; G = {**GROUPES, "etsi": [[0, len(ET_SI) / SR, .23]]}; P = {**PLACES, "etsi": [ETSI]}
    for n, x in X.items():
        y = traite(np.pad(x, (0, SR // 10))); g = db(-13.2 - lufs(y)); y = y * g; k = int(.006 * SR); niv[n] = round(float(en_db(g)), 1)
        for (a, z, f), t in zip(G[n], P[n]):
            i, e = int(a * SR), int(z * SR); w = y[i:e].copy(); w[:k] *= np.linspace(0, 1, k); w[-k:] *= np.linspace(1, 0, k); j = int(round((t - f + a) * SR)); w = w[:N - j]; sec[j:j + len(w)] += w
            if n in NUES: long[j:j + len(w)] += w
    st = lambda s: np.stack([s, s], 1); return st(sec) + db(-17) * fftconvolve(st(sec), echo(.35, 6000, 1), axes=0)[:N] + db(-15) * fftconvolve(st(long), echo(1.1, 5000, 2), axes=0)[:N]


def efface():
    """0 quand la voix se tait, 1 quand elle parle ; descend juste avant la phrase, remonte après, et reste en place entre deux groupes de mots : rien ne respire au rythme des syllabes."""
    e = np.zeros(N); t = np.arange(N) / SR
    for a, z in PHRASES.values(): i, j = max(0, int((a - .2) * SR)), min(N, int((z + .4) * SR)); e[i:j] = np.maximum(e[i:j], np.interp(t[i:j], [a - .13, a + .03, z - .10, z + .32], [0, 1, 1, 0], 0, 0))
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
    """accents.json : tout ce sur quoi l'image peut se caler, en secondes du film et en images (25 par seconde)."""
    x = mu.mean(1); L_ = [(0., "chateau", .9, "premier coup du thème"), (F.TEMPS, "chateau", .7, "caisse claire et cymbale : le titre tombe"), (32 * MES, "etsi", 1., "dernier coup avant le silence : « Et si… ? » s'affiche"), (37 * MES, "sources", 1., "arrêt net : la grande relance se referme"), (40 * MES, "jouer", 1., "arrêt net : le QR code"), (41 * MES, "jouer", .9, "le thème revient"), (DERNIER, "jouer", 1., "dernier coup")]
    L_ += [(quand(m, p), n, f, "accent de l'orchestre, sobre : aucun effet d'image" if n in SOBRES else "arrivée du plan") for m, p, n, f, *_ in COUPS] + [(16 * MES + p * PAS, "communes", f, f"marche de cuivres {i + 1} sur 3, vers la coupure") for i, (p, f) in enumerate(((12, .8), (13.333, .8), (14.667, .9)))]
    L_ += [(F.APPUIS["sources"][i + 1], "sources", .5, f"petit coup sur « {w} »") for i, w in enumerate(("mesuré", "calculé", "simulé", "déclaré"))]; L_.sort(); C = []
    for t, n, f, d in L_: a, s = attaque(x, t); C.append({"t": round(t, 3), "image": round(t * F.IPS, 2), "plan": n, "force": f, "fort": f >= .65 and n not in SOBRES, "entend_a": a, "saut_db": s, "effet_permis": n not in SOBRES, "quoi": d})
    S_ = [{"t": round(a, 3), "fin": round(min(z, D), 3), "plan": next(n for n in F.PLAN if F.DEBUT[n] <= a + 1e-6 < F.FIN[n])} for a, z, _ in sorted(COUPURES)]
    return {"lire": "Écrit par film_pro_son.py. t : temps exact, sur la grille ; image : numéro à 25 images par seconde ; entend_a : instant mesuré de l'attaque dans la musique finie ; saut_db : niveau des 80 ms qui suivent contre les 90 ms d'avant. fort : assez marqué pour un effet. Platines : gestes [durée en doubles croches, départ, arrivée], à donner tels quels à main() dans film_pro_effets.py, à partir de t. Silences : la musique se tait, la voix peut parler.",
            "duree": D, "ips": F.IPS, "temps": F.TEMPS, "mesure": MES, "accents": C, "platines": sorted(PLATINES, key=lambda p: p["t"]), "silences": S_, "grands_moments": {"coupure_1": 17 * MES, "relance_1": 18 * MES, "coupure_2": 32 * MES, "et_si_dit": round(ETSI, 3), "grande_relance": 33 * MES, "arret": 37 * MES, "arret_final": 40 * MES, "dernier_coup": DERNIER}, "voix": {n: [round(a, 3), round(z, 3)] for n, (a, z) in PHRASES.items()}}


def ressemble(mu):
    """Ressemblance de chaque mesure avec la suivante (1 = identiques) : énergie par bande et par tranche de 25 ms."""
    x = mu.mean(1); n = int(MES * SR); w = SR // 40; Q = []
    for m in range(42):
        y = x[m * n:(m + 1) * n]; S_ = np.abs(np.fft.rfft(y[:len(y) // w * w].reshape(-1, w) * np.hanning(w))); f = np.fft.rfftfreq(w, 1 / SR); b = np.geomspace(40, 12000, 15); E = np.log(np.stack([S_[:, (f >= a) & (f < z)].sum(1) if ((f >= a) & (f < z)).any() else S_[:, 1] for a, z in zip(b, b[1:])], 1) + 1e-2); Q.append((E - E.mean(0)).ravel())
    return [round(float(a @ b / np.sqrt((a @ a) * (b @ b) + 1e-9)), 2) for a, b in zip(Q, Q[1:])]


def heure(t): return f"00:{int(t) // 60:02d}:{t % 60:06.3f}".replace(".", ",")


if __name__ == "__main__":
    A_ = [a for a in sys.argv[1:] if not a.startswith("--")]; sortie = A_[0] if A_ else os.path.join(ATELIER, "son_final.wav"); base = sortie[:-4]; niv = {}; dossier = os.path.dirname(os.path.abspath(sortie))
    M = musique(); e = efface(); bru = M["bruitages"].copy(); mu = sum(x * db(RECUL[k] * e) for k, x in M.items()); M.clear()
    m = mu.mean(1, keepdims=True); c = m
    for f, g, q in ((210, -1., .9), (500, -1., .8), (1700, -2., .8), (3100, -2.5, .7)): c = cloche(c, f, g, q)
    mu = mu + e * (c - m); vx = voix(); fin = np.ones(N); k = int(.03 * SR); fin[-k:] = np.linspace(1, 0, k) ** 2; fin[:48] = np.linspace(0, 1, 48); mu, vx = mu * fin[:, None], vx * fin[:, None]; g = 1.      # au centre, la place exacte des consonnes
    for _ in range(3): y, l = plafonne((mu + vx) * g, db(-1.6)); g *= db(-14. - lufs(y))
    y, l = plafonne((mu + vx) * g, db(-1.6)); G = (g * l)[:, None]; ecrit = lambda f, x: wavfile.write(f, SR, np.round(x * 32767 + np.random.default_rng(3).triangular(-1, 0, 1, x.shape)).clip(-32768, 32767).astype(np.int16)); ecrit(sortie, y); vx, mu = vx * G, mu * G
    if "--pistes" in sys.argv: ecrit(base + "_musique.wav", mu); ecrit(base + "_voix.wav", vx); ecrit(base + "_bruitages.wav", bru * G)
    TX = {q["nom"]: q for q in F.textes()["phrases"]}; json.dump(accents(mu), open(os.path.join(dossier, "accents.json"), "w"), ensure_ascii=False, indent=1)
    S_ = sorted([(a, z, TX[n]["sous_titre"]) for n, (a, z) in PHRASES.items()] + [(ETSI - .2, ETSI + .6, "Et si… ?")])
    with open(base + ".srt", "w", encoding="utf8") as f:
        for i, (a, z, x) in enumerate(S_): f.write(f"{i + 1}\n{heure(a)} --> {heure(min(max(z + .15, a + 1.2), S_[i + 1][0] - .04 if i + 1 < len(S_) else D))}\n{x}\n\n")
    K = pondere(y); Km = pondere(mu); n5 = SR // 2; nv = lambda K, a, z: round(float(-.691 + 10 * np.log10((K[int(a * SR):int(z * SR)] ** 2).sum(1).mean() + 1e-9)), 1); s = ressemble(mu)
    J = {"duree": len(y) / SR, **ebu(sortie), "plafond_db": round(float(en_db(l.min())), 1), "plafond_part_1db": round(float(100 * (l < .891).mean()), 1), "phrases": {n: {"de": round(a, 2), "a": round(z, 2), "decalage": round(a - F.VOIX[n], 3), "voix_lufs": round(lufs(vx[int(a * SR):int(z * SR)]), 1), "musique_lufs": round(lufs(mu[int(a * SR):int(z * SR)]), 1)} for n, (a, z) in PHRASES.items()}, "rapports": rapports(vx, mu), "gain_phrases": niv,
         "musique_par_mesure": [nv(Km, i * MES, (i + 1) * MES) for i in range(42)], "mesures_voisines": s, "coupure_1_db": round(float(en_db(np.abs(mu[int((17 * MES + .03) * SR):int((17 * MES + 1.8) * SR)]).max())), 1), "repli_mono_db": round(lufs(np.repeat(y.mean(1)[:, None], 2, 1)) - lufs(y), 1), "fin_db": round(float(en_db(np.abs(y[-480:]).max())), 1)}
    if "--ecoute" in sys.argv:
        del K, Km; O = module("m", os.path.join(ATELIER, "son", "voix", "outils", "mesures.py")).Oreille(); J["entendu"] = {}; J["musique_seule"] = []
        for n, (a, z) in PHRASES.items(): i, j = max(0, int((a - .15) * SR)), int((z + .1) * SR); J["entendu"][n] = {"ecrit": TX[n]["texte"], "melange": O(SR, y[i:j].mean(1))[0], "musique_plus_4dB": O(SR, (vx[i:j] + mu[i:j] * db(4)).mean(1))[0]}
        for a in range(0, int(D), 25): J["musique_seule"].append(O(SR, mu[a * SR:(a + 25) * SR].mean(1).astype(float))[0]); J.setdefault("film_entier", []).append(O(SR, y[a * SR:(a + 27) * SR].mean(1))[0])
    json.dump(J, open(base + "_mesures.json", "w"), ensure_ascii=False, indent=1); print(json.dumps(J, ensure_ascii=False))
