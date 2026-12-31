"""« Nantes, jumeau numérique 3D », deuxième film de présentation : du platane à la métropole. Le minutage, la voix, les prises. Écrit film_arbre.json, que filmer.mjs tourne.

  .venv/bin/python -I cartes/jumeau/film_arbre.py              écrit film_arbre.json (les prises nouvelles) et data/jumeau/atelier/film2/conducteur.md
  .venv/bin/python -I cartes/jumeau/film_arbre.py minutage     affiche seulement le minutage

L'idée : un seul fil. On part d'un arbre, on recule jusqu'à la ville, puis jusqu'aux 24 communes ; on empile les données, on essaie des « et si », et l'on revient à l'arbre.
Version du 31 décembre 2026, sobre : voix douce, musique de fond, aucun coup de zoom. Un plan dit que les mesures sont gardées dans le temps (les vélos comptés depuis 2020 ; voitures, trains et avions à venir). Trois passages disent ce que les données apprennent : où sont les îlots de chaleur (les zones d'activités), de quoi naît une inondation (marée, crue, pluie, vent), et quand le bouchon vaseux trouble l'eau devant l'usine d'eau potable. Un seul cas simulé : l'immeuble, et l'ombre que l'on calcule avant de le construire.
Les prises du centre-ville (X_ouvre, X_retour…) sont celles de la première version : ne pas les retourner sans raison, ETIRE les allonge au montage.
Moins de texte à l'écran que le premier film (film_pro.py) : une seule ligne par plan (ce que l'on voit, mesuré ou simulé, et sa source).
Même grille que le premier film : 100 temps à la minute, un temps = 0,6 s = 15 images, une mesure = 4 temps. Ici le minutage est fixé à la main, en temps ; la voix doit y tenir, sinon le programme s'arrête.
Les outils de tournage (courbe de caméra, horloge, ligne du laser) et vingt prises viennent du premier film : data/jumeau/atelier/film/prises/. Les prises nouvelles vont dans data/jumeau/atelier/film2/prises/.
"""
import importlib.util, json, os, sys, wave
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(os.path.dirname(ICI)); IPS = 25; TEMPS = .6; MESURE = 4 * TEMPS; BORD = .6
ATELIER = os.path.join(RACINE, "data", "jumeau", "atelier", "film2"); ANCIEN = os.path.join(RACINE, "data", "jumeau", "atelier", "film"); PAGE = os.path.join(RACINE, "app", "site", "jumeau"); VOIX_ = os.path.join(ICI, "film_arbre_voix")


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


FP = module("film_pro"); PHRASES = module("film_arbre_voix"); M, K, X, D_ = "MESURÉ", "CALCULÉ", "SIMULÉ", "DÉCLARÉ"
TEXTE = dict(PHRASES.NEUVES)

# ---------------------------------------------------------------- le déroulé
# Une séquence : (nom, [plans], appuis). Un plan : (nom, temps, prise, image de la prise au début du plan, étiquette). appuis : à quel temps de la séquence tombe la syllabe forte de chaque groupe de mots (None : au plus près de DIT).
# Étiquette : (pastille, ce que l'on voit, source) ; None : rien à dire de plus que l'image.
B = round(BORD * IPS)      # une prise commence 0,6 s avant son plan
VELOS_JOUR = ("chaleur", "2022-07-18", 8.5)      # la journée et l'heure que montrent les colonnes des compteurs : un lundi d'été au ciel dégagé, à l'heure de pointe du matin
VELOS_ETI = "Vélos comptés à chaque compteur, le lundi 18 juillet 2022 de 8 h à 9 h"
VELOS_SUITE = ["Circulation automobile", "Trains", "Avions"]      # ce qui sera gardé à son tour : écrit au futur, rien de cela n'est encore en mémoire
SEQUENCES = [
    ("arbre", [("arbre", 12, "X_ouvre", 0, None)]),      # douze temps : le temps de lire la fiche, et celui d'une voix qui ne se presse pas
    ("copie", [("copie", 8, "X_ouvre", None, (K, "Le château des ducs de Bretagne, redessiné", "IGN, mesures laser ; photos de rue"))]),
    ("titre", [("titre", 4, "X_ouvre", None, None)]),
    ("laser", [("laser", 8, "X_laser", B, (M, "Le relief, les toits, les arbres", "IGN, LiDAR HD, vols de mars et avril 2024"))]),
    ("donnees", [("donnees", 8, "X_laser", None, (D_, "Les rues, les arbres, les lampadaires", "IGN ; Nantes Métropole"))]),
    ("vit", [("tram", 4, "X_tram", B, (K, "Trams, bus et trains, d'après leurs horaires", "Naolib ; SNCF Voyageurs"))]),
    # La mémoire des mesures (demande du 31 décembre 2026) : les vélos comptés depuis 2020, puis ce qui suivra. Les colonnes de la page montrent une heure d'un jour ; le carton du montage, toutes les années.
    ("histoire", [("histoire", 16, "Y_velos", B, (M, VELOS_ETI, "Nantes Métropole, comptages vélo"))]),
    ("interieurs", [("graslin", 4, "E_graslin", B, (K, "Le théâtre Graslin, redessiné", "IGN, mesures laser ; photos de rue")),
                    ("cigale", 2, "E_cigale", B, (X, "La Cigale : intérieur redessiné, simplifié", "le projet, d'après des photos")),
                    ("pommeraye", 2, "E_pommeraye", B, (X, "Le passage Pommeraye : intérieur redessiné", "le projet, d'après des photos"))]),
    ("communes", [("communes", 4, "I_loire", B + 120, (D_, "Les 24 communes de Nantes Métropole", "IGN ; INSEE"))]),
    ("couches", [("carte", 1, "I_loire", None, None),      # la carte des 24 communes reste un temps de plus, dans le silence, avant de replonger
                 ("plonge", 3, "Y_plonge", B, None),
                 ("epoque", 4, "Y_epoque", B, (D_, "L'âge des bâtiments", "CSTB, Base nationale des bâtiments")),
                 ("chauffage", 4, "J_chauffage", B, (D_, "Le chauffage urbain : tuyaux et bâtiments raccordés", "Nantes Métropole, Réseaux de chaleur")),
                 ("ppri", 4, "Y_ppri", B, (D_, "Les zones inondables", "services de l'État (DDTM), plans de prévention"))]),
    ("ilots", [("ilots", 12, "Y_ilots", B, (M, "Température des toits et des sols, le 29 juillet 2026 vers 13 h (pas celle de l'air)", "USGS et NASA, satellite Landsat ; moyennes sur 500 m"))]),
    ("essayer", [("essayer", 8, "L_eau", B, None)]),
    ("risque", [("crue", 16, "X_crue", B, (X, "Une grande crue de la Loire, inspirée de 1910", "le projet, d'après l'IGN, Hub'Eau et Météo-France"))]),
    ("bouchon", [("bouchon", 20, "Y_bouchon", B, (K, "Le risque d'eau trouble dans la Loire, devant l'usine de la Roche", "le projet, d'après Hub'Eau : analyses et débits"))]),
    # Un seul cas d'usage (demande du 31 décembre 2026) : l'immeuble, et ce que l'on calcule avant de le construire. La page calcule son ombre et le soleil qu'il retire ; rien d'autre n'est dit.
    ("simulations", [("immeuble", 12, "Y_immeuble", B, (K, "L'ombre d'un immeuble imaginaire, au fil d'une journée", "le projet, d'après l'IGN"))]),
    ("platane", [("platane", 4, "X_retour", B, None)]),
    ("fin", [("fin", 8, "X_retour", None, None)]),
    ("jouer", [("jouer", 8, "X_retour", None, None)])]
# La voix : à quel temps de sa séquence tombe la syllabe forte de chaque groupe de mots (les groupes sont dans film_arbre_voix/groupes.json). Seuls les silences entre groupes bougent, jamais la voix.
APPUIS_ = {"arbre": [4, 9], "copie": [.75, 2, 4, 6.5], "laser": [6], "donnees": [2, 3.75, 5.25, 7], "vit": [.75, 3.375], "histoire": [3.083, 5.592, 7.075, 8.742, 10.925, 12.675, 13.983, 15.142], "interieurs": [4.5], "communes": [3], "couches": [3.5, 5.5, 9.5, 13.5], "ilots": [.75, 5.5, 7.5, 9.5],
           "essayer": [2, 4], "risque": [3, 5, 7.5, 9.5, 11.5, 13.5], "bouchon": [3.5, 7, 14, 17], "simulations": [3.583, 7.425, 9.842], "platane": [3], "fin": [4], "jouer": [2]}
ETSI = 5      # dans « essayer », « Et si…? » arrive à ce temps
# Les passages d'un plan au suivant (film_pro_effets.py) ; les autres sont des coupes franches, ou la même prise qui continue.
ENTREES = {"tram": ("file", {"sens": "g"}), "histoire": ("file", {"sens": "d"}), "graslin": ("file", {"sens": "g"}), "cigale": ("plonge", {"centre": (.5, .62)}), "communes": ("balaye", {"duree": .8}), "bouchon": ("balaye", {"duree": .8}), "plonge": ("plonge", {}), "epoque": ("trait", {"duree": .4}), "chauffage": ("trait", {"duree": .4}), "ppri": ("trait", {"duree": .4}),
           "ilots": ("plonge", {}), "essayer": ("fondu", {"duree": .6}), "crue": ("plonge", {"force": 1.35})}
# Les sous-titres : une ligne par prise de parole ; les phrases dites en plusieurs fois sont découpées de même.
LIGNES = {"couches": ["Elle rassemble 99 sources de données : l'âge des bâtiments,", "le chauffage urbain,", "les zones inondables."], 
          "risque": ["Une inondation, c'est une rencontre : une grande marée, la Loire en crue,", "de fortes pluies, et le vent, quand il souffle de la mer."],
          "bouchon": ["À l'inverse, quand la Loire est basse, le bouchon vaseux peut remonter jusqu'à Nantes.", "La maquette calcule les jours où l'eau risque d'être trouble, devant l'usine d'eau potable."]}
# Les quatre causes d'une inondation, écrites une à une quand la voix les dit (groupes 2 à 5 de la phrase « risque »). Le scénario montré les additionne : docs/MODELE_INONDATION.md, scénario s3.
CAUSES = ["Grande marée", "Loire en crue", "Fortes pluies", "Vent venu de la mer"]
# Le bouchon vaseux : l'année montrée, et ce que l'on écrit. Règles de la couche (app/site/jumeau/bouchon.js) : dire que cette eau n'est pas celle du robinet ; jamais un pompage arrêté ; mesuré et calculé séparés.
BOUCHON_AN = 2022; BOUCHON_ANALYSES = (26, 9)      # analyses sûres de l'année à la Roche, dont eau trouble (100 mg de matières par litre ou plus)
BOUCHON_NOTE = "Eau de la Loire avant traitement : ce n'est pas l'eau du robinet"
LIGNES["ilots"] = ["L'été, les îlots de chaleur sont d'abord les grandes zones d'activités : leurs toits, leurs parkings."]
CHIFFRES = FP.CHIFFRES + (("vingt-six mètres", "26 mètres"), ("mille neuf cent soixante-cinq", "1965"), ("quatre-vingt-dix-neuf", "99"), ("deux mille vingt", "2020"))
SOBRES = ()      # ni effet d'image, ni cymbale, ni bruitage
LEGENDES = {"epoque": [("#a63c1c", "Avant 1915"), ("#f0a050", "1915 à 1999"), ("#cfe0ee", "Depuis 2000")], "ppri": [(("#e8322f", "#4f9bf0", "#f6c445"), "Là où l'eau peut venir")], "ilots": [("#8a3f17", "Plus chaud"), ("#cfe3f5", "Plus frais")]}
# Les zones les plus chaudes de la mesure du satellite, le 29 juillet 2026 : (nom, commune, x, z dans la maquette, °C en moyenne sur 500 m, côté de l'étiquette).
# Ce sont les sommets de la carte lissée sur 500 m, les mêmes sur les six dates étudiées ; noms relus sur la photo aérienne et les lieux-dits de l'IGN. verifie() recalcule chaque valeur et retrouve chaque commune dans les contours de la page.
ILOTS = [("Aéroport et usine Airbus", "Bouguenais", -2150, 4700, 53, "g"), ("Zone industrielle", "Carquefou", 5250, -6300, 51, "d"), ("La Haluchère", "Nantes", 4150, -4600, 50, "g"), ("Zone commerciale Océane", "Rezé", 1350, 5000, 49, "d"),
         ("Pôle Sud", "Basse-Goulaine", 7450, 2500, 49, "d"), ("Bas-Chantenay et Cheviré", "Nantes", -2450, 800, 49, "g"), ("Route de Vannes", "Orvault", -3350, -5200, 49, "g")]
ILOTS_A = 2      # la première étiquette arrive à ce temps du plan, puis une par temps
SIMULATION = "Simulation, pas une alerte officielle"

DEBUT, DUREE, FIN, SEQ, PLAN, VOIX = {}, {}, {}, {}, {}, {}; _t = 0
for _n, _P in SEQUENCES:
    _a = _t; _k = {}
    for _q, _d, _p, _i, _e in _P:
        _i = _k.get(_p, 0) if _i is None else _i; _k[_p] = _i + _d * 15      # None : la prise continue, sans coupe
        DEBUT[_q], DUREE[_q], FIN[_q] = round(_t * TEMPS, 2), round(_d * TEMPS, 2), round((_t + _d) * TEMPS, 2); PLAN[_q] = {"nom": _q, "seq": _n, "prise": _p, "image": _i, "eti": _e, "temps": _d}; _t += _d
    SEQ[_n] = (round(_a * TEMPS, 2), round(_t * TEMPS, 2))
for _a, _b in (("arbre", "copie"), ("copie", "titre"), ("laser", "donnees"), ("communes", "carte"), ("platane", "fin"), ("fin", "jouer")): PLAN[_b]["image"] = PLAN[_a]["image"] + PLAN[_a]["temps"] * 15      # la même prise d'une séquence à la suivante
D = round(_t * TEMPS, 2); T = DEBUT; assert _t % 4 == 0 and all(round(SEQ[n][0] / TEMPS) % 4 == 0 for n in ("titre", "laser", "donnees", "vit", "histoire", "interieurs", "communes", "couches", "ilots", "essayer", "risque", "bouchon", "simulations", "platane", "fin", "jouer"))
_g = os.path.join(VOIX_, "groupes.json"); GROUPES = json.load(open(_g)) if os.path.exists(_g) else {}
for _n, _G in GROUPES.items():      # deux groupes de mots séparés de moins de 0,19 s n'en font qu'un : on ne glisse pas un silence dans un souffle
    _R = [list(_G[0])]
    for _a, _b, _f in _G[1:]:
        if _a - _R[-1][1] < .19: _R[-1][1:] = [_b, _f]
        else: _R.append([_a, _b, _f])
    GROUPES[_n] = _R
APPUIS = {n: [round(SEQ[n][0] + a * TEMPS, 3) for a in l] for n, l in APPUIS_.items()}
PAROLE = {n: [(round(APPUIS[n][i] + g[0] - g[2], 3), round(APPUIS[n][i] + g[1] - g[2], 3)) for i, g in enumerate(G)] for n, G in GROUPES.items()}      # quand la voix parle vraiment : (début, fin) de chaque groupe
VOIX = {n: P[0][0] for n, P in PAROLE.items()}
SUITE_T = [p[0] for p in PAROLE.get("histoire", [(0, 0)] * 8)[4:8]]      # « Bientôt », « les voitures », « les trains », « et les avions » : quand le carton écrit « À venir », puis chaque mot


def ecrit(t):
    for a, b in sorted(CHIFFRES, key=lambda c: -len(c[0])): t = t.replace(a, b)
    return t


def textes(): return {"phrases": [{"nom": n, "texte": TEXTE[n], "sous_titre": ecrit(TEXTE[n])} for n in VOIX]}


def prises_de_parole():
    """[(début, fin, phrase, texte du sous-titre)] : les groupes de mots séparés de moins de 0,7 s forment une seule prise de parole."""
    R = []
    for n, P in PAROLE.items():
        S = [[*P[0]]]
        for a, b in P[1:]:
            if a - S[-1][1] < .7: S[-1][1] = b
            else: S.append([a, b])
        L = LIGNES.get(n, [ecrit(TEXTE[n])]); assert len(L) == len(S), (n, S); R += [(a, b, n, x) for (a, b), x in zip(S, L)]
    return sorted(R)


for _n, _P in PAROLE.items(): assert len(_P) == len(APPUIS[_n]) and all(b[0] >= a[1] + .12 for a, b in zip(_P, _P[1:])) and _P[-1][1] <= SEQ[_n][1] + .05 and _P[0][0] >= SEQ[_n][0] - .12, ("la voix ne tient pas dans", _n, _P, SEQ[_n])
ANCIENNES = {p["prise"] for p in PLAN.values() if p["prise"][0] not in "XY"}


def commune_de(x, z):
    """Le nom de la commune où tombe un point de la maquette, d'après les contours que la page dessine."""
    J = json.load(open(os.path.join(PAGE, "couches", "communes.json"))); n = [0] * len(J["communes"])
    for a, b, q in J["arcs"]:
        p = []; u = v = 0
        for i in range(0, len(q), 3): u += q[i]; v += q[i + 1]; p.append((u, -v))
        k = sum((z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1) for (x1, z1), (x2, z2) in zip(p, p[1:]))
        for i in (a, b):
            if 0 <= i < len(n): n[i] += k
    return [c["nom"] for c, k in zip(J["communes"], n) if k % 2]


def velos_mois():
    """L'historique des vélos comptés, une valeur par mois depuis janvier 2020 : film_arbre_velos.json, écrit par film_arbre_velos.py d'après le portail ouvert de Nantes Métropole."""
    return json.load(open(os.path.join(ICI, "film_arbre_velos.json")))


def bouchon_annee(an=None):
    """Le risque d'eau trouble à la Roche pendant l'année montrée : ([classe de chaque jour : 0 faible, 1 moyen, 2 fort, None quand la Loire est trop haute pour le calcul], [(jour, eau trouble ou non) pour chaque analyse sûre])."""
    import datetime
    an = an or BOUCHON_AN; J = json.load(open(os.path.join(PAGE, "simulation", "bouchon.json"))); d0 = datetime.date.fromisoformat(J["de"]); a, b = (datetime.date(an, 1, 1) - d0).days, (datetime.date(an + 1, 1, 1) - d0).days; P = J["probabilite"]; B_ = [c["de"] for c in J["classes"]]; assert [c["nom"] for c in J["classes"]] == ["faible", "moyen", "fort"]
    C = [None if P[2 * i:2 * i + 2] == ".." else sum(int(P[2 * i:2 * i + 2], 36) / 100 >= v for v in B_) - 1 for i in range(a, b)]
    return C, [(x[0] - a, x[3] >= 100) for x in J["analyses"]["roche"] if a <= x[0] < b and x[3] is not None and not (len(x) > 5 and x[5])]


def verifie():
    """Chaque chiffre dit ou écrit, relu dans les fichiers que la page affiche. Le programme s'arrête si l'un a changé."""
    import gzip, re, struct
    FP.verifie()      # 126 lieux, 5 mètres en 4 heures, 99 sources, les dates du laser : les mêmes contrôles que le premier film
    b = gzip.decompress(open(os.path.join(PAGE, "couches", "arbres.bin"), "rb").read()); n = struct.unpack("<2I", b[:8])[1]; import numpy as np
    x = np.frombuffer(b, "<i2", n, 8) / 4; z = -np.frombuffer(b, "<i2", n, 8 + 2 * n) / 4; e = np.frombuffer(b, "<u2", n, 8 + 4 * n); an = np.frombuffer(b, "<u2", n, 8 + 6 * n); i = int(np.argmin((x - ARBRE[0]) ** 2 + (z - ARBRE[2]) ** 2)); E_ = json.load(open(os.path.join(PAGE, "couches", "especes.json")))
    assert (x[i] - ARBRE[0]) ** 2 + (z[i] - ARBRE[2]) ** 2 < 16 and an[i] == 1965 and E_[e[i]][0].startswith("Platanus acerifolia"), ("le platane de l'ouverture", x[i], z[i], an[i]); assert round(ARBRE[3]) == 26
    assert FP.ancien["11_crue"]["si"] == "crue.1910.20"; assert _im["si"].startswith("immeuble.")
    V = velos_mois(); Jo = json.load(open(os.path.join(PAGE, "simulation", "journees.json"))); j = next(q for q in Jo["journees"] if q["cle"] == VELOS_JOUR[0])      # la mémoire des mesures : la série du carton, et la journée que montrent les colonnes
    assert V["de"] == [2020, 1] and len(V["par_jour"]) % 12 == 0 and len(V["par_jour"]) >= 84 and len(V["compteurs"]) == 20 and min(V["par_jour"]) > 0, "l'historique des vélos"; assert any(V["source"].rstrip("/") == u.rstrip("/") for u, _ in Jo["preuves"]["sources"]), "la page ne cite plus cette source"
    assert j["date"] == VELOS_JOUR[1] and j["jourDit"] == "lundi 18 juillet 2022" and VELOS_JOUR[2] == 8.5 and "18 juillet 2022 de 8 h à 9 h" in VELOS_ETI, "la journée des colonnes"
    from PIL import Image
    J = json.load(open(os.path.join(PAGE, "simulation", "chaleur.json")))["apres_midi"]; d = next(q for q in J["dates"] if q["date"] == "2026-07-29"); assert d["satellite"] == "Landsat 9" and d["heure"] == "12 h 53" and J["pas_m"] == 100; x0, z0 = J["cadre_maquette"][:2]
    a = np.asarray(Image.open(os.path.join(PAGE, "couches", d["images"]["mesure"]))).astype(float); t = (a[..., 0] + 256 * a[..., 1]) / 10; t[t == 0] = np.nan
    def moyenne(x, z): i, j = int((x - x0) // 100), int((z - z0) // 100); return float(np.nanmean(t[j - 2:j + 3, i - 2:i + 3]))      # 500 m de côté
    C, A_ = bouchon_annee(); assert BOUCHON_AN == 2022 and len(C) == 365 and C.count(2) == 106 and (len(A_), sum(q for _, q in A_)) == BOUCHON_ANALYSES, ("le bouchon vaseux", C.count(2), len(A_), sum(q for _, q in A_))
    for n, c, x, z, v, _ in ILOTS: assert commune_de(x, z) == [c], ("la commune de", n, commune_de(x, z)); assert round(moyenne(x, z)) == v and moyenne(x, z) > np.nanpercentile(t, 97), ("la zone chaude", n, moyenne(x, z))


# ---------------------------------------------------------------- les prises nouvelles
ARBRE = (1309.57, 8.14, -1025.45, 26.43)      # le platane de la douve du château : x, sol, z, hauteur mesurée au laser. Inventaire de Nantes Métropole : Platanus acerifolia, planté en 1965
CIME = (ARBRE[0], round(ARBRE[1] + .62 * ARBRE[3], 2), ARBRE[2])      # là où la page cherche l'arbre sous le clic
VISE = (1313.93, -1034.45)      # la caméra vise 10 m à côté : l'arbre est à gauche, la fiche de la page à droite
CLIC, FICHE_FIN = 1 * TEMPS, 11.9 * TEMPS      # dans la prise, la fiche se ferme à 7,9 temps : ETIRE la garde jusqu'ici


def voie(b0, *pts): return [(round((b0 + b) * TEMPS, 3), *q, 1) for b, *q in pts]      # une trajectoire ; b0 et b en temps


def prise(nom, traj, a, b, tot=BORD, tard=BORD, **q):
    """Une prise dont la caméra suit traj, de a à b (secondes du film), bords compris. Dans « chaque », t est la seconde du film."""
    a = max(0, round((a - tot) * IPS) / IPS); b = min(D, b + tard); n = round((b - a) * IPS); Q = [FP.suit(traj, a + i / IPS) for i in range(n)]
    if "heures" in q: q["heures"] = [round(q["heures"](a + i / IPS), 4) for i in range(n)]; q["h"] = q["heures"][0]
    q["chaque"] = f"const t = {round(a, 3)} + u * {(n - 1) / IPS}; " + q.pop("menage", FP.SANS) + " " + q.get("chaque", ""); return {"nom": nom, "debut": round(a, 3), "s": n / IPS, "de": Q[0], "cadres": Q, "modes": FP.NUES, **q}


_o, _l, _r = 0, SEQ["laser"][0] / TEMPS, SEQ["platane"][0] / TEMPS
# L'ouverture : une seule trajectoire, de l'arbre au château, puis au-dessus de la ville, jusqu'au cours des 50-Otages. Le clic n'atteint le platane que vu de l'est (lacet de -1,2 à -1,05, entre 60 et 105 m) : ailleurs un voisin le cache.
OUVRE = voie(_o, (0, *VISE, 88, -1.15, .322), (8, *VISE, 93, -1.09, .318), (11, 1316, -1050, 130, -.80, .34), (14, 1320, -1082, 200, -.25, .36), (16, 1322, -1095, 240, 0, .36), (20, 1322, -1100, 290, .12, .36), (24, 1285, -1080, 520, .20, .42), (27.6, 1262, -1066, 540, .25, .42), (31.4, 930, -885, 230, .68, .33), (35.6, 866, -852, 105, .96, .22), (37, 866, -852, 100, .98, .22))
# Les prises du centre-ville ne sont pas retournées pour la version à la voix douce (le 31 décembre 2026, les places du centre étaient en cours de dessin dans la page) : le montage les étire là où la caméra ne bouge presque pas.
# ETIRE : prise -> [(image voulue, image de la prise)], d'un point au suivant en ligne droite ; après le dernier point, le décalage reste le même.
ETIRE = {"X_ouvre": [(0, 0), (30, 30), (170, 110), (180, 120)],      # la fiche du platane reste quatre temps de plus à l'écran
         "X_retour": [(0, 0), (141, 141), (315, 255)]}      # le château, sous le titre de fin, dérive plus lentement
POSE = FP.suit(OUVRE, CLIC)
W = FP.W; CSS = "#fiche{zoom:1.9;transition:none!important} #fiche .autour,#fiche button.lire{display:none!important} #barre,#zoom,#boussole,#btGalerie,#btRadio,#btNouvelles,#titre,#couches,#actives,#aide,#cle,#recherche{display:none!important}"
_clic = f"window.__clic = () => {{ const cam = window.S.etat.cam; cam.updateMatrixWorld(); const v = new cam.position.constructor({CIME[0]}, {CIME[1]}, {CIME[2]}).project(cam), px = (v.x + 1) / 2 * innerWidth, py = (1 - v.y) / 2 * innerHeight, cv = document.querySelector('canvas'); for (const t of ['pointerdown', 'pointerup']) cv.dispatchEvent(new PointerEvent(t, {{bubbles: true, pointerId: 1, button: 0, clientX: px, clientY: py}})); return [Math.round(px), Math.round(py)]; }};"
# Avant de tourner : on clique une première fois et l'on vérifie que la fiche est bien celle du platane ; sinon la prise s'arrête.
ESSAI = W + _clic + f" window.S.force(20, {json.dumps(POSE)}); await w(2500); window.__clic(); await w(4000); const dit = document.getElementById('fiche').innerText; if (!/Platane/.test(dit) || !/26\\s*m/.test(dit) || !/1965/.test(dit)) throw new Error('la fiche n\\'est pas celle du platane : ' + dit.slice(0, 120)); document.querySelector('#fiche button')?.click(); document.getElementById('fiche').hidden = true; window.__fait = 0; window.__ferme = 0; await w(500);"
SOIR = FP.HORLOGE.replace("10, 0, 0, 0", "20, 0, 0, 0")
# Le laser passe en une ligne claire, d'un bord à l'autre, puis repart dans l'autre sens : la ville en points, puis la ville de nuit.
LIGNE = "{ const s = (a, b) => { const v = Math.min(1, Math.max(0, (t - a) / (b - a))); return v * v * (3 - 2 * v); }, retour = t >= %(r)s - .2, k = retour ? s(%(r)s, %(r)s + .55) : s(%(a)s, %(a)s + .55), o = k * 108 - 4, c = document.getElementById('nuage'); c.style.webkitMaskImage = retour ? `linear-gradient(to left, transparent ${o - 1.5}%%, #000 ${o}%%)` : `linear-gradient(to right, #000 ${o - 1.5}%%, transparent ${o}%%)`; let l = document.getElementById('laser'); if (!l) { l = document.createElement('i'); l.id = 'laser'; l.style.cssText = 'position:fixed;top:0;bottom:0;width:4px;margin-left:-2px;z-index:95;pointer-events:none;background:#eafcff;box-shadow:0 0 46px 12px rgba(120,225,255,.6),0 0 8px 2px #fff'; document.body.append(l); } l.style.display = k > 0 && k < 1 ? '' : 'none'; l.style.left = (retour ? 100 - o : o) + '%%'; }"
_d = SEQ["donnees"][0]; NUIT = lambda t: 20. + 2.2 * FP.pas(_d - .1, _d + 2.2, t)
TRAM = voie(SEQ["vit"][0] / TEMPS, (-1, 872, -864, 96, .76, .23), (5, 873, -867, 62, 1.0, .19))
_c = SEQ["couches"][0] / TEMPS
SURVOL = voie(_c, (0, 1000, -250, 14000, -.10, .95), (2.0, 1000, -260, 2900, -.22, .62), (3.6, 1000, -330, 2350, -.16, .56), (5.0, 980, -420, 1950, .02, .50), (7.6, 960, -460, 1850, .07, .49), (9.0, 1250, -260, 1750, .26, .50), (11.6, 1290, -240, 1800, .30, .51), (13.0, 560, 420, 3150, .06, .58), (16.8, 520, 480, 3350, .12, .57))
CRUE = voie(DEBUT["crue"] / TEMPS, (-.8, 1350, -330, 1250, -.24, .40), (1.0, 1290, -290, 1500, -.15, .43), (16.8, 1080, -240, 2150, -.01, .50))
RETOUR = voie(_r, (-1, *VISE, 93, -1.09, .318), (3.6, *VISE, 88, -1.15, .322), (6, 1318, -1045, 128, -.78, .36), (8.4, 1366, -950, 256, .08, .47), (12, 1368, -950, 236, .05, .45), (16.8, 1368, -950, 226, .04, .445))      # la fin du premier film : le château se pose entre le titre et le code QR
# Le bouchon vaseux : la Loire devant l'usine de la Roche (x 3720, z -930), vue vers l'aval et la ville.
ROCHE = voie(SEQ["bouchon"][0] / TEMPS, (-.8, 3350, -900, 1500, -1.25, .40), (20.8, 3150, -880, 1750, -1.32, .43))
# Les zones chaudes : presque à la verticale, toute la mesure du satellite dans l'image (14 km sur 18), en remontant un peu.
CHAUD = voie(SEQ["ilots"][0] / TEMPS, (-.8, 1300, 400, 16600, 0, 1.22), (12.8, 1300, 250, 17800, .03, 1.24))      # la fin du premier film : le château se pose entre le titre et le code QR
_cr = FP.ancien["11_crue"]
# Les compteurs de vélos : vus du sud, assez bas pour que les colonnes se dressent ; tous les compteurs importants tombent dans la moitié haute de l'image, le carton des années prend le bas.
VELOS = voie(SEQ["histoire"][0] / TEMPS, (-.8, 1500, 1000, 1500, -.32, .30), (16.8, 1500, 1000, 1600, -.22, .31))
_im = FP.ancien["16_immeuble"]
# L'immeuble imaginaire de l'île de Nantes : la caméra tourne autour pendant que la journée passe, de 10 h 30 à 17 h ; son ombre tourne avec le soleil.
IMM = voie(DEBUT["immeuble"] / TEMPS, (-.8, 400, 262, 420, 1.85, .46), (1.0, 400, 258, 275, 2.32, .39), (5, 402, 250, 225, 2.75, .35), (12.8, 404, 244, 205, 3.02, .33))
_vj = "const q = document.querySelector('#jo-heure'); q.step = .02; [...document.querySelectorAll('#etsi .coches input')][1].click();"      # les vélos seuls : la case des voitures garées est décochée

PLANS = [
    prise("X_ouvre", OUVRE, 0, FIN["titre"], h=20., interface=True, css=CSS, avant=SOIR + " " + ESSAI,
          chaque=f"if (!window.__fait && t >= {CLIC - .02:.3f}) {{ window.__fait = 1; console.error('PIXEL ' + window.__clic().join(' ')); }} if (!window.__ferme && t >= {FICHE_FIN - .02:.3f}) {{ window.__ferme = 1; document.querySelector('#fiche button')?.click(); document.getElementById('fiche').hidden = true; }}"),
    prise("X_laser", OUVRE, T["laser"], FIN["donnees"], heures=NUIT, nuage={**FP.FONDU, "fond": [.8, .8], "point": 1.5}, chaque=LIGNE % {"a": T["laser"], "r": round(_d - .1, 3)}, avant=SOIR),
    prise("X_tram", TRAM, T["tram"], FIN["tram"], h=17.502, vite=1.6),
    prise("Y_velos", VELOS, T["histoire"], FIN["histoire"], si=f"journees.{VELOS_JOUR[0]}.{round(VELOS_JOUR[2] * 4)}", avant=_vj, menage="", chaque=f"window.curseur('#jo-heure', {VELOS_JOUR[2]}); " + FP.NU, css="#alertes,#alertesRappel,#alertesDit{display:none!important}"),
    prise("Y_plonge", SURVOL, T["plonge"], FIN["plonge"], h=10.6),
    prise("Y_epoque", SURVOL, T["epoque"], FIN["epoque"], couche="epoque", h=10.6),
    prise("Y_ppri", SURVOL, T["ppri"], FIN["ppri"], couche="ppri", h=10.6),
    prise("Y_ilots", CHAUD, T["ilots"], FIN["ilots"], couche="ilots-apres-20260729-mesure", h=14, **FP.CARTES),
    prise("Y_bouchon", ROCHE, T["bouchon"], FIN["bouchon"], couche="bouchon-20221011-roche", h=14, **FP.CARTES),
    prise("X_crue", CRUE, T["crue"], FIN["crue"], si=_cr["si"], h=10.5, avant=FP.EAU_SEULE, chaque=f"window.curseur('#etsi input[type=range]', Math.round(46 + 27 * {FP.rampe(T['crue'] + .1, FIN['crue'] - 1.5)}));"),
    prise("Y_immeuble", IMM, T["immeuble"], FIN["immeuble"], **{k: _im[k] for k in ("si", "attend", "souffle")}, heures=lambda t: 10.5 + 6.5 * min(1, max(0, (t - T["immeuble"] + .2) / 6.6)), chaque=_im["chaque"].replace("u / .5", FP.rampe(T["immeuble"] - .3, T["immeuble"] + .9)), css="#alertes,#alertesRappel,#alertesDit{display:none!important}"),
    prise("X_retour", RETOUR, T["platane"], D, heures=lambda t: 7.3 + 1.0 * min(1, max(0, (t - T["platane"]) / 8.)) ** .9, avant=FP.HORLOGE.replace("10, 0, 0, 0", "7, 20, 0, 0"))]


def conducteur():
    s_ = lambda v: f"{v:.2f}".replace(".", ","); L = ["# Conducteur du film « Nantes, jumeau numérique 3D », deuxième version : du platane à la métropole\n", "Écrit par `cartes/jumeau/film_arbre.py` : ne pas le corriger à la main, relancer le programme.\n",
         f"- **Durée : {s_(D)} s**, soit {round(D / TEMPS)} temps, {round(D / MESURE)} mesures, {len(PLAN)} plans, {len(VOIX)} phrases.", f"- **Prises nouvelles :** {len(PLANS)}, soit {sum(round(p['s'] * IPS) for p in PLANS)} images. Reprises du premier film : {', '.join(sorted(ANCIENNES))}.\n",
         "| n° | début | temps | plan | phrase | prise | étiquette |", "|---|---|---|---|---|---|---|"]; vu = set()
    for i, (n, p) in enumerate(PLAN.items(), 1):
        q = p["seq"]; f = "" if q in vu or q not in VOIX else f"« {TEXTE[q]} » ({s_(VOIX[q])} s)"; vu.add(q); e = p["eti"]; L.append(f"| {i} | {s_(T[n])} | {p['temps']} | {n} | {f or '—'} | `{p['prise']}`, image {p['image']} | {f'**{e[1]}**. {e[0]}. {e[2]}' if e else '—'} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    for n, d in DUREE.items(): print(f"{DEBUT[n]:7.2f}  m{round(DEBUT[n] / MESURE, 2):5.2f}  {d / TEMPS:3.0f} t  {n:10s} {PLAN[n]['prise']} {PLAN[n]['image']}")
    for n, P_ in PAROLE.items(): print(f"  voix {n:12s} séquence de {SEQ[n][0]:6.2f} à {SEQ[n][1]:6.2f} :", "  ".join(f"{a:.2f}-{b:.2f}" for a, b in P_))
    print("durée", D, "s ;", len(PLAN), "plans ;", sum(round(p["s"] * IPS) for p in PLANS), "images à tourner")
    if "minutage" not in sys.argv: verifie(); json.dump(PLANS, open(os.path.join(ICI, "film_arbre.json"), "w"), ensure_ascii=False, separators=(",", ":")); os.makedirs(ATELIER, exist_ok=True); open(os.path.join(ATELIER, "conducteur.md"), "w", encoding="utf8").write(conducteur())
