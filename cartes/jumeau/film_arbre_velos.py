"""L'historique des vélos comptés à Nantes, pour le film « du platane à la métropole » (film_arbre.py) : une valeur par mois depuis janvier 2020.

  python3 -I cartes/jumeau/film_arbre_velos.py lire      interroge le portail ouvert de Nantes Métropole (quelques kilo-octets) → data/jumeau/atelier/film2/velos/mois.json
  python3 -I cartes/jumeau/film_arbre_velos.py ecrire    → cartes/jumeau/film_arbre_velos.json, que le montage dessine

Ce que mesure la série : le nombre de vélos comptés par jour, en moyenne sur le mois, additionné sur les compteurs qui ont compté chaque mois sans interruption depuis janvier 2020.
Un compteur ajouté en cours de route ferait monter le total sans qu'il passe plus de vélos : on ne garde donc que ceux qui sont là depuis le début.
Pièges de la source (les mêmes que app/scripts/jumeau_journees.py) : « probabilite_presence_anomalie » = Forte veut dire compteur en panne, ces jours sont retirés ; un mois compte s'il lui reste au moins 20 jours ; deux compteurs sont écartés (tests/simulation/journees.json).
Source : Nantes Métropole, comptages vélo heure par heure (ODbL). Des comptages par lieu, rien d'individuel. Client sans nom : rien sur nous ne part.
"""
import collections, datetime, json, os, sys, time, urllib.parse, urllib.request
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(os.path.dirname(ICI)); BRUT = os.path.join(RACINE, "data", "jumeau", "atelier", "film2", "velos", "mois.json"); SORTIE = os.path.join(ICI, "film_arbre_velos.json")
NM = "https://data.nantesmetropole.fr"; JEU = "244400404_comptages-velo-nantes-metropole"; DEBUT = 2020; JOURS_MIN = 20


def lit(**k):
    u = f"{NM}/api/explore/v2.1/catalog/datasets/{JEU}/records?" + urllib.parse.urlencode(k)
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "client-python"}), timeout=90))["results"]
        except Exception as e: err = e; time.sleep(3)
    raise err


def lire():
    T = []; fin = datetime.date.today().year
    for a in range(DEBUT, fin + 1):
        r = lit(select="boucle_num, sum(total) as velos, count(*) as jours", where=f"jour>=date'{a}-01-01' and jour<date'{a + 1}-01-01' and (probabilite_presence_anomalie is null or probabilite_presence_anomalie!='Forte')", group_by="boucle_num, month(jour) as mois", limit=2000)
        T += [[a, x["mois"], x["boucle_num"], x["velos"], x["jours"]] for x in r]; print(a, len(r), "lignes", flush=True)
    os.makedirs(os.path.dirname(BRUT), exist_ok=True); json.dump({"lu": datetime.date.today().isoformat(), "source": f"{NM}/explore/dataset/{JEU}/", "quoi": "par année, mois et compteur : vélos comptés et nombre de jours sans anomalie forte", "lignes": T}, open(BRUT, "w"))


def ecrire():
    B = json.load(open(BRUT)); HORS = {int(b) for b in json.load(open(os.path.join(RACINE, "tests", "simulation", "journees.json")))["reference"]["boucles_exclues"]}; M = collections.defaultdict(dict)
    for a, m, b, v, j in B["lignes"]:
        if j >= JOURS_MIN and b not in HORS: M[b][(a, m)] = v / j
    fin = max(a for a, *_ in B["lignes"]); mois = [(a, m) for a in range(DEBUT, fin + 1) for m in range(1, 13)]; C = sorted(b for b in M if all(k in M[b] for k in mois)); S = [round(sum(M[b][k] for b in C)) for k in mois]
    json.dump({"lu": B["lu"], "source": B["source"], "quoi": f"vélos comptés par jour, en moyenne sur le mois, additionnés sur les {len(C)} compteurs qui ont compté chaque mois depuis janvier {DEBUT}", "de": [DEBUT, 1], "compteurs": C, "par_jour": S}, open(SORTIE, "w"), ensure_ascii=False, indent=1)
    for i in range(0, len(S), 12): print(DEBUT + i // 12, S[i:i + 12], "moyenne", round(sum(S[i:i + 12]) / 12))
    print(len(C), "compteurs")


if __name__ == "__main__": {"lire": lire, "ecrire": ecrire}[sys.argv[1]]()
