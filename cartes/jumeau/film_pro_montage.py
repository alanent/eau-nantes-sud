"""Monte « Nantes, jumeau numérique 3D » : prises de film_pro.py et de film_vivre.py, étiquettes de sources, légendes, passages, fin sur le code.

  .venv/bin/python -I cartes/jumeau/film_pro_montage.py <prises> <prises de film_vivre> <son.wav> <sortie.mp4> [image à 12.5 24 …]

Avec des temps à la fin, le script n'écrit que ces images (sortie_12.5.jpg). Une prise absente est remplacée par un aplat gris, pour régler les textes avant de tourner.
Chaque chiffre à l'écran est relu dans les fichiers de la page au démarrage, et chaque producteur cité dans couches/dates.json : si l'un a changé, le montage s'arrête.
"""
import glob, importlib.util, json, math, os, subprocess, sys
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__))


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


F, VM = module("film_pro"), module("film_vivre_montage"); COURT, M = VM.C, VM.M; couche, pose, texte = M.couche, M.pose, M.texte; lisse = lambda a, b, t: float(M.lisse(a, b, t))
L, H, IPS = 1920, 1080, 25; T, FIN, D = F.DEBUT, F.FIN, F.D; N = round(D * IPS); GX, GY = COURT.GX, COURT.GY; PAGE = COURT.PAGE
BLANC, PALE, OR = (255, 255, 255), (222, 231, 238), (255, 208, 122); NUIT = (11, 20, 30)
PASTILLE = {"MESURÉ": (112, 222, 176), "CALCULÉ": (134, 192, 255), "SIMULÉ": (255, 190, 98), "DÉCLARÉ": (212, 190, 255)}
P2 = {k: T[k] + v for k, v in F.PHRASE2.items()}      # quand commence la seconde question, ou la seconde idée, d'un plan

# (début, fin, le cas en français courant, source, pastille, ce que veut dire la pastille ici, identifiants dans dates.json)
def etiquettes():
    t, f = lambda n: T[n] + .3, lambda n: FIN[n] - .1
    return [
        (t("points"), f("points"), "Le relief, les toits et les arbres", "IGN, LiDAR HD, vols de 2024", "MESURÉ", "au laser, depuis un avion", ["lidar_hd"]),
        (t("rue"), f("rue"), "Les rues, les arbres, les lampadaires", "IGN, BD TOPO ; Nantes Métropole, Inventaire des arbres, Éclairage public", "DÉCLARÉ", "dans des registres publics", ["bdtopo_routes_rails", "arbres_nm", "luminaires_nm"]),
        (t("fiche"), f("fiche"), "Lire la fiche d'un lieu ou d'un arbre", "Nantes Métropole, Inventaire des arbres ; IGN, LiDAR HD ; INSEE, Écoles, santé, services", "DÉCLARÉ", "la hauteur, elle, est mesurée au laser", ["arbres_nm", "lidar_hd", "insee_bpe"]),
        (t("interieurs"), f("interieurs"), "Visiter un lieu de l'intérieur", "le projet, d'après des photos", "SIMULÉ", "intérieurs redessinés, simplifiés", []),
        (t("transports"), P2["transports"] - .05, "Les trams, les bus et les trains", "Naolib et Nantes Métropole ; SNCF Voyageurs", "CALCULÉ", "d'après les horaires et les retards annoncés", ["gtfs_naolib", "retards_naolib", "gtfs_sncf"]),
        (P2["transports"] + .1, f("transports"), "Les voitures", "Nantes Métropole, Fluidité des grands axes", "SIMULÉ", "en partie d'après le trafic mesuré", ["fluidite_nm"]),
        (t("direct"), f("direct"), "La météo et l'air, aujourd'hui", "Open-Meteo ; Air Pays de la Loire", "CALCULÉ", "prévisions du jour", ["open_meteo", "air_apl"]),
        (t("journee"), f("journee"), "Revoir une journée passée", "Nantes Métropole, Comptages de vélos", "MESURÉ", "par des compteurs dans la rue", ["velo_comptages"]),
        (t("loire"), f("loire"), "Voir l'eau monter avec la marée", "Hub'Eau, réseau Vigicrues, pont Anne-de-Bretagne", "MESURÉ", "toutes les 10 minutes ; ciel et berges imaginés", ["hubeau_loire"]),
        (t("communes"), f("communes"), "Les 24 communes de la métropole", "IGN et INSEE, limites des communes", "DÉCLARÉ", "limites officielles", ["communes"]),
        (t("batiments"), P2["batiments"] - .05, "L'âge des bâtiments", "CSTB, Base nationale des bâtiments", "DÉCLARÉ", "dans des registres publics", ["bdnb"]),
        (P2["batiments"] + .25, f("batiments"), "Ce que consomment les bâtiments", "CSTB, Base nationale des bâtiments", "DÉCLARÉ", "diagnostics énergétiques", ["bdnb"]),
        (t("chauffage"), f("chauffage"), "Le réseau de chauffage urbain", "Nantes Métropole, Réseaux de chaleur", "DÉCLARÉ", "plan publié", ["chaleur_nm"]),
        (t("sols"), f("sols"), "Les sols qui absorbent la pluie", "IGN, CoSIA, occupation du sol", "CALCULÉ", "lecture automatique de photos aériennes", ["cosia", "sols_cosia"]),
        (t("regles"), P2["regles"] - .05, "Le plan d'urbanisme", "Nantes Métropole, Plan local d'urbanisme", "DÉCLARÉ", "règles officielles de construction", ["plum"]),
        (P2["regles"] + .25, f("regles"), "Les zones inondables", "services de l'État (DDTM), Plans de prévention des inondations", "DÉCLARÉ", "documents officiels", ["ppri"]),
        (t("chaleur"), P2["chaleur"] - .05, "Les surfaces les plus chaudes en été", "le projet, d'après l'IGN, Météo-France et Landsat", "CALCULÉ", "pour le 29 juillet 2026, vers 13 h", ["ilots_calcules"]),
        (P2["chaleur"] + .15, f("chaleur"), "Les surfaces les plus chaudes en été", "USGS et NASA, satellite Landsat", "MESURÉ", "à droite, le même jour, depuis l'espace", ["landsat_surface"]),
        (t("eau"), f("eau"), "L'eau de la Loire, avant le robinet", "Hub'Eau, contrôle sanitaire des eaux brutes", "MESURÉ", "analyses du 11 octobre 2022", ["hubeau_qualite"]),
        (t("air"), f("air"), "La pollution de l'air", "Air Pays de la Loire, station Bouteillerie, à Nantes", "MESURÉ", "moyenne de chaque année", ["air_stations"]),
        (t("moustique"), f("moustique"), "Le moustique tigre, commune par commune", "agence régionale de santé (ARS) Pays de la Loire", "DÉCLARÉ", "liste officielle au 19 novembre 2026", ["ars_moustique"]),
        (t("cambriolages"), f("cambriolages"), "Les cambriolages enregistrés en 2025", "ministère de l'Intérieur, service statistique (SSMSI)", "DÉCLARÉ", "faits enregistrés, pas tous les faits commis", ["delinquance"]),
        (T["immeuble"] + .9, f("immeuble"), "Voir l'ombre d'un futur immeuble", "le projet, d'après l'IGN, LiDAR HD", "CALCULÉ", "l'immeuble est imaginaire", ["lidar_hd"]),
        (t("foule"), f("foule"), "Préparer un grand rassemblement", "le projet, d'après l'IGN, BD TOPO et LiDAR HD", "SIMULÉ", "foule imaginaire", ["bdtopo_batiments", "lidar_hd"]),
        (t("tempete"), f("tempete"), "Les rues à surveiller par grand vent", "Nantes Métropole, Inventaire des arbres ; IGN, LiDAR HD ; Météo-France", "CALCULÉ", "avec le vent de la tempête Ciaran, 2 novembre 2023", ["arbres_nm", "lidar_hd", "meteofrance_horaire"]),
        (t("pont"), f("pont"), "Les détours si un pont ferme", "le projet, d'après l'IGN, BD TOPO, rues et ponts", "CALCULÉ", "sans compter les embouteillages", ["bdtopo_routes_rails"]),
        (t("incendie"), f("incendie"), "Voir où part la fumée", "récit d'un officier de pompiers ; vent relevé à l'aéroport ; IGN, LiDAR HD", "SIMULÉ", "d'après l'accident réel du 15 juin 2015", ["lidar_hd"]),
        (t("crue"), f("crue") + .1, "Voir jusqu'où irait l'eau", "le projet, d'après l'IGN, Hub'Eau et Météo-France", "SIMULÉ", "crue inspirée de celle de 1910, avec de fortes pluies", ["crue_simulation"])]


# (début, fin, [(couleur, mot)], précision en petit)
def legendes():
    t, f = lambda n: T[n] + .3, lambda n: FIN[n] - .1
    return [
        (t("fiche"), f("fiche"), [("#f2a600", "École"), ("#ec4647", "Santé"), ("#257de0", "Service public"), ("#6a4ce2", "Sport, culture"), ("#00b894", "Lieu frais")], None),
        (t("journee"), f("journee"), [("#2fd0b0", "Plein : ce jour-là"), ("verre", "Transparent : un mardi ordinaire")], None),
        (t("batiments"), P2["batiments"] - .05, [("#a63c1c", "Avant 1915"), ("#f0a050", "De 1915 à 1999"), ("#cfe0ee", "Depuis 2000")], None),
        (P2["batiments"] + .25, f("batiments"), [("#2fa862", "Peu"), ("#f4e70f", "Moyennement"), ("#d7221f", "Beaucoup"), ("#a9a9a6", "Pas connu")], None),
        (t("chauffage"), f("chauffage"), [("#ff3b30", "Tuyaux, et bâtiments déjà raccordés"), ("#f6c7a4", "Bâtiments tout près")], "Les tuyaux sont enterrés ; certains sont peut-être seulement prévus"),
        (t("sols"), f("sols"), [("#1f9a3a", "Herbe, arbres : la pluie entre"), ("#c95a3a", "Toits, routes : elle ruisselle")], None),
        (t("regles"), P2["regles"] - .05, [("#f47230", "Logements, commerces"), ("#6a4ce2", "Activités"), ("#008a17", "Nature")], "Bleu : équipements. Rouge : à urbaniser. Gris : règlement à part"),
        (P2["regles"] + .25, f("regles"), [("#e8322f", "En rouge, en bleu, en jaune : là où l'eau peut venir")], "Lors de la grande crue prise comme repère par l'État"),
        (t("chaleur"), f("chaleur"), [("#8a3f17", "Foncé : plus chaud"), ("#cfe3f5", "Bleu, blanc : plus frais")], "Température des toits, des rues et des arbres, pas celle de l'air"),
        (T["air"] + .9, f("air"), [("#f5a27c", "Plus de ce gaz"), ("#93b9f5", "Moins")], "Couleurs : carte calculée pour 2025"),
        (t("moustique"), f("moustique"), [("#4f9f94", "Déjà sur la liste"), ("#f0b740", "Ajoutée cette année-là"), ("#cfcdbf", "Pas sur la liste")], "Pas sur la liste ne veut pas dire « sans moustique »"),
        (t("cambriolages"), f("cambriolages"), [("#6d47ab", "Plus foncé : plus de cambriolages pour 1 000 logements"), ("#a9aaa6", "Non publié")], None),
        (t("tempete"), f("tempete"), [("#ffd76a", "Quelques grands arbres"), ("#e8322f", "Beaucoup")], "Cela ne dit pas quels arbres tomberaient"),
        (t("pont"), f("pont"), [("#1f7fb0", "Trajet habituel"), ("tirets", "Détour"), ("#c0281e", "Là où l'on perd le plus de temps")], None),
        (t("crue"), f("crue") + .1, [("#ffd21f", ""), ("#ff8a1c", ""), ("#e8322f", "Du jaune au rouge : de plus en plus d'eau au pied du bâtiment")], None)]


# (début, fin, [(texte, taille, couleur)]) : une phrase en grand, toujours en haut à gauche, sous le nom du chapitre
def faits():
    t, f = lambda n: T[n] + .5, lambda n: FIN[n] - .15; m = T["interieurs"] + DEMI
    return [
        (t("points"), f("points"), [("Plus de 800 millions de points mesurés", 50, BLANC)]),
        (T["interieurs"] + .2, m - .05, [("La Cigale", 56, BLANC), ("un restaurant", 40, PALE)]), (m + .1, f("interieurs"), [("Le passage Pommeraye", 56, BLANC), ("une galerie marchande", 40, PALE)]),
        (t("direct"), f("direct"), [("Mercredi 30 décembre 2026", 50, BLANC)]),
        (t("journee") + .6, f("journee"), [("63 % de vélos en moins", 60, OR), ("le 17 mars 2020, par rapport à un mardi ordinaire", 38, PALE)]),
        (T["eau"] + .3, f("eau"), [("Eau de la rivière.", 54, BLANC), ("Ce n'est pas l'eau du robinet.", 54, BLANC)]),
        (T["foule"] + .3, f("foule"), [("50 000 personnes imaginaires", 54, BLANC), ("dans les vraies rues", 40, PALE)]),
        (T["pont"] + .3, f("pont"), [("De Bouguenais à Saint-Herblain :", 42, PALE), ("environ 10 minutes par ce pont,", 50, BLANC), ("24 à 29 minutes sans lui", 50, OR)]),
        (T["crue"] + 3.9, FIN["crue"], [("Environ 1 bâtiment sur 16", 60, OR), ("dans un carré de 9 km autour du centre", 38, PALE), ("Touché : au moins 20 cm d'eau à son pied. Ordre de grandeur.", 32, PALE)])]


DEMI = F.DEMI      # le changement de lieu, dans « interieurs »
# (début du passage, durée, prise d'arrivée, forme)
SUITE = [("A_ouverture", 0, 0, ""), ("B_fiche", T["fiche"] - .3, .6, "fondu"), ("C_cigale", T["interieurs"] - .2, .4, "fondu"), ("C_pommeraye", T["interieurs"] + DEMI, 0, "coupe"), ("D_tram", T["transports"] - .1, .3, "fondu"), ("D_voitures", P2["transports"] - .1, 0, "coupe"),
         ("E_direct", T["direct"] - .15, .3, "fondu"), ("F_journee", T["journee"] - .25, .5, "fondu"), ("G_loire", T["loire"] - .3, .6, "fondu"), ("P_epoque", T["batiments"] - .3, .6, "fondu"), ("P_energie", P2["batiments"] - .3, .8, "trait"), ("P_chauffage", T["chauffage"] - .3, .8, "trait"), ("P_sols", T["sols"] - .3, .8, "trait"), ("P_plu", T["regles"] - .3, .8, "trait"), ("H_ppri", P2["regles"] - .3, .8, "trait"),
         ("D_calcul", T["chaleur"] - .3, .6, "fondu"), ("H_loire", T["eau"] - .3, .6, "fondu"), ("I_air", T["air"] - .2, 1., "nappe"), ("F_annees", T["moustique"] - .3, .5, "fondu"), ("J_faits", T["cambriolages"] - .25, .5, "fondu"), ("I_immeuble", T["immeuble"] - .2, .4, "fondu"), ("J_foule", T["foule"] - .2, .4, "fondu"), ("K_tempete", T["tempete"] - .2, .5, "fondu"), ("L_pont", T["pont"] - .2, .5, "fondu"),
         ("M_incendie", T["incendie"] - .2, .5, "fondu"), ("N_crue", T["crue"] - .2, .6, "fondu"), ("SOURCES", T["sources"], 0, "coupe"), ("K_retour", T["fin"] - .2, .6, "fondu")]
# Les prises de film_vivre.py : [(seconde du film, seconde dans la prise)…], entre deux points la lecture avance régulièrement.
ANCIENNES = {"D_calcul": [(T["chaleur"] - .3, .1), (T["chaleur"] + 2.6, 3.0), (FIN["chaleur"] + .4, 6.3)], "H_loire": [(T["air"] - 6.4, 0), (T["air"] + 1, 7.4)], "I_air": [(T["air"] - .2, 0), (T["air"] + 2.6, 2.8), (FIN["air"] + .3, 3.8)],
             "F_annees": [(T["moustique"] - .3, .3), (T["moustique"] + 1.2, 2.0), (FIN["moustique"] + .4, 5.9)], "J_faits": [(T["cambriolages"] - .25, .15), (T["cambriolages"] + .6, 1.0), (FIN["cambriolages"] + .3, 3.7)], "K_retour": [(T["fin"] - .2, 1.5), (T["fin"] + 3.0, 4.7), (FIN["fin"], 6.5)]}
TRAIT_CHALEUR = (P2["chaleur"] - .2, P2["chaleur"] + .7)      # le trait entre par la droite et s'arrête au milieu
SATELLITE = 2.8      # la prise du satellite commence 2,8 s après celle du calcul, sur la même trajectoire


def chiffres():
    """Tout ce qui est écrit à l'écran, relu dans les fichiers que la page affiche."""
    j = lambda *p: json.load(open(os.path.join(PAGE, *p))); annees, no2 = VM.chiffres()      # chaleur, eau trouble, air, moustique, cambriolages : les contrôles de film_vivre_montage.py
    assert annees[2022] == 5 and annees[2026] == 18 and dict(no2)[2008] == 21.0 and dict(no2)[2025] == 8.5 and 1500 / 8.4 > 178
    q = next(q for q in j("simulation", "journees.json")["journees"] if q["cle"] == "confinement"); assert "Sur la journée entière" in q["bilan"] and "vélos comptés (− 63 %)" in q["bilan"] and "médiane de 8 mardis" in q["reference"]
    m = dict(json.load(open(os.path.join(ICI, "teaser_maree.json")))["mesures"]); a, b = m[1798295400], m[1798310400]; assert (a, b) == (1.732, 6.707) and a == min(m.values()) and round(b - a) == 5      # 14 h 30 et 18 h 40 en temps universel
    c = next(c for c in j("couches", "crues.json")["liste"] if c["id"] == "1910"); F.verifie_crue(c)
    d = {s["id"]: s for s in j("couches", "dates.json")["sources"]}; assert len(d) == 93, len(d)
    for *_, src, _, _, ids in etiquettes():
        for i in ids: p = d[i]["producteur"]; assert any(w.lower() in src.lower() for w in (p, p.split(",")[0], p.split(" (")[0], "le projet", "services de l'État", "SNCF Voyageurs", "agence régionale")) or i in ("landsat_surface", "communes"), (i, p, src)
    return annees, no2


def rond(d, boite, r, c): d.rounded_rectangle(boite, r, fill=c)
def carte(boite, r=22, a=196): im = Image.new("RGBA", (L * 2, H * 2), (0, 0, 0, 0)); rond(ImageDraw.Draw(im), [2 * v for v in boite], 2 * r, (*NUIT, a)); return im.resize((L, H), Image.LANCZOS)
def large(t, s, e=0.): return M.police(s).getlength(t) + e * (len(t) - 1)


GAUCHE, BAS = 64, H - 52


def coupe_lignes(t, s, w):
    """Coupe entre deux producteurs, au plus équilibré ; sinon entre deux mots."""
    if large(t, s) <= w: return [t]
    M_ = t.split(" ; "); C_ = [(" ; ".join(M_[:i]) + " ;", " ; ".join(M_[i:])) for i in range(1, len(M_))]; C_ = [c for c in C_ if max(large(q, s) for q in c) <= w]
    if C_: return list(min(C_, key=lambda c: max(large(q, s) for q in c)))
    r = [""]
    for m in t.split(" "):
        if large((r[-1] + " " + m).strip(), s) > w: r.append(m)
        else: r[-1] = (r[-1] + " " + m).strip()
    return r


def etiquette(nom, source, pastille, dit):
    """L'étiquette du film : le cas, la source, et une pastille qui dit si c'est mesuré, calculé, simulé ou déclaré. Toujours au même endroit."""
    S = coupe_lignes("Source : " + source, 31, 1120); w = max(large(nom, 47), *(large(s, 31) for s in S), large(pastille, 27, 1.5) + 40 + 18 + large(dit, 31)) + 76; w = max(w, 760); h = 30 + 50 + 12 + 40 * len(S) + 12 + 46 + 26; x, y = GAUCHE, BAS - h
    im = carte((x, y, x + w, BAS)); d = ImageDraw.Draw(im); c = PASTILLE[pastille]; rond(d, (x, y + 24, x + 8, BAS - 24), 4, (*c, 255)); q = y + 30 + 41; texte(im, (x + 38, q), nom, 47, .1, BLANC)
    for s in S: q += 45 if s is S[0] else 40; texte(im, (x + 38, q), s, 31, .1, PALE)
    q += 24; lp = large(pastille, 27, 1.5) + 40; rond(d, (x + 38, q, x + 38 + lp, q + 44), 22, (*c, 255)); texte(im, (x + 58, q + 32), pastille, 27, 1.5, NUIT); texte(im, (x + 38 + lp + 18, q + 33), dit, 31, .1, BLANC)
    return couche(im), y


def legende(L_, note, bas, haut=None):
    """Les couleurs expliquées, posées juste au-dessus de l'étiquette."""
    W_ = [44 + large(m, 33) + 34 if m else 40 for _, m in L_]; w = max(sum(W_) + 26, large(note, 28) + 66 if note else 0); h = 66 + (38 if note else 0); y = haut or bas - 14 - h; im = carte((GAUCHE, y, GAUCHE + w, y + h), 18); d = ImageDraw.Draw(im); x = GAUCHE + 30
    for (c, m), l in zip(L_, W_):
        if c == "verre": rond(d, (x, y + 18, x + 30, y + 48), 7, (255, 255, 255, 70)); d.rounded_rectangle((x, y + 18, x + 30, y + 48), 7, outline=(230, 250, 246, 255), width=3)
        elif c == "tirets": d.line((x, y + 33, x + 34, y + 33), fill=(255, 255, 255, 255), width=8); [d.line((x + 3 + 12 * i, y + 33, x + 10 + 12 * i, y + 33), fill=(20, 20, 20, 255), width=5) for i in range(3)]
        else: rond(d, (x, y + 18, x + 30, y + 48), 7, c); d.rounded_rectangle((x, y + 18, x + 30, y + 48), 7, outline=(255, 255, 255, 130), width=2)
        if m: texte(im, (x + 44, y + 45), m, 33, .1, BLANC)
        x += l
    if note: texte(im, (GAUCHE + 30, y + 84), note, 28, .1, PALE)
    return couche(im)


def bloc(L_, x=GAUCHE, y=124, ancre="g"):
    """Une phrase en grand, sur un carton doux."""
    w = max(large(t, s) for t, s, _ in L_) + 64; h = sum(s * 1.28 for _, s, _ in L_) + 34; x0 = x if ancre == "g" else x - w if ancre == "d" else x - w / 2; im = carte((x0, y, x0 + w, y + h), 20, 178); q = y + 14
    for t, s, c in L_: q += s * 1.28; texte(im, (x0 + 32, q - s * .22), t, s, .1, c)
    return couche(im)


def fleche():
    """La flèche de la souris, dessinée."""
    im = Image.new("RGBA", (240, 320), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = [(10, 10), (10, 232), (62, 186), (98, 268), (136, 252), (100, 172), (168, 166)]; d.polygon(P, fill=(255, 255, 255, 255)); d.line(P + [P[0], P[1]], fill=(16, 22, 30, 255), width=11, joint="curve"); return im.resize((60, 80), Image.LANCZOS)


def chapitre(k):
    """Où l'on en est : six traits, dont un allumé, et le nom du chapitre."""
    im = Image.new("RGBA", (L, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(6): rond(d, (GAUCHE + i * 54, 52, GAUCHE + i * 54 + 44, 58), 3, (255, 255, 255, 255 if i == k else 105))
    texte(im, (GAUCHE, 100), F.CHAPITRES[k], 34, .4, BLANC); return couche(Image.alpha_composite(carte((GAUCHE - 22, 36, GAUCHE + max(314, large(F.CHAPITRES[k], 34, .4)) + 22, 116), 16, 118), im))


def serre(x, k):
    """La carte des communes se resserre et glisse à droite, pour laisser la place aux textes ; autour, la nuit continue."""
    if k <= 0: return x
    z = 1 - .16 * k; w, h = round(L * z), round(H * z); a, b = round((L - w) * .5 + 215 * k), round((H - h) * .5 - 46 * k); y = np.empty_like(x); y[:] = np.median(x[:40, -200:].reshape(-1, 3), 0); im = np.asarray(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)).astype(np.float32); b0 = max(0, b); q = min(L, a + w); e = min(H, b + h); m = np.clip(np.minimum(np.arange(w), h * 9) / 160, 0, 1)[None, :, None] * np.clip(np.arange(h)[::-1] / 120, 0, 1)[:, None, None]; m = 1 - (1 - m) * min(1, 3 * k)
    y[b0:e, a:q] = (im * m + y[0, 0] * (1 - m))[b0 - b:e - b, :q - a]; return y


class Vivre(VM.Film):
    """Les prises de « Bien vivre à Nantes », avec leurs réglages de lumière d'origine."""
    def __init__(self, dossier): n = list(ANCIENNES) + ["D_mesure"]; self.plans = {k: VM.Plan(dossier, k) for k in n}; self.lueurs = {k: VM.Lueur(dossier, k, *q) for k, q in VM.LUEURS.items() if k in n}; self.cams = {p["nom"]: p for p in VM.V.PLANS}; self.soins = {}


class Prises:
    """Lit les prises dans l'ordre, garde les deux dernières images, et mélange deux voisines quand la lecture est ralentie."""
    def __init__(self, neuves, vieilles): self.d = neuves; self.p = {}; self.photos = {}; self.v = Vivre(vieilles); self.vu = {}; self.debut = {p["nom"]: p["debut"] for p in F.PLANS}; self.cadres = {p["nom"]: p.get("cadres") for p in F.PLANS}; self.manque = set()
    def garde(self, nom, k, f):
        g = self.vu.setdefault(nom, {})
        if k not in g:
            g[k] = f(k)
            for q in sorted(g)[:-3]: del g[q]
        return g[k]
    def neuve(self, nom, t, gain=1., sat=1.10):
        if nom not in self.p: f = os.path.join(self.d, nom + ".mp4"); self.p[nom] = VM.Plan(self.d, nom) if os.path.exists(f) else None
        if self.p[nom] is None: self.manque.add(nom); return np.full((H, L, 3), 96, np.float32)
        x = self.garde(nom, max(0, round((t - self.debut[nom]) * IPS)), self.p[nom].image); x = np.stack([M.TABLE[x[..., k], k] for k in range(3)], -1); g = x.mean(-1, keepdims=True); return (g + (x - g) * sat) * gain
    def photo(self, nom, z=1.):
        if nom not in self.photos: f = os.path.join(self.d, nom + ".jpg"); self.photos[nom] = Image.open(f).convert("RGB") if os.path.exists(f) else None
        im = self.photos[nom]
        if im is None: self.manque.add(nom); return np.full((H, L, 3), 96, np.float32)
        w, h = im.width / z, im.height / z; a, b = (im.width - w) / 2, (im.height - h) / 2; x = np.asarray(im.resize((L, H), Image.LANCZOS, box=(a, b, a + w, b + h))); x = np.stack([M.TABLE[x[..., k], k] for k in range(3)], -1); g = x.mean(-1, keepdims=True); return g + (x - g) * 1.10
    def ancienne(self, nom, t, dec=0., de=None):
        P = ANCIENNES[de or nom]; q = float(np.interp(t, [a for a, _ in P], [b for _, b in P])) - dec; k = max(0., q * IPS); i, f = int(k), k - int(k); lit = lambda i: self.garde(nom, i, lambda i: self.v.plan(nom, VM.DEBUT[nom] + i / IPS)); n = self.v.plans[nom].n - 1
        if f < .04 or i >= n: return lit(min(i, n))
        if f > .96: return lit(i + 1)
        return lit(i) * (1 - f) + lit(i + 1) * f


class Film:
    def __init__(self, neuves, vieilles):
        self.annees, self.no2 = chiffres(); self.P = Prises(neuves, vieilles); self.cartes = []
        E = etiquettes(); L_ = legendes(); haut = {}
        for a, b, n, s, p, dit, _ in E: assert b - a >= 2.5, (n, round(b - a, 2)); c, y = etiquette(n, s, p, dit); self.cartes.append((a, b, c)); haut[round(a, 1)] = y; haut[(a, b)] = y
        for a, b, l, note in L_:
            y = min(q[1] for q in ((k, v) for k, v in haut.items() if isinstance(k, tuple)) if q[0][0] < b - .3 and q[0][1] > a + .3); self.cartes.append((a, b, legende(l, note, y, 124 if a == T["fiche"] + .4 else None)))
        self.cartes += [(a, b, bloc(l)) for a, b, l in faits()]
        self.chap = []; noms = [s[0] for s in F.SCENES]; ch = [s[1] for s in F.SCENES]
        for k in range(6): i = [n for n, c in zip(noms, ch) if c == k]; self.chap.append((T[i[0]] + (.2 if k else 6.9), FIN[i[-1]] - (.05 if k < 5 else DFIN + .1), chapitre(k)))
        im = carte((0, 0, 1, 1)); s = "Simulation, pas une alerte officielle"; w = large(s, 32) + 60; im = carte((L - 56 - w, 48, L - 56, 112), 18, 205); ImageDraw.Draw(im).rounded_rectangle((L - 56 - w, 48, L - 56, 112), 18, outline=(255, 190, 98, 255), width=2); texte(im, (L - 56 - w / 2, 91), s, 32, .1, (255, 226, 178), "c"); self.simu = couche(im)
        self.titre = [COURT.mot(96, 812, "Nantes, jumeau numérique 3D", 92), COURT.mot(100, 880, "Une copie de la ville sur ordinateur, à explorer et à interroger", 43, (240, 244, 248), e=.2), COURT.mot(100, 944, "Projet personnel et indépendant", 38, (232, 238, 244), e=.3)]
        # la marée : la hauteur gagnée, à côté d'une maison à la même échelle
        self.mes = json.load(open(os.path.join(ICI, "teaser_maree.json")))["mesures"]; self.jauge = {}
        # l'air : deux barres à la même échelle
        self.barres = self.deux_barres(); self.cotes = [bloc([("Notre calcul", 54, (134, 192, 255)), ("Toits et rues : 8,6 °C de plus que les bois", 36, BLANC)], L / 2 - 36, 136, "d"), bloc([("Le satellite", 54, (112, 222, 176)), ("Toits et rues : 9,1 °C de plus que les bois", 36, BLANC)], L / 2 + 36, 136)]
        v = VM.decoupe(vieilles, "V"); a = np.asarray(v)[..., 3].max(0) > 0; B, i = [], 0
        while i < len(a):
            j = i
            while j < len(a) and a[j]: j += 1
            if j - i > 60: B.append((i, j))
            i = max(j, i + 1)
        assert len(B) == 3; self.verres = [w.resize((round(w.width * .86), round(w.height * .86)), Image.LANCZOS) for w in (v.crop((i, 0, j, v.height)) for i, j in B[:2])]
        self.nverres = [bloc([("À Mauves-sur-Loire", 38, BLANC), ("une eau presque claire", 32, PALE)], XV[0], 742, "c"), bloc([("À Nantes, le même jour", 38, BLANC), ("près de 180 fois plus de particules", 30, OR)], XV[1], 742, "c")]; self.dessin = bloc([("Verres dessinés", 28, PALE)], L - 56, H - 112, "d")
        self.annee = [(y, bloc([(str(y), 108, BLANC), (f"{self.annees[y]} communes sur 24", 48, OR)] if self.annees[y] > 1 else [(str(y), 108, BLANC), ("aucune commune sur 24", 48, OR)])) for y in (2018, 2022, 2024, 2026)]
        self.souris = fleche(); self.heures = {}; self.etsi = [COURT.mot(L / 2, 560, "Et si… ?", 170, ancre="c"), COURT.mot(L / 2, 650, "Faire des essais sur la maquette", 52, (240, 244, 248), "c", .3)]
        self.bandes = []
        for i, (p, l) in enumerate((("MESURÉ", ("par un appareil",)), ("CALCULÉ", ("à partir de mesures",)), ("SIMULÉ", ("un scénario imaginé",)), ("DÉCLARÉ", ("inscrit dans un", "registre public")))):
            x = 480 * i + 28; im = carte((x, 770, x + 424, 940), 20, 205); d = ImageDraw.Draw(im); w = large(p, 36, 2) + 48; rond(d, (x + 24, 792, x + 24 + w, 848), 28, (*PASTILLE[p], 255)); texte(im, (x + 48, 833), p, 36, 2, NUIT); [texte(im, (x + 26, 892 + 38 * j - (4 if len(l) > 1 else 0)), s, 36 if len(l) == 1 else 34, .1, BLANC) for j, s in enumerate(l)]; e = Image.new("RGBA", (L, H), (0, 0, 0, 0)); texte(e, (x + 6, 750), ("Chaleur vue du ciel", "Sols et pluie", "Crue", "Âge des bâtiments")[i], 34, .2, BLANC); self.bandes.append(couche(Image.alpha_composite(COURT.ombre(e, 9, 1.9), im)))
        self.nb = bloc([("93 sources de données, toutes citées dans la page", 46, BLANC)], L / 2, 962, "c")
        # la fin
        q = Image.open(os.path.join(ICI, "teaser_qr.png")).convert("L"); c = 12; b = q.width * c + 6 * c; j = Image.new("RGBA", (L, H), (0, 0, 0, 0)); x, y = 1330, 250; ImageDraw.Draw(j).rounded_rectangle((x, y, x + b, y + b), 24, fill=(255, 255, 255, 255)); n = Image.new("RGBA", q.size, (0, 0, 0, 0)); n.putalpha(q.point(lambda v: 255 - v)); j.alpha_composite(n.resize((q.width * c, q.width * c), Image.NEAREST), (x + 3 * c, y + 3 * c)); self.qr = couche(j)
        self.fin = [COURT.mot(110, 330, "Nantes,", 116), COURT.mot(110, 446, "jumeau numérique 3D", 88), COURT.mot(112, 566, "Voir le code et la méthode :", 46, (240, 244, 248), e=.3), COURT.mot(112, 638, "github.com/alanent/eau-nantes-sud", 56, e=.5), COURT.mot(112, 730, "Projet personnel et indépendant, sans lien avec Nantes Métropole", 38, (240, 244, 248), e=.2)]
        K = ["Données : IGN, Nantes Métropole, Naolib, SNCF Voyageurs, CSTB, INSEE, Hub'Eau et Vigicrues, Météo-France, Open-Meteo, Air Pays de la Loire,", "ARS Pays de la Loire, ministère de l'Intérieur (SSMSI), DDTM de la Loire-Atlantique, USGS et NASA, Base Adresse Nationale,", "© les contributeurs d'OpenStreetMap. Voix de synthèse, musique originale."]
        self.bas = [COURT.mot(L / 2, H - 150 + 44 * i, k, 27, (232, 238, 244), "c", .1) for i, k in enumerate(K)]
    def deux_barres(self):
        """2008 et 2025 côte à côte, à la même échelle, et ce que l'on mesure."""
        x0, y0, w, h = 1130, 190, 734, 560; im = carte((x0, y0, x0 + w, y0 + h), 24, 214); d = ImageDraw.Draw(im); y = y0 + 380
        for i, (a, v) in enumerate(((2008, 21.0), (2025, 8.5))): x = x0 + 90 + i * 330; hh = v * 13; rond(d, (x, y - hh, x + 210, y), 10, (245, 162, 124, 255) if i == 0 else (147, 185, 245, 255)); texte(im, (x + 105, y - hh - 16), f"{v:g}".replace(".", ","), 60, .3, BLANC, "c"); texte(im, (x + 105, y + 46), str(a), 42, .3, PALE, "c")
        d.line((x0 + 50, y, x0 + w - 50, y), fill=(255, 255, 255, 170), width=3); texte(im, (x0 + w / 2, y0 + 478), "Dioxyde d'azote, un gaz qui vient surtout du trafic", 29, .1, BLANC, "c"); texte(im, (x0 + w / 2, y0 + 520), "en microgrammes par mètre cube d'air", 28, .1, PALE, "c"); return couche(im)
    def maree(self, t):
        """L'eau gagnée depuis la marée basse, à côté d'une maison de deux étages : même échelle."""
        v = F._ecoule(t); s = 1798295400 + v * 15000; A, B = zip(*self.mes); g = float(np.interp(s, A, B)) - 1.732; m = int(s // 600 * 600); cle = (m, round(g, 2))
        if cle not in self.jauge:
            e = 60; x0, y0, w, h = 1386, 150, 478, 560; im = carte((x0, y0, x0 + w, y0 + h), 24, 210); d = ImageDraw.Draw(im); sol = y0 + 470; heure = 1 + m % 86400 // 3600; mn = m % 3600 // 60; texte(im, (x0 + 34, y0 + 74), f"{heure} h {mn:02d}", 56, .3, BLANC)
            d.rounded_rectangle((x0 + 44, sol - 5.4 * e, x0 + 154, sol), 10, outline=(255, 255, 255, 120), width=3); rond(d, (x0 + 49, sol - 5 - g * e, x0 + 149, sol - 5), 6, (74, 156, 232, 255))
            mx = x0 + 214; hh = 5.0 * e; d.polygon([(mx - 14, sol - hh), (mx + 105, sol - hh - 62), (mx + 224, sol - hh)], fill=(196, 104, 74, 255)); d.rectangle((mx, sol - hh, mx + 210, sol), fill=(238, 222, 190, 255)); d.line((mx, sol - hh / 2, mx + 210, sol - hh / 2), fill=(176, 156, 122, 255), width=4)
            for i in (0, 1):
                for k in (0, 1, 2):
                    if i == 0 and k == 1: rond(d, (mx + 88, sol - 98, mx + 124, sol), 3, (110, 78, 56, 255)); continue
                    rond(d, (mx + 24 + 64 * k, sol - i * hh / 2 - 100, mx + 58 + 64 * k, sol - i * hh / 2 - 48), 3, (92, 128, 150, 255))
            d.line((x0 + 30, sol, x0 + w - 30, sol), fill=(255, 255, 255, 170), width=3); texte(im, (x0 + 34, sol + 56), f"+ {round(g):d} m" if g >= .5 else "marée basse", 46, .2, OR); self.jauge = {cle: couche(im)}
        return self.jauge[cle]
    def horloge(self, dit, x=GAUCHE, y=124, ancre="g"):
        if (dit, y) not in self.heures: self.heures[(dit, y)] = bloc([(a, s, c) for a, s, c in dit], x, y, ancre)
        return self.heures[(dit, y)]
    def vue(self, nom, t):
        P = self.P
        if nom[0:2] == "P_":      # la vue fixe : on recule très doucement, et l'on arrive juste sur le cadre de la prise suivante
            z = 1.055 - .055 * min(1, max(0, (t - T["batiments"] + .3) / (P2["regles"] + .5 - T["batiments"] + .3))); return P.photo(nom, z) * (1.35 if nom == "P_chauffage" else 1.)
        if nom == "SOURCES": return self.quatre(t)
        if nom == "D_calcul":
            A = P.ancienne("D_calcul", t); a, b = TRAIT_CHALEUR
            if t < a: return A
            B = P.ancienne("D_mesure", t, SATELLITE, "D_calcul"); return self.trait(A, B, L * 1.01 * (1 - .505 * lisse(a, b, t)), droite=True)
        if nom in ("F_annees", "J_faits"): return serre(P.ancienne(nom, t), lisse(T["moustique"] - .3, T["moustique"] + 1.2, t))
        if nom in ANCIENNES: return P.ancienne(nom, t)
        return P.neuve(nom, t, {"K_tempete": 1.55, "F_journee": .84, "A_ouverture": 1 + .3 * lisse(T["rue"] + 2.2, FIN["rue"], t)}.get(nom, 1.) if nom != "G_loire" else 1.12 + .35 * lisse(T["communes"], T["communes"] + 1.8, t))
    def trait(self, A, B, xl, droite=False):
        """La ligne claire qui pose l'information suivante au même endroit."""
        k = np.clip(GX[:1] - xl + .5, 0, 1)[..., None] if droite else np.clip(xl - GX[:1] + .5, 0, 1)[..., None]; x = A * (1 - k) + B * k; o = np.exp(-np.abs(GX[:1] - xl) / 16)[..., None]; x *= 1 - .4 * o; k = np.clip(4 - np.abs(GX[:1] - xl), 0, 1)[..., None]; return x * (1 - k) + 255 * k
    def quatre(self, t):
        """La même vue en quatre bandes ; la Loire les traverse sans se rompre."""
        fond = self.P.neuve("N_crue", t); u = T["sources"]; x = fond.copy(); B = ["P_satellite", "P_sols", None, "P_epoque"]; q = F.MOTS; xl = float(np.interp(t, [u + .1, *[m - .1 for m in q], q[3] + .5], [0, 90, 480, 960, 1440, 1925]))
        for i, n in enumerate(B):
            a, b = 480 * i, min(480 * (i + 1), int(xl))
            if n and b > a: x[:, a:b] = self.P.photo(n)[:, a:b]
        for i in (1, 2, 3):
            if xl > 480 * i: x[:, 480 * i - 2:480 * i + 2] = 255
        if u + .1 < t < q[3] + .5: o = np.exp(-np.abs(GX[:1] - xl) / 16)[..., None]; x *= 1 - .4 * o; k = np.clip(4 - np.abs(GX[:1] - xl), 0, 1)[..., None]; x = x * (1 - k) + 255 * k
        return x
    def decor(self, t):
        i = max(k for k, s in enumerate(SUITE) if s[1] <= t + 1e-6); nom, a, d, forme = SUITE[i]
        if not d or t >= a + d - 1e-6: return self.vue(nom, t)
        A, B = self.vue(SUITE[i - 1][0], t), self.vue(nom, t); u = (t - a) / d; e = u * u * (3 - 2 * u)
        if forme == "trait": return self.trait(A, B, L * (1.04 * e - .02))
        if forme == "nappe": g = 1 - GY / H + VM.BORD * .34; f = -.2 + 1.45 * (u * .55 + e * .45); k = np.clip((f - g) / .10, 0, 1)[..., None]; return A * (1 - k) + B * k
        return A * (1 - e) + B * e
    def nantes(self, x, t):
        """Le nom de Nantes, posé sur la commune."""
        k = lisse(T["communes"] + 2.6, T["communes"] + 3.0, t) * (1 - lisse(FIN["communes"] - .3, FIN["communes"], t))
        if k <= 0: return
        c = self.P.cadres["G_loire"]; c = c[min(len(c) - 1, max(0, round((t - self.P.debut["G_loire"]) * IPS)))]; a, b = VM.ecran(c, 900, -1700); pose(x, COURT.mot(a, b, "Nantes", 46, ancre="c"), k)
    def image(self, t):
        x = self.decor(t); vu = lambda a, b, e=.25: lisse(a, a + e, t) * (1 - lisse(b - e, b, t)); carte_ = T["batiments"] - .3 <= t < T["eau"] or T["sources"] <= t < T["fin"]
        if not carte_: x = x * COURT.VIGNETTE
        if t < 6.9: k = vu(1.0, 6.6, .35); x = x * (1 - .5 * k * np.clip((GY - 560) / 420, 0, 1)[..., None] * np.clip(1.25 - GX / 1700, 0, 1)[..., None]); [pose(x, c, lisse(1.0 + .25 * i, 1.4 + .25 * i, t) * (1 - lisse(T["points"] - .5, T["points"] - .1, t))) for i, c in enumerate(self.titre)]
        if T["communes"] < t < FIN["communes"]: self.nantes(x, t)
        a = T["immeuble"]
        if a - .25 < t < a + 1.0: k = lisse(a - .25, a, t) * (1 - lisse(a + .55, a + 1.0, t)); x = x * (1 - .82 * k); [pose(x, c, k) for c in self.etsi]
        a = T["fiche"]
        if a + .3 < t < a + 3.4:      # la souris va jusqu'à l'arbre, clique, et un cercle le désigne
            k = lisse(a + .4, a + 1.6, t); u, v = 1330 - 370 * k, 960 - 310 * k; r = max(0., t - a - 1.7)
            if r > 0: q = np.sqrt((GX - 960) ** 2 + (GY - 650) ** 2); m = np.clip(4.5 - np.abs(q - 30 - 105 * min(1, r / .45) ** .6), 0, 1)[..., None] * (1 - lisse(a + 3.0, a + 3.4, t)); x = x * (1 - m) + 255 * m
            VM.colle(x, self.souris, u + 30, v + 80, 1, vu(a + .3, a + 2.6))
        if T["loire"] + .3 < t < FIN["loire"]: pose(x, self.maree(t), vu(T["loire"] + .3, FIN["loire"] + .1))
        if T["air"] + .6 < t < FIN["air"] - .1: pose(x, self.barres, vu(T["air"] + .6, FIN["air"] - .1))
        if P2["chaleur"] + .5 < t < FIN["chaleur"] - .1: [pose(x, c, vu(P2["chaleur"] + .5, FIN["chaleur"] - .1)) for c in self.cotes]
        if T["eau"] + .2 < t < FIN["eau"]:
            for i, (v, cx) in enumerate(zip(self.verres, XV)): m = lisse(T["eau"] + .3 + .15 * i, T["eau"] + 1.0 + .15 * i, t) * (1 - lisse(FIN["eau"] - .5, FIN["eau"] - .05, t)); VM.colle(x, v, cx, 716 + (1 - m) * 60, 1, m); pose(x, self.nverres[i], m)
            pose(x, self.dessin, vu(T["eau"] + 1, FIN["eau"] - .1))
        if T["moustique"] + .2 < t < FIN["moustique"]:
            P = ANCIENNES["F_annees"]; q = 25. + float(np.interp(t, [a for a, _ in P], [b for _, b in P])); y = [v for d, v in VM.V.ANNEES if d <= 0 or q >= d + VM.V.TEINTE - 1e-6][-1]; pose(x, dict(self.annee)[y], vu(T["moustique"] + .2, FIN["moustique"] - .05))
        if T["immeuble"] + .9 < t < FIN["immeuble"]: h = next(p for p in F.PLANS if p["nom"] == "I_immeuble")["heures"]; h = h[min(len(h) - 1, max(0, round((t - self.P.debut["I_immeuble"]) * IPS)))]; m = int(h * 60 // 15 * 15); pose(x, self.horloge((("Immeuble imaginaire", 54, BLANC), (f"Son ombre en mars, à {m // 60} h {m % 60:02d}", 42, PALE))), vu(T["immeuble"] + 1.0, FIN["immeuble"] - .1))
        if T["incendie"] + .3 < t < FIN["incendie"]: n = len(self.P.cadres["M_incendie"]); u = (round((t - self.P.debut["M_incendie"]) * IPS)) / (n - 1); pose(x, self.horloge((("15 juin 2015", 54, BLANC), (f"11 h {min(8, int(max(0, u) * 9)):02d}", 48, OR))), vu(T["incendie"] + .3, FIN["incendie"] - .1))
        for a, b, c in self.cartes:
            if a <= t <= b: pose(x, c, vu(a, b))
        for a, b, c in self.chap:
            if a <= t <= b: pose(x, c, vu(a, b, .3))
        if T["immeuble"] + .8 < t < FIN["crue"]: pose(x, self.simu, vu(T["immeuble"] + .8, FIN["crue"], .3))
        if T["sources"] < t < FIN["sources"]: [pose(x, c, vu(T["sources"] + .5 + .15 * i, FIN["sources"] - .05)) for i, c in enumerate(self.bandes)]; pose(x, self.nb, vu(T["sources"] + .4, FIN["sources"] - .05))
        a = T["fin"]
        if t > a - .1: x *= 1 - .46 * lisse(a - .1, a + .6, t); [pose(x, c, lisse(a + .1 + .1 * i, a + .45 + .1 * i, t)) for i, c in enumerate(self.fin)]; pose(x, self.qr, lisse(a + .15, a + .4, t)); [pose(x, c, lisse(a + .5, a + .9, t)) for c in self.bas]; x *= 1 - lisse(D - .3, D - .04, t)
        return np.clip(x, 0, 255).astype(np.uint8)


XV = (1100, 1590); DFIN = F.DUREE["fin"]


def morceau(q):
    n, v, a, b, f = q; I = Film(n, v); e = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", f], stdin=subprocess.PIPE)
    for i in range(a, b): e.stdin.write(I.image(i / IPS).tobytes())
    e.stdin.close(); return e.wait(), sorted(I.P.manque), {n: sorted(int(k) for k in p.casse) for n, p in I.P.p.items() if p and p.casse}


def main():
    neuves, vieilles, son, sortie = sys.argv[1:5]
    if sys.argv[5:]:
        I = Film(neuves, vieilles)
        for a in sys.argv[5:]: Image.fromarray(I.image(float(a))).save(f"{sortie[:-4]}_{float(a):06.2f}.jpg", quality=88)
        print("prises absentes :", sorted(I.P.manque)); return
    Q = 8; K = [round(N * i / Q) for i in range(Q + 1)]; P_ = [f"{sortie[:-4]}_{i}.mp4" for i in range(Q)]
    with get_context("spawn").Pool(2, maxtasksperchild=1) as p: r = p.map(morceau, [(neuves, vieilles, K[i], K[i + 1], P_[i]) for i in range(Q) if not (os.environ.get("REPRENDRE") and os.path.exists(P_[i]))], chunksize=1)      # REPRENDRE=1 : garde les morceaux déjà faits
    assert all(c == 0 and not m for c, m, _ in r), r; print("images cassées remplacées :", {k: v for *_, d in r for k, v in d.items()}); l = sortie[:-4] + "_liste.txt"; open(l, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in P_))
    v = ["-c:v", "libx264", "-preset", "medium", "-b:v", "3950k", "-maxrate", "9000k", "-bufsize", "18000k", "-pix_fmt", "yuv420p", "-passlogfile", sortie + ".passe"]; c = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", l]      # deux passes : 75 Mo au plus
    subprocess.run([*c, "-map", "0:v", *v, "-pass", "1", "-t", str(D), "-f", "null", "-"], check=True)
    subprocess.run([*c, "-i", son, "-i", son.replace(".wav", ".srt"), "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:s", "mov_text", "-disposition:s:0", "0", "-metadata:s:s:0", "language=fra", "-metadata:s:a:0", "language=fra", "-metadata", "title=Nantes, jumeau numérique 3D", *v, "-pass", "2", "-af", "volume=-2.2dB", "-c:a", "aac", "-ar", "48000", "-b:a", "192k", "-movflags", "+faststart", "-t", str(D), sortie], check=True); [os.remove(f) for f in glob.glob(sortie + ".passe*")]; VM.eteint(sortie); [os.remove(f) for f in P_ + [l]]


if __name__ == "__main__": main()
