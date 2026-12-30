"""Donne à chaque fichier du jumeau l'empreinte de son contenu, pour qu'une mise en ligne ne fasse retélécharger que ce qui a changé.

    .venv/bin/python -I app/scripts/jumeau_versions.py                 lancé par jumeau_avant_publication.py, avant le commit de chaque publication
    .venv/bin/python -I app/scripts/jumeau_versions.py --controle      ne change rien ; s'arrête en erreur si la commande a été oubliée, ou si un fichier publié n'est pas dans git (firebase.json le lance avant tout dépôt : « predeploy »)
    options : --site=<dossier du jumeau>   --numero=101 (le numéro lisible, envoyé avec les demandes d'amélioration)
              --grain : change TOUTES les empreintes. À utiliser une fois quand on remet en ligne une version d'avant : sinon elle reprendrait ses anciennes adresses, sous lesquelles
              un visiteur resté sur une vieille page a pu garder, jusqu'à un mois, le contenu de la version retirée. Le grain est écrit dans versions.js et gardé ensuite.

Écrit trois choses, et rien d'autre : versions.js (la table), les adresses « ?v= » de index.html et de et-si/index.html, la liste des modules (importmap) de index.html.
Relancé sans changement, il ne change rien. Refuse (code 1) si une adresse du code échappe à la table : elle garderait l'ancien fichier jusqu'à un mois chez les visiteurs.
"""
import base64, fnmatch, gzip, hashlib, json, os, posixpath, re, subprocess, sys, time

OPT = dict(a[2:].partition("=")[::2] for a in sys.argv[1:] if a.startswith("--"))
SITE = OPT.get("site") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site", "jumeau")
DEHORS = ("donnees/",)                                           # pas publié (firebase.json)
PAGES = ("index.html", "et-si/index.html")                       # toujours redemandées, jamais dans la table
SANS = PAGES + ("versions.js", "jumeau.webmanifest")
# Des fichiers qui se passent leur numéro de l'un à l'autre (ouvriers, page à part) : une seule empreinte pour tous, calculée aussi sur ce qu'ils lisent dehors.
FAMILLES = {("simulation/", "et-si/"): ("outils.js", "couches/dessus/")}
RANGE = re.compile(r"_r(\.glb)?\.bin$|/ile_r\.json$|/toits_bord_1024\.webp$|^lib_r/")      # écrits par jumeau_ranger.py et minifie.sh, dans git ou non
try: GRAIN = re.search(r'GRAIN = "(\w*)"', open(os.path.join(SITE, "versions.js"), encoding="utf-8").read())[1]
except (OSError, TypeError): GRAIN = ""
if "grain" in OPT: GRAIN = time.strftime("%y%m%d%H%M%S")
OUBLIS = []                                                      # publiés par Firebase, mais inconnus de git : sans empreinte à eux
TEXTE = (".js", ".json", ".css", ".html", ".svg", ".webmanifest")
lit = lambda p: open(os.path.join(SITE, p), encoding="utf-8").read()
court = lambda h: base64.urlsafe_b64encode(h).decode()[:5]       # 30 bits : une chance sur un milliard qu'un fichier changé garde la même


def fichiers():
    F = {}; g = subprocess.run(["git", "-C", SITE, "ls-files", "-z", "."], capture_output=True, text=True); suivis = set(filter(None, g.stdout.split("\0"))); oubli = []      # hors d'un dépôt git (la copie à publier) : tous les fichiers
    for d, D, N in os.walk(SITE):
        D[:] = sorted(x for x in D if not x.startswith(".")); r = os.path.relpath(d, SITE).replace(os.sep, "/"); r = "" if r == "." else r + "/"
        if r.startswith(DEHORS): D[:] = []; continue
        for n in sorted(N):
            if n.startswith(".") or r + n in SANS: continue
            if suivis and r + n not in suivis and not RANGE.search(r + n): oubli.append(r + n); continue
            F[r + n] = open(os.path.join(d, n), "rb").read()
    try: ignore = json.load(open(os.path.join(SITE, "../../../firebase.json"), encoding="utf-8"))["hosting"]["ignore"]
    except (OSError, KeyError): ignore = []
    OUBLIS.extend(p for p in oubli if not any(fnmatch.fnmatch("jumeau/" + p, i.replace("**", "*")) for i in ignore))
    if oubli: print(f"{len(oubli)} fichiers pas encore dans git, laissés de côté (git add d'abord s'ils sont à publier) :", ", ".join(oubli[:6]) + (" …" if oubli[6:] else ""))
    return F


def empreintes(F):
    H = {p: hashlib.sha256(GRAIN.encode() + b).digest() for p, b in F.items()}; E = {p: court(h) for p, h in H.items()}
    for dedans, lus in FAMILLES.items():
        h = court(hashlib.sha256(b"".join(p.encode() + H[p] for p in sorted(H) if p.startswith(dedans + lus))).digest())
        E.update({p: h for p in H if p.startswith(dedans)})
    return E


IMPORT = re.compile(r'(?:\bfrom|\bimport)\s*(\(?)\s*(["\'])(\.{1,2}/[^"\'\n]+|three/addons/[^"\'\n]+|three)\2(\s*\))?')


def modules(F, E):                                               # tout module nommé en toutes lettres par un autre, sauf dans la famille des simulations, qui se passe son numéro
    M, trous = {}, []; LIB = "lib_r/" if "lib_r/three.module.js" in F else "lib/"      # lib_r : three.js sans commentaires ni espaces
    for p, b in F.items():
        if not p.endswith(".js") or p.startswith("et-si/") or p.startswith("lib") and not p.startswith(LIB): continue
        for m in IMPORT.finditer(re.sub(r"(?m)^\s*(\*(?!/)|//).*$", "", b.decode())):
            if m[1] and not m[4]: continue                       # import("…" + quelque chose) : l'adresse est fabriquée par adr()
            q = LIB + "three.module.js" if m[3] == "three" else LIB + m[3][13:] if m[3].startswith("three/") else posixpath.normpath(posixpath.join(posixpath.dirname(p), m[3]))
            if q == "versions.js": continue
            if q not in E: trous.append(f"{p} : importe {m[3]}, qui n'existe pas"); continue
            M[m[3] if m[3].startswith("three") else "./" + q] = "./" + q
            M["./" + q] = "./" + q
    for m in re.finditer(r'src="([^":]+\.js)', lit("index.html")): M["./" + m[1]] = "./" + m[1]
    return dict(sorted(M.items())), trous


def surveille(F):                                                # les adresses qui échapperaient à la table
    R = [(r"import\.meta\.url\)\.search", "numéro pris au module : écrire adr(…)"), (r"\+ VER\b|\$\{VER\}", "ancien numéro unique : écrire adr(…)"), (r"[\"'`]\?v=", "numéro écrit à la main"),
         (r"\bfetch\((?!adr\(|url\b|u\b|URL_, \{method|RETARDS|FLUIDITE|[\"'`]https?:)[^)]{0,60}", "fetch sans adr(…)"), (r"(?<!\.)\bjson\((?!adr\(|\)|u\b|MEM\b|MESURES\b|SRC\.|adresse\(|[\"'`]https?:|`\$\{API\})[^)]{0,60}", "json sans adr(…)"),
         (r"(?:\bimport|new Worker)\((?!adr\(|\s*[\"'][^\"'\n]+[\"']\s*\))[^)]{0,60}", "module ou ouvrier sans adr(…)"), (r"\b(?:href|src): (?:[\"'`](?!https?:|data:|#|\./et-si/|\.\./)[^\"'`]*[\"'`]|f)(?=[,} ])[^,}]{0,40}", "feuille de style ou image sans adr(…)")]
    for p, b in F.items():
        if not p.endswith(".js") or p.startswith(("lib/", "lib_r/", "simulation/", "et-si/")) or p == "adresses.js": continue
        for n, l in enumerate(b.decode().split("\n"), 1):
            for r, quoi in R:
                for m in re.finditer(r, l): yield f"{p}:{n} : {quoi} : {l[max(0, m.start() - 20):m.end() + 30]}"


def main():
    F = fichiers(); E = empreintes(F); arbre = {}
    omis = {p for p in F if p.endswith(".bin") and re.sub(r"(\.glb)?\.bin$", r"_r\g<0>", p) in F or p.startswith("lib/") and "lib_r/three.module.js" in F}      # la page prend la version rangée : l'original n'a pas besoin d'empreinte
    for p, h in E.items():
        if p in omis: continue
        i = p.rfind("/") + 1; arbre.setdefault(p[:i], {})[p[i:]] = h
    j = json.dumps(arbre, separators=(",", ":"), ensure_ascii=False); lot = court(hashlib.sha256(j.encode()).digest())
    table = f"// Écrit par app/scripts/jumeau_versions.py : ne pas modifier à la main. L'empreinte de chaque fichier, dossier par dossier.\nexport const LOT = \"{lot}\", GRAIN = \"{GRAIN}\";\nexport default JSON.parse({json.dumps(j, ensure_ascii=False)});\n"
    E["versions.js"] = court(hashlib.sha256(table.encode()).digest()); M, fautes = modules(F, E); fautes += surveille(F)
    M["./versions.js"] = "./versions.js"; carte = json.dumps({"imports": {k: f"{v}?v={E[v[2:]]}" for k, v in sorted(M.items())}}, separators=(",", ":"))
    neuf = {"versions.js": table}
    for page in PAGES:
        d = posixpath.dirname(page); t = lit(page)
        def pose(m):
            q = posixpath.normpath(posixpath.join(d, m[2]))
            if q not in E: fautes.append(f"{page} : {m[2]} n'existe pas"); return m[0]
            return f'{m[1]}="{m[2]}?v={E[q]}"'
        t = re.sub(r'\b(href|src)="(?!https?:|data:|#|/)([^"?]+\.(?:js|css|svg|png))(?:\?v=[\w-]*)?"', pose, t)
        if page == "index.html": t = re.sub(r'(<script type="importmap">).*?(</script>)', lambda m: m[1] + carte + m[2], t, flags=re.S)
        if page == "index.html" and OPT.get("numero"): t = re.sub(r'(<meta name="version" content=")[^"]*', rf"\g<1>{int(OPT['numero'])}", t)
        neuf[page] = t
    # ce qu'un visiteur qui revient devra redemander, d'après la table d'avant
    try: A = {d + n: h for d, l in json.loads(json.loads(re.search(r"JSON\.parse\((.*)\);", lit("versions.js"))[1])).items() for n, h in l.items()}
    except (OSError, TypeError): A = None
    poids = lambda p: len(gzip.compress(F[p], 9)) if p.endswith(TEXTE) else len(F[p])
    if A is None: print(f"première table : {len(F)} fichiers")
    else:
        C = [p for p in F if p not in omis and A.get(p) != E[p]]; print(f"{len(C)} fichiers changés ou nouveaux sur {len(F)}, {sum(map(poids, C)) / 1e6:.2f} Mo au plus à redemander" + "".join(f"\n  {poids(p) / 1e3:8.0f} ko  {p}" for p in sorted(C, key=poids, reverse=True)[:8]))
    print(f"table : {len(table) / 1e3:.0f} ko, {len(gzip.compress(table.encode(), 9)) / 1e3:.0f} ko compressée ; {len(M)} modules dans index.html ({len(gzip.compress(neuf['index.html'].encode(), 9)) / 1e3:.1f} ko compressé)")
    for f in fautes: print("À CORRIGER ", f)
    vieux = [p for p, t in neuf.items() if not os.path.exists(os.path.join(SITE, p)) or lit(p) != t]
    if "controle" in OPT:
        fautes += OUBLIS
        for p in OUBLIS: print("À CORRIGER ", p, ": serait publié sans être dans git ; faire git add puis relancer jumeau_avant_publication.py, ou l'ajouter à « ignore » dans firebase.json")
        print("à jour" if not vieux else "pas à jour : " + ", ".join(vieux))
        return bool(fautes or vieux)
    if fautes: print("Rien n'est écrit."); return 1
    for p in vieux:
        with open(os.path.join(SITE, p + ".tmp"), "w", encoding="utf-8") as s: s.write(neuf[p])
        os.replace(os.path.join(SITE, p + ".tmp"), os.path.join(SITE, p))
    print("écrit : " + ", ".join(vieux) if vieux else "déjà à jour, rien à écrire"); return 0


if __name__ == "__main__": sys.exit(main())
