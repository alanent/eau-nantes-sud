"""L'historique des nouvelles de la ville pour la page /jumeau/ : alertes et événements déjà passés, et la chronologie de Nantes.

    python app/scripts/jumeau_nouvelles.py [DOSSIER]            un relevé, ajouté à l'historique du dossier (défaut : app/site/jumeau/couches/nouvelles)
    python app/scripts/jumeau_nouvelles.py chronologie          refait app/site/jumeau/couches/chronologie.json
    python app/scripts/jumeau_nouvelles.py verifier [DOSSIER]   contrôle les fichiers

L'agenda ouvert ne garde aucune date passée et les alertes closes disparaissent : ce script les note au fil des jours, un fichier par
mois (AAAA-MM.json), plus index.json. Un relevé ajoute ou prolonge ; il ne retire que ce qui n'a pas eu lieu (annulé le jour même). Un des deux
jeux en panne : l'autre est rangé et le script sort avec le code 3. Les deux en panne, ou historique illisible : rien n'est écrit, code 1. Bibliothèque standard seulement (il tourne aussi sur GitHub).
Heures et mois de Nantes. Titres, dates, lieux et liens seulement : ni description, ni organisateur, ni courriel, ni téléphone.
Un événement a une entrée par mois (nom, lieu, mois), avec la liste « j » des jours où il a été relevé.
Données : Nantes Métropole (Licence Ouverte) ; « Chronologie de Nantes », contributeurs de Wikipédia (CC BY-SA 4.0).
"""
import html.parser, http.client, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
COUCHES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site", "jumeau", "couches"); DOSSIER = os.path.normpath(os.path.join(COUCHES, "nouvelles")); CHRONO = os.path.normpath(os.path.join(COUCHES, "chronologie.json"))
PARIS = ZoneInfo("Europe/Paris"); PLAFOND = 6_000_000             # octets par réponse
NM = "https://data.nantesmetropole.fr/"; ALERTES, AGENDA = "244400404_alertes-notifications-nantes-metropole", "244400404_agenda-evenements-nantes-metropole_v3"
SOURCES = [{"nom": n, "url": f"{NM}explore/dataset/{j}/", "licence": "Licence Ouverte"} for n, j in (("Alertes et notifications, Nantes Métropole", ALERTES), ("Agenda des événements, Nantes Métropole", AGENDA))]
CH_ALERTES = ("titre", "debut", "fin", "lieu_theme", "lieu_nom_complet", "lieu_site_web", "geolocalisation")
CH_AGENDA = ("nom", "date", "lieu", "ville", "annule", "reporte", "date_report", "types_libelles", "lien_agenda", "location_latlong")
VILLES = {"nantes": "Nantes", "rezé": "Rezé", "reze": "Rezé"}
SECTEUR = re.compile(r"secteur\b|nantes centre \(", re.I)         # des morceaux de ville, pas des lieux
PERSO = re.compile(r"\S+@\S+\.\w+|(?!\d\d[./-](?:0\d|1[0-2])[./-]20\d\d\b)(?:(?:\+|\b00)33\s?(?:\(0\)\s?)?|\b0)[1-9](?:[\s./-]?\d{2}){4}\b")   # courriel ou téléphone, mais pas « 01.10.2026 12:00 »
CONTOURS = {"Nantes": [[-1.6074,47.1833],[-1.6414,47.1892],[-1.6428,47.1918],[-1.6367,47.1938],[-1.6203,47.1945],[-1.6175,47.2032],[-1.6058,47.2171],[-1.6038,47.2259],[-1.5982,47.2303],[-1.5863,47.2349],[-1.5855,47.2356],[-1.5903,47.2384],[-1.5905,47.2399],[-1.5867,47.2437],[-1.5792,47.2468],[-1.5776,47.2536],[-1.5944,47.2727],[-1.5941,47.2744],[-1.589,47.276],[-1.577,47.2731],[-1.5672,47.2729],[-1.5639,47.2708],[-1.559,47.2713],[-1.5571,47.2695],[-1.5572,47.2661],[-1.554,47.2645],[-1.5525,47.2596],[-1.5488,47.2575],[-1.5399,47.2562],[-1.5373,47.2593],[-1.5388,47.2663],[-1.5277,47.2806],[-1.5287,47.2851],[-1.5345,47.291],[-1.5339,47.2952],[-1.5225,47.297],[-1.5147,47.2953],[-1.5088,47.2964],[-1.5069,47.2885],[-1.5093,47.2831],[-1.5074,47.2798],[-1.5084,47.276],[-1.4982,47.2723],[-1.5021,47.2659],[-1.5063,47.2628],[-1.5053,47.2604],[-1.4954,47.2635],[-1.4937,47.2625],[-1.4932,47.2582],[-1.4957,47.2553],[-1.4947,47.2518],[-1.4855,47.2448],[-1.4846,47.2348],[-1.4777,47.2277],[-1.4835,47.2237],[-1.5107,47.2158],[-1.5283,47.2034],[-1.5254,47.2003],[-1.5283,47.1975],[-1.5235,47.197],[-1.5242,47.1928],[-1.5124,47.1905],[-1.5101,47.1881],[-1.5111,47.1859],[-1.5153,47.1856],[-1.5174,47.1797],[-1.5323,47.1823],[-1.5387,47.1902],[-1.5442,47.1936],[-1.5476,47.1932],[-1.55,47.1968],[-1.5782,47.1964],[-1.5942,47.1915],[-1.601,47.1852]],
            "Rezé": [[-1.5965,47.1871],[-1.5967,47.1936],[-1.5784,47.1988],[-1.548,47.1991],[-1.5465,47.1955],[-1.544,47.1963],[-1.5372,47.192],[-1.5312,47.1844],[-1.5173,47.1814],[-1.5173,47.1791],[-1.5219,47.1734],[-1.5189,47.17],[-1.518,47.1662],[-1.5222,47.1612],[-1.5272,47.1596],[-1.5344,47.1514],[-1.5482,47.1475],[-1.5533,47.1527],[-1.5591,47.1551],[-1.5585,47.1575],[-1.5615,47.1616],[-1.5604,47.1633],[-1.5614,47.1675],[-1.5751,47.1786],[-1.5754,47.1866],[-1.5776,47.1905],[-1.5798,47.191],[-1.5848,47.1881],[-1.5901,47.1887]]}     # communes de Nantes Métropole (Licence Ouverte), élargies de 100 m et simplifiées
WIKI = "https://fr.wikipedia.org/"; PAGE = "Chronologie de Nantes"
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
MOTS = {*MOIS, *"vers du au à et en entre le de début fin mi printemps été automne hiver avant après av. apr. ap. j. c.".split()}


def lit(u):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python"}), timeout=60) as r: b = r.read(PLAFOND + 1)
            if len(b) > PLAFOND: raise ValueError("réponse trop grosse")
            return json.loads(b)
        except (OSError, ValueError, http.client.HTTPException) as e: err = e; print("nouvel essai", type(e).__name__, file=sys.stderr); time.sleep(4 * (k + 1))
    raise RuntimeError(f"pas de réponse utilisable de {urllib.parse.urlsplit(u).netloc} ({type(err).__name__})")


def ecrit(f, j):
    """Écriture atomique, seulement si le contenu change."""
    s = json.dumps(j, ensure_ascii=False, separators=(",", ":"))
    if os.path.exists(f) and open(f, encoding="utf-8").read() == s: return False
    with open(f + ".tmp", "w", encoding="utf-8") as x: x.write(s)
    os.replace(f + ".tmp", f); return True


def net(s):
    """Le texte sans espaces en trop, courriel ni téléphone. Effacer un courriel peut recoller un numéro : on recommence tant que ça change."""
    s, a = " ".join(re.sub("[\u200b\u200e\u200f\u00ad\ufeff]", "", html.unescape(str(s or ""))).split()), None
    if len(s) > 300: s = s[:300].rpartition(" ")[0]              # coupé entre deux mots : un texte démesuré ferait durer PERSO des heures
    while s != a: a, s = s, " ".join(PERSO.sub("", s).split())
    return s
def lien(u): u = str(u or "").strip(); return u if re.fullmatch(r"https://[^\s\"'<>]+", u) else None
def heure(s):
    if not s: return None
    t = datetime.fromisoformat(s)
    if not 2000 <= t.year <= 2100: raise ValueError("année aberrante")
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).astimezone(PARIS)
def fin(s): return None if re.match(r"(?:2[1-9]\d\d|[3-9]\d{3})-", str(s or "")) else heure(s)      # « 9999-12-31 » veut dire sans fin
def iso(t): return t.isoformat(timespec="minutes") if t else None
def point(g):
    try: x, y = round(float(g["lon"]), 6), round(float(g["lat"]), 6)
    except (TypeError, KeyError, ValueError): return None
    return [x, y] if -3 < x < 0 and 46 < y < 48.5 else None


def dans(p, ville):
    """La position si elle tombe dans sa commune : l'agenda place parfois à Carquefou un lieu de Nantes."""
    if not p: return None
    c, d = CONTOURS[ville], False
    for (a, b), (x, y) in zip(c, c[1:] + c[:1]):
        if (b > p[1]) != (y > p[1]) and p[0] < a + (p[1] - b) * (x - a) / (y - b): d = not d
    return p if d else None


def cle(t, l, v): return (t.casefold(), l.casefold() if l else "à " + v)


def lignes(r, champs, quoi):
    """Les lignes reçues, contrôlées et rangées dans un ordre fixe : celui de l'API change d'un appel à l'autre."""
    if not isinstance(r, list) or not r: raise RuntimeError(f"{quoi} : réponse vide ou inattendue")
    if any(not isinstance(x, dict) or not set(champs) <= set(x) for x in r): raise RuntimeError(f"{quoi} : champs inattendus")
    return sorted(r, key=lambda x: json.dumps([x[c] for c in champs], ensure_ascii=False, sort_keys=True))


def ajoute_alertes(E, R, jour, maintenant):
    """Une alerte est répétée une fois par secteur ou par parc : une seule entrée par (titre, début), ses lieux réunis. Pas avant son début, qui peut encore changer."""
    E[:] = [e for e in E if heure(e["d"]) <= maintenant]; G, C, mal = {}, {(e["t"], e["d"]): e for e in E}, 0
    for r in R:
        try: t, d, f = net(r["titre"]), heure(r["debut"]), fin(r["fin"])
        except (ValueError, TypeError): mal += 1; continue
        if not t or not d: mal += 1; continue
        if d > maintenant: continue
        g = G.setdefault((t, iso(d)), {"f": [], "genre": None, "lieux": {}}); g["f"].append(f); g["genre"] = g["genre"] or net(r["lieu_theme"]) or None; n = net(r["lieu_nom_complet"])
        if n and not SECTEUR.match(n): g["lieux"].setdefault(n, (point(r["geolocalisation"]), lien(r["lieu_site_web"])))
    if mal == len(R): raise RuntimeError("alertes : aucune ligne utilisable")
    for (t, d), g in G.items():
        e = C.get((t, d))
        if e is None: e = {"t": t, "d": d, "f": None, "genre": None, "lieux": [], "xy": None, "url": None, "vu": jour}; E.append(e)
        F = [f for f in g["f"] if f]                                 # fin : aucune donnée, on garde l'ancienne ; un lieu encore ouvert, pas de fin ; plus tôt qu'avant, seulement si tous les lieux connus sont là
        if F: e["f"] = None if len(F) < len(g["f"]) else e["f"] if e["f"] and max(F) < heure(e["f"]) and not set(e["lieux"]) <= set(g["lieux"]) else iso(max(F))
        e["genre"] = e["genre"] or g["genre"]; e["lieux"] += sorted(set(g["lieux"]) - set(e["lieux"]))
        p, u = g["lieux"].get(e["lieux"][0], (None, None)) if len(e["lieux"]) == 1 else (None, None)
        e["xy"], e["url"] = (p or e["xy"], u or e["url"]) if len(e["lieux"]) == 1 else (None, None)
    return len(G), mal


def ajoute_evenements(E, R, jour, maintenant=None):
    """Les dates passées ou du jour, à Nantes et Rezé, une entrée par (nom, lieu, mois) avec ses jours. Annulé le jour même : ce jour est retiré."""
    L, non, mal = [], set(), 0
    for r in R:
        try: t, l, v, d = net(r["nom"]), net(r["lieu"]) or None, VILLES.get(net(r["ville"]).casefold()), date.fromisoformat(str(r["date"])[:10]).isoformat()
        except ValueError: mal += 1; continue
        if not t or not v or d > jour: continue
        if r["annule"] == "oui" or (r["reporte"] == "oui" and str(r["date_report"] or "")[:10] != d): non |= {cle(t, l, v)} if d == jour else set(); continue
        L.append((t, l, v, d, r))
    if mal == len(R): raise RuntimeError("agenda : aucune ligne utilisable")
    non -= {cle(t, l, v) for t, l, v, *_ in L}; 
    for e in E:
        if jour in e["j"] and cle(e["t"], e["lieu"], e["ville"]) in non: e["j"].remove(jour)
    E[:] = [e for e in E if e["j"]]; C = {(*cle(e["t"], e["lieu"], e["ville"]), e["j"][0][:7]): e for e in E}
    for e in E: e.update(d=e["j"][0], f=e["j"][-1])
    for t, l, v, d, r in L:
        g = r["types_libelles"]; g = net(g[0] if isinstance(g, list) and g else g if isinstance(g, str) else "") or None; k = (*cle(t, l, v), d[:7])
        if k not in C: C[k] = {"t": t, "d": d, "f": d, "j": [], "genre": None, "lieu": l, "ville": v, "xy": None, "url": None, "vu": jour}; E.append(C[k])
        e = C[k]; j = sorted({*e["j"], d}); e.update(j=j, d=j[0], f=j[-1], genre=e["genre"] or g, xy=dans(point(r["location_latlong"]), v) or dans(e["xy"], e["ville"]), url=e["url"] or lien(r["lien_agenda"]))
    return len(L), mal


def historique(D):
    """L'index et les mois déjà rangés. Un fichier annoncé mais absent ou illisible arrête tout : on ne repart pas de zéro."""
    f = os.path.join(D, "index.json"); I = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    M = {m: json.load(open(os.path.join(D, m + ".json"), encoding="utf-8")) for m in sorted({*I.get("mois", []), *(n[:7] for n in (os.listdir(D) if os.path.isdir(D) else []) if re.fullmatch(r"\d{4}-\d\d\.json", n))})}
    return I, M


def fusionne(E):
    """Une écriture coupée entre deux mois peut laisser un événement dans les deux : on les réunit à la lecture."""
    C = {}
    for e in E:
        a = C.setdefault((*cle(e["t"], e["lieu"], e["ville"]), e["d"][:7]), e); j = sorted({*a["j"], *e["j"]}); a.update(j=j, d=j[0], f=j[-1], vu=min(a["vu"], e["vu"]))
    return list(C.values())


def releve(D, alertes, agenda, maintenant=None):
    """Range les deux jeux séparément : si l'un est en panne, l'autre est gardé quand même (l'agenda ne se rattrape pas). Rend la liste des pannes ; les deux en panne : erreur."""
    maintenant = maintenant or datetime.now(timezone.utc); jour = maintenant.astimezone(PARIS).date().isoformat(); I, M = historique(D)
    T = {k: [e for m in M.values() for e in m[k]] for k in ("alertes", "evenements")}; T["evenements"] = fusionne(T["evenements"]); avant, dit, pannes = {k: len(v) for k, v in T.items()}, [], []
    for k, quoi, R, champs, ajoute in (("alertes", "alertes", alertes, CH_ALERTES, ajoute_alertes), ("evenements", "agenda", agenda, CH_AGENDA, ajoute_evenements)):
        try:
            if isinstance(R, Exception): raise R
            n, mal = ajoute(T[k], lignes(R, champs, quoi), jour, maintenant); dit.append(f"{quoi} : {n} relevés" + (f", {mal} lignes illisibles" if mal else ""))
        except RuntimeError as e: pannes.append(str(e))
    if len(pannes) == 2: raise RuntimeError(" ; ".join(pannes))
    N = {m: {"alertes": [], "evenements": []} for m in M}
    for k, v in T.items():
        for e in sorted(v, key=lambda e: (e["d"], e["t"], e.get("lieu") or "", e.get("ville") or "")): N.setdefault(e["d"][:7], {"alertes": [], "evenements": []})[k].append(e)
    os.makedirs(D, exist_ok=True); ecrits = [m for m, j in sorted(N.items()) if ecrit(os.path.join(D, m + ".json"), j)]
    ecrit(os.path.join(D, "index.json"), {"depuis": I.get("depuis") or min((e["vu"] for v in T.values() for e in v), default=jour), "maj": maintenant.astimezone(timezone.utc).isoformat(timespec="seconds"), "mois": sorted(N), "sources": SOURCES})
    print(" ; ".join(dit) + " ; historique : " + ", ".join(f"{len(v)} {k} ({len(v) - avant[k]:+d})" for k, v in T.items()) + " ; mois écrits : " + (", ".join(ecrits) or "aucun")); return pannes


def telecharge():
    """L'agenda est demandé jusqu'à trois jours devant : une réponse vide est alors une panne, pas un jour sans événement. Le futur est écarté au rangement."""
    fin = (datetime.now(PARIS).date() + timedelta(days=3)).isoformat()
    def u(j, champs, **q):
        try: return lit(f"{NM}api/explore/v2.1/catalog/datasets/{j}/exports/json?" + urllib.parse.urlencode({"select": ",".join(champs), **q}))
        except RuntimeError as e: return e
    return u(ALERTES, CH_ALERTES), u(AGENDA, CH_AGENDA, where=f"date<=date'{fin}'")


class Puces(html.parser.HTMLParser):
    """Le texte des puces de la page, sans notes, images ni bandeaux ; une puce imbriquée garde le texte de sa puce mère à côté."""
    VIDES = {"img", "br", "hr", "link", "meta", "input", "wbr", "area", "col", "source", "track"}
    def __init__(s): super().__init__(); s.pile, s.puces, s.saute, s.actif, s.haut = [], [], [], False, False
    def handle_starttag(s, b, a):
        a = dict(a); c = (a.get("class") or "").split()
        if b in s.VIDES: return
        if s.saute or b in ("style", "script", "figure", "table") or {"reference", "noprint", "metadata", "navbox", "need_ref_tag", "mw-editsection"} & set(c): s.saute.append(b); return
        s.haut = b == "sup"
        if b == "h2": s.actif = (a.get("id") or "") not in ("Notes_et_références", "Voir_aussi", "Annexes", "Références", "Bibliographie", "Liens_externes")
        if b == "li" and s.actif: p = {"txt": "", "mere": s.pile[-1] if s.pile else None}; s.pile.append(p); s.puces.append(p)
    def handle_endtag(s, b):
        if b in s.VIDES: return
        s.haut = False
        if s.saute:
            if b in s.saute:
                while s.saute.pop() != b: pass
        elif b == "li" and s.pile: s.pile.pop()
    def handle_data(s, d):
        if s.pile and not s.saute: p = s.pile[-1]; p["txt"] += "°" if s.haut and d.strip() == "o" and re.search(r"\b[nN]$", p["txt"]) else d       # « n<sup>o</sup> 4 » : n° 4


def datee(h):
    """L'année d'un libellé fait seulement de mots de date (« vers 280 », « 3, 4 et 5 avril 1930 »), sinon None."""
    m = re.findall(r"[^\s,–-]+", h.lower())
    if len(h) > 60 or not all(x in MOTS or re.fullmatch(r"\d{1,4}(er)?", x) for x in m): return None
    n = re.findall(r"\b\d{3,4}\b", h) or ([] if set(m) & set(MOIS) else re.findall(r"\d+", h))
    return (-1 if re.search(r"\d\s*(?:av\.|avant)", h) else 1) * int(n[0]) if n else None


def coupe(s):
    """(année, libellé, phrase) d'une puce ; quelques puces de la page n'ont pas de deux-points après leur date."""
    q, _, t = s.partition(":"); q = q.strip()
    if datee(q) is not None: return datee(q), q, t.strip()
    m = re.match(rf"((?:(?:\d{{1,2}}(?:er)? )?(?:{'|'.join(MOIS)}) )?\d{{3,4}}) (\S.*)", s, re.I); return (datee(m[1]), m[1], m[2]) if m else (None, None, s)


def evenements_wiki(h):
    p = Puces(); p.feed(h); p.close(); E, rate = [], []
    for x in p.puces:
        s = " ".join(re.sub(r"\s*\[[^\[\]]*\]", "", re.sub("[\u200b\u200e\u200f\u00ad\ufeff]", "", x["txt"])).split()); a, q, t = coupe(s)
        if a is None and x["mere"]: a, q = x["mere"].get("date", (None, None))
        x["date"] = a, q; t = t.rstrip(" ;")
        if a is not None and t: E.append({"a": a, "quand": q, "t": t})
        elif a is None and s: rate.append(s)
    return sorted(E, key=lambda e: e["a"]), rate


def chronologie():
    api = lambda **q: lit(WIKI + "w/api.php?" + urllib.parse.urlencode({"format": "json", "formatversion": 2, **q}))
    try:
        q = api(action="query", prop="revisions", rvprop="ids|timestamp", titles=PAGE, redirects=1, meta="siteinfo", siprop="rightsinfo")["query"]; p = q["pages"][0]; r = p["revisions"][0]; droits = q["rightsinfo"]["url"]
        h = api(action="parse", oldid=r["revid"], prop="text", disabletoc=1, disableeditsection=1)["parse"]["text"]
    except (KeyError, IndexError, TypeError) as e: raise RuntimeError(f"Wikipédia : réponse inattendue ({type(e).__name__})")
    if "/licenses/by-sa/4.0" not in droits: raise RuntimeError(f"la licence de Wikipédia a changé : {droits}")
    E, rate = evenements_wiki(h)
    if len(E) < 50: raise RuntimeError(f"seulement {len(E)} dates lues : page vidée ou présentation changée")
    ecrit(CHRONO, {"titre": p["title"], "url": WIKI + "wiki/" + urllib.parse.quote(p["title"].replace(" ", "_")), "revision": r["revid"], "date": r["timestamp"][:10], "licence": "CC BY-SA 4.0", "credit": "contributeurs de Wikipédia", "evenements": E})
    print(f"{len(E)} dates, de {E[0]['quand']} à {E[-1]['quand']}, révision {r['revid']} du {r['timestamp'][:10]} ; {os.path.getsize(CHRONO)} octets ; puces sans date : {rate or 'aucune'}")


def verifier(D, chrono=None):
    F = []; dit = lambda ok, m: ok or F.append(m); I, M = historique(D); jour = datetime.now(PARIS).date().isoformat(); vus = set()
    dit(set(I) == {"depuis", "maj", "mois", "sources"}, "index : clés"); dit(I.get("mois") == sorted(M), "index : mois"); dit(not [n for n in os.listdir(D) if n.endswith(".tmp")], "fichier .tmp oublié")
    for m, j in M.items():
        dit(set(j) == {"alertes", "evenements"}, m + " : clés")
        for k, cles in (("alertes", {"t", "d", "f", "genre", "lieux", "xy", "url", "vu"}), ("evenements", {"t", "d", "f", "j", "genre", "lieu", "ville", "xy", "url", "vu"})):
            for e in j[k]:
                q = f"{m} {k} « {e.get('t')} »"; c = (k, e["t"], e["d"]) if k == "alertes" else (k, m, *cle(e["t"], e["lieu"], e["ville"])); dit(c not in vus, q + " : en double"); vus.add(c)
                dit(set(e) == cles, q + " : clés"); dit(e["t"] and e["d"][:7] == m, q + " : mois"); dit(I.get("depuis", "") <= e["vu"] <= jour, q + " : vu")
                dit(not PERSO.search(json.dumps([e["t"], e.get("lieu"), e.get("lieux")], ensure_ascii=False)), q + " : donnée personnelle"); dit(e["url"] is None or lien(e["url"]), q + " : lien"); dit(e["xy"] is None or point(dict(zip(("lon", "lat"), e["xy"]))) == e["xy"], q + " : position")
                if k == "alertes": heure(e["f"]); dit(heure(e["d"]) <= datetime.now(PARIS), q + " : pas encore commencée"); dit(not any(SECTEUR.match(l) for l in e["lieux"]), q + " : secteur"); dit(e["xy"] is None or len(e["lieux"]) == 1, q + " : position de plusieurs lieux")
                else: dit(e["d"] <= e["f"] <= jour and e["j"] == sorted(set(e["j"])) and [e["d"], e["f"]] == [e["j"][0], e["j"][-1]] and e["f"][:7] == m, q + " : dates"); dit(e["ville"] in VILLES.values(), q + " : ville"); dit(e["xy"] is None or dans(e["xy"], e["ville"]), q + " : position hors de la commune")
    print(f"{D} : {len(M)} mois, {sum(len(j['alertes']) for j in M.values())} alertes, {sum(len(j['evenements']) for j in M.values())} événements, depuis {I.get('depuis')}")
    if chrono:
        j = json.load(open(chrono, encoding="utf-8")); E = j["evenements"]; dit(set(j) == {"titre", "url", "revision", "date", "licence", "credit", "evenements"}, "chronologie : clés")
        dit([e["a"] for e in E] == sorted(e["a"] for e in E), "chronologie : ordre")
        for e in E: dit(set(e) == {"a", "quand", "t"} and isinstance(e["a"], int) and e["quand"] and e["t"] and not re.search(r"[\[\]{}<>|]|''|&\w+;|Fichier:", e["quand"] + e["t"]), f"chronologie : {e}")
        print(f"{chrono} : {len(E)} dates, révision {j['revision']} du {j['date']}, {j['licence']}")
    for m in F: print("ERREUR", m)
    return not F


if __name__ == "__main__":
    A = sys.argv[1:]
    try:
        if A[:1] == ["chronologie"]: chronologie()
        elif A[:1] == ["verifier"]: sys.exit(0 if verifier(A[1] if len(A) > 1 else DOSSIER, None if len(A) > 1 else CHRONO) else 1)
        else:
            pannes = releve(A[0] if A else DOSSIER, *telecharge())
            if pannes: print("RELEVÉ INCOMPLET :", " ; ".join(pannes), file=sys.stderr); sys.exit(3)
    except (RuntimeError, OSError, ValueError, KeyError, TypeError) as e: sys.exit(f"ÉCHEC, rien n'est écrasé : {type(e).__name__} {e}")
