"""Effets de cinéma pour « Nantes, jumeau numérique 3D », calés sur la musique A (100 à la minute : un temps = 0,6 s = 15 images).

  .venv/bin/python -I cartes/jumeau/film_pro_effets.py [image.jpg]      mesure le temps de calcul de chaque effet

MODE D'EMPLOI. Chaque effet reçoit une image 1920 x 1080 (tableau uint8 ou float32, ou image PIL) et rend un tableau uint8 ; flottant(x) le rend pour pose().
  dt = secondes depuis la coupe ou le coup ; négatif avant. Hors de sa fenêtre, un effet rend l'image telle quelle.
  Toujours sur le décor, AVANT les étiquettes, les phrases et la mention « Simulation » : rien de ce qui se lit ne bouge ni ne se cache.
  Les passages reçoivent A (avant) et B (après) pendant toute leur fenêtre ; le plus fort du mouvement tombe sur dt = 0, à poser sur un temps fort.
  Au plus un passage et un coup par temps ; une fois sur deux, une coupe sèche sur le temps fait mieux. Eclairs() contrôle le film fini (3 ms par image, compte un peu trop plutôt que pas assez).
  Les champs de balaye() se calculent une fois par passage (12 à 27 ms). Essais : data/jumeau/atelier/film/essais/ (effets_planche.jpg, effets_essai.mp4, essai.py).

NOTICE, une ligne par effet ; en tête, le temps de calcul par image 1920 x 1080 (un processus, Mac 10 cœurs, 30 décembre 2026)
      20 ms  file(A, B, dt, .4, "g")            passage filé : la caméra pivote d'un coup de A vers B, avec le vrai flou du mouvement ; "g", "d", "h", "b".
      62 ms  plonge(A, B, dt, .48, centre)      zoom à travers la coupe : on fonce dans A, on arrive dans B ; centre = le point visé (0 à 1).
      30 ms  zoom_frappe(x, dt, .07)            le cadre saute de 7 % sur le temps puis revient en un tiers de seconde ; pour le « boum », pas à chaque temps.
      25 ms  a_coup(x, dt, 9)                   secousse légère, 9 pixels, éteinte en un quart de seconde ; jamais sur la foule ni sur l'incendie.
    7-15 ms  Vitesse([(t, v)…], depart)         ralenti et accélération : donne la seconde de la prise à lire ; lit_flou() mélange les images. Sous 0,5, tourner la prise au ralenti.
  58-110 ms  mosaique(images, dt, etapes)       l'écran se découpe en 2, 3, 4, 6 ou 9 sur les temps, puis une case remplit l'écran ; cases() dit où poser les étiquettes.
      27 ms  bandes_inclinees(images, dt, .15)  écran partagé en bandes penchées qui tombent l'une après l'autre, à la double croche.
      16 ms  balaye(A, B, dt, champ, .8)        B arrive en suivant une forme de A : champ_ciel (derrière les toits), champ_forme (autour d'un monument), champ_clair (lumières).
      82 ms  perce(A, B, dt, masque, centre)    une silhouette de A (tour, flèche) devient une fenêtre sur B et grandit jusqu'à remplir l'écran.
      32 ms  Titre(texte, taille, x, y).frappe  le titre tombe en place en trois images et demie, puis avance très lentement ; net dès 0,14 s.
       6 ms  decale(x, px)                      rouge et bleu écartés de px pixels (9 suffisent, 12 au plus) ; avec main(dt, GESTE)[1], suit le scratch de la musique, à l'image près.
       0 ms  main(dt, GESTE, .3)                aller-retour de platine : le décalage à ajouter à la seconde de la prise ; mêmes gestes que platine() dans musique_a.py.
      27 ms  halo(x, .3)                        lumière douce autour des parties claires ; .15 à .35, jamais sur les cartes.
      11 ms  etalonne(x, .6)                    contraste, ombres un peu bleues, lumières un peu chaudes ; .3 la nuit, sinon les toits se bouchent ; carte=True ne touche pas aux teintes, pour que les légendes restent justes.
       3 ms  bandes(x, k, 2.39)                 bandes noires qui se ferment (k de 0 à 1) ; 2.39 sans étiquette à l'écran, 1.9 au plus avec.
"""
import math, os, sys, time
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

L, H, IPS, TEMPS = 1920, 1080, 25, .6; NUIT = (11, 20, 30); BIL, BIC = Image.BILINEAR, Image.BICUBIC


# ---------------------------------------------------------------- petites choses
def pil(x):
    if isinstance(x, Image.Image): return x if x.mode == "RGB" else x.convert("RGB")
    return Image.fromarray(x if x.dtype == np.uint8 else np.clip(x, 0, 255).astype(np.uint8))
def rend(im): return np.array(im)
def flottant(x): return np.asarray(x).astype(np.float32)
def borne(u): return min(1., max(0., u))
def lisse(u): u = borne(u); return u * u * (3 - 2 * u)
def freine(u, p=3): return 1 - (1 - borne(u)) ** p                          # part vite, se pose doucement
def fuse(u): u = borne(u); return u * u * u * (u * (6 * u - 15) + 10)        # doux aux deux bouts, très rapide au milieu


def depuis(t, coups):
    """Secondes écoulées depuis le dernier coup de la liste, pour enchaîner zoom_frappe et a_coup ; -1 avant le premier."""
    return min((t - c for c in coups if t >= c - 1e-6), default=-1.)


def cadre(im, z=1., dx=0., dy=0., centre=(.5, .5), filtre=BIC):
    """Recadre en une seule fois : z = grossissement (1 au moins), dx et dy en pixels de l'image rendue. Le cadre ne sort jamais de l'image."""
    w, h = im.width / z, im.height / z; a = min(im.width - w, max(0, centre[0] * (im.width - w) - dx / z)); b = min(im.height - h, max(0, centre[1] * (im.height - h) - dy / z))
    return im if z <= 1 and im.size == (L, H) else im.resize((L, H), filtre, box=(a, b, a + w, b + h))


def flou_radial(im, s, centre=(.5, .5)):
    """Le flou d'un zoom : l'image grossie de 1 à s pendant la pose, en seize positions pour le prix de quatre."""
    if s < 1.004: return im
    for q in (.5, .25, .125, .0625): im = Image.blend(im, cadre(im, s ** q, centre=centre, filtre=BIL), .5)
    return im


# ---------------------------------------------------------------- passages d'un plan à l'autre
def file(A, B, dt, duree=.4, sens="g"):
    """Les deux images sont côte à côte et la caméra passe de l'une à l'autre. Le flou est la distance parcourue pendant une image."""
    u = dt / duree + .5
    if u <= 0: return rend(pil(A))
    if u >= 1: return rend(pil(B))
    C, vertical = (L, H)["hb".count(sens)], sens in "hb"; p = fuse(u); v = (fuse(u + .5 / IPS / duree) - fuse(u - .5 / IPS / duree)) * C; d = round(p * C); m = min(int(v / 2) + 2, C // 3); A, B = pil(A), pil(B); s = 1 if sens in "gh" else -1
    # une bande un peu plus large que l'écran, pour que le flou trouve de la matière aux bords ; au-delà des images, leur miroir
    T = Image.new("RGB", (L, H + 2 * m) if vertical else (L + 2 * m, H)); O = [(-s * d, A), (s * C - s * d, B)]
    mA, mB = [i.transpose(Image.FLIP_TOP_BOTTOM if vertical else Image.FLIP_LEFT_RIGHT) if m > 2 else i for i in (A, B)]; O = [(-s * d - s * C, mA), (2 * s * C - s * d, mB)] + O
    for o, im in O:
        if -C - m < o < C + m: T.paste(im, (0, o + m) if vertical else (o + m, 0))
    if v > 3: T = T.filter(ImageFilter.BoxBlur((0, v * .42) if vertical else (v * .42, 0)))
    return rend(T.crop((0, m, L, m + H) if vertical else (m, 0, m + L, H)))


def plonge(A, B, dt, duree=.48, centre=(.5, .5), force=1.9):
    """On fonce dans A ; à la coupe, B est vu d'un peu trop loin et finit d'avancer. Le mouvement ne s'arrête jamais : c'est lui qui cache la coupe."""
    u = dt / duree + .5
    if u <= 0: return rend(pil(A))
    if u >= 1: return rend(pil(B))
    p = lambda u: fuse(u); v = force ** (p(u + .5 / IPS / duree) - p(u - .5 / IPS / duree))
    if dt < 0: return rend(flou_radial(cadre(pil(A), force ** p(u), centre=centre, filtre=BIL), v, centre))
    z = force ** (p(u) - 1); B = pil(B); m = math.ceil((1 / z - 1) / 2 * L) + 2; n = math.ceil(m * H / L)      # z < 1 : autour de B, son miroir
    if m > 2:
        T = Image.new("RGB", (L + 2 * m, H + 2 * n)); g, h = B.transpose(Image.FLIP_LEFT_RIGHT), B.transpose(Image.FLIP_TOP_BOTTOM); r = B.transpose(Image.ROTATE_180)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1): T.paste((B, g, h, r)[(i != 0) + 2 * (j != 0)], (m + i * L, n + j * H))
        w, k = L / z, H / z; B = T.resize((L, H), BIL, box=(m + L / 2 - w / 2, n + H / 2 - k / 2, m + L / 2 + w / 2, n + H / 2 + k / 2))
    return rend(flou_radial(B, v))


# ---------------------------------------------------------------- coups sur un temps
def onde_zoom(dt, force=.07, duree=.36): return 1. if not 0 <= dt < duree else 1 + force * (1 - freine(dt / duree, 2.6))
def onde_a_coup(dt, force=9., duree=.28):
    if not 0 <= dt < duree: return 0., 0.
    k = (1 - dt / duree) ** 2; return force * .45 * k * math.sin(2 * math.pi * 8.3 * dt + .9), force * k * math.cos(2 * math.pi * 6.1 * dt)


def zoom_frappe(x, dt, force=.07, duree=.36, centre=(.5, .5), secousse=0.):
    """Zoom sur le temps ; secousse > 0 y ajoute l'à-coup sans recalculer deux fois l'image."""
    z = onde_zoom(dt, force, duree); dx, dy = onde_a_coup(dt, secousse) if secousse else (0., 0.)
    if z <= 1 and not (dx or dy): return rend(pil(x))
    im = cadre(pil(x), max(z, 1 + 2.2 * max(abs(dx), abs(dy)) / H), dx, dy, centre); return rend(flou_radial(im, 1 + force * .55, centre) if dt < .5 / IPS else im)


def a_coup(x, dt, force=9., duree=.28):
    dx, dy = onde_a_coup(dt, force, duree)
    if not (dx or dy): return rend(pil(x))
    return rend(cadre(pil(x), 1 + 2.2 * force * (1 - dt / duree) ** 2 / H, dx, dy))


# ---------------------------------------------------------------- le temps de la prise
class Vitesse:
    """points : [(seconde du film, vitesse)…], 1 = normale, .3 = ralenti, 4 = accéléré ; entre deux points la vitesse change en douceur.
    V(t) = seconde de la prise à lire ; V.v(t) = vitesse à cet instant ; V.fin = seconde de la prise atteinte au dernier point, pour savoir combien tourner."""
    def __init__(self, points, depart=0.):
        self.T, self.V = zip(*points); self.t = np.arange(self.T[0], self.T[-1] + .0005, .001); v = np.array([self.v(t) for t in self.t]); self.p = depart + np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2) * .001]; self.fin = float(self.p[-1])
    def v(self, t):
        if t <= self.T[0]: return self.V[0]
        if t >= self.T[-1]: return self.V[-1]
        i = int(np.searchsorted(self.T, t, "right")) - 1; k = lisse((t - self.T[i]) / (self.T[i + 1] - self.T[i])); return self.V[i] * (1 - k) + self.V[i + 1] * k
    def __call__(self, t):
        if t < self.T[0]: return float(self.p[0] + (t - self.T[0]) * self.V[0])
        if t > self.T[-1]: return self.fin + (t - self.T[-1]) * self.V[-1]
        return float(np.interp(t, self.t, self.p))


def lit_flou(lit, s, v=1., pose=.55):
    """L'image de la prise à la seconde s ; lit(i) rend l'image n° i. En accéléré, moyenne des images traversées pendant la pose : c'est le flou de mouvement. Au ralenti, mélange des deux voisines."""
    k = max(0., s * IPS); v = abs(v)
    if v > 1.6:
        n = min(8, max(2, round(v * pose) + 1)); return rend(moyenne([pil(lit(int(round(k + v * pose * (j / (n - 1) - .5) if k > v else k + j * v * pose / (n - 1))))) for j in range(n)]))
    i, f = int(k + 1e-6), k - int(k + 1e-6); return rend(pil(lit(i)) if f < .06 else pil(lit(i + 1)) if f > .94 else Image.blend(pil(lit(i)), pil(lit(i + 1)), f))


def moyenne(I):
    x = I[0]
    for i, im in enumerate(I[1:], 1): x = Image.blend(x, im, 1 / (i + 1))
    return x


# un pas = une double croche = 0,15 s. (durée en pas, départ, arrivée) : les gestes écrits dans musique_a.py, sans les coupes du curseur.
GESTE = [(.5, 0, .5), (.5, .5, 0), (.5, 0, .55), (.5, .55, 0), (1., 0, .62), (1., .62, 0)]      # quatre doubles croches, revient à son point de départ
RETOUR = [(.5, .1, .7), (.5, .7, .1), (.5, .1, .8), (1.35, 1., 0.)]                              # le retour du disque, juste avant la relance (mesure 5, pas 13)


def main(dt, gestes=GESTE, ampl=.3):
    """La main sur le disque : (décalage à ajouter à la seconde de la prise, vitesse de la main de -1 à 1). ampl = secondes de prise pour tout le disque."""
    t = dt / (TEMPS / 4)
    if t < 0: return 0., 0.
    for d, a, z in gestes:
        if t < d: u = t / d; return ampl * (a + (z - a) * (u - math.sin(2 * math.pi * u) / 2 / math.pi * .75)), max(-1., min(1., (z - a) / d * (1 - .75 * math.cos(2 * math.pi * u)) / 1.75))
        t -= d
    return 0., 0.


def decale(x, px, vertical=False):
    """Rouge d'un côté, bleu de l'autre, vert en place : le regard garde l'image nette."""
    p = int(round(max(-12, min(12, px)))); x = rend(pil(x))
    if not p: return x
    q = abs(p); y = x.copy(); a, b = (0, 2) if p > 0 else (2, 0)
    if vertical: y[q:, :, a] = x[:-q, :, a]; y[:-q, :, b] = x[q:, :, b]
    else: y[:, q:, a] = x[:, :-q, a]; y[:, :-q, b] = x[:, q:, b]
    return y


# ---------------------------------------------------------------- plusieurs images à la fois
# L'ordre des cases fait que chacune garde sa place d'un découpage au suivant : rien ne saute, l'écran se resserre.
_c = lambda n, i, m, j: (i / n, j / m, 1 / n, 1 / m)
CASES = {1: [_c(1, 0, 1, 0)], 2: [_c(2, 0, 1, 0), _c(2, 1, 1, 0)], 3: [_c(3, i, 1, 0) for i in range(3)], 4: [_c(2, 0, 2, 0), _c(2, 1, 2, 0), _c(2, 0, 2, 1), _c(2, 1, 2, 1)]}
CASES[6] = [_c(3, 0, 2, 0), _c(3, 1, 2, 0), _c(3, 0, 2, 1), _c(3, 1, 2, 1), _c(3, 2, 2, 0), _c(3, 2, 2, 1)]; CASES[9] = [_c(3, 0, 3, 0), _c(3, 1, 3, 0), _c(3, 0, 3, 1), _c(3, 1, 3, 1), _c(3, 2, 3, 0), _c(3, 2, 3, 1), _c(3, 0, 3, 2), _c(3, 1, 3, 2), _c(3, 2, 3, 2)]


def cases(dt, etapes, duree=.24):
    """Où est chaque case à l'instant dt : [(numéro d'image, x0, y0, x1, y1)…] en pixels, dans l'ordre où on les pose.
    etapes : [(seconde, 1, 2, 3, 4, 6 ou 9)…] ; ("=", k) à la place du nombre : la case k remplit l'écran."""
    j = max([i for i, (t, _) in enumerate(etapes) if t <= dt + 1e-6], default=0); n = etapes[j][1]; k = freine((dt - etapes[j][0]) / duree, 3.2) if j else 1.; av = etapes[j - 1][1] if j else n; px = lambda r: (round(r[0] * L), round(r[1] * H), round((r[0] + r[2]) * L), round((r[1] + r[3]) * H))
    if isinstance(av, tuple): R0 = {av[1]: CASES[1][0]}
    else: R0 = dict(enumerate(CASES[av]))
    if isinstance(n, tuple):
        if k >= 1: return [(n[1], 0, 0, L, H)]
        r = R0[n[1]]; return [(i, *px(q)) for i, q in R0.items() if i != n[1]] + [(n[1], *px([a + (b - a) * k for a, b in zip(r, CASES[1][0])]))]
    R1 = CASES[n]; S = []
    for i, b in enumerate(R1):
        a = R0.get(i) or ((1., b[1], 0., b[3]) if b[0] + b[2] > .99 and b[0] > 0 and (b[1] == 0 or av in (4, 6) and n == 6) else (b[0], 1., b[2], 0.)); S.append((i, *px([p + (q - p) * k for p, q in zip(a, b)])))
    return S


def remplit(im, w, h, foyer=(.5, .5), z=1.):
    """Coupe dans l'image la plus grande fenêtre de la forme demandée, autour du foyer, et la met à la taille."""
    s = max(w / im.width, h / im.height) * z; a, b = w / s, h / s; x, y = min(im.width - a, max(0, foyer[0] * im.width - a / 2)), min(im.height - b, max(0, foyer[1] * im.height - b / 2)); return im.resize((w, h), BIL if s > .7 else BIC, box=(x, y, x + a, y + b), reducing_gap=2.)


def mosaique(images, dt, etapes, foyers=None, trait=4, couleur=(255, 255, 255), duree=.24):
    """images : une liste, ou une fonction k -> image pour ne lire que les cases visibles. foyers : le point à garder dans chaque case (0 à 1)."""
    T = Image.new("RGB", (L, H), NUIT); d = ImageDraw.Draw(T); lit = images if callable(images) else images.__getitem__; e = trait // 2
    for i, x0, y0, x1, y1 in cases(dt, etapes, duree):
        if x1 - x0 < 3 or y1 - y0 < 3: continue
        T.paste(remplit(pil(lit(i)), x1 - x0, y1 - y0, foyers[i] if foyers else (.5, .5)), (x0, y0))
        if trait: [d.rectangle(r, fill=couleur) for r, v in (((x0 - e, y0, x0 + e - 1, y1), x0 > 0), ((x1 - e, y0, x1 + e - 1, y1), x1 < L), ((x0 - e, y0 - e, x1 + e - 1, y0 + e - 1), y0 > 0), ((x0 - e, y1 - e, x1 + e - 1, y1 + e - 1), y1 < H)) if v]
    return rend(T)


_BANDES = {}
def _bande(n, i, pente, trait):
    """Le pochoir d'une bande penchée et de son filet, une fois pour toutes."""
    if (n, i, pente, trait) not in _BANDES:
        g = lambda j, y: (-9 * L if j == 0 else 9 * L if j == n else j * L / n) + pente * (H / 2 - y) * (0 < j < n); P = [(g(i, 0), 0), (g(i + 1, 0), 0), (g(i + 1, H), H), (g(i, H), H)]; x0, x1 = max(0, math.floor(min(p[0] for p in P))), min(L, math.ceil(max(p[0] for p in P)))
        m = Image.new("L", ((x1 - x0) * 2, H * 2)); ImageDraw.Draw(m).polygon([((x - x0) * 2, y * 2) for x, y in P], fill=255); f = Image.new("L", m.size); d = ImageDraw.Draw(f)
        for a, b, v in ((P[0], P[3], i > 0), (P[1], P[2], i < n - 1)):
            if v: d.line([((a[0] - x0) * 2, a[1] * 2), ((b[0] - x0) * 2, b[1] * 2)], fill=255, width=trait * 2)
        r = lambda q: q.resize((x1 - x0, H), Image.LANCZOS); _BANDES[(n, i, pente, trait)] = x0, x1, r(m), r(f)
    return _BANDES[(n, i, pente, trait)]


def bandes_inclinees(images, dt, pas=.15, fond=None, foyers=None, pente=.16, duree=.22, trait=4, depart=0):
    """Les bandes tombent l'une du haut, la suivante du bas, une par pas ; dessous, fond (le plan d'avant). images : liste, ou (fonction, nombre)."""
    lit, n = (images.__getitem__, len(images)) if isinstance(images, list) else images; T = pil(fond).copy() if fond is not None else Image.new("RGB", (L, H), NUIT)
    for i in range(n):
        u = (dt - i * pas) / duree
        if u < 0: continue
        k = freine(u, 3.4); v = (freine(u + .5 / IPS / duree, 3.4) - freine(u - .5 / IPS / duree, 3.4)) * H if u < 1 else 0; y = round((k - 1) * H * (1 if (i + depart) % 2 == 0 else -1)); x0, x1, m, f = _bande(n, i, pente, trait); b = remplit(pil(lit(i)), x1 - x0, H, foyers[i] if foyers else (.5, .5))
        if v > 6: b = b.filter(ImageFilter.BoxBlur((0, v * .35)))
        b.paste((255, 255, 255), (0, 0), f); T.paste(b, (x0, y), m)
    return rend(T)


# ---------------------------------------------------------------- balayer par une forme de la scène
# Un champ dit dans quel ordre l'image d'arrivée gagne l'écran : 0 d'abord, 1 à la fin. À calculer une fois par passage, sur la dernière image de A.
def champ_ciel(A, devant=None, tol=5):
    """B se lève derrière les toits : le ciel d'abord, puis la ville du fond vers l'avant. devant : masque (H, L) de ce qui reste le plus longtemps, un monument."""
    from scipy import ndimage as nd
    g = np.asarray(pil(A).convert("L").reduce(4).filter(ImageFilter.GaussianBlur(1))).astype(np.float32); plat = (np.abs(np.gradient(g, axis=0)) < tol) & (np.abs(np.gradient(g, axis=1)) < tol); e, _ = nd.label(plat); ciel = np.isin(e, np.unique(e[0][e[0] > 0])); ciel = nd.binary_opening(np.cumprod(ciel, 0).astype(bool), iterations=2)
    d = nd.distance_transform_edt(~ciel); h, w = g.shape; y = np.arange(h)[:, None] / h; c = np.where(ciel, .16 * y / max(.05, y[ciel.any(1)].max() if ciel.any() else 1), .2 + .8 * d / max(1, d.max())); return _champ(c, devant)


def champ_forme(masque, dehors=True):
    """B arrive du bord de l'écran vers le monument, dont la silhouette reste seule un instant (dehors=True), ou part de lui (False)."""
    from scipy import ndimage as nd
    m = np.asarray(Image.fromarray(np.asarray(masque, bool).astype(np.uint8) * 255).reduce(4)) > 127; d = nd.distance_transform_edt(~m); c = d / d.max(); return _champ(.72 * (1 - c) if dehors else .25 + .75 * c, masque if dehors else None, 0. if not dehors else 1., None if dehors else m)


def champ_clair(A, sombre_d_abord=False):
    """Les parties claires s'ouvrent d'abord : lampadaires, soleil, reflets. À jouer très doux : balaye(…, doux=.6, lisere=0), sinon cela fait des taches."""
    g = np.asarray(pil(A).convert("L").reduce(4).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32); o = np.argsort(np.argsort(g.ravel())).reshape(g.shape) / g.size; return _champ(o if sombre_d_abord else 1 - o)


def _champ(c, devant=None, val=1., tot=None):
    c = c.astype(np.float32)
    if tot is not None: c = np.where(tot, 0, c)
    c = np.asarray(Image.fromarray(c, "F").resize((L, H), BIL)).copy()
    if devant is not None: c = np.minimum(c, .8); g = np.linspace(.84, 1, L, dtype=np.float32)[None] * val; c = np.where(np.asarray(devant, bool), g, c)      # le monument part le dernier, de gauche à droite
    return np.clip(c, 0, 1).astype(np.float32)


def balaye(A, B, dt, champ, duree=.8, doux=.05, lisere=.22):
    """dt = 0 au milieu du passage. lisere : filet clair sur le front, comme la ligne qui pose les couches dans le film."""
    u = dt / duree + .5
    if u <= 0: return rend(pil(A))
    if u >= 1: return rend(pil(B))
    f = (.35 * u + .65 * lisse(u)) * (1 + doux); m = Image.fromarray((np.clip((f - champ) / doux, 0, 1) * 255).astype(np.uint8)); y = Image.composite(pil(B), pil(A), m)
    if lisere: y.paste((255, 250, 238), (0, 0), m.point([int(255 * lisere * (4 * k * (1 - k)) ** 2) for k in np.arange(256) / 255]))
    return rend(y)


def perce(A, B, dt, masque, centre, duree=.7, zoom=.12):
    """masque : silhouette dans A (H, L) ; centre : un point bien à l'intérieur, en pixels, vers lequel on avance. dt = 0 au moment où l'écran bascule."""
    from scipy import ndimage as nd
    u = dt / duree + .72
    if u <= 0: return rend(pil(A))
    if u >= 1: return rend(pil(B))
    x, y = centre; M = np.asarray(masque, bool); cle = (id(masque), x, y)
    if cle not in _PERCE: yy, xx = np.nonzero(~M[max(0, y - 400):y + 400, max(0, x - 400):x + 400]); _PERCE[cle] = max(4., float(np.hypot(xx - min(x, 400), yy - min(y, 400)).min())) if len(xx) else 400.
    r = _PERCE[cle]; loin = max(math.hypot(x - a, y - b) for a in (0, L) for b in (0, H)); s = math.exp(math.log(loin / r * 1.05) * u ** 2.2); a = lisse(u / .22); m = Image.fromarray(M.astype(np.uint8) * 255).transform((L, H), Image.AFFINE, (1 / s, 0, x - x / s, 0, 1 / s, y - y / s), BIL)
    A = cadre(pil(A), 1 + zoom * u ** 2.2 * 3, centre=(x / L, y / H), filtre=BIL); m = m.filter(ImageFilter.GaussianBlur(min(6, .8 + s * .15))); A = Image.composite(cadre(pil(B), 1 + zoom * (1 - freine(u, 2))), A, m.point([int(v * a) for v in range(256)])); A.paste((255, 250, 238), (0, 0), m.point([int(150 * a * 4 * v * (255 - v) / 65025) for v in range(256)])); return rend(A)
_PERCE = {}


# ---------------------------------------------------------------- titre
class Titre:
    """T = Titre("Et si… ?", 170, 960, 560, "c") ; x = T.frappe(x, dt, reste=2.4). (x, y) : la ligne de base, comme texte() ; ancre "g", "c" ou "d"."""
    def __init__(self, texte, taille, x, y, ancre="g", couleur=(255, 255, 255), espace=0., ombre=.55):
        p = ImageFont.truetype("/System/Library/Fonts/Supplemental/Futura.ttc", taille, index=0); w = [p.getlength(texte[:i + 1]) - p.getlength(texte[:i]) + espace for i in range(len(texte))]; W = sum(w) - espace; m = round(taille * .7); q = m; im = Image.new("RGBA", (round(W) + 2 * m, round(taille * 1.3) + 2 * m), (*couleur, 0)); base = m + taille; t = Image.new("L", im.size); d = ImageDraw.Draw(t)
        for c, e in zip(texte, w): d.text((q, base), c, font=p, fill=255, anchor="ls"); q += e
        o = t.filter(ImageFilter.GaussianBlur(taille * .10)).point([min(255, int(v * 1.5 * ombre)) for v in range(256)]); im = Image.merge("RGBA", (*Image.new("RGB", im.size, (6, 12, 20)).split(), o)); self.im = Image.alpha_composite(im, Image.merge("RGBA", (*Image.new("RGB", im.size, couleur).split(), t)))
        self.x, self.y = x - {"g": 0, "c": W / 2, "d": W}[ancre] - m, y - base; self.cx, self.cy = m + W / 2, base - taille * .36
    def frappe(self, x, dt, reste=None, arrivee=.14, force=.55, avance=.006):
        """reste : durée totale à l'écran ; la sortie prend les 0,12 dernières secondes."""
        T = pil(x)
        if dt < 0 or reste and dt >= reste: return rend(T)
        u = borne(dt / arrivee); s = 1 + force * (1 - u) ** 3 + avance * min(dt, 4); k = min(1., .5 + dt * 12) * (borne((reste - dt) / .12) if reste else 1); w, h = math.ceil(self.im.width * s) + 2, math.ceil(self.im.height * s) + 2; px, py = self.x + self.cx * (1 - s), self.y + self.cy * (1 - s); a, b = math.floor(px), math.floor(py)
        im = self.im.transform((w, h), Image.AFFINE, (1 / s, 0, -(px - a) / s, 0, 1 / s, -(py - b) / s), BIC)
        if u < .8: im = im.filter(ImageFilter.BoxBlur((1 - u) ** 2 * 7))      # la première image est floue, comme filmée en mouvement
        m = im.getchannel("A"); T = T.copy() if T is x else T; T.paste(im.convert("RGB"), (a, b), m if k >= 1 else m.point([int(v * k) for v in range(256)])); return rend(T)


# ---------------------------------------------------------------- lumière et cadre
def halo(x, force=.3, seuil=165, rayon=9):
    im = pil(x); p = im.reduce(4); g = p.convert("L").point([int(255 * lisse((v - seuil) / (250 - seuil))) for v in range(256)]); c = ImageChops.multiply(p, Image.merge("RGB", (g, g, g))); c = Image.blend(c.filter(ImageFilter.GaussianBlur(rayon)), c.filter(ImageFilter.GaussianBlur(rayon * 3.4)), .5)
    return rend(ImageChops.screen(im, c.resize((L, H), BIL).point([min(255, int(v * force * 1.6)) for v in range(256)] * 3)))


_TABLES = {}
def etalonne(x, force=.6, carte=False):
    """Courbe en S, noirs un peu plus profonds sans être bouchés ; sur une carte, contraste seul et réduit de moitié."""
    cle = (round(force, 2), carte)
    if cle not in _TABLES:
        f = cle[0] * (.5 if carte else 1.); c = np.linspace(0, 1, 256); s = c + f * (.62 * (c * c * (3 - 2 * c) - c) - .035 * (1 - c) ** 3 * np.minimum(1, c * 8)); o, l = (1 - s) ** 2 * s * 4, s ** 2 * (1 - s) * 4; t = [s] * 3 if carte else [s - .030 * f * o + .030 * f * l, s + .004 * f * o + .006 * f * l, s + .034 * f * o - .036 * f * l]; _TABLES[cle] = [int(round(v)) for q in t for v in np.clip(q, 0, 1) * 255]
    y = pil(x).point(_TABLES[cle]); return rend(y if carte else ImageEnhance.Color(y).enhance(1 + .10 * force))


def bandes(x, k=1., ratio=2.39):
    h = round((H - L / ratio) / 2 * lisse(k)); x = rend(pil(x))
    if h > 0: x[:h] = 0; x[-h:] = 0
    return x


# ---------------------------------------------------------------- garde-fou
class Eclairs:
    """Compte les éclairs du film fini, dans l'esprit de la règle d'accessibilité des vidéos : un éclair = la lumière monte puis redescend (ou l'inverse) de plus de 10 %, sur plus d'un quart de l'écran.
    e = Eclairs() ; e.voit(image) pour chaque image, dans l'ordre ; e.pire = (éclairs dans la pire seconde, à quelle seconde) : 3 au plus. e.rouge = la plus longue suite d'images dont plus d'un quart est rouge vif."""
    def __init__(self): self.n = 0; self.ref = self.sens = None; self.q = []; self.pire = (0., 0.); self.r = self.rouge = 0
    def voit(self, x):
        c = np.asarray(pil(x).resize((48, 27), Image.BOX)).astype(np.float32) / 255; y = (c ** 2.2) @ np.array([.2126, .7152, .0722], np.float32); r = (c[..., 0] > .7) & (c[..., 0] > .8 * c.sum(-1)); self.r = self.r + 1 if r.mean() > .25 else 0; self.rouge = max(self.rouge, self.r)
        if self.ref is None: self.ref, self.sens, self.haut = y.copy(), np.zeros(y.shape, int), np.zeros(y.shape, int)
        d = y - self.ref; monte, baisse = (d > .1) & (np.minimum(y, self.ref) < .8), (d < -.1) & (np.minimum(y, self.ref) < .8); tour = monte & (self.sens < 0) | baisse & (self.sens > 0); suit = (d * self.sens > 0) | monte | baisse; self.sens = np.where(monte, 1, np.where(baisse, -1, self.sens)); self.ref = np.where(suit, y, self.ref)
        self.q.append(tour); self.q = self.q[-IPS:]; s = np.sort(np.sum(self.q, 0).ravel())[::-1]; v = float(s[len(s) // 4]) / 2 + .5 * (s[len(s) // 4] > 0)      # le quart de l'écran qui change le plus
        if v > self.pire[0]: self.pire = (v, self.n / IPS)
        self.n += 1


def mesure(f=None):
    """Temps moyen par image de chaque effet, dans sa fenêtre."""
    R = np.random.default_rng(1); A = np.asarray(Image.open(f).convert("RGB").resize((L, H))) if f else np.asarray(Image.fromarray(R.integers(0, 255, (54, 96, 3), dtype=np.uint8)).resize((L, H), BIC)); B = A[:, ::-1].copy(); M = np.zeros((H, L), bool); M[300:900, 900:1040] = True; c = champ_clair(A); T = Titre("Et si… ?", 170, 960, 560, "c"); d = lambda a, z, n=9: np.linspace(a, z, n); E = [(0, 1), (.1, 2), (.7, 4), (1.3, 6), (1.9, 9), (2.5, ("=", 3))]
    for n, g, D in (("file", lambda t: file(A, B, t), d(-.19, .19)), ("file vertical", lambda t: file(A, B, t, sens="h"), d(-.19, .19)), ("plonge", lambda t: plonge(A, B, t), d(-.23, .23)), ("zoom_frappe", lambda t: zoom_frappe(A, t), d(0, .35)), ("a_coup", lambda t: a_coup(A, t), d(0, .27)), ("lit_flou, ralenti", lambda t: lit_flou(lambda i: A, t, .4), d(.01, .03)), ("lit_flou, vitesse 6", lambda t: lit_flou(lambda i: A, t, 6), d(1, 2)),
                    ("mosaique, 9 cases", lambda t: mosaique([A] * 9, t, E), d(1.9, 2.3)), ("mosaique, 4 cases", lambda t: mosaique([A] * 9, t, E), d(.7, 1.2)), ("bandes_inclinees, 5", lambda t: bandes_inclinees([A] * 5, t), d(.6, .9)), ("balaye", lambda t: balaye(A, B, t, c), d(-.38, .38)), ("perce", lambda t: perce(A, B, t, M, (970, 600)), d(-.45, .18)), ("Titre.frappe", lambda t: T.frappe(A, t), d(0, .3)), ("decale", lambda t: decale(A, 8), d(0, 1)),
                    ("halo", lambda t: halo(A), d(0, 1)), ("etalonne", lambda t: etalonne(A), d(0, 1)), ("bandes", lambda t: bandes(A), d(0, 1)), ("champ_ciel (une fois)", lambda t: champ_ciel(A), d(0, 1, 3)), ("champ_forme (une fois)", lambda t: champ_forme(M), d(0, 1, 3)), ("champ_clair (une fois)", lambda t: champ_clair(A), d(0, 1, 3)), ("Eclairs.voit", lambda t: ECL.voit(A), d(0, 1))):
        g(float(D[0])); a = time.perf_counter(); [g(float(t)) for t in D]; print(f"{n:26s}{(time.perf_counter() - a) / len(D) * 1000:6.0f} ms")


ECL = Eclairs()
if __name__ == "__main__": mesure(*sys.argv[1:2])
