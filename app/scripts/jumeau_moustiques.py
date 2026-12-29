"""Le moustique tigre : année où l'ARS a classé chaque commune, cas déclarés au département, gestes publiés.

    .venv/bin/python -I app/scripts/jumeau_moustiques.py             contrôle puis écrit app/site/jumeau/simulation/moustiques.json
    .venv/bin/python -I app/scripts/jumeau_moustiques.py verifier    contrôle seulement, n'écrit rien
    … verifier DOSSIER                                               contrôle d'autres copies des mêmes fichiers

Contrôles écrits avant le calcul. Un seul raté : arrêt, rien n'est écrit.
  1. 24 communes sur 24 avec la même année (ou la même absence) dans la carte de l'ARS et dans sa liste écrite ;
  2. 131 communes dans la région et 52 dans le département, des deux côtés ;
  3. 578 cas importés et 0 cas local, Loire-Atlantique, 2012-2025, toutes les lignes du fichier ;
  4. aucun nombre de cas attaché à une commune ;
  5. ni mot alarmiste ni tiret long dans les textes, chaque geste relié à la page qui le dit.
Écart connu, montré sans arrêter : 54 cas ici de mai à novembre 2025, 64 dans le bilan régional.

Rien n'est modélisé : pas de carte des lieux de ponte (aucun relevé de piège public pour la contrôler), pas de durée de développement par quartier (notre calcul de l'air la nuit a raté ses contrôles).
La carte de l'ARS est un JSON dans du JavaScript : elle est lue comme du texte, jamais exécutée. L'ARS remplace son fichier à chaque mise à jour : garder une copie datée, puis changer LU.
Le dessin app/site/jumeau/simulation/jardin.svg va avec : un groupe par objet, mêmes identifiants que « gestes ».
"""
import glob, html, json, os, re, sys, unicodedata
from collections import Counter

DOSSIER = "data/jumeau/moustiques/"; COMMUNES = "app/site/jumeau/couches/communes.json"; SORTIE = "app/site/jumeau/simulation/moustiques.json"; DESSIN = "app/site/jumeau/simulation/jardin.svg"
LU, ETAT = "2026-12-29", "2026-11-19"; ETAT_ECRIT = "19 novembre 2026"; EPCI = "244400404"
N_REGION, N_DEP, N_IMPORTES, N_LOCAUX, BILAN_2025 = 131, 52, 578, 0, 64
ANNEES = range(2018, 2027)
U_LISTE = "https://www.pays-de-la-loire.ars.sante.fr/moustique-tigre-les-communes-colonisees-en-pays-de-la-loire"
U_CARTE = "https://ars-pdl.fr/statistiques/moustiques/index.html"
U_CAS = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/arboviroses-donnees-declaration-obligatoire/records?where=dep%3D%2244%22&limit=100"
U_BILAN = "https://www.santepubliquefrance.fr/sites/default/files/2026-05/bullreg_arboviroses_bilan2025.pdf"
U_ARS = "https://www.pays-de-la-loire.ars.sante.fr/moustique-tigre-adoptez-les-bons-gestes"
U_NM = "https://metropole.nantes.fr/mes-services-mon-quotidien/moustique-tigre-se-proteger-et-eviter-sa-proliferation"
ECRITURES = {"treilleres": "treillieres"}      # la liste de l'ARS écrit « Treillères » ; la commune, hors métropole, s'appelle Treillières. Le nom seul est corrigé, jamais l'année
INTERDITS = ("invasion", "envahi", "menace", "danger", "fléau", "alerte", "épidémie", "—", "–")


def cle(nom):
    """« Saint-Brévin-les-Pins » et « Saint-Brevin-les-Pins » : même clé."""
    s = unicodedata.normalize("NFD", nom.replace("œ", "oe")); s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z]+", " ", s).strip()


def carte(d):
    """[(code INSEE, nom, département, EPCI, année)] : les attributs seulement, pas les contours de l'ARS."""
    t = open(d + "ars_communes.js", encoding="utf8").read(); j, fin = json.JSONDecoder().raw_decode(t, t.index("{"))
    if t[fin:].strip(" ;\n"): raise SystemExit("la carte de l'ARS a changé de forme")
    return [(p["INSEE_COM"], p["NOM"], p["INSEE_DEP"], p["SIREN_EPCI"], int(p["ANNEE_COL"])) for p in (f["properties"] for f in j["features"])]


def liste(d):
    """La phrase écrite par l'ARS : ({département: {nom: année}}, {département: total annoncé}, total annoncé, date de la page)."""
    t = html.unescape(re.sub(r"<[^>]+>", "", open(d + "ars_liste.html", encoding="utf8").read())); t = re.sub(r"\s+", " ", t)
    total = int(re.search(r"comptabilise (\d+) communes colonisées", t)[1]); noms, annonce = {}, {}
    for dep, n, texte in re.findall(r"en ([A-Z][\w-]+) \((\d+) communes\) : (.*?)(?= ?;? ?en [A-Z][\w-]+ \(\d+ communes\)|\. ?La carte)", t):
        annonce[dep] = int(n); noms[dep] = {}
        for groupe, an in re.findall(r"(.*?) depuis (\d{4})", texte):
            for x in re.split(r",| et ", groupe):
                if x := x.strip(" ;,"):
                    if x in noms[dep]: raise SystemExit("commune écrite deux fois : " + x)
                    noms[dep][x] = int(an)
    return noms, annonce, total, ETAT_ECRIT in t


def cas(d):
    """Les lignes du département, page par page, sans doublon."""
    p = [json.load(open(f, encoding="utf8")) for f in sorted(glob.glob(d + "arbo44_*.json"))]; r = [x for q in p for x in q["results"]]
    cles = {(x["mois"], x["arbo"]) for x in r}; attendu = {(f"{a}-{m:02}", b) for a in range(2012, 2026) for m in range(1, 13) for b in ("Dengue", "Chikungunya", "Zika")}
    entier = len(r) == len(cles) == p[0]["total_count"] and cles == attendu and all(x["dep"] == "44" for x in r)
    return r, entier


def enumere(noms): return noms[0] if len(noms) == 1 else ", ".join(noms[:-1]) + " et " + noms[-1]


def gestes():
    """Ce que disent les deux pages, lues le 29 décembre 2026. « plus » vient des mêmes pages."""
    semaine = [U_ARS, "ARS : au moins une fois par semaine"]; sable = [U_ARS, "ARS : au moins une fois par semaine, ou du sable"]; cinq = [U_NM, "Nantes Métropole : tous les 5 jours"]; ranger = [U_NM, "Nantes Métropole : à ranger"]
    return [
        {"id": "coupelle", "nom": "La coupelle", "geste": "Videz-la souvent, ou remplissez-la de sable.", "plus": "Le sable garde l'humidité au pied de la plante, sans laisser d'eau.", "dit_par": [sable, cinq]},
        {"id": "gamelle", "nom": "La gamelle", "geste": "Videz-la souvent.", "plus": "L'ARS cite aussi les caisses et les poubelles sans couvercle.", "dit_par": [semaine, cinq]},
        {"id": "seau", "nom": "Le seau", "geste": "Videz-le, puis rangez-le.", "plus": "Même geste pour les jouets et les pieds de parasol.", "dit_par": [semaine, ranger]},
        {"id": "arrosoir", "nom": "L'arrosoir", "geste": "Videz-le, puis rangez-le.", "plus": "Un bouchon rempli d'eau peut suffire pour pondre.", "dit_par": [semaine, ranger]},
        {"id": "recuperateur", "nom": "Le récupérateur d'eau", "geste": "Couvrez-le entièrement.", "plus": "Un couvercle bien fermé ou une moustiquaire.", "dit_par": [[U_ARS, "ARS"], [U_NM, "Nantes Métropole"]]},
        {"id": "gouttiere", "nom": "La gouttière", "geste": "Nettoyez-la si elle est bouchée.", "plus": "L'eau de pluie doit pouvoir s'écouler.", "dit_par": [[U_ARS, "ARS : vérifier l'écoulement"], [U_NM, "Nantes Métropole : nettoyer"]]},
        {"id": "siphon", "nom": "Le siphon de la terrasse", "geste": "Vérifiez que l'eau s'écoule bien.", "plus": "Même geste pour les caniveaux et les terrasses.", "dit_par": [[U_ARS, "ARS"]]},
    ]


def construit(d):
    C = json.load(open(COMMUNES, encoding="utf8"))["communes"]; K = carte(d); L, annonce, total, datee = liste(d); R, entier = cas(d)
    dep = {x[0]: x[4] for x in K if x[2] == "44"}; ecrit = {ECRITURES.get(cle(n), cle(n)): a for n, a in L["Loire-Atlantique"].items()}
    comm = {c["code"]: dep.get(c["code"]) for c in C}; noms = {c["code"]: c["nom"] for c in C}
    pareil = [k for k in comm if comm[k] == ecrit.get(cle(noms[k]))]
    dep_pareil = {cle(x[1]): x[4] for x in K if x[2] == "44"} == ecrit
    metro_epci = {x[0] for x in K if x[3] == EPCI} == {k for k, a in comm.items() if a}
    n_carte, n_liste = len(K), sum(map(len, L.values()))
    imp, loc = sum(x["nbcas_imp"] for x in R), sum(x["nbcas_autoch"] for x in R)
    ete25 = sum(x["nbcas_imp"] for x in R if "2025-05" <= x["mois"] <= "2025-11")
    par_an = Counter(); [par_an.update({x["mois"][:4]: x["nbcas_imp"]}) for x in R]; par_mal = Counter(); [par_mal.update({x["arbo"]: x["nbcas_imp"]}) for x in R]
    m, dp = Counter(a for a in comm.values() if a), Counter(dep.values()); classees = sum(m.values()); reste = sorted(noms[k] for k, a in comm.items() if a is None)

    annees = {}
    for a in ANNEES:
        n = sum(v for k, v in m.items() if k <= a); nouv = sorted(noms[k] for k, x in comm.items() if x == a)
        t = "Aucune commune classée." if not n else f"{n} commune{'s' if n > 1 else ''} classée{'s' if n > 1 else ''} sur {len(comm)}{f' au {ETAT_ECRIT}' if a == ANNEES[-1] else ''}."
        annees[str(a)] = t + (f" Cette année-là : {enumere(nouv)}." if nouv else " Pas de nouvelle commune cette année-là." if n else "")

    verdicts = [
        (len(comm) == len(pareil) == 24 and dep_pareil and metro_epci and datee, "La carte et la liste écrite de l'ARS disent-elles la même année ?", f"Oui pour {len(pareil)} communes sur {len(comm)} : {classees} ont la même année, {len(reste)} sont absentes des deux. Les {len(ecrit)} communes classées du département concordent aussi."),
        (n_carte == n_liste == total == N_REGION and len(dep) == len(ecrit) == annonce["Loire-Atlantique"] == N_DEP and all(len(L[k]) == v for k, v in annonce.items()), "Retrouve-t-on les totaux annoncés ?", f"Oui : {n_carte} communes dans la région, {len(dep)} en Loire-Atlantique."),
        (entier and imp == N_IMPORTES and loc == N_LOCAUX, "A-t-on lu toutes les lignes du fichier des cas ?", f"Oui : {len(R)} lignes sur 504, {imp} cas importés et {loc} cas local de 2012 à 2025. Un cas jamais déclaré n'y est pas."),
    ]
    j = {
        "lu_le": LU, "etat_au": ETAT, "communes": comm,
        "par_an": {"metropole": {str(a): m[a] for a in ANNEES}, "departement": {str(a): dp[a] for a in ANNEES}},
        "totaux": {"metropole": classees, "metropole_sur": len(comm), "departement": len(dep), "region": n_carte},
        "cas": {"lieu": "Loire-Atlantique", "debut": 2012, "fin": 2025, "importes": {str(a): par_an[str(a)] for a in range(2012, 2026)}, "importes_total": imp, "par_maladie": dict(sorted(par_mal.items())), "locaux_total": loc},
        "phrases": {
            "titre": "Moustique tigre", "resume": f"Au {ETAT_ECRIT}, l'ARS a classé {classees} communes de la métropole sur {len(comm)}.",
            "sous_carte": "Année où l'ARS a classé la commune. Le moustique a pu arriver avant, et il n'est pas forcément partout dans la commune.",
            "annees": annees, "classee": "Classée par l'ARS en {annee}.", "non_classee": f"Pas encore classée au {ETAT_ECRIT}. Cela ne veut pas dire « sans moustique ».",
            "hausse_2026": f"En 2026, jusqu'au 19 novembre, l'ARS a classé {dp[2026]} communes du département, dont {m[2026]} de la métropole. En 2025, c'était {dp[2025]}, dont {m[2025]} de la métropole. Cette hausse peut venir du moustique, mais aussi d'une recherche plus poussée. Ces données ne permettent pas de le savoir.",
            "cas": f"En Loire-Atlantique, de 2012 à 2025, {imp} cas de dengue, de chikungunya ou de Zika ont été déclarés. Tous sont notés comme importés : la personne a attrapé la maladie ailleurs. Aucun cas attrapé sur place n'a été déclaré.",
            "cas_note": "Ces nombres suivent les voyages et la situation dans d'autres régions du monde, pas les moustiques d'ici. Ils existent pour le département, pas par commune. L'année 2026 n'y est pas encore.",
            "transmission": "D'après l'ARS, le moustique tigre n'est pas porteur de ces virus par lui-même. Il doit d'abord piquer une personne qui en est atteinte.",
            "jardin": "Touchez les petites eaux du jardin : un geste pour chacune.", "jardin_note": "Jardin imaginaire, pas une adresse réelle.",
            "pourquoi": "Le moustique tigre pond dans de petites eaux qui ne bougent pas. D'après l'ARS, il vit dans un rayon de 150 mètres environ autour de l'endroit où il est né. Ces gestes sont donc utiles, chez soi et chez les voisins.",
            "limite_gestes": "D'après Nantes Métropole, on ne peut pas le faire disparaître. Ces gestes servent à en limiter le nombre.", "tout_fait": "Les sept petites eaux du dessin sont traitées. Dans un vrai jardin, c'est à refaire chaque semaine et à vérifier après la pluie.",
        },
        "gestes": gestes(),
        "preuves": {
            "resume": "Des années de classement et des cas déclarés, repris tels quels. Rien n'est calculé par un modèle.",
            "controles": [["ok" if v else "rate", q, r] for v, q, r in verdicts] + [
                ["ok", "Un nombre de cas est-il attaché à une commune ?", "Non. Les cas ne sont publiés que pour le département."],
                ["compare", "Le bilan régional de 2025 donne-t-il le même nombre de cas ?", f"Non : {ete25} cas ici de mai à novembre 2025, {BILAN_2025} dans le bilan. Nous ne savons pas pourquoi."]],
            "mesure": "l'année de classement, décidée par l'ARS d'après ses relevés ; les cas déclarés à Santé publique France.",
            "calcule": "seulement des additions par année.",
            "suppose": "rien sur la carte. Le jardin est un dessin.",
            "limites": ["Toute la commune est classée, même si le moustique n'a été vu que dans un secteur.", "L'année de classement n'est pas celle du premier moustique.", "Le nombre de moustiques n'est publié nulle part, à notre connaissance.",
                        "Pas de carte des lieux de ponte : sans relevés de pièges publics, nous ne pourrions pas la contrôler.", "Pas de lien avec les quartiers chauds : notre calcul de l'air la nuit a raté ses contrôles."],
            "sources": [[U_LISTE, f"ARS Pays de la Loire, liste des communes, page du {ETAT_ECRIT}"], [U_CARTE, "ARS Pays de la Loire, carte des communes"], [U_CAS, "Santé publique France, déclarations obligatoires (Odissé), données brutes, Licence Ouverte 2.0"], [U_BILAN, "Santé publique France, bilan régional 2025"],
                        [U_ARS, "ARS Pays de la Loire, les bons gestes, page du 29 juillet 2025"], [U_NM, "Nantes Métropole, moustique tigre, page du 30 septembre 2026"]],
            "version": "Pages et données lues le 29 décembre 2026.",
        },
    }
    return j, verdicts


def textes(x): return [x] if isinstance(x, str) else [t for y in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else ()) for t in textes(y)]


def tient(j):
    """Contrôles 4 et 5, sur ce qui sera publié."""
    texte = json.dumps(j, ensure_ascii=False).lower(); ids = [g["id"] for g in j["gestes"]]; f = []
    if not all(re.fullmatch(r"44\d{3}", k) and (v is None or v in ANNEES) for k, v in j["communes"].items()): f.append("autre chose qu'une année attaché à une commune")
    if set(j["cas"]) & set(j["communes"]) or re.search(r"44\d{3}", json.dumps({k: v for k, v in j.items() if k != "communes"})): f.append("un code de commune ailleurs que dans « communes »")
    noms = [c["nom"] for c in json.load(open(COMMUNES, encoding="utf8"))["communes"]]; phrases = [p for t in textes(j) for p in re.split(r"(?<=[.?!]) ", t) if re.search(r"\bcas\b", p)]
    f += [f"une commune nommée avec des cas : {n}" for n in noms for p in phrases if re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", p)]
    f += ["mot interdit : " + x for x in INTERDITS if x in texte]
    f += ["geste sans page : " + g["id"] for g in j["gestes"] if not g["dit_par"] or any(u not in (U_ARS, U_NM) for u, _ in g["dit_par"])]
    if os.path.exists(DESSIN):
        s = open(DESSIN, encoding="utf8").read(); f += ["absent du dessin : " + i for i in ids if s.count(f'id="{i}"') != 1]
    else: f.append("dessin absent")
    return f


if __name__ == "__main__":
    mot = sys.argv[1] if len(sys.argv) > 1 else "ecrire"
    if mot not in ("ecrire", "verifier") or (mot == "ecrire" and len(sys.argv) > 2): raise SystemExit(__doc__)
    j, verdicts = construit(os.path.join(sys.argv[2], "") if len(sys.argv) > 2 else DOSSIER)
    for v, q, r in verdicts: print("réussi" if v else "RATÉ  ", q, r if v else "")
    fautes = tient(j); print("réussi" if not fautes else "RATÉ  ", "Textes, gestes, dessin, aucun cas par commune", "; ".join(fautes))
    if fautes or not all(v for v, _, _ in verdicts): raise SystemExit("Arrêt : rien n'est écrit.")
    s = json.dumps(j, ensure_ascii=False, separators=(",", ":")); n = len(s.encode())
    if n >= 12000: raise SystemExit(f"Arrêt : {n} octets, 12 000 permis.")
    if mot == "ecrire": open(SORTIE, "w", encoding="utf8").write(s)
    print(n, "octets", SORTIE if mot == "ecrire" else "(rien écrit)")
