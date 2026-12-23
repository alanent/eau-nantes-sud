"""Passe toute l'île dans la chaîne, carré par carré, deux à la fois ; se relance tel quel et reprend où il en était.
    .venv/bin/python -I cartes/jumeau/ile.py volumes      nuage, emprises et toits de chaque carré (attend les dalles LiDAR qui manquent)
    .venv/bin/python -I cartes/jumeau/ile.py sol          terrain, photo redressée, arbres ; il faut les toits de tous les carrés voisins
    .venv/bin/python -I cartes/jumeau/ile.py assemble     fichiers de la page pour chaque carré prêt, puis ce qui est commun à l'île
    .venv/bin/python -I cartes/jumeau/ile.py refait c51     refait le sol d'un carré déjà livré
Journal de chaque carré : data/jumeau/ile/journal/<carré>.txt. Les images de travail du sol (2 Go par carré) sont effacées une fois le carré livré."""
import concurrent.futures as cf, glob, os, subprocess, sys, time
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D, dalles
PY = [".venv/bin/python", "-I"]; J = D + "journal/"; os.makedirs(J, exist_ok=True); ETAPES = ["maillage photo devers", "soleil redresse", "ombres_sol", "ombres_toits", "reconstruit_sol", "reconstruit_toits", "livre"]


def lance(nom, *cmd):
    t = time.time()
    with open(J + nom + ".txt", "a") as f: r = subprocess.run([*PY, *cmd], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env={**os.environ, "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2"}).returncode
    print(nom, *cmd[0].split("/")[-1:], *cmd[2:], "ok" if r == 0 else "ÉCHEC", round(time.time() - t), "s", flush=True); return r == 0


def volumes(nom):
    if os.path.exists(f"{D}{nom}/bati.npz"): return True
    b = CADRES[nom]; marge = 60
    while not all(os.path.exists(f"{D}lidar/{d}.copc.laz") for d in dalles(b, marge)): time.sleep(10)
    return lance(nom, "cartes/jumeau/preparer.py", nom) and lance(nom, "cartes/jumeau/toits.py", nom)


def rives(noms):                                                    # une seule rive pour toute l'île, avant le terrain des carrés
    with cf.ThreadPoolExecutor(4) as x: list(x.map(lambda n: lance(n, "cartes/jumeau/sol.py", n, "masque"), noms or [n for n in CADRES if os.path.exists(f"{D}{n}/bati.npz")]))
    lance("essai", "cartes/jumeau/sol.py", "essai", "rive")


def sol(nom, force=False):
    S, W = f"{D}{nom}/", f"{D}{nom}_sol/"
    if force or not os.path.exists(S + "sol_1_1.jpg"):
        for e in ETAPES:
            if not lance(nom, "cartes/jumeau/sol.py", nom, *e.split()): return False
    if (force or not os.path.exists(S + "arbres.json")) and not lance(nom, "cartes/jumeau/arbres.py", nom): return False
    for f in glob.glob(W + "*.npz"): os.remove(f)                  # seulement ce que sol.py a fabriqué et sait refaire
    return True


def assemble(nom): return os.path.exists(f"{D}{nom}/sol_1_1.jpg") and lance(nom, "cartes/jumeau/assembler.py", nom)


if __name__ == "__main__":
    os.path.exists(D + "batiments_nantes.json") or __import__("preparer").batiments(); f = {"rives": 0, "volumes": volumes, "sol": sol, "refait": lambda n: sol(n, True), "terrain": lambda n: lance(n, "cartes/jumeau/sol.py", n, "maillage"), "assemble": assemble}[sys.argv[1]]; N = sys.argv[2:] or [n for n in CADRES if n != "essai"]
    if sys.argv[1] == "rives": rives(sys.argv[2:]); raise SystemExit
    if sys.argv[1] == "assemble": lance("ile", "cartes/jumeau/raccord.py", *sys.argv[2:])      # les carrés non cités gardent leur teinte
    with cf.ThreadPoolExecutor(int(os.environ.get("OUVRIERS", 2))) as x: r = list(x.map(f, N))
    print("terminé :", sum(r), "/", len(N), "· à revoir :", [n for n, k in zip(N, r) if not k])
    if sys.argv[1] == "assemble": lance("ile", "cartes/jumeau/assembler_ile.py")
