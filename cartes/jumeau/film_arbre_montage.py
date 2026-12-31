"""Monte le deuxième film de présentation, « du platane à la métropole » : les prises (nouvelles et reprises du premier film), les passages, une ligne de légende par plan, le titre, la fin sur le code.

  .venv/bin/python -I cartes/jumeau/film_arbre_montage.py image 12.5 24 …          n'écrit que ces images, dans data/jumeau/atelier/film2/essais/montage/
  python3 -I data/jumeau/atelier/garde.py seul .venv/bin/python -I cartes/jumeau/film_arbre_montage.py film      le film entier, avec le son → data/jumeau/atelier/film2/film.mp4 (deux programmes à la fois)
  .venv/bin/python -I cartes/jumeau/film_arbre_montage.py controle                 relit film.mp4 : durée, son, éclairs, code QR ; écrit planche_film.jpg (une image toutes les demi-secondes) et planche_coupes.jpg (chaque coupe de près)

Le déroulé vient de film_arbre.py ; les outils d'image, de film_pro_montage.py et de film_pro_effets.py. Au démarrage, film_arbre.verifie() relit chaque chiffre dans les fichiers de la page.
Ce qui change par rapport au premier film : à l'écran, une seule ligne par plan (la pastille mesuré, calculé, simulé ou déclaré ; ce que l'on voit ; la source). Ni chapitres, ni grandes étiquettes.
Ordre : la prise, sa lumière, le passage, PUIS les textes. Version sobre du 31 décembre 2026 : plus aucun coup de zoom. Aucun effet ne touche un texte ; aucun effet sur la foule ; « Simulation, pas une alerte officielle » reste pendant les simulations.
"""
import glob, importlib.util, json, math, os, re, subprocess, sys
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__))


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


F, MP = module("film_arbre"), module("film_pro_montage"); E, VM, COURT, MT, FP = MP.E, MP.VM, MP.COURT, MP.MT, F.FP; texte, large, carte, rond, mot, bloc, Carton, vide = MP.texte, MP.large, MP.carte, MP.rond, MP.mot, MP.bloc, MP.Carton, MP.vide
L, H, IPS, TEMPS = 1920, 1080, 25, F.TEMPS; T, FIN, D, PLAN = F.DEBUT, F.FIN, F.D, F.PLAN; N = round(D * IPS); ORDRE = list(PLAN); GX, GY = COURT.GX, COURT.GY
ATELIER = F.ATELIER; NEUVES = os.path.join(ATELIER, "prises"); ANCIENNES = os.path.join(F.ANCIEN, "prises"); SON = os.path.join(ATELIER, "son_final.wav"); SORTIE = os.path.join(ATELIER, "film.mp4")
BLANC, PALE, OR, NUIT, PASTILLE = MP.BLANC, MP.PALE, MP.OR, MP.NUIT, MP.PASTILLE; GAUCHE, BAS, EPS = 64, H - 48, 1e-4; lisse = lambda a, b, t: E.lisse((t - a) / (b - a))

# ---------------------------------------------------------------- la lumière de chaque prise
CARTES = {"Y_epoque", "J_chauffage", "Y_ppri", "Y_ilots", "X_crue"}      # leurs teintes doivent rester celles des légendes
FORCE = {"I_loire": .3, "X_retour": .3, "L_eau": .35}      # étalonnage ; sinon .5, et .4 sur les cartes
GAMMA = {"J_chauffage": .84, "I_loire": .92, "X_laser": .92, "L_eau": 1.12, "X_retour": .86}      # sous 1, on relève les ombres
HALO = {"X_retour": .16, "X_laser": .16}
SANS_VIGNETTE = CARTES | {"arbre"}      # sous la fiche de la page, pas de coin assombri


class Prises:
    """Lit les prises à l'image demandée, les met à leur lumière et garde les dernières."""
    def __init__(self): self.p, self.vu = {}, {}
    def __call__(self, nom, k):
        e = F.ETIRE.get(nom)      # une prise étirée : entre deux de ses images, on les fond l'une dans l'autre
        if not e: return self.une(nom, k)
        A, B = zip(*e); f = float(np.interp(k, A, B)) if k <= A[-1] else k - (A[-1] - B[-1]); i = int(f + 1e-6); a = f - i
        return self.une(nom, i) if a < .02 else np.clip(self.une(nom, i).astype(np.float32) * (1 - a) + self.une(nom, i + 1).astype(np.float32) * a + .5, 0, 255).astype(np.uint8)
    def une(self, nom, k):
        g = self.vu.setdefault(nom, {})
        if nom not in self.p: self.p[nom] = COURT.Plan(NEUVES if nom[0] in "XY" else ANCIENNES, nom)
        k = min(max(0, k), self.p[nom].n - 1)
        if k not in g:
            g[k] = np.asarray(self.soigne(nom, np.array(self.p[nom].image(k)), k))
            for q in list(g)[:-14]: del g[q]
        return g[k]
    def soigne(self, nom, x, k):
        im = E.pil(x); g = GAMMA.get(nom, 1.)
        if nom == "I_loire": g -= .20 * lisse(1., 1.8, (k - PLAN["communes"]["image"]) / IPS)      # vue de très haut, la photo aérienne est sombre
        if g != 1: im = im.point([round(255 * (v / 255) ** g) for v in range(256)] * 3)
        if nom in HALO: im = E.pil(E.halo(im, HALO[nom]))
        return E.etalonne(im, FORCE.get(nom, .4 if nom in CARTES else .5), carte=nom in CARTES)


# ---------------------------------------------------------------- les textes
def ligne(e, x=GAUCHE, bas=BAS):
    """La légende du film, sur une ligne : la pastille ; ce que l'on voit ; la source, plus pâle. Si c'est trop long, la source passe dessous."""
    p, quoi, source = e; lp = large(p, 24, 1.5) + 34; a = x + 14 + lp + 18; w1 = a - x + large(quoi, 34) + 26; ws = large(source, 26); deux = w1 + 14 + ws + 4 > L - 2 * GAUCHE; w = max(w1, a - x + ws + 26) if deux else w1 + 14 + ws + 4; h = 96 if deux else 60; y = bas - h
    im = carte((x, y, x + w, bas), 18, 204); d = ImageDraw.Draw(im); rond(d, (x + 14, y + 11, x + 14 + lp, y + 49), 19, (*PASTILLE[p], 255)); texte(im, (x + 14 + 17, y + 39), p, 24, 1.5, NUIT); texte(im, (a, y + 42), quoi, 34, .1, BLANC)
    texte(im, (a, y + 80) if deux else (a + large(quoi, 34) + 22, y + 41), source, 26, .1, PALE); return Carton(im), y


def fleche(): return MP.fleche()


# ---------------------------------------------------------------- le film
DUREES = MP.DUREES      # la longueur de chaque passage, centré sur la coupe


class Film:
    def __init__(self):
        F.verifie(); self.P = Prises(); self.ACC = json.load(open(os.path.join(ATELIER, "accents.json"))); assert abs(self.ACC["duree"] - D) < .01, "accents.json n'est pas celui de ce minutage : relancer film_arbre_son.py"; self.champ = {}
        # les légendes : (début, fin, carton)
        self.cartons = []; haut = {}
        for n, p in PLAN.items():
            if p["eti"]: c, haut[n] = ligne(p["eti"]); self.cartons.append((T[n] + (.3 if n in ("copie", "laser") else 0), FIN["carte" if n == "communes" else n], c))
        for n in ("epoque", "ppri"): self.cartons.append((T[n] + .1, FIN[n], MP.legende(F.LEGENDES[n], None, haut[n])))
        s = F.SIMULATION; w = large(s, 32) + 60; im = carte((L - 56 - w, 48, L - 56, 112), 18, 220); ImageDraw.Draw(im).rounded_rectangle((L - 56 - w, 48, L - 56, 112), 18, outline=(255, 190, 98, 255), width=2); texte(im, (L - 56 - w / 2, 91), s, 32, .1, (255, 226, 178), "c"); self.simu = Carton(im)
        # le clic sur le platane : là où la page l'a reçu pendant la prise
        d = " ".join(json.load(open(os.path.join(NEUVES, "X_ouvre.json")))["dit"]); m = re.search(r"PIXEL (\d+) (\d+)", d); assert m, "la prise X_ouvre ne dit pas où est tombé le clic"; self.clic = (int(m[1]), int(m[2])); self.souris = fleche()
        # le titre, et « Et si… ? »
        self.titre = E.Titre("Nantes, jumeau numérique 3D", 96, 92, 868, espace=.3); self.sous = [mot(96, 936, "Une copie de la ville sur ordinateur, à explorer et à interroger", 43, (240, 244, 248), e=.2), mot(96, 998, "Projet personnel et indépendant", 38, (232, 238, 244), e=.3)]
        self.etsi = E.Titre("Et si…?", 230, L / 2, 600, "c")      # les blancs des deux signes font déjà une espace fine
        # les communes, les sources, la chaleur, les causes d'une inondation, le bouchon vaseux
        self.communes = bloc([("24 communes", 84, BLANC)]); self.nantes_ = {}; self.cadres = next(p for p in FP.PLANS if p["nom"] == "I_loire")["cadres"]
        self.sources = bloc([("99 sources de données", 84, BLANC), ("toutes citées dans la page, avec leur date", 40, PALE)])
        self.cartons.append((T["ilots"] + .1, FIN["ilots"], MP.legende(F.LEGENDES["ilots"], None, haut=48)))
        self.ilots = []; self.vues = {p["nom"]: p["cadres"] for p in F.PLANS}
        for nom, com, _, _, v, cote in F.ILOTS:      # l'étiquette est dessinée autour du point (960, 540), puis posée sur le sien à chaque image
            w = max(large(nom, 36), large(f"{com} · {v} °C", 28)) + 40; x0 = 960 + 34 if cote == "d" else 960 - 34 - w; im = carte((x0, 540 - 46, x0 + w, 540 + 46), 14, 214); d = ImageDraw.Draw(im); d.ellipse((960 - 20, 540 - 20, 960 + 20, 540 + 20), outline=(255, 255, 255, 255), width=5); d.ellipse((960 - 5, 540 - 5, 960 + 5, 540 + 5), fill=(255, 255, 255, 255))
            texte(im, (x0 + 20, 540 - 6), nom, 36, .1, BLANC); texte(im, (x0 + 20, 540 + 32), f"{com} · {v} °C", 28, .1, PALE); self.ilots.append(Carton(im))
        self.causes = [bloc([(("+ " if i else "") + c, 62, BLANC)], 96, 190 + 118 * i) for i, c in enumerate(F.CAUSES)]; self.frise = self.calendrier(); self.velos = self.annees()
        # la fin
        q = Image.open(os.path.join(ICI, "teaser_qr.png")).convert("L"); c = 14; b = q.width * c + 6 * c; j = vide(); x, y = 1300, 190; ImageDraw.Draw(j).rounded_rectangle((x, y, x + b, y + b), 24, fill=(255, 255, 255, 255)); n = Image.new("RGBA", q.size, (0, 0, 0, 0)); n.putalpha(q.point(lambda v: 255 - v)); j.alpha_composite(n.resize((q.width * c, q.width * c), Image.NEAREST), (x + 3 * c, y + 3 * c)); self.qr = Carton(j)
        self.jouer = E.Titre("À vous de jouer.", 72, x + b / 2, y + b + 92, "c", espace=.2)
        self.fin = [E.Titre("Nantes,", 116, 110, 330), E.Titre("jumeau numérique 3D", 88, 110, 446)]; self.adresse = [mot(112, 572, "Voir le code et la méthode :", 46, (240, 244, 248), e=.3), mot(112, 646, "github.com/alanent/eau-nantes-sud", 58, OR, e=.5), mot(112, 736, "Projet personnel et indépendant, sans lien avec Nantes Métropole", 36, (240, 244, 248), e=.2)]
        K = ["Données : IGN, Nantes Métropole, Naolib, SNCF Voyageurs, CSTB, INSEE, Hub'Eau et Vigicrues, Météo-France, Open-Meteo, VigiEau,", "Air Pays de la Loire, ARS Pays de la Loire, ministère de l'Intérieur (SSMSI), DDTM de la Loire-Atlantique, USGS et NASA, Base Adresse Nationale,", "© les contributeurs d'OpenStreetMap. Voix de synthèse, musique originale."]
        self.credits = [mot(L / 2, H - 132 + 42 * i, k, 27, (232, 238, 244), "c", .1) for i, k in enumerate(K)]; self.voile = (.26 + .24 * np.clip((1000 - GX) / 700, 0, 1) + .34 * np.clip((GY - 720) / 260, 0, 1) - .20 * np.exp(-((GX - 1010) / 230) ** 2 - ((GY - 270) / 130) ** 2))[..., None].clip(0, .72)      # plus clair autour du château, entre le titre et le code

    # ------------------------------------------------ les images des plans
    def image_de(self, n, t): return PLAN[n]["image"] + int((t - T[n]) * IPS + .5 + EPS)
    def vue(self, n, t):
        """Ce que montre le plan n à la seconde t, sans passage."""
        k = self.image_de(n, t)
        return self.P(PLAN[n]["prise"], k)
    def passage(self, n, t):
        """La coupe d'entrée du plan n."""
        nom, q = F.ENTREES[n]; A, B = self.vue(ORDRE[ORDRE.index(n) - 1], t), self.vue(n, t); dt = t - T[n]; d = DUREES[nom]
        if nom == "file": return E.file(A, B, dt, d, q["sens"])
        if nom == "plonge": return E.plonge(A, B, dt, d, tuple(q.get("centre", (.5, .5))), q.get("force", 1.6))
        if nom == "trait": u = dt / d + .5; return MP.trait(A, B, L * (1.04 * E.lisse(u) - .02))
        if nom == "fondu": return E.rend(Image.blend(E.pil(A), E.pil(B), E.lisse(dt / d + .5)))
        if n not in self.champ: self.champ[n] = np.clip(1 - GY / H + VM.BORD * .22, 0, 1).astype(np.float32)
        return E.balaye(A, B, dt, self.champ[n], d)
    def decor(self, t):
        n = max((k for k in ORDRE if T[k] <= t + EPS), key=lambda k: T[k]); s = ORDRE[min(len(ORDRE) - 1, ORDRE.index(n) + 1)]
        for k in (n, s):
            if k in F.ENTREES and abs(t - T[k]) < DUREES[F.ENTREES[k][0]] / 2 - EPS: x = self.passage(k, t); break
        else: x = self.vue(n, t)
        dt = t - T[n] + EPS
        if n == "essayer":      # « Et si… ? » fait partie du plan : la plongée vers la crue le traverse
            a = T[n] + F.ETSI * TEMPS; x = E.flottant(x) * (1 - .30 * lisse(a - .1, a + .2, t)); x = self.etsi.frappe(np.clip(x, 0, 255).astype(np.uint8), t - a)
        if t < .75: x = E.bandes(x, 1 - lisse(.5, .7, t))
        return x

    # ------------------------------------------------ ce que l'on dessine
    def annees(self):
        """La mémoire des mesures : les vélos comptés par jour, mois après mois depuis 2020 (film_arbre_velos.json), à dévoiler de gauche à droite ; puis ce qui sera gardé à son tour. Rend le fond, les barres, et les trois mots de la suite."""
        V = F.velos_mois(); S = V["par_jour"]; n = len(S); a0 = V["de"][0]; x0, x1, y0 = 64, L - 64, 560; g0 = x0 + 44; g, w = g0 + 112, x1 - x0 - 88 - 112; pj = w / n; yb = y0 + 262; hm = 150; haut = 25000; VERT = (47, 208, 176); assert max(S) <= haut and n % 12 == 0
        fond = carte((x0, y0, x1, y0 + 388), 22, 222); d = ImageDraw.Draw(fond); texte(fond, (g0, y0 + 62), f"Vélos comptés par jour, mois après mois, depuis {a0}", 44, .1, BLANC)
        for v in (10000, 20000): y = yb - hm * v / haut; d.line((g, y, g + w, y), fill=(255, 255, 255, 70), width=2); texte(fond, (g - 18, y + 9), f"{v // 1000} 000", 26, .1, PALE, "d")      # l'échelle à gauche, hors des barres
        d.line((g, yb, g + w, yb), fill=(255, 255, 255, 150), width=2)
        for a in range(n // 12): d.line((g + 12 * a * pj, yb, g + 12 * a * pj, yb + 12), fill=(255, 255, 255, 150), width=2); texte(fond, (g + (12 * a + 6) * pj, yb + 42), str(a0 + a), 28, .1, PALE, "c")
        y = y0 + 356; x = g0; texte(fond, (x, y), "MESURÉ", 24, 1.5, PASTILLE["MESURÉ"]); x += large("MESURÉ", 24, 1.5) + 24; texte(fond, (x, y), f"{len(V['compteurs'])} compteurs présents sans interruption depuis janvier {a0}", 30, .1, BLANC)
        barres = vide(); d = ImageDraw.Draw(barres)
        for i, v in enumerate(S): d.rectangle((g + i * pj + 2, yb - hm * v / haut, g + (i + 1) * pj - 2, yb - 1), fill=(*VERT, 255))
        mots = []; x = g + w
        for m in reversed(F.VELOS_SUITE): x -= large(m, 30, .1); p = vide(); texte(p, (x, y), m, 30, .1, BLANC); mots.insert(0, Carton(p)); x -= 44
        p = vide(); x -= large("À VENIR", 24, 1.5) - 20; texte(p, (x, y), "À VENIR", 24, 1.5, OR)
        return Carton(fond), np.asarray(barres).astype(np.float32), [Carton(p), *mots], (g, w)
    def calendrier(self):
        """Le risque d'eau trouble à la Roche, jour après jour, pendant l'année montrée : la bande des jours (calculé) et les analyses (mesuré). Rend le fond, la bande entière et les points, à dévoiler de gauche à droite."""
        import calendar
        C, A = F.bouchon_annee(); nj = len(C); x0, x1, y0 = 64, L - 64, 560; g, w = x0 + 44, x1 - x0 - 88; pj = w / nj; yb = y0 + 150; hb = 64; TEINTES = [(233, 223, 198), (207, 167, 102), (141, 91, 42)]
        fond = carte((x0, y0, x1, y0 + 388), 22, 222); d = ImageDraw.Draw(fond); texte(fond, (g, y0 + 62), f"En {F.BOUCHON_AN}, devant l'usine d'eau potable de la Roche", 44, .1, BLANC); d.rectangle((g, yb, g + w, yb + hb), fill=(255, 255, 255, 26)); j = 0
        for m in range(12):
            n_ = calendar.monthrange(F.BOUCHON_AN, m + 1)[1]; d.line((g + j * pj, yb + hb, g + j * pj, yb + hb + 12), fill=(255, 255, 255, 150), width=2); texte(fond, (g + (j + n_ / 2) * pj, yb + hb + 42), "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()[m], 26, .1, PALE, "c"); j += n_
        y = y0 + 300; x = g
        for c, m in (("CALCULÉ", None), *zip(TEINTES, ("risque faible", "moyen", "fort")), ((60, 70, 80), "Loire haute : pas de calcul")):
            if m is None: texte(fond, (x, y + 10), c, 24, 1.5, PASTILLE[c]); x += large(c, 24, 1.5) + 24; continue
            rond(d, (x, y - 16, x + 30, y + 14), 7, (*c, 255)); texte(fond, (x + 42, y + 10), m, 30, .1, BLANC); x += 42 + large(m, 30, .1) + 34
        y += 54; x = g; texte(fond, (x, y + 10), "MESURÉ", 24, 1.5, PASTILLE["MESURÉ"]); x += large("MESURÉ", 24, 1.5) + 24; d.ellipse((x + 2, y - 14, x + 28, y + 12), fill=(255, 255, 255, 255), outline=(20, 30, 40, 255), width=3); m = f"eau trouble ({F.BOUCHON_ANALYSES[1]} analyses sur {F.BOUCHON_ANALYSES[0]})"; texte(fond, (x + 42, y + 10), m, 30, .1, BLANC); x += 42 + large(m, 30, .1) + 34
        d.ellipse((x + 6, y - 10, x + 24, y + 8), outline=(255, 255, 255, 230), width=3); texte(fond, (x + 42, y + 10), "eau plus claire", 30, .1, BLANC); x += 42 + large("eau plus claire", 30, .1) + 44; texte(fond, (x, y + 10), F.BOUCHON_NOTE, 26, .1, PALE)
        bande = vide(); d = ImageDraw.Draw(bande)
        for i, c in enumerate(C): d.rectangle((g + i * pj, yb, g + (i + 1) * pj, yb + hb), fill=(*TEINTES[c], 255) if c is not None else (60, 70, 80, 255))
        points = []
        for i, q in A:
            p = vide(); d = ImageDraw.Draw(p); cx = g + (i + .5) * pj; cy = yb - 26
            if q: d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(255, 255, 255, 255), outline=(20, 30, 40, 255), width=3)
            else: d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), outline=(255, 255, 255, 230), width=3)
            points.append((cx, Carton(p)))
        return Carton(fond), np.asarray(bande).astype(np.float32), points, (g, w)
    def nantes(self, x, t):
        """Le nom de Nantes, posé sur la commune."""
        k = lisse(T["communes"] + 1.75, T["communes"] + 1.95, t)
        if k <= 0: return
        c = self.cadres[min(len(self.cadres) - 1, max(0, self.image_de("communes", t)))]; a, b = VM.ecran(c, 900, -1700); cle = (round(a), round(b))
        if cle not in self.nantes_: self.nantes_ = {cle: mot(a, b, "Nantes", 46, ancre="c")}
        self.nantes_[cle].pose(x, k)

    # ------------------------------------------------ l'image finie
    def image(self, t):
        x = E.flottant(self.decor(t)); n = max((k for k in ORDRE if T[k] <= t + EPS), key=lambda k: T[k]); dt = t - T[n] + EPS
        if PLAN[n]["prise"] not in SANS_VIGNETTE and n not in SANS_VIGNETTE: x *= COURT.VIGNETTE
        if n == "arbre":      # la souris va jusqu'au platane, clique, et un cercle le désigne ; la fiche, elle, est celle de la page
            px, py = self.clic; k = E.freine((t - .08) / (F.CLIC - .14)); u, v = px + 380 * (1 - k), py + 300 * (1 - k); r = t - F.CLIC
            if r > 0: q = np.sqrt((GX - px) ** 2 + (GY - py) ** 2); m = np.clip(5 - np.abs(q - 26 - 110 * min(1, r / .4) ** .6), 0, 1)[..., None] * (1 - lisse(1., 1.4, r)); x = x * (1 - m) + 255 * m
            VM.colle(x, self.souris, u + 33, v + 88 - (6 if 0 <= r < .1 else 0), 1, lisse(.04, .16, t) * (1 - lisse(1.1, 1.4, r)))
        if n == "titre":
            a = T[n]; x *= 1 - .52 * lisse(a - .1, a + .3, t) * (np.clip((GY - 640) / 330, 0, 1) * np.clip(1.35 - GX / 1500, 0, 1))[..., None]; x = E.flottant(self.titre.frappe(np.clip(x, 0, 255).astype(np.uint8), t - a + EPS)); [c.pose(x, lisse(a + .4 + .3 * i, a + .56 + .3 * i, t), dx=-24 * (1 - lisse(a + .4 + .3 * i, a + .56 + .3 * i, t))) for i, c in enumerate(self.sous)]
        if n in ("communes", "carte"):      # la carte entière reste un temps de plus, dans le silence
            dc = t - T["communes"] + EPS; self.nantes(x, t)
            if dc >= 1.8: self.communes.pose(x, 1, s=1 + .3 * (1 - E.freine((dc - 1.8 + .02) / .16)))
        if n == "plonge": u = E.freine((dt - .3) / .16) if dt > .3 else 0; self.sources.pose(x, u, dx=-26 * (1 - u))
        if n == "ilots":      # les zones les plus chaudes, nommées une à une, chacune suivie par son étiquette
            c = self.vues["Y_ilots"]; c = c[min(len(c) - 1, max(0, self.image_de(n, t)))]
            for i, (q, im) in enumerate(zip(F.ILOTS, self.ilots)):
                a = (F.ILOTS_A + i) * TEMPS; u = E.freine((dt - a + .02) / .16) if dt > a - .02 else 0
                if u > 0: px, py = VM.ecran(c, q[2], q[3]); im.pose(x, min(1, u * 1.5), dx=px - 960, dy=py - 540, s=1 + .25 * (1 - u))
        if n == "crue":      # les quatre causes, écrites quand la voix les dit
            for c, (a, _) in zip(self.causes, F.PAROLE["risque"][1:5]): u = E.freine((t - a + .1) / .16) if t > a - .1 else 0; c.pose(x, u, dx=-26 * (1 - u))
        if n == "histoire":      # les années se dévoilent de gauche à droite ; puis, quand la voix le dit, ce qui sera gardé à son tour
            fond, barres, mots, (g, w) = self.velos; u = lisse(.5, .9, dt); fond.pose(x, u, dy=24 * (1 - u)); v = E.lisse((dt - 1.5) / 4.5); k = round(g + w * v)
            if v > 0: z = x[:, g:k]; al = barres[:, g:k, 3:] / 255; z *= 1 - al; z += barres[:, g:k, :3] * al
            for i, c in enumerate(mots): a = F.SUITE_T[i]; c.pose(x, E.freine((t - a + .1) / .2) if t > a - .1 else 0)
        if n == "bouchon":      # l'année se dévoile de gauche à droite, pendant que la voix l'explique
            fond, bande, points, (g, w) = self.frise; u = lisse(.5, .9, dt); fond.pose(x, u, dy=24 * (1 - u)); v = E.lisse((dt - 1.6) / (PLAN[n]["temps"] * TEMPS - 5.2)); k = round(g + w * v)
            if v > 0: z = x[:, g:k]; al = bande[:, g:k, 3:] / 255; z *= 1 - al; z += bande[:, g:k, :3] * al
            for cx, p in points:
                if cx <= k and v > 0: p.pose(x, 1)
        for a, b, c in self.cartons:
            if a - EPS <= t < b - EPS: u = E.freine((t - a + .02) / .16); c.pose(x, u, dx=-26 * (1 - u))
        if T["crue"] - EPS <= t < FIN["crue"] - EPS or T["immeuble"] - EPS <= t < FIN["immeuble"] - EPS: self.simu.pose(x)      # pas sur le bouchon vaseux, qui n'est pas une simulation
        if t >= T["fin"] - .3:
            a = T["fin"]; x *= 1 - self.voile * lisse(a - .3, a + .3, t)
            if t >= a: y = np.clip(x, 0, 255).astype(np.uint8); y = self.fin[0].frappe(y, t - a - .04); y = self.fin[1].frappe(y, t - a - .19); y = self.jouer.frappe(y, t - self.ACC["voix"]["jouer"][0] + .04); x = E.flottant(y)
            [c.pose(x, lisse(a + .5 + .12 * i, a + .7 + .12 * i, t), dx=-24 * (1 - lisse(a + .5 + .12 * i, a + .7 + .12 * i, t))) for i, c in enumerate(self.adresse)]; [c.pose(x, lisse(a + .9, a + 1.2, t)) for c in self.credits]; a = T["jouer"]
            if t >= a - EPS: self.qr.pose(x, 1, s=1 + .14 * (1 - E.freine((t - a + .02) / .16)))
        if t < .3: x *= E.lisse(t / .3)
        return np.clip(x, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- fabriquer
def morceau(q):
    a, b, f = q; I = Film(); e = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS), "-i", "-", "-c:v", "libx264", "-threads", "3", "-preset", "veryfast", "-crf", "13", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709:out_range=tv", f], stdin=subprocess.PIPE)
    for i in range(a, b): e.stdin.write(I.image(i / IPS).tobytes())
    e.stdin.close(); return e.wait(), {n: sorted(int(k) for k in p.casse) for n, p in I.P.p.items() if p.casse}


def film():
    TR = os.path.join(ATELIER, "morceaux"); os.makedirs(TR, exist_ok=True); Q = 8; K = [round(N * i / Q) for i in range(Q + 1)]; P_ = [f"{TR}/{i}.mp4" for i in range(Q)]
    with get_context("spawn").Pool(2, maxtasksperchild=1) as p: r = p.map(morceau, [(K[i], K[i + 1], P_[i]) for i in range(Q) if not (os.environ.get("REPRENDRE") and os.path.exists(P_[i]))], chunksize=1)      # REPRENDRE=1 : garde les morceaux déjà faits
    assert all(c == 0 for c, _ in r), r; print("images cassées remplacées :", {k: v for _, d in r for k, v in d.items()} or "aucune"); l = TR + "/liste.txt"; open(l, "w").write("".join(f"file '{f}'\n" for f in P_))
    v = ["-c:v", "libx264", "-threads", "6", "-preset", "slow", "-b:v", "6400k", "-maxrate", "14000k", "-bufsize", "20000k", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-passlogfile", TR + "/passe"]; c = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", l]
    subprocess.run([*c, "-map", "0:v", *v, "-pass", "1", "-t", str(D), "-f", "null", "-"], check=True)
    subprocess.run([*c, "-i", SON, "-i", SON.replace(".wav", ".srt"), "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:s", "mov_text", "-disposition:s:0", "0", "-metadata:s:s:0", "language=fra", "-metadata:s:a:0", "language=fra", "-metadata", "title=Nantes, jumeau numérique 3D", *v, "-pass", "2", "-c:a", "aac", "-ar", "48000", "-b:a", "224k", "-movflags", "+faststart", "-t", str(D), SORTIE], check=True); VM.eteint(SORTIE); [os.remove(f) for f in glob.glob(TR + "/*")]; os.rmdir(TR); print(SORTIE, round(os.path.getsize(SORTIE) / 1e6, 1), "Mo")


def controle():
    """Relit le film fini, image par image."""
    i = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", SORTIE], capture_output=True, text=True).stdout); v = i["streams"][0]; print({k: v[k] for k in ("width", "height", "r_frame_rate", "nb_frames", "pix_fmt")}, [s["codec_name"] for s in i["streams"]], i["format"]["duration"], "s,", round(int(i["format"]["size"]) / 1e6, 1), "Mo")
    TR = os.path.join(ATELIER, "essais", "montage"); os.makedirs(TR, exist_ok=True); p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "4", "-i", SORTIE, "-map", "0:v", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); ecl = E.Eclairs(); w, h = 480, 270; f = MT.police(24); nb = math.ceil(D * 2); A = Image.new("RGB", (8 * (w + 6), math.ceil(nb / 8) * (h + 34)), NUIT); C = [n for n in ORDRE if T[n]]; dec = (-6, -3, -1, 0, 1, 3, 6); B = Image.new("RGB", (len(dec) * (320 + 4), len(C) * (180 + 30)), NUIT); da, db = ImageDraw.Draw(A), ImageDraw.Draw(B); qr = []; Y = []
    for k in range(N):
        b = p.stdout.read(L * H * 3); x = Image.frombuffer("RGB", (L, H), b); ecl.voit(x); Y.append((np.asarray(x.resize((48, 27), Image.BOX)).astype(np.float32) / 255) ** 2.2 @ np.array([.2126, .7152, .0722], np.float32)); j = round(k * 2 / IPS)
        if k == math.ceil(j * IPS / 2 - 1e-9): c, l = j % 8, j // 8; A.paste(x.resize((w, h), Image.LANCZOS), (c * (w + 6), l * (h + 34) + 30)); da.text((c * (w + 6) + 6, l * (h + 34) + 2), f"{k / IPS:.2f} s".replace(".", ","), font=f, fill=(255, 226, 178))
        for l, n in enumerate(C):
            e = k - round(T[n] * IPS)
            if e in dec: c = dec.index(e); B.paste(x.resize((320, 180), Image.LANCZOS), (c * 324, l * 210 + 28)); db.text((c * 324 + 4, l * 210 + 2), f"{n} {e:+d}", font=MT.police(20), fill=(255, 226, 178))
        if k >= T["jouer"] * IPS and k % 5 == 0: g = f"{TR}/qr_{k}.jpg"; x.resize((960, 540), Image.LANCZOS).save(g, quality=80); qr.append((k, g))      # à moitié taille et comprimé, comme sur un petit écran
    ev = []      # un éclair vrai : au moins un quart de l'écran change ENSEMBLE de plus de 10 %, en 5 images au plus, puis l'inverse
    for k in range(5, len(Y)):
        q, bas = Y[k] - Y[k - 5], np.minimum(Y[k], Y[k - 5]) < .8; u, z = ((q > .1) & bas).mean(), ((q < -.1) & bas).mean(); s = 1 if u > .25 and u > z else -1 if z > .25 else 0
        if s and (not ev or s != ev[-1][1]): ev.append((k / IPS, s))
    m = max((sum(a <= b < a + 1 for b, _ in ev), a) for a, _ in ev) if ev else (0, 0); print("éclairs d'ensemble dans la pire seconde (3 au plus) :", m[0] / 2, "vers", m[1], "s ; compteur prudent, case par case :", ecl.pire, "; images rouges de suite :", ecl.rouge)
    s = TR + "/qr.swift"; open(s, "w").write(MP.SWIFT); subprocess.run(["swiftc", "-O", s, "-o", TR + "/qr"], check=True); r = subprocess.run([TR + "/qr", *[g for _, g in qr]], capture_output=True, text=True).stdout.splitlines(); bon = [k / IPS for (k, _), l in zip(qr, r) if l == "https://github.com/alanent/eau-nantes-sud"]; print("code QR relu sur", len(bon), "images sur", len(qr), ", de", min(bon, default=0), "à", max(bon, default=0), "s"); [os.remove(g) for _, g in qr]
    A.save(os.path.join(ATELIER, "planche_film.jpg"), quality=86); B.save(TR + "/planche_coupes.jpg", quality=88)


if __name__ == "__main__":
    q = sys.argv[1]
    if q == "image":
        I = Film(); TR = os.path.join(ATELIER, "essais", "montage"); os.makedirs(TR, exist_ok=True)
        for a in sys.argv[2:]: Image.fromarray(I.image(float(a))).save(f"{TR}/{float(a):06.2f}.jpg", quality=88)
    else: {"film": film, "controle": controle}[q]()
