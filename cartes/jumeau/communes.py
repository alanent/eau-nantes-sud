"""Une commune de plus dans la maquette, au niveau allégé (façades dessinées, toits du LiDAR, sol redessiné).
    .venv/bin/python -I cartes/jumeau/communes.py compte                 ce qui reste à faire, commune par commune
    .venv/bin/python -I cartes/jumeau/communes.py choisit <commune>      range ses carrés d'au moins 20 bâtiments dans communes.json ; ensuite : telechargement/lidar_brut.py lidar, puis dalles, puis mobilier.py complete
    .venv/bin/python -I cartes/jumeau/communes.py choisit <commune> 40   pour une grande commune : un lot des 40 carrés restants les plus proches du centre de Nantes ; les lots suivants s'appellent <commune>-2, <commune>-3…
    .venv/bin/python -I cartes/jumeau/communes.py calcule <commune>      toits, façades, sol, assemblage ; se relance et reprend où il en était
    .venv/bin/python -I cartes/jumeau/communes.py calcule <commune> assemble      repart de l'assemblage, sans refaire le paysage lointain (13 min) : seulement si l'arrêt est venu après lui
    .venv/bin/python -I cartes/jumeau/communes.py range <commune>        efface ce qui se refait : dalles LiDAR devenues inutiles, nuages découpés, une fois la commune publiée
Un nom de commune s'écrit sans accent ni espace : saint-herblain, les-sorinieres."""
import json, os, re, struct, subprocess, sys, time, unicodedata
import numpy as np, shapely
sys.dont_write_bytecode = True; sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, COMMUNES, D, HORS, dalles_de, nomme
F = "cartes/jumeau/communes.json"; SEUIL = 20; O = np.array([354500., 6688350.])
simple = lambda n: re.sub("[^a-z]+", "-", unicodedata.normalize("NFD", n.lower().replace("œ", "oe")).encode("ascii", "ignore").decode()).strip("-")


def cases():                                                       # {commune: {(colonne, rang): bâtiments}}, d'après les 300 000 emprises de l'application
    import metropole as M
    d = open("app/site/bati.bin", "rb").read(); n = struct.unpack("<I", d[:4])[0]; pos = 4; X = np.zeros((n, 2))
    for i in range(n): c = d[pos]; X[i] = np.frombuffer(d, "<u2", 2 * c, pos + 2).reshape(-1, 2).mean(0) + O + M.NM[:2]; pos += 2 + 4 * c
    cel = np.floor((X - [353750, 6687600]) / 500).astype(int); r = {}
    for nom, g in M.communes():
        shapely.prepare(g); k = shapely.contains_xy(g, *(X - O).T); u, c = np.unique(cel[k], axis=0, return_counts=True); r[simple(nom)] = {tuple(map(int, a)): int(b) for a, b in zip(u, c)}
    return r


FAITES = {(round((b[0] - 353750) / 500), round((b[1] - 6687600) / 500)) for b in CADRES.values()}
def compte():
    for n, C in sorted(cases().items(), key=lambda q: -sum(q[1].values())): L = [q for q, v in C.items() if v >= SEUIL and q not in FAITES]; print(f"{n:26s} {sum(C.values()):6d} bâtiments, {sum(v for q, v in C.items() if q in FAITES):6d} dans un carré fait ; {len(L):3d} carrés à faire")


def choisit(n, lot=0):
    C = cases()[n]; reste = sorted((q for q, v in C.items() if v >= SEUIL and q not in FAITES), key=lambda q: (-q[1], q[0])); deja = [tuple(q) for q in COMMUNES.get(n, [])]
    if not reste: print(n, ": rien à ajouter"); return
    if int(lot):                                                   # un lot de plus : FAITES compte déjà les lots d'avant
        reste = sorted(sorted(reste, key=lambda q: np.hypot(q[0] - 3.7, q[1] - 3.6))[:int(lot)], key=lambda q: (-q[1], q[0])); k = 1 + sum(re.fullmatch(re.escape(n) + r"(-\d+)?", c) is not None for c in COMMUNES); n = n if k == 1 else f"{n}-{k}"; deja = []
    L = deja + reste; COMMUNES[n] = L
    open(F + ".tmp", "w").write("{\n" + ",\n".join(f'  "{k}": {json.dumps([list(q) for q in v])}' for k, v in COMMUNES.items()) + "\n}\n"); os.replace(F + ".tmp", F); print(n, ":", len(L), "carrés,", "à calculer"); print(*(nomme(*q) for q in L))


def calcule(n, depuis=""):
    N = [nomme(*q) for q in COMMUNES[n]]; py = [sys.executable, "-I"]; dedans = [m for m in N if CADRES[m][1] < 6694000 and CADRES[m][3] > 6685000 and CADRES[m][0] < 360200 and CADRES[m][2] > 351200]      # ceux dont les bâtiments légers viennent d'alentour_ile.py
    def et(*c, **env):
        t = time.time(); print("==", *(a if len(a) < 40 else a[:37] + "…" for a in c[:4]), flush=True); r = subprocess.run([*py, *c], env={**os.environ, **env}); print(f"   {time.time() - t:.0f} s", flush=True)
        if r.returncode: raise SystemExit("ÉCHEC : " + " ".join(c[:3]))
    et("cartes/jumeau/ile.py", "volumes", *N); et("cartes/jumeau/ile.py", "rives", *N); manque = [m for m in N if not os.path.exists(f"{D}{m}/bati.npz")]
    if manque: raise SystemExit("toits pas finis : " + " ".join(manque))
    et("cartes/jumeau/facades_ile.py", *N); et("cartes/jumeau/ile.py", "sol", *N, OUVRIERS=os.environ.get("OUVRIERS", "4"))
    manque = [m for m in N if not os.path.exists(f"{D}{m}/arbres.json")]
    if manque: raise SystemExit("sol pas fini : " + " ".join(manque))
    if dedans and depuis != "assemble":                                                     # la commune touche l'emprise centrale : son paysage lointain change
        for e in ("bati", "arbres"): et("cartes/jumeau/alentour_ile.py", e)
    et("telechargement/mobilier.py", "complete", *N); et("cartes/jumeau/ile.py", "assemble", *N); et("cartes/jumeau/revetement.py", *N); et("app/scripts/jumeau_mobilier.py", *N, OUVRIERS="4"); et("app/scripts/jumeau_couches.py", "batiments"); et("app/scripts/jumeau_foncier.py"); et("app/scripts/jumeau_couches.py", "sevre", "vase"); et("app/scripts/jumeau_objets.py", "extrait", "clos", "tombes"); et("app/scripts/ajouts/cimetieres.py"); et("cartes/jumeau/metropole.py", "controle"); print("commune calculée :", n, len(N), "carrés")


def range_(n):
    N = [nomme(*q) for q in COMMUNES[n]]; utile = {d for m in CADRES if m not in HORS or not os.path.exists(f"app/site/jumeau/tuiles/{m}/info.json") for d in dalles_de(m)}      # les carrés du centre gardent les leurs : les ponts s'y relisent
    o = 0
    for f in [f"{D}{m}{s}.las" for m in N if os.path.exists(f"app/site/jumeau/tuiles/{m}/info.json") and os.path.exists(f"data/jumeau/objets/{m}.npz") for s in ("", "_bati")] + [f"{D}lidar/{d}.copc.laz" for d in sorted({d for m in N for d in dalles_de(m)} - utile)]:
        if os.path.exists(f): o += os.path.getsize(f); os.remove(f)
    print(round(o / 1e9, 2), "Go rendus")


if __name__ == "__main__": {"compte": lambda: compte(), "choisit": choisit, "calcule": calcule, "range": range_}[sys.argv[1]](*sys.argv[2:])
