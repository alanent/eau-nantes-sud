"""Monte « La chatière est ouverte » : prises de film_vivre.py, transitions, textes, verres, trait de l'air, chat et code de la fin.

  .venv/bin/python -I cartes/jumeau/film_vivre_montage.py <dossier des prises> <son.wav> <sortie.mp4> [image à 12.5 24 …]

Avec des temps à la fin, le script n'écrit que ces images (sortie_12.5.jpg). Chaque chiffre à l'écran est relu dans les fichiers de la page au démarrage : si l'un change, le montage s'arrête.
Le dossier contient aussi les photos des dessins à découper (V_blanc.png, V_noir.png, X_blanc.png, X_noir.png).
"""
import importlib.util, json, math, os, subprocess, sys
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__))


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


C, V = module("film_court_montage"), module("film_vivre"); M = C.M; couche, pose, texte, Plan = M.couche, M.pose, M.texte, C.Plan; lisse = lambda a, b, t: float(M.lisse(a, b, t))
L, H, IPS, N = 1920, 1080, 25, 1490; D = N / IPS; SIM = os.path.join(C.PAGE, "simulation"); GX, GY = C.GX, C.GY
DEBUT = {p["nom"]: p["debut"] for p in V.PLANS}; JAUNE = np.array([251, 231, 180], np.float32); BLANC, PALE = (255, 255, 255), (226, 234, 240)
# (début, fin, d'une prise, à l'autre, forme). Entre deux passages, la prise d'arrivée continue seule. Partout la caméra est la même des deux côtés, sauf avec le dessin.
PASSAGES = [(4.0, 4.75, "A_sieste", "B_aube", "soleil"), (9.1, 10.15, "B_aube", "C_ombre", "cours"), (13.35, 14.6, "C_ombre", "D_calcul", "nappe"), (19.4, 19.85, "D_mesure", "E_soir", "fondu"), (21.55, 22.45, "E_soir", "E_nuit", "ville"), (25.1, 25.75, "E_nuit", "F_annees", "fondu"), (30.2, 30.75, "F_annees", "G_jardin", "ville"), (39.35, 39.95, "G_jardin", "H_loire", "monte"),
            (45.45, 46.45, "H_loire", "I_air", "nappe"), (48.95, 49.4, "I_air", "J_monte", "fondu"), (50.45, 51.0, "J_monte", "J_faits", "fondu"), (53.2, 53.75, "J_faits", "K_retour", "fondu")]
LUEURS = {"B_aube": (51, 53), "H_loire": (155, 157), "I_air": (0, 2), "K_retour": (95, 92)}      # dernière image avec la lueur du soleil, première sans ; à l'envers, la lueur arrive
SOINS = {"E_nuit": (62, 1700, 745), "I_air": (88, 1458, 698)}      # un feu de bateau allumé une seule image : (image, x, y), la moyenne des voisines le recouvre
TRAIT = (16.4, 17.3, 19.05, 19.4)      # le trait entre par la droite, s'arrête au milieu, sort à gauche


def chiffres():
    """Tout ce qui est écrit à l'écran, relu dans les fichiers que la page affiche."""
    j = lambda *p: json.load(open(os.path.join(C.PAGE, *p))); c, m, b, a, d = j("simulation", "chaleur.json"), j("simulation", "moustiques.json"), j("simulation", "bouchon.json"), j("simulation", "air.json"), j("couches", "delinquance.json")
    o = c["ombre"]; assert (o["moyenne_h"]["sous les arbres"], o["de"], o["a"], o["date"], o["statut"]) == (5.1, 12, 18, "2026-07-05", "calculé, pas vérifié")
    q = next(q for q in c["apres_midi"]["dates"] if q["date"] == "2026-07-29"); assert q["ecart_mineral_cimes"] == {"mesure": 9.1, "calcul": 8.6} and q["heure"] == "12 h 53" and all(q["reussi"].values())
    n = c["nuit"]; assert (n["moyenne"]["ecart_calcul"], n["moyenne"]["ecart_mesure"], n["note"]["nuits"], n["heures_de_passage"][1], n["note"]["reussi"]) == (2.0, 2.0, 52, 5.0, True)
    annees = {y: sum(1 for v in m["communes"].values() if v and v <= y) for y in range(2018, 2027)}; assert len(m["communes"]) == 24 and annees[2026] == 18 and "19 novembre 2026" in m["phrases"]["annees"]["2026"]
    jour = max((x for x in b["analyses"]["roche"] if x[3]), key=lambda x: x[3]); assert jour[0] == 2475 and [next(x[3] for x in b["analyses"][k] if x[0] == 2475) for k in ("mauves", "roche", "erdre")] == [8.4, 1500, 18]
    s = a["annuel"]["NO2"]["FR23188"]; no2 = [(s["de"] + i, v) for i, v in enumerate(s["v"]) if s["de"] + i not in s["non_valides"]]; assert no2[0] == (2008, 21.0) and no2[-1] == (2025, 8.5)
    assert [b["prises"][k]["role"] for k in ("mauves", "roche", "erdre")] == ["prise principale", "prise d'appoint", "prise de secours"] and "84 % des cases de cette teinte valent 11 ou 12" in a["phrase_tache"] and a["cartes"]["NO2"]["classes"][0][0] == "10 ou moins (valeur arrondie)"
    v = [x[1][-1] for x in d["valeurs"]["cambriolages"].values()]; q = [x for x in v if x is not None]; assert d["annees"][-1] == 2025 and (len(v), len(q), round(min(q), 1), round(max(q), 1)) == (24, 22, 3.1, 11.5); return annees, no2


def ecran(cam, x, z, y=12.):
    """Où un point du sol tombe à l'écran, avec la caméra de la page (champ de 48°)."""
    s, c, sp, cp = math.sin(cam["yaw"]), math.cos(cam["yaw"]), math.sin(cam["pitch"]), math.cos(cam["pitch"]); d = cam["d"]; P = np.array([x - cam["x"], y - 12., z - cam["z"]]); av = np.array([s * cp, -sp, -c * cp]); dr = np.array([c, 0, s]); ht = np.cross(dr, av); p = P + d * av; k = H / 2 / math.tan(math.radians(24)); q = max(1., p @ av); return L / 2 + k * (p @ dr) / q, H / 2 - k * (p @ ht) / q


def soleil(h, cam):
    """Où se trouve le soleil à l'écran, le 12 juin à Nantes."""
    f, de, a = math.radians(47.218), math.radians(23.1), math.radians((h - 2 - .1037 - 12) * 15); e = math.asin(math.sin(f) * math.sin(de) + math.cos(f) * math.cos(de) * math.cos(a)); az = math.atan2(-math.cos(de) * math.sin(a), math.sin(de) * math.cos(f) - math.cos(de) * math.sin(f) * math.cos(a)); r = 1e6; av = np.array([math.sin(cam["yaw"]), 0, -math.cos(cam["yaw"])]); v = np.array([math.sin(az) * math.cos(e), math.sin(e), -math.cos(az) * math.cos(e)]) * r
    cp, sp = math.cos(cam["pitch"]), math.sin(cam["pitch"]); a3 = np.array([av[0] * cp, -sp, av[2] * cp]); dr = np.array([math.cos(cam["yaw"]), 0, math.sin(cam["yaw"])]); ht = np.cross(dr, a3); k = H / 2 / math.tan(math.radians(24)); q = v @ a3; return L / 2 + k * (v @ dr) / q, H / 2 - k * (v @ ht) / q


def bruit(graine, taille):
    """Une tache douce, pour que le bord des nappes ne soit pas une règle."""
    r = np.random.default_rng(graine).random((H // taille + 3, L // taille + 3)); return np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((L, H), Image.BICUBIC)).astype(np.float32) / 255 - .5


VOILE = (.45 + .55 * np.clip((GY - 230) / 260, 0, 1))[..., None]      # le voile de la fin : léger sur le ciel du matin, plein derrière les textes
SOL, SOL_M = np.array([26, 25, 27], np.float32), (-26220, -16420, 16390, 11830)      # la teinte du sol le soir, et où il s'arrête, en mètres
BORD = bruit(4, 210) * .7 + bruit(5, 70) * .3


def lignes(L_, x, y, ancre="g", fond=True, marge=(34, 24)):
    """Des lignes de texte sur un carton sombre et doux : [(texte, taille, couleur, espace)]. y : le bas du carton."""
    im = Image.new("RGBA", (L, H), (0, 0, 0, 0)); larg = max(mesure(t, s, e) for t, s, _, e in L_); haut = sum(s * 1.34 for _, s, _, _ in L_); mx, my = marge
    x0 = x if ancre == "g" else x - larg - 2 * mx if ancre == "d" else x - larg / 2 - mx; y0 = y - haut - 2 * my
    if fond: ImageDraw.Draw(im).rounded_rectangle((x0, y0, x0 + larg + 2 * mx, y), 22, fill=(11, 20, 30, 178))
    q = y0 + my
    for t, s, c, e in L_: q += s * 1.34; texte(im, (x0 + mx if ancre == "g" else x0 + mx + larg if ancre == "d" else x, q - s * .36), t, s, e, c, ancre)
    return couche(im if fond else C.ombre(im))


def mesure(t, s, e=0.): p = M.police(s); return p.getlength(t) + e * (len(t) - 1)
def G(t): return (t, 48, BLANC, .2)
def S(t): return (t, 37, PALE, .2)
def P(t): return (t, 31, (214, 224, 232), .2)


def decoupe(dossier, n):
    """Un dessin photographié sur blanc puis sur noir : la différence donne sa transparence."""
    b, k = [np.asarray(Image.open(os.path.join(dossier, f"{n}_{c}.png")).convert("RGB")).astype(np.float32) for c in ("blanc", "noir")]; a = np.clip(1 - (b - k).mean(-1) / 255, 0, 1); a[a < .02] = 0; rgb = np.where(a[..., None] > 0, k / np.maximum(a, .02)[..., None], 0); im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8), "RGBA"); return im.crop(im.getbbox())


def coeur(taille):
    """Le petit cœur du dessin (moustiques.js), en grand."""
    f = lambda a, b, c: [((1 - u) ** 2 * a[0] + 2 * u * (1 - u) * b[0] + u * u * c[0], (1 - u) ** 2 * a[1] + 2 * u * (1 - u) * b[1] + u * u * c[1]) for u in np.linspace(0, 1, 24)]
    p = f((0, 0), (-9, -6), (-6, -11)) + f((-6, -11), (-3, -14.5), (0, -10)) + f((0, -10), (2.5, -14.5), (6, -11)) + f((6, -11), (9, -6), (0, 0)); k = taille / 12; im = Image.new("RGBA", (int(20 * k * 4), int(16 * k * 4)), (0, 0, 0, 0)); ImageDraw.Draw(im).polygon([((x + 10) * k * 4, (y + 15) * k * 4) for x, y in p], fill=(227, 154, 166, 255)); return im.resize((int(20 * k), int(16 * k)), Image.LANCZOS)


def colle(x, im, cx, cy, k=1., alpha=1.):
    """Pose une image découpée, son milieu bas en (cx, cy)."""
    if k <= .02 or alpha <= 0: return
    if k != 1: im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32); i, j = round(cx - im.width / 2), round(cy - im.height); x0, y0, x1, y1 = max(0, i), max(0, j), min(L, i + im.width), min(H, j + im.height)
    if x1 <= x0 or y1 <= y0: return
    a = a[y0 - j:y1 - j, x0 - i:x1 - i]; al = a[..., 3:] / 255 * alpha; x[y0:y1, x0:x1] = x[y0:y1, x0:x1] * (1 - al) + a[..., :3] * al


def nuit(im, cam):
    """Vu de très haut, au-delà du bord du sol, le ciel du soir fait un aplat rose ou beige : on lui donne la teinte de la nuit. Le bord est calculé avec la caméra, pas deviné dans l'image."""
    s, c, sp, cp = math.sin(cam["yaw"]), math.cos(cam["yaw"]), math.sin(cam["pitch"]), math.cos(cam["pitch"]); av, dr = np.array([s * cp, -sp, -c * cp]), np.array([c, 0, s]); ht = np.cross(dr, av); k = H / 2 / math.tan(math.radians(24)); o = np.array([cam["x"], 12., cam["z"]]) - av * cam["d"]
    u, v = (GX - L / 2) / k, (GY - H / 2) / k; r = [av[i] + dr[i] * u - ht[i] * v for i in range(3)]; t = -o[1] / np.minimum(r[1], -1e-3); X, Z = o[0] + r[0] * t, o[2] + r[2] * t; x0, z0, x1, z1 = SOL_M; D = np.maximum(np.maximum(x0 - X, X - x1), np.maximum(z0 - Z, Z - z1)) * k / t      # en pixels, positif hors du sol
    if (D > 12).sum() < 300: return im
    im = im.astype(np.float32); c = np.median(im[D > 12], 0); q = c - SOL; a = np.clip((im - SOL) @ q / (q @ q), 0, 1); reste = np.abs(im - SOL - a[..., None] * q).max(-1); a = (a * np.clip((34 - reste) / 14, 0, 1) * np.clip((D + 26) / 10, 0, 1))[..., None]      # le bord flou part avec le ciel, le trait des communes reste
    return np.clip(im - a * (c - np.array([30, 28, 35], np.float32)), 0, 255).astype(np.uint8)


class Lueur:
    """Quand le soleil sort du cadre, la page éteint sa lueur d'un coup : on garde ce qui manque, très flou, et on le laisse s'éteindre en une demi-seconde."""
    def __init__(self, dossier, nom, avant, apres, dure=14):
        lit = lambda k: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{k / IPS:.3f}", "-i", os.path.join(dossier, nom + ".mp4"), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout, np.uint8).reshape(H, L, 3)[::8, ::8].astype(np.float32)
        self.a, self.b, self.n, self.fin = avant, apres, dure, lit(apres); self.d = self.flou(lit(avant) - self.fin); g = self.d; self.g = {k: float((self.flou(lit(k) - self.fin) * g).sum() / (g * g).sum()) for k in range(min(avant, apres) + 1, max(avant, apres))}
        self.d = np.stack([np.asarray(Image.fromarray(np.maximum(g[..., c], 0)).resize((L, H), Image.BICUBIC)) for c in range(3)], -1)
    def flou(self, x): return ndimage.gaussian_filter(x, (7, 7, 0), mode="nearest")
    def pose(self, im, k):
        if self.a > self.b:      # la lueur arrive : on l'annonce
            return np.clip(im + self.d * (lisse(self.a - self.n, self.a, k) - self.g.get(k, 0)), 0, 255).astype(np.uint8) if self.a - self.n < k < self.a else im
        if not self.a < k < self.a + self.n: return im
        return np.clip(im + self.d * (1 - lisse(self.a, self.a + self.n, k) - self.g.get(k, 0)), 0, 255).astype(np.uint8)


class Film:
    def __init__(self, dossier):
        annees, self.no2 = chiffres(); self.plans = {n: Plan(dossier, n) for n in DEBUT}; self.lueurs = {n: Lueur(dossier, n, *q) for n, q in LUEURS.items()}; self.cams = {p["nom"]: p for p in V.PLANS}; self.soins = {}
        for n, (k, a, b) in SOINS.items():
            lit = lambda i: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{i / IPS:.3f}", "-i", os.path.join(dossier, n + ".mp4"), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout, np.uint8).reshape(H, L, 3)
            self.soins[n] = k, (lit(k - 1).astype(np.uint16) + lit(k + 1)) // 2, np.clip((90 - np.hypot(GX - a, GY - b)) / 40, 0, 1)[..., None]
        bas, g = H - 56, 64; self.textes = [      # (début, fin, carton)
            (.5, 2.0, lignes([P("Jardin imaginaire")], L - g, 146, "d")), (5.0, 8.7, lignes([("Nantes, jumeau numérique 3D", 50, BLANC, .4), ("Projet personnel et indépendant", 38, PALE, .2)], g, bas)),
            (9.7, 13.5, lignes([G("Ombre calculée, pas encore vérifiée"), S("Sous les arbres : 5,1 h sur 6 en moyenne, de midi à 18 h, un 5 juillet sans nuages")], g, bas)),
            (14.1, 16.55, lignes([G("Surfaces vues du ciel, pas l'air : notre calcul"), S("29 juillet 2026, vers 13 h · Brun : plus chaud, bleu : plus frais")], g, bas)),
            (16.55, 19.7, lignes([G("Surfaces vues du ciel, pas l'air"), S("29 juillet 2026, vers 13 h · Brun : plus chaud, bleu : plus frais")], g, bas)),
            (17.2, 19.25, lignes([S("Écart entre rues ou toits et bois :"), S("8,6 °C calculés, 9,1 °C mesurés")], L - g, bas, "d")),
            (21.3, 25.25, lignes([G("Surfaces, pas l'air : + 2,0 °C par rapport à la campagne"), S("Quartiers les plus minéraux, fin de nuit · Notre calcul, 52 nuits d'été"), S("Hachures : près de l'eau, calcul non noté")], g, bas)),
            (25.65, 29.2, lignes([G("Moustique tigre : communes classées par l'ARS"), S("Vert : déjà classée · Jaune : cette année-là"), S("Clair : pas encore, mais pas forcément sans moustique")], g, bas)),
            (29.0, 30.25, lignes([G("Moustique tigre : communes classées par l'ARS"), S("Une année de classement, pas d'arrivée"), S("Situation au 19 novembre 2026")], g, bas)),
            (30.9, 39.2, lignes([P("Jardin imaginaire")], L - g, bas, "d")),
            (37.2, 39.2, lignes([G("Vider, ranger, couvrir :"), S("pour en limiter le nombre"), P("Gestes : ARS et Nantes Métropole")], L - g, 690, "d")),
            (50.65, 53.45, lignes([G("Cambriolages enregistrés en 2025, pour 1 000 logements"), S("De 3,1 à 11,5 ; plus foncé : taux plus élevé ; gris : non publié"), S("Ni tous les faits commis, ni l'insécurité ressentie")], g, H - 30))]
        self.annee = [(a, lignes([(str(y), 128, BLANC, 2)], g - 34, 202, fond=False), lignes([(f"{annees[y]} sur 24", 50, (245, 208, 120), .4)], g + 330, 202, fond=False)) for a, y in V.ANNEES]
        self.cotes = [lignes([("Calculé", 60, BLANC, 1)], L / 2 - 40, 150, "d"), lignes([("Mesuré par satellite", 60, BLANC, 1)], L / 2 + 40, 150)]
        im = Image.new("RGBA", (L, H), (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle((64, 372, 1500, bas), 26, fill=(11, 20, 30, 208)); [texte(im, (112, y), t, q, .2, c) for y, (t, q, c, _) in ((906, S("Dioxyde d'azote mesuré station Bouteillerie, moyenne de l'année, µg/m³")), (968, P("Carte 2025 calculée et arrondie. Bleu : 10 ou moins. Tache orange : surtout 11 ou 12")))]; self.air = couche(im)
        # les verres : trois dessins de la page, découpés un par un
        v = decoupe(dossier, "V"); a = np.asarray(v)[..., 3].max(0) > 0; B, i = [], 0
        while i < len(a):
            if a[i]:
                j = i
                while j < len(a) and a[j]: j += 1
                if j - i > 60: B.append((i, j))
                i = j
            else: i += 1
        assert len(B) == 3, B; self.verres = [w.resize((round(w.width * .9), round(w.height * .9)), Image.LANCZOS) for w in (v.crop((i, 0, j, v.height)) for i, j in B)]
        self.eau = lignes([("Eau de la rivière, pas l'eau du robinet", 60, BLANC, .4)], L / 2, 172, "c")
        self.noms = [lignes([(n, 40, BLANC, .2), (e, 34, PALE, .2), (q, 38, (245, 208, 120), .2)], x, 958, "c", marge=(22, 10)) for n, e, q, x in (("Mauves, sur la Loire", "prise principale", "8,4 mg/L", 460), ("La Roche, sur la Loire", "prise d'appoint, jour record", "1 500 mg/L", 960), ("Saint-Félix, sur l'Erdre", "prise de secours", "18 mg/L", 1460))]
        self.note = lignes([("11 octobre 2022, le jour le plus trouble mesuré à la Roche en dix ans · Verres dessinés", 34, PALE, .2)], L / 2, H - 24, "c", marge=(26, 10))
        # la fin
        self.chat = decoupe(dossier, "X"); self.coeur = coeur(58); q = Image.open(os.path.join(ICI, "teaser_qr.png")).convert("L"); c = 12; b = q.width * c + 6 * c; j = Image.new("RGBA", (L, H), (0, 0, 0, 0)); self.qx, self.qy, self.qb = 1330, 400, b; ImageDraw.Draw(j).rounded_rectangle((1330, 400, 1330 + b, 400 + b), 24, fill=(255, 255, 255, 255)); n = Image.new("RGBA", q.size, (0, 0, 0, 0)); n.putalpha(q.point(lambda v: 255 - v)); j.alpha_composite(n.resize((q.width * c, q.width * c), Image.NEAREST), (1330 + 3 * c, 400 + 3 * c)); self.qr = couche(j)
        self.fin = [C.mot(110, 390, "Nantes,", 112), C.mot(110, 505, "jumeau numérique 3D", 84), C.mot(112, 618, "Le projet est ici :", 48, (240, 244, 248), e=.4), C.mot(112, 688, "github.com/alanent/eau-nantes-sud", 54, e=.6), C.mot(112, 782, "Projet personnel et indépendant", 42, (240, 244, 248), e=.3)]
        self.bas = [C.mot(L / 2, H - 134, "Voix de synthèse, musique originale", 36, (240, 244, 248), "c", .3), C.mot(L / 2, H - 82, "Données : IGN, Nantes Métropole, Naolib, Air Pays de la Loire, ARS, Hub'Eau, ministère de l'Intérieur (SSMSI), USGS et NASA,", 30, (232, 238, 244), "c", .1), C.mot(L / 2, H - 38, "Météo-France, © les contributeurs d'OpenStreetMap · Sources et licences dans le dépôt", 30, (232, 238, 244), "c", .1)]
    def plan(self, nom, t):
        k = round((t - DEBUT[nom]) * IPS); im = self.plans[nom].image(k)
        if nom in self.soins and self.soins[nom][0] == k: _, q, m = self.soins[nom]; im = (im * (1 - m) + q * m).astype(np.uint8)
        im = self.lueurs[nom].pose(im, k) if nom in self.lueurs else im
        if nom in ("A_sieste", "G_jardin"): return im.astype(np.float32)
        if nom == "J_monte" and t > 49.5 or nom == "J_faits" or nom == "K_retour" and t < 55: im = nuit(im, self.cam(nom, t))
        x = np.stack([M.TABLE[im[..., k], k] for k in range(3)], -1); g = x.mean(-1, keepdims=True); c = 1.10 if nom[0] in "BHJK" or nom == "E_soir" else 1.
        return (g + (x - g) * c) * (1 + (.55 * lisse(19.7, 20.8, t) if nom == "E_soir" else .35 * lisse(49.0, 49.5, t) if nom == "J_monte" else .6 * (1 - lisse(54.9, 56.6, t)) if nom == "K_retour" else 0))      # le soir et l'aube, vus de haut, sont sombres : un peu de lumière
    def cam(self, nom, t): c = self.cams[nom]["cadres"]; return c[min(len(c) - 1, max(0, round((t - DEBUT[nom]) * IPS)))]
    def decor(self, t):
        for a, b, p, q, forme in PASSAGES:
            if not a <= t < b: continue
            u = (t - a) / (b - a); e = u * u * (3 - 2 * u); A, B = self.plan(p, t), self.plan(q, t)
            if forme == "fondu": return A * (1 - e) + B * e
            if forme == "soleil":      # le soleil dessiné se rétracte autour du vrai
                h = self.cams[q]["heures"][round((t - DEBUT[q]) * IPS)]; cx, cy = soleil(h, self.cam(q, t)); r = 1500 * (1 - e) ** 1.7 + 6; d = np.hypot(GX - cx, GY - cy); k = np.clip((r - d) / (3 + 30 * (1 - e)) + .5, 0, 1)[..., None] * (1 - max(0, u - .85) / .15); halo = np.exp(-np.maximum(0, d - r) / 90)[..., None] * .55 * (1 - u); return (B + (JAUNE - B) * halo) * (1 - k) + JAUNE * k
            if forme in ("cours", "ville"):
                cx, cy = ecran(self.cam(q if q in self.cams and q[0] not in "AG" else p, t), *((1400, -1330) if forme == "cours" else (1300, -1200))); d = np.hypot(GX - cx, GY - cy) / 1250 + BORD * .10; k = np.clip((e * 1.25 - d) / .16, 0, 1)[..., None]; an = np.exp(-((d - e * 1.25 + .08) / .05) ** 2)[..., None] * 46 * (1 - e); return A * (1 - k) + B * k + (an if forme == "cours" else 0)
            if forme == "nappe":      # la couleur coule du sud vers le nord
                d = 1 - GY / H + BORD * .34; f = -.2 + 1.45 * (u * .55 + e * .45); k = np.clip((f - d) / .10, 0, 1)[..., None]; an = np.exp(-((d - f + .03) / .03) ** 2)[..., None]; return A * (1 - k) + B * k + an * np.array([64, 44, 26], np.float32)
            if forme == "monte":      # le jardin file vers le haut, la Loire arrive par le bas
                v = round(e * H); R, w = np.empty_like(A), 260; pile = np.concatenate([A, B]); R[:] = pile[v:v + H]; j = H - v
                for y in range(max(0, j - w), j): k = min(1, (y - j + w) / (w - 20)); k = k * k * (3 - 2 * k); R[y] = A[y + v] * (1 - k) + B[0] * k      # le fondu finit avant le bas du dessin, sinon son bord s'étire
                return R
        nom = [q for a, b, _, q, _ in PASSAGES if b <= t + 1e-6] or ["A_sieste"]; nom = nom[-1]
        if nom == "D_calcul" and t >= TRAIT[0]:
            A, B = self.plan("D_calcul", t), self.plan("D_mesure", t); xl = L * 1.01 * (1 - .505 * lisse(*TRAIT[:2], t)) if t < TRAIT[2] else L / 2 * (1 - 1.02 * lisse(*TRAIT[2:], t)); xl = L / 2 if TRAIT[1] <= t <= TRAIT[2] else xl; k = np.clip(GX[:1] - xl + .5, 0, 1)[..., None]; x = A * (1 - k) + B * k; o = np.exp(-np.abs(GX[:1] - xl) / 14)[..., None]; x *= 1 - .45 * o; k = np.clip(4.5 - np.abs(GX[:1] - xl), 0, 1)[..., None]; return x * (1 - k) + 255 * k
        return self.plan(nom, t)
    def courbe(self, x, t):
        """La moyenne de chaque année à la Bouteillerie : un seul trait, qui descend. L'échelle part de zéro."""
        k = lisse(45.9, 46.95, t); f = lisse(45.75, 45.95, t) * (1 - lisse(48.95, 49.2, t)); X = lambda a: 170 + (a - 2008) * 56; Y = lambda v: 822 - v * 17
        if f <= 0: return
        pose(x, self.air, f); im = Image.new("RGBA", (L, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.line((X(2008), Y(0), X(2025), Y(0)), fill=(255, 255, 255, 150), width=3); texte(im, (X(2008) - 22, Y(0) + 10), "0", 30, 0, PALE, "d"); R = [(X(a), Y(v)) for a, v in self.no2]; fin = X(2008) + k * (X(2025) - X(2008)); T = [R[0]]
        for (a, b), (c, e) in zip(R, R[1:]):
            if c <= fin: T.append((c, e))
            elif a < fin: u = (fin - a) / (c - a); T.append((fin, b + (e - b) * u)); break
        if len(T) > 1: d.line(T, fill=(255, 255, 255, 255), width=11, joint="curve")
        for p, r in ((T[0], 13), (T[-1], 17)): d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=(255, 255, 255, 255))
        texte(im, (X(2008) + 30, Y(21) - 4), "21 en 2008", 54, .4, BLANC)
        if k > .97: texte(im, (X(2025) + 34, Y(8.5) + 18), "8,5 en 2025", 54, .4, BLANC, "g", min(1, (k - .97) / .03))
        pose(x, couche(C.ombre(im, 12, 1.5)), f)
    def image(self, t):
        x = self.decor(t); dessin = 1 - lisse(4.0, 4.7, t) if t < 10 else lisse(30.2, 30.75, t) * (1 - lisse(39.35, 39.95, t)); x = x * (1 + (C.VIGNETTE - 1) * (1 - dessin))
        vu = lambda a, b, e=.22: lisse(a, a + e, t) * (1 - lisse(b - e, b, t))
        for a, b, c in self.textes:
            if a <= t <= b: pose(x, c, vu(a, b))
        if 17.0 <= t <= TRAIT[3]: k = lisse(17.0, 17.3, t) * (1 - lisse(TRAIT[2] - .1, TRAIT[2] + .15, t)); [pose(x, c, k) for c in self.cotes]
        if 25.65 <= t <= 30.25: _, a, n = [q for q in self.annee if q[0] <= 0 or q[0] + V.TEINTE <= t + 1e-6][-1]; k = vu(25.65, 30.25); pose(x, a, k); pose(x, n, k)
        if 45.75 <= t <= 49.2: self.courbe(x, t)
        if 39.75 <= t <= 45.2:      # les verres montent, on les tient, on les repose
            k = lisse(39.75, 39.9, t) * (1 - lisse(45.05, 45.2, t)); pose(x, self.eau, k)
            for i, (v, cx) in enumerate(zip(self.verres, (460, 960, 1460))):
                m = lisse(39.9 + .09 * i, 40.5 + .09 * i, t) * (1 - lisse(44.35 + .07 * i, 44.9 + .07 * i, t)); y = 762 + (1 - m) * 900 - 16 * math.sin(math.pi * min(1, max(0, (t - 40.4 - .09 * i) / .3))); o = np.clip(1 - np.hypot((GX - cx) / 330, (GY - y + 250) / 400), 0, 1)[..., None] ** 1.3 * .42; x = x * (1 - o) + np.array([250, 240, 224], np.float32) * o if m > .02 else x; colle(x, v, cx, y)
            k = lisse(40.6, 40.85, t) * (1 - lisse(44.2, 44.4, t)); [pose(x, c, k) for c in self.noms]; pose(x, self.note, k)
        if t >= 54.6:
            x *= 1 - (.36 - .16 * lisse(57.2, 58.4, t)) * lisse(54.6, 55.1, t) * VOILE; [pose(x, c, lisse(54.7 + .1 * i, 55.0 + .1 * i, t)) for i, c in enumerate(self.fin)]; k = lisse(54.75, 55.0, t); pose(x, self.qr, k); [pose(x, c, lisse(54.9, 55.2, t)) for c in self.bas]
            s = lisse(54.95, 55.25, t); h = 1 + .012 * math.sin((t - 55) * 2.4); cx = self.qx + self.qb * .70; im = self.chat.resize((round(self.chat.width * .235), round(self.chat.height * .235 * h)), Image.LANCZOS); colle(x, im, cx, self.qy + 5 - 46 * (1 - s) ** 2, 1, s)
            if t >= 58.3: u = min(1, (t - 58.3) / .35); colle(x, self.coeur, cx - 2, self.qy - self.chat.height * .235 - 10 - 16 * lisse(58.3, 59.4, t), max(.05, u * (1 + .5 * math.sin(math.pi * u))))
        return np.clip(x, 0, 255).astype(np.uint8)


def morceau(q):
    dossier, a, b, f = q; F = Film(dossier); e = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", f], stdin=subprocess.PIPE)
    for i in range(a, b): e.stdin.write(F.image(i / IPS).tobytes())
    e.stdin.close(); return e.wait(), {n: sorted(int(k) for k in p.casse) for n, p in F.plans.items() if p.casse}


def eteint(f):
    """Les sous-titres restent dans le fichier, mais éteints au départ : en bas de l'image, ils passeraient sur les légendes. ffmpeg allume toujours la première piste, on l'éteint donc à la main (dernier bit de « tkhd »)."""
    b = bytearray(open(f, "rb").read()); i = b.find(b"moov") - 4; fin = i + int.from_bytes(b[i:i + 4], "big"); i += 8
    while i < fin:
        n = int.from_bytes(b[i:i + 4], "big")
        if b[i + 4:i + 8] == b"trak" and b"sbtl" in b[i:i + n]: k = b.index(b"tkhd", i, i + n); b[k + 7] &= 0xFE
        i += n
    open(f, "wb").write(b)


def main():
    dossier, son, sortie = sys.argv[1:4]
    if sys.argv[4:]:
        F = Film(dossier)
        for a in sys.argv[4:]: Image.fromarray(F.image(float(a))).save(f"{sortie[:-4]}_{float(a):g}.jpg", quality=90)
        return
    Q = 4; K = [round(N * i / Q) for i in range(Q + 1)]; P_ = [f"{sortie[:-4]}_{i}.mp4" for i in range(Q)]
    with get_context("spawn").Pool(Q) as p: r = p.map(morceau, [(dossier, K[i], K[i + 1], P_[i]) for i in range(Q)])
    assert all(c == 0 for c, _ in r); print("images cassées remplacées :", {n: sorted({k for _, d in r for k in d.get(n, [])}) for n in DEBUT if any(n in d for _, d in r)}); l = sortie[:-4] + "_liste.txt"; open(l, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in P_))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", l, "-i", son, "-i", son.replace(".wav", ".srt"), "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:s", "mov_text", "-disposition:s:0", "0", "-metadata:s:s:0", "language=fra", "-metadata:s:a:0", "language=fra", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "6000k", "-bufsize", "12000k", "-pix_fmt", "yuv420p", "-af", "volume=1.5dB,alimiter=limit=0.84:level=disabled", "-c:a", "aac", "-ar", "48000", "-b:a", "192k", "-movflags", "+faststart", "-t", str(D), sortie], check=True); eteint(sortie); [os.remove(f) for f in P_ + [l]]


if __name__ == "__main__": main()
