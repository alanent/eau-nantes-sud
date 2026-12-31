"""La voix du film « Du platane à la métropole » (film_arbre.py) : une voix douce, décrite au modèle par DOUCE, qui lit les dix-sept phrases.
Comme pour le premier film, le modèle relit d'abord un extrait (EXTRAIT), puis continue avec les phrases : même lecture, même timbre d'une phrase à l'autre.
Le calcul vient de film_pro_lire.py et de film_pro_finir.py ; ce programme les branche sur la nouvelle voix et sur les dossiers du nouveau film. Aucune accélération : la voix garde son débit.

  $G data/jumeau/voix/env/bin/python -I cartes/jumeau/film_arbre_voix.py extrait <graine,graine…>      l'extrait seul, une lecture par graine → data/jumeau/atelier/film2/lectures_douce/extrait_<graine>.wav et .npy ; choisir, puis écrire la graine dans GRAINE

  G="python3 -I data/jumeau/atelier/garde.py seul"
  $G data/jumeau/voix/env/bin/python -I cartes/jumeau/film_arbre_voix.py lit <nom> <graine,graine…> <phrase,phrase/phrase…>      chaque groupe repart de la fin de l'extrait → data/jumeau/atelier/film2/lectures_douce/<nom><n>_<graine>.wav
  $G .venv/bin/python -I data/jumeau/atelier/film/son/voix/outils/mesures.py data/jumeau/atelier/film2/lectures_douce/*.wav          la transcription de chaque lecture
  .venv/bin/python -I cartes/jumeau/film_arbre_voix.py compare                                                                  une ligne par phrase et par lecture
  $G .venv/bin/python -I cartes/jumeau/film_arbre_voix.py ecrit                                                                 les phrases finies dans film_arbre_voix/, d'après CHOIX, avec groupes.json et mesures.json
"""
import glob, importlib.util, json, os, shutil, sys
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(os.path.dirname(ICI)); VOIX = os.path.join(ICI, "film_arbre_voix"); ANCIENNE = os.path.join(ICI, "film_pro_voix"); LECTURES = os.path.join(RACINE, "data", "jumeau", "atelier", "film2", "lectures_douce")
# La voix demandée le 31 décembre 2026 : plus douce que celle du premier film (grave, rapide, à l'attaque nette).
DOUCE = "A French man in his late thirties, native Parisian French, soft and warm voice with a clear medium pitch, light and friendly, never deep, never heavy. He tells a friend about his city: smooth, gentle and smiling, soft attacks, natural conversational pace, fluid and fairly quick, short pauses. Close microphone, intimate studio sound. Never shouts, never dramatic, not a trailer, not an advertisement."      # premier essai, « medium-low pitch, calm storyteller » : trop grave (98 à 118 Hz) et trop lent (4,6 syllabes par seconde)
EXTRAIT = "Voici Nantes, telle qu'on peut la visiter sur un écran. Une ville entière, recopiée maison par maison, arbre par arbre. On s'y promène, on regarde, et l'on apprend."
GRAINE = 43      # la lecture de l'extrait retenue : 111 Hz, 5,4 syllabes par seconde, pauses courtes, tous les mots compris
# Les phrases. Les nombres sont écrits en lettres : c'est ce que la voix lit.
NEUVES = {
    "arbre": "Ce platane mesure vingt-six mètres. Il a été planté en mille neuf cent soixante-cinq.",
    "copie": "Enfin, le vrai. Celui-ci est sa copie, comme toute la ville autour.",
    "laser": "Des avions ont mesuré Nantes au laser, point par point.",
    "donnees": "Les données publiques ont fait le reste : les rues, les arbres, les lampadaires.",
    "vit": "Et la copie vit : les trams suivent leurs horaires.",
    "couches": "Elle rassemble quatre-vingt-dix-neuf sources de données : l'âge des bâtiments, le chauffage urbain, les zones inondables.",
    "interieurs": "On entre aussi dans cent vingt-six lieux.",
    "communes": "Et la maquette couvre vingt-quatre communes.",
    "ilots": "L'été, les îlots de chaleur sont d'abord les grandes zones d'activités : leurs toits, leurs parkings.",      # « en été : » était entendu « en étaient »
    "fin": "Le code et la méthode sont ouverts à tous.",
    "jouer": "À vous de jouer.",
    "essayer": "Et dans une copie, on peut tout essayer.",
    "risque": "Une inondation, c'est une rencontre : une grande marée, la Loire en crue, de fortes pluies, et le vent, quand il souffle de la mer.",      # demande du 31 décembre : dire que le risque est une conjonction. Le scénario montré additionne bien ces quatre causes (docs/MODELE_INONDATION.md)
    "bouchon": "À l'inverse, quand la Loire est basse, le bouchon vaseux peut remonter jusqu'à Nantes. La maquette calcule les jours où l'eau risque d'être trouble, devant l'usine d'eau potable.",      # jamais un pompage arrêté ni une production gênée : la couche ne le sait pas
    "simulations": "Avant de construire un immeuble, la maquette calcule l'ombre qu'il fera, et le soleil qu'il retire.",      # « son ombre » s'entendait « son nombre »
    "histoire": "Elle garde aussi la mémoire des mesures : les vélos comptés, heure par heure, depuis deux mille vingt. Bientôt, les voitures, les trains et les avions.",
    "platane": "Le platane, lui, n'a rien senti."}
VITE = 1.
CHOIX = {}      # phrase → lecture retenue (rempli après « compare »)
CHOIX.update(json.load(open(os.path.join(VOIX, "choix.json"))) if os.path.exists(os.path.join(VOIX, "choix.json")) else {})
NOMBRES = {"2020": "deux mille vingt", "126": "cent vingt six", "24": "vingt quatre", "5": "cinq", "4": "quatre", "26": "vingt six", "1965": "mille neuf cent soixante cinq", "99": "quatre vingt dix neuf", "50": "cinquante", "000": "mille", "50000": "cinquante mille"}
MEMES = [("mesurés", "mesuré"), ("mesurer", "mesuré"), ("laser", "laser"), ("points", "point"), ("plantés", "planté"), ("planter", "planté"), ("vie", "vit"), ("suive", "suivent"), ("suit", "suivent"), ("horaire", "horaires"), ("trames", "trams"), ("tram", "trams"), ("source", "sources"), ("donnée", "données"), ("donner", "données"), ("bâtiment", "bâtiments"), ("zone", "zones"), ("inondable", "inondables"), ("calcul", "calcule"), ("calculs", "calcule"), ("calculent", "calcule"), ("personne", "personnes"), ("rassemblent", "rassemble"),
         ("comparé", "comparée"), ("comparer", "comparée"), ("comparés", "comparée"), ("essayé", "essayer"), ("essayez", "essayer"), ("sentit", "senti"), ("sentie", "senti"), ("sentis", "senti"), ("faits", "fait"), ("public", "publiques"), ("publique", "publiques"), ("publics", "publiques"), ("rue", "rues"), ("arbre", "arbres"), ("lampadaire", "lampadaires"), ("toutes", "toute"), ("tout", "tout"), ("mille", "mille"), ("milles", "mille"), ("cents", "cent"), ("mètre", "mètres"), ("a", "à"), ("ou", "où"), ("été", "été"), ("îlot", "îlots"), ("ilots", "îlots"), ("ilot", "îlots"), ("grande", "grandes"), ("activité", "activités"), ("toit", "toits"), ("parking", "parkings"), ("leur", "leurs"), ("ouvert", "ouverts"), ("ouverte", "ouverts"), ("lieu", "lieux"), ("commune", "communes"), ("heure", "heures"), ("montée", "monter"), ("montez", "monter"), ("zone", "zones")]


def module(n, f=None): s = importlib.util.spec_from_file_location(n, f or os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def finir():
    """film_pro_finir.py, avec les nombres et les mots de ce film ; le timbre de référence est celui de l'extrait de la voix douce."""
    N = module("film_pro_finir"); N.NOMBRES = {**N.NOMBRES, **NOMBRES}; N.MEMES = MEMES; N.VITE = VITE; N.reference = lambda: {"extrait": (48000, N.finie(*N.M.lit(f"{LECTURES}/extrait_{GRAINE}.wav")))}; return N


def lecteur():
    """film_pro_lire.py, avec la description de la voix douce."""
    P = module("film_pro_lire"); P.L.D["d"] = DOUCE; return P


def reprise(a, sr, n):
    """L'image (0,08 s) où reprendre la lecture de l'extrait : un quart de seconde après son dernier mot, dans le silence."""
    import numpy as np
    e = np.array([np.sqrt((a[i:i + 480] ** 2).mean()) for i in range(0, len(a) - 480, 480)]); fin = (np.flatnonzero(e > e.max() * .03)[-1] + 1) * 480 / sr; return min(n, int((fin + .25) / .08))


if __name__ == "__main__" and sys.argv[1] == "extrait":
    import time, numpy as np, soundfile as sf
    P = lecteur(); os.makedirs(LECTURES, exist_ok=True); t = time.time(); m = P.load(P.L.MODELE); print("modèle chargé", round(time.time() - t), "s", flush=True)
    for g in [int(g) for g in sys.argv[2].split(",")]:
        f = f"{LECTURES}/extrait_{g}.wav"
        if os.path.exists(f): continue
        t = time.time(); C = P.lit(m, EXTRAIT, g, maxi=400); a = P.son(m, C); sf.write(f, a, m.sample_rate, subtype="FLOAT"); np.save(f[:-4] + ".npy", C); print(os.path.basename(f), round(len(a) / m.sample_rate, 2), "s de voix,", len(C), "images, reprise à", reprise(a, m.sample_rate, len(C)), ",", round(time.time() - t), "s de calcul", flush=True); P.mx.clear_cache()


def lectures(): return [f for f in sorted(glob.glob(LECTURES + "/*.wav")) if os.path.exists(f + ".json") and os.path.exists(f[:-4] + ".txt.json")]


if __name__ == "__main__" and sys.argv[1] == "lit":
    import time, numpy as np, soundfile as sf
    P = lecteur(); mx = P.mx; assert GRAINE, "choisir d'abord la lecture de l'extrait"; t = time.time(); m = P.load(P.L.MODELE); print("modèle chargé", round(time.time() - t), "s", flush=True); C0 = np.load(f"{LECTURES}/extrait_{GRAINE}.npy"); R_ = reprise(sf.read(f"{LECTURES}/extrait_{GRAINE}.wav")[0], m.sample_rate, len(C0)); force = C0[:R_]
    for i, g_ in enumerate(sys.argv[4].split("/")):
        Q = g_.split(","); nom = f"{sys.argv[2]}{i + 1}"; texte = " ".join([EXTRAIT] + [NEUVES[q] for q in Q] + ["Voilà."])
        for g in [int(g) for g in sys.argv[3].split(",")]:
            f = f"{LECTURES}/{nom}_{g}.wav"
            if os.path.exists(f): continue
            t = time.time(); C = P.lit(m, texte, g, force, maxi=int(len(texte) * 1.6)); a = P.son(m, C)[R_ * 1920:]; sf.write(f, a, m.sample_rate, subtype="FLOAT"); json.dump({"graine": g, "phrases": [[q, NEUVES[q]] for q in Q], "queue": "Voilà."}, open(f[:-4] + ".txt.json", "w"), ensure_ascii=False)
            print(os.path.basename(f), round(len(a) / m.sample_rate, 2), "s de voix,", round(time.time() - t), "s de calcul", flush=True); mx.clear_cache()


if __name__ == "__main__" and sys.argv[1] == "compare":
    import numpy as np
    N = finir(); M = N.M; E = N.reference(); T = N.timbre(48000, np.concatenate([a for _, a in E.values()])); N.F.PAUSE = N.PAUSE; J = {}
    for f in lectures():
        sr, a, C = N.coupe(f); n = os.path.basename(f)[:-4]; J[n] = {}
        for q, (u, v, dit) in C.items():
            if q == "queue" or q not in NEUVES: continue
            y = N.accelere(N.finie(sr, a[u:v]), N.VITE); x = M.fiche(48000, y, NEUVES[q]); x.update(fini=round(len(y) / 48000, 2), timbre=round(N.ecart(N.timbre(48000, y), T), 1), entendu=dit, juste=dit.split() == N.pareils(NEUVES[q])); J[n][q] = x
    json.dump(J, open(os.path.join(LECTURES, "compare.json"), "w"), ensure_ascii=False, indent=1)
    for q in NEUVES:
        print(f"\n{q} : « {NEUVES[q]} »")
        for n in J:
            if q in J[n]: x = J[n][q]; print(f"  {n:6s} {x['fini']:.2f} s  {x['hauteur']:.0f} Hz [{x['hauteur_10_90'][0]:.0f}-{x['hauteur_10_90'][1]:.0f}]  {x['debit_parole']} syl/s  pauses {x['pauses']}  timbre {x['timbre']}  clics {x['rupture']:.0f}  {'juste' if x['juste'] else 'ENTENDU : ' + x['entendu']}")


if __name__ == "__main__" and sys.argv[1] == "ecrit":
    import numpy as np
    N = finir(); M = N.M; F = N.F; E = N.reference(); t0 = N.timbre(48000, np.concatenate([a for _, a in E.values()])); F.PAUSE = N.PAUSE; O = M.Oreille(); R = np.random.default_rng(1); J = {}; os.makedirs(VOIX, exist_ok=True)
    G = {}
    assert set(CHOIX) == set(NEUVES), set(NEUVES) ^ set(CHOIX)
    for q, n in CHOIX.items():
        f = f"{LECTURES}/{n}.wav"; sr, a, C = N.coupe(f); u, v, _ = C[q]; assert dict(json.load(open(f[:-4] + ".txt.json"))["phrases"])[q] == NEUVES[q], q; x = N.accelere(N.finie(sr, a[u:v]), N.VITE); x = x * min(1, .89 / np.abs(x).max()); F.ecrit(f"{VOIX}/{q}.wav", x)
        sr, x = M.lit(f"{VOIX}/{q}.wav"); m = M.fiche(sr, x, NEUVES[q]); c = np.cumsum(R.standard_normal(len(x))); c -= c.mean(); d = [O(sr, y)[0] for y in (x, x + c / c.std() * x.std() * .25)]
        G[q] = [[round(u / 48000, 3), round(v / 48000, 3), N.forte(x, u / 48000, v / 48000)] for u, v in F.blocs(48000, x, trou=.13)]
        J[q] = dict(lecture=n, fichier=round(len(x) / sr, 3), timbre=round(N.ecart(N.timbre(sr, x), t0), 1), **m, entendu=d[0], entendu_bruit_12dB=d[1], juste=[[w for y in N.net(z) for w in N.pareils(y)] == N.pareils(NEUVES[q]) for z in d]); z = J[q]
        print(f"{q:12s} {n:7s} {z['fichier']:.2f} s | {z['hauteur']:.0f} Hz, {z['debit_parole']} syl/s, pauses {z['pauses']}, timbre {z['timbre']}, clics {z['rupture']} | groupes {G[q]} | {'juste' if z['juste'][0] else 'ENTENDU ' + z['entendu']}{'' if z['juste'][1] else ' ; sous bruit : ' + z['entendu_bruit_12dB']}")
    json.dump(J, open(os.path.join(VOIX, "mesures.json"), "w"), ensure_ascii=False, indent=1); json.dump(G, open(os.path.join(VOIX, "groupes.json"), "w"), ensure_ascii=False)
