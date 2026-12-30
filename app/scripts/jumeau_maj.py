"""Dit de quand datent les données du jumeau, et le met à jour source par source.

    .venv/bin/python -I app/scripts/jumeau_maj.py dates              réécrit app/site/jumeau/couches/dates.json (la fenêtre « Sources » de la page)
    .venv/bin/python -I app/scripts/jumeau_maj.py controler          demande à chaque producteur s'il a plus récent (petites requêtes, aucune donnée téléchargée)
    .venv/bin/python -I app/scripts/jumeau_maj.py plan <source>      ce qui serait téléchargé et relancé, sans rien faire
    .venv/bin/python -I app/scripts/jumeau_maj.py maj <source>       met à jour une source simple ; remet l'ancienne version si quoi que ce soit échoue
    .venv/bin/python -I app/scripts/jumeau_maj.py carres [date]      bâtiments créés ou modifiés depuis notre édition de la BD TOPO, et carrés à refaire
    .venv/bin/python -I app/scripts/jumeau_maj.py essai              vérifie « maj » dans un dossier jetable, avec une source fictive

Le registre est jumeau_sources.json. Pour chaque source, maj.niveau dit ce qui est possible : direct (la page la relit toute seule), simple (commande « maj »),
lourd (des heures de calcul : seulement un plan) ou manuel (une adresse ou un format à corriger d'abord dans un script : seulement un plan).
« maj » garde l'ancien dans data/jumeau/avant/<date>-<source>/. Ce dossier s'efface à la main quand la nouvelle version convient.
"""
import collections, concurrent.futures as cf, csv, datetime, glob, gzip, http.server, io, json, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.parse, urllib.request, zipfile

RACINE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PY = [sys.executable, "-I"]; REG = "app/scripts/jumeau_sources.json"; PAGE = "app/site/jumeau/"; DATES = PAGE + "couches/dates.json"; CONTROLE, AVANT = "data/jumeau/controle.json", "data/jumeau/avant/"
SORTIES = [PAGE + d for d in ("donnees", "couches", "circulation")]                       # tout ce que les étapes des sources simples peuvent réécrire
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
WFS = "https://data.geopf.fr/wfs/ows"; COUCHES = "app/scripts/jumeau_couches.py"
lit = lambda f: json.load(open(f, encoding="utf-8")); registre = lambda: lit(REG); auj = lambda: datetime.date.today().isoformat()


def ecrit(f, d, **k):
    with open(f + ".tmp", "w", encoding="utf-8") as s: json.dump(d, s, ensure_ascii=False, **k)
    os.replace(f + ".tmp", f)


def fr(d):                                                         # 2026-12-01 → 1er décembre 2026 ; tout autre texte reste tel quel
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", str(d)); return f"{'1er' if m[3] == '01' else int(m[3])} {MOIS[int(m[2]) - 1]} {m[1]}" if m else str(d)


def fichiers(s): return sorted(f for m in s.get("fichiers", []) for f in glob.glob(m))
def releve(s): return max((datetime.date.fromtimestamp(os.path.getmtime(f)).isoformat() for f in fichiers(s)), default=None)


# ------------------------------------------------------------------ dates
def c_gtfs(s):
    z = zipfile.ZipFile(fichiers(s)[0]); J = []
    for n, a, b in (("calendar.txt", "start_date", "end_date"), ("calendar_dates.txt", "date", "date")):
        if n in z.namelist():
            for r in csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig")):
                if r.get("exception_type") != "2": J += [r[a], r[b]]
    i = lambda d: fr(f"{d[:4]}-{d[4:6]}-{d[6:]}"); return f"horaires valables du {i(min(J))} au {i(max(J))}"
def c_velo(s): d = lit(fichiers(s)[0]); return f"moyenne des comptages depuis le {fr(d['depuis'])}, lus le {fr(d['lu'])}"
def c_ore(s): return "année %s" % max(q["annee"] for q in lit(fichiers(s)[0]))
def c_arbres(s): J = [q["date_inventaire"][:10] for q in lit(fichiers(s)[0]) if q.get("date_inventaire")]; return f"arbres relevés du {fr(min(J))} au {fr(max(J))}"
def c_plum(s): d = max(re.findall(r'"idurba": ?"\d+_PLUI?_(\d{8})"', open(fichiers(s)[0]).read())); return "document du " + fr(f"{d[:4]}-{d[4:6]}-{d[6:]}")
def c_jour_releve(s): return s["modele"].format(fr(releve(s)))


def dates():
    """Réunit le registre, l'âge des fichiers locaux et le dernier contrôle. Une date illisible garde le texte du registre, et le script le dit."""
    R = registre(); vu = lit(CONTROLE) if os.path.exists(CONTROLE) else {}; avant = {s["id"]: s for s in lit(DATES)["sources"]} if os.path.exists(DATES) else {}; out = []
    for s in R["sources"]:
        q = {k: s[k] for k in ("id", "nom", "producteur", "licence", "usage", "dates", "rythme", "reserve", "couches") if k in s}; v = vu.get(s["id"], {}); r = releve(s) if s["id"] != "piezometres" else None
        if s.get("calcul"):
            try: q["dates"] = globals()["c_" + s["calcul"]](s)
            except Exception as e: q["dates"] = avant.get(s["id"], s)["dates"]; print("  !", s["id"], ": date non relue dans le fichier, texte gardé :", type(e).__name__, e)
        if r or avant.get(s["id"], {}).get("releve"): q["releve"] = r or avant[s["id"]]["releve"]
        q["neuf"] = v.get("neuf")
        if v.get("neuf") and v.get("enligne"): q["enligne"] = v["enligne"]
        out.append(q)
    f = [p for m in ("tuiles/*/info.json", "circulation/*.bin", "couches/*.bin", "couches/*.png") for p in glob.glob(PAGE + m)]
    ecrit(DATES, {"assemble": max((datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat() for p in f), default=auj()), "controle": vu.get("_jour"), "groupes": R["groupes"], "sources": out}, separators=(",", ":")); print("dates.json :", len(out), "sources,", round(os.path.getsize(DATES) / 1024), "Ko")


# ------------------------------------------------------------------ contrôle en ligne
def demande(url, methode="GET", corps=None, delai=40):
    url = url.replace("{moins20}", (datetime.date.today() - datetime.timedelta(20)).isoformat()); q = urllib.request.Request(url.replace(" ", "%20"), method=methode, data=json.dumps(corps).encode() if corps else None, headers={"User-Agent": "python", **({"Content-Type": "application/json"} if corps else {})})
    with urllib.request.urlopen(q, timeout=delai) as r: return dict(r.headers), b"" if methode == "HEAD" else r.read(3_000_000)


def chemin(d, c):                                                  # features.*.properties.x : le plus grand de la liste
    for i, k in enumerate(c := c.split(".")):
        if k == "*": return max(filter(None, (chemin(q, ".".join(c[i + 1:])) for q in d)))
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d


def enligne(v):
    """La version que le producteur annonce, et de quoi la dire en français."""
    h, b = demande(v["url"], v.get("methode", "GET"), v.get("corps"))
    if "entete" in v: from email.utils import parsedate_to_datetime; x = parsedate_to_datetime({k.lower(): q for k, q in h.items()}[v["entete"].lower()]).date().isoformat(); return x, v.get("dit", "{}").format(fr(x))
    t = b.decode("utf-8", "replace"); d = json.loads(t) if "json" in v else None; x = str(chemin(d, v["json"])) if "json" in v else t
    if "regex" in v: x = max(re.findall(v["regex"], x))
    x = x[:v.get("coupe", 99)]; m = v.get("dit"); return x, m.format(fr(x)) if m and "{}" in m else fr(chemin(d, m)) if m else fr(x)


def un_controle(s):
    v = s.get("verifier"); n = s["maj"]["niveau"]
    if not v: return None, None, "pas vérifiable en ligne"
    try: x, t = enligne(v)
    except Exception as e: return None, None, f"pas vérifiable aujourd'hui ({type(e).__name__})"
    if "age_h" in v:
        d = datetime.datetime.fromtimestamp(int(x), datetime.timezone.utc) if x.isdigit() else datetime.datetime.fromisoformat(x.replace("Z", "+00:00")); d = d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc); a = (datetime.datetime.now(datetime.timezone.utc) - d).total_seconds() / 3600
        return None, None, f"en direct, dernière valeur il y a {a:.1f} h" + (" : EN RETARD" if a > v["age_h"] else "")
    ref = releve(s) if v["attendu"] == "releve" else v["attendu"]
    if ref is None: return None, None, "pas de fichier local à comparer"
    if v.get("ecart_j"): ref = (datetime.date.fromisoformat(ref) + datetime.timedelta(v["ecart_j"])).isoformat()
    neuf = x != ref if v.get("different") else x > ref; return neuf, t if neuf else None, f"VERSION PLUS RÉCENTE : {t} (la nôtre : {fr(ref)})" if neuf and not v.get("different") else f"CHANGÉE : {t}" if neuf else "à jour"


def controler():
    S = registre()["sources"]
    with cf.ThreadPoolExecutor(6) as x: R = list(x.map(un_controle, S))
    for s, (neuf, _, dit) in zip(S, R): print(f"  {s['id']:20} {dit}" + ({"simple": f"  → jumeau_maj.py maj {s['id']}", "lourd": f"  → jumeau_maj.py plan {s['id']}", "manuel": f"  → jumeau_maj.py plan {s['id']}"}.get(s["maj"]["niveau"], "") if neuf else ""))
    os.makedirs(os.path.dirname(CONTROLE), exist_ok=True); ecrit(CONTROLE, {"_jour": auj(), **{s["id"]: {"neuf": n, "enligne": e} for s, (n, e, _) in zip(S, R)}}, indent=1); c = collections.Counter(n for n, *_ in R)
    print(f"{c[False]} à jour, {c[True]} avec plus récent, {c[None]} en direct ou pas vérifiables"); dates()


# ------------------------------------------------------------------ mise à jour
def trouve(id):
    s = next((s for s in registre()["sources"] if s["id"] == id), None); return s or sys.exit(f"source inconnue : {id}\nconnues : " + " ".join(q["id"] for q in registre()["sources"]))


def plan(id):
    s = trouve(id); m = s["maj"]; F = fichiers(s); mo = sum(map(os.path.getsize, F)) / 1e6; print(f"{s['nom']} : {s['dates']}")
    if m["niveau"] == "direct": print("La page relit cette source toute seule pendant la visite : rien à faire."); return
    print({"simple": f"Se met à jour avec : jumeau_maj.py maj {id}", "lourd": "Mise à jour lourde, à lancer à la main, étape par étape.", "manuel": "Mise à jour à la main : un script est à corriger d'abord."}[m["niveau"]])
    if m.get("pourquoi"): print(m["pourquoi"])
    if F: print(f"Fichiers remplacés ({mo:.1f} Mo aujourd'hui) :", *(F if len(F) < 7 else [*F[:3], f"… {len(F)} fichiers"]), sep="\n  ")
    if m.get("cote"): print("Avant de commencer, mettre de côté (les étapes sautent ce qui existe déjà) :", *m["cote"], sep="\n  ")
    if m.get("telecharge") or m.get("suite"): print("Commandes, dans l'ordre :", *(".venv/bin/python -I " + c for c in m.get("telecharge", []) + m.get("suite", [])), sep="\n  ")
    if m["niveau"] != "simple" and "jumeau_brut" in " ".join(m.get("suite", [])): print("Avant de commencer, mettre l'ancien fichier de côté : jumeau_brut.py garde ceux qui sont déjà là.")


def contenu(f):
    """De quoi comparer deux versions d'un fichier : (nombre d'objets ou None, taille). Lève une erreur si le fichier est abîmé."""
    t = os.path.getsize(f); n = None
    if f.endswith(".zip"):
        with zipfile.ZipFile(f) as z:
            if z.testzip(): raise ValueError("zip abîmé : " + f)
            n = len(z.namelist())
    elif f.endswith(".gz"):
        with gzip.open(f) as g: n = sum(b.count(b"\n") for b in iter(lambda: g.read(1 << 20), b""))
    elif f.endswith(("json", "geojson")): d = lit(f); d = d.get("features", d.get("boucles", d)) if isinstance(d, dict) else d; n = len(d)
    elif f.endswith(".png"):
        with open(f, "rb") as g: b = g.read()
        if b[:8] != b"\x89PNG\r\n\x1a\n" or b"IEND" not in b[-16:]: raise ValueError("image abîmée : " + f)
    return n, t


def vraisemblable(vieux, neuf):
    if not os.path.exists(neuf): raise RuntimeError("fichier non téléchargé : " + neuf)
    (n0, t0), (n1, t1) = contenu(vieux), contenu(neuf); print(f"  {os.path.basename(neuf)} : {t0 / 1e6:.2f} → {t1 / 1e6:.2f} Mo" + (f", {n0} → {n1} objets" if n0 is not None else ""))
    if t1 < .6 * t0 or t1 > 3 * t0 or (n0 and n1 < .7 * n0): raise RuntimeError(f"{neuf} : contenu trop différent de l'ancien, à regarder à la main")


def fait(cmd, journal):
    t = time.time(); print("  ·", cmd, end=" ", flush=True); c = cmd.split()
    with open(journal, "a") as j: j.write(f"\n### {cmd}\n"); j.flush(); r = subprocess.run([*PY, *c], stdout=j, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode
    print("ok" if r == 0 else "ÉCHEC", f"{time.time() - t:.0f} s", flush=True)
    if r: raise RuntimeError(f"{cmd} a échoué ; voir {journal}")


def remet(A, F):
    """Remet l'ancien : les données brutes, les fichiers de la page qui ont changé, le registre et la page."""
    for f in F:
        if os.path.exists(A + f): os.makedirs(os.path.dirname(f), exist_ok=True); os.replace(A + f, f)
    for d in SORTIES:
        la = lambda r: {os.path.relpath(os.path.join(p, n), r) for p, _, N in os.walk(r) for n in N}; anciens = la(A + d)
        for n in la(d) - anciens: os.remove(os.path.join(d, n))
        for n in anciens:
            a, b = os.path.join(A + d, n), os.path.join(d, n)
            if not os.path.exists(b) or open(a, "rb").read() != open(b, "rb").read(): os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(a, b + ".tmp"); os.replace(b + ".tmp", b)
    for f in (REG, PAGE + "index.html", CONTROLE):
        if os.path.exists(A + f): shutil.copy2(A + f, f)


def version():                                                     # le numéro de version des fichiers de la page, partout dans index.html
    c = "app/scripts/jumeau_avant_publication.py"      # range les gros fichiers changés et donne à chacun son empreinte ; absent (l'essai plus bas), on augmente le numéro
    if os.path.exists(c):
        if subprocess.run([sys.executable, "-I", c]).returncode: raise RuntimeError("jumeau_avant_publication.py a refusé : voir au-dessus")
        return re.search(r'LOT = "([^"]+)', open(PAGE + "versions.js", encoding="utf-8").read())[1]
    f = PAGE + "index.html"; t = open(f, encoding="utf-8").read(); V = {int(q) for q in re.findall(r"\?v=(\d+)", t)}
    if len(V) != 1: raise RuntimeError(f"index.html : plusieurs numéros de version {V}")
    n = V.pop() + 1; open(f, "w", encoding="utf-8").write(re.sub(r"\?v=\d+", f"?v={n}", t)); return n


def maj(id):
    s = trouve(id); m = s["maj"]; v = s.get("verifier")
    if m["niveau"] != "simple": print("Cette source ne se met pas à jour toute seule."); plan(id); return 1
    F = fichiers(s) or sys.exit("aucun fichier local pour cette source"); verrou = "data/jumeau/maj.verrou"
    try: os.close(os.open(verrou, os.O_CREAT | os.O_EXCL))
    except FileExistsError: sys.exit(f"une mise à jour est déjà en cours, ou a été coupée net : effacer {verrou} si ce n'est pas le cas")
    A = f"{AVANT}{auj()}-{id}/"; k = 2
    while os.path.exists(A): A = f"{AVANT}{auj()}-{id}-{k}/"; k += 1
    J = A + "journal.txt"; nouveau = None
    try:
        if v and v.get("attendu") not in (None, "releve"):           # lue avant de télécharger : si la version change entre-temps, le prochain contrôle le verra
            try: nouveau = enligne(v)[0]
            except Exception as e: print("  version en ligne non lue :", type(e).__name__)
        print("L'ancienne version est gardée dans", A); os.makedirs(A)
        for d in SORTIES: shutil.copytree(d, A + d)
        for f in filter(os.path.exists, (REG, PAGE + "index.html", CONTROLE)): os.makedirs(os.path.dirname(A + f), exist_ok=True); shutil.copy2(f, A + f)
        try:
            for c in [c for c in m["suite"] if c.endswith(" verifier")]: fait(c, J)
        except RuntimeError as e: print(f"RIEN N'A CHANGÉ : la maquette actuelle ne passe déjà pas son vérificateur ({e}).\nElle est sans doute en cours de refonte : la finir d'abord."); return 1
        try:
            for f in F: os.makedirs(os.path.dirname(A + f), exist_ok=True); os.replace(f, A + f)
            for c in m["telecharge"]: fait(c, J)
            for f in F: vraisemblable(A + f, f)
            for c in m["suite"]: fait(c, J)
            if nouveau:
                R = registre(); next(q for q in R["sources"] if q["id"] == id)["verifier"]["attendu"] = nouveau; ecrit(REG, R, indent=1)
            C = lit(CONTROLE) if os.path.exists(CONTROLE) else {}; C[id] = {"neuf": False, "enligne": None}; ecrit(CONTROLE, C, indent=1); dates(); n = version()
        except BaseException as e:
            print(f"ÉCHEC : {e or type(e).__name__}\nL'ancienne version est remise."); remet(A, F); return 1
        print(f"{s['nom']} : à jour. La page passe en version {n}.")
        if not s.get("calcul"): print(f"À relire : le texte « dates » de {id} dans {REG} dit encore « {s['dates']} ». Le corriger, puis lancer « dates ».")
        return 0
    finally: os.remove(verrou)


# ------------------------------------------------------------------ téléchargements que jumeau_brut.py ne fait pas
def telecharge(quoi):
    if quoi == "ban":
        f = fichiers(trouve("ban")) or ["data/zoom/ban44.csv.gz"]; q = urllib.request.Request(trouve("ban")["verifier"]["url"], headers={"User-Agent": "python"})
        with urllib.request.urlopen(q, timeout=120) as r, open("data/zoom/ban44.csv.gz.tmp", "wb") as g: shutil.copyfileobj(r, g)
        os.replace("data/zoom/ban44.csv.gz.tmp", "data/zoom/ban44.csv.gz")
    elif quoi == "merimee":
        u = "https://tabular-api.data.gouv.fr/api/resources/3a52af4a-f9da-4dcc-8110-b07774dfb3bc/data/?Commune_forme_index__exact=Nantes&page_size=50"; L = []
        while u: d = json.loads(demande(u)[1]); L += d["data"]; u = d["links"].get("next")
        if len(L) != d["meta"]["total"]: raise RuntimeError(f"{len(L)} notices lues sur {d['meta']['total']}")
        ecrit("data/jumeau/lieux/merimee.json", L)
    elif quoi == "lieux":
        emprise = re.search(r"^E = \(([\d, ]+)\)", open(COUCHES, encoding="utf-8").read(), re.M)[1].replace(" ", "")      # la même que les couches
        for f in trouve("bdtopo_lieux")["fichiers"]:
            n = os.path.basename(f)[:-5]; L, tout = [], None
            while tout is None or len(L) < tout:
                p = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES="BDTOPO_V3:" + n, OUTPUTFORMAT="application/json", SRSNAME="EPSG:2154", COUNT=1000, STARTINDEX=len(L), SORTBY="cleabs", CQL_FILTER="BBOX(geometrie,%s,'EPSG:2154')" % emprise)
                with urllib.request.urlopen(urllib.request.Request(WFS + "?" + urllib.parse.urlencode(p), headers={"User-Agent": "python"}), timeout=120) as r: d = json.load(r)
                tout = d["totalFeatures"]; L += d["features"]
                if not d["features"]: break
            if len(L) != tout: raise RuntimeError(f"{n} : {len(L)} objets lus sur {tout}")
            ecrit(f, {"features": L}); print(n, len(L))
    else: sys.exit("ban, merimee ou lieux")


# ------------------------------------------------------------------ carrés à refaire
def carres(depuis=None):
    """Bâtiments dont la fiche BD TOPO a bougé depuis notre édition. Nos données locales n'ont pas la date de modification : c'est l'édition qui sert de repère."""
    sys.path.insert(0, os.path.join(RACINE, "cartes", "jumeau")); sys.dont_write_bytecode = True; from preparer import CADRES
    depuis = depuis or trouve("bdtopo_batiments")["verifier"]["attendu"]; Z = {n: b for n, b in CADRES.items() if n != "essai"}; E = [f(b[i] for b in Z.values()) for f, i in ((min, 0), (min, 1), (max, 2), (max, 3))]
    p = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES="BDTOPO_V3:batiment", CQL_FILTER="BBOX(geometrie,%d,%d,%d,%d,'EPSG:2154') AND date_modification>'%sT23:59:59Z'" % (*E, depuis))
    dem = lambda **k: demande(WFS + "?" + urllib.parse.urlencode({**p, **k}))[1]; n = int(re.search(rb'numberMatched="(\d+)"', dem(resultType="hits"))[1]); print(f"BD TOPO en ligne : {n} bâtiments créés ou modifiés depuis le {fr(depuis)}, sur {len(Z)} carrés")
    print("Un bâtiment retiré de la BD TOPO ne se voit pas ici.")
    if not n: print("Aucun carré à refaire."); return
    L = []
    while len(L) < min(n, 20000):
        q = json.loads(dem(OUTPUTFORMAT="application/json", SRSNAME="EPSG:2154", PROPERTYNAME="cleabs,date_creation,date_modification,geometrie", SORTBY="cleabs", COUNT=1000, STARTINDEX=len(L)))["features"]; L += q
        if not q: break
    connus = {q[0]["cleabs"] for q in lit("data/jumeau/ile/batiments_nantes.json")} if os.path.exists("data/jumeau/ile/batiments_nantes.json") else set(); T = collections.defaultdict(lambda: [0, 0])
    for f in L:
        c = f["geometry"]["coordinates"]
        while isinstance(c[0][0], list): c = c[0]
        x, y = (sum(q[i] for q in c) / len(c) for i in (0, 1)); k = next((n for n, b in Z.items() if b[0] <= x < b[2] and b[1] <= y < b[3]), None)
        if k: T[k][f["properties"]["cleabs"] in connus] += 1
    fait_ = {k for k in T if os.path.exists(f"{PAGE}tuiles/{k}/info.json")}
    for k, (cree, change) in sorted(T.items(), key=lambda t: -sum(t[1])): print(f"  {k:6} {cree:4} nouveaux  {change:4} modifiés" + ("" if k in fait_ else "   (pas encore dans la maquette)"))
    N = " ".join(sorted(fait_)); print("\nD'abord mettre à jour les emprises : jumeau_maj.py plan bdtopo_batiments\nPuis, pour les carrés déjà livrés, mettre de côté data/jumeau/ile/<carré>/ et lancer dans l'ordre :")
    for c in ("cartes/jumeau/ile.py volumes", "cartes/jumeau/ile.py rives", "cartes/jumeau/ile.py refait", "cartes/jumeau/facades_ile.py", "cartes/jumeau/relecture.py planches <dossier>", "cartes/jumeau/relecture.py range <notes.json>", "cartes/jumeau/facades_ile.py", "cartes/jumeau/raccord.py", "cartes/jumeau/ile.py assemble", "cartes/jumeau/interieurs.py"): print("  .venv/bin/python -I", c, "" if "rives" in c else N)
    print("  .venv/bin/python -I app/scripts/jumeau_couches.py\n  .venv/bin/python -I app/scripts/jumeau_lieux.py")


# ------------------------------------------------------------------ essai de « maj » dans un dossier jetable
def essai():
    """Une source fictive, servie par un petit serveur local : six mises à jour qui échouent et doivent tout remettre, puis une qui passe."""
    T = tempfile.mkdtemp(prefix="jumeau_essai_"); os.chdir(T); [os.makedirs(d) for d in (*SORTIES, "data/jumeau/brut", "app/scripts", "ligne")]; bon = {"features": [{"n": i} for i in range(100)]}
    class S(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k): super().__init__(*a, directory=T + "/ligne", **k)
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=srv.serve_forever, daemon=True).start(); u = f"http://127.0.0.1:{srv.server_port}/"
    open("app/scripts/prend.py", "w").write(f"import urllib.request\nd = urllib.request.urlopen('{u}source.json').read(); open('data/jumeau/brut/source.json', 'wb').write(d)\n")
    open("app/scripts/etape.py", "w").write("import json, os\nd = json.load(open('data/jumeau/brut/source.json')); open('app/site/jumeau/couches/sortie.bin', 'w').write(str(len(d['features']))); open('app/site/jumeau/donnees/en_trop.txt', 'w').write('x'); os.path.exists('app/site/jumeau/circulation/a.bin') and os.remove('app/site/jumeau/circulation/a.bin')\n")
    open("app/scripts/verifie.py", "w").write("import os, sys\nsys.exit(os.path.exists('refuse_tout') or os.path.exists('refuse') and open('app/site/jumeau/couches/sortie.bin').read() != 'vieux')\n"); open(PAGE + "index.html", "w").write('<link href="style.css?v=7"><script src="scene.js?v=7"></script>'); open(PAGE + "circulation/a.bin", "w").write("a"); open(PAGE + "couches/sortie.bin", "w").write("vieux")
    json.dump({"groupes": [["Essai", None, ["fictive"]]], "sources": [{"id": "fictive", "nom": "Source fictive", "producteur": "p", "licence": "l", "usage": "u", "dates": "d", "fichiers": ["data/jumeau/brut/source.json"], "verifier": {"url": u + "version.json", "json": "v", "attendu": "2026-01-01"}, "maj": {"niveau": "simple", "telecharge": ["app/scripts/prend.py"], "suite": ["app/scripts/etape.py", "app/scripts/verifie.py verifier"]}}]}, open(REG, "w"))
    json.dump(bon, open("data/jumeau/brut/source.json", "w")); json.dump({"v": "2026-02-01"}, open("ligne/version.json", "w")); os.utime("data/jumeau/brut/source.json", (1.7e9, 1.7e9))
    etat = lambda: {f: (open(f, "rb").read(), int(os.path.getmtime(f)) if "brut" in f else 0) for d in ("app", "data/jumeau/brut") for p, _, N in os.walk(d) for n in N for f in [os.path.join(p, n)]}; ok = True
    def cas(nom, prepare, attendu):
        nonlocal ok; print("\n==", nom); prepare(); a = etat(); r = maj("fictive"); b = etat(); bien = r == attendu and (a == b if attendu else a != b) and not os.path.exists("data/jumeau/maj.verrou"); ok &= bien; print("  ✓" if bien else "  ✗ ATTENDU AUTRE CHOSE", "tout est revenu comme avant" if attendu and a == b else "" if attendu else "nouvelle version en place")
    met = lambda d: json.dump(d, open("ligne/source.json", "w")) if isinstance(d, dict) else open("ligne/source.json", "w").write(d)
    cas("fichier absent en ligne", lambda: None, 1)
    cas("page d'entretien à la place des données", lambda: met("<html>maintenance</html>" * 100), 1)
    cas("dix fois moins d'objets", lambda: met({"features": bon["features"][:10]}), 1)
    cas("une étape plante", lambda: met({"autre": [{"n": i} for i in range(130)], "features": 3}), 1)
    cas("le vérificateur refuse", lambda: (met({"features": bon["features"] + [{"n": 1}] * 5}), open("refuse", "w").close()), 1)
    cas("la maquette de départ ne passe déjà pas", lambda: open("refuse_tout", "w").close(), 1)
    cas("tout va bien", lambda: (os.remove("refuse"), os.remove("refuse_tout")), 0)
    q = lit(REG)["sources"][0]; fin = [open(PAGE + "couches/sortie.bin").read() == "105", "?v=8" in open(PAGE + "index.html").read(), q["verifier"]["attendu"] == "2026-02-01", lit(DATES)["sources"][0]["releve"] == auj(), un_controle(q)[0] is False]; ok &= all(fin); print("  sortie, version, registre, date, contrôle :", fin)
    srv.shutdown(); os.chdir("/"); shutil.rmtree(T); print("\nessai réussi" if ok else "\nESSAI RATÉ"); return 0 if ok else 1


if __name__ == "__main__":
    os.chdir(RACINE); a = sys.argv[1:]; C = {"dates": (dates, 0, 0), "controler": (controler, 0, 0), "plan": (plan, 1, 1), "maj": (maj, 1, 1), "carres": (carres, 0, 1), "essai": (essai, 0, 0), "telecharge": (telecharge, 1, 1)}
    if not a or a[0] not in C or not C[a[0]][1] <= len(a) - 1 <= C[a[0]][2]: sys.exit(__doc__)
    sys.exit(C[a[0]][0](*a[1:]))
