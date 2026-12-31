"""« Nantes, jumeau numérique 3D », le film de présentation : la voix, le minutage, les prises, les effets et les étiquettes. Écrit film_pro.json, que filmer.mjs tourne.

  .venv/bin/python -I cartes/jumeau/film_pro.py              écrit film_pro.json (les prises), film_pro_voix/texte.json (ce que lit la voix) et data/jumeau/atelier/film/conducteur.md (une ligne par plan)
  .venv/bin/python -I cartes/jumeau/film_pro.py minutage     affiche seulement le minutage

Le film se compte en temps de la musique : 100 à la minute, un temps = 0,6 s = 15 images, une mesure = 4 temps = 2,4 s. Une coupe tombe toujours sur un temps ; une séquence marquée « mesure » commence sur un premier temps.
Une SÉQUENCE porte une phrase et un ou plusieurs PLANS. Sa durée se déduit de la voix (film_pro_voix/<séquence>.wav) : trop courte, elle s'allonge temps par temps, et tout ce qui suit se décale, image, son et texte ensemble.
Tant qu'une phrase n'est pas enregistrée, on prend celle de l'extrait A si elle y est, sinon une estimation. Si film_pro_voix/lu.json existe (copie de texte.json faite à l'enregistrement), une phrase changée depuis compte comme non enregistrée.
Les prises suivent la courbe de caméra de film_court.py ; deux prises voisines d'une même trajectoire se superposent. Une prise par lancement (--plan=). Tous les effets de montage viennent de film_pro_effets.py.
"""
import importlib.util, json, math, os, re, sys, wave
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(os.path.dirname(ICI)); IPS = 25; TEMPS = .6; MESURE = 4 * TEMPS
ATELIER = os.path.join(RACINE, "data", "jumeau", "atelier", "film"); PAGE = os.path.join(RACINE, "app", "site", "jumeau"); VOIX_ = os.path.join(ICI, "film_pro_voix")


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


VIV = module("film_vivre"); HORLOGE, CACHES = VIV.HORLOGE, VIV.CACHES; NUES = {"avion": False, "chaleur": False}
CHAPITRES = ["La ville en trois dimensions", "La ville au quotidien", "Lire la ville", "Bien vivre à Nantes", "Et si… ?", "D'où viennent les informations"]


def P(nom, temps, prise, camera, entree="coupe", accents=(), eti=None, **q):
    """Un plan. temps : sa durée, en temps. entree : (effet, réglages) posé sur la coupe d'entrée. accents : [(temps depuis le début du plan, effet, réglages)…].
    eti : (nom du cas, source, pastille, ce que dit la pastille, identifiants dans couches/dates.json). Aussi : lieu (nom posé en bas à droite), legende, note, faits [(temps, texte, taille)…], court=True (étiquette sur deux lignes, pour un plan de deux temps)."""
    return {"nom": nom, "temps": temps, "prise": prise, "camera": camera, "entree": entree if isinstance(entree, tuple) else (entree, {}), "accents": list(accents), "eti": eti, **q}


def S(nom, chapitre, voix, avant, apres, plans, mesure=False, **q): return {"nom": nom, "chapitre": chapitre, "voix": voix, "avant": avant, "apres": apres, "plans": plans, "mesure": mesure, **q}


M, K, X, D_ = "MESURÉ", "CALCULÉ", "SIMULÉ", "DÉCLARÉ"
# appuis : à quel temps de la séquence tombe la syllabe forte de chaque groupe de mots ; seuls les silences entre groupes bougent, jamais la voix (voir GROUPES et PLACES dans son/mixage.py).
SEQUENCES = [
    S("ouverture", 0, "Voici Nantes. En trois dimensions, et en direct.", 2.56, .2, [
        P("chateau", 6, "A_chateau", "tour rapide au ras des douves, qui ralentit et se pose face au rempart", "ouverture", [(1, "titre", {}), (3, "platine", {"duree": .6})], ("Le château des ducs de Bretagne", "le projet, d'après l'IGN et des photos de rue", K, "redessiné sur des mesures laser", ["lidar_hd"]), court=True, titre=True),
        P("relief", 2, "A_chateau", "même trajectoire, qui prend de la hauteur", ("laser", {"dans_la_prise": True}), [], ("La même vue, au laser", "IGN, LiDAR HD", M, "point par point", ["lidar_hd"]), court=True),
        P("direct", 4, "B_direct", "même trajectoire, sous le ciel du jour ; les bulles de la page apparaissent", ("coupe", {}), [(0, "zoom_frappe", {"force": .05})], ("Le temps et la Loire, aujourd'hui", "Open-Meteo ; Hub'Eau, réseau Vigicrues", K, "prévisions du jour ; la Loire, elle, est mesurée", ["open_meteo", "hubeau_loire"]))], True, appuis=[5, 6.5, 9]),
    S("points", 0, "Des avions ont mesuré la ville au laser.", .15, .1, [
        P("points", 4, "C_points", "on s'élève et l'on recule au-dessus du nuage de points", ("plonge", {}), [], ("Le relief, les toits et les arbres", "IGN, LiDAR HD, vols de mars et avril 2024", M, "au laser, depuis un avion", ["lidar_hd"]))], True),
    S("rue", 0, "Rues et arbres viennent de données publiques.", .15, .1, [
        P("rue", 4, "C_points", "on plonge vers le cours des 50-Otages pendant que la nuit tombe et que les lampadaires s'allument", ("laser", {"dans_la_prise": True, "retour": True}), [], ("Les rues, les arbres, les lampadaires", "IGN ; Nantes Métropole", D_, "inscrit dans un registre public", ["bdtopo_routes_rails", "arbres_nm", "luminaires_nm"]))]),
    S("fiche", 0, "Un clic, et cet arbre dit quand on l'a planté.", .1, .3, [
        P("fiche", 5, "D_fiche", "arrivée vive, immobile au moment du clic (temps 2), puis très lente avancée", ("file", {"sens": "g"}), [(2, "clic", {"x": 960, "y": 650})], ("Lire la fiche d'un lieu ou d'un arbre", "Nantes Métropole ; IGN ; INSEE", D_, "la hauteur, elle, est mesurée au laser", ["arbres_nm", "lidar_hd", "insee_bpe"]), souris=True, legende=[("#f2a600", "École"), ("#ec4647", "Santé"), ("#257de0", "Service public"), ("#6a4ce2", "Sport, culture"), ("#00b894", "Lieu frais")])], True),
    S("interieurs", 0, "On entre aussi dans cent vingt-six lieux.", 2.1, .3, [
        P("graslin", 4, "E_graslin", "face aux colonnes du théâtre, on descend et l'on s'approche", ("file", {"sens": "g"}), [], ("Le théâtre Graslin", "le projet, d'après l'IGN et des photos de rue", K, "redessiné sur des mesures laser", ["lidar_hd"]), court=True),
        P("cigale", 2, "E_cigale", "deux mètres à pied dans la salle ; la phrase dit « entre » à cet instant", ("plonge", {"centre": (.5, .62)}), [], ("La Cigale, un restaurant", "le projet, d'après des photos", X, "intérieur redessiné, simplifié", []), court=True),
        P("pommeraye", 2, "E_pommeraye", "quatre mètres à pied sous la verrière", "coupe", [(0, "zoom_frappe", {"force": .06})], ("Le passage Pommeraye", "le projet, d'après des photos", X, "intérieur redessiné, simplifié", []), court=True)]),
    # La Loire, le tram : une vue de jour, comme l'ouverture ; « la ville, à l'heure qu'il est » tombe sur la fiche en direct et sa date. La tour LU vient après la phrase : ses voitures sont celles d'un jour ordinaire.
    S("quotidien", 1, "La Loire, les trams, l'air qu'on respire : la ville, à l'heure qu'il est.", -.27, .1, [
        P("loire", 2, "F_loire", "glissement rapide au-dessus du fleuve, le long de la pointe de l'île", "coupe", [(0, "zoom_frappe", {"force": .06})], ("La hauteur de la Loire", "Hub'Eau, réseau Vigicrues", M, "toutes les 10 minutes", ["hubeau_loire"]), court=True),
        P("trams", 2, "F_tram", "face au tram qui arrive, en arc de cercle", ("file", {"sens": "d"}), [], ("Les trams, les bus, les trains", "Naolib ; SNCF Voyageurs", K, "d'après les horaires", ["gtfs_naolib", "gtfs_sncf"]), court=True),
        P("air_du_jour", 5, "F_air", "au-dessus des toits, sous le ciel du jour ; la fiche « En direct » en grand", "coupe", [], ("La météo et l'air, aujourd'hui", "Open-Meteo ; Air Pays de la Loire", K, "prévisions du jour", ["open_meteo", "air_apl"]), faits=[(.4, "@jour", 50)])], appuis=[0, 2, 4, 7, 8]),
    S("alertes", 1, "Alertes officielles comprises.", .3, .1, [
        P("alertes", 4, "G_alertes", "la fiche « Alertes officielles », entière, dans son état réel du jour ; puis on avance vers son total et ses premières lignes", "coupe", [(0, "zoom_frappe", {"force": .04})], ("Les alertes officielles du jour", "Météo-France ; Vigicrues ; Air Pays de la Loire ; VigiEau", D_, "recopiées telles quelles, avec leur source", ["vigilance_meteo", "vigilance_crues", "air_episodes", "vigieau"]), faits=[(.4, "@jour", 50)])]),
    S("voitures", 1, "", 0, 0, [
        P("tour_lu", 4, "F_lu", "arc de cercle autour de la tour LU, en descendant et en s'approchant", ("file", {"sens": "g"}), [], ("Les voitures", "le projet", X, "un jour ordinaire", []), lieu="La tour LU")]),
    S("journee", 1, "On peut revoir un jour passé, comme le premier confinement.", .15, .2, [
        P("journee", 6, "H_journee", "avancée rapide au-dessus du centre ; les heures défilent de 8 h à 17 h 30", ("platine", {"duree": .6}), [], ("Revoir une journée passée", "Nantes Métropole, Comptages de vélos", M, "par des compteurs dans la rue", ["velo_comptages"]), legende=[("#2fd0b0", "Plein : ce jour-là"), ("verre", "Transparent : un mardi ordinaire")], faits=[(1, "63 % de vélos en moins sur la journée", 60), (1, "le 17 mars 2020, par rapport à un mardi ordinaire", 38)], heure=True)]),
    S("maree", 1, "La marée fait monter la Loire : cinq mètres, en quatre heures.", .2, .3, [
        P("maree", 8, "I_loire", "au ras de l'eau, face au quai de Trentemoult, de jour ; presque immobile : c'est l'eau qui bouge", ("balaye", {"champ": "champ_ciel", "duree": .8}), [], ("Voir l'eau monter avec la marée", "Hub'Eau, réseau Vigicrues, pont Anne-de-Bretagne", M, "le 26 décembre 2026 ; ciel et berges imaginés", ["hubeau_loire"]), jauge=True)], True),
    S("communes", 1, "Et la maquette couvre vingt-quatre communes.", .3, .2, [
        P("communes", 4, "I_loire", "le grand recul : du quai à quarante kilomètres d'altitude en trois temps", ("continu", {}), [(3, "zoom_frappe", {"force": .04})], ("Les 24 communes de la métropole", "le projet, d'après l'IGN et l'INSEE", D_, "limites officielles", ["communes"]), noms=["Nantes"])], True),
    S("questions", 2, "Et on peut lui poser des questions.", .34, .3, [
        P("questions", 4, "I_loire", "la vue du ciel, tenue : tout s'arrête, puis la caméra se penche au dernier temps", ("continu", {}), [(0, "bandes", {"k": [0, 1], "duree": .3, "ratio": 1.9})], None, suite="communes")], True),
    S("epoque", 2, "De quand datent ces bâtiments ?", .35, .1, [
        P("epoque", 4, "J_epoque", "piqué depuis le ciel jusqu'aux toits, puis survol", ("plonge", {}), [(0, "a_coup", {})], ("", "CSTB, Base nationale des bâtiments", D_, "dans des registres publics", ["bdnb"]), legende=[("#a63c1c", "Avant 1915"), ("#f0a050", "1915 à 1999"), ("#cfe0ee", "Depuis 2000"), ("#a9a9a6", "Pas connu")])], True),
    S("energie", 2, "Lesquels isoler d'abord ?", .35, .1, [
        P("energie", 4, "J_energie", "le même survol continue, en virant", ("trait", {"duree": .4}), [], ("", "CSTB, Base nationale des bâtiments", D_, "diagnostics énergétiques", ["bdnb"]), legende=[("#2fa862", "Peu"), ("#f4e70f", "Moyennement"), ("#d7221f", "Beaucoup"), ("#a9a9a6", "Pas connu")])], True),
    S("chauffage", 2, "Où passe le chauffage urbain ?", .35, .1, [
        P("chauffage", 4, "J_chauffage", "le même survol continue ; la nuit d'un coup", ("trait", {"duree": .4}), [], ("", "Nantes Métropole, Réseaux de chaleur", D_, "plan publié ; tuyaux enterrés", ["chaleur_nm"]), legende=[("#ff3b30", "Tuyaux et bâtiments raccordés"), ("#f6c7a4", "Bâtiments tout près")])], True),
    S("sols", 2, "Où la pluie entre-t-elle dans le sol ?", .3, .1, [
        P("sols", 4, "J_sols", "le même survol continue, au-dessus de l'île", ("trait", {"duree": .4}), [], ("", "IGN, CoSIA, occupation du sol", K, "lecture automatique de photos aériennes", ["cosia", "sols_cosia"]), legende=[("#1f9a3a", "Herbe, arbres : la pluie entre"), ("#c95a3a", "Toits, routes : elle ruisselle"), ("#e3c27a", "Terre nue")])], True),
    S("plu", 2, "Que peut-on construire ?", .4, .1, [
        P("plu", 4, "J_plu", "le même survol prend de la hauteur", ("trait", {"duree": .4}), [], ("", "Nantes Métropole, Plan local d'urbanisme", D_, "règles officielles de construction", ["plum"]), legende=[("#f47230", "Logements, commerces"), ("#6a4ce2", "Activités"), ("#257de0", "Équipements"), ("#008a17", "Nature"), ("#f0574a", "À urbaniser")])], True),
    S("ppri", 2, "Où le fleuve peut-il déborder ?", .35, .1, [
        P("ppri", 4, "J_ppri", "le même survol glisse vers le sud et le fleuve", ("trait", {"duree": .4}), [], ("", "services de l'État (DDTM), Plans de prévention des inondations", D_, "documents officiels", ["ppri"]), legende=[(("#e8322f", "#4f9bf0", "#f6c445"), "Zones colorées : là où l'eau peut venir")])], True),
    S("chaleur", 3, "Les surfaces qui chauffent l'été : notre calcul, et le satellite.", .25, .3, [
        P("chaleur", 8, "K_calcul", "montée continue, à la verticale de la ville", ("plonge", {}), [(4, "trait_au_milieu", {"duree": .6, "prise": "K_mesure"})], ("Les surfaces les plus chaudes en été", "le projet, d'après l'IGN, Météo-France et Landsat", K, "pour le 29 juillet 2026, vers 13 h", ["ilots_calcules"]),
          eti2=(4.5, ("", "USGS et NASA, satellite Landsat", M, "le même jour, depuis l'espace", ["landsat_surface"])), legende=[("#8a3f17", "Plus chaud"), ("#cfe3f5", "Plus frais")], note="Température des surfaces, pas de l'air",
          cotes=[("Notre calcul", "Toits et rues : 8,6 °C de plus que les bois"), ("Le satellite", "Toits et rues : 9,1 °C de plus que les bois")])], True),
    S("eau", 3, "L'eau de la Loire, avant traitement : claire à Mauves, trouble à Nantes.", .2, .3, [
        P("eau", 8, "L_eau", "glissement au ras de la Loire, à contre-jour ; les deux verres montent l'un après l'autre", ("fondu", {"duree": .6}), [(.5, "verre_1", {}), (5, "verre_2", {})], ("L'eau de la Loire, avant le robinet", "Hub'Eau, contrôle sanitaire des eaux brutes", M, "analyses du 11 octobre 2022", ["hubeau_qualite"]),
          faits=[(.4, "Eau de la rivière.", 54), (.4, "Ce n'est pas l'eau du robinet.", 54)], verres=[("À Mauves-sur-Loire", "une eau presque claire"), ("À Nantes, le même jour", "près de 180 fois plus de matières dans l'eau")])], True),
    S("air", 3, "Un gaz polluant a baissé de plus de moitié depuis deux mille huit.", .2, .2, [
        P("air", 6, "M_air", "on décolle de la Loire vers les rues, où le trafic se lit en orange", ("balaye", {"champ": "du bas vers le haut", "duree": .8}), [(1, "barres", {})], ("La pollution de l'air", "Air Pays de la Loire", K, "carte de l'année 2025", ["air_stations"]), legende=[("#f5a27c", "Plus de ce gaz"), ("#93b9f5", "Moins")], barres=[(2008, 21.0), (2025, 8.5)])], True),
    S("moustique", 3, "Le moustique tigre est déclaré dans dix-huit communes sur vingt-quatre.", .2, .2, [
        P("moustique", 6, "N_moustique", "la carte des 24 communes, qui avance et pivote lentement ; les années tombent sur les temps 0, 1, 2 et 3", ("file", {"sens": "h"}), [(1, "annee", {"an": 2022}), (2, "annee", {"an": 2024}), (3, "annee", {"an": 2026})], ("Le moustique tigre, commune par commune", "agence régionale de santé (ARS) Pays de la Loire", D_, "liste officielle au 19 novembre 2026", ["ars_moustique"]), legende=[("#4f9f94", "Déjà sur la liste"), ("#f0b740", "Ajoutée cette année-là"), ("#cfcdbf", "Pas sur la liste")], note="Pas sur la liste ne veut pas dire « sans moustique »")]),
    S("cambriolages", 3, "Les cambriolages enregistrés en un an.", .3, .2, [
        P("cambriolages", 4, "N_cambriolages", "la même carte, le même mouvement ; les teintes arrivent d'un balayage", "coupe", [(0, "teintes", {"duree": .6})], ("Les cambriolages enregistrés en 2025", "ministère de l'Intérieur, service statistique (SSMSI)", D_, "faits enregistrés, pas tous les faits commis", ["delinquance"]), legende=[("#6d47ab", "Plus foncé : plus de cambriolages pour 1 000 logements"), ("#a9aaa6", "Non publié")])], True),
    S("etsi", 4, "", 0, 0, [
        P("etsi", 4, "O_etsi", "la ville au crépuscule, presque immobile ; au dernier temps, la caméra pique vers le sol", "coupe", [(0, "titre_etsi", {}), (2, "platine", {"duree": .6})], None, scratch="et_si")], True),
    S("simulations", 4, "Le jumeau numérique permet de faire plusieurs simulations : des îlots de chaleur à la montée de la Loire, des incendies aux mouvements de foule.", .42, .3, [
        P("immeuble", 2, "S_immeuble", "arc de cercle ; l'immeuble sort de terre et son ombre tourne", ("plonge", {"force": 1.35}), [(0, "a_coup", {})], ("L'ombre d'un futur immeuble", "le projet, d'après l'IGN", K, "immeuble imaginaire", ["lidar_hd"]), court=True),
        P("tempete", 2, "S_tempete", "envolée au-dessus des rues, de nuit", ("partage", {"avec": "immeuble"}), [], ("Les rues à surveiller par grand vent", "Nantes Métropole ; IGN ; Météo-France", K, "tempête Ciaran, 2023", ["arbres_nm", "lidar_hd", "meteofrance_horaire"]), court=True),
        P("ilots", 2, "S_ilots", "survol rasant du centre vers la Loire", "coupe", [(0, "zoom_frappe", {"force": .07})], ("Les îlots de chaleur", "le projet, d'après l'IGN, Météo-France et Landsat", K, "29 juillet 2026", ["ilots_calcules"]), court=True),
        P("crue", 3, "S_crue", "plein écran ; la Loire déborde déjà, et l'eau finit au plus haut juste avant la coupe", "coupe", [(0, "zoom_frappe", {"force": .05})], ("Une grande crue de la Loire", "le projet, d'après l'IGN, Hub'Eau et Météo-France", X, "inspirée de 1910", ["crue_simulation"]), court=True),
        P("incendie", 3, "S_incendie", "lente avancée, sobre", "coupe", [], ("L'incendie de Saint-Donatien, 2015", "récit d'un officier de pompiers ; vent relevé ; IGN", X, "la fumée", ["lidar_hd"]), court=True, sobre=True),
        P("foule", 4, "S_foule", "la caméra s'élève au-dessus de la place", "coupe", [], ("Un grand rassemblement", "le projet, d'après l'IGN", X, "50 000 personnes imaginaires", ["bdtopo_batiments", "lidar_hd"]), court=True, sobre=True)], True, appuis=[1, 5.5, 9.5]),
    S("sources", 5, "Tout annonce la couleur : mesuré, calculé, simulé ou déclaré.", .15, .2, [
        P("sources", 8, "PHOTOS", "la même vue en quatre bandes ; très lent recul", ("bandes_inclinees", {"pente": 0, "bandes": ["P_satellite", "P_sols", "P_crue", "P_epoque"], "temps": [3, 4, 5, 6]}), [], None, faits=[(.3, "Chaque information dit d'où elle vient", 50), (.6, "99 sources de données, toutes citées dans la page", 46)],
          bandes=[("Chaleur vue du ciel", M, "par un appareil"), ("Sols et pluie", K, "à partir de mesures"), ("Crue", X, "un scénario imaginé"), ("Âge des bâtiments", D_, "inscrit dans un registre public")])], True, appuis=[.5, 3, 4, 5, 6]),
    S("fin", 5, "Le code et la méthode sont ouverts à tous.", .35, .2, [
        P("code", 4, "T_fin", "piqué du ciel vers le château, dans la lumière du matin", ("fondu", {"duree": .6}), [(0, "titre_fin", {})], None, fin=True)], True),
    S("jouer", 5, "À vous de jouer.", .67, .3, [
        P("jouer", 8, "T_fin", "la caméra se pose doucement, le château entre le titre et le code QR", ("continu", {}), [(0, "qr", {}), (6, "dernier_coup", {})], None, fin=True)], True, appuis=[2])]
SIMULATIONS = "simulations"      # pendant cette séquence, sans interruption : « Simulation, pas une alerte officielle », et les sources des six cas en une seule ligne
SOURCES_SIMULATIONS = "Sources des six cas : le projet, d'après l'IGN, Météo-France, Hub'Eau, Landsat, Nantes Métropole ; le récit d'un officier de pompiers"

# ---------------------------------------------------------------- le minutage
DE_L_EXTRAIT = {"ouverture": 1, "quotidien": 2, "questions": 3, "simulations": 4, "jouer": 5}      # phrases déjà lues, mot pour mot, dans son/voix/


def dit(s):
    """(durée de la phrase, d'où vient cette durée)."""
    if not s["voix"]: return 0., "sans voix"
    n = s["nom"]; f = os.path.join(VOIX_, n + ".wav"); l = os.path.join(VOIX_, "lu.json"); lu = {q["nom"]: q["texte"] for q in json.load(open(l))["phrases"]} if os.path.exists(l) else None
    e = os.path.join(ATELIER, "son", "voix", f"{DE_L_EXTRAIT.get(n)}.wav")
    for f, d in ((f, "voix"), (e, "extrait")):
        if os.path.exists(f) and (d != "voix" or lu is None or lu.get(n) == s["voix"]): w = wave.open(f); return w.getnframes() / w.getframerate(), d
    return len(s["voix"]) / 25 + .58 * len(re.findall(r"[,:;.?!](?= )", s["voix"])), "estimée"      # réglé sur les cinq phrases de l'extrait, à 0,5 s près


DEBUT, DUREE, FIN, SEQ, VOIX, D_OU, AJOUT, PLAN = {}, {}, {}, {}, {}, {}, {}, {}; _t = 0      # en temps, puis en secondes
for _i, _s in enumerate(SEQUENCES):
    _d, D_OU[_s["nom"]] = dit(_s); _p = _s["plans"]; _n = [p["temps"] for p in _p]; _b = max(sum(_n), math.ceil((_s["avant"] + _d + min(.05, _s["apres"])) / TEMPS - 1e-6))      # la voix commande ; « apres » est le silence souhaité, elle peut le prendre
    if (_i + 1 == len(SEQUENCES) or SEQUENCES[_i + 1]["mesure"]) and (_t + _b) % 4: _b += 4 - (_t + _b) % 4      # la suivante entre sur un premier temps
    AJOUT[_s["nom"]] = _b - sum(_n); _n[-1] += AJOUT[_s["nom"]]; SEQ[_s["nom"]] = (round(_t * TEMPS, 2), round((_t + _b) * TEMPS, 2)); _s["dit"] = _d
    if _s["voix"]: VOIX[_s["nom"]] = round(_t * TEMPS + _s["avant"], 3)
    for _q, _k in zip(_p, _n): DEBUT[_q["nom"]], DUREE[_q["nom"]], FIN[_q["nom"]] = round(_t * TEMPS, 2), round(_k * TEMPS, 2), round((_t + _k) * TEMPS, 2); PLAN[_q["nom"]] = {**_q, "seq": _s["nom"], "chapitre": _s["chapitre"]}; _t += _k
D = round(_t * TEMPS, 2); T = DEBUT
# Où en est la musique : (début en mesures, nombre de mesures, ce qu'elle fait). Les repères entre crochets renvoient aux mesures de musique_a.py.
FORME = [("ouverture", "ouverture", "thème aux cuivres, puis couplet [0 à 2] ; platine sur le temps 3"), ("points", "interieurs", "couplet [3, 4], basse et guitare devant"), ("quotidien", "maree", "couplet varié ; arrêt de batterie d'un temps avant « journee », où le disque revient en arrière"),
         ("communes", "communes", "montée, trois marches de cuivres [4], roulement"), ("questions", "questions", "coupure nette, voix seule [5]"), ("epoque", "ppri", "première relance [6 à 9], une réponse de cuivres par question, au temps 3"), ("chaleur", "cambriolages", "couplet allégé, demi-batterie ; rien ne monte sur les cambriolages"),
         ("etsi", "etsi", "coupure : « Et si ? » seul, puis scratché au temps 2"), ("simulations", "simulations", "grande relance [6 à 9], la plus pleine du film ; la voix entre au temps 2 ; cuivres qui enflent sur la dernière mesure"), ("sources", "sources", "arrêt sur le premier temps, puis basse et charleston ; un petit coup par mot"),
         ("fin", "fin", "couplet calme"), ("jouer", "jouer", "arrêt [10], « À vous de jouer », platine, thème [11], dernier coup au temps 6, silence")]
FORME = [(SEQ[a][0], SEQ[b][1], a if a == b else a + " à " + b, d) for a, b, d in FORME]
APPUIS = {s["nom"]: [round(SEQ[s["nom"]][0] + a * TEMPS, 3) for a in s["appuis"]] for s in SEQUENCES if "appuis" in s}


def verifie():
    """Chaque chiffre dit ou écrit, relu dans les fichiers que la page affiche ; chaque producteur cité, relu dans couches/dates.json. Le programme s'arrête si l'un a changé."""
    j = lambda *p: json.load(open(os.path.join(PAGE, *p))); annees, no2 = module("film_vivre_montage").chiffres(); no2 = dict(no2)      # chaleur, eau, air, moustique, cambriolages
    assert annees[2026] == 18 and no2[2008] == 21.0 and no2[2025] == 8.5 and no2[2025] < no2[2008] / 2 
    q = j("simulation", "bouchon.json")["analyses"]; u, v = [next(a[3] for a in q[k] if a[0] == 2475) for k in ("mauves", "roche")]; assert 178 < v / u < 180      # matières dans l'eau, en mg par litre, le 11 octobre 2022 (jour 2475 depuis 2016)
    l = open(os.path.join(PAGE, "interieurs", "liste.js"), encoding="utf8").read(); assert len(re.findall(r"^  lieu\(", l, re.M)) == 126
    q = next(q for q in j("simulation", "journees.json")["journees"] if q["cle"] == "confinement"); assert "vélos comptés (− 63 %)" in q["bilan"] and "médiane de 8 mardis" in q["reference"]
    m = dict(json.load(open(os.path.join(ICI, "teaser_maree.json")))["mesures"]); a, b = m[1798295400], m[1798310400]; assert (a, b) == (1.732, 6.707) and a == min(m.values()) and round(b - a) == 5 and round((1798310400 - 1798295400) / 3600) == 4
    d = {s["id"]: s for s in j("couches", "dates.json")["sources"]}; assert len(d) == 99, len(d)
    assert "mars et du 12 avril 2024" in d["lidar_hd"]["dates"]
    for p in PLAN.values():
        for e in filter(None, (p["eti"], p.get("eti2", (0, None))[1])):
            assert e[2] in (M, K, X, D_); n = e[1].lower()
            if PLAN[p["nom"]]["seq"] == SIMULATIONS: assert all(any(w in SOURCES_SIMULATIONS for w in (m, m.split("'")[-1])) for m in re.findall(r"IGN|Météo-France|Hub'Eau|Landsat|Nantes Métropole|officier de pompiers", e[1])), e[1]
            for i in e[4]: r = d[i]["producteur"].lower().replace("le projet, d'après l'ign", "ign"); assert any(w in n for w in (r, r.split(",")[0], r.split(" (")[0], r.split(" et ")[0], "le projet")) or (i, "ddtm" in n) == ("ppri", True) or i == "ars_moustique", (p["nom"], i, d[i]["producteur"])


# ---------------------------------------------------------------- les prises
BORD = .6      # secondes tournées en plus de chaque côté : la place des passages
C = {"x": 1000, "z": -250, "d": 2300, "yaw": 0, "pitch": .55}; CC = (C["x"], C["z"], C["d"], C["yaw"], C["pitch"], 1)      # la vue des quatre bandes de « sources »
NU = "S.etat.sc.traverse(o => { if (o.isSprite || o.isPoints && o.geometry.attributes.quoi || o.name === 'vols') { o.visible = false; if (o.isPoints) o.material.visible = false; } });"
SANS = "if (i % 5 === 0) " + NU; NET = VIV.NET
ancien = {p["nom"]: p for p in json.load(open(os.path.join(ICI, "teaser.json")))}; COURT = module("film_court")
W = "const w = ms => new Promise(r => setTimeout(r, ms));"
CSS = "#fiche{zoom:1.7;transition:none!important} #recherche{zoom:1.5} #barre,#zoom,#boussole,#btGalerie,#btRadio,#btNouvelles,#titre,#couches,#actives,#aide,#cle{display:none!important} #fiche .note~*{}"
VRAI = "for (let k = 0; k < 2; k++) { S.place(null); await w(300); } window.__vrai = Date.now();"      # deux fois : la page éclaire d'abord la nouvelle heure avec le ciel de l'ancienne
VRAI = VRAI.replace("S.place", "window.S.place"); VRAIE = "if (i === 0) { const p = performance.now(), v = window.__vrai; Date.now = () => v + performance.now() - p; } "      # la page reste à l'heure vraie pendant que le film tient l'horloge
LIGNES = "for (const d of document.querySelectorAll('#fiche dt')) { const v = /^(Météo|Qualité de l'air)/.test(d.textContent); for (let e = d; e && (e === d || e.tagName === 'DD'); e = e.nextElementSibling) e.style.display = v ? '' : 'none'; }"      # de la fiche « En direct », le film ne montre que ces deux lignes


def pas(a, b, t): u = min(1, max(0, (t - a) / (b - a))); return u * u * (3 - 2 * u)
def voie(n, *pts): return [(round(T[n] + b * TEMPS, 3), *(q if len(q) == 6 else (*q, 1))) for b, *q in pts]      # une trajectoire, en temps depuis le début du plan n


def suit(L, t):
    """La courbe de film_court.py ; hors de ses bornes (les bords des prises), la caméra garde son élan au lieu de s'arrêter net."""
    b = L[0][0] if t < L[0][0] else L[-1][0] if t > L[-1][0] else None
    if b is None: return VIV.suit(L, t)
    e = .04 if t < b else -.04; p, q = VIV.suit(L, b), VIV.suit(L, b + e); k = (t - b) / e; return {c: round(p[c] * (q[c] / p[c]) ** k if c in ("d", "loupe") else p[c] + (q[c] - p[c]) * k, 5) for c in p}


def plan(nom, traj, premier, dernier=None, tot=BORD, tard=BORD, **q):
    """Une prise dont la caméra suit traj, du début du plan « premier » à la fin du plan « dernier », bords compris. Dans « chaque », t est la seconde du film."""
    a = max(0, round((T[premier] - tot) * IPS) / IPS); b = min(D, FIN[dernier or premier] + tard); n = round((b - a) * IPS); Q = [suit(traj, a + i / IPS) for i in range(n)]
    if "heures" in q: q["heures"] = [round(q["heures"](a + i / IPS), 4) for i in range(n)]; q["h"] = q["heures"][0]
    q["chaque"] = f"const t = {round(a, 3)} + u * {(n - 1) / IPS}; " + q.pop("menage", SANS) + " " + q.get("chaque", ""); return {"nom": nom, "debut": round(a, 3), "s": n / IPS, "de": Q[0], "cadres": Q, "modes": NUES, **q}


EAU_SEULE = "const w = ms => new Promise(r => setTimeout(r, ms));" + "document.getElementById('btCouches').click(); await w(1200); const c = [...document.querySelectorAll('label.coche')].find(l => /Colorer les bâtiments touchés/.test(l.textContent))?.querySelector('input'); if (!c) throw new Error('case des bâtiments touchés absente'); if (c.checked) c.click(); await w(400); document.getElementById('btCouches').click(); await w(400);"
def fixe(nom, **q): return {"nom": nom, "s": 1, "de": C, "modes": NUES, "h": 10.6, "chaque": NU, **q}
def rampe(a, b): return f"Math.min(1, Math.max(0, (t - {round(a, 3)}) / {round(b - a, 3)}))"      # en JavaScript : 0 avant a, 1 après b


# L'ouverture : une seule trajectoire pour le château, le laser et le direct.
OUVRE = voie("chateau", (0, 1352, -1124, 118, .55, .15), (1.5, 1332, -1130, 172, -.22, .19), (5.6, 1325, -1130, 196, -.38, .205), (8, 1326, -1130, 290, -.26, .37), (12.8, 1327, -1130, 262, -.02, .30))
# Le laser passe en une ligne claire, d'un bord à l'autre : jamais un rond sur le rempart, qui se lirait comme un trou. Le décor reste dessous, assombri.
LIGNE = "{ const s = (a, b) => { const v = Math.min(1, Math.max(0, (t - a) / (b - a))); return v * v * (3 - 2 * v); }, k = s(%s, %s), o = k * 108 - 4, sens = '%s', c = document.getElementById('nuage'); c.style.webkitMaskImage = `linear-gradient(to ${sens}, %s ${o - 1.5}%%, %s ${o}%%)`; let l = document.getElementById('laser'); if (!l) { l = document.createElement('i'); l.id = 'laser'; l.style.cssText = 'position:fixed;top:0;bottom:0;width:4px;margin-left:-2px;z-index:95;pointer-events:none;background:#eafcff;box-shadow:0 0 46px 12px rgba(120,225,255,.6),0 0 8px 2px #fff'; document.body.append(l); } l.style.display = k > 0 && k < 1 ? '' : 'none'; l.style.left = (sens === 'right' ? o : 100 - o) + '%%'; }"
FONDU = {"t": [1, 1], "alpha": [1, 1], "fond": [.66, .66], "point": 1.9}
VOLE = voie("points", (-.8, 1327, -1130, 230, -.20, .28), (.6, 1320, -1125, 330, .02, .36), (4, 1285, -1080, 520, .20, .42), (6.4, 930, -885, 230, .68, .33), (8.8, 866, -852, 105, .96, .22))
POSE = {"x": 1325, "z": -1130, "d": 250, "yaw": .1, "pitch": .36, "loupe": 1}      # le clic tombe sur le platane, au pixel (960, 650) : ne pas changer sans revoir l'arbre
CLIC = voie("fiche", (-.8, 1322, -1135, 420, -.55, .50), (1.6, *list(POSE.values())), (2.4, *list(POSE.values())), (5.8, 1325, -1130, 240, .13, .355))
TOUR = VIV.TOUR
GRASLIN = voie("graslin", (-.8, 402, -866, 84, .10, .27), (1.0, 401, -866, 57, .29, .20), (4.8, 400, -866, 46, .41, .172))      # de face et bas : les immeubles voisins, encore sans fenêtres dans la maquette, restent au bord
LOIRE_1 = voie("loire", (-.8, -390, 210, 480, .88, .10), (2.8, -230, 110, 400, 1.02, .13))
TRAM = voie("trams", (-.8, 872, -864, 96, .76, .23), (2.8, 873, -867, 64, .98, .19))
AIR_ = voie("air_du_jour", (-.8, -640, -60, 900, .82, .26), (1.5, -600, -100, 700, .98, .21), (4.8, -585, -115, 640, 1.05, .20))
LU = voie("tour_lu", (-.8, 1592, -1075, 210, .10, .33), (1.5, 1592, -1075, 150, -.18, .25), (4.8, 1592, -1076, 130, -.30, .21))
ALERTE = voie("alertes", (-.8, 900, -700, 1500, -.40, .30), (1.5, 900, -760, 1250, -.28, .28), (6.8, 900, -800, 1120, -.18, .27))
JOUR = voie("journee", (-.8, 850, -960, 1400, -.30, .42), (1.6, 850, -960, 1060, -.08, .35), (6.8, 850, -960, 900, .10, .33))
# De 15 h 30 à 19 h 40 le 26 décembre ; le ciel, lui, reste celui de midi, sinon il ferait nuit et l'on ne verrait plus l'eau monter (l'étiquette le dit). La carte des 24 communes se voit de jour.
_q, _c = T["maree"], T["communes"]; LOIRE = [(_q - .5, -1100, 1075, 112, -2.70, .098, 2.8), (_q + 1.0, -1100, 1075, 95, -2.60, .085, 3.05), (_c - .3, -1100, 1075, 95, -2.57, .085, 2.95), (_c + .4, -1060, 1030, 260, -2.2, .28, 1.7), (_c + 1.0, -760, 660, 2900, -1.3, .66, 1), (_c + 1.5, 60, 60, 17000, -.35, .97, 1), (_c + 2.0, -5400, 2300, 37000, -.03, 1.07, 1), (FIN["questions"] - .5, -5800, 2300, 39500, .03, 1.08, 1), (FIN["questions"] + .5, -3000, 1200, 26000, .02, 1.0, 1)]
_ecoule = lambda t: min(1., max(0., (t - _q - 1.) / (DUREE["maree"] - 1.4)))      # une seconde à marée basse, le temps de lire « 0 m » ; puis l'eau monte, et s'arrête un peu avant la coupe
CIEL = lambda t: 12.2 + .5 * _ecoule(t)
# Les six questions : un seul survol, qui repart à chaque premier temps et se calme aussitôt.
SURVOL = voie("epoque", (-.8, 1000, -250, 14000, -.10, .95), (1.0, 1000, -260, 2900, -.22, .62), (3.6, 1000, -330, 2350, -.16, .56), (5.0, 980, -420, 1950, .02, .50), (7.6, 960, -460, 1850, .07, .49), (9.0, 1250, -260, 1750, .26, .50), (11.6, 1290, -240, 1800, .30, .51), (13.0, 900, 60, 2050, .14, .55), (15.6, 880, 90, 2150, .10, .56), (17.0, 760, 150, 2800, -.06, .63), (19.6, 740, 160, 2950, -.10, .64), (21.0, 560, 420, 3150, .06, .58), (24.8, 520, 480, 3350, .12, .57))
MONTE = voie("chaleur", (-.8, 1240, -1420, 1300, .30, .72), (1.4, 1290, -1480, 2100, .10, .90), (4, 1440, -1480, 4200, .02, 1.0), (8.8, 1490, -1490, 5500, 0, 1.02))
RIVE = voie("eau", (-.8, 3606, -958, 276, 5.05, .125), (8.4, 3568, -967, 293, 5.10, .137), (9.4, 3400, -1040, 460, 5.24, .25), (10.6, 2650, -620, 1050, 5.95, .72), (12, 1880, -190, 1480, TOUR, .88), (14.8, 1780, -140, 1640, TOUR, .91))      # « air » décolle de la même rive, et reste au-dessus de l'île : au nord-ouest, une grande tache de la carte ne prouve rien (simulation/air.json le dit), elle reste hors champ
CARTE = voie("moustique", (-.8, -1200, 900, 22000, TOUR - .30, 1.10), (.8, -2300, 2140, 37500, TOUR - .20, 1.02), (10.8, -2300, 1850, 34500, TOUR + .12, .90))
SOIR = voie("etsi", (-.8, 760, -640, 640, -.06, .30), (2.6, 760, -665, 590, .02, .29), (4.8, 700, -560, 270, .55, .42))
IMMEUBLE = voie("immeuble", (-.8, 400, 262, 420, 1.85, .46), (.6, 400, 258, 275, 2.32, .39), (2.8, 402, 250, 225, 2.75, .35), (7.4, 404, 244, 205, 3.02, .33))
TEMPETE = voie("tempete", (-.8, 560, -1510, 360, .08, .27), (2.8, 560, -1460, 1150, .46, .52), (5.2, 560, -1440, 1400, .56, .56))
ILOTS = voie("ilots", (-.8, 820, -1250, 1500, -.35, .46), (2.8, 1080, -640, 1900, .05, .55), (5.2, 1150, -500, 2050, .16, .58))
CRUE = voie("crue", (-.8, 1350, -330, 1250, -.24, .40), (.6, 1290, -290, 1500, -.15, .43), (3.8, 1080, -240, 2150, -.01, .50))
FEU = voie("incendie", (-.8, 1965, -2504, 325, -.78, .25), (2.8, 1967, -2506, 292, -.72, .262))
FOULE = voie("foule", (-.8, 1345, -1545, 165, -.13, .31), (1.5, 1338, -1558, 200, -.06, .38), (4.8, 1330, -1575, 262, .04, .47))
RETOUR = voie("code", (-.8, 1000, -900, 7000, .30, .98), (1.6, 1340, -960, 900, .16, .62), (3.0, 1366, -950, 256, .08, .47), (8, 1368, -950, 236, .05, .45), (12, 1368, -950, 228, .04, .445))      # le château se pose entre le titre et le code QR
ANNEES = [(0, 2018), (T["moustique"] + 1 * TEMPS, 2022), (T["moustique"] + 2 * TEMPS, 2024), (T["moustique"] + 3 * TEMPS, 2026)]; TEINTE = VIV.TEINTE      # les couleurs de la page suivent avec ce retard : on déplace le curseur d'autant plus tôt
CARTES = {"css": CACHES, "menage": NET}
_im = ancien["16_immeuble"]

PLANS = [
    plan("A_chateau", OUVRE, "chateau", "relief", h=17.5, nuage=FONDU, chaque=LIGNE % (T["relief"], T["relief"] + .5, "right", "#000", "transparent"), avant=HORLOGE.replace("10, 0, 0, 0", "17, 32, 0, 0")),
    plan("B_direct", OUVRE, "direct", h=12, interface=True, direct=True, temps="direct", css=CSS.replace("#titre,", "") + " #recherche,#fiche,#alertes,#titre h1,#titre p{display:none!important} #titre{zoom:2.3;top:16px!important;width:max-content;max-width:none} #titre :is(#direct,#loireDit){white-space:nowrap;max-width:none!important}", avant=W + "window.S.choisit('direct'); await w(8000); " + VRAI, chaque=VRAIE),
    plan("C_points", VOLE, "points", "rue", heures=lambda t: 17.5 + 4.7 * pas(T["rue"] - .1, T["rue"] + 2.0, t), nuage={**FONDU, "fond": [.8, .8], "point": 1.5}, chaque=LIGNE % (T["rue"] - .1, T["rue"] + .45, "left", "transparent", "#000"), avant=HORLOGE.replace("10, 0, 0, 0", "17, 32, 0, 0")),
    plan("D_fiche", CLIC, "fiche", h=12, interface=True, ajouts=["points"], css=CSS + " #recherche{display:none!important}", menage=SANS.replace("o.isSprite || ", ""),
         avant=W + f"window.S.force(12, {json.dumps(POSE)}); await w(1500); const cv = document.querySelector('canvas'), clic = () => {{ for (const t of ['pointerdown', 'pointerup']) cv.dispatchEvent(new PointerEvent(t, {{bubbles: true, pointerId: 1, button: 0, clientX: 960, clientY: 650}})); }}; window.__clic = clic; clic(); await w(4000); document.querySelector('#fiche button')?.click(); document.getElementById('fiche').hidden = true; await w(500);",
         chaque=f"S.etat.sc.traverse(o => {{ if (o.isPoints && o.material?.uniforms?.uP && !o.geometry.attributes.quoi) o.material.uniforms.uP.value = 20; }}); if (!window.__fait && t >= {T['fiche'] + 2 * TEMPS - .02:.3f}) {{ window.__fait = 1; window.__clic(); }}"),
    plan("E_graslin", GRASLIN, "graslin", h=12),
    {"nom": "E_cigale", "s": round(DUREE["cigale"] + 2 * BORD, 2), "debut": round(T["cigale"] - BORD, 3), "modes": NUES, "h": 12, "interieur": "cigale", "avance": 2.2, "doux": False},
    {"nom": "E_pommeraye", "s": round(DUREE["pommeraye"] + 2 * BORD, 2), "debut": round(T["pommeraye"] - BORD, 3), "modes": NUES, "h": 12, "interieur": "pommeraye", "avance": 5, "doux": False},
    plan("F_loire", LOIRE_1, "loire", h=17.5),
    plan("F_tram", TRAM, "trams", h=17.502, vite=1.6),
    plan("F_air", AIR_, "air_du_jour", h=12, interface=True, direct=True, temps="direct", css=CSS.replace("zoom:1.7", "zoom:1.75") + " #recherche{display:none!important} #fiche :is(p.note,button.gros,.actions){display:none!important} #fiche>button:not(:first-of-type){display:none!important}",
         avant=W + "window.S.choisit('direct'); await w(1500); document.getElementById('direct').click(); await w(6000); const garde = () => { " + LIGNES + " }; garde(); new MutationObserver(garde).observe(document.getElementById('fiche'), {childList: true, subtree: true}); " + VRAI, chaque=VRAIE),
    plan("F_lu", LU, "tour_lu", h=17.5),
    plan("G_alertes", ALERTE, "alertes", h=12, interface=True, direct=True, temps="direct", css=CSS.replace("zoom:1.7", "zoom:1.6") + " #recherche{display:none!important} #fiche{overflow:hidden!important}",
         avant=W + "window.S.choisit('direct'); await w(12000); window.S.etat.alertes.ouvre(); await w(5000); if (document.querySelector('.al-fiche')?.textContent.includes('Exemple rejoué')) throw new Error('exemple rejoué : interdit dans le film'); for (const d of document.querySelectorAll('.al-fiche details')) d.open = false; await w(400); { const f = document.getElementById('fiche'), y = [...f.querySelectorAll('.al-fiche details')].map(d => d.getBoundingClientRect().bottom).filter(y => y < 990).at(-1); f.style.setProperty('max-height', (y - f.getBoundingClientRect().top) / 1.6 + 'px', 'important'); } " + VRAI, chaque=VRAIE),
    plan("H_journee", JOUR, "journee", si=ancien["19_matin"]["si"], avant=ancien["19_matin"]["avant"], menage="", chaque=f"window.curseur('#jo-heure', +(8 + 9.5 * {rampe(T['journee'], FIN['journee'] - .5)}).toFixed(2)); " + NU),
    plan("I_loire", LOIRE, "maree", "questions", heures=CIEL, chaque=f"window.maree({rampe(_q + 1., _q + DUREE['maree'] - .4)});", **{k: v for k, v in COURT.MAREE.items() if k != "h"}),
    plan("J_epoque", SURVOL, "epoque", couche="epoque", h=10.6), plan("J_energie", SURVOL, "energie", couche="energie", h=10.6), plan("J_chauffage", SURVOL, "chauffage", couche="chaleur", h=21.6),
    plan("J_sols", SURVOL, "sols", couche="sols", h=10.6), plan("J_plu", SURVOL, "plu", couche="plu", h=10.6), plan("J_ppri", SURVOL, "ppri", couche="ppri", h=10.6),
    plan("K_calcul", MONTE, "chaleur", couche="ilots-apres-20260729-calcul", h=14, **CARTES),
    plan("K_mesure", MONTE, "chaleur", tot=-3 * TEMPS, couche="ilots-apres-20260729-mesure", h=14, **CARTES),
    plan("L_eau", RIVE, "eau", h=20.8, menage=NET),
    plan("M_air", RIVE, "air", couche="air-no2-FR23188", h=14, **CARTES),
    plan("N_moustique", CARTE, "moustique", couche="moustiques-carte-2018", h=4.8, vite=2, css=CACHES + "#moustiques{visibility:hidden!important}", menage=NET, chaque=f"window.curseur('#moustiques .annee input', {json.dumps(ANNEES)}.filter(a => t >= a[0] - {TEINTE}).at(-1)[1]);"),
    plan("N_cambriolages", CARTE, "cambriolages", couche="delinquance-cambriolages-2025", h=4.8, **CARTES),
    plan("O_etsi", SOIR, "etsi", h=22.2),
    plan("S_immeuble", IMMEUBLE, "immeuble", tard=2.6, **{k: _im[k] for k in ("si", "attend", "souffle")}, heures=lambda t: 10.5 + 5.5 * min(1, max(0, (t - T["immeuble"] + .2) / 2.6)), chaque=_im["chaque"].replace("u / .5", rampe(T["immeuble"] - .3, T["immeuble"] + .9))),
    plan("S_tempete", TEMPETE, "tempete", tard=1.4, si=ancien["13_tempete"]["si"], h=21.7, chaque=ancien["13_tempete"]["chaque"].replace("Math.min(1, u * 1.15)", rampe(T["tempete"] - .4, T["tempete"] + .7))),
    plan("S_ilots", ILOTS, "ilots", tard=1.6, couche="ilots-apres-20260729-calcul", h=14, **CARTES),
    plan("S_crue", CRUE, "crue", si=ancien["11_crue"]["si"], h=10.5, avant=EAU_SEULE, chaque=f"window.curseur('#etsi input[type=range]', Math.round(52 + 21 * {rampe(T['crue'] - .1, FIN['crue'] - .25)}));"),      # l'eau seule : les couleurs des bâtiments touchés, sans légende, se lisaient comme un incendie
    plan("S_incendie", FEU, "incendie", si=ancien["15_feu"]["si"], chaque=ancien["15_feu"]["chaque"]),
    plan("S_foule", FOULE, "foule", **{**{k: ancien["14b_panique"][k] for k in ("si", "attend", "avant", "h")}, "chaque": COURT.CALME}),
    plan("T_fin", RETOUR, "code", "jouer", heures=lambda t: 7.0 + 1.3 * min(1, max(0, (t - T["code"] + .5) / 6.5)) ** .9, avant=HORLOGE)]
# Les quatre bandes de « sources », photographiées à la même vue, plus grandes que le film pour bouger doucement dedans ; et les verres à découper, dessinés par la page.
PHOTOS = [fixe("P_satellite", couche="ilots-apres-20260729-mesure", h=14, css=CACHES), fixe("P_sols", couche="sols"), fixe("P_crue", si=ancien["11_crue"]["si"], h=10.5, avant=EAU_SEULE, chaque=NU + "window.curseur('#etsi input[type=range]', 73)"), fixe("P_epoque", couche="epoque")]
VERRES = [p for p in VIV.DETOURES if p["nom"][0] == "V"]


# ---------------------------------------------------------------- ce que lisent les autres
CHIFFRES = (("cent vingt-six", "126"), ("vingt-quatre communes", "24 communes"), ("dix-huit communes sur vingt-quatre", "18 communes sur 24"), ("cinq mètres, en quatre heures", "5 mètres, en 4 heures"), ("deux mille huit", "2008"))


def ecrit(t):
    """La phrase telle qu'on l'écrit dans les sous-titres."""
    for a, b in sorted(CHIFFRES, key=lambda c: -len(c[0])): t = t.replace(a, b)
    return t


def textes():
    P_ = [{"nom": s["nom"], "fichier": s["nom"] + ".wav", "texte": s["voix"], "sous_titre": ecrit(s["voix"]), "place": round(SEQ[s["nom"]][1] - SEQ[s["nom"]][0] - s["avant"] - min(.05, s["apres"]), 2), "duree": round(s["dit"], 2), "d_ou": D_OU[s["nom"]]} for s in SEQUENCES if s["voix"]]
    return {"lire": "Toutes les phrases d'une seule lecture, dans cet ordre, puis « Et si ? » pour les platines. Un fichier par phrase, dans ce dossier. « place » : secondes disponibles sans allonger le plan. À l'enregistrement, copier ce fichier sous le nom lu.json.", "phrases": P_}


def effet(e):
    n, q = e[-2:]; q = ", ".join(f"{k} {json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v}" for k, v in q.items() if k not in ("bandes", "dans_la_prise", "retour")); return n + (f" ({q})" if q else "")


def conducteur():
    s_ = lambda v: f"{v:.2f}".replace(".", ","); g = lambda v: f"{v:g}".replace(".", ","); L = []; vu = set(); a = L.append
    est = [s["nom"] for s in SEQUENCES if D_OU[s["nom"]] == "estimée"]
    a("# Conducteur du film « Nantes, jumeau numérique 3D »\n"); a("Écrit par `cartes/jumeau/film_pro.py` : ne pas le corriger à la main, relancer le programme.\n")
    a(f"- **Durée : {s_(D)} s**, soit {round(D / TEMPS)} temps, {round(D / MESURE)} mesures, {len(PLAN)} plans. Un temps = 0,6 s = 15 images ; une mesure = 2,4 s."); a(f"- **Voix :** {len(VOIX)} phrases. " + (f"Durée encore estimée pour {len(est)} : {', '.join(est)}. Tout peut se décaler d'un temps ou plus quand elles seront lues." if est else "Toutes sont enregistrées."))
    a(f"- **Images à tourner :** {sum(round(p['s'] * IPS) for p in PLANS)}, en {len(PLANS)} prises, et {len(PHOTOS)} photos, plus les verres. Chaque prise a {g(BORD)} s de plus de chaque côté.\n")
    a("## Règles pour tous\n")
    a("1. Les effets portent sur le décor, avant les étiquettes et les phrases : rien de ce qui se lit ne bouge ni ne se cache.\n2. Aucun éclair blanc, aucun rouge plein écran. Ni effet, ni secousse, ni bruitage sur l'incendie et sur la foule.\n3. « Simulation, pas une alerte officielle » reste à l'écran pendant toute la séquence `simulations`.\n4. Un plan court a une étiquette sur deux lignes : le nom du cas en grand ; dessous, la pastille et la source. Dans `simulations`, les sources des six cas tiennent sur une seule ligne, tout en bas, qui ne change pas. Elle est entière dès la première image du plan : pas de fondu.\n5. Les autres étiquettes entrent en 0,15 s et restent jusqu'à la coupe. Le nom du chapitre reste en haut à gauche.\n6. « continu » : même prise, aucune coupe. « laser » : le passage est déjà dans la prise.\n7. `@jour` : la date du tournage, en toutes lettres.\n8. Alertes : l'état réel du jour. Si la fiche dit « on ne sait pas », on la filme telle quelle, ou on attend ; jamais un exemple rejoué.\n")
    a("## Plan par plan\n"); a("| n° | début | temps | plan | phrase (début de la voix) | prise et caméra | entrée | accents | étiquette | autres textes |"); a("|---|---|---|---|---|---|---|---|---|---|")
    for i, (n, p) in enumerate(PLAN.items(), 1):
        q = p["seq"]; f = "" if q in vu else (f"« {next(s['voix'] for s in SEQUENCES if s['nom'] == q)} » ({s_(VOIX[q])} s)" if q in VOIX else "aucune ; « Et si ? » scratché"); f = f or "(suite)"; vu.add(q)
        ac = " ; ".join(f"temps {g(e[0])} ({s_(T[n] + e[0] * TEMPS)} s) : {effet(e)}" for e in p["accents"]); et = lambda e: f"**{e[0]}**. {e[1]}. {e[2]}, {e[3]}"
        e = et(p["eti"]) if p["eti"] else (f"celle de `{p['suite']}`, tenue" if "suite" in p else "aucune"); e += f"<br>puis, au temps {g(p['eti2'][0])} : {et(p['eti2'][1])}" if "eti2" in p else ""; e = ("courte : " if p.get("court") else "") + e
        r = []; r += ["titre : « Nantes, jumeau numérique 3D », « Une copie de la ville sur ordinateur, à explorer et à interroger », « Projet personnel et indépendant »"] * ("titre" in p); r += [f"{x} (temps {g(b)})" for b, x, _ in p.get("faits", [])]; r += ["lieu : " + p.get("lieu", "")] * ("lieu" in p)
        r += ["légende : " + ", ".join(m for _, m in p.get("legende", []))] * ("legende" in p); r += [p.get("note")] * ("note" in p); r += ["jauge de l'eau à côté d'une maison"] * ("jauge" in p); r += [" / ".join(" : ".join(c) for c in p[k]) for k in ("cotes", "verres") if k in p]; r += ["barres : " + ", ".join(f"{x} : {g(v)}" for x, v in p.get("barres", []))] * ("barres" in p); r += ["bandes : " + ", ".join(f"{x[0]} = {x[1]}, {x[2]}" for x in p.get("bandes", []))] * ("bandes" in p); r += ["nom de Nantes sur la carte"] * ("noms" in p); r += ["titre, adresse du dépôt GitHub, QR code, crédits"] * ("fin" in p); r += ["« Et si… ? » en grand"] * (n == "etsi")
        a(f"| {i} | {s_(T[n])} | {g(DUREE[n] / TEMPS)} | {n} | {f} | `{p['prise']}` : {p['camera']} | {effet(p['entree'])} | {ac or '—'} | {e} | {'<br>'.join(r) or '—'} |")
    a("\n## Pour tourner\n"); a("Une prise par lancement, avec `--plan=<prise> --mp4=1 --double=1 --nuage=data/jumeau/atelier/film/nuage.bin`, et l'adresse `http://localhost:8765/jumeau/`. À plusieurs dans la même page, l'horloge et les couches se dérèglent : les alertes disent « on ne sait pas », une couche déjà ouverte s'éteint.\n")
    a("- `B_direct`, `F_air` et `G_alertes` montrent l'heure et le ciel réels : après 17 h 30 en décembre, il y fait nuit. Les tourner de jour, à la suite, la même journée : la date écrite vaut pour les trois.\n- `S_foule` : la mise en place attend 25 secondes ; en photo, un seul moment par lancement.\n- `K_mesure` ne commence qu'un temps avant l'arrivée du trait.\n- Caméras vérifiées en photo le 30 décembre 2026 ; `F_tram` et `D_fiche` vérifiées filmées. Retouchées un peu après la photo : `B_direct`, `C_points`, et la fin de `M_air` et de `S_foule`.\n")
    a("## La musique\n"); a("Les chiffres entre crochets sont les mesures de `musique_a.py`.\n"); a("| de | à | mesures | séquences | ce qu'elle fait |"); a("|---|---|---|---|---|"); [a(f"| {s_(x)} | {s_(y)} | {round((y - x) / MESURE)} | {n} | {d} |") for x, y, n, d in FORME]
    a("\n## La voix\n"); a("| phrase | début | durée | d'où | place | texte |"); a("|---|---|---|---|---|---|"); [a(f"| {q['nom']} | {s_(VOIX[q['nom']])} | {s_(q['duree'])} | {q['d_ou']} | {s_(q['place'])} | {q['texte']} |") for q in textes()["phrases"]]
    a("\nSyllabes fortes à poser, en secondes du film (seuls les silences entre groupes bougent) :\n"); [a(f"- {n} : " + ", ".join(s_(v) for v in l)) for n, l in APPUIS.items()]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    verifie(); assert len(PLAN) == sum(len(s["plans"]) for s in SEQUENCES) and {p["prise"] for p in PLAN.values()} - {"PHOTOS"} <= {p["nom"] for p in PLANS}
    for n, p in PLAN.items(): assert abs(DEBUT[n] / TEMPS - round(DEBUT[n] / TEMPS)) < 1e-6 and FIN[n] - DEBUT[n] >= 2 * TEMPS - 1e-6, n
    for n, d in DUREE.items(): print(f"{DEBUT[n]:7.2f}  {round(DEBUT[n] / TEMPS) % 4 + 1}  {d / TEMPS:3.0f} t  {d:5.2f} s  {n}")
    print("durée", D, "s ;", len(PLAN), "plans ;", sum(round(p["s"] * IPS) for p in PLANS), "images à tourner ; allongé par la voix ou par la mesure :", {k: v for k, v in AJOUT.items() if v} or "rien", "; durées estimées :", sum(v == "estimée" for v in D_OU.values()))
    if not 90 <= D <= 105: print("ATTENTION : hors de 90 à 105 secondes")
    if DUREE and SEQ[SIMULATIONS][1] - SEQ[SIMULATIONS][0] > 12.01: print("ATTENTION : les simulations dépassent 12 secondes")
    if "minutage" not in sys.argv:
        json.dump(PLANS + PHOTOS + VERRES, open(os.path.join(ICI, "film_pro.json"), "w"), ensure_ascii=False, separators=(",", ":")); json.dump(textes(), open(os.path.join(VOIX_, "texte.json"), "w"), ensure_ascii=False, indent=1); os.makedirs(ATELIER, exist_ok=True); open(os.path.join(ATELIER, "conducteur.md"), "w", encoding="utf8").write(conducteur())
