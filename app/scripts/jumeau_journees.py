"""Les journées à rejouer du jumeau : ce que la ville a mesuré un jour marquant, à côté d'un jour ordinaire (critères : tests/simulation/journees.json, écrits avant le calcul).

    .venv/bin/python -I app/scripts/jumeau_journees.py lire        interroge les portails ouverts, garde les réponses dans data/jumeau/simulation/journees/
    .venv/bin/python -I app/scripts/jumeau_journees.py controles   les contrôles annoncés : témoins, dates à l'aveugle, double calcul
    .venv/bin/python -I app/scripts/jumeau_journees.py ecrire      → app/site/jumeau/simulation/journees.json

Rien n'est simulé ici : des comptages publiés, lus tels quels. Pièges des sources, vérifiés le 29 décembre 2026 :
  vélos       heure locale ; « probabilite_presence_anomalie » = Forte veut dire compteur en panne, pas zéro vélo
  parkings    horodatage en UTC vrai ; un compteur peut dériver sous zéro ; il faut additionner tous les types d'usager
  électricité MW au quart d'heure, « heures » en heure locale ; pas corrigée de la température
Données : Nantes Métropole (ODbL), RTE et ODRÉ, Météo-France (Licence Ouverte 2.0). Des comptages par lieu et par heure, rien d'individuel.
"""
import csv, gzip, json, os, random, statistics as st, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

D = "data/jumeau/simulation/journees/"; S = "app/site/jumeau/simulation/journees.json"; VENT = "data/jumeau/brut/vent/"
NM, RTE = "https://data.nantesmetropole.fr", "https://odre.opendatasoft.com"; PARIS = ZoneInfo("Europe/Paris"); P = "244400404_"; O = (354500., 6688350.)
VELO, BOUCLES = P + "comptages-velo-nantes-metropole", P + "comptages-velo-nantes-metropole-boucles-comptage"
PARKINGS = [(2020, 2022, P + "parkings-publics-nantes-statistiques-occupation-2020"), (2023, 2025, P + "parkings-publics-nantes-statistiques-occupation-2023-2025")]
RELAIS = [(2020, 2022, P + "parcs-relais-nantes-metropole-statistiques-occupation-2020"), (2023, 2024, P + "parcs-relais-nantes-metropole-statistiques-occupation-2023")]
C = json.load(open("tests/simulation/journees.json")); JOURS = C["journees"]; EXCLUS = [tuple(map(date.fromisoformat, q)) for q in C["reference"]["periodes_exclues"]]; FERIES = set(C["reference"]["feries"]); HORS = set(C["reference"]["boucles_exclues"])


def lit(b, jeu, **k):
    """Une page de l'API, avec trois essais. Client sans nom : rien sur nous ne part."""
    u = f"{b}/api/explore/v2.1/catalog/datasets/{jeu}/records?" + urllib.parse.urlencode(k)
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "client-python"}), timeout=60))["results"]
        except Exception as e:
            if i == 2: raise RuntimeError(f"{jeu} : {e}")
            time.sleep(2 + 3 * i)


def cache(nom, f):
    c = D + nom + ".json"
    if os.path.exists(c): return json.load(open(c))
    r = f(); os.makedirs(D, exist_ok=True); json.dump(r, open(c, "w"), ensure_ascii=False); return r


def statut():
    """Vacances de la zone B, jour par jour, d'après le jeu des vélos."""
    return cache("statut", lambda: {str(r["jour"])[:10]: r["vacances_zone_b"] or "Hors Vacances" for a in range(2020, 2026) for r in lit(NM, VELO, select="jour,vacances_zone_b", where=f"jour>=date'{a}-01-01' and jour<date'{a + 1}-01-01'", group_by="jour,vacances_zone_b", limit=1000)})


def references(j, T, n=8):
    """Les n jours comparables les plus proches : même jour de la semaine, même étiquette de vacances (critères, « reference »)."""
    q = date.fromisoformat(j["date"]); s = T.get(j["date"], "Hors Vacances"); prises = {k["date"] for k in JOURS}; e = [date.fromisoformat(x) for x in j.get("entre", [])]; r = []
    for k in range(1, 57):
        for g in (-1, 1):
            d = q + timedelta(7 * k * g); i = d.isoformat()
            if g > 0 and j.get("avant") or d < date(2020, 1, 6) or i in prises or i in FERIES or T.get(i) != s: continue
            if not e[0] <= d <= e[1] if e else any(a <= d <= b for a, b in EXCLUS): continue
            if len(r) < n: r.append(i)
    return sorted(r)


def velo(i):
    H = [f"{h:02d}" for h in range(24)]
    return cache("velo_" + i, lambda: {str(r["boucle_num"]): None if r["probabilite_presence_anomalie"] == "Forte" or str(r["boucle_num"]) in HORS or any((r[h] or 0) < 0 for h in H) else [r[h] for h in H] for r in lit(NM, VELO, where=f"jour=date'{i}'", limit=100)})


def garees(i, L, nom):
    """Véhicules présents dans chaque parking, par heure locale, tous types d'usager confondus."""
    def f():
        jeu = next((x for d, e, x in L if d <= int(i[:4]) <= e), None); d = date.fromisoformat(i); u = [datetime(q.year, q.month, q.day, tzinfo=PARIS).astimezone(timezone.utc) for q in (d, d + timedelta(1))]; R = {}
        if not jeu: return {}
        for r in lit(NM, jeu, select="horodatage,idobj,sum(occupation_nb_vehicules) as n", where=f"horodatage>=date'{u[0]:%Y-%m-%dT%H:%M:%SZ}' and horodatage<date'{u[1]:%Y-%m-%dT%H:%M:%SZ}'", group_by="horodatage,idobj", limit=2000):
            if r["idobj"] and r["n"] is not None: R.setdefault(str(r["idobj"]), [None] * 24)[datetime.fromisoformat(r["horodatage"]).astimezone(PARIS).hour] = max(0, r["n"])
        return R
    return cache(f"{nom}_{i}", f)


def elec(i):
    def f():
        H = [[] for _ in range(24)]; L = [(r["heures"], r["consommation"]) for r in lit(RTE, "eco2mix-metropoles-tr", select="heures,consommation", where=f"libelle_metropole='Nantes Métropole' and date='{i}'", order_by="date_heure", limit=100) if r["consommation"]]
        if len(L) < 88 or any(abs(b[1] / a[1] - 1) > .2 for a, b in zip(L, L[1:])): return None
        for h, v in L: H[int(h[:2])].append(v)
        return [round(sum(h) / len(h), 1) if h else None for h in H]
    return cache("elec_" + i, f)


LECTEURS = {"velo": velo, "parking": lambda i: garees(i, PARKINGS, "parking"), "relais": lambda i: garees(i, RELAIS, "relais"), "elec": lambda i: {"elec": elec(i)}}


def meteo():
    """Température, pluie, vent moyen, rafale, direction et ciel à l'aéroport ; pluie de Nantes-Ville. Heure par heure, en heure locale."""
    # RR1 et FXI décrivent l'heure qui finit au relevé : la tranche « de 13 h à 14 h » prend le relevé de 14 h. Ciel non observé : déduit des minutes de soleil (INS), sinon le dernier connu.
    M, V, vu = {}, {}, 8.
    for r in csv.DictReader(gzip.open(VENT + "H_44_previous-2020-2024.csv.gz", "rt", encoding="utf8"), delimiter=";"):
        s = r["NUM_POSTE"].strip()
        if s not in ("44020001", "44109012"): continue
        t = datetime.strptime(r["AAAAMMJJHH"], "%Y%m%d%H").replace(tzinfo=timezone.utc).astimezone(PARIS); v = lambda c: float(r[c]) if (r.get(c) or "").strip() else None; k = (t.date().isoformat(), t.hour); u = t - timedelta(hours=1); av = (u.date().isoformat(), u.hour)
        if s != "44020001": V[av] = v("RR1"); continue
        n = v("N"); n = n if n is not None else round(8 * (1 - v("INS") / 60), 1) if v("INS") is not None and 9 <= t.hour <= 17 else vu; vu = n; q = M.setdefault(k, [None] * 6); q[0], q[2], q[4], q[5] = v("T"), v("FF"), v("DD"), n; p = M.setdefault(av, [None] * 6); p[1], p[3] = v("RR1"), v("FXI")
    return M, V


med = lambda l: st.median(l) if l else None
def bande(j, R, f):
    """{lieu: (ce jour-là, [jours ordinaires])}, selon la règle des critères."""
    A, B, o = f(j), [f(i) for i in R], {}; fige = lambda v: bool(v) and max(x or 0 for x in v) > 0 and len({x for x in v if x is not None}) == 1      # la même valeur toute la journée : compteur bloqué (règle ajoutée après la relecture)
    if len(R) < 5: return o
    for k, v in A.items():
        if not v or sum(x is None for x in v) > 1 or fige(v): continue
        r = [b[k] for b in B if b.get(k) and sum(x is None for x in b[k]) <= 1 and not fige(b[k])]
        if len(r) < min(6, len(R)): continue
        m = [med([q[h] for q in r if q[h] is not None]) or 0 for h in range(24)]      # une heure sans mesure n'est pas un zéro : chez un jour ordinaire, la médiane des autres ; ce jour-là, elle reste vide
        o[k] = (v, [[m[h] if x is None else x for h, x in enumerate(q)] for q in r])
    return o


def resume(i, R):
    """Total d'une journée et étendue de ses jours de référence, sur les mêmes lieux : pour chaque lieu, ses jours mesurés ; un jour où un lieu manque prend la médiane du lieu."""
    out = {}
    for nom, f in LECTEURS.items():
        A, B = f(i), [f(q) for q in R]; o = bande(i, R, f)
        if not o: out[nom] = None; continue
        plein = lambda k, q: sum(x for x, y in zip(q, o[k][0]) if y is not None)      # seulement les heures mesurées ce jour-là
        def ordinaire(k, b):
            if not b.get(k) or sum(x is None for x in b[k]) > 1: return med([plein(k, x) for x in o[k][1]])
            return plein(k, [med([q[h] for q in o[k][1]]) if x is None else x for h, x in enumerate(b[k])])
        T = sum(plein(k, o[k][0]) for k in o); ref = [sum(ordinaire(k, b) for k in o) for b in B]; m = med(ref)
        out[nom] = {"lieux": len(o), "jour": round(T), "ordinaires": [round(x) for x in ref], "ecart": round(100 * (T / m - 1), 1) if m else None, "hors": not min(ref) <= T <= max(ref)}
    return out


def ecart(j, mesure, heure, T):
    """L'écart (en %) d'une mesure avec sa médiane ordinaire, à une heure ou sur la journée."""
    o = bande(j["date"], references(j, T), LECTEURS[mesure]).values(); H = range(24) if heure is None else [heure]
    a, b = sum(v[h] for v, _ in o for h in H if v[h] is not None), sum(med([x[h] for x in r]) for v, r in o for h in H if v[h] is not None); return round(100 * (a / b - 1), 1) if b else None


def temoins(T):
    L = [i for i in sorted(T) if "2021-09-01" <= i <= "2024-11-30" and i not in FERIES and T[i] == "Hors Vacances" and i not in {j["date"] for j in JOURS}]; return sorted(random.Random(C["temoins"]["graine"]).sample(L, C["temoins"]["nombre"]))


def lire():
    T = statut(); L = sorted({i for j in [*JOURS, *({"date": i} for i in temoins(T)), *C["controles"]["aveugle"]] for i in (j["date"], *references(j, T))}); print(len(L), "jours", flush=True)
    with ThreadPoolExecutor(4) as f: list(f.map(lambda q: LECTEURS[q[1]](q[0]), [(i, g) for i in L for g in LECTEURS]))


def controles():
    T = statut(); r = {"journees": {}, "temoins": {}, "aveugle": [], "double": []}; court = lambda q: json.dumps({k: v and [v["ecart"], "À PART" if v["hors"] else "", v["lieux"], len(v["ordinaires"])] for k, v in q.items()}, ensure_ascii=False)
    for j in JOURS: r["journees"][j["cle"]] = resume(j["date"], references(j, T)); print(j["cle"], court(r["journees"][j["cle"]]))
    for i in temoins(T): r["temoins"][i] = resume(i, references({"date": i}, T)); print(i, court(r["temoins"][i]))
    r["bilan_temoins"] = {m: [sum(bool(q[m] and q[m]["hors"]) for q in r["temoins"].values()), sum(bool(q[m]) for q in r["temoins"].values())] for m in LECTEURS}; print("à part :", r["bilan_temoins"])
    for q in C["controles"]["aveugle"]: e = ecart(q, q["mesure"], q["heure"], T); r["aveugle"].append({**q, "ecart": e, "ok": e is not None and e / q["attendu"] >= 1}); print(q["nom"], "· annoncé", q["attendu"], "· lu", e)
    for q in C["controles"]["double"]: e = ecart(next(j for j in JOURS if j["cle"] == q["cle"]), q["mesure"], q["heure"], T); r["double"].append({**q, "nous": e, "ok": e is not None and abs(e - q["ecart"]) <= 10}); print(q["cle"], q["mesure"], q["heure"], q["ecart"], "· nous", e)
    json.dump(r, open(D + "controles.json", "w"), ensure_ascii=False, indent=1)


MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(); SEM = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
def dit(i, an=True): d = date.fromisoformat(i); return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]}" + (f" {d.year}" if an else "")
FETE, METEO, NMX = "https://www.universalis.fr/evenement/1er-31-mars-2020-lutte-contre-l-epidemie-de-covid-19/", "https://www.meteo-paris.com/", "https://metropole.nantes.fr/actualites/"; AIR = "https://airpl.org/sites/default/files/2021-11/Air-Pays-de-la-Loire---note-impact-confinement-sur-QA.pdf"; CHEVIRE = "https://www.ici.fr/infos/meteo/tempete-caetano-les-ponts-de-chevire-et-de-saint-nazaire-sont-interdits-a-la-circulation-2957773"; BICLOO, EUROSTAT = "https://data.nantesmetropole.fr/explore/dataset/244400404_trajets-biclooplus-nantes-metropole/", "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/avia_paoa?format=JSON&freq=M&rep_airp=FR_LFRS&sinceTimePeriod=2019-01&untilTimePeriod=2020-12&tra_cov=TOTAL&schedule=TOTAL"; MARCHES = "https://www.maire-info.com/coronavirus/les-marches-couverts-ou-en-plein-air-interdits-sauf-demande-derogation-du-maire-article-24026"
COVID = ["La France se confine pour freiner l'épidémie de Covid-19. Fin mars 2020, plus de 3 500 personnes en étaient déjà mortes à l'hôpital, en France.", FETE]; CONTEXTE = {"confinement": COVID, "semaine": COVID}
# [heure ou null, le fait, sa source]. Seulement des pages lues ; ce qui n'est qu'une annonce le dit.
FAITS = {
    "confinement": [[0, "bars, restaurants et écoles sont déjà fermés. Le confinement a été annoncé la veille au soir.", FETE], [11, "il reste une heure avant le confinement. Il y a plus de vélos qu'un mardi ordinaire. Les compteurs ne disent pas pourquoi.", None], [12, "le premier confinement commence. On ne sort plus sans attestation.", NMX + "mars-2020-nantes-se-confine"], [14, "il passe deux fois et demie moins de vélos qu'un mardi ordinaire. Les parkings, eux, étaient déjà à moitié moins remplis avant midi.", None],
        [None, "Les premiers jours, le trafic routier baisse de 74 % par rapport à un jour ouvrable moyen, d'après 150 points de comptage. Des comptages de voitures heure par heure existent pour 2020 (Avatar, du Cerema), mais nous n'avons pas encore le droit de les publier.", AIR], [None, "L'air ne change pas partout d'un coup. La première semaine, loin des grands axes, les mesures ne montrent pas de baisse, car le temps calme retenait la pollution. Au bord du boulevard Victor-Hugo, elle se voit à partir du 20 mars.", AIR],
        [None, "Les vélos en libre-service Bicloo font 757 trajets ce jour-là. Un mardi ordinaire du début de 2020, c'est 3 101 trajets.", BICLOO], [None, "Le ciel se vide le mois suivant. L'aéroport compte 98 passagers en avril 2020, sur tout le mois. En avril 2019, il en comptait 689 516.", EUROSTAT]],
    "semaine": [[0, "les marchés alimentaires de Nantes ferment ce jour-là, sur décision du gouvernement.", "https://www.lebonbon.fr/nantes/news/coronavirus-tous-les-marches-alimentaires-nantais-fermes-jusqu-a-nouvel-ordre/"], [8, "l'heure de pointe existe encore, mais six fois plus basse qu'un mardi ordinaire.", None], [None, "Annoncé la veille au soir, publié ce matin-là : la promenade et le sport sont limités à une heure par jour, à moins d'un kilomètre de chez soi.", MARCHES]],
    "neige": [[0, "il gèle depuis la veille au soir. Il fait froid depuis le 8 février, et l'électricité monte depuis ce jour-là.", None], [12, "la neige arrive en milieu de journée, par environ −2 °C. Il en tombe 2 à 3 cm, et les bus s'arrêtent un temps. L'aéroport ne signale de la neige qu'à midi ; nous ne savons pas quand elle a cessé en ville.", METEO + "actualites/nouvel-episode-de-neige-verglas-ce-12-fevrier-notamment-sur-rhone-alpes"], [18, "couvre-feu, comme tous les soirs à cette période.", "https://www.vie-publique.fr/en-bref/277391-covid-19-couvre-feu-18-heures-partir-du-16-janvier"]],
    "pluie": [[13, "la pluie s'installe, et ne s'arrête que le lendemain matin.", "https://donneespubliques.meteofrance.fr/donnees_libres/bulletins/BCMR/BCMR_12_202110.pdf"], [23, "le plus fort arrive après minuit, hors de cette journée : 45 mm entre minuit et 3 h à l'aéroport.", None], [None, "102 mm en 24 heures à Nantes-Ville, un record. Les inondations restent limitées.", METEO + "chronique/annee/2021_4"]],
    "coupe": [[21, "la finale se joue à Saint-Denis. À Nantes, les parkings sont déjà plus remplis qu'un samedi ordinaire.", None], [23, "Nantes a battu Nice 1 à 0. Il passe deux fois plus de vélos que d'habitude.", "https://www.tendanceouest.com/actualite-397552-coupe-de-france-la-belle-soiree-de-nantes"]],
    "chaleur": [[8, "le matin, les vélos sont un peu moins nombreux que d'habitude.", None], [15, "près de moitié moins de vélos qu'un lundi d'été.", None], [17, "il fait 41,8 °C à l'aéroport. Le maximum du jour, 42,0 °C, était alors un record. Il a été battu le 24 juin 2026, avec 42,2 °C.", NMX + "pourquoi-la-ville-doit-elle-s-adapter-aux-fortes-chaleurs"]],
    "orage": [[0, "il pleut déjà par moments dans la journée.", None], [20, "40 mm tombent à Nantes-Ville entre 20 h 30 et 21 h. Le centre est inondé.", METEO + "actualites/vigilance-rouge-importantes-crues-causees-par-des-orages-diluviens"], [None, "Le périphérique Est est fermé dans les deux sens. Trois parcs, une école et des gymnases ferment.", NMX + "intemperies-comment-declarer-votre-sinistre"], [None, "L'orage est très local : 7 mm à l'aéroport entre 19 h et 21 h, contre 40 mm à Nantes-Ville entre 20 h et 21 h. La pluie affichée ici est celle de Nantes-Ville.", None]],
    "caetano": [[0, "vigilance orange pour le vent, toute la journée.", NMX + "direct-tempete-caetano-le-point-sur-la-situation-a-nantes"], [14, "le pont de Cheviré ferme, jusqu'à un peu avant 18 h. La plus forte rafale du jour atteint 121 km/h à l'aéroport.", CHEVIRE], [20, "les parkings sont bien moins remplis que d'habitude.", None], [22, "il fait 1,4 °C, contre 13,9 °C à 13 h.", None], [None, "Le marché de Noël ferme aussi. L'heure n'est pas donnée.", NMX + "direct-tempete-caetano-le-point-sur-la-situation-a-nantes"]]}
GEN = [["https://data.nantesmetropole.fr/explore/dataset/244400404_comptages-velo-nantes-metropole/", "Nantes Métropole, comptages vélo heure par heure depuis 2020 (ODbL)"], ["https://data.nantesmetropole.fr/explore/dataset/244400404_parkings-publics-nantes-statistiques-occupation-2020/", "Nantes Métropole, occupation des parkings publics (ODbL)"], ["https://data.nantesmetropole.fr/explore/dataset/244400404_parcs-relais-nantes-metropole-statistiques-occupation-2020/", "Nantes Métropole, occupation des parcs-relais (ODbL)"], ["https://odre.opendatasoft.com/explore/dataset/eco2mix-metropoles-tr/", "RTE et ODRÉ, électricité de Nantes Métropole au quart d'heure (Licence Ouverte)"], ["https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-horaires", "Météo-France, relevés horaires (Licence Ouverte 2.0)"]]


def lieux():
    """Positions dans le repère de la maquette (x vers l'est, y vers le nord). Les boucles d'un même carrefour (à moins de 45 m) sont réunies."""
    from pyproj import Transformer
    t = Transformer.from_crs(4326, 2154, always_xy=True); xy = lambda p: [round(a - b, 1) for a, b in zip(t.transform(p["lon"], p["lat"]), O)]
    B = cache("boucles", lambda: lit(NM, BOUCLES, limit=100)); G, V, A = [], {}, {}
    for b in sorted(B, key=lambda b: str(b["boucle_num"])):
        if not b["geolocalisation"]: continue
        x, y = xy(b["geolocalisation"]); k = next((i for i, g in enumerate(G) if (g["x"] - x) ** 2 + (g["y"] - y) ** 2 < 45 ** 2), None)
        if k is None: k = len(G); G.append({"nom": b["libelle"].split(" vers ")[0].split(" Vers ")[0].strip(), "x": x, "y": y})
        V[str(b["boucle_num"])] = k
    Q = []
    for jeu, nom in (("parkings-publics-nantes", "parkings_fiches"), ("parcs-relais-nantes-metropole", "relais_fiches")):
        for f in cache(nom, lambda: lit(NM, P + jeu, limit=100)):
            if f.get("location"): x, y = xy(f["location"]); A[str(f["idobj"])] = len(Q); Q.append({"nom": f["nom_complet"].replace("P+R", "Parc-relais"), "x": x, "y": y})
    return G, V, Q, A


def air():
    """Le NO2 du premier confinement, du 1er février au 10 mai 2020, repris de simulation/air.json (écrit par jumeau_air.py, sans réseau). Ajouté à une seule journée, le 17 mars 2020.

    heures : µg/m3, heure de Nantes. jours : moyennes publiées, en dixièmes. ordinaire : pour chaque date, moyenne de 2017, 2018 et 2019 sur sept jours, trois avant et trois après."""
    A = json.load(open("app/site/jumeau/simulation/air.json")); K, n, deb = A["confinement"], 100, date(2020, 2, 1); val = lambda t: [None if t[i:i + 2] == ".." else int(t[i:i + 2], 36) for i in range(0, len(t), 2)]
    b36 = lambda v: ".." if v is None else "0123456789abcdefghijklmnopqrstuvwxyz"[round(v) // 36] + "0123456789abcdefghijklmnopqrstuvwxyz"[round(v) % 36]; S_ = []
    for c, nom, lieu, trafic in (("FR23140", "Boulevard Victor-Hugo", "au bord d'un grand axe", True), ("FR23188", "Bouteillerie", "loin des grands axes", False)):
        O_ = []
        for i in range(n):
            q = []
            for a in (2017, 2018, 2019):
                d = deb + timedelta(i); k = (date(a, d.month, min(d.day, 28) if d.month == 2 else d.day) - date(a, 2, 1)).days; v = val(K["jours"][str(a)][c]); q += [x for x in v[max(0, k - 3):k + 4] if x is not None]
            O_.append(sum(q) / len(q))
        M_ = {a: K["moyenne_17mars_10mai"][c][str(a)] for a in range(2017, 2022)}; avant = {a: sum(x := [y for y in val(K["jours"][str(a)][c])[:44 + (a == 2020)] if y is not None]) / len(x) / 10 for a in (2017, 2018, 2019, 2020)}
        S_.append({"code": c, "nom": nom, "lieu": lieu, "trafic": trafic, "heures": K["heures"][c][:n * 48], "jours": K["jours"]["2020"][c][:n * 2], "ordinaire": "".join(map(b36, O_)), "moyennes": M_, "avant": {a: round(v, 1) for a, v in avant.items()}})
    fr = lambda v: f"{v:.1f}".replace(".", ","); V, B = S_; dits = " ".join(q["resultat"] for q in A["controles"])
    for x in ("-65 % (11,2 contre 32,4", "-52 % (7,3 contre 15,2", "8,0 µg/m3 ; sous 10 semaines sur 10 (de 12,3 à 28,2)", "19,4 µg/m3, pour 8 mardis de 16,2 à 48,7", "3 semaines ordinaires passent aussi sous 2,5 (16/01/2017, 02/08/2021, 09/08/2021)"): assert x in dits, "à relire, un contrôle a changé : " + x
    ctl = [["ok", "L'air du boulevard Victor-Hugo a-t-il baissé comme l'a publié Air Pays de la Loire ?", "Du 18 mars au 10 mai, face à 2019 : − 65 % (11,2 contre 32,4 µg/m³). Nous exigions entre − 55 et − 75 %. Nous avions déjà vu une partie de ces chiffres."],
           ["ok", "Et loin des grands axes ?", "Trois stations, mêmes dates : − 52 % (7,3 contre 15,2 µg/m³). Nous exigions entre − 44 et − 64 %. Nous avions déjà vu une partie de ces chiffres."],
           ["ok", "Et dans une station que nous n'avions pas regardée ?", "À Trentemoult, la semaine du 23 mars est plus basse que les dix semaines d'avant : 8,0 µg/m³, contre 12,3 à 28,2."],
           ["compare", "Une semaine basse suffit-elle à reconnaître le confinement ?", "Non. L'écart entre le boulevard et la Bouteillerie tombe presque à zéro la semaine du 23 mars 2020. Mais trois semaines ordinaires, en janvier 2017 et en août 2021, sont aussi très basses."]]
    v18, v19, v20 = (v / 10 for v in val(V["jours"])[46:49]); assert v20 < 16.2 <= min(v18, v19), "phrase à récrire : la baisse ne commence plus le 20 mars"
    return {"du": "2020-02-01", "jour": 45, "n": n, "stations": S_, "phrases": [f"Le 17 mars, l'air du boulevard Victor-Hugo reste dans l'ordinaire : {fr(val(V['jours'])[45] / 10)} µg/m³, pour des mardis comparables de 16,2 à 48,7. La baisse nette commence le 20 mars : {fr(v20)} ce jour-là, après {fr(v18)} le 18 et {fr(v19)} le 19.", f"Le début de 2020 était déjà plus bas que les autres années. Du 1er février au 16 mars, le boulevard était à {fr(V['avant'][2020])}, contre {fr(min(V['avant'][a] for a in (2017, 2018, 2019)))} à {fr(max(V['avant'][a] for a in (2017, 2018, 2019)))} de 2017 à 2019. La météo joue aussi : toute la baisse ne vient donc pas forcément du confinement.", "2021 n'est pas une année ordinaire : le troisième confinement a lieu en avril."],
            "mesure": "le NO₂ de deux stations d'Air Pays de la Loire.", "calcule": "le niveau habituel du NO₂ : la moyenne de 2017, 2018 et 2019 aux mêmes dates, sur sept jours.", "controles": ctl, "source": ["https://data.airpl.org/", "Air Pays de la Loire, mesures heure par heure et jour par jour du NO₂ (ODbL 1.0)"]}


def ecrire():
    T, (M, NV), (G, V, Q, A), R0, r = statut(), meteo(), lieux(), json.load(open(D + "controles.json")), []
    pct = lambda e: f"{'+' if e > 0 else '−'} {abs(round(e))} %"; NOMS = {"velo": "vélos comptés", "parking": "voitures dans les parkings", "relais": "voitures dans les parcs-relais", "elec": "électricité"}
    for j in JOURS:
        R = references(j, T); c = R0["journees"][j["cle"]]
        if not c["velo"]: print("écartée, pas assez de jours comparables :", j["nom"]); continue
        L, perdus = {"velo": {}, "auto": {}}, 0
        for g, f, pos in (("velo", velo, V), ("auto", LECTEURS["parking"], A), ("auto", LECTEURS["relais"], A)):
            for k, (v, o) in bande(j["date"], R, f).items():
                a = L[g].setdefault(pos.get(k, -1), [[0] * 24, [0.] * 24]); perdus += k not in pos      # -1 : compté dans les totaux, sans colonne
                for h in range(24):
                    if v[h] is not None: a[0][h] += v[h]; a[1][h] += med([q[h] for q in o])
        e = bande(j["date"], R, LECTEURS["elec"]).get("elec"); d = date.fromisoformat(j["date"]); m = [(M.get((j["date"], h)) or [None] * 6) for h in range(24)]
        if j.get("pluie_nantes_ville"): m = [[q[0], NV.get((j["date"], h), q[1]), *q[2:]] for h, q in enumerate(m)]
        if j["cle"] == "neige": m = [[*q, 1.5 if h == 12 else 0] for h, q in enumerate(m)]      # le seul relevé qui signale de la neige est celui de midi
        dec = int(datetime(d.year, d.month, d.day, 12, tzinfo=PARIS).utcoffset().total_seconds() // 3600); et = lambda l: l[0] if len(l) == 1 else ", ".join(l[:-1]) + " et " + l[-1]
        hors = [f"{NOMS[k]} ({pct(v['ecart'])})" for k, v in c.items() if v and v["hors"] and k != "relais"]; dans = [f"{NOMS[k]} ({pct(v['ecart'])})" for k, v in c.items() if v and not v["hors"] and k != "relais"]; manque = [NOMS[k] for k, v in c.items() if not v and not (k == "relais" and j["date"] > "2024-08-31")]; p = c["relais"]      # les parcs-relais ont raté leur contrôle : jamais dans ces deux listes
        rel = "Les parkings étaient déjà plus remplis à minuit, vingt heures avant l'orage ; un compteur, celui de Feydeau, paraît trop haut ce jour-là. " if j["cle"] == "orage" else ""; rel += "" if not p else "Parcs-relais : presque aucune voiture comptée ; nous ne savons pas s'ils étaient vides ou fermés. " if p["ecart"] < -98 else f"Parcs-relais : {pct(p['ecart'])}, " + ("bien plus que d'un jour banal à l'autre. " if abs(p["ecart"]) > 50 else "mais cette mesure varie trop d'un jour à l'autre pour conclure. ")
        r.append({"cle": j["cle"], "nom": j["nom"].replace("la neige", "le froid et la neige"), "date": j["date"], "jourDit": f"{SEM[d.weekday()]} {dit(j['date'])}", "dec": dec, "debut": j["debut"], "suit": bool(j.get("arret")), "vedette": j["vedette"], "faits": FAITS[j["cle"]], "contexte": CONTEXTE.get(j["cle"]), "meteo": m, "elec": e and [e[0], [round(med([q[h] for q in e[1]]), 1) for h in range(24)]], "lieux": {g: [[k, a, [round(x, 1) for x in b]] for k, (a, b) in sorted(q.items())] for g, q in L.items()},
                  "bilan": (f"Sur la journée entière, sortent de l'ordinaire : {et(hors)}. " if hors else "") + (f"Restent dans l'ordinaire : {et(dans)}. " if dans else "") + rel + "L'écart tombe le jour de l'événement ; il n'en prouve pas la cause.",
                  "reference": f"Un {SEM[d.weekday()]} ordinaire, c'est ici la médiane de {len(R)} {SEM[d.weekday()]}s comparables, du {dit(R[0])} au {dit(R[-1])}, compteur par compteur" + (", tous sous le même couvre-feu" if j.get("entre") else "") + "." + (f" Pas assez de jours mesurés pour : {et(manque)}." if manque else "") + (" Les parcs-relais manquent : leurs comptages publiés s'arrêtent au 31 août 2024." if j["date"] > "2024-08-31" else "") + (f" {perdus} parcs sans position connue comptent dans les totaux, sans colonne." if perdus > 1 else " Un parc sans position connue compte dans les totaux, sans colonne." if perdus else "")})
    t, n = R0["bilan_temoins"], C["temoins"]["nombre"]; juste = all(q["ok"] for q in R0["aveugle"]); doubles = [q for q in R0["double"] if q["nous"] is not None]
    ctl = [["ok" if all(t[m][0] / t[m][1] <= .3 for m in ("velo", "parking", "elec")) else "rate", "Un jour banal paraît-il banal ?", f"Nous avons traité {n} jours tirés au sort comme des journées marquantes. Ils sortent de l'ordinaire {t['velo'][0]} fois sur {t['velo'][1]} pour les vélos, {t['parking'][0]} sur {t['parking'][1]} pour les parkings, {t['elec'][0]} sur {t['elec'][1]} pour l'électricité. Nous exigions au plus 6 jours sur 20."],
           ["ok" if t["relais"][0] / t["relais"][1] <= .3 else "rate", "Et les parcs-relais ?", f"Ils sortent de l'ordinaire {t['relais'][0]} fois sur {t['relais'][1]} un jour banal : seuls {t['relais'][1]} jours étaient mesurables, et nous exigions au plus 6 sur 20. À proportion, c'est trop. Un écart des parcs-relais ne prouve donc rien à lui seul, sauf quand il est énorme, comme en mars 2020."],
           ["ok" if juste else "rate", "Des dates connues, annoncées avant de regarder ?", " ; ".join(f"{q['nom']} : au moins {pct(q['attendu'])} annoncés, {pct(q['ecart'])} lus" for q in R0["aveugle"]) + "."],
           ["ok" if all(q["ok"] for q in doubles) else "rate", "Deux calculs séparés donnent-ils pareil ?", f"{sum(q['ok'] for q in doubles)} écarts sur {len(doubles)} sont les mêmes à 10 points près, avec d'autres jours de comparaison. Un neuvième, celui de Ciaran, n'a pas pu être refait."],
           ["compare", "L'effet de chaque journée était-il prévu ?", "Non. Nous avions déjà vu ces chiffres avant de fixer nos règles. Ce sont des constats, pas des prévisions réussies."],
           ["sans", "Et la tempête Ciaran ?", "Elle manque ici : un des cinq jours comparables n'a aucun compteur en marche, et notre règle en demande cinq. Elle se rejoue dans « Une tempête »."]]
    pr = {"resume": "Rien n'est simulé : ce sont les comptages publiés, heure par heure, à l'endroit où ils ont été faits. La colonne pleine est ce jour-là, la colonne de verre un jour ordinaire.", "controles": ctl,
          "mesure": "les vélos par une cinquantaine de compteurs, les voitures présentes dans les parkings publics et les parcs-relais, l'électricité de la métropole, la météo de l'aéroport.", "calcule": "le jour ordinaire : la médiane de jours comparables, compteur par compteur.",
          "suppose": "la place de chaque vélo, voiture et passant dessiné dans les rues. Le nombre de vélos dessinés suit chaque jour les vélos comptés. En mars 2020, les voitures et les passants dessinés suivent aussi cette baisse : c'est une image, pas une mesure.", "choisi": "la journée et l'heure.",
          "limites": ["Les voitures qui roulent : aucun historique ouvert et réutilisable heure par heure n'a été trouvé.", "Les passagers des trams et des bus : aucune donnée ouverte jour par jour. Les trams et les bus dessinés roulent comme aujourd'hui.", "Un parking à zéro peut être vide, fermé, ou mal compté. Certains compteurs dérivent. Une heure sans mesure, ou un parking qui affiche le même nombre toute la journée, est retiré.", "L'électricité dépend beaucoup de la température ; l'écart n'en est pas corrigé.", "Les compteurs ne disent pas pourquoi les gens se déplacent.", "Les bâtiments et les rues sont ceux d'aujourd'hui."], "sources": GEN}
    for j in r: j["controles"] = []; j["sources"] = [[u, "Le récit : " + u.split("/")[2].removeprefix("www.")] for u in dict.fromkeys(q[2] for q in j["faits"] if q[2]) if u not in {x[0] for x in GEN}]
    j = next(j for j in r if j["cle"] == "confinement"); j["air"] = air(); j["controles"] = j["air"].pop("controles"); noms = {BICLOO: "Nantes Métropole, trajets Bicloo jour par jour (ODbL)", EUROSTAT: "Eurostat, passagers de l'aéroport mois par mois (jeu avia_paoa)"}; j["sources"] = [j["air"].pop("source")] + [[u, noms.get(u, t)] for u, t in j["sources"]]
    json.dump({"journees": r, "lieux": {"velo": G, "auto": Q}, "preuves": pr}, open(S, "w"), ensure_ascii=False, separators=(",", ":")); print(len(r), "journées,", os.path.getsize(S) // 1000, "ko")
    for j in r: print(j["cle"], {g: len(q) for g, q in j["lieux"].items()}, "|", j["bilan"], "|", j["reference"])


if __name__ == "__main__": {"lire": lire, "controles": controles, "ecrire": ecrire}[sys.argv[1]]()
