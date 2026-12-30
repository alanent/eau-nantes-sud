"""Les alertes officielles pour la page /jumeau/ : recopiées, jamais calculées.

    python app/scripts/jumeau_vigilances.py DOSSIER             écrit DOSSIER/vigilances.json (le robot « Mémoire du direct » le lance à chaque passage)
    python app/scripts/jumeau_vigilances.py verifier FICHIER    contrôle un vigilances.json

Deux sources : la vigilance de Météo-France pour la Loire-Atlantique (dossiers officiels de data.gouv.fr) et la vigilance crues de Vigicrues, tronçon par tronçon.
La page en ligne ne peut pas lire Vigicrues elle-même. Bibliothèque standard seulement, aucune clé, aucune donnée personnelle. Sorties : 0 tout est lu, 3 une source au moins manque, 1 rien n'est écrit.

LE FICHIER (toutes les heures sont en temps universel, « AAAA-MM-JJTHH:MM:SSZ »)
  version 1 · ecrit : heure du passage · sources : { meteo, crues }. Chaque source :
    etat        « ok » : lue à ce passage, encore d'actualité · « ancienne » : la source répond, mais n'a rien publié depuis trop longtemps
                « panne » : pas de lecture utilisable à ce passage, la dernière valeur lue est gardée telle quelle · « jamais » : aucune valeur
    essai       heure du dernier essai, réussi ou non
    lu          heure de la dernière lecture réussie (une panne ne la change pas)
    publie      heure de publication donnée par la source, jamais la nôtre
    prochaine   prochain rendez-vous habituel de la source après « publie » (Météo-France : 6 h et 16 h ; Vigicrues : 10 h et 16 h, heure de Paris)
    perime      au-delà, la valeur ne dit plus rien du présent. LA PAGE DOIT COMPARER CETTE HEURE À SA PROPRE HORLOGE : « etat » date du passage du robot, qui peut remonter à 9 heures.
                Même avant « perime », une valeur « lu » il y a plus de trois heures ne suffit plus : une publication entre deux rendez-vous a pu manquer (la page tient ce compte)
    panne       null, ou { depuis, raison }
  meteo.periodes : une ou deux périodes { jour, debut, fin, departement, littoral }. « departement » : tout le 44 ; « littoral » : la côte seulement, pas Nantes.
    Chacun : { couleur, risques: { vent: { couleur, plages: [[debut, fin, couleur], …] }, … } }. Les risques au vert y sont ; un risque absent n'est pas suivi en cette saison.
    « plages » vide : la source ne donne pas d'heures (toujours pour les crues). Entre minuit et 6 h, la source ne donne pas le lendemain : une seule période.
  crues.troncons : { code, nom, couleur, couvre, nantes }. « nantes » : le tronçon passe par la commune de Nantes, ou la borde. L'Erdre n'a pas de tronçon à elle.
  Couleurs : 1 vert, 2 jaune, 3 orange, 4 rouge.
  Le vert d'une source lue il y a trop longtemps n'est pas « pas de risque » : c'est « on ne sait pas ».

PIÈGES VUS LE 30 DÉCEMBRE 2026
  - Un dossier de Météo-France sur quatre environ ne contient que des textes, sans carte : on remonte au dernier qui a une carte.
  - Le dossier du jour n'existe pas avant 6 h : on lit alors celui de la veille (jusqu'à trois jours en arrière), et l'heure de publication dit la vérité.
  - Vigicrues accepte les pages servies depuis « localhost », et aucune autre : un essai sur le Mac réussit, la page en ligne échoue. D'où ce robot.
  - Météo-France, elle, se lit depuis n'importe quelle page. Dépôt : 20 secondes après la publication d'habitude (17 minutes une fois le 15 novembre) ; le nouveau dossier est apparu dans la liste 3 minutes après, le 30 décembre à 16 h.
  - Les crues du département mêlent tous les cours d'eau de Loire-Atlantique, la Vilaine à Redon comprise : rouge pour le département ne veut pas dire rouge à Nantes.
Données : Météo-France (Licence Ouverte 2.0) ; Vigicrues, ministère de la Transition écologique (Licence Ouverte 2.0).
"""
import http.client, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

METEO = "https://files.data.gouv.fr/meteofrance/data/vigilance/metropole/"; CARTE = "CDP_CARTE_EXTERNE.json"
CRUES = "https://www.vigicrues.gouv.fr/services/InfoVigiCru.geojson"
PARIS = ZoneInfo("Europe/Paris"); PLAFOND = 4_000_000; JOURS = 3; AVANCE = timedelta(minutes=15)      # jours remontés ; avance d'horloge tolérée
BUDGET = 30      # secondes de lecture données à chaque source, dépassées de 15 au plus ; avec l'attente d'un dépôt (45), tout tient dans les 150 secondes de memoire.yml
RISQUES = {"1": "vent", "2": "pluie-inondation", "3": "orages", "4": "crues", "5": "neige-verglas", "6": "canicule", "7": "grand-froid", "8": "avalanches", "9": "vagues-submersion"}
# rendez-vous (heure de Paris), avance possible sur le rendez-vous (min), délai de grâce après le rendez-vous (min).
# Météo-France, 180 rendez-vous d'octobre à décembre 2026 : à l'heure à la minute près, au pire 27 minutes de retard et 2 d'avance. Vigicrues : publié à 9 h 55 pour 10 h, à 11 h 41 la veille.
RYTHME = {"meteo": ((6, 16), 10, 60), "crues": ((10, 16), 90, 180)}
FIXE = {
    "meteo": {"emetteur": "Météo-France", "territoire": "Loire-Atlantique (tout le département)", "page": "https://vigilance.meteofrance.fr/fr/loire-atlantique", "licence": "Licence Ouverte 2.0"},
    "crues": {"emetteur": "Vigicrues", "territoire": "Un tronçon de rivière entier, pas une rue", "page": "https://www.vigicrues.gouv.fr/territoire/9", "licence": "Licence Ouverte 2.0"}}
# Ce que chaque tronçon traverse, d'après le tracé officiel et les limites des communes (30 décembre 2026). La Loire à Nantes, station du pont Anne-de-Bretagne comprise, est dans « Loire estuaire » (ML15), pas dans « Loire aval » (ML14).
TRONCONS = {
    "ML15": ("Loire estuaire", "La Loire de Mauves-sur-Loire à Saint-Nazaire, en passant par Nantes", True),
    "ML18": ("Sèvre nantaise aval", "La Sèvre nantaise de Mortagne-sur-Sèvre à la Loire, en passant par Clisson, Vertou, Rezé et le sud de Nantes", True),
    "ML14": ("Loire aval", "La Loire de Bouchemaine, près d'Angers, à Divatte-sur-Loire, en passant par Ancenis : en amont de Nantes", False),
    "ML17": ("Sèvre nantaise amont", "La Sèvre nantaise de sa partie haute à Mortagne-sur-Sèvre, en Vendée et dans les Deux-Sèvres : en amont de Clisson et de Nantes", False)}


class Panne(Exception):
    """Une source qui ne donne rien d'utilisable. Le message va dans le fichier : une phrase simple, sans rien recopier de la réponse."""


def lecteur(secondes, horloge=time.monotonic, attend=time.sleep):
    """→ lit(adresse) : le contenu en octets. Deux essais ; un refus (4xx) n'est pas réessayé. Une source très lente s'arrête quand son temps total est écoulé : elle ne doit pas emporter l'autre."""
    reste = [float(secondes)]
    def lit(u):
        for k in range(2):
            debut = horloge()
            try:
                if reste[0] <= 0: raise Panne("la source est trop lente")
                with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python"}), timeout=min(15, reste[0])) as r:
                    b = b""
                    while m := r.read1(65536):
                        b += m
                        if len(b) > PLAFOND: raise Panne("réponse trop grosse")
                        if horloge() - debut > reste[0]: raise Panne("la source est trop lente")
                    if (n := r.headers.get("Content-Length")) and n.isdigit() and int(n) != len(b): raise http.client.IncompleteRead(b)
                return b
            except urllib.error.HTTPError as e:
                err = f"la source répond par une erreur {e.code}"
                if e.code < 500: break
            except (OSError, http.client.HTTPException): err = "la source ne répond pas"
            finally: reste[0] -= horloge() - debut
            if k == 0: attend(3); reste[0] -= 3
        raise Panne(err)
    return lit


def ouvre(b):
    try: return json.loads(b)
    except ValueError: raise Panne("fichier incomplet ou illisible") from None


def heure(t):
    """Une heure de la source → datetime en temps universel. Une heure sans fuseau est refusée : on ne devine pas."""
    try: d = datetime.fromisoformat(str(t).replace("Z", "+00:00"))
    except ValueError: raise Panne("heure illisible dans le fichier") from None
    if d.tzinfo is None: raise Panne("heure sans fuseau dans le fichier")
    return d.astimezone(timezone.utc)


def iso(d): return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def couleur(v):
    if type(v) is not int or not 1 <= v <= 4: raise Panne("couleur inconnue dans le fichier")
    return v


def rendez_vous(source, publie):
    """→ (prochain rendez-vous habituel après cette publication, heure où elle ne vaut plus). Compté à l'heure de Paris, donc juste les jours de changement d'heure."""
    heures, avance, grace = RYTHME[source]; j = publie.astimezone(PARIS).date()
    for n in range(3):
        for h in heures:
            r = datetime(*(j + timedelta(days=n)).timetuple()[:3], h, tzinfo=PARIS).astimezone(timezone.utc)
            if r > publie + timedelta(minutes=avance): return r, r + timedelta(minutes=grace)


# ---------- Météo-France ----------
def dossiers(lit, chemin):
    """Les noms listés par une page de dossier officielle. Un jour sans dossier donne une liste vide, une page d'un autre genre est une panne."""
    s = lit(METEO + chemin).decode("utf-8", "replace")
    if "No Files Available" in s: return []
    if "Index of" not in s: raise Panne("la liste des publications a changé de forme")
    return re.findall(r">([\w.]+)/?</a>", s)


def derniere_carte(lit, n, attend=time.sleep):
    """→ (chemin, heure) de la dernière publication qui contient une carte, en remontant du jour universel vers la veille."""
    for r in range(JOURS):
        j = (n - timedelta(days=r)).strftime("%Y/%m/%d/")
        for h in sorted((x for x in dossiers(lit, j) if re.fullmatch(r"\d{6}", x)), reverse=True):
            t = datetime.strptime(j + h, "%Y/%m/%d/%H%M%S").replace(tzinfo=timezone.utc); la = CARTE in dossiers(lit, j + h + "/")
            if not la and timedelta(0) <= n - t < timedelta(minutes=3): attend(45); la = CARTE in dossiers(lit, j + h + "/")      # dépôt peut-être en cours : 20 secondes d'habitude
            if la: return j + h + "/", t
    raise Panne(f"aucune publication trouvée depuis {JOURS} jours")


def domaine(D, code):
    X = [x for x in D if isinstance(x, dict) and str(x.get("domain_id")) == code]
    if len(X) != 1: raise Panne("la Loire-Atlantique manque dans le fichier")
    risques = {}
    for p in X[0]["phenomenon_items"]:
        k = str(p["phenomenon_id"]); c = couleur(p["phenomenon_max_color_id"]); P = [[heure(t["begin_time"]), heure(t["end_time"]), couleur(t["color_id"])] for t in p["timelaps_items"]]
        if any(a >= b for a, b, _ in P): raise Panne("heures incohérentes dans le fichier")
        risques[RISQUES.get(k, "autre-" + re.sub(r"\W", "", k)[:4])] = {"couleur": c, "plages": [[iso(a), iso(b), q] for a, b, q in P]}
    c = couleur(X[0]["max_color_id"])
    if not risques or c < max(r["couleur"] for r in risques.values()): raise Panne("couleurs incohérentes dans le fichier")
    return {"couleur": c, "risques": risques}


def lit_carte(b):
    """Le fichier de Météo-France → la part de la source « meteo » qui vient d'elle."""
    d = ouvre(b)
    try:
        p = d["product"]; P = []
        if p["type_cdp"] != "cdp_carte_externe": raise Panne("le fichier a changé de forme")
        for x in p["periods"]:
            a, z = heure(x["begin_validity_time"]), heure(x["end_validity_time"]); D = x["timelaps"]["domain_ids"]
            if a >= z: raise Panne("heures incohérentes dans le fichier")
            P.append({"jour": a.astimezone(PARIS).strftime("%Y-%m-%d"), "debut": iso(a), "fin": iso(z), "departement": domaine(D, "44"), "littoral": domaine(D, "4410")})
        if not P: raise Panne("aucune période dans le fichier")
        return {"publie": heure(p["update_time"]), "periodes": sorted(P, key=lambda x: x["debut"])}
    except (KeyError, TypeError, AttributeError, IndexError): raise Panne("fichier incomplet ou illisible") from None


def meteo(lit, n, avant, attend=time.sleep):
    chemin, t = derniere_carte(lit, n, attend)
    if avant and avant.get("dossier") == chemin and avant.get("periodes"): return {"publie": heure(avant["publie"]), "dossier": chemin, "periodes": avant["periodes"]}      # déjà lue : inutile de la reprendre
    R = lit_carte(lit(METEO + chemin + CARTE))
    if abs(R["publie"] - t) > timedelta(hours=2): raise Panne("l'heure du fichier ne correspond pas à son dossier")
    return {"publie": R["publie"], "dossier": chemin, "periodes": R["periodes"]}


# ---------- Vigicrues ----------
def lit_crues(b):
    d = ouvre(b)
    try:
        T = {}
        for f in d["features"]:
            p = f["properties"]
            if p["CdEntCru"] in TRONCONS: T[p["CdEntCru"]] = couleur(p["NivInfViCr"])
        manque = [k for k in TRONCONS if k not in T]
        if manque: raise Panne(f"tronçon {', '.join(manque)} absent du fichier")
        return {"publie": heure(d["DtHrInfoVigiCru"]), "troncons": [{"code": k, "nom": nom, "couleur": T[k], "couvre": ou, "nantes": n} for k, (nom, ou, n) in TRONCONS.items()]}
    except (KeyError, TypeError, AttributeError): raise Panne("fichier incomplet ou illisible") from None


def crues(lit, n, avant, attend=None): return lit_crues(lit(CRUES))


# ---------- le fichier ----------
def passage(avant, n, lit=None, attend=time.sleep):
    """Un passage. avant : le fichier précédent, ou {} ; n : maintenant ; lit : une fausse lecture, pour les essais. → (nouveau fichier, sources en défaut)"""
    S, mal = {}, []
    for k, f in (("crues", crues), ("meteo", meteo)):      # Vigicrues d'abord : un seul fichier, vite lu, et la page ne peut pas le lire sans nous
        A = (avant.get("sources") or {}).get(k) or {}; A = A if A.get("publie") else {}      # A : la dernière valeur connue
        try:
            R = f(lit or lecteur(BUDGET), n, A, attend)
            if R["publie"] > n + AVANCE: raise Panne("la source donne une heure de publication dans le futur")
            if A and R["publie"] < heure(A["publie"]): raise Panne("la source a rendu une publication plus ancienne que la dernière lue")
            suite, fin = rendez_vous(k, R["publie"]); S[k] = {"etat": "ok" if n < fin else "ancienne", "essai": iso(n), "lu": iso(n), **R, "publie": iso(R["publie"]), "prochaine": iso(suite), "perime": iso(fin), "panne": None}
        except Exception as e:      # une source qui casse ne doit jamais emporter l'autre
            raison = str(e) if isinstance(e, Panne) else "erreur de lecture"; print(f"{k} : {raison}" + ("" if isinstance(e, Panne) else f" ({type(e).__name__})"), file=sys.stderr)
            vieux = ((avant.get("sources") or {}).get(k) or {}).get("panne") or {}
            S[k] = {**A, "etat": "panne" if A else "jamais", "essai": iso(n), "panne": {"depuis": vieux.get("depuis") or iso(n), "raison": raison}}
        S[k] = {**FIXE[k], **S[k]}
        if S[k]["etat"] != "ok": mal.append(k)
    return {"version": 1, "ecrit": iso(n), "quoi": "Alertes officielles recopiées, jamais calculées. Heures en temps universel. Mode d'emploi en tête de app/scripts/jumeau_vigilances.py", "sources": S}, mal


def verifie(V):
    """Contrôle la forme ; lève une erreur si quelque chose manque."""
    assert V["version"] == 1 and set(V["sources"]) == {"meteo", "crues"}; heure(V["ecrit"])
    for k, s in V["sources"].items():
        assert s["etat"] in ("ok", "ancienne", "panne", "jamais") and s["emetteur"] and s["page"].startswith("https://"); heure(s["essai"])
        assert (s["panne"] is None) == (s["etat"] in ("ok", "ancienne"))
        if s["etat"] == "jamais": assert "publie" not in s; continue
        assert heure(s["publie"]) < heure(s["prochaine"]) < heure(s["perime"]) and heure(s["lu"]) <= heure(s["essai"]) and heure(s["publie"]) <= heure(s["lu"]) + AVANCE
        if k == "crues": assert {t["code"] for t in s["troncons"]} == set(TRONCONS) and all(couleur(t["couleur"]) for t in s["troncons"])
        else: assert 1 <= len(s["periodes"]) <= 3 and all(couleur(p[d]["couleur"]) and p[d]["risques"] for p in s["periodes"] for d in ("departement", "littoral"))


def ecrit(dossier):
    f = os.path.join(dossier, "vigilances.json"); avant = {}
    if os.path.exists(f):
        try:
            with open(f, encoding="utf-8") as g: avant = json.load(g)
            verifie(avant)
        except Exception as e: print(f"ancien fichier illisible, on repart de zéro ({type(e).__name__})", file=sys.stderr); avant = {}
    V, mal = passage(avant, datetime.now(timezone.utc)); verifie(V)
    with open(f + ".neuf", "w", encoding="utf-8") as g: json.dump(V, g, ensure_ascii=False, separators=(",", ":"))
    os.replace(f + ".neuf", f)
    for k, s in V["sources"].items():
        c = "" if s["etat"] == "jamais" else f", publiée {s['publie']}, couleur la plus haute " + str(max([t["couleur"] for t in s["troncons"]] if k == "crues" else [p["departement"]["couleur"] for p in s["periodes"]]))
        print(f"{k} : {s['etat']}{c}" + (f" ({s['panne']['raison']}, depuis {s['panne']['depuis']})" if s["panne"] else ""))
    return 3 if mal else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["verifier"] and len(a) == 2:
        with open(a[1], encoding="utf-8") as g: verifie(json.load(g))
        print("✓", a[1]); sys.exit(0)
    if len(a) != 1 or not os.path.isdir(a[0]): sys.exit(__doc__)
    sys.exit(ecrit(a[0]))
