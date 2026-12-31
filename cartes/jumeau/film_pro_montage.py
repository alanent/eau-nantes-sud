"""Monte « Nantes, jumeau numérique 3D » : les prises de film_pro_tourner.py, les effets de film_pro_effets.py calés sur accents.json, les étiquettes de source, les titres, la fin sur le code.

  .venv/bin/python -I cartes/jumeau/film_pro_montage.py image 12.5 24 …          n'écrit que ces images, dans data/jumeau/atelier/film/essais/montage/
  python3 -I data/jumeau/atelier/garde.py seul .venv/bin/python -I cartes/jumeau/film_pro_montage.py film      le film entier, avec le son → data/jumeau/atelier/film/film.mp4 (deux programmes à la fois)
  .venv/bin/python -I cartes/jumeau/film_pro_montage.py controle                 relit film.mp4 : durée, son, éclairs, rouge, code QR ; écrit planche_film.jpg (une image toutes les demi-secondes) et planche_coupes.jpg (chaque coupe de près)

Les plans, leurs durées, leurs étiquettes et leurs passages viennent de film_pro.py ; les coups et les gestes de platine, d'accents.json. Au démarrage, film_pro.verifie() relit chaque chiffre dans les fichiers de la page et chaque producteur dans couches/dates.json : si l'un a changé, le montage s'arrête.
Ordre : la prise, sa lumière, le passage ou le coup, PUIS les textes. Aucun effet ne touche une étiquette, une phrase ou la mention « Simulation » ; aucun effet sur l'incendie ni sur la foule.
"""
import glob, importlib.util, json, math, os, subprocess, sys
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__))


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


F, E, VM = module("film_pro"), module("film_pro_effets"), module("film_vivre_montage"); COURT, MT = VM.C, VM.M; texte = MT.texte
L, H, IPS, TEMPS = 1920, 1080, 25, F.TEMPS; T, FIN, D, PLAN = F.DEBUT, F.FIN, F.D, F.PLAN; N = round(D * IPS); ORDRE = list(PLAN); GX, GY = COURT.GX, COURT.GY
ATELIER = F.ATELIER; PRISES = os.path.join(ATELIER, "prises"); SON = os.path.join(ATELIER, "son_final.wav"); SORTIE = os.path.join(ATELIER, "film.mp4"); ACC = json.load(open(os.path.join(ATELIER, "accents.json")))
BLANC, PALE, OR, NUIT = (255, 255, 255), (222, 231, 238), (255, 208, 122), (11, 20, 30); PASTILLE = {"MESURÉ": (112, 222, 176), "CALCULÉ": (134, 192, 255), "SIMULÉ": (255, 190, 98), "DÉCLARÉ": (212, 190, 255)}
GAUCHE, BAS = 64, H - 48; VOIX = ACC["voix"]; lisse = lambda a, b, t: E.lisse((t - a) / (b - a)); EPS = 1e-4
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(); JOURS = "Lundi Mardi Mercredi Jeudi Vendredi Samedi Dimanche".split()

# ---------------------------------------------------------------- la lumière de chaque prise
CARTES = {"J_epoque", "J_energie", "J_chauffage", "J_sols", "J_plu", "J_ppri", "K_calcul", "K_mesure", "M_air", "N_moustique", "N_cambriolages", "S_ilots", "S_crue", "P_satellite", "P_sols", "P_crue", "P_epoque"}      # leurs teintes doivent rester celles des légendes
FORCE = {"B_direct": .2, "F_air": .2, "G_alertes": .2, "O_etsi": .3, "S_tempete": .2, "I_loire": .3, "T_fin": .3, "L_eau": .35, "S_incendie": .3, "H_journee": .55}      # étalonnage ; sinon .5, et .4 sur les cartes
GAMMA = {"B_direct": .62, "F_air": .60, "G_alertes": .60, "O_etsi": .80, "S_tempete": .72, "J_chauffage": .84, "I_loire": .92, "C_points": .92, "L_eau": 1.12, "T_fin": .80}      # sous 1, on relève les ombres : les plans de nuit restent lisibles
HALO = {"B_direct": .22, "O_etsi": .3, "F_air": .18, "T_fin": .16, "C_points": .16}
SANS_VIGNETTE = CARTES | {"PHOTOS", "B_direct", "D_fiche", "F_air", "G_alertes"}


class Prises:
    """Lit les prises à la seconde du film demandée, les met à leur lumière et garde les dernières : un aller-retour de platine ne relit rien."""
    def __init__(self): self.p, self.vu, self.photos = {}, {}, {}; self.debut = {n[:-5]: json.load(open(os.path.join(PRISES, n)))["debut"] for n in os.listdir(PRISES) if n.endswith(".json")}; self.jour = {n for n in ("B_direct", "F_air", "G_alertes") if 9 <= int(json.load(open(os.path.join(PRISES, n + ".json")))["tourne"][11:13]) < 17}      # tournés de jour (jour.sh), ces plans ne sont plus éclaircis comme une nuit
    def brute(self, nom, k):
        g = self.vu.setdefault(nom, {})
        if nom not in self.p: self.p[nom] = COURT.Plan(PRISES, nom)
        k = min(max(0, k), self.p[nom].n - 1)
        if k not in g:
            g[k] = self.soigne(nom, np.array(self.p[nom].image(k)), k)
            for q in list(g)[:-14]: del g[q]
        return g[k]
    def soigne(self, nom, x, k=0):
        im = E.pil(x); g = 1. if nom in self.jour else GAMMA.get(nom, 1.)
        if nom == "I_loire": g -= .20 * lisse(T["communes"] + 1., T["communes"] + 1.8, self.debut[nom] + k / IPS)      # vue de très haut, la photo aérienne est sombre
        if g != 1: im = im.point([round(255 * (v / 255) ** g) for v in range(256)] * 3)
        if nom in HALO and nom not in self.jour: im = E.pil(E.halo(im, HALO[nom]))
        return E.etalonne(im, FORCE.get(nom, .4 if nom in CARTES else .5), carte=nom in CARTES)
    def __call__(self, nom, t): return self.brute(nom, int((t - self.debut[nom]) * IPS + .5 + EPS))
    def photo(self, nom, z=1.):
        if nom not in self.photos: self.photos[nom] = Image.open(os.path.join(PRISES, nom + ".jpg")).convert("RGB")
        im = self.photos[nom]; w, h = im.width / z, im.height / z; a, b = (im.width - w) / 2, (im.height - h) / 2; return self.soigne(nom, im.resize((L, H), Image.LANCZOS, box=(a, b, a + w, b + h)))


# ---------------------------------------------------------------- les textes
def large(t, s, e=0.): return MT.police(s).getlength(t) + e * (len(t) - 1)


class Carton:
    """Une image posée sur le film, réduite à sa boîte. pose() sait l'effacer, la décaler ou l'agrandir autour de son centre."""
    def __init__(self, im): b = im.getbbox() or (0, 0, 1, 1); self.x, self.y = b[:2]; self.im = im.crop(b); self.c = self.pre(self.im)
    def pre(self, im): a = np.asarray(im).astype(np.float32); al = a[..., 3:] / 255; return a[..., :3] * al, al
    def pose(self, x, k=1., dx=0, dy=0, s=1.):
        if k <= 0: return
        rgb, al = self.c; i, j = self.x + round(dx), self.y + round(dy)
        if abs(s - 1) > .004: im = self.im.resize((max(1, round(self.im.width * s)), max(1, round(self.im.height * s))), Image.BICUBIC); rgb, al = self.pre(im); i -= round((im.width - self.im.width) / 2); j -= round((im.height - self.im.height) / 2)
        h, w = al.shape[:2]; a, b, c, d = max(0, i), max(0, j), min(L, i + w), min(H, j + h)
        if c <= a or d <= b: return
        rgb, al = rgb[b - j:d - j, a - i:c - i], al[b - j:d - j, a - i:c - i]; z = x[b:d, a:c]; z *= 1 - al * k; z += rgb * k


def vide(): return Image.new("RGBA", (L, H), (0, 0, 0, 0))
def rond(d, boite, r, c): d.rounded_rectangle(boite, r, fill=c)
def carte(boite, r=20, a=208): im = Image.new("RGBA", (L * 2, H * 2), (*NUIT, 0)); rond(ImageDraw.Draw(im), [2 * v for v in boite], 2 * r, (*NUIT, a)); return im.resize((L, H), Image.LANCZOS)
def mot(x, y, t, taille, c=BLANC, ancre="g", e=.1): im = vide(); texte(im, (x, y), t, taille, e, c, ancre); return Carton(COURT.ombre(im))


def coupe(t, s, w):
    """Coupe entre deux producteurs, au plus équilibré ; sinon entre deux mots."""
    if large(t, s) <= w: return [t]
    M_ = t.split(" ; "); C_ = [(" ; ".join(M_[:i]) + " ;", " ; ".join(M_[i:])) for i in range(1, len(M_))]; C_ = [c for c in C_ if max(large(q, s) for q in c) <= w]
    if C_: return list(min(C_, key=lambda c: max(large(q, s) for q in c)))
    m = t.split(" "); C_ = [(" ".join(m[:i]), " ".join(m[i:])) for i in range(1, len(m))]; C_ = [c for c in C_ if max(large(q, s) for q in c) <= w and c[0].split(" ")[-1] not in ("d'un", "la", "le", "de", "des", "si", "un", "par", "une", "et")]
    return list(min(C_, key=lambda c: max(large(q, s) for q in c))) if C_ else [t]


def etiquette(e, x=GAUCHE, bas=BAS, w_max=1060, nom=48, ancre="g"):
    """L'étiquette du film, toujours la même : le cas en grand ; la pastille (mesuré, calculé, simulé, déclaré) et ce qu'elle veut dire ici ; la source. Rend (le carton, son haut).
    Sans nom : la question ou le titre de l'autre moitié le dit déjà. Sans source : elle est dans la ligne commune des simulations."""
    n, source, p, dit = e[:4]; r = w_max - 66; lp = large(p, 25, 1.5) + 36; G = coupe(n, nom, r) if n else []; S = coupe("Source : " + source, 28, r) if source else []; K = [dit] if lp + 16 + large(dit, 30) <= r else coupe(dit, 30, r); seul = len(K) == 1 and lp + 16 + large(dit, 30) <= r
    w = max(0, *(large(q, nom) for q in G), *(large(q, 28) for q in S), lp + 16 + large(dit, 30) if seul else max(large(q, 30) for q in K)) + 66; h = 20 + nom * 1.16 * len(G) + 12 * bool(G) + 42 + (0 if seul else 38 * len(K)) + (8 + 35 * len(S)) * bool(S) + 18; y = bas - h; x0 = x if ancre == "g" else x - w
    im = carte((x0, y, x0 + w, bas)); d = ImageDraw.Draw(im); c = PASTILLE[p]; rond(d, (x0, y + 20, x0 + 8, bas - 20), 4, (*c, 255)); q = y + 20 + nom * .92; a = x0 + 34
    for g in G: texte(im, (a, q), g, nom, .1, BLANC); q += nom * 1.16
    q = y + 20 + nom * 1.16 * len(G) + 12 * bool(G); rond(d, (a, q, a + lp, q + 40), 20, (*c, 255)); texte(im, (a + 18, q + 29), p, 25, 1.5, NUIT)
    if seul: texte(im, (a + lp + 16, q + 30), dit, 30, .1, BLANC)
    else:
        for i, k in enumerate(K): texte(im, (a, q + 72 + 38 * i), k, 30, .1, BLANC)
        q += 38 * len(K)
    for i, k in enumerate(S): texte(im, (a, q + 42 + 8 + 26 + 35 * i), k, 28, .1, PALE)
    return Carton(im), y


def legende(l, note, bas=None, haut=None, x0=GAUCHE):
    """Les couleurs expliquées, juste au-dessus de l'étiquette."""
    W_ = [44 + large(m, 32) + 34 for _, m in l]; w = max(sum(W_) + 26, large(note, 28) + 62 if note else 0); h = 64 + (38 if note else 0); y = haut if haut is not None else bas - 12 - h; im = carte((x0, y, x0 + w, y + h), 18); d = ImageDraw.Draw(im); x = x0 + 30
    for (c, m), v in zip(l, W_):
        if c == "verre": rond(d, (x, y + 17, x + 30, y + 47), 7, (255, 255, 255, 70)); d.rounded_rectangle((x, y + 17, x + 30, y + 47), 7, outline=(230, 250, 246, 255), width=3)
        elif isinstance(c, tuple): [d.rectangle((x + 10 * i, y + 17, x + 10 * i + 10, y + 47), fill=q) for i, q in enumerate(c)]; d.rounded_rectangle((x, y + 17, x + 30, y + 47), 7, outline=(255, 255, 255, 130), width=2)
        else: rond(d, (x, y + 17, x + 30, y + 47), 7, c); d.rounded_rectangle((x, y + 17, x + 30, y + 47), 7, outline=(255, 255, 255, 130), width=2)
        texte(im, (x + 44, y + 43), m, 32, .1, BLANC); x += v
    if note: texte(im, (x0 + 30, y + 83), note, 28, .1, PALE)
    return Carton(im)


def bloc(l, x=GAUCHE, y=130, ancre="g"):
    """Une phrase en grand, sur un carton doux : [(texte, taille, couleur)…]."""
    w = max(large(t, s) for t, s, _ in l) + 60; h = sum(s * 1.28 for _, s, _ in l) + 30; x0 = x if ancre == "g" else x - w if ancre == "d" else x - w / 2; im = carte((x0, y, x0 + w, y + h), 20, 196); q = y + 12
    for t, s, c in l: q += s * 1.28; texte(im, (x0 + 30, q - s * .22), t, s, .1, c)
    return Carton(im)


class Phrase:
    """Une question en grand, dont les mots tombent au rythme de la voix."""
    def __init__(self, t, a, b, taille=56, x=GAUCHE, y=130):
        self.a = a; w = large(t, taille) + 60; h = taille * 1.28 + 30; self.fond = Carton(carte((x, y, x + w, y + h), 20, 196)); self.m = []; q = x + 30; m = t.split(" "); n = len(t)
        fait = 0
        for i, k in enumerate(m):
            im = vide(); texte(im, (q, y + 12 + taille * 1.06), k, taille, .1, BLANC)
            if k not in "?:": self.m.append((a + (b - a) * .86 * fait / n, Carton(im)))
            else: self.m.append((self.m[-1][0], Carton(im)))
            q += large(k + " ", taille); fait += len(k) + 1
    def pose(self, x, t, k=1.):
        u = lisse(self.a - .14, self.a - .02, t); self.fond.pose(x, u * k, dx=-26 * (1 - u))
        for a, c in self.m:
            if t >= a - .06: v = E.freine((t - a + .06) / .16); c.pose(x, min(1, .4 + v) * k, dy=16 * (1 - v))


def chapitre(k):
    """Où l'on en est : six traits, dont un allumé, et le nom du chapitre."""
    im = vide(); d = ImageDraw.Draw(im)
    for i in range(6): rond(d, (GAUCHE + i * 54, 52, GAUCHE + i * 54 + 44, 58), 3, (255, 255, 255, 255 if i == k else 105))
    texte(im, (GAUCHE, 100), F.CHAPITRES[k], 34, .4, BLANC); return Carton(Image.alpha_composite(carte((GAUCHE - 22, 36, GAUCHE + max(314, large(F.CHAPITRES[k], 34, .4)) + 22, 116), 16, 150), im))


def fleche():
    im = Image.new("RGBA", (240, 320), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = [(10, 10), (10, 232), (62, 186), (98, 268), (136, 252), (100, 172), (168, 166)]; d.polygon(P, fill=(255, 255, 255, 255)); d.line(P + [P[0], P[1]], fill=(16, 22, 30, 255), width=11, joint="curve"); return im.resize((66, 88), Image.LANCZOS)


def serre(x, k=1.):
    """La carte des communes se resserre et glisse à droite, pour laisser la place aux textes ; autour, la nuit continue."""
    z = 1 - .16 * k; w, h = round(L * z), round(H * z); a, b = round((L - w) * .5 + 262 * k), round((H - h) * .5 - 58 * k); f = np.median(x[:40, -200:].reshape(-1, 3), 0).astype(np.float32); y = np.empty((H, L, 3), np.float32); y[:] = f
    im = np.asarray(E.pil(x).resize((w, h), Image.LANCZOS)).astype(np.float32); b0 = max(0, b); q = min(L, a + w); e = min(H, b + h); m = np.clip(np.arange(w) / 160, 0, 1)[None, :, None] * np.clip(np.arange(h)[::-1] / 120, 0, 1)[:, None, None]; y[b0:e, a:q] = (im * m + f * (1 - m))[b0 - b:e - b, :q - a]; return np.clip(y, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- les passages
DUREES = {"file": .4, "plonge": .48, "balaye": .8, "trait": .4, "fondu": .6}      # tous centrés sur la coupe
SPLIT = [(0., 1), (2 * TEMPS - .04, 2)]      # l'écran partagé des simulations, en secondes depuis « immeuble »
FOYER = {"S_immeuble": (.52, .5), "S_tempete": (.60, .5)}
REMBOBINE = (29.4, 30.0, [("F_lu", None), ("F_tram", 21.8), ("F_loire", 20.6), ("E_pommeraye", 19.2), ("E_graslin", 16.8), ("D_fiche", 13.0), ("H_journee", None)])      # le disque revient en arrière : les plans de jour déjà vus remontent (ceux de nuit feraient battre la lumière)
GESTE = {"chateau": 1.8, "etsi": T["etsi"] + 2 * TEMPS}      # la main sur le disque : l'image recule franchement, puis repart, en 0,6 s
SOURCES = F.SOURCES_SIMULATIONS
def recul(n, t): u = (t - GESTE[n]) / TEMPS; return E.lisse(u / .42) if u < .42 else 1 - E.lisse((u - .42) / .58)      # 0 en place, 1 au plus loin


def trait(A, B, xl, droite=False):
    """La ligne claire qui pose l'information suivante au même endroit."""
    A, B = E.flottant(A), E.flottant(B); v = np.clip(GX[:1] - xl + .5, 0, 1) if droite else np.clip(xl - GX[:1] + .5, 0, 1); v = v[..., None]; x = A * (1 - v) + B * v; o = np.exp(-np.abs(GX[:1] - xl) / 16)[..., None]; x *= 1 - .4 * o; k = np.clip(4 - np.abs(GX[:1] - xl), 0, 1)[..., None]; return np.clip(x * (1 - k) + 255 * k, 0, 255).astype(np.uint8)


class Film:
    def __init__(self):
        F.verifie(); self.controle_accents(); self.P = Prises(); self.annees, no2 = VM.chiffres(); self.no2 = dict(no2); self.champ = {}; P = self.P
        q = {json.load(open(os.path.join(PRISES, n + ".json")))["tourne"] for n in ("B_direct", "F_air", "G_alertes")}; import datetime; q = [datetime.datetime.fromisoformat(v) for v in q]; assert len({v.date() for v in q}) == 1, "les trois plans en direct doivent dater du même jour"; v = q[0]; self.jour = f"{JOURS[v.weekday()]} {v.day} {MOIS[v.month - 1]} {v.year}" + (", au soir" if min(v.hour for v in q) >= 18 else "")
        self.cartons = []; ajoute = lambda a, b, c, mode="glisse": self.cartons.append((a, b, c, mode))      # (début, fin, carton, entrée) ; entrée : « net », « glisse », ou la case de l'écran partagé à suivre
        for n, p in PLAN.items():
            a, b = T[n], FIN[n]; haut = BAS
            if p["seq"] == F.SIMULATIONS:
                e = (p["eti"][0], "", *p["eti"][2:]); i = ("immeuble", "tempete").index(n) if n in ("immeuble", "tempete") else -1; c, _ = etiquette(e, 960 * max(i, 0) + (GAUCHE if i < 1 else 28), BAS - 58, 860 if i >= 0 else 1300, 50); ajoute(a - .04 * (i == 1), FIN["tempete"] if i == 0 else b, c, (T["immeuble"], SPLIT, 1, 960) if i == 1 else "net"); continue
            if n in ("chateau", "relief"): c, _ = etiquette(p["eti"], L - 56, 48 + (196 if n == "chateau" else 196), 1000, 42, "d"); ajoute(a + (1.2 if n == "chateau" else 0), b, c, "glisse" if n == "chateau" else "net"); continue
            if p["eti"]:
                fin = FIN[next((k for k, r in PLAN.items() if r.get("suite") == n), n)]; c, haut = etiquette(p["eti"], w_max=880 if "eti2" in p else 1060, nom=50 if p.get("court") else 46)
                if n == "maree": c, haut = etiquette(p["eti"], bas=130 + BAS - haut, nom=46)      # en haut : l'eau qui monte est en bas de l'image
                ajoute(a, fin, c, "net" if p.get("court") else "glisse")
            if "eti2" in p: c, _ = etiquette(p["eti2"][1], L - GAUCHE, w_max=880, nom=46, ancre="d"); ajoute(a + p["eti2"][0] * TEMPS, b, c)
            if "legende" in p: ajoute(a + .1, b, legende(p["legende"], p.get("note"), haut, 130 if n == "fiche" else None))
            f = [(self.jour if x == "@jour" else x, s) for _, x, s in p.get("faits", [])]
            if f and n not in ("sources",): ajoute(a + p["faits"][0][0] * TEMPS, b, bloc([(x, s, OR if "%" in x else PALE if s < 45 else BLANC) for x, s in f]))
            if "lieu" in p: ajoute(a + .1, b, mot(L - 70, BAS - 14, p["lieu"], 58, ancre="d"))
        ajoute(T["direct"] + .2, FIN["direct"], bloc([(self.jour, 46, BLANC)], y=226))
        w = large(SOURCES, 28) + 52; im = carte((GAUCHE, H - 78, GAUCHE + w, H - 30), 14, 208); texte(im, (GAUCHE + 26, H - 44), SOURCES, 28, .1, PALE); assert GAUCHE + w < L - 40; self.sources = Carton(im); self.heures = {}
        self.chap = []
        for k in range(6):
            i = [n for n, p in PLAN.items() if p["chapitre"] == k and n not in ("chateau", "relief", "direct", "etsi")]; self.chap.append((T[i[0]], FIN[i[-1]] if k < 5 else FIN["sources"], chapitre(k)))
        s = "Simulation, pas une alerte officielle"; w = large(s, 32) + 60; im = carte((L - 56 - w, 48, L - 56, 112), 18, 220); ImageDraw.Draw(im).rounded_rectangle((L - 56 - w, 48, L - 56, 112), 18, outline=(255, 190, 98, 255), width=2); texte(im, (L - 56 - w / 2, 91), s, 32, .1, (255, 226, 178), "c"); self.simu = Carton(im)
        # l'ouverture, « Et si… ? », et les questions
        self.titre = E.Titre("Nantes, jumeau numérique 3D", 96, 92, 868, espace=.3); self.sous = [mot(96, 936, "Une copie de la ville sur ordinateur, à explorer et à interroger", 43, (240, 244, 248), e=.2), mot(96, 998, "Projet personnel et indépendant", 38, (232, 238, 244), e=.3)]
        self.etsi = E.Titre("Et si… ?", 250, L / 2, 620, "c")
        self.phrases = [(Phrase(PLAN_VOIX(n), *VOIX[n]), T[n], FIN[n]) for n in ("epoque", "energie", "chauffage", "sols", "plu", "ppri")] + [(Phrase("On peut lui poser des questions.", *VOIX["questions"]), T["questions"], FIN["questions"])]
        self.communes = bloc([("24 communes", 84, BLANC)])
        # la marée, l'air, la chaleur, l'eau, le moustique
        self.mes = json.load(open(os.path.join(ICI, "teaser_maree.json")))["mesures"]; self.jauge, self.barre = {}, {}
        self.cotes = [bloc([(n, 54, PASTILLE[c]), (x, 36, BLANC)], *q) for (n, x), c, q in zip(PLAN["chaleur"]["cotes"], ("CALCULÉ", "MESURÉ"), ((L / 2 - 36, 136, "d"), (L / 2 + 36, 136)))]
        v = VM.decoupe(PRISES, "V"); a = np.asarray(v)[..., 3].max(0) > 0; B, i = [], 0
        while i < len(a):
            j = i
            while j < len(a) and a[j]: j += 1
            if j - i > 60: B.append((i, j))
            i = max(j, i + 1)
        assert len(B) == 3; self.verres = [w.resize((round(w.width * .9), round(w.height * .9)), Image.LANCZOS) for w in (v.crop((i, 0, j, v.height)) for i, j in B[:2])]
        self.nverres = [bloc([(n, 38, BLANC), *[(q, 31, (PALE, OR)[i]) for q in coupe(x, 31, 430)]], XV[i], 770, "c") for i, (n, x) in enumerate(PLAN["eau"]["verres"])]; self.dessin = bloc([("Verres dessinés", 28, PALE)], L - 56, H - 104, "d")
        g = lambda y: f"{self.annees[y]} communes sur 24" if self.annees[y] > 1 else "aucune commune sur 24"; self.annee = [(T["moustique"] + i * TEMPS, bloc([(str(y), 116, BLANC), (g(y), 48, OR)])) for i, y in enumerate((2018, 2022, 2024, 2026))]
        self.souris = fleche(); self.nantes_ = {}
        # les quatre bandes de la fin
        self.bandes = []
        for i, (n, p, x_) in enumerate(PLAN["sources"]["bandes"]):
            x = 480 * i + 28; l = [x_] if large(x_, 34) < 380 else coupe(x_, 34, 380); im = carte((x, 770, x + 424, 940), 20, 216); d = ImageDraw.Draw(im); w = large(p, 38, 2) + 48; rond(d, (x + 24, 790, x + 24 + w, 850), 30, (*PASTILLE[p], 255)); texte(im, (x + 48, 834), p, 38, 2, NUIT); [texte(im, (x + 26, 896 + 36 * j - (6 if len(l) > 1 else 0)), s, 34, .1, BLANC) for j, s in enumerate(l)]; e = vide(); texte(e, (x + 6, 750), n, 36, .2, BLANC); self.bandes.append(Carton(Image.alpha_composite(COURT.ombre(e, 9, 1.9), im)))
        f = PLAN["sources"]["faits"]; self.dit_dou = bloc([(f[0][1], 58, BLANC)], L / 2, 150, "c"); self.nb = bloc([(f[1][1], 44, BLANC)], L / 2, 964, "c")
        # la fin
        q = Image.open(os.path.join(ICI, "teaser_qr.png")).convert("L"); c = 14; b = q.width * c + 6 * c; j = vide(); x, y = 1300, 190; ImageDraw.Draw(j).rounded_rectangle((x, y, x + b, y + b), 24, fill=(255, 255, 255, 255)); n = Image.new("RGBA", q.size, (0, 0, 0, 0)); n.putalpha(q.point(lambda v: 255 - v)); j.alpha_composite(n.resize((q.width * c, q.width * c), Image.NEAREST), (x + 3 * c, y + 3 * c)); self.qr = Carton(j)
        self.jouer = E.Titre("À vous de jouer.", 72, x + b / 2, y + b + 92, "c", espace=.2)
        self.fin = [E.Titre("Nantes,", 116, 110, 330), E.Titre("jumeau numérique 3D", 88, 110, 446)]; self.adresse = [mot(112, 572, "Voir le code et la méthode :", 46, (240, 244, 248), e=.3), mot(112, 646, "github.com/alanent/eau-nantes-sud", 58, OR, e=.5), mot(112, 736, "Projet personnel et indépendant, sans lien avec Nantes Métropole", 36, (240, 244, 248), e=.2)]
        K = ["Données : IGN, Nantes Métropole, Naolib, SNCF Voyageurs, CSTB, INSEE, Hub'Eau et Vigicrues, Météo-France, Open-Meteo, VigiEau,", "Air Pays de la Loire, ARS Pays de la Loire, ministère de l'Intérieur (SSMSI), DDTM de la Loire-Atlantique, USGS et NASA, Base Adresse Nationale,", "© les contributeurs d'OpenStreetMap. Voix de synthèse, musique originale."]
        self.credits = [mot(L / 2, H - 132 + 42 * i, k, 27, (232, 238, 244), "c", .1) for i, k in enumerate(K)]; self.voile = (.26 + .24 * np.clip((1000 - GX) / 700, 0, 1) + .34 * np.clip((GY - 720) / 260, 0, 1) - .20 * np.exp(-((GX - 1010) / 230) ** 2 - ((GY - 270) / 130) ** 2))[..., None].clip(0, .72)      # plus clair autour du château, qui se reconnaît encore entre le titre et le code

    def controle_accents(self):
        """Chaque effet tombe sur un coup de la musique, ou au moins sur un temps ; aucun sur les plans sobres, ni là où accents.json l'interdit."""
        A = {round(a["t"], 2): a for a in ACC["accents"]}; assert abs(ACC["duree"] - D) < .01, "accents.json n'est pas celui de ce minutage : relancer film_pro_son.py"
        for n, p in PLAN.items():
            for a in [(0, *p["entree"])] + p["accents"]:
                if p["entree"][0] == "coupe" and a[1] == "coupe": continue
                assert not p.get("sobre"), n; c = A.get(round(T[n] + a[0] * TEMPS, 2)); assert c is None or c["effet_permis"], (n, a)
        assert all(not a["effet_permis"] for a in ACC["accents"] if PLAN[a["plan"]].get("sobre"))

    # ------------------------------------------------ les images des plans
    def vue(self, n, t):
        """Ce que montre le plan n, sans passage."""
        P = self.P; p = PLAN[n]["prise"]; dt = t - T[n]
        if n in ("chateau", "relief"):      # on entre une fois passé le toit du premier plan ; le retour de platine rattrape l'avance
            lu = lambda t: t + .32 * (1 - lisse(1.8, 2.4, t)) - (.95 * recul(n, t) if n == "chateau" and 1.8 < t < 2.4 else 0)
            return E.lit_flou(lambda i: P.brute(p, i), lu(t) - P.debut[p] + EPS, (lu(t + .02) - lu(t - .02)) / .04) if n == "chateau" and 1.8 < t < 2.4 else P(p, lu(t))
        if n in ("immeuble", "tempete"): return self.cases(("S_immeuble", "S_tempete"), t - T["immeuble"], SPLIT, t)
        if n in ("alertes", "air_du_jour"): z, a, b = (.34, .8, 2.1) if n == "alertes" else (.16, .5, 2.8); return E.cadre(E.pil(P(p, t)), 1 + z * lisse(a, b, dt), centre=(.86, .02), filtre=Image.LANCZOS)      # d'abord la fiche entière, puis on avance vers ses premières lignes
        if n == "chaleur":
            a = T[n] + 4 * TEMPS; A = P("K_calcul", t); return A if t < a - EPS else trait(A, P("K_mesure", t), L * 1.01 - (L * .51) * E.freine((t - a + .04) / .56, 2.6), droite=True)
        if n == "moustique": return serre(P(p, t))
        if n == "cambriolages":      # les teintes arrivent d'un seul balayage, sans classement
            x = E.flottant(P(p, t)); k = np.clip((L * 1.25 * E.lisse(dt / .7) - GX[:1]) / 300, 0, 1)[..., None]; g = x.mean(-1, keepdims=True); g = np.where(g > 60, 150 + .25 * g, g); return serre(np.clip(g + (x - g) * k, 0, 255).astype(np.uint8))
        if n == "sources": return self.quatre(t)
        if n == "etsi":
            u = recul(n, t) if GESTE[n] < t < GESTE[n] + TEMPS else 0; v = abs(recul(n, t + .02) - recul(n, t - .02)) if u else 0; x = E.pil(P(p, t)); x = E.flou_radial(E.cadre(x, 1 + .09 * u), 1 + .09 * v) if u else x; x = E.flottant(x) * .66; return self.etsi.frappe(np.clip(x, 0, 255).astype(np.uint8), t - T[n])      # le titre fait partie du plan : la plongée le traverse
        return P(p, t)
    def cases(self, noms, dt, etapes, t):
        lit = lambda i: E.a_coup(self.P(noms[i], t), dt) if i == 0 and dt < .3 else self.P(noms[i], t)
        return lit(0) if dt < etapes[1][0] - EPS else E.mosaique(lit, dt + EPS, etapes, [FOYER[n] for n in noms])
    def quatre(self, t):
        """La même vue, d'abord grise ; chaque mot de la voix lui rend une bande en couleurs. La Loire les traverse sans se rompre."""
        u = (t - T["sources"]) / (FIN["sources"] - T["sources"]); z = 1.07 - .06 * u; B = PLAN["sources"]["entree"][1]; g = self.P.photo("P_epoque", z); f = (g.astype(np.float32).mean(-1, keepdims=True) * np.array([.40, .46, .54], np.float32)).astype(np.uint8); a = T["sources"] + B["temps"][0] * TEMPS
        return f if t < a - EPS else E.bandes_inclinees((lambda i: g if B["bandes"][i] == "P_epoque" else self.P.photo(B["bandes"][i], z), 4), t - a + EPS, TEMPS, fond=f, foyers=[((i + .5) / 4, .5) for i in range(4)], pente=0)
    def rembobine(self, t):
        a, b, S = REMBOBINE; u = (t - a) / (b - a); n = len(S) - 1; p = n * E.fuse(u); v = n * (E.fuse(u + .5 / IPS / (b - a)) - E.fuse(u - .5 / IPS / (b - a))) * H; m = min(H // 2, int(v / 2) + 2); C = Image.new("RGB", (L, H + 2 * m))
        for i, (nom, q) in enumerate(S):
            y = round((p - i) * H) + m
            if -H < y < H + 2 * m: C.paste(E.pil(self.P(nom, q if q else t)), (0, y))
        if v > 3: C = C.filter(ImageFilter.BoxBlur((0, v * .36)))
        return np.array(C.crop((0, m, L, m + H)))
    def passage(self, n, t):
        """La coupe d'entrée du plan n."""
        nom, q = PLAN[n]["entree"]; A, B = self.vue(ORDRE[ORDRE.index(n) - 1], t), self.vue(n, t); dt = t - T[n]; d = DUREES[nom]
        if nom == "file": return E.file(A, B, dt, d, q["sens"])
        if nom == "plonge": return E.plonge(A, B, dt, d, tuple(q.get("centre", (.5, .5))), q.get("force", 1.6))
        if nom == "trait": u = dt / d + .5; return trait(A, B, L * (1.04 * E.lisse(u) - .02))
        if nom == "fondu": return E.rend(Image.blend(E.pil(A), E.pil(B), E.lisse(dt / d + .5)))
        if n not in self.champ: self.champ[n] = E.champ_ciel(self.vue(ORDRE[ORDRE.index(n) - 1], T[n])) if q["champ"] == "champ_ciel" else np.clip(1 - GY / H + VM.BORD * .22, 0, 1).astype(np.float32)
        return E.balaye(A, B, dt, self.champ[n], d)
    def decor(self, t):
        n = max((k for k in ORDRE if T[k] <= t + EPS), key=lambda k: T[k]); s = ORDRE[min(len(ORDRE) - 1, ORDRE.index(n) + 1)]; a, b, _ = REMBOBINE
        if a - EPS <= t < b - EPS: return self.rembobine(t)
        for k in (n, s):
            e = PLAN[k]["entree"][0]
            if e in DUREES and k != "chateau" and abs(t - T[k]) < DUREES[e] / 2 - EPS: x = self.passage(k, t); break
        else: x = self.vue(n, t)
        for q, e, r in PLAN[n]["accents"]:
            dt = t - T[n] - q * TEMPS + EPS
            if e == "zoom_frappe": x = E.zoom_frappe(x, dt, r["force"], centre={"direct": (.03, .05), "alertes": (.8, .1)}.get(n, (.5, .5)))      # là où la page montre du texte, le cadre pivote autour de lui
            if e == "a_coup" and n != "immeuble": x = E.a_coup(x, dt)
            if e == "bandes": x = E.bandes(x, lisse(0, r["duree"], dt) * (1 - lisse(2.1, 2.4, dt)), r["ratio"])
        if n == "communes":
            for c in (40.4, 40.6): x = E.zoom_frappe(x, t - c + EPS, .035, .19)      # les trois marches de cuivres
        if t < .75: x = E.bandes(x, 1 - lisse(.55, .72, t))
        return x

    # ------------------------------------------------ ce que l'on dessine
    def deux_barres(self, dt):
        """2008 puis 2025, à la même échelle : chaque barre pousse sur son temps."""
        cle = tuple(round(E.freine(q / .4), 3) for q in (dt, dt - TEMPS))
        if cle not in self.barre:
            x0, y0, w, h = 1120, 130, 744, 660; im = carte((x0, y0, x0 + w, y0 + h), 24, 218); d = ImageDraw.Draw(im); y = y0 + 470
            for i, (a, v) in enumerate(PLAN["air"]["barres"]):
                x = x0 + 92 + i * 336; hh = v * 13.4 * cle[i]
                if hh > 6: rond(d, (x, y - hh, x + 214, y), min(10, hh / 3), (245, 162, 124, 255) if i == 0 else (147, 185, 245, 255)); cle[i] > .97 and texte(im, (x + 107, y - hh - 16), f"{v:g}".replace(".", ","), 64, .3, BLANC, "c")      # le chiffre n'apparaît qu'une fois juste
                texte(im, (x + 107, y + 48), str(a), 44, .3, PALE, "c")
            d.line((x0 + 50, y, x0 + w - 50, y), fill=(255, 255, 255, 170), width=3); rond(d, (x0 + 34, y0 + 28, x0 + 34 + large("MESURÉ", 25, 1.5) + 36, y0 + 68), 20, (*PASTILLE["MESURÉ"], 255)); texte(im, (x0 + 52, y0 + 57), "MESURÉ", 25, 1.5, NUIT); texte(im, (x0 + 34 + large("MESURÉ", 25, 1.5) + 52, y0 + 58), "station Bouteillerie, moyenne de l'année", 27, .1, BLANC); texte(im, (x0 + w / 2, y0 + 574), "Dioxyde d'azote, un gaz qui vient surtout du trafic", 30, .1, BLANC, "c"); texte(im, (x0 + w / 2, y0 + 616), "en microgrammes par mètre cube d'air", 28, .1, PALE, "c"); self.barre = {cle: Carton(im)}
        return self.barre[cle]
    def maree(self, t):
        """L'eau gagnée depuis la marée basse, à côté d'une maison de deux étages : même échelle."""
        v = F._ecoule(t); s = 1798295400 + v * 15000; A, B = zip(*self.mes); g = float(np.interp(s, A, B)) - 1.732; m = int(s // 600 * 600); cle = (m, round(g, 2))
        if cle not in self.jauge:
            e = 60; x0, y0, w, h = 1386, 150, 478, 560; im = carte((x0, y0, x0 + w, y0 + h), 24, 214); d = ImageDraw.Draw(im); sol = y0 + 470; heure = 1 + m % 86400 // 3600; mn = m % 3600 // 60; texte(im, (x0 + 34, y0 + 74), f"{heure} h {mn:02d}", 58, .3, BLANC)
            d.rounded_rectangle((x0 + 44, sol - 5.4 * e, x0 + 154, sol), 10, outline=(255, 255, 255, 120), width=3); rond(d, (x0 + 49, sol - 5 - g * e, x0 + 149, sol - 5), 6, (74, 156, 232, 255))
            mx = x0 + 214; hh = 5.0 * e; d.polygon([(mx - 14, sol - hh), (mx + 105, sol - hh - 62), (mx + 224, sol - hh)], fill=(196, 104, 74, 255)); d.rectangle((mx, sol - hh, mx + 210, sol), fill=(238, 222, 190, 255)); d.line((mx, sol - hh / 2, mx + 210, sol - hh / 2), fill=(176, 156, 122, 255), width=4)
            for i in (0, 1):
                for k in (0, 1, 2):
                    if i == 0 and k == 1: rond(d, (mx + 88, sol - 98, mx + 124, sol), 3, (110, 78, 56, 255)); continue
                    rond(d, (mx + 24 + 64 * k, sol - i * hh / 2 - 100, mx + 58 + 64 * k, sol - i * hh / 2 - 48), 3, (92, 128, 150, 255))
            d.line((x0 + 30, sol, x0 + w - 30, sol), fill=(255, 255, 255, 170), width=3); texte(im, (x0 + 34, sol + 58), f"+ {int(g + .05):d} m" if g >= .95 else "0 m : marée basse", 48, .2, OR); self.jauge = {cle: Carton(im)}
        return self.jauge[cle]
    def nantes(self, x, t):
        """Le nom de Nantes, posé sur la commune."""
        k = lisse(T["communes"] + 1.75, T["communes"] + 1.95, t) * (1 - lisse(FIN["questions"] - .1, FIN["questions"] + .1, t))
        if k <= 0: return
        c = next(p for p in F.PLANS if p["nom"] == "I_loire")["cadres"]; c = c[min(len(c) - 1, max(0, round((t - self.P.debut["I_loire"]) * IPS)))]; a, b = VM.ecran(c, 900, -1700); cle = (round(a), round(b))
        if cle not in self.nantes_: self.nantes_ = {cle: mot(a, b, "Nantes", 46, ancre="c")}
        self.nantes_[cle].pose(x, k)

    # ------------------------------------------------ l'image finie
    def image(self, t):
        x = E.flottant(self.decor(t)); n = max((k for k in ORDRE if T[k] <= t + EPS), key=lambda k: T[k]); dt = t - T[n] + EPS
        if PLAN[n]["prise"] not in SANS_VIGNETTE: x *= COURT.VIGNETTE
        if t < T["direct"] - EPS:
            x *= 1 - .52 * lisse(.3, .7, t) * (np.clip((GY - 640) / 330, 0, 1) * np.clip(1.35 - GX / 1500, 0, 1))[..., None]; x = E.flottant(self.titre.frappe(np.clip(x, 0, 255).astype(np.uint8), t - .6 + EPS)); [c.pose(x, lisse(1. + .3 * i, 1.16 + .3 * i, t), dx=-24 * (1 - lisse(1. + .3 * i, 1.16 + .3 * i, t))) for i, c in enumerate(self.sous)]
        if n in ("communes", "questions"): self.nantes(x, t)
        if n == "fiche":      # la souris va jusqu'au platane, clique, et un cercle le désigne
            a = T[n]; k = lisse(a + .3, a + 1.1, t); u, v = 1400 - 440 * k, 980 - 330 * k; r = dt - 2 * TEMPS
            if r > 0: q = np.sqrt((GX - 960) ** 2 + (GY - 650) ** 2); m = np.clip(5 - np.abs(q - 26 - 110 * min(1, r / .4) ** .6), 0, 1)[..., None] * (1 - lisse(1., 1.4, r)); x = x * (1 - m) + 255 * m
            VM.colle(x, self.souris, u + 33, v + 88 - (6 if 0 <= r < .1 else 0), 1, lisse(a + .2, a + .35, t) * (1 - lisse(1.1, 1.4, r)))
        if n == "journee" and dt > .3:
            k = int(8 + 9.5 * min(1, max(0, (t - T[n]) / (FIN[n] - .5 - T[n]))))
            if k not in self.heures: self.heures[k] = bloc([(f"{k} h", 92, BLANC)], L - GAUCHE, 130, "d")
            self.heures[k].pose(x, lisse(.3, .45, dt))
        if n == "maree": u = lisse(.2, .4, dt); self.maree(t).pose(x, u, dx=30 * (1 - u))
        if n == "communes" and dt >= 1.8: self.communes.pose(x, 1, s=1 + .3 * (1 - E.freine((dt - 1.8 + .02) / .16)))
        if n == "questions" and dt < .3: self.communes.pose(x, 1 - lisse(.12, .3, dt))
        if n == "air" and dt >= TEMPS - .1: u = lisse(TEMPS - .1, TEMPS + .06, dt); self.deux_barres(dt - TEMPS).pose(x, u, dx=30 * (1 - u))
        if n == "chaleur": [c.pose(x, lisse(a, a + .16, dt), dy=-18 * (1 - lisse(a, a + .16, dt))) for c, a in zip(self.cotes, (4.6 * TEMPS, 4.9 * TEMPS))]
        if n == "eau":
            for i, (v, cx, a) in enumerate(zip(self.verres, XV, (.5 * TEMPS, 5 * TEMPS))): m = E.freine((dt - a) / .4) if dt > a else 0; VM.colle(x, v, cx, 744 + (1 - m) * 90, 1, min(1, m * 1.4)); self.nverres[i].pose(x, lisse(a + .15, a + .35, dt))
            self.dessin.pose(x, lisse(.4, .6, dt))
        if n == "moustique": a, c = [q for q in self.annee if q[0] <= t + EPS][-1]; c.pose(x, 1, s=1 + (.16 * (1 - E.freine((t - a + .02) / .16)) if a > T[n] else 0))
        if n == "sources":
            b = PLAN[n]["entree"][1]["temps"]; u = lisse(.18, .34, dt); self.dit_dou.pose(x, u * (1 - lisse(1.55, 1.75, dt)), dy=16 * (1 - u)); self.nb.pose(x, lisse(.45, .61, dt)); [c.pose(x, min(1, .3 + (dt - b[i] * TEMPS) * 8), dy=50 * (1 - E.freine((dt - b[i] * TEMPS) / .22))) for i, c in enumerate(self.bandes) if dt >= b[i] * TEMPS]
        for a, b, c, mode in self.cartons:
            if a - EPS <= t < b - EPS and not (mode == "glisse" and REMBOBINE[0] + .12 < t < REMBOBINE[1] - EPS):
                u = 1. if mode == "net" else E.freine((t - a + .02) / .16)
                if isinstance(mode, tuple): c.pose(x, 1, dx=next(q[1] for q in E.cases(t - mode[0] + EPS, mode[1]) if q[0] == mode[2]) - mode[3])      # l'étiquette voyage avec sa case
                else: c.pose(x, u, dx=-26 * (1 - u))
        for p, a, b in self.phrases:
            if a - EPS <= t < b - EPS: p.pose(x, t)
        for a, b, c in self.chap:
            if a - EPS <= t < b - EPS: c.pose(x, lisse(a - .04, a + .15, t) if a != T["immeuble"] else 1)
        if T["etsi"] - EPS <= t < FIN["foule"] - EPS: self.simu.pose(x)
        if T["immeuble"] - EPS <= t < FIN["foule"] - EPS: self.sources.pose(x)
        if t >= T["code"] - .3:
            a = T["code"]; x *= 1 - self.voile * lisse(a - .3, a + .3, t)
            if t >= a: y = np.clip(x, 0, 255).astype(np.uint8); y = self.fin[0].frappe(y, t - a - .04); y = self.fin[1].frappe(y, t - a - .19); y = self.jouer.frappe(y, t - VOIX["jouer"][0] + .04); x = E.flottant(y)
            [c.pose(x, lisse(a + .5 + .12 * i, a + .7 + .12 * i, t), dx=-24 * (1 - lisse(a + .5 + .12 * i, a + .7 + .12 * i, t))) for i, c in enumerate(self.adresse)]; [c.pose(x, lisse(a + .9, a + 1.2, t)) for c in self.credits]; a = T["jouer"]
            if t >= a - EPS: self.qr.pose(x, 1, s=1 + .14 * (1 - E.freine((t - a + .02) / .16)))
        return np.clip(x, 0, 255).astype(np.uint8)


def PLAN_VOIX(n): return next(s["voix"] for s in F.SEQUENCES if s["nom"] == n)
XV = (1110, 1624)


# ---------------------------------------------------------------- fabriquer
def morceau(q):
    a, b, f = q; I = Film(); e = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS), "-i", "-", "-c:v", "libx264", "-threads", "3", "-preset", "veryfast", "-crf", "13", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709:out_range=tv", f], stdin=subprocess.PIPE)
    for i in range(a, b): e.stdin.write(I.image(i / IPS).tobytes())
    e.stdin.close(); return e.wait(), {n: sorted(int(k) for k in p.casse) for n, p in I.P.p.items() if p.casse}


def film():
    TR = os.path.join(ATELIER, "morceaux"); os.makedirs(TR, exist_ok=True); Q = 10; K = [round(N * i / Q) for i in range(Q + 1)]; P_ = [f"{TR}/{i}.mp4" for i in range(Q)]
    with get_context("spawn").Pool(2, maxtasksperchild=1) as p: r = p.map(morceau, [(K[i], K[i + 1], P_[i]) for i in range(Q) if not (os.environ.get("REPRENDRE") and os.path.exists(P_[i]))], chunksize=1)      # REPRENDRE=1 : garde les morceaux déjà faits
    assert all(c == 0 for c, _ in r), r; print("images cassées remplacées :", {k: v for _, d in r for k, v in d.items()} or "aucune"); l = TR + "/liste.txt"; open(l, "w").write("".join(f"file '{f}'\n" for f in P_))
    v = ["-c:v", "libx264", "-threads", "6", "-preset", "slow", "-b:v", "6300k", "-maxrate", "14000k", "-bufsize", "20000k", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-passlogfile", TR + "/passe"]; c = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", l]      # deux passes : 82 Mo environ
    subprocess.run([*c, "-map", "0:v", *v, "-pass", "1", "-t", str(D), "-f", "null", "-"], check=True)
    subprocess.run([*c, "-i", SON, "-i", SON.replace(".wav", ".srt"), "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:s", "mov_text", "-disposition:s:0", "0", "-metadata:s:s:0", "language=fra", "-metadata:s:a:0", "language=fra", "-metadata", "title=Nantes, jumeau numérique 3D", *v, "-pass", "2", "-c:a", "aac", "-ar", "48000", "-b:a", "224k", "-movflags", "+faststart", "-t", str(D), SORTIE], check=True); VM.eteint(SORTIE); [os.remove(f) for f in glob.glob(TR + "/*")]; os.rmdir(TR); print(SORTIE, round(os.path.getsize(SORTIE) / 1e6, 1), "Mo")


SWIFT = """import Vision
import AppKit
for f in CommandLine.arguments.dropFirst() {
  guard let d = NSImage(contentsOfFile: f), let c = d.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
  let r = VNDetectBarcodesRequest(); r.symbologies = [.qr]; try? VNImageRequestHandler(cgImage: c, options: [:]).perform([r])
  print((r.results ?? []).map { $0.payloadStringValue ?? "?" }.joined(separator: " "))
}"""


def controle():
    """Relit le film fini, image par image."""
    i = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", SORTIE], capture_output=True, text=True).stdout); v = i["streams"][0]; print({k: v[k] for k in ("width", "height", "r_frame_rate", "nb_frames", "pix_fmt")}, [s["codec_name"] for s in i["streams"]], i["format"]["duration"], "s,", round(int(i["format"]["size"]) / 1e6, 1), "Mo"); assert int(i["format"]["size"]) < 90e6
    TR = os.path.join(ATELIER, "essais", "montage"); os.makedirs(TR, exist_ok=True); p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "4", "-i", SORTIE, "-map", "0:v", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); ecl = E.Eclairs(); w, h = 480, 270; f = MT.police(24); nb = math.ceil(D * 2); A = Image.new("RGB", (8 * (w + 6), math.ceil(nb / 8) * (h + 34)), NUIT); C = [n for n in ORDRE if T[n]]; dec = (-6, -3, -1, 0, 1, 3, 6); B = Image.new("RGB", (len(dec) * (320 + 4), len(C) * (180 + 30)), NUIT); da, db = ImageDraw.Draw(A), ImageDraw.Draw(B); qr = []; pires = []; Y = []
    for k in range(N):
        b = p.stdout.read(L * H * 3); x = Image.frombuffer("RGB", (L, H), b); ecl.voit(x); Y.append((np.asarray(x.resize((48, 27), Image.BOX)).astype(np.float32) / 255) ** 2.2 @ np.array([.2126, .7152, .0722], np.float32)); s = np.sort(np.sum(ecl.q, 0).ravel())[::-1]; q = float(s[len(s) // 4]) / 2 + .5 * (s[len(s) // 4] > 0); pires.append(q); j = round(k * 2 / IPS)
        if k == math.ceil(j * IPS / 2 - 1e-9): c, l = j % 8, j // 8; A.paste(x.resize((w, h), Image.LANCZOS), (c * (w + 6), l * (h + 34) + 30)); da.text((c * (w + 6) + 6, l * (h + 34) + 2), f"{k / IPS:.2f} s".replace(".", ","), font=f, fill=(255, 226, 178))
        for l, n in enumerate(C):
            e = k - round(T[n] * IPS)
            if e in dec: c = dec.index(e); B.paste(x.resize((320, 180), Image.LANCZOS), (c * 324, l * 210 + 28)); db.text((c * 324 + 4, l * 210 + 2), f"{n} {e:+d}", font=MT.police(20), fill=(255, 226, 178))
        if k >= T["jouer"] * IPS and k % 5 == 0: g = f"{TR}/qr_{k}.jpg"; x.resize((960, 540), Image.LANCZOS).save(g, quality=80); qr.append((k, g))      # à moitié taille et comprimé, comme sur un petit écran
    ev = []      # un éclair vrai : au moins un quart de l'écran change ENSEMBLE de plus de 10 %, en 5 images au plus, puis l'inverse
    for k in range(5, len(Y)):
        q, bas = Y[k] - Y[k - 5], np.minimum(Y[k], Y[k - 5]) < .8; u, z = ((q > .1) & bas).mean(), ((q < -.1) & bas).mean(); s = 1 if u > .25 and u > z else -1 if z > .25 else 0
        if s and (not ev or s != ev[-1][1]): ev.append((k / IPS, s))
    m = max((sum(a <= b < a + 1 for b, _ in ev), a) for a, _ in ev); print("éclairs d'ensemble dans la pire seconde (3 au plus) :", m[0] / 2, "vers", m[1], "s")
    print("compteur prudent, case par case (compte aussi les objets qui passent) :", ecl.pire, "; images rouges de suite :", ecl.rouge, "; secondes au-dessus de 2 :", sorted({round(k / IPS) for k, q in enumerate(pires) if q > 2}))
    s = TR + "/qr.swift"; open(s, "w").write(SWIFT); subprocess.run(["swiftc", "-O", s, "-o", TR + "/qr"], check=True); r = subprocess.run([TR + "/qr", *[g for _, g in qr]], capture_output=True, text=True).stdout.splitlines(); bon = [k / IPS for (k, _), l in zip(qr, r) if l == "https://github.com/alanent/eau-nantes-sud"]; print("code QR relu sur", len(bon), "images sur", len(qr), ", de", min(bon, default=0), "à", max(bon, default=0), "s"); [os.remove(g) for _, g in qr]
    A.save(os.path.join(ATELIER, "planche_film.jpg"), quality=86); B.save(TR + "/planche_coupes.jpg", quality=88)


if __name__ == "__main__":
    q = sys.argv[1]
    if q == "image":
        I = Film(); TR = os.path.join(ATELIER, "essais", "montage"); os.makedirs(TR, exist_ok=True)
        for a in sys.argv[2:]: Image.fromarray(I.image(float(a))).save(f"{TR}/{float(a):06.2f}.jpg", quality=88)
    else: {"film": film, "controle": controle}[q]()
