"""Chantier de données `savoir` : ce que Wikidata dit des lieux connus (tableau MONUMENTS de fiches.js) et des œuvres (liste `oeuvres` de objets.json).
    .venv/bin/python app/scripts/ajouts/savoir.py [-v] [--hors-ligne] [--reprendre]      écrit app/site/jumeau/couches/ajouts/savoir.json
    -v : toutes les correspondances, pour les relire · --hors-ligne : ne demande rien, travaille avec le cache · --reprendre : efface un refus noté de Wikidata et redemande ce qui manque

Seule source en ligne : l'interface publique de Wikidata (wbsearchentities, wbgetentities), données CC0. Une requête par seconde, en-tête générique,
rien d'autre dans la requête qu'un nom de lieu ou des identifiants Q. Chaque réponse est gardée telle quelle dans data/jumeau/brut/savoir/ :
une seconde passe ne redemande rien et redonne le même fichier. Au premier refus de Wikidata (ou à 4,3 Mo reçus, pour un plafond de 5 Mo), l'action refusée n'est plus
demandée : le refus est noté dans volume.json, et les passes suivantes ne redemandent rien non plus tant que --reprendre n'est pas donné.

L'identifiant d'un objet vient :
  « osm »  de l'étiquette `wikidata` d'un élément d'OpenStreetMap : pour une œuvre, l'élément même dont elle est tirée (champ `w` de objets.json), ou un élément
           du même nom à moins de 30 m ; pour un lieu, un élément du même nom à moins de (portée + 100 m). Un voisin d'un autre nom ne compte pas, même à 1 m :
           la statue posée devant la médiathèque n'est pas la médiathèque. Les arrêts et les quais de transport ne comptent pas non plus.
  « nom »  d'une recherche par nom (wbsearchentities, en français), gardée seulement si les coordonnées de l'entité (P625) tombent à moins de 150 m de la place
           de l'objet dans la maquette, et si son libellé est bien le nom cherché. Sans coordonnées, ou plus loin : pas de correspondance (un homonyme écarté).
Rien n'est inventé : un champ absent de Wikidata est absent du fichier.

Le fichier : {"lieux": {clé de MONUMENTS: fiche}, "oeuvres": {"nom exact|x arrondi|y arrondi": fiche}, "source": "Wikidata, CC0, lu le jj/mm/aaaa"}, x et y arrondis comme Math.round.
Une fiche ne porte que ce qui a été trouvé : wd (identifiant Q), lib (libellé français de l'entité), desc (sa description française), an (P571, date lisible),
archi (P84), auteur (P170), style (P149), protection (P1435 en cours), merimee (P380), hauteur (P2048, en mètres), matiere (P186), wp (article de Wikipédia en français),
par (« osm » ou « nom ») et, pour « nom », dist (mètres entre les coordonnées de Wikidata et la place dans la maquette)."""
import sys, os, re, json, glob, time, math, hashlib, unicodedata, urllib.request, urllib.parse, urllib.error, datetime, collections
sys.path.insert(0, "app/scripts/ajouts")
from commun import xy, BRUT, SORTIE

API = "https://www.wikidata.org/w/api.php"; AGENT = "jumeau-nantes/1.0 (python-urllib)"
CACHE = os.environ.get("SAVOIR_CACHE", "data/jumeau/brut/savoir/")      # un autre dossier : pour essayer le script sur de fausses réponses
PLAFOND = 4_300_000; PRES = 150.; BAVARD = "-v" in sys.argv
os.makedirs(CACHE, exist_ok=True)

# ------------------------------------------------------------------ les réponses de Wikidata, gardées sur le disque
VOL = CACHE + "volume.json"; vol = json.load(open(VOL)) if os.path.exists(VOL) else {"octets": 0, "requetes": 0, "lu": None}
vol.setdefault("refus", {})      # par action : le refus reçu de Wikidata. Tant qu'il est là, cette action n'est plus demandée ; --reprendre l'efface (à ne faire que plus tard, et en le décidant)
if "--reprendre" in sys.argv: vol["refus"] = {}
PAS = {"wbsearchentities": 2.5, "wbgetentities": 1.1}      # secondes entre deux requêtes : jamais plus d'une par seconde, la recherche plus lentement encore
_dernier = [0.]


def demande(prefixe, **p):
    """La réponse de Wikidata à une requête (dictionnaire), lue dans le cache si elle y est ; None si on ne peut pas, ou plus, la demander."""
    p = dict(sorted(p.items()), format="json"); f = CACHE + prefixe + "_" + hashlib.sha1(urllib.parse.urlencode(p).encode()).hexdigest()[:16] + ".json"
    if os.path.exists(f): return json.load(open(f))
    if p["action"] in vol["refus"] or "volume" in vol["refus"] or "--hors-ligne" in sys.argv: return None
    if vol["octets"] > PLAFOND: vol["refus"]["volume"] = f"plafond de volume atteint ({vol['octets'] / 1e6:.2f} Mo)"; json.dump(vol, open(VOL, "w")); return None
    time.sleep(max(0., PAS[p["action"]] - (time.time() - _dernier[0]))); brut = b""; refus = None
    try:
        with urllib.request.urlopen(urllib.request.Request(API + "?" + urllib.parse.urlencode(p), headers={"User-Agent": AGENT}), timeout=40) as r: brut = r.read()
    except (urllib.error.URLError, TimeoutError, OSError) as e: refus = f"pas de réponse, ou refus : {e}"
    _dernier[0] = time.time(); vol["octets"] += len(brut); vol["requetes"] += 1; jour = datetime.date.today().isoformat(); d = None
    if refus is None:
        d = json.loads(brut)
        if "error" in d: refus = f"{d['error'].get('code')} : {d['error'].get('info', '')[:120]}"; d = None
        else: open(f, "wb").write(brut); vol["lu"] = jour      # la date de lecture ne change que si Wikidata a vraiment répondu
    if refus: vol["refus"][p["action"]] = f"{refus} (le {jour}, à la requête n° {vol['requetes']})"
    json.dump(vol, open(VOL, "w")); return d


ENT, LIB = {}, {}      # entités complètes et libellés déjà reçus, par identifiant demandé


def _range(d, dans):
    for k, e in d.get("entities", {}).items():
        if "missing" not in e: dans[k] = e; dans[e.get("id", k)] = e
        for r in [e.get("redirects")] if e.get("redirects") else []: dans[r["from"]] = e


for f in sorted(glob.glob(CACHE + "ent_*.json")): _range(json.load(open(f)), ENT)
for f in sorted(glob.glob(CACHE + "lib_*.json")): _range(json.load(open(f)), LIB)
VUS = set(json.load(open(CACHE + "vus.json"))) if os.path.exists(CACHE + "vus.json") else set()      # identifiants déjà demandés (certains n'existent plus)


def entites(ids, paquet=50):
    """Demande les entités qui manquent (déclarations, libellé, description, lien frwiki), par paquets."""
    m = sorted({q for q in ids if q not in ENT and "e:" + q not in VUS}, key=lambda q: int(q[1:]))
    for i in range(0, len(m), paquet):
        d = demande("ent", action="wbgetentities", ids="|".join(m[i:i + paquet]), props="claims|labels|descriptions|sitelinks", languages="fr", sitefilter="frwiki")
        if d is None: return
        _range(d, ENT); VUS.update("e:" + q for q in m[i:i + paquet]); json.dump(sorted(VUS), open(CACHE + "vus.json", "w"))


def libelles(ids):
    m = sorted({q for q in ids if q not in LIB and "l:" + q not in VUS}, key=lambda q: int(q[1:]))
    for i in range(0, len(m), 50):
        d = demande("lib", action="wbgetentities", ids="|".join(m[i:i + 50]), props="labels", languages="fr|mul|en")
        if d is None: return
        _range(d, LIB); VUS.update("l:" + q for q in m[i:i + 50]); json.dump(sorted(VUS), open(CACHE + "vus.json", "w"))


def cherche(nom, suite=0):
    """Les dix premières entités dont le libellé ou un autre nom commence par `nom` : [{id, label, description…}]."""
    p = dict(action="wbsearchentities", search=nom, language="fr", uselang="fr", type="item", limit=10, props="")
    if suite: p["continue"] = suite
    d = demande("cherche", **p); return None if d is None else d.get("search", [])


# ------------------------------------------------------------------ les lieux et les œuvres de la page
def simple(t):
    """Les mots qui comptent d'un nom, sans accents ni articles."""
    t = unicodedata.normalize("NFD", t.lower().replace("œ", "oe")); t = "".join(c for c in t if unicodedata.category(c) != "Mn"); t = re.sub(r"\bmairie\b", "hotel de ville", t)
    return frozenset(m for m in re.findall(r"[a-z0-9]+", t) if m not in {"de", "du", "des", "la", "le", "les", "l", "d", "et", "a", "au", "aux", "en"})


def meme_nom(a, b):
    a, b = simple(a), simple(b); return bool(a) and bool(b) and (a == b or (min(len(a), len(b)) >= 2 and (a <= b or b <= a)))


arrondi = lambda v: int(math.floor(v + .5))      # comme Math.round de la page
src = open("app/site/jumeau/fiches.js").read(); a = src.index("export const MONUMENTS = ["); bloc = src[a:src.index("];\n", a)]
LIEUX = [dict(g="lieu", k=k, n=n, x=float(x), y=-float(z), r=float(r)) for k, x, z, r, n in re.findall(r'^\s*\["([^"]+)",\s*(-?[\d.]+),\s*(-?[\d.]+),\s*([\d.]+),\s*"((?:[^"\\]|\\.)*)"', bloc, re.M)]
assert len(LIEUX) == bloc.count("\n  ["), "une ligne de MONUMENTS n'a pas été comprise"
OEUVRES = [dict(g="oeuvre", k=f'{q["n"]}|{arrondi(q["x"])}|{arrondi(q["y"])}', n=q["n"], x=q["x"], y=q["y"], w=q.get("w"), o=q.get("o")) for q in json.load(open("app/site/jumeau/couches/objets.json"))["oeuvres"] if q.get("n")]
TOUS = LIEUX + OEUVRES

# D'autres noms sous lesquels chercher un lieu. Ce ne sont que des mots de recherche : la distance décide.
AUTRES_NOMS = {"chu_hotel_dieu": ["Hôtel-Dieu de Nantes"], "museum": ["Muséum d'histoire naturelle de Nantes"], "piscine_leo_lagrange": ["Piscine Léo-Lagrange"], "elephant": ["Grand Éléphant"],
               "nefs": ["Nefs de la Loire", "Nefs Dubigeon"], "maison_radieuse": ["Maison radieuse de Rezé", "Cité radieuse de Rezé"], "ecole_beaux_arts": ["École des beaux-arts de Nantes", "École supérieure des beaux-arts de Nantes"],
               "hotel_de_region": ["Hôtel de région des Pays de la Loire"], "conservatoire": ["Conservatoire à rayonnement régional de Nantes"], "centre_choregraphique": ["Centre chorégraphique national de Nantes"],
               "eglise_saint_jacques": ["Église Saint-Jacques de Nantes"], "sucrerie_beghin_say": ["Raffinerie Béghin-Say", "Raffinerie de Chantenay"], "trempo": ["Trempolino"], "monastere_sainte_claire": ["Monastère des Clarisses de Nantes"],
               "la_psalette": ["Manoir de la Psalette", "Psalette de Nantes"], "chapelle_bonsecours": ["Chapelle Notre-Dame-de-Bon-Secours de Nantes", "Chapelle de Bon-Secours"], "cinema_katorza": ["Katorza"],
               "lieu_unique": ["Lieu unique"], "hangar_a_bananes": ["Hangar à bananes de Nantes"], "cap_44": ["Grands Moulins de Loire", "Cap 44"], "immeuble_cga": ["Immeuble de la CGA"],
               "tour_lu": ["Tour LU"], "ateliers_de_bitche": ["Ateliers de Bitche"], "gare_reze_pont_rousseau": ["Gare de Rezé-Pont-Rousseau"], "halle_6": ["Halle 6 Ouest", "Halle 6 Est"]}
SANS_RECHERCHE = {"quais_gare": "les quais ne sont pas la gare : ses dates et son architecte ne les décrivent pas", "serres_jardin_des_plantes": "les serres ne sont pas le jardin"}
TROP_VAGUE = {"statue", "vierge", "vierge enfant", "monuments morts"}      # noms d'œuvres trop communs pour une recherche


def noms_a_chercher(o):
    n = o["n"].replace("’", "'"); v = []
    if o["g"] == "lieu":
        if o["k"] in SANS_RECHERCHE: return []
        court = re.sub(r"\s*\(.*?\)", "", n).strip(); sans = re.sub(r"^(Le |La |Les |L')", "", court)
        if not re.search(r"Nantes|Rezé", court): v.append(court + " de Nantes")
        v += [court] + AUTRES_NOMS.get(o["k"], []) + ([sans] if sans != court else [])
        if "-" in court: v.append(court.replace("-", " "))
    else:
        if " ".join(sorted(simple(n))) in {" ".join(sorted(simple(t))) for t in TROP_VAGUE}: return []
        v.append(n)
        if "," in n or ":" in n: v.append(re.split(r"\s*[:]\s*", n)[-1])
    return list(dict.fromkeys(v))


# ------------------------------------------------------------------ 1. l'identifiant écrit dans OpenStreetMap
OSM = {}
illisibles = []
for f in sorted(glob.glob(BRUT + "osm*.json")):
    try: elements = json.load(open(f))["elements"]
    except (ValueError, KeyError): illisibles.append(os.path.basename(f)); continue      # un relevé en cours d'écriture par un autre chantier
    for e in elements:
        t = e.get("tags") or {}; k = f'{e["type"]}/{e["id"]}'
        if k in OSM or not re.fullmatch(r"Q\d+", t.get("wikidata", "")) or not t.get("name"): continue
        if t.get("highway") == "bus_stop" or "railway" in t or "public_transport" in t: continue
        if e["type"] == "node": p = xy(e["lon"], e["lat"])
        else:
            g = [q for q in e.get("geometry") or [] if q]; b = e.get("bounds")
            if g: P = [xy(q["lon"], q["lat"]) for q in g]; p = (sum(q[0] for q in P) / len(P), sum(q[1] for q in P) / len(P))
            elif b: p = xy((b["minlon"] + b["maxlon"]) / 2, (b["minlat"] + b["maxlat"]) / 2)
            else: continue
        OSM[k] = (float(p[0]), float(p[1]), t["name"], t["wikidata"])
for o in TOUS:
    if o.get("w") and re.fullmatch(r"Q\d+", o["w"]): o["wd"], o["par"] = o["w"], "osm"; continue
    c = sorted((math.hypot(x - o["x"], y - o["y"]), w, n) for x, y, n, w in OSM.values() if meme_nom(n, o["n"]) and math.hypot(x - o["x"], y - o["y"]) < (o["r"] + 100 if o["g"] == "lieu" else 30))
    if c: o["wd"], o["par"], o["osm_nom"], o["osm_dist"] = c[0][1], "osm", c[0][2], c[0][0]
entites(o["wd"] for o in TOUS if "wd" in o)

# ------------------------------------------------------------------ 2. à défaut, la recherche par nom, contrôlée par la distance
ICI = re.compile(r"nantes|nantais|rez[ée]\b|loire-atlantique", re.I)
# ce qui n'est sûrement ni un lieu ni une œuvre de la page, et pèserait lourd à lire : on ne le demande pas
GROS = re.compile(r"^(commune|ville|chef-lieu|canton|arrondissement|département|métropole|intercommunalité|région|pays|continent|club|université|personnalité|peintre|sculpteur|sculptrice|écrivain|écrivaine|acteur|actrice|footballeur|homme|femme|militaire|officier|corsaire|amiral|général|médecin|architecte|artiste|dessinateur|musicien|compositeur|chanteur|chanteuse|famille|prénom|nom de famille|page d'homonymie|film|album|chanson|roman|genre|espèce|taxon|article|revue|entreprise|discipline|science|divinité|déesse)\b", re.I)
PAS_UN_OBJET = {"Q5", "Q484170", "Q1549591", "Q515", "Q79007", "Q174782", "Q953806", "Q2175765", "Q4167410", "Q101352", "Q202444", "Q22808320", "Q3257686"}      # personne, commune, ville, rue, place, arrêt, homonymie, nom, prénom…


def valeurs(e, p, finies=True):
    """Les déclarations de meilleur rang d'une propriété (les valeurs périmées et les « valeur inconnue » sont écartées)."""
    d = [c for c in e.get("claims", {}).get(p, []) if c.get("rank") != "deprecated" and c["mainsnak"].get("snaktype") == "value" and (finies or "P582" not in c.get("qualifiers", {}))]
    return [c for c in d if c["rank"] == "preferred"] or d


def ecart(e, o):
    """Distance en mètres entre les coordonnées de l'entité (P625, sur Terre) et la place de l'objet ; None sans coordonnées."""
    d = [math.hypot(*(a - b for a, b in zip(xy(v["longitude"], v["latitude"]), (o["x"], o["y"])))) for v in (c["mainsnak"]["datavalue"]["value"] for c in valeurs(e, "P625")) if v.get("globe", "").endswith("/Q2")]
    return min(d) if d else None


genres = lambda e: {c["mainsnak"]["datavalue"]["value"]["id"] for c in valeurs(e, "P31")}
ecartes = collections.Counter(); homonymes = []; non_vus = 0
CAND = collections.defaultdict(dict)      # par objet : {identifiant: (rang, résultat de la recherche)}


def du_nom(o, s):
    """Vrai si le libellé du candidat, ou l'autre nom par lequel la recherche l'a trouvé, est bien l'un des noms cherchés (aux articles et aux mots en plus près)."""
    return any(meme_nom(t, v) for t in (s.get("label", ""), (s.get("match") or {}).get("text", "")) if t for v in [o["n"]] + variantes[o["k"]])


def juge(o):
    """Garde, parmi les candidats déjà reçus, celui qui est à moins de 150 m : le libellé exact d'abord, puis le plus proche."""
    bons = []
    for q, (rang, s) in CAND[o["k"]].items():
        e = ENT.get(q)
        if e is None: continue
        d = ecart(e, o)
        if d is not None and d < PRES and not (genres(e) & PAS_UN_OBJET) and du_nom(o, s): bons.append((simple(s.get("label", "")) != simple(o["n"]), d, e["id"]))
    if bons: bons.sort(); o["wd"], o["par"], o["dist"], o["autres"] = bons[0][2], "nom", bons[0][1], [b[2] for b in bons[1:]]


reste = [o for o in TOUS if "wd" not in o]; variantes = {o["k"]: noms_a_chercher(o) for o in reste}
for tour in range(max((len(v) for v in variantes.values()), default=0)):
    for o in reste:
        if "wd" in o or tour >= len(variantes[o["k"]]): continue
        r = cherche(variantes[o["k"]][tour])
        if r is None: o["attente"] = True; continue      # recherche refusée ou hors ligne : ce nom reste à chercher
        o["cherche"] = True
        for i, s in enumerate(r): CAND[o["k"]].setdefault(s["id"], (tour * 100 + i, s))
    # d'abord les candidats qui se disent d'ici (libellé ou description) : peu nombreux, et les plus probables
    entites(q for o in reste if "wd" not in o for q, (_, s) in CAND[o["k"]].items() if ICI.search(s.get("label", "") + " " + s.get("description", "")) and not GROS.search(s.get("description", "")))
    for o in reste:
        if "wd" not in o: juge(o)
# puis, pour ceux qui restent, les trois premiers candidats de chaque recherche qui ne se disent de nulle part (pas de description, ou une description sans lieu)
AILLEURS = re.compile(r"Paris|Lyon|Marseille|Rennes|Bordeaux|Toulouse|Lille|Strasbourg|Belgique|Suisse|Canada|Québec|Italie|Espagne|États-Unis|Allemagne|Royaume-Uni|Pays-Bas|Japon")
for o in reste:
    if "wd" in o: continue
    o["tard"] = [q for q, (rang, s) in sorted(CAND[o["k"]].items(), key=lambda c: c[1][0]) if q not in ENT and rang % 100 < 3 and not AILLEURS.search(s.get("description", "")) and not GROS.search(s.get("description", ""))][:4]
entites((q for o in reste for q in o.get("tard", [])), paquet=10)
for o in reste:
    if "wd" not in o: juge(o)
    for q, (rang, s) in CAND[o["k"]].items():
        if q == o.get("wd"): continue
        if q not in ENT: non_vus += 1; continue
        d = ecart(ENT[q], o); ecartes["sans coordonnées" if d is None else "à plus de 150 m" if d >= PRES else "à moins de 150 m, mais ce n'est pas un objet (personne, ville, rue…)" if genres(ENT[q]) & PAS_UN_OBJET else "à moins de 150 m, mais sous un autre nom" if not du_nom(o, s) else "à moins de 150 m, un autre candidat a été préféré"] += 1
        homonymes.append((o["n"], q, s.get("label"), s.get("description"), d))

# Correspondances relues à la main et retirées : {clé de l'objet: (identifiant refusé, raison)}
REFUS = {}
# Valeurs de Wikidata relues à la main et retirées : {(identifiant, champ): raison}
DOUTEUX = {("Q20672584", "matiere"): "« ruine, usine » : le lieu où l'œuvre est accrochée, pas sa matière"}
for o in TOUS:
    if o["k"] in REFUS and o.get("wd") == REFUS[o["k"]][0]: o["refus"] = o.pop("wd"), REFUS[o["k"]][1]; o.pop("par")

# ------------------------------------------------------------------ 3. ce que dit l'entité
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
UNITES = {"Q11573": 1., "Q174728": .01, "Q174789": .001, "Q3710": .3048}      # mètre, centimètre, millimètre, pied


def date(c):
    v = c["mainsnak"]["datavalue"]["value"]; m = re.match(r"([+-])(\d+)-(\d\d)-(\d\d)", v["time"]); a, mo, j, p = int(m[2]), int(m[3]), int(m[4]), v["precision"]
    if m[1] == "-" or p < 7: return None
    t = f"{(a - 1) // 100 + 1}e siècle" if p == 7 else f"années {a // 10 * 10}" if p == 8 else str(a) if p == 9 or not mo else f"{MOIS[mo - 1]} {a}" if p == 10 or not j else f"{'1er' if j == 1 else j} {MOIS[mo - 1]} {a}"
    vers = any(s["datavalue"]["value"]["id"] == "Q5727902" for s in c.get("qualifiers", {}).get("P1480", []) if s.get("snaktype") == "value")
    return (a, mo, j), ("vers " if vers and p >= 9 else "") + t


ids = lambda e, p, finies=True: [c["mainsnak"]["datavalue"]["value"]["id"] for c in valeurs(e, p, finies)]
PROPS = {"archi": "P84", "auteur": "P170", "style": "P149", "protection": "P1435", "matiere": "P186"}
retenus = [o for o in TOUS if "wd" in o and o["wd"] in ENT]
libelles(q for o in retenus for k, p in PROPS.items() for q in ids(ENT[o["wd"]], p, k != "protection"))
libelles(q for o in TOUS for w in [o.get("wd")] + [h for h in o.get("autres", [])] if w in ENT for q in genres(ENT[w]))


def libelle(q, noms_propres=False):
    l = LIB.get(q, {}).get("labels", {}); v = l.get("fr") or (noms_propres and (l.get("mul") or l.get("en"))) or None; return v["value"] if v else None


def fiche(o):
    e = ENT[o["wd"]]; f = {"wd": e["id"]}
    if e.get("labels", {}).get("fr"): f["lib"] = e["labels"]["fr"]["value"]
    if e.get("descriptions", {}).get("fr"): f["desc"] = e["descriptions"]["fr"]["value"]
    d = list(dict.fromkeys(t[1] for t in sorted(t for t in map(date, valeurs(e, "P571")) if t)))
    if d: f["an"] = ", ".join(d[:3])
    for k, p in PROPS.items():
        v = list(dict.fromkeys(t for t in (libelle(q, k in ("archi", "auteur")) for q in ids(e, p, k != "protection")) if t))
        if v: f[k] = ", ".join(v)
    m = list(dict.fromkeys(c["mainsnak"]["datavalue"]["value"] for c in valeurs(e, "P380")))
    if m: f["merimee"] = ", ".join(m)
    for c in valeurs(e, "P2048"):
        v = c["mainsnak"]["datavalue"]["value"]; u = UNITES.get(v["unit"].rsplit("/", 1)[-1])
        if u: f["hauteur"] = round(float(v["amount"]) * u, 2); break
    w = e.get("sitelinks", {}).get("frwiki")
    if w: f["wp"] = "https://fr.wikipedia.org/wiki/" + urllib.parse.quote(w["title"].replace(" ", "_"), safe="_(),:'!-.")
    for (q, k), _ in DOUTEUX.items():
        if q == e["id"]: f.pop(k, None)
    f["par"] = o["par"]
    if o["par"] == "nom": f["dist"] = round(o["dist"])
    return f


sortie = {"lieux": {}, "oeuvres": {}}
for o in retenus: sortie["lieux" if o["g"] == "lieu" else "oeuvres"][o["k"]] = fiche(o)
sortie["source"] = f"Wikidata, CC0, lu le {datetime.date.fromisoformat(vol['lu']).strftime('%d/%m/%Y') if vol['lu'] else '?'}"
f = SORTIE + "savoir.json"; os.makedirs(SORTIE, exist_ok=True); json.dump(sortie, open(f, "w"), ensure_ascii=False, separators=(",", ":"))

# ------------------------------------------------------------------ le bilan
print(f"{f} : {os.path.getsize(f) / 1024:.0f} Ko · {sortie['source']}")
for g, L in (("lieux", LIEUX), ("œuvres", OEUVRES)):
    R = [o for o in L if o in retenus]; F = [sortie["lieux" if g == "lieux" else "oeuvres"][o["k"]] for o in R]
    print(f"{g} : {len(L)} au départ · {len(R)} avec un identifiant ({sum(o['par'] == 'osm' for o in R)} par OpenStreetMap, {sum(o['par'] == 'nom' for o in R)} par le nom) · {len({o['wd'] for o in R})} entités distinctes")
    print("   champs remplis : " + ", ".join(f"{k} {sum(k in q for q in F)}" for k in ("an", "archi", "auteur", "style", "protection", "merimee", "hauteur", "matiere", "wp", "lib", "desc")))
    print(f"   sans recherche : {sum(not variantes.get(o['k'], 1) for o in L)} (nom trop commun ou hors sujet) · refusés à la relecture : {sum('refus' in o for o in L)} · identifiant introuvable dans Wikidata : {sum('wd' in o and o['wd'] not in ENT for o in L)}")
print(f"recherche par nom : {sum(bool(variantes[o['k']]) for o in reste)} objets à chercher, {sum(o.get('cherche', False) and not o.get('attente') for o in reste)} cherchés sous tous leurs noms, {sum(o.get('attente', False) and 'wd' not in o for o in reste)} en attente (recherche arrêtée) · {sum(len(c) for c in CAND.values())} candidats, dont {sum(ecartes.values())} homonymes examinés et écartés {dict(ecartes)} et {non_vus} non examinés (ils ne se disent pas d'ici, ou ne sont pas dans les trois premiers)")
if illisibles: print(f"relevés OpenStreetMap illisibles, non lus : {illisibles}")
print(f"volume reçu de Wikidata, en tout : {vol['octets'] / 1e6:.2f} Mo en {vol['requetes']} requêtes")
for k, v in vol["refus"].items(): print(f"ARRÊT de {k} : {v}. Rien n'est redemandé tant que --reprendre n'est pas donné.")
if BAVARD:
    for o in TOUS:
        if "wd" not in o or o["wd"] not in ENT: print(f"  --  {o['g']:6} {o['n'][:50]:50}" + (f" refusé {o['refus']}" if "refus" in o else "")); continue
        e = ENT[o["wd"]]; q = sortie["lieux" if o["g"] == "lieu" else "oeuvres"][o["k"]]; d = ecart(e, o)
        print(f"  {o['par']:3} {o['g']:6} {o['n'][:44]:44} → {e['id']:10} {q.get('lib', '?')[:44]:44} | {q.get('desc', '')[:50]:50} | {'sans coord.' if d is None else f'{d:5.0f} m'} | {', '.join(libelle(g, True) or g for g in genres(e))[:40]} | {q.get('an', '')} | {q.get('auteur', q.get('archi', ''))[:30]}" + (f" | autres à moins de 150 m : {o['autres']}" if o.get("autres") else ""))
    for h in homonymes:
        if h[4] is not None and h[4] < 400: print(f"  écarté de près : {h}")
