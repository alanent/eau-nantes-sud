"""Monte le teaser : plans filmés par filmer.mjs, titres, étalonnage, son de teaser_son.py.

  .venv/bin/python -I cartes/jumeau/monter_teaser.py <dossier des plans> <son.wav> <sortie.mp4> [image à 12.5 24 …]

Avec des temps à la fin, le script n'écrit que ces images (sortie_12.5.jpg) : pratique pour régler un titre.
"""
import json, sys, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

L, H, HV, IPS, D = 1920, 1080, 804, 25, 100.0      # HV : la hauteur de l'image, entre deux bandes noires
BANDE = (H - HV) // 2
ICI = os.path.dirname(os.path.abspath(__file__)); APERCUS = os.path.join(ICI, "..", "..", "app", "site", "jumeau", "interieurs", "apercus")
# (début, fin, plan) ; un plan absent laisse du noir.
PLANS = [(0, 10, "01_point"), (10, 14, "02_ville"), (14, 18, "03_arbres"), (18, 22, "04_tram"), (22, 24, "05_nuit"), (24, 34, "MUR"), (34, 36.2, "06_epoque"), (36.2, 38, "07_energie"), (38, 42, "08_chaleur"), (42, 46.5, "09b_maree"), (46.5, 48, "09_metropole"),
         (48, 52, None), (52, 56, "11_crue"), (56, 59, "12_chevire"), (59, 62, "13_tempete"), (62, 67, "14b_panique"), (67, 71, "16_immeuble"), (71, 76, "15_feu"), (76, 83, "19_matin"), (83, 90, "20_silence"), (90, 100, "18_fin")]
# (début, fin, en grand, en petit)
TITRES = [(5.0, 9.7, "Plus de 800 millions", "de points laser de l'IGN"), (10.7, 13.9, "124 759 bâtiments", "dans la partie détaillée"), (14.6, 17.9, "1,3 million", "d'arbres, de buissons et de haies"), (18.5, 21.9, "Trams et bus", "aux horaires publiés par Naolib"),
          (22.2, 23.96, "Plus de 38 000", "lampadaires"), (32.45, 33.95, "126 lieux", "à visiter de l'intérieur"), (34.3, 36.1, "Époque", "de construction, quand elle est connue"), (36.3, 37.9, "Énergie", "l'étiquette, si connue"), (38.5, 41.9, "Réseau de chaleur", "conduites publiées, bâtiments raccordés ou proches"), (46.6, 47.9, "24 communes", "plus de 60 sources citées et datées"),
          (52.6, 55.9, "19 crues calculées", "en couleur, les bâtiments touchés, scénario inspiré de 1910"), (56.4, 58.9, "Des détours calculés", "sans compter les bouchons"), (59.4, 61.9, "Tempête Ciaran, 2023", "en couleur, les rues à portée de grands arbres"), (62.4, 66.9, "50 000 personnes", "un mouvement de panique calculé, en rouge ceux qui fuient"), (67.5, 70.9, "Un immeuble", "et son ombre calculée"), (71.6, 75.8, "15 juin 2015", "un feu accidentel, rejoué par le calcul")]
# Quatre lieux d'une seconde et demie, quatre d'une demi-seconde, puis douze ensemble, puis le mur des intérieurs.
LIEUX = [("Lb_chateau", "Le château"), ("Lf_lieu_unique", "La tour LU"), ("Lm_mairie", "L'hôtel de ville"), ("Lh_graslin", "Le théâtre Graslin"), ("La_elephant", "Le Grand Éléphant"), ("Lc_cathedrale", "La cathédrale"), ("Lg_grue_titan", "La grue Titan jaune"), ("Le_pommeraye", "Le passage Pommeraye"),
         ("Li_beaujoire", "La Beaujoire"), ("Lj_cigale", "La Cigale"), ("Lk_maille_breze", "Le Maillé-Brézé"), ("Ld_tour_bretagne", "La tour Bretagne")]
QUAND = [24, 25.5, 27, 28.5, 30, 30.5, 31, 31.5, 32]
# Dans la bande noire du bas : (début, fin, texte, côté).
BANDES = [(5.2, 13.8, "Projet personnel, fait avec des données publiques", "g"), (52.4, 75.9, "Simulation, pas une alerte officielle", "d"), (42.4, 46.3, "Hauteurs mesurées, station Vigicrues du pont Anne-de-Bretagne. Pente des berges imaginée", "d"), (76.3, 89.8, "Mesures de l'époque : compteurs de Nantes Métropole", "d")]
CHOCS = {10: 1., 22: .3, 24: .7, 25.5: .5, 27: .5, 28.5: .55, 30: .35, 30.5: .3, 31: .35, 31.5: .4, 32: .8, 34: .45, 36.2: .35, 38: .45, 46.5: .4, 52: 1., 56: .7, 59: .7, 62: .3, 63.5: .8, 67: .9, 69: .35, 71: .4, 83: 1.}
CREDITS = ["Nantes, jumeau numérique 3D", "github.com/alanent/eau-nantes-sud", "Code ouvert, données publiques. Projet personnel, sans lien avec Nantes Métropole."]
SOURCES = ["Données publiques : IGN, Nantes Métropole, Naolib, CSTB (BDNB), Hub'Eau, Vigicrues, Open-Meteo, Météo-France, © les contributeurs d'OpenStreetMap", "Liste complète des sources dans le dépôt · Voix de synthèse · Musique originale"]

# Le bas de la dernière image s'assombrit derrière l'adresse.
OMBRE = np.clip(np.linspace(-.1, 1.5, HV), 0, 1)[:, None, None].astype(np.float32)


def police(t, gras=False): return ImageFont.truetype("/System/Library/Fonts/Supplemental/Futura.ttc", t, index=0)


def texte(im, xy, t, taille, espace=0., couleur=(255, 255, 255), ancre="g", alpha=1.):
    """Écrit lettre à lettre, pour régler l'espacement ; rend la largeur."""
    d, p = ImageDraw.Draw(im), police(taille); l = [p.getlength(t[:i + 1]) - p.getlength(t[:i]) + espace for i in range(len(t))]; w = sum(l) - espace; x = xy[0] - (w / 2 if ancre == "c" else w if ancre == "d" else 0)
    for c, q in zip(t, l): d.text((x, xy[1]), c, font=p, fill=(*couleur, int(255 * alpha)), anchor="ls"); x += q
    return w


def titre(grand, petit, serre):
    """Le chiffre en grand, ce qu'il compte en petit, une ombre douce derrière."""
    im = Image.new("RGBA", (L, H), (0, 0, 0, 0)); x, y = 96, H - BANDE - 104; texte(im, (x, y), grand, 84, 1 + 7 * serre); texte(im, (x + 3, y + 52), petit, 35, 1.5 + 2 * serre, (226, 236, 244))
    a = im.getchannel("A"); o = Image.new("RGBA", (L, H), (0, 0, 0, 0)); o.putalpha(a.filter(ImageFilter.GaussianBlur(16)).point(lambda v: min(255, int(v * 1.5)))); n = Image.new("RGBA", (L, H), (0, 0, 0, 0)); n.putalpha(a.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * .7))); return Image.alpha_composite(Image.alpha_composite(o, n), im)


def couche(im):
    """Prémultipliée, réduite à sa boîte : rapide à poser."""
    b = im.getbbox() or (0, 0, 1, 1); a = np.asarray(im.crop(b)).astype(np.float32); al = a[..., 3:] / 255; return b, a[..., :3] * al, al


def pose(x, c, k):
    b, rgb, al = c; z = x[b[1]:b[3], b[0]:b[2]]; z *= 1 - al * k; z += rgb * k


def halo(x, cx, cy, r, force):
    """Le point de lumière, avec son halo."""
    R = int(r * 26); x0, x1, y0, y1 = max(0, int(cx) - R), min(L, int(cx) + R), max(0, int(cy) - R), min(H, int(cy) + R)
    if x1 <= x0 or y1 <= y0 or force <= 0: return
    Y, X = np.ogrid[y0:y1, x0:x1]; d = np.sqrt((X + .5 - cx) ** 2 + (Y + .5 - cy) ** 2) / r; f = np.clip(1.5 - d, 0, 1) + .30 * np.exp(-d / 2.1) + .055 * np.exp(-d / 8.) * np.clip(1 - d / 26, 0, 1)
    x[y0:y1, x0:x1] += f[..., None] * np.array([232, 243, 255], np.float32) * force


def lisse(a, b, t): u = np.clip((t - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


def pliee(im):
    """Une fois sur cinq cents environ, Chrome rend une image dont le bas répète le haut."""
    x = im[:, ::4, 1].astype(np.float32)
    def pareil(k): a, b = x[HV - k:HV - 6].ravel(), x[:k - 6].ravel(); a, b = a - a.mean(), b - b.mean(); return (a * b).mean() / (a.std() * b.std() + 1)
    return max(pareil(k) for k in range(106, 128)) > .9


class Plan:
    """Lit un plan image par image, sans tout garder en mémoire ; une image pliée est remplacée par la moyenne de ses voisines."""
    def __init__(self, f, depart=0.): self.p = subprocess.Popen(["ffmpeg", "-v", "error", *(["-ss", str(depart)] if depart else []), "-i", f, "-f", "rawvideo", "-pix_fmt", "rgb24", "-vf", f"scale={L}:{HV}:flags=lanczos", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); self.im, self.file, self.pliees = None, [], 0
    def lit(self):
        b = self.p.stdout.read(L * HV * 3); return np.frombuffer(b, np.uint8).reshape(HV, L, 3) if len(b) == L * HV * 3 else None
    def suivante(self):
        n = self.file.pop(0) if self.file else self.lit()
        if n is None: return self.im
        if pliee(n):
            self.pliees += 1; q = self.lit()
            if q is not None: self.file.append(q)
            n = self.im if q is None else q if self.im is None else ((self.im.astype(np.uint16) + q) // 2).astype(np.uint8)
        self.im = n; return n
    def clos(self): self.p.stdout.close(); self.p.kill(); self.p.wait()


GY, GX = np.mgrid[0:HV, 0:L].astype(np.float32); VIGNETTE = (1 - .36 * np.clip(np.hypot((GX / L - .5) * 1.15, (GY / HV - .5) * .95) * 1.42, 0, 1.2) ** 2.6)[..., None]; BAS = (1 - .30 * np.clip((GY / HV - .58) / .42, 0, 1) * np.clip(1 - GX / (L * .62), 0, 1))[..., None]
C = np.linspace(0, 1, 256, dtype=np.float32); S = np.clip(C * .84 + (C * C * (3 - 2 * C)) * .16 * 1.0, 0, 1)
TABLE = np.stack([np.clip(S * 1.02 + .012 * C, 0, 1), S, np.clip(S * .965 + .022 * (1 - C) ** 2, 0, 1)], 1) * 255      # hautes lumières un peu chaudes, ombres un peu froides


def etalonne(im, nom):
    x = np.stack([TABLE[im[..., k], k] for k in range(3)], -1); g = x.mean(-1, keepdims=True); s = {"05_nuit": 1.22, "13_tempete": 1.12, "15_feu": .96}.get(nom, 1.10); return (g + (x - g) * s) * VIGNETTE * {"05_nuit": 1.35, "13_tempete": 1.7, "18_fin": 1.08}.get(nom, 1.)


def secoue(x, t):
    """Au moment d'un grand coup : un éclat bref et un léger recul de l'image."""
    for q, f in CHOCS.items():
        u = t - q
        if 0 <= u < .6:
            z = 1 + .035 * f * np.exp(-u / .11)
            if z > 1.002: w, h = int(L / z), int(HV / z); a, b = (L - w) // 2, (HV - h) // 2; x = np.asarray(Image.fromarray(np.clip(x[b:b + h, a:a + w], 0, 255).astype(np.uint8)).resize((L, HV), Image.BILINEAR)).astype(np.float32)
            return x + 165 * f * np.exp(-u / .055)
    return x


class Mur:
    """24 à 34 s : les lieux un par un, la mosaïque, puis le recul sur les aperçus des intérieurs pris dans la maquette."""
    def __init__(self, dossier):
        self.l, self.w, self.h = [], 480, 268
        for q, (n, _) in enumerate(LIEUX):
            f = os.path.join(dossier, n + ".mp4"); g = f[:-4] + ".jpg"; p = Plan(f) if os.path.exists(f) else Plan(g) if os.path.exists(g) else None; k, m = [], []; plein = round((QUAND[q + 1] - QUAND[q]) * IPS) if q < 8 else 0      # combien d'images en grand
            for i in range(60 if p else 0):
                b = p.suivante()
                if b is None: break
                if i < plein: k.append(b)
                if i >= 8: m.append(self.cale_(Image.fromarray(b)))
            if p: p.clos()
            self.l.append((k or [np.zeros((HV, L, 3), np.uint8)], m or [self.cale_(Image.new("RGB", (L, HV)))]))
        F = sorted(os.listdir(APERCUS)); np.random.default_rng(7).shuffle(F); self.mur = Image.new("RGB", (12 * self.w, 9 * self.h)); q = iter(F)
        for y in range(9):
            for x in range(12):
                if not (4 <= x < 8 and 3 <= y < 6): self.mur.paste(self.cale(Image.open(os.path.join(APERCUS, next(q))).convert("RGB")), (x * self.w, y * self.h))
    def cale_(self, im): return self.cale(im.resize((960, 402), Image.BILINEAR))
    def cale(self, im):
        """Remplit une case sans déformer, avec un filet noir autour."""
        w, h = self.w - 6, self.h - 6; k = max(w / im.width, h / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.BILINEAR); a, b = (im.width - w) // 2, (im.height - h) // 2; c = Image.new("RGB", (self.w, self.h)); c.paste(im.crop((a, b, a + w, b + h)), (3, 3)); return c
    def image(self, t):
        if t < 32: n = max(i for i, q in enumerate(QUAND) if q <= t + 1e-6); k = self.l[n][0]; return k[min(len(k) - 1, int((t - QUAND[n]) * IPS + .5))]
        for i, (_, k) in enumerate(self.l): c = Image.new("RGB", (self.w, self.h)) if t - 32 < .035 * i else k[min(len(k) - 1, int((t - 32) * IPS))]; self.mur.paste(c, ((4 + i % 4) * self.w, (3 + i // 4) * self.h))
        z = 1 + 2 * lisse(32.6, 33.45, t); w, h = 4 * self.w * z, 3 * self.h * z; a, b = (self.mur.width - w) / 2, (self.mur.height - h) / 2; return np.asarray(self.mur.resize((L, HV), Image.HAMMING, box=(a, b, a + w, b + h)))


class Fin:
    """« Et si… ? » : le point de lumière du début devient le point de la question."""
    def __init__(self):
        p = police(190); self.y = 470; w = p.getlength("Et si… ?"); self.cx = 770; x = self.cx - w / 2; im = Image.new("RGBA", (L, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.text((x, self.y), "Et si… ", font=p, fill="white", anchor="ls"); xq = x + p.getlength("Et si… "); m = Image.new("L", (L, H), 0); ImageDraw.Draw(m).text((xq, self.y), "?", font=ImageFont.truetype("/System/Library/Fonts/Avenir Next.ttc", 190, index=5), fill=255, anchor="ls")      # le « ? » de Futura se lit comme un S
        a = np.asarray(m).copy(); r = np.flatnonzero(a.max(1) > 40); trou = r[:-1][np.diff(r) > 1]; bas = trou[-1] + 1 if len(trou) else r[-1] - 28; q = a[bas:]; ys, xs = np.nonzero(q > 90); self.px, self.py, self.r = xs.mean(), ys.mean() + bas, max(8., (xs.max() - xs.min()) / 2); a[bas:] = 0; im.paste((255, 255, 255, 255), (0, 0), Image.fromarray(a)); self.mots = couche(im)
        self.l = []
        for y, t, s, e, c in ((602, CREDITS[0], 48, 2, (225, 233, 240)), (706, CREDITS[1], 63, 2, (255, 255, 255)), (782, CREDITS[2], 29, .5, (225, 233, 240))): j = Image.new("RGBA", (L, H), (0, 0, 0, 0)); texte(j, (self.cx, y), t, s, e, c, "c"); self.l.append(couche(j))
        q = Image.open(os.path.join(ICI, "teaser_qr.png")).convert("L"); c = 12; b = q.width * c + 4 * c; j = Image.new("RGBA", (L, H), (0, 0, 0, 0)); X, Y = 1392, 540 - b // 2 + 12; ImageDraw.Draw(j).rounded_rectangle((X, Y, X + b, Y + b), 22, fill=(255, 255, 255, 255)); n = Image.new("RGBA", q.size); n.putalpha(q.point(lambda v: 255 - v)); n = n.resize((q.width * c, q.width * c), Image.NEAREST); j.alpha_composite(n, (X + 2 * c, Y + 2 * c)); texte(j, (X + b / 2, Y + b + 44), "Le code, à vous", 32, 1, (255, 255, 255), "c"); self.qr = couche(j)      # assez grand pour un téléphone à deux mètres
        j = Image.new("RGBA", (L, H), (0, 0, 0, 0)); [texte(j, (L / 2, H - 80 + 36 * k), s, 22, .5, (178, 190, 202), "c") for k, s in enumerate(SOURCES)]; self.s = couche(j)
    def dessine(self, x, t):
        pose(x, self.mots, lisse(70.3, 71.2, t)); u = lisse(71.4, 73., t); v = 1 - (1 - u) ** 1.6; X = 1500 + (self.px - 1500) * v; Y = 190 + (self.py - 190) * v - 60 * np.sin(np.pi * v); r = 5 + (self.r / 1.5 * 1.12 - 5) * lisse(72.6, 73.1, t); e = np.exp(-(t - 73) / .35) if t >= 73 else 0; halo(x, X, Y, r, lisse(70.8, 71.4, t) * (1 + 1.1 * e))
        for k, c in enumerate(self.l): pose(x, c, lisse(73.05 + .22 * k, 73.5 + .22 * k, t))
        pose(x, self.s, lisse(73.3, 73.8, t)); pose(x, self.qr, lisse(72.2, 72.9, t))


class Clic:
    """48 à 52 s : le noir, le point, puis le vrai bouton « Et si… ? » de la page."""
    def __init__(self, dossier):
        f = os.path.join(dossier, "10_bouton.jpg"); self.b = np.asarray(Image.open(f).convert("RGB").resize((L, HV), Image.LANCZOS)).astype(np.float32) if os.path.exists(f) else None
    def dessine(self, x, t):
        k = lisse(42.25, 42.7, t)
        if self.b is not None: x[BANDE:H - BANDE] += self.b * k * (.72 + .1 * lisse(43.4, 43.7, t) if t < 43.8 else 1.)
        u = lisse(42.3, 43.55, t); X, Y = 960 + (1081 - 960) * u, 540 + (563 - 540) * u - 120 * np.sin(np.pi * u); halo(x, X, Y, 6, min(1, (t - 40.0) / .3 + .15) * (1 + .15 * np.sin(t * 5)) * (1 if t < 43.8 else 0))
        if t >= 43.8: v = (t - 43.8) / .2; b, a = np.ogrid[0:H, 0:L]; d = np.hypot(a - 1081, b - 563); x += (np.exp(-((d - 30 - 420 * v) / 9) ** 2) * (1 - v) * 190)[..., None]


class Horloge:
    """76 à 90 s : le 17 mars 2020. L'heure du film est celle de la scène (teaser.json), les vélos viennent des données de la page."""
    def __init__(self):
        J = json.load(open(os.path.join(APERCUS, "..", "..", "simulation", "journees.json"))); V = next(j for j in J["journees"] if j["cle"] == "confinement")["lieux"]["velo"]; self.v = [[int(sum(l[k][h] for l in V) + .5) for h in range(24)] for k in (1, 2)]; self.vues = {}
    def heure(self, t): return 7.5 + 4.4 * (t - 76) / 7 if t < 83 else 12 + 6.4 * max(0, ((t - 83) / 7 - .12) / .88)
    def dessine(self, x, t):
        m = int(self.heure(t) * 12) * 5; h = m // 60; n = lambda v: f"{v:,}".replace(",", " ")
        if m not in self.vues: self.vues = {m: couche(titre("Midi" if m < 725 and h == 12 else f"17 mars 2020, {h} h {m % 60:02d}", f"{n(self.v[0][h])} vélos dans l'heure. Un mardi ordinaire, en transparence : {n(self.v[1][h])}", 0))}
        o = lisse(76.3, 76.7, t) * (1 - lisse(89.6, 89.95, t)); b = (H + HV) // 2; x[b - 260:b] *= 1 - .5 * o * np.linspace(0, 1, 260, dtype=np.float32)[:, None, None]      # le bas s'assombrit sous les chiffres
        pose(x, self.vues[m], o)


class Maree:
    """42 à 46,5 s : la Loire du 26 décembre 2026. Le chiffre suit la hauteur mesurée, au même rythme que l'image (teaser.json)."""
    T0, T1 = 1798295400, 1798310400      # basse mer, 15 h 30 ; pleine mer, 19 h 40
    def __init__(self): self.m = json.load(open(os.path.join(ICI, "teaser_maree.json")))["mesures"]; self.vues = {}
    def dessine(self, x, t):
        s = self.T0 + (self.T1 - self.T0) * avance((t - 42) / 4.5); h = np.interp(s, [a for a, _ in self.m], [b for _, b in self.m]); d = round(h - np.interp(self.T0, [a for a, _ in self.m], [b for _, b in self.m]), 1); q = int((s + 3600) % 86400 // 600) * 10; k = (d, q)
        if k not in self.vues: self.vues = {k: couche(titre(f"+ {d:.1f} m".replace(".", ","), f"26 décembre 2026, {q // 60} h {q % 60:02d}", 0))}
        pose(x, self.vues[k], lisse(42.2, 42.6, t) * (1 - lisse(46.25, 46.48, t)))


def avance(u):
    """Où en est la marée dans son plan : la même formule que « chaque » dans teaser.json."""
    return u / .75 * .64 if u < .75 else .64 + (u - .75) / .25 * .36


def main():
    dossier, son, sortie = sys.argv[1:4]; seules = [float(a) for a in sys.argv[4:]]; noms = [(QUAND[i], QUAND[i + 1] - .02, [couche(titre(n, "", 0))]) for i, (_, n) in enumerate(LIEUX[:8])]; T = [(a, b, [couche(titre(g, p, s)) for s in np.linspace(0, 1, 12)]) for a, b, g, p in TITRES] + noms if not seules else [(a, b, [couche(titre(g, p, 0))]) for a, b, g, p in TITRES if any(a <= t <= b for t in seules)] + noms
    bandes = []
    for a, b, t, c in BANDES: j = Image.new("RGBA", (L, H), (0, 0, 0, 0)); texte(j, (L - 96 if c == "d" else 96, H - 52), t, 34, 1, (222, 230, 238), c); bandes.append((a, b, couche(j)))
    fin, clic, horloge, maree, rng = Fin(), Clic(dossier), Horloge(), Maree(), np.random.default_rng(4); grain = [rng.normal(0, 2.2, (HV, L, 1)).astype(np.float32) for _ in range(6)]
    enc = None if seules else subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS), "-i", "-", "-i", son, "-i", son.replace(".wav", ".srt"), "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:s", "mov_text", "-metadata:s:s:0", "language=fra", "-metadata:s:a:0", "language=fra", "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-maxrate", "5500k", "-bufsize", "11M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-t", str(D), sortie], stdin=subprocess.PIPE)
    lu, nom0, mur = None, "?", None; images = [round(t * IPS) for t in seules] or range(int(D * IPS))
    for i in images:
        t = i / IPS; a, _, nom = next(p for p in PLANS if p[0] <= t + 1e-6 < p[1])
        if nom != nom0 or seules:
            if lu: lu.clos()
            f = os.path.join(dossier, (nom or "") + ".mp4"); g = f[:-4] + ".jpg"; mur = mur or Mur(dossier) if nom == "MUR" else None; lu = Plan(f, max(0, t - a)) if nom and os.path.exists(f) else Plan(g) if nom and os.path.exists(g) else None; nom0 = nom
        x = np.zeros((H, L, 3), np.float32); im = mur.image(t) if mur else lu.suivante() if lu else None
        if im is not None:
            v = etalonne(im, nom); v = v * BAS if nom not in ("01_point", "18_fin") else v; v = secoue(v, t) + grain[i % 6]
            if nom == "18_fin": v = v * lisse(89.9, 90.8, t) * (1 - .5 * lisse(90.6, 93.2, t) * OMBRE)
            if nom == "MUR": v = v * (1 - .42 * lisse(32.4, 32.7, t))
            x[BANDE:H - BANDE] = v
        if nom is None: clic.dessine(x, t - 8)      # écrit pour un clic à 43,8 s
        if t >= 90: fin.dessine(x, t - 20)      # écrit pour une fin qui commence à 70 s
        if nom == "09b_maree": maree.dessine(x, t)
        if nom in ("19_matin", "20_silence"): horloge.dessine(x, t)
        for a, b, c in T:
            if a <= t <= b: pose(x, c[min(len(c) - 1, int((t - a) / (b - a) * len(c)))], min(lisse(a, a + .22, t), 1 - lisse(b - .14, b, t)) if b - a > .5 else 1)
        for a, b, c in bandes:
            if a <= t <= b: pose(x, c, lisse(a, a + .4, t) * (1 - lisse(b - .3, b, t)))
        y = np.clip(x, 0, 255).astype(np.uint8)
        if seules: Image.fromarray(y).save(f"{sortie[:-4]}_{t:g}.jpg", quality=90)
        else: enc.stdin.write(y.tobytes())
    if enc: enc.stdin.close(); sys.exit(enc.wait())


if __name__ == "__main__": main()
