"""Monte le film court : plans de film_court.py, transitions, liste des données, fin sur le code.

  .venv/bin/python -I cartes/jumeau/film_court_montage.py <dossier des plans> <son.wav> <sortie.mp4> [image à 12.5 24 …]

Avec des temps à la fin, le script n'écrit que ces images (sortie_12.5.jpg). Sinon il calcule le film en trois morceaux à la fois.
"""
import importlib.util, json, os, subprocess, sys
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__))


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


M = module("monter_teaser"); texte, couche, pose, lisse = M.texte, M.couche, M.pose, M.lisse
L, H, IPS, D = 1920, 1080, 25, 60.0; PAGE = os.path.join(ICI, "..", "..", "app", "site", "jumeau"); NUIT = np.array([9, 14, 26], np.float32)
# Quand chaque plan commence dans le film. Les lieux débordent un peu de chaque côté, pour le balayé.
DEBUT = {"A_balade": 0, "B1_lu": 14.8, "B2_mairie": 16.3, "B3_graslin": 17.8, "B4_elephant": 19.3, "B5_cigale": 20.8, "C_loire": 24.0, "D_crue": 38.8, "E_tempete": 43.4, "F_foule": 46.6, "G_immeuble": 50.2, "H_fin": 54.4}
BALAIS = [(15, "A_balade", "B1_lu", 1), (16.5, "B1_lu", "B2_mairie", -1), (18, "B2_mairie", "B3_graslin", 1), (19.5, "B3_graslin", "B4_elephant", -1), (21, "B4_elephant", "B5_cigale", 1)]
# (début, fin, d'un plan, à l'autre, forme) : la caméra est la même dans les deux plans.
FONDUS = [(38.85, 39.4, "C_loire", "D_crue", "cercle"), (43.42, 44.0, "D_crue", "E_tempete", "droite"), (46.62, 47.2, "E_tempete", "F_foule", "cercle"), (50.22, 50.8, "F_foule", "G_immeuble", "gauche"), (54.42, 55.0, "G_immeuble", "H_fin", "droite")]
NOMS = [(15.15, 16.4, "La tour LU"), (16.65, 17.9, "L'hôtel de ville"), (18.15, 19.4, "Le théâtre Graslin"), (19.65, 20.9, "Le Grand Éléphant"), (21.15, 22.4, "La Cigale"), (22.75, 23.9, "126 lieux à visiter")]
# Le nom court de chaque source affichée dans la page (couches/dates.json). None : calculé par le projet, donc pas montré ici comme une donnée ouverte.
COURTS = {"hubeau_loire": "Hauteur de la Loire", "vigicrues_prevision": "Prévisions de crue", "maree_calculee": None, "pente_loire": None, "open_meteo": "Météo", "hubeau_sevre": "Hauteur de la Sèvre", "fluidite_nm": "Fluidité du trafic", "parkings_nm": "Places de parking", "air_apl": "Qualité de l'air", "pollens_nantes": "Pollens", "memoire_direct": None, "retards_naolib": "Trams et bus en direct", "retards_sncf": "Retards des trains", "alertes_nm": "Alertes de la ville", "agenda_nm": "Agenda des sorties",
          "lidar_hd": "LiDAR HD", "relief": "Relief", "bdtopo_batiments": "Bâtiments", "ortho_hr": "Photo aérienne", "cosia": "Occupation du sol", "panoramax": "Photos de rue", "luminaires_nm": "Lampadaires", "mobilier_nm": "Passages piétons", "mobilier_osm": "Bancs et fontaines", "mobilier_osm_vie": "Terrasses de café", "lieux_osm": "Monuments", "terrains_osm": "Terrains de sport", "clos_osm": "Murs et haies", "hauts_osm": "Cheminées et grues", "parcs_osm": "Bassins et escaliers", "ajouts_osm": "Jardins",
          "wikidata": "Dates et auteurs", "bdtopo_hydro": "Cours d'eau", "sevre_barrage": None, "berges_loire": None, "objets_lidar": None, "oeuvres_osm": "Statues et œuvres", "cimetieres": None, "ban": "Adresses", "bdtopo_lieux": "Lieux nommés", "communes": None, "merimee": "Monuments historiques", "bdtopo_routes_rails": "Rues, ponts et rails", "gtfs_naolib": "Horaires trams et bus", "gtfs_sncf": "Horaires des trains", "rails_osm": "Voies ferrées", "velo_comptages": "Comptages de vélos", "velo_boucles": "Compteurs de vélos",
          "chronologie_wp": "Histoire de Nantes", "chaleur_nm": "Réseaux de chaleur", "bdnb": "Fiches des bâtiments", "insee_rp": "Population", "filosofi": "Revenus", "dvf": "Prix de vente", "ore": "Électricité et gaz", "contours_iris": "Quartiers", "insee_bpe": "Écoles et services", "plum": "Plan d'urbanisme", "arbres_nm": "Arbres", "bdforet": "Forêts", "haies": "Haies", "zones_humides": "Zones humides", "znieff1": "Nature remarquable", "natura2000": "Natura 2000", "fraicheur_nm": "Lieux frais", "lcz": "Formes de la ville", "soleil_calcule": None,
          "sols_cosia": "Sols perméables", "icu": "Îlots de chaleur", "bruit": "Bruit", "argiles": "Sols argileux", "nappes": "Remontées de nappe", "icpe": "Sites industriels", "piezometres": "Nappes souterraines", "ppri": "Zones inondables", "reperes_crue": "Repères de crue", "ruissellement": None, "crue_simulation": None, "hubeau_historique": "Débits passés", "meteofrance_pluie": "Pluie depuis 1975", "journees_mesures": "Journées passées"}
QUI = [("IGN", "IGN", (150, 226, 190)), ("Naolib", "Naolib", (255, 214, 120)), ("Nantes Métropole", "Nantes Métropole", (255, 214, 120)), ("OpenStreetMap", "OpenStreetMap", (255, 176, 140)), ("Hub'Eau", "Hub'Eau", (140, 206, 255)), ("Vigicrues", "Vigicrues", (140, 206, 255)), ("INSEE", "INSEE", (214, 190, 255)), ("Météo-France", "Météo-France", (140, 206, 255))]
T0, PAS, PAR = 33.4, .05, 18


def sources():
    """Les données ouvertes de la page, avec leur producteur : rien qui ne soit dans la fenêtre « Sources »."""
    d = json.load(open(os.path.join(PAGE, "couches", "dates.json")))["sources"]; d = [s for s in d if s["id"] in COURTS]; assert {s["id"] for s in d} == set(COURTS), "une source du film a disparu"; r = []      # les sources arrivées après ce film n'y sont pas
    for s in d:
        if COURTS[s["id"]] is None: continue
        p = s["producteur"]; q = next(((n, c) for k, n, c in QUI if p.startswith(k) or k == "OpenStreetMap" and k in p), None) or ({"open_meteo": "Open-Meteo", "pollens_nantes": "Pollinarium", "panoramax": "Panoramax", "wikidata": "Wikidata", "merimee": "Culture", "chronologie_wp": "Wikipédia", "dvf": "data.gouv.fr", "contours_iris": "INSEE", "zones_humides": "SYLOA", "bruit": "Cerema", "argiles": "BRGM", "nappes": "BRGM", "ppri": "État", "reperes_crue": "Vigicrues", "alertes_nm": "Nantes Métropole"}.get(s["id"], p.split(",")[0].split(" (")[0]), (226, 232, 240))
        r.append((COURTS[s["id"]], *q))
    return r


def ombre(im, r=10, f=1.4):
    a = im.getchannel("A"); o = Image.new("RGBA", (L, H), (0, 0, 0, 0)); o.putalpha(a.filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * f)))); return Image.alpha_composite(o, im)


def mot(x, y, t, taille, c=(255, 255, 255), ancre="g", e=1.): im = Image.new("RGBA", (L, H), (0, 0, 0, 0)); texte(im, (x, y), t, taille, e, c, ancre); return couche(ombre(im))


def pliee(im):
    """Une fois sur cinq cents environ, Chrome rend une image dont le bas répète le haut : une couture nette, et la même image de part et d'autre."""
    x = im[:, ::6, 1].astype(np.float32)
    for k in range(40, 200):
        if np.abs(x[H - k] - x[H - k - 1]).mean() > 3:
            a = x[H - k:H - 4]
            if np.abs(a - x[:k - 4]).mean() < .15 * (np.abs(a - a.mean()).mean() + 1.5): return True
    return False


class Plan:
    """Lit un plan dans l'ordre. Une image cassée par le navigateur (sans rapport avec ses deux voisines) est remplacée par leur moyenne."""
    def __init__(self, dossier, nom):
        self.f = os.path.join(dossier, nom + ".mp4"); b = subprocess.run(["ffmpeg", "-v", "error", "-i", self.f, "-vf", "scale=160:90,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout; g = np.frombuffer(b, np.uint8).reshape(-1, 90, 160).astype(np.float32); self.n = len(g); e = lambda a, b: np.abs(a - b).mean((1, 2))
        a, s = e(g[1:-1], g[:-2]), e(g[2:], g[:-2]); c = e(g[1:-1], g[2:]); self.casse = set(np.flatnonzero(np.minimum(a, c) > 1.25 * s + 1.2) + 1); self.p = None; self.k = -1; self.im = None; self.av = None
    def lit(self): b = self.p.stdout.read(L * H * 3); return np.frombuffer(b, np.uint8).reshape(H, L, 3) if len(b) == L * H * 3 else None
    def image(self, k):
        k = min(max(0, k), self.n - 1)
        if self.p is None or k < self.k: self.clos(); d = max(0, k - 1); self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{d / IPS:.3f}", "-i", self.f, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); self.k = d - 1; self.file = []
        while self.k < k:
            n = self.file.pop(0) if self.file else self.lit()
            if n is None: break
            self.k += 1
            if self.im is not None and (self.k in self.casse or pliee(n)):
                self.casse.add(self.k)
                q = self.lit()
                if q is not None: n = ((self.im.astype(np.uint16) + q) // 2).astype(np.uint8); self.file.append(q)
            self.im = n
        return self.im
    def clos(self):
        if self.p: self.p.stdout.close(); self.p.kill(); self.p.wait(); self.p = None


GY, GX = np.mgrid[0:H, 0:L].astype(np.float32); VIGNETTE = (1 - .22 * np.clip(np.hypot((GX / L - .5) * 1.15, (GY / H - .5) * .95) * 1.42, 0, 1.2) ** 2.8)[..., None]; RAYON = np.hypot(GX - 960, GY - 560) / 1100
CARTE = np.clip((np.hypot((GX - 975) / 1.35, GY - 560) - 420) / 230, 0, 1)[..., None]; CARTE = CARTE * CARTE * (3 - 2 * CARTE)      # autour des 24 communes, le fond s'éteint


def etalonne(im, nom): x = np.stack([M.TABLE[im[..., k], k] for k in range(3)], -1); g = x.mean(-1, keepdims=True); return (g + (x - g) * 1.10) * {"E_tempete": 1.5}.get(nom, 1.)


class Mosaique:
    """22,5 à 24,2 s : La Cigale devient une case parmi les intérieurs, puis on entre dans celle de la Loire."""
    def __init__(self):
        A = os.path.join(PAGE, "interieurs", "apercus"); F = [f for f in sorted(os.listdir(A)) if f != "cigale.webp"]; np.random.default_rng(5).shuffle(F); self.w, self.h, self.n = 480, 270, 11; self.im = Image.new("RGB", (self.n * self.w, self.n * self.h), (12, 16, 24))
        for i in range(self.n ** 2): f = Image.open(os.path.join(A, F[i % len(F)])).convert("RGB"); w, h = self.w - 8, self.h - 8; k = max(w / f.width, h / f.height); f = f.resize((round(f.width * k), round(f.height * k)), Image.LANCZOS); a, b = (f.width - w) // 2, (f.height - h) // 2; self.im.paste(f.crop((a, b, a + w, b + h)), (i % self.n * self.w + 4, i // self.n * self.h + 4))
        self.a, self.b = (5, 5), (6, 4)
    def image(self, t, cigale, loire):
        u, v, m = lisse(22.5, 23.3, t), lisse(23.4, 24.2, t), lisse(22.7, 24.0, t); z = np.exp(np.log(5.4) * (u - v)); cx, cy = [(p + .5 + (q - p) * m) for p, q in zip(self.a, self.b)]; W, HH = self.w * z, self.h * z; X, Y = cx * self.w - W / 2, cy * self.h - HH / 2
        fond = self.im.resize((L, H), Image.HAMMING, box=(X, Y, X + W, Y + HH)); bord = 4 * min(1, 4 * (z - 1))
        for (i, j), f in ((self.a, cigale), (self.b, loire)):
            x0, y0, x1, y1 = [round(q) for q in ((i * self.w + bord - X) / W * L, (j * self.h + bord - Y) / HH * H, ((i + 1) * self.w - bord - X) / W * L, ((j + 1) * self.h - bord - Y) / HH * H)]
            if x1 > 0 and y1 > 0 and x0 < L and y0 < H: fond.paste(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).resize((x1 - x0, y1 - y0), Image.BILINEAR), (x0, y0))
        return np.asarray(fond).astype(np.float32)


class Film:
    def __init__(self, dossier):
        self.plans = {n: Plan(dossier, n) for n in DEBUT}; self.mos = None; self.noms = [(a, b, mot(88, H - 84, n, 46)) for a, b, n in NOMS]; self.simu = mot(L - 72, H - 60, "Simulation, pas une alerte officielle", 25, (232, 238, 244), "d", .5)
        s = sources(); assert len(s) == 70, len(s); self.nb = len(s); X = [64, 330, 1392, 1652]; self.liste = []
        for i, (n, q, c) in enumerate(s): x, y = X[i // PAR], 196 + (i % PAR) * 46; im = Image.new("RGBA", (L, H), (0, 0, 0, 0)); texte(im, (x, y), n, 24, .2, (255, 255, 255)); texte(im, (x, y + 17), q, 14, .4, c); self.liste.append(couche(ombre(im, 7, 1.2)))
        self.tete = mot(960, 104, f"24 communes, {self.nb} sources de données ouvertes", 46, ancre="c"); self.fin = [mot(120, 470, "Nantes,", 104), mot(120, 580, "jumeau numérique 3D", 76), mot(122, 700, "github.com/alanent/eau-nantes-sud", 46, e=.6), mot(122, 762, "Code ouvert, données publiques", 30, (236, 240, 246), e=.5)]
        self.bas = mot(960, H - 44, "Projet personnel, sans lien avec Nantes Métropole · Données : IGN, Nantes Métropole, Naolib, CSTB, Hub'Eau, Météo-France, © les contributeurs d'OpenStreetMap · Voix de synthèse, musique originale", 18, (226, 232, 240), "c", .3)
        q = Image.open(os.path.join(ICI, "teaser_qr.png")).convert("L"); c = 11; b = q.width * c + 6 * c; j = Image.new("RGBA", (L, H), (0, 0, 0, 0)); x, y = 1370, 370; ImageDraw.Draw(j).rounded_rectangle((x, y, x + b, y + b), 24, fill=(255, 255, 255, 255)); n = Image.new("RGBA", q.size, (0, 0, 0, 0)); n.putalpha(q.point(lambda v: 255 - v)); j.alpha_composite(n.resize((q.width * c, q.width * c), Image.NEAREST), (x + 3 * c, y + 3 * c)); self.qr = couche(j)
        self.mes = json.load(open(os.path.join(ICI, "teaser_maree.json")))["mesures"]; self.vues = {}
    def plan(self, nom, t):
        x = etalonne(self.plans[nom].image(round((t - DEBUT[nom]) * IPS)), nom)
        if nom == "D_crue" and t < 41:      # vu de très haut, le vide pâle autour de la carte prend la couleur de la nuit
            f = Image.fromarray(np.clip(x.min(-1), 0, 255).astype(np.uint8)).resize((L // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5)).resize((L, H), Image.BILINEAR); m = (lisse(132, 160, np.asarray(f).astype(np.float32)) * np.clip((np.hypot((GX - 960) / 1.6, GY - 520) - 340) / 110, 0, 1) * (1 - float(lisse(40.2, 40.9, t))))[..., None].astype(np.float32); return x * (1 - m) + NUIT * m
        return x * (1 + .4 * float(lisse(28.6, 30.2, t))) if nom == "C_loire" and t > 28.6 else x
    def seul(self, t): return self.plan([n for n, a in DEBUT.items() if a <= t + 1e-6][-1], t)
    def decor(self, t):
        for q, a, b, s in BALAIS:      # le balayé : les deux images côte à côte, qui filent
            if abs(t - q) < .2:
                f = lambda v: lisse(0, 1, (v - q + .2) / .4); d = np.concatenate([self.plan(a, t), self.plan(b, t)] if s > 0 else [self.plan(b, t), self.plan(a, t)], 1); k0, k1 = sorted(int(round((f(v) if s > 0 else 1 - f(v)) * L)) for v in (t - .02, t + .02)); w = max(1, k1 - k0)
                c = np.concatenate([np.zeros((H, 1, 3)), np.cumsum(d, 1, dtype=np.float64)], 1); a = np.arange(L) + min(k0, L - w); return ((c[:, a + w] - c[:, a]) / w).astype(np.float32)      # flou de vitesse, sans rayures
        for a, b, p, q, forme in FONDUS:
            if a <= t < b:
                u = lisse(a, b, t); m = RAYON if forme == "cercle" else GX / L if forme == "droite" else 1 - GX / L; k = np.clip((u * 1.25 - m) / .25, 0, 1)[..., None]; return self.plan(p, t) * (1 - k) + self.plan(q, t) * k
        if 22.5 <= t < 24.2: self.mos = self.mos or Mosaique(); return self.mos.image(t, self.plan("B5_cigale", t), self.plan("C_loire", t))
        if t < 24.2: return self.plan(max((n for n, a in DEBUT.items() if n[0] in "AB" and a + (.2 if a else 0) <= t + 1e-6), key=lambda n: DEBUT[n]), t)
        if t >= 38.8: return self.plan([n for *_, n, a in [(0, "C_loire", 38.8)] + [(0, q, b) for _, b, _, q, _ in FONDUS] if a <= t + 1e-6][-1], t)
        return self.seul(t)
    def image(self, t):
        x = self.decor(t); g = float(lisse(32.4, 34.3, t) * (1 - lisse(39.3, 40.1, t)))
        if g > 0:      # la carte se resserre et glisse au milieu, entre les colonnes
            z = 1 - .20 * g; w, h = round(L * z), round(H * z); a, b = round((L - w) / 2 + 122 * g), (H - h) // 2; y = np.empty((H, L, 3), np.float32); y[:] = NUIT; q = min(w, L - a); m = (np.clip(np.minimum(np.arange(h), np.arange(h)[::-1]) / 150, 0, 1)[:, None] * np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / 150, 0, 1)[None])[..., None][:, :q].astype(np.float32); m = 1 - (1 - m * m * (3 - 2 * m)) * min(1, g * 4); y[b:b + h, a:a + q] = np.asarray(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).resize((w, h), Image.LANCZOS))[:, :q] * m + NUIT * (1 - m); x = y
        x = x * VIGNETTE; k = lisse(31.6, 33.6, t) * (1 - lisse(40.0, 40.9, t))
        if k > 0: x = x * (1 - CARTE * k) + NUIT * CARTE * k
        vu = lambda a, b, e=.18: float(lisse(a, a + e, t) * (1 - lisse(b - e, b, t)))
        for a, b, c in self.noms:
            if a <= t <= b: pose(x, c, vu(a, b))
        if 24.5 <= t <= 28.7:      # la hauteur mesurée, au même rythme que l'image
            s = M.Maree.T0 + (M.Maree.T1 - M.Maree.T0) * M.avance(min(1, (t - 24) / 5)); A, B = zip(*self.mes); d = round(float(np.interp(s, A, B) - np.interp(M.Maree.T0, A, B)), 1)
            if d not in self.vues: self.vues = {d: mot(88, H - 84, f"+ {d:.1f} m".replace(".", ",") + ", mesurés le 26 décembre 2026", 40)}
            pose(x, self.vues[d], vu(24.5, 28.7, .25))
        if 33 <= t <= 39.2:
            f = 1 - float(lisse(38.6, 39.0, t)); pose(x, self.tete, float(lisse(33.1, 33.5, t)) * f)
            for i, c in enumerate(self.liste):
                a = T0 + PAS * i
                if t >= a: o = float(lisse(a, a + .2, t)); d = round(14 * (1 - o)); b = c[0]; pose(x, ((b[0], b[1] + d, b[2], b[3] + d), c[1], c[2]) if b[3] + d < H else c, o * f)
        if 41.6 <= t <= 54.7: pose(x, self.simu, vu(41.6, 54.7, .3))
        if t >= 56:
            x *= 1 - .34 * float(lisse(56.2, 57.2, t)); [pose(x, c, float(lisse(56.4 + .13 * i, 56.8 + .13 * i, t))) for i, c in enumerate(self.fin)]; pose(x, self.qr, float(lisse(56.5, 56.9, t))); pose(x, self.bas, float(lisse(56.9, 57.3, t))); x *= 1 - float(lisse(59.75, 60, t))
        return np.clip(x, 0, 255).astype(np.uint8)


def morceau(q):
    dossier, a, b, f = q; F = Film(dossier); e = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", f], stdin=subprocess.PIPE)
    for i in range(a, b): e.stdin.write(F.image(i / IPS).tobytes())
    e.stdin.close(); return e.wait(), {n: sorted(int(k) for k in p.casse) for n, p in F.plans.items() if p.casse}


def main():
    dossier, son, sortie = sys.argv[1:4]
    if sys.argv[4:]:
        F = Film(dossier)
        for a in sys.argv[4:]: Image.fromarray(F.image(float(a))).save(f"{sortie[:-4]}_{float(a):g}.jpg", quality=90)
        return
    C = [0, 500, 1000, int(D * IPS)]; P = [f"{sortie[:-4]}_{i}.mp4" for i in range(3)]
    with get_context("spawn").Pool(3) as p: r = p.map(morceau, [(dossier, C[i], C[i + 1], P[i]) for i in range(3)])
    assert all(c == 0 for c, _ in r); print("images cassées remplacées :", r[0][1]); l = sortie[:-4] + "_liste.txt"; open(l, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in P))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", l, "-i", son, "-i", son.replace(".wav", ".srt"), "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:s", "mov_text", "-metadata:s:s:0", "language=fra", "-metadata:s:a:0", "language=fra", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "6000k", "-bufsize", "12000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(D), sortie], check=True); [os.remove(f) for f in P + [l]]


if __name__ == "__main__": main()
